# Changelog - Multi-Platform Update

## Updates to 2.1.0 - 2026-12-09

- Added an update check on launch against the latest GitHub Release. If a newer
  version exists, the user can update now or continue without updating.
- Added `--no-update-check` and the `MERAKI_LOOKUP_SKIP_UPDATE_CHECK` environment
  variable to skip the check.

## Updates to 2.0.0 - 2026-12-09

- Added a dedicated live switch-port lookup by MAC address, without requiring an IP address
- Added `--version` to display the application version

## [2.0.0] - 2026-12-03

### Major Changes

#### Multi-Platform Support
- Added native support for both Windows and Linux
- Cross-platform credential management using Python `keyring` library
- Platform-specific configuration directories following OS conventions

#### Security Improvements
- **Removed hardcoded credentials** - Organization name and API key no longer in source code
- **Secure credential storage**:
  - Windows: Uses Windows Credential Manager
  - Linux: Uses system keyring (SecretService/KWallet with file-based fallback)
- Added `credentials.py` module for centralized credential management
- Configuration files are user-specific and Git-ignored

#### Configuration Management
- Added `config.py` module for managing user settings
- Organization name is now stored in user configuration, not hardcoded
- Configuration stored in platform-specific locations:
  - Windows: `%APPDATA%\Meraki\config.json`
  - Linux: `~/.config/meraki/config.json`

#### Build System
- Updated Windows build script (`build.ps1`) for new structure
- Added Linux build script (`build.sh`) for creating standalone executables
- Both scripts create PyInstaller binaries with all dependencies

#### User Experience
- Added `setup_credentials.py` - Interactive setup wizard for first-time users
- Automatic organization configuration on first run
- Improved credential error handling
- Cross-platform username detection

### New Files
- `credentials.py` - Credential management module
- `config.py` - Configuration management module
- `setup_credentials.py` - Setup wizard script
- `build.sh` - Linux build script
- `SETUP_GUIDE.md` - Comprehensive setup and configuration guide
- `CHANGELOG.md` - This file

### Modified Files
- `meraki_lookup.py` - Removed hardcoded values, integrated credential/config modules
- `.gitignore` - Added config files and new build artifacts
- `build.ps1` - Updated for new project structure

### Removed
- Hardcoded `ORG_NAME` constant
- Hardcoded `API_KEY_SERVICE` constant
- Windows-only keyring imports

### Dependencies
No new dependencies - `keyring` was already a requirement. The update adds better cross-platform keyring backend support.

### Breaking Changes
- **Configuration Required**: Users must run `setup_credentials.py` on first use
- **Organization Name**: Must be provided via setup (no longer hardcoded)
- **API Key**: Must be entered via setup or will be prompted

### Migration Guide

If you're upgrading from the previous version:

1. Backup any existing configurations
2. Run the setup script:
   - Windows: `python setup_credentials.py`
   - Linux: `python3 setup_credentials.py`
3. When prompted, enter:
   - Your Meraki organization name (from your dashboard)
   - Your Meraki API key (securely stored)
4. Run the application normally

### Upgrade Instructions

#### Windows
```powershell
# Update from source
git pull

# Install any new dependencies
pip install -r requirements.txt

# Run setup
python setup_credentials.py

# Build new executable
.\build.ps1
```

#### Linux
```bash
# Update from source
git pull

# Install any new dependencies
pip3 install -r requirements.txt

# Run setup
python3 setup_credentials.py

# Build new executable (optional)
chmod +x build.sh
./build.sh
```

### Notes
- The application is now fully portable - no credentials in the code
- Each user/machine has their own independent configuration
- Secure credential storage is platform-native and application-independent
- Full backwards compatibility with Meraki API (SDK version unchanged)

### Future Improvements
- Multiple organization support per user
- Configuration export/import functionality
- Automated credential validation
- Global vs. user credential scopes
