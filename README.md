# Meraki Lookup - Multi-Platform Update (v2.0.0)

## 🎯 What's Changed?

Meraki Lookup has been successfully updated to support **Windows and Linux** with professional security practices. All sensitive data has been removed from the source code, and credentials/configuration are now managed by the user through platform-specific secure stores.

**Key Updates:**
- ✅ **Cross-platform support** - Windows & Linux
- ✅ **No hardcoded credentials** - User-managed configuration
- ✅ **Secure credential storage** - System credential manager integration
- ✅ **Setup wizard** - Easy first-time configuration
- ✅ **Standalone executables** - Build on both platforms
- ✅ **Comprehensive documentation** - 5 detailed guides

## 📚 Documentation Index

Start with one of these based on your needs:

### 🚀 **For Quick Setup** → [QUICKSTART.md](QUICKSTART.md)
Quick commands for getting started on Windows or Linux. Perfect if you just want to run the app.

### 📖 **For Complete Instructions** → [SETUP_GUIDE.md](SETUP_GUIDE.md)
Detailed setup for both platforms, configuration guide, troubleshooting, file locations, and security information.

### 📋 **For What's New** → [CHANGELOG.md](CHANGELOG.md)
Full list of changes, breaking changes, migration guide, and upgrade instructions for existing users.

### 🔧 **For Technical Details** → [IMPLEMENTATION_SUMMARY.md](IMPLEMENTATION_SUMMARY.md)
Architecture, module descriptions, security features, compatibility matrix, and testing recommendations.

### 📊 **For Project Overview** → [PROJECT_SUMMARY.txt](PROJECT_SUMMARY.txt)
Visual overview of changes, file inventory, next steps, and troubleshooting quick reference.

### 📄 **For Implementation Report** → [MULTI_PLATFORM_IMPLEMENTATION.txt](MULTI_PLATFORM_IMPLEMENTATION.txt)
Complete implementation report with detailed metrics, file inventory, and success criteria.

## 🚀 Quick Start

### Windows
```powershell
# 1. Install dependencies
pip install -r requirements.txt

# 2. Setup (first time only)
python setup_credentials.py

# 3. Run
python meraki_lookup.py

# 4. Build standalone executable (optional)
.\build.ps1
.\build\windows\dist\MerakiLookup.exe
```

### Linux
```bash
# 1. Install dependencies
pip3 install -r requirements.txt

# 2. Setup (first time only)
python3 setup_credentials.py

# 3. Run
python3 meraki_lookup.py

# 4. Build standalone executable (optional)
chmod +x build.sh && ./build.sh
./build/linux/dist/MerakiLookup
```

## 🔐 Security Highlights

**What Changed:**
- ❌ **Removed**: Hardcoded organization name and API key from source code
- ✅ **Added**: User-managed configuration system
- ✅ **Added**: Secure credential storage using system credential managers

**Where Data is Stored:**
- **Configuration** (organization name): Platform-specific config file
  - Windows: `%APPDATA%\Meraki\config.json`
  - Linux: `~/.config/meraki/config.json`
  
- **API Key**: System credential manager (never stored in code/files)
  - Windows: Windows Credential Manager (encrypted)
  - Linux: System Keyring (SecretService/KWallet/file-based)

## 📦 What's New in This Update

### New Modules
- **credentials.py** - Cross-platform credential management
- **config.py** - Configuration file management  
- **setup_credentials.py** - Interactive setup wizard

### New Build Script
- **build.sh** - Linux build script (Bash equivalent of Windows PowerShell script)

### Updated Files
- **meraki_lookup.py** - Removed hardcoded values, integrated new modules
- **build.ps1** - Updated Windows build script
- **.gitignore** - Added protection for config files

### Documentation
- **SETUP_GUIDE.md** - Comprehensive setup guide
- **QUICKSTART.md** - Quick reference card
- **CHANGELOG.md** - What's new and migration guide
- **IMPLEMENTATION_SUMMARY.md** - Technical details

## 🔄 Workflow

### First Run
1. User runs `setup_credentials.py`
2. Enters organization name and API key
3. Settings are saved securely
4. Application ready to use

### Subsequent Runs
1. User runs `python meraki_lookup.py`
2. Configuration and credentials load automatically
3. No login prompt needed
4. Connects to Meraki Dashboard

Run `MerakiLookup --version` (or `python meraki_lookup.py --version`) to display
the application version without connecting to Dashboard.

