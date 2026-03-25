"""
Scentience AI olfaction sensor -> LSL stream via BLE.

Connects to a Scentience olfaction device over Bluetooth Low Energy (BLE GATT)
using the official Scentience Python SDK and publishes two LSL outlets:

  1. "Scentience_Olfaction" — 14 ch (CO2, NH3, NO, NO2, CO, C2H5OH, H2, CH4,
                                      C3H8, C4H10, H2S, HCHO, SO2, VOC)
  2. "Scentience_Env"      —  6 ch (temperatureC, humidity, pressureHpa,
                                      BATT_health, BATT_v, BATT_charge)

All gas concentrations are in parts-per-million (PPM).
"""

import argparse
import json
import signal
import sys
import time

import pylsl
import scentience as scn

# ── Constants ────────────────────────────────────────────────────────────────

STREAM_NAME_OLFACTION = "Scentience_Olfaction"
STREAM_NAME_ENV       = "Scentience_Env"

OLFACTION_CHANNELS = [
    "CO2", "NH3", "NO", "NO2", "CO", "C2H5OH", "H2",
    "CH4", "C3H8", "C4H10", "H2S", "HCHO", "SO2", "VOC",
]

ENV_CHANNELS = [
    "ENV_temperatureC", "ENV_humidity", "ENV_pressureHpa",
    "BATT_health", "BATT_v", "BATT_charge",
]

DEFAULT_CHAR_UUID = "0000abcd-0000-1000-8000-00805f9b34fb"

# ── Graceful shutdown ────────────────────────────────────────────────────────

_running = True


def _signal_handler(sig, frame):
    global _running
    print("\n[Scentience LSL] Shutting down...")
    _running = False


signal.signal(signal.SIGINT, _signal_handler)
signal.signal(signal.SIGTERM, _signal_handler)

# ── LSL outlet setup ────────────────────────────────────────────────────────


def make_olfaction_outlet(device_uid: str) -> pylsl.StreamOutlet:
    n_ch = len(OLFACTION_CHANNELS)
    info = pylsl.StreamInfo(
        name=STREAM_NAME_OLFACTION,
        type="Olfaction",
        channel_count=n_ch,
        nominal_srate=pylsl.IRREGULAR_RATE,
        channel_format=pylsl.cf_float32,
        source_id=f"scentience_olf_{device_uid}",
    )
    chns = info.desc().append_child("channels")
    for ch_name in OLFACTION_CHANNELS:
        ch = chns.append_child("channel")
        ch.append_child_value("label", ch_name)
        ch.append_child_value("unit", "ppm")
        ch.append_child_value("type", "Olfaction")
    info.desc().append_child_value("manufacturer", "Scentience AI")
    return pylsl.StreamOutlet(info)


def make_env_outlet(device_uid: str) -> pylsl.StreamOutlet:
    n_ch = len(ENV_CHANNELS)
    info = pylsl.StreamInfo(
        name=STREAM_NAME_ENV,
        type="Environment",
        channel_count=n_ch,
        nominal_srate=pylsl.IRREGULAR_RATE,
        channel_format=pylsl.cf_float32,
        source_id=f"scentience_env_{device_uid}",
    )
    chns = info.desc().append_child("channels")
    units = {
        "ENV_temperatureC": "degC", "ENV_humidity": "%", "ENV_pressureHpa": "hPa",
        "BATT_health": "%", "BATT_v": "V", "BATT_charge": "%",
    }
    for ch_name in ENV_CHANNELS:
        ch = chns.append_child("channel")
        ch.append_child_value("label", ch_name)
        ch.append_child_value("unit", units.get(ch_name, ""))
        ch.append_child_value("type", "Environment")
    info.desc().append_child_value("manufacturer", "Scentience AI")
    return pylsl.StreamOutlet(info)


# ── Data parsing ─────────────────────────────────────────────────────────────


def parse_and_push(data: dict, olf_outlet: pylsl.StreamOutlet, env_outlet: pylsl.StreamOutlet):
    ts = pylsl.local_clock()
    olf_sample = [float(data.get(ch, 0.0)) for ch in OLFACTION_CHANNELS]
    olf_outlet.push_sample(olf_sample, ts)
    env_sample = [float(data.get(ch, 0.0)) for ch in ENV_CHANNELS]
    env_outlet.push_sample(env_sample, ts)


# ── Main ─────────────────────────────────────────────────────────────────────


def main():
    parser = argparse.ArgumentParser(
        description="Scentience AI olfaction sensor -> LSL via BLE"
    )
    parser.add_argument(
        "--api-key", required=True,
        help="Scentience developer API key",
    )
    parser.add_argument(
        "--char-uuid", default=DEFAULT_CHAR_UUID,
        help=f"BLE characteristic UUID (default: {DEFAULT_CHAR_UUID})",
    )
    parser.add_argument(
        "--device-uid", default=None,
        help="Device UID / serial number (optional, for multi-device setups)",
    )
    parser.add_argument(
        "--mode", choices=["stream", "sample"], default="stream",
        help="'stream' for continuous, 'sample' for single-shot (default: stream)",
    )
    args = parser.parse_args()

    device_uid = args.device_uid or "SCN_default"

    print(f"[Scentience LSL] Initializing device (key=...{args.api_key[-6:]})")
    device = scn.ScentienceDevice(api_key=args.api_key)

    print(f"[Scentience LSL] Connecting BLE (char_uuid={args.char_uuid})")
    if args.device_uid:
        device.connect_ble(char_uuid=args.char_uuid, device_uid=args.device_uid)
    else:
        device.connect_ble(char_uuid=args.char_uuid)
    print("[Scentience LSL] BLE connected.")

    olf_outlet = make_olfaction_outlet(device_uid)
    env_outlet = make_env_outlet(device_uid)
    print(f"[Scentience LSL] LSL outlets ready:")
    print(f"  -> {STREAM_NAME_OLFACTION} ({len(OLFACTION_CHANNELS)} ch)")
    print(f"  -> {STREAM_NAME_ENV} ({len(ENV_CHANNELS)} ch)")

    sample_count = 0

    def on_data(data: dict):
        nonlocal sample_count
        parse_and_push(data, olf_outlet, env_outlet)
        sample_count += 1
        if sample_count == 1:
            uid = data.get("UID", "?")
            print(f"[Scentience LSL] First sample from {uid}: {list(data.keys())}")
        if sample_count % 50 == 0:
            print(f"[Scentience LSL] {sample_count} samples pushed to LSL")

    if args.mode == "stream":
        print("[Scentience LSL] Starting BLE stream (Ctrl+C to stop)...")
        device.stream_ble(callback=on_data)

        try:
            while _running:
                time.sleep(0.1)
        except KeyboardInterrupt:
            pass

        device.stop_stream()
    else:
        print("[Scentience LSL] Single sample mode...")
        result = device.sample_ble()
        if result:
            on_data(result)
            print(f"[Scentience LSL] Sample: {json.dumps(result, indent=2)}")

    device.disconnect()
    print(f"[Scentience LSL] Done. Total samples: {sample_count}")


if __name__ == "__main__":
    main()
