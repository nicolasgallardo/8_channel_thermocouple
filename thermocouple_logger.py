#!/usr/bin/env python3
"""
Thermocouple Data Logger and Visualizer - Enhanced Version

Reads CSV data from STM32 via serial port and logs to file.
- Decodes fault codes to human-readable text
- Tracks timestamp rollover (~49.7 day wraparound)
- Converts timestamps to seconds with 2 decimal places
- Excludes faulted sensors from plots
- Improved time axis tracking

Usage:
    python thermocouple_logger.py [--port COM3] [--plot] [--output logfile.csv]
"""

import serial
import csv
import argparse
import sys
from datetime import datetime
import time

try:
    import matplotlib.pyplot as plt
    import matplotlib.animation as animation
    from collections import deque
    import numpy as np
    PLOTTING_AVAILABLE = True
except ImportError:
    PLOTTING_AVAILABLE = False
    print("Note: matplotlib not found. Install with 'pip install matplotlib' for plotting.")


# Fault code lookup table
FAULT_CODES = {
    0: "OK",
    9: "Open Circuit",
    10: "Short to GND",
    11: "OC + Short GND",
    12: "Short to VCC",
    13: "OC + Short VCC",
    14: "Short GND+VCC",
    15: "Multiple Faults"
}

ROLLOVER_THRESHOLD = 2**32  # 32-bit unsigned max


