# Linux Keyring Backend Issues & Solutions

## 🔍 The Issue: "Default" Service Name

On Linux, you may see the API key saved with a service name of "Default" instead of "MerakiLookup". This happens because:

### Why This Occurs

1. **Multiple Keyring Backends Available**
   - SecretService (GNOME/systemd) - Preferred
   - KWallet (KDE) - Alternative
   - File-based Keyring - Fallback
   - Each backend may display service names differently

2. **Fallback Backend Behavior**
   - If your system uses the file-based keyring fallback, it may show "Default"
   - This is not an error - your key is still being stored securely
   - The service name depends on which backend is active

3. **Missing Backend Dependencies**
   - If GNOME Secret Service or KWallet are not installed
   - The system falls back to file-based storage
   - File-based storage uses generic naming

## ✅ Solutions

### Solution 1: Install Proper Backend (Recommended for GNOME/systemd)

```bash
# Install GNOME Secret Service (most common on modern Linux)
sudo apt-get update
sudo apt-get install libsecret-1-dev python3-secretservice

# Then restart Python/terminal and re-save your credentials
python3 setup_credentials.py
```

After installation, the service will show as "MerakiLookup" in GNOME Keyring.

### Solution 2: Install KWallet Backend (For KDE)

```bash
# Install KWallet support
sudo apt-get install python3-dbus
pip install pykeyring

# Restart and re-save credentials
python3 setup_credentials.py
```

### Solution 3: Use File-Based Keyring (For Headless Systems)

```bash
# Install keyrings.alt for file-based storage
pip install keyrings.alt

# Configure it
python3 << 'PYTHON_EOF'
import keyring
from keyrings.alt.file import PlaintextKeyring
keyring.set_keyring(PlaintextKeyring())
PYTHON_EOF

# Re-save credentials
python3 setup_credentials.py
```

## 🔧 Diagnostic Tools

### Check Which Backend You're Using

```bash
# Interactive diagnostics
python3 keyring_diagnostics.py info

# Non-interactive (command line)
python3 keyring_diagnostics.py info
```

Output will show:
```
Current Backend: PlaintextKeyring
Backend Module:  keyrings.alt.file
```

### View Saved Credentials Info (Without Revealing Key)

```bash
python3 keyring_diagnostics.py creds
```

This shows:
- Whether a key is saved
- What service name is being used
- Key length and partial preview

### Reset Saved Credentials

```bash
python3 keyring_diagnostics.py reset
```

## 🗂️ File Locations by Backend

### GNOME Secret Service
- Stored in: `~/.local/share/gnome-online-accounts/` or `~/.local/share/keyring/`
- Encrypted with your login password
- Synced with GNOME Keyring

### KWallet
- Stored in: `~/.local/share/kwalletd/`
- Encrypted with your KDE wallet password
- Specific to KDE desktop

### File-based Keyring
- Stored in: `~/.local/share/python_keyring/` or `~/.pydantic/.keyring`
- File-based encryption (depending on package)
- Portable but less secure than system backends

## 🚀 Quick Fix Process

1. **Check Current Backend**
   ```bash
   python3 keyring_diagnostics.py info
   ```

2. **If Backend is Problematic**
   ```bash
   # For GNOME systems (most common)
   sudo apt-get install libsecret-1-dev python3-secretservice
   
   # For other systems, choose KWallet or file-based
   ```

3. **Reset and Re-save Credentials**
   ```bash
   python3 keyring_diagnostics.py reset
   python3 setup_credentials.py
   ```

4. **Verify It Works**
   ```bash
   python3 meraki_lookup.py
   ```

## 📋 Keyring Backend Comparison

| Backend | Setup Effort | Security | Display Name | Best For |
|---------|--------------|----------|--------------|----------|
| GNOME Secret Service | Easy | High | MerakiLookup | GNOME/Ubuntu |
| KWallet | Medium | High | MerakiLookup | KDE |
| File-based | Easy | Medium | Default | Headless/servers |
| Windows CM | N/A | Very High | MerakiLookup | Windows |

## 🆘 Common Issues

### "Default" Showing But App Works Fine
- **This is normal** - Your credentials are still secure
- If you want "MerakiLookup" to show, install proper backend
- File-based storage is still encrypted

### KeyringError When Saving
- Backend may not be properly installed
- Run: `python3 keyring_diagnostics.py info`
- Check "Available Keyring Backends" section
- Install missing dependencies

### Can't Connect After Backend Change
- Run: `python3 keyring_diagnostics.py reset`
- Then: `python3 setup_credentials.py`
- Backend change requires re-saving credentials

### "Unable to find secret" Error
- Credentials may be in wrong backend
- Run: `python3 keyring_diagnostics.py reset`
- Verify you're using correct backend: `python3 keyring_diagnostics.py info`
- Re-save with: `python3 setup_credentials.py`

## 🔐 Security Notes

- **File-based storage** (shows "Default"):
  - Credentials stored in plaintext or weakly encrypted
  - Use only on systems where `~/.local/` is not shared
  - Fine for personal development machines

- **System backends** (shows "MerakiLookup"):
  - Credentials encrypted with system password
  - Better for multi-user or sensitive systems
  - Recommended for production use

- **Windows Credential Manager**:
  - Per-user encryption
  - Recommended level of security
  - Only accessible to that Windows user

## 📚 Additional Resources

- Python Keyring docs: https://pypi.org/project/keyring/
- GNOME Secret Service: https://gitlab.gnome.org/GNOME/gnome-keyring
- KDE KWallet: https://develop.kde.org/docs/plasma/kdelibs4support/group__KWallet.html

## ✨ When to Use Each Backend

**Use GNOME Secret Service if:**
- Running Ubuntu/Fedora/GNOME desktop
- Want native system integration
- Want "MerakiLookup" to show in GNOME Keyring

**Use KWallet if:**
- Using KDE Plasma desktop
- Want KDE-integrated credential management
- Prefer visual credential management

**Use File-based if:**
- Running headless/server system
- Testing/development only
- Need simplicity over security

**Default "Default" is OK if:**
- Application works correctly
- Credentials are being saved and retrieved
- You're on a secure personal machine
- File permissions are restrictive (`~/.local/`)

---

**Version**: 2.0.0+  
**Updated**: 2026-12-03  
**For Help**: Run `python3 keyring_diagnostics.py help`
