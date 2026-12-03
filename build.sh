#!/bin/bash
set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

# Platform-specific build directory structure
BUILD_DIR="${SCRIPT_DIR}/build/linux"
BUILD_VENV="${BUILD_DIR}/.venv"
PYTHON_PATH="${BUILD_VENV}/bin/python"
DIST_PATH="${BUILD_DIR}/dist"

# Create build directory if it doesn't exist
mkdir -p "$BUILD_DIR"

# Create virtual environment if it doesn't exist
if [ ! -f "$PYTHON_PATH" ]; then
    echo "[*] Creating build virtual environment at $BUILD_VENV..."
    python3 -m venv "$BUILD_VENV"
fi

# Upgrade pip
echo "[*] Upgrading pip..."
"$PYTHON_PATH" -m pip install --upgrade pip

# Install build requirements
echo "[*] Installing build requirements..."
"$PYTHON_PATH" -m pip install -r requirements-build.txt

# Create temporary build directory
BUILD_WORK_PATH=$(mktemp -d)
trap "rm -rf $BUILD_WORK_PATH" EXIT

echo "[*] Building MerakiLookup executable..."
"$PYTHON_PATH" -m PyInstaller \
    --noconfirm \
    --clean \
    --onefile \
    --console \
    --name MerakiLookup \
    --workpath "$BUILD_WORK_PATH" \
    --specpath "$BUILD_WORK_PATH" \
    --distpath "$DIST_PATH" \
    --collect-all meraki \
    --collect-all keyring \
    --copy-metadata keyring \
    meraki_lookup.py

echo ""
echo "========================================"
echo "✅ Build complete: $DIST_PATH/MerakiLookup"
echo "========================================"