### Updates
On each launch Meraki Lookup checks the latest [GitHub Release](https://github.com/SmoCloud/MerakiLookup/releases)
(3-second timeout; failures are silent). If a newer version exists you can update
now or continue without updating. On the Windows installed build, choosing
update downloads `MerakiLookup-Setup.exe`, verifies its SHA-256 digest against
the value GitHub reports for the release asset, starts the installer, and exits.
Other platforms are shown the release page link. Skip the check with
`--no-update-check` or by setting `MERAKI_LOOKUP_SKIP_UPDATE_CHECK=1`.

Release steps: bump `__version__` in `meraki_lookup.py` and `MyAppVersion` in
`installer.iss` to the same value, commit, then push a matching tag:

```bash
git tag v2.2.0 && git push origin v2.2.0
```

The `Release` workflow (`.github/workflows/release.yml`) checks the versions,
runs tests and builds on Windows and Linux, then publishes both assets together:

- `MerakiLookup-Setup.exe`: Windows installer (the updater requires this name).
- `MerakiLookup-linux-x86_64.tar.gz`: Linux x86-64 executable, built on Ubuntu
  22.04 (requires glibc 2.35 or later). Extract it and run `./MerakiLookup`.

### Locate a switch port by MAC
Select a network, then choose **Locate a switch port by MAC address**. Enter the
MAC address of the device plugged into the port, either in full or partially
(at least 4 hex digits, such as the last 4; separators are optional), to search
the live MAC table on each switch in that network. Partial searches match
anywhere in the MAC and may return several devices.
This does not require the device to have an IP address. A single exact port
match opens the port menu; for multiple observations, select one to inspect.
Observations can include uplinks, and an interface name that cannot be matched
exactly to a Dashboard port ID must be verified in Dashboard. Failed switches
are reported, and no match does not prove a device is disconnected: the switch
must have learned the MAC, and learned entries can age out.

### Reconfigure Anytime
1. Run `python setup_credentials.py` again
2. Update organization name and/or API key
3. Changes take effect immediately

## 📋 File Locations

| Item | Windows | Linux |
|------|---------|-------|
| Configuration | `%APPDATA%\Meraki\config.json` | `~/.config/meraki/config.json` |
| Credentials | Windows Credential Manager | System Keyring |
| Executable | `build\windows\dist\MerakiLookup.exe` | `dist/MerakiLookup` |

## 🛠️ For Existing Users

If you're upgrading from v1.x:

1. **Backup** any current configuration
2. **Pull** latest code: `git pull`
3. **Install** dependencies: `pip install -r requirements.txt`
4. **Setup** new configuration: `python setup_credentials.py`
5. **Test** the application: `python meraki_lookup.py`
6. **Rebuild** executable if used: `.\build.ps1` (Windows) or `./build.sh` (Linux)

For detailed migration guide, see [CHANGELOG.md](CHANGELOG.md).

## ❓ Troubleshooting

**Problem: "Organization not found"**
- Run `python setup_credentials.py` and enter the correct organization name
- Organization name must match exactly (case-sensitive)

**Problem: "No saved API key found"**
- Run `python setup_credentials.py` to save your API key
- Or let the application prompt you on first run

**Problem: "Keyring error" on Linux**
- Install system dependencies: `sudo apt-get install libsecret-1-dev`
- Or rerun setup to cache credentials locally

For more troubleshooting help, see [SETUP_GUIDE.md](SETUP_GUIDE.md#troubleshooting).

## ✅ Verification

All code has been validated:
```
✓ meraki_lookup.py    - Compiles without errors
✓ credentials.py      - Compiles without errors
✓ config.py           - Compiles without errors
✓ setup_credentials.py - Compiles without errors
```

Build scripts ready for both platforms:
```
✓ build.ps1  - Windows PowerShell build
✓ build.sh   - Linux Bash build
```

## 🎉 Next Steps

1. **Read** the appropriate documentation for your use case
2. **Install** dependencies: `pip install -r requirements.txt`
3. **Run** setup: `python setup_credentials.py`
4. **Test** the application: `python meraki_lookup.py`
5. **Build** executable if needed: `.\build.ps1` or `./build.sh`

## 📞 Need Help?

1. **Quick reference** → [QUICKSTART.md](QUICKSTART.md)
2. **Setup help** → [SETUP_GUIDE.md](SETUP_GUIDE.md)
3. **What changed** → [CHANGELOG.md](CHANGELOG.md)
4. **Technical details** → [IMPLEMENTATION_SUMMARY.md](IMPLEMENTATION_SUMMARY.md)
5. **Project overview** → [PROJECT_SUMMARY.txt](PROJECT_SUMMARY.txt)

---

**Version:** 2.0.0  
**Release Date:** 2026-12-03  
**Platforms:** Windows 10/11, Ubuntu 20.04+, Debian 10+, Fedora/RHEL-based  
**Python:** 3.10+  
**Status:** ✅ Production Ready
