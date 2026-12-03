# Meraki Lookup - Multi-Platform Setup Guide

This guide explains how to set up and use Meraki Lookup on Windows and Linux.

## Overview

Meraki Lookup is a CLI tool that provides easy access to Meraki Dashboard features. With the new multi-platform update:

- **No hardcoded credentials** - Your API key is never stored in the code
- **Secure credential storage** - Uses your system's credential manager
- **User configuration** - Organize name is stored in a config file
- **Cross-platform support** - Works on Windows and Linux

## Prerequisites

- Python 3.10 or later
- pip package manager

## Installation

### Windows

#### Option 1: Standalone Executable (Recommended)

1. Run the build script to create `build\windows\dist\MerakiLookup.exe`:
   ```powershell
   .\build.ps1
   ```

2. Run the setup:
   ```powershell
   python .\setup_credentials.py
   ```

3. Run the application:
   ```powershell
   .\build\windows\dist\MerakiLookup.exe
   ```

#### Option 2: From Source

1. Install dependencies:
   ```powershell
   pip install -r requirements.txt
   ```

2. Run the setup:
   ```powershell
   python setup_credentials.py
   ```

3. Run the application:
   ```powershell
   python meraki_lookup.py
   ```

### Linux

1. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

2. Run the setup:
   ```bash
   python3 setup_credentials.py
   ```

3. Run the application:
   ```bash
   python3 meraki_lookup.py
   ```

#### Optional: Create Standalone Executable

```bash
chmod +x build.sh
./build.sh
# Then run: ./dist/MerakiLookup
```

## Configuration

### Initial Setup

When you first run Meraki Lookup, you'll be prompted to configure your organization:

1. **Organization Name**: Enter your Meraki organization name exactly as it appears in your dashboard
2. **API Key**: Enter your Meraki Dashboard API key (securely stored)

The setup process will:
- Save your organization name to a config file at:
  - **Windows**: `%APPDATA%\Meraki\config.json`
  - **Linux**: `~/.config/meraki/config.json` (or `$XDG_CONFIG_HOME/meraki/config.json`)
- Save your API key to your system's credential manager:
  - **Windows**: Windows Credential Manager
  - **Linux**: KeyRing (SecretService/KWallet preferred, or file-based fallback)

### Reconfiguring

To change your configuration or API key:

#### Windows
```powershell
python setup_credentials.py
```

#### Linux
```bash
python3 setup_credentials.py
```

## Credential Security

### How Your API Key is Stored

**Windows:**
- Encrypted in Windows Credential Manager
- Stored per Windows user account
- Cannot be accessed by other user accounts on the same machine

**Linux:**
- Stored in your system's keyring service
- Options: SecretService (GNOME), KWallet (KDE), or encrypted file storage
- Requires your system password to access on first use

### Manual Credential Management

#### Reset Stored Credentials

**Windows:** Use Windows Credential Manager
1. Press `Win+R`, type `credential manager`
2. Find "MerakiLookup" in Windows Credentials
3. Click edit or remove to update/delete

**Linux:** Use `keyring` command-line tool
```bash
# List stored credentials
keyring --list-backends

# Delete credentials
python3 -c "import keyring; keyring.delete_password('MerakiLookup', '<username>')"
```

## Usage

Once configured, simply run:

**Windows:**
```powershell
.\build\windows\dist\MerakiLookup.exe
# or
python meraki_lookup.py
```

**Linux:**
```bash
./dist/MerakiLookup
# or
python3 meraki_lookup.py
```

The application will:
1. Load your saved organization name from config
2. Retrieve your API key from credential storage
3. Connect to Meraki Dashboard
4. Present the interactive menu

## Troubleshooting

### "No saved Meraki API key found"

This means your API key hasn't been saved to your system's credential manager. Run the setup script again:

**Windows:**
```powershell
python setup_credentials.py
```

**Linux:**
```bash
python3 setup_credentials.py
```

### "Organization not found"

The organization name in your config doesn't match any organization in your Meraki dashboard. The application will show you available organizations. Run setup again and enter the correct name.

### Linux: Keyring errors

If you see keyring-related errors:

1. Install keyring dependencies:
   ```bash
   # For SecretService (GNOME/systemd)
   sudo apt-get install libsecret-1-dev
   
   # For KWallet (KDE)
   sudo apt-get install python3-dbus
   ```

2. Run setup again to re-save credentials with the correct backend

### "An API key is required"

Your API key is missing or invalid. This happens when:
- You declined to save it during setup
- Your credential manager lost the saved key
- The API key is invalid

Run setup again to provide a valid API key.

## File Locations

| Item | Windows | Linux |
|------|---------|-------|
| Config | `%APPDATA%\Meraki\config.json` | `~/.config/meraki/config.json` |
| Credentials | Windows Credential Manager | System Keyring |
| Executable | `build\windows\dist\MerakiLookup.exe` | `dist/MerakiLookup` |

## Building from Source

### Windows
```powershell
# Install build dependencies
pip install -r requirements-build.txt

# Build
.\build.ps1

# Output: build\windows\dist\MerakiLookup.exe
```

### Linux
```bash
# Install build dependencies
pip install -r requirements-build.txt

# Build
chmod +x build.sh
./build.sh

# Output: dist/MerakiLookup
```

## Support

For issues or questions:
1. Run `python setup_credentials.py` to verify your configuration
2. Check that your API key is valid in the Meraki Dashboard
3. Ensure your organization name matches exactly (case-sensitive)

---

**Important**: Never commit your `config.json` or store your API key in the source code. The application is designed to keep sensitive data out of the repository.