class ThermocoupleLogger:
    """Logger for thermocouple data with enhanced features"""
    
    def __init__(self, port, baudrate=115200, output_file=None, plot=False):
        self.port = port
        self.baudrate = baudrate
        self.output_file = output_file
        self.plot_enabled = plot and PLOTTING_AVAILABLE
        
        # Timestamp rollover tracking
        self.last_raw_timestamp = 0
        self.rollover_count = 0
        self.start_time_s = None
        
        # Connect to serial port
        try:
            self.ser = serial.Serial(port, baudrate, timeout=1)
            print(f"Connected to {port} at {baudrate} baud")
        except serial.SerialException as e:
            print(f"Error opening serial port: {e}")
            sys.exit(1)
        
        # Prepare CSV file if specified
        self.csv_file = None
        self.csv_writer = None
        if output_file:
            self.csv_file = open(output_file, 'w', newline='')
            self.csv_writer = csv.writer(self.csv_file)
            # Write enhanced header with fault text columns
            header = ['Time_s', 'TC1_C', 'TC2_C', 'TC3_C', 'TC4_C', 'TC5_C', 'TC6_C', 'TC7_C', 'TC8_C',
                     'F1_Code', 'F2_Code', 'F3_Code', 'F4_Code', 'F5_Code', 'F6_Code', 'F7_Code', 'F8_Code',
                     'F1_Text', 'F2_Text', 'F3_Text', 'F4_Text', 'F5_Text', 'F6_Text', 'F7_Text', 'F8_Text']
            self.csv_writer.writerow(header)
            print(f"Logging to: {output_file}")
        
        # Setup plotting if enabled
        if self.plot_enabled:
            self.setup_plot()
    
    def decode_fault(self, fault_code):
        """Decode numeric fault code to human-readable text"""
        return FAULT_CODES.get(fault_code, f"Unknown ({fault_code})")
    
    def format_timestamp(self, seconds):
        """Format seconds into human-readable DD:HH:MM:SS.mmm format"""
        total_ms = int(seconds * 1000)
        ms = total_ms % 1000
        total_seconds = total_ms // 1000
        
        days = total_seconds // 86400
        hours = (total_seconds % 86400) // 3600
        minutes = (total_seconds % 3600) // 60
        secs = total_seconds % 60
        
        if days > 0:
            return f"{days:02d}:{hours:02d}:{minutes:02d}:{secs:02d}.{ms:03d}"
        elif hours > 0:
            return f"{hours:02d}:{minutes:02d}:{secs:02d}.{ms:03d}"
        else:
            return f"{minutes:02d}:{secs:02d}.{ms:03d}"
    
    def handle_timestamp(self, raw_timestamp_ms):
        """Handle timestamp with rollover detection and conversion to seconds"""
        # Detect rollover (timestamp went backwards significantly)
        if raw_timestamp_ms < self.last_raw_timestamp and \
           (self.last_raw_timestamp - raw_timestamp_ms) > (ROLLOVER_THRESHOLD / 2):
            self.rollover_count += 1
            print(f"\n⚠ Timestamp rollover detected! Count: {self.rollover_count}")
        
        self.last_raw_timestamp = raw_timestamp_ms
        
        # Calculate actual timestamp accounting for rollovers
        actual_timestamp_ms = raw_timestamp_ms + (self.rollover_count * ROLLOVER_THRESHOLD)
        
        # Convert to seconds with 2 decimal places
        timestamp_s = actual_timestamp_ms / 1000.0
        
        # Set start time on first reading
        if self.start_time_s is None:
            self.start_time_s = timestamp_s
        
        # Return relative time from start
        return round(timestamp_s - self.start_time_s, 2)
    
    def setup_plot(self):
        """Setup real-time plotting with fault handling"""
        self.fig, self.ax = plt.subplots(figsize=(14, 7))
        self.ax.set_xlabel('Time (seconds)', fontsize=12)
        self.ax.set_ylabel('Temperature (°C)', fontsize=12)
        self.ax.set_title('Thermocouple Readings (Live)', fontsize=14, fontweight='bold')
        self.ax.grid(True, alpha=0.3, linestyle='--')
        
        # Data buffers (keep last 200 points for better visibility)
        self.max_points = 200
        self.time_data = deque(maxlen=self.max_points)
        self.temp_data = [deque(maxlen=self.max_points) for _ in range(8)]
        self.fault_data = [deque(maxlen=self.max_points) for _ in range(8)]
        
        # Line objects for each sensor
        self.lines = []
        colors = ['red', 'blue', 'green', 'orange', 'purple', 'brown', 'pink', 'cyan']
        for i in range(8):
            line, = self.ax.plot([], [], label=f'TC{i+1}', color=colors[i], 
                               linewidth=2, marker='o', markersize=3, alpha=0.8)
            self.lines.append(line)
        
        self.ax.legend(loc='upper right', fontsize=10)
    
    def update_plot(self, timestamp_s, temperatures, faults):
        """Update plot with new data, excluding faulted sensors"""
        self.time_data.append(timestamp_s)
        
        for i in range(8):
            self.temp_data[i].append(temperatures[i])
            self.fault_data[i].append(faults[i])
        
        # Update line data, filtering out faulted readings
        valid_temps = []
        for i, line in enumerate(self.lines):
            # Filter out points where fault != 0
            valid_times = []
            valid_readings = []
            
            for t, temp, fault in zip(self.time_data, self.temp_data[i], self.fault_data[i]):
                if fault == 0:  # Only plot when no fault
                    valid_times.append(t)
                    valid_readings.append(temp)
                    valid_temps.append(temp)
            
            line.set_data(valid_times, valid_readings)
        
        # Adjust axes intelligently - CRITICAL: Do this every update!
        if len(self.time_data) > 0:
            # X-axis: show last 60 seconds or all data if less
            time_window = 60
            min_time = max(0, timestamp_s - time_window)
            max_time = timestamp_s + 2
            self.ax.set_xlim(min_time, max_time)
            
            # Y-axis: auto-scale based on valid (non-faulted) temps only
            if valid_temps:
                min_temp = min(valid_temps)
                max_temp = max(valid_temps)
                temp_range = max_temp - min_temp
                margin = max(temp_range * 0.15, 5)  # 15% margin or 5°C minimum
                self.ax.set_ylim(min_temp - margin, max_temp + margin)
            else:
                # No valid temps, use default range
                self.ax.set_ylim(0, 100)
        
        # Force figure to redraw (important for axis updates)
        self.fig.canvas.draw_idle()
        self.fig.canvas.flush_events()
        
        return self.lines
    
    def process_line(self, line):
        """Process a single CSV line with fault decoding"""
        line = line.strip()
        
        # Skip empty lines
        if not line:
            return
        
        # Skip header lines
        if 'TC1' in line or 'ms' in line:
            return
        
        try:
            parts = line.split(',')
            if len(parts) >= 17:  # timestamp + 8 temps + 8 faults
                # Parse data
                raw_timestamp_ms = int(parts[0])
                timestamp_s = self.handle_timestamp(raw_timestamp_ms)
                temperatures = [float(parts[i]) for i in range(1, 9)]
                faults = [int(parts[i]) for i in range(9, 17)]
                
                # Decode faults to text
                fault_texts = [self.decode_fault(f) for f in faults]
                
                # Format output line with seconds timestamp and decoded faults
                output_parts = [f"{timestamp_s:.2f}"] + \
                              [f"{temp:.2f}" for temp in temperatures] + \
                              [str(f) for f in faults] + \
                              fault_texts
                
                # Print to console with fault highlights and human-readable time
                fault_indicators = []
                for i, (fault, text) in enumerate(zip(faults, fault_texts)):
                    if fault != 0:
                        fault_indicators.append(f"TC{i+1}={text}")
                
                # Format timestamp for display
                time_display = self.format_timestamp(timestamp_s)
                
                # Build temperature display WITH TC labels for readability
                temp_display = " ".join([f"TC{i+1}:{temperatures[i]:5.2f}" for i in range(8)])
                
                status = " | FAULTS: " + ", ".join(fault_indicators) if fault_indicators else ""
                print(f"[{time_display}] {temp_display}{status}")
                
                # Write to CSV file with NUMERIC timestamp and NO labels (clean data)
                if self.csv_writer:
                    self.csv_writer.writerow(output_parts)
                    self.csv_file.flush()
                
                # Update plot if enabled
                if self.plot_enabled:
                    self.update_plot(timestamp_s, temperatures, faults)
                    
        except (ValueError, IndexError) as e:
            # Skip malformed lines
            pass
    
    def run(self):
        """Main logger loop"""
        print("\n" + "="*90)
        print("Thermocouple Data Logger - Enhanced Version")
        print("="*90)
        print(f"Timestamp rollover period: ~49.7 days (2^32 ms)")
        print(f"Console shows: DD:HH:MM:SS.mmm (human-readable)")
        print(f"CSV contains: Numeric seconds (easy analysis)")
        print(f"Press Ctrl+C to stop")
        print("="*90)
        print("[Time...........]   TC1      TC2      TC3      TC4      TC5      TC6      TC7      TC8")
        print("-"*90)
        
        try:
            if self.plot_enabled:
                # Use matplotlib animation for live plotting
                def animate(frame):
                    if self.ser.in_waiting:
                        line = self.ser.readline().decode('utf-8', errors='ignore')
                        self.process_line(line)
                    return self.lines
                
                # Disable blit to allow axis updates, use 100ms interval for smooth updates
                ani = animation.FuncAnimation(
                    self.fig, animate, interval=100, blit=False, cache_frame_data=False
                )
                plt.show()
            else:
                # Simple logging without plotting
                while True:
                    if self.ser.in_waiting:
                        line = self.ser.readline().decode('utf-8', errors='ignore')
                        self.process_line(line)
                    time.sleep(0.01)
        
        except KeyboardInterrupt:
            print("\n" + "="*90)
            print("Stopped by user")
            if self.rollover_count > 0:
                print(f"Total timestamp rollovers detected: {self.rollover_count}")
            print("="*90)
        
        finally:
            self.cleanup()
    
    def cleanup(self):
        """Cleanup resources"""
        if self.ser and self.ser.is_open:
            self.ser.close()
            print("Serial port closed")
        
        if self.csv_file:
            self.csv_file.close()
            print(f"CSV file closed: {self.output_file}")


def main():
    parser = argparse.ArgumentParser(
        description='Log and visualize thermocouple data from STM32'
    )
    parser.add_argument(
        '--port', '-p',
        default='COM4',
        help='Serial port (default: COM4)'
    )
    parser.add_argument(
        '--baudrate', '-b',
        type=int,
        default=115200,
        help='Baud rate (default: 115200)'
    )
    parser.add_argument(
        '--output', '-o',
        help='Output CSV file (optional)'
    )
    parser.add_argument(
        '--plot',
        action='store_true',
        help='Enable real-time plotting (requires matplotlib)'
    )
    
    args = parser.parse_args()
    
    # Validate plotting option
    if args.plot and not PLOTTING_AVAILABLE:
        print("Error: Plotting requested but matplotlib is not installed.")
        print("Install with: pip install matplotlib numpy")
        sys.exit(1)
    
    # Create and run logger
    logger = ThermocoupleLogger(
        port=args.port,
        baudrate=args.baudrate,
        output_file=args.output,
        plot=args.plot
    )
    
    logger.run()


if __name__ == '__main__':
    main()
