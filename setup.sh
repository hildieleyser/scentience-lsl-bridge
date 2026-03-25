#!/usr/bin/env bash
# ─────────────────────────────────────────────────────────────────────────────
# Scentience LSL Bridge — One-step setup for SUSE Linux / Raspberry Pi
# ─────────────────────────────────────────────────────────────────────────────
set -euo pipefail

echo "══════════════════════════════════════════════════════════════"
echo "  Scentience LSL Bridge — Setup"
echo "══════════════════════════════════════════════════════════════"

# ── Detect package manager ───────────────────────────────────────────────────
if command -v zypper &>/dev/null; then
    PM="zypper"
elif command -v apt-get &>/dev/null; then
    PM="apt"
else
    echo "[!] No supported package manager found (zypper or apt)."
    echo "    Install Python 3.9+, pip, and bluetooth dev libs manually."
    PM="none"
fi

# ── Install system dependencies ──────────────────────────────────────────────
install_deps() {
    echo "[*] Installing system dependencies via $PM..."
    if [ "$PM" = "zypper" ]; then
        sudo zypper refresh
        sudo zypper install -y python3 python3-pip python3-devel \
            bluez bluez-devel libglib-2_0-0 glib2-devel
        sudo systemctl enable --now bluetooth
    elif [ "$PM" = "apt" ]; then
        sudo apt-get update
        sudo apt-get install -y python3 python3-pip python3-venv python3-dev \
            bluetooth bluez libbluetooth-dev libglib2.0-dev
        sudo systemctl enable --now bluetooth
    fi
}

if [ "$PM" != "none" ]; then
    install_deps
fi

# ── Create virtual environment ───────────────────────────────────────────────
VENV_DIR="$(cd "$(dirname "$0")" && pwd)/.venv"

if [ ! -d "$VENV_DIR" ]; then
    echo "[*] Creating virtual environment at $VENV_DIR"
    python3 -m venv "$VENV_DIR"
fi

source "$VENV_DIR/bin/activate"

# ── Install the package ─────────────────────────────────────────────────────
echo "[*] Installing scentience-lsl-bridge and dependencies..."
pip install --upgrade pip
pip install -e "$(cd "$(dirname "$0")" && pwd)"

echo ""
echo "══════════════════════════════════════════════════════════════"
echo "  Setup complete!"
echo ""
echo "  Activate the environment:"
echo "    source $VENV_DIR/bin/activate"
echo ""
echo "  Run the bridge:"
echo "    scentience-lsl --api-key YOUR_KEY"
echo ""
echo "  Or with a specific device:"
echo "    scentience-lsl --api-key YOUR_KEY --device-uid SCN001"
echo ""
echo "  Single sample (test connection):"
echo "    scentience-lsl --api-key YOUR_KEY --mode sample"
echo "══════════════════════════════════════════════════════════════"
