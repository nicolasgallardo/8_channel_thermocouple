# Thermocouple Data Logger - User Manual

## Quick Start

Connect your device to your computer via USB and run:

```bash
python thermocouple_logger.py --port COM4
```

Replace `COM4` with your serial port (check Device Manager on Windows, or use `/dev/ttyUSB0` on Linux/Mac).

---

## What You'll See

### Real-Time Console Display

```
==================================================================================
Thermocouple Data Logger - Enhanced Version
==================================================================================
[Time...........]   TC1      TC2      TC3      TC4      TC5      TC6      TC7      TC8
----------------------------------------------------------------------------------
[00:00.500]       TC1:16.75 TC2:16.75 TC3:17.25 TC4:17.00 TC5:16.75 TC6:17.00 TC7:16.75 TC8:16.75
[00:01.000]       TC1:16.75 TC2:17.00 TC3:17.25 TC4:17.00 TC5:16.50 TC6:17.00 TC7:17.00 TC8:16.75
[00:05.500]       TC1:23.50 TC2:23.75 TC3:24.00 TC4:23.25 TC5:23.50 TC6:24.00 TC7:23.75 TC8:23.50
```

**Reading the Display:**
- **Time:** Elapsed time in `MM:SS.mmm` (minutes:seconds.milliseconds) format
  - After 1 hour: `HH:MM:SS.mmm`
  - After 1 day: `DD:HH:MM:SS.mmm`
- **TC1-TC8:** Temperature readings in degrees Celsius (°C)
- **All readings update every 0.5 seconds**

### When Sensors Have Problems

```
[00:01.000]  TC1:16.75 TC2:17.00 TC3:17.25 TC4:17.00 TC5:16.50 TC6:17.00 TC7:17.00 TC8:16.75 | FAULTS: TC3=Open Circuit
```

**Fault Types:**
- **Open Circuit** - Sensor is disconnected or damaged
- **Short to GND** - Sensor wires are touching ground
- **Short to VCC** - Sensor wires are touching power

---

## Usage Options

### 1. Monitor Only (Console Display)
```bash
python thermocouple_logger.py --port COM4
```
View temperatures in real-time on screen.

### 2. Save Data to File
```bash
python thermocouple_logger.py --port COM4 --output mydata.csv
```
Saves all data to `mydata.csv` for later analysis.

### 3. Live Graph
```bash
python thermocouple_logger.py --port COM4 --plot
```
Opens a live graph window showing temperature trends.

### 4. Save Data AND Show Graph
```bash
python thermocouple_logger.py --port COM4 --output mydata.csv --plot
```
Saves data to file while displaying live graph.

---

## Understanding Your Data File

When you save data with `--output`, you'll get a CSV file that opens in Excel:

| Time_s | TC1_C | TC2_C | TC3_C | ... | F1_Code | F1_Text |
|--------|-------|-------|-------|-----|---------|---------|
| 0.50   | 16.75 | 16.75 | 17.25 | ... | 0       | OK      |
| 1.00   | 16.75 | 17.00 | 17.25 | ... | 0       | OK      |
| 1.50   | 17.00 | 16.75 | 17.25 | ... | 9       | Open Circuit |

**Column Guide:**
- **Time_s:** Elapsed time in seconds (decimal)
- **TC1_C through TC8_C:** Temperature in °C for each sensor
- **F1_Code through F8_Code:** Fault code number (0 = OK)
- **F1_Text through F8_Text:** Fault description in plain English

**Using in Excel:**
- Plot temperature vs time: Select `Time_s` and `TC1_C` columns → Insert Chart
- Filter good readings: `=IF(F1_Text="OK", TC1_C, "")`
- Convert to minutes: `=Time_s/60`
- Average temperature: `=AVERAGE(TC1_C:TC1_C)`

---

## Live Graph Window

When using `--plot`, a graph window opens showing:
- **X-axis:** Time in seconds
- **Y-axis:** Temperature in °C
- **8 colored lines:** One for each thermocouple (TC1-TC8)
- **Auto-scrolling:** Shows the last 60 seconds of data
- **Smart scaling:** Faulted sensors are hidden automatically

**Graph automatically:**
- Excludes disconnected sensors
- Adjusts temperature range
- Scrolls to show recent data

---

## Common Tasks

### Find Your Serial Port

**Windows:**
1. Open Device Manager
2. Look under "Ports (COM & LPT)"
3. Note the COM number (e.g., COM4)

**Mac:**
```bash
ls /dev/tty.*
```
Look for `/dev/tty.usbserial-XXXX`

