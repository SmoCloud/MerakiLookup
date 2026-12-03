# Meraki Lookup - Quick Start Guide

## 🚀 First Run (Setup)

### Windows
```powershell
# 1. Install dependencies
pip install -r requirements.txt

# 2. Run setup
python setup_credentials.py

# 3. Run application
python meraki_lookup.py
```

### Linux
```bash
# 1. Install dependencies
pip3 install -r requirements.txt

# 2. Run setup
python3 setup_credentials.py

# 3. Run application
python3 meraki_lookup.py
```

## 📦 Build Standalone Executable

### Windows
```powershell
# Build executable
.\build.ps1

# Run executable
.\build\windows\dist\MerakiLookup.exe

# Optional: Build installer (requires Inno Setup)
.\build-installer.ps1
```

### Linux
```bash
# Build executable
chmod +x build.sh
./build.sh

# Run executable
./dist/MerakiLookup
```

## ⚙️ Configuration

**What you need:**
1. Your Meraki organization name (from your dashboard)
2. Your Meraki API key (from dashboard settings)

**Where it's stored:**
- **Windows:** `C:\Users\<username>\AppData\Roaming\Meraki\config.json`
- **Linux:** `~/.config/meraki/config.json`

**To reconfigure:**
```bash
# Windows
python setup_credentials.py

# Linux
python3 setup_credentials.py
```

## 🔐 Credential Storage

Your API key is **never** stored in the code or config file. It's securely stored in:
- **Windows:** Windows Credential Manager
- **Linux:** System Keyring (SecretService/KWallet)

To view/delete saved credentials:
- **Windows:** Open "Credential Manager" → Look for "MerakiLookup"
- **Linux:** Use `python3 -c "import keyring; help(keyring)"`

## 📋 File Locations

| Item | Windows | Linux |
|------|---------|-------|
| Config | `%APPDATA%\Meraki\config.json` | `~/.config/meraki/config.json` |
| Executable | `build\windows\dist\MerakiLookup.exe` | `dist/MerakiLookup` |
| Source | Same directory | Same directory |

## ❓ Troubleshooting

**"Organization not found"**
- Run `python setup_credentials.py` and enter the correct organization name
- Check organization name in Meraki Dashboard (must match exactly)

**"No saved API key found"**
- Run `python setup_credentials.py` to save your API key
- Or run the application and it will prompt you on first use

**Linux: Keyring errors**
- Install system keyring service: `sudo apt-get install libsecret-1-dev`
- Or rerun setup to cache credentials locally

## 🔄 Workflow

```
First Run:
  python setup_credentials.py  → Enter org name & API key
  python meraki_lookup.py      → App connects & runs

Subsequent Runs:
  python meraki_lookup.py      → App loads config & runs
  (No login needed!)

Need to Change Settings:
  python setup_credentials.py  → Update org name or API key
  python meraki_lookup.py      → App uses new settings
```

## 💡 Pro Tips

- **Multiple Users:** Each Windows/Linux user has their own credentials
- **Automation:** Create a scheduled task (Windows) or cron job (Linux) to run the tool
- **API Key Security:** Keep your API key secure, just like a password
- **Backup Config:** Config file is safe to backup (no credentials inside)

## 🛠️ Development

**Run tests:**
```bash
# Windows
python -m pytest test_meraki_lookup.py

# Linux
python3 -m pytest test_meraki_lookup.py
```

**Check Python syntax:**
```bash
# Windows
python -m py_compile meraki_lookup.py credentials.py config.py

# Linux
python3 -m py_compile meraki_lookup.py credentials.py config.py
```

## 📚 For More Information

- [SETUP_GUIDE.md](SETUP_GUIDE.md) - Detailed setup instructions
- [CHANGELOG.md](CHANGELOG.md) - What's new and migration guide
- [IMPLEMENTATION_SUMMARY.md](IMPLEMENTATION_SUMMARY.md) - Technical details

---

**Need help?** Check the troubleshooting section in SETUP_GUIDE.md or verify your configuration with `python setup_credentials.py`
