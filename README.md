# Scentience LSL Bridge

Stream data from [Scentience AI](https://scentience.github.io/docs-api/) olfaction sensors to [Lab Streaming Layer (LSL)](https://labstreaminglayer.org/) via Bluetooth Low Energy.

## What it does

Connects to a Scentience olfaction device over BLE and publishes two LSL streams:

| Stream | Channels | Data |
|---|---|---|
| `Scentience_Olfaction` | 14 | CO2, NH3, NO, NO2, CO, C2H5OH, H2, CH4, C3H8, C4H10, H2S, HCHO, SO2, VOC (all PPM) |
| `Scentience_Env` | 6 | Temperature (C), Humidity (%), Pressure (hPa), Battery health/voltage/charge |

## Quick Start (SUSE / Raspberry Pi)

### 1. Clone and run setup

```bash
git clone <this-repo-url>
cd scentience-lsl-bridge
chmod +x setup.sh
./setup.sh
```

The setup script handles everything: system Bluetooth packages, Python venv, and pip dependencies.

### 2. Stream data

```bash
source .venv/bin/activate
scentience-lsl --api-key YOUR_SCENTIENCE_API_KEY
```

That's it. The bridge will discover the nearest Scentience device, connect over BLE, and start pushing data to LSL.

### 3. Verify with LabRecorder or any LSL consumer

The streams `Scentience_Olfaction` and `Scentience_Env` will appear in any LSL-compatible application on the same network.

## Options

```
scentience-lsl --api-key KEY                          # auto-discover, stream
scentience-lsl --api-key KEY --device-uid SCN001      # target specific device
scentience-lsl --api-key KEY --mode sample             # single reading (test)
scentience-lsl --api-key KEY --char-uuid UUID          # custom BLE characteristic
```

## Manual Install (no setup script)

```bash
# System deps (SUSE)
sudo zypper install python3 python3-pip bluez bluez-devel

# System deps (Debian/Raspberry Pi OS)
sudo apt install python3 python3-pip python3-venv bluetooth bluez libbluetooth-dev

# Enable Bluetooth
sudo systemctl enable --now bluetooth

# Python deps
python3 -m venv .venv
source .venv/bin/activate
pip install -e .
```

## Troubleshooting

**BLE permission errors:** Run with `sudo` or add your user to the `bluetooth` group:
```bash
sudo usermod -aG bluetooth $USER
# Log out and back in
```

**No device found:** Make sure the Scentience device is powered on and within BLE range (~10m). Check `bluetoothctl scan on` to verify it's visible.

**SUSE Bluetooth service:** If Bluetooth isn't running:
```bash
sudo systemctl start bluetooth
sudo systemctl enable bluetooth
```

## API Reference

This bridge uses the official [Scentience Python SDK](https://pypi.org/project/scentience/) and the [Scentience BLE API](https://scentience.github.io/docs-api/ble-api). Get your API key from the Scentience developer portal.

## JSON Payload Format (from device)

```json
{
  "UID": "SCN001",
  "TIMESTAMP": "2025-08-29T21:00:00Z",
  "ENV_temperatureC": 23.5,
  "ENV_humidity": 45.0,
  "ENV_pressureHpa": 1013,
  "BATT_health": 98,
  "BATT_v": 4.5,
  "BATT_charge": 83,
  "CO2": 412,
  "NH3": 270,
  "NO": 6.23,
  "NO2": 6.23,
  "CO": 1275,
  "C2H5OH": 409,
  "H2": 152,
  "CH4": 410,
  "C3H8": 917,
  "C4H10": 917,
  "H2S": 2581,
  "HCHO": 2584,
  "SO2": 1261,
  "VOC": 2917
}
```

## License

MIT