**Linux:**
```bash
ls /dev/ttyUSB*
```
Usually `/dev/ttyUSB0`

### Stop the Logger
Press **Ctrl+C** (or **Cmd+C** on Mac)

### Change Sample Rate
Not adjustable in the logger app - set on the device (currently 0.5 seconds).

---

## Troubleshooting

### "Error opening serial port"
- **Check:** Is the device plugged in?
- **Check:** Is the correct port specified?
- **Check:** Is another program using the port? (Close other serial terminals)
- **Windows:** Try unplugging and reconnecting the USB cable

### "No data appearing"
- **Check:** Device is powered on and running
- **Check:** Correct baud rate (should be 115200)
- **Try:** Unplug and reconnect the USB cable

### "Sensor shows Open Circuit"
- **Check:** Thermocouple is properly connected
- **Check:** Wires are not broken
- **Check:** Connector is seated fully

### "Graph not updating"
- **Check:** `matplotlib` is installed: `pip install matplotlib`
- **Try:** Close and restart with `--plot` option

### "Temperature reading backward" (goes down when heated)
- **Fix:** Thermocouple wires are reversed - swap T+ and T- connections

---

## Installation

### First Time Setup

**Install Python 3.7 or newer** (if not already installed)
- Download from: https://www.python.org/downloads/

**Install required packages:**
```bash
pip install pyserial
```

**For graphing (optional):**
```bash
pip install matplotlib numpy
```

**Download the logger:**
Save `thermocouple_logger.py` to your computer.

---

## Command Reference

```bash
python thermocouple_logger.py [OPTIONS]
```

**Options:**

| Option | Description | Example |
|--------|-------------|---------|
| `--port` or `-p` | Serial port name | `--port COM4` |
| `--output` or `-o` | Save data to CSV file | `--output data.csv` |
| `--plot` | Show live graph | `--plot` |
| `--baudrate` or `-b` | Serial speed (default: 115200) | `--baudrate 115200` |

**Examples:**

```bash
# Basic monitoring
python thermocouple_logger.py --port COM4

# Save to file
python thermocouple_logger.py --port COM4 --output experiment1.csv

# Live graph
python thermocouple_logger.py --port COM4 --plot

# Everything
python thermocouple_logger.py --port COM4 --output data.csv --plot
```

---

## Tips & Best Practices

### For Experiments
✅ Use `--output` to save your data - you can't recover console output later
✅ Name files descriptively: `experiment_date_condition.csv`
✅ Start logging BEFORE beginning your experiment

### For Monitoring
✅ Use `--plot` to watch trends in real-time
✅ Faulted sensors automatically hide - check console for error messages
✅ Graph shows last 60 seconds - older data is in the CSV file

### For Analysis
✅ Open CSV files in Excel, Google Sheets, or Python
✅ Filter by fault status to exclude bad readings
✅ Time is in seconds - divide by 60 for minutes, 3600 for hours

### Data File Management
✅ CSV files are ~100 bytes per reading
✅ At 0.5s rate: ~8.6 MB per day
✅ Close other programs accessing the port before starting

---

## Technical Specifications

| Specification | Value |
|---------------|-------|
| Number of Sensors | 8 (TC1 through TC8) |
| Sample Rate | Every 0.5 seconds |
| Temperature Units | Celsius (°C) |
| Temperature Precision | 0.25°C |
| Timestamp Precision | 1 millisecond |
| Maximum Run Time | 49+ days (auto rollover handling) |
| Serial Speed | 115200 baud |
| Data Format | CSV (comma-separated values) |

---

## Support

### Getting Help

**Check the fault messages:**
Most issues are shown in the console (Open Circuit, Short to GND, etc.)

**Verify connections:**
- USB cable connected
- Device powered on
- Thermocouples properly attached

**Common fixes:**
- Unplug and reconnect USB
- Close other serial programs
- Check Device Manager for port number
- Restart the logger application

---

## Quick Reference Card

```
START LOGGER:
python thermocouple_logger.py --port COM4

SAVE DATA:
python thermocouple_logger.py --port COM4 --output mydata.csv

SHOW GRAPH:
python thermocouple_logger.py --port COM4 --plot

STOP LOGGER:
Press Ctrl+C

FAULT CODES:
0 = OK (no fault)
9 = Open Circuit (disconnected)
10 = Short to GND
12 = Short to VCC
```

---

**Version:** Enhanced v2.0  
**Compatible with:** Windows, Mac, Linux  
**Python Version:** 3.7+  
**License:** For use with authorized thermocouple measurement devices
