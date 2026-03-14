# Jellyfish Motor Controller - Setup Guide

## What's New

Your Arduino code now supports:
- **Dynamic parameter adjustment** - Change all motion parameters from the GUI
- **JOG command** - Move the motor by a specific number of steps
- **Parameter queries** - Request current parameters anytime with `?`

The Python PyQt5 GUI provides:
- Real-time parameter control with sliders and spinboxes
- Serial port auto-detection
- Live feedback from Arduino
- GO, JOG, and STOP buttons

## Installation

### 1. Install PyQt5 (One-time setup)

Open PowerShell and run:
```powershell
pip install PyQt5 pyserial
```

### 2. Upload Arduino Code

1. In VS Code, click **PIO** → **pro_mini** → **Upload**
2. Wait for the upload to complete
3. Open the Serial Monitor to verify it shows "System Ready"

### 3. Run the GUI

In PowerShell, navigate to your project folder and run:
```powershell
python jellyfish_controller.py
```

Or make it executable:
```powershell
python .\jellyfish_controller.py
```

## How to Use

1. **Connect**: 
   - Select COM3 from the dropdown
   - Click "Connect"
   - Wait for "Connected" status and see the current parameters

2. **Adjust Parameters**:
   - Use sliders or spinboxes to adjust values
   - Changes are sent to Arduino in real-time
   - Feedback appears in the right panel

3. **Control Motion**:
   - Set **Cycles** spinbox (how many dip-snap-drift sequences)
   - Click **▶ GO** to start
   - Click **↗ JOG** to move by jog steps
   - Click **⏹ STOP** for emergency stop

4. **Monitor**:
   - Serial feedback appears in the right panel
   - Parameter updates confirm values are set

## Serial Commands (Manual)

If you want to use the serial monitor directly:
- `G5` → Run 5 cycles
- `JOG100` → Move 100 steps
- `S` → Stop
- `P:DIP:-800` → Set dip position to -800
- `P:HIGH:4000` → Set high position to 4000
- `?` → Request current parameters

## Troubleshooting

**"No ports found"**
- Check Device Manager (Devices and Printers)
- Verify Arduino is plugged in
- Try a different USB port
- Reinstall CH340 drivers if needed

**"Connection failed"**
- Make sure Arduino code is uploaded
- Close any other serial monitor windows
- Try selecting a different COM port

**GUI doesn't respond**
- Check PowerShell for error messages
- Make sure PyQt5 is installed: `pip list | grep PyQt5`

**Serial feedback is empty**
- Click "Connect" again
- The Arduino might need a reset (press the reset button)
