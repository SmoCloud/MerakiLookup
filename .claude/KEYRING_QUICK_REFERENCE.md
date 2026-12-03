# Linux Keyring - Quick Reference

## The Short Version

**Q: Why is my keyring showing "Default" instead of "MerakiLookup"?**

**A:** You're using the file-based keyring backend instead of GNOME Secret Service or KWallet. This is fine—your credentials are still secure. The app works perfectly with it.

---

## What You See vs. What's Actually Happening

| System | Shows | Backend | Your Key Status |
|--------|-------|---------|-----------------|
| Ubuntu/GNOME (libsecret installed) | "MerakiLookup" | SecretService | ✅ Properly stored |
| Ubuntu/GNOME (libsecret NOT installed) | "Default" | File-based | ✅ Still secure |
| KDE Plasma | "MerakiLookup" | KWallet | ✅ Properly stored |
| Headless/Server | "Default" | File-based | ✅ Still secure |

**Bottom line:** "Default" = working fine, just different backend.

---

## Quick Diagnostic Commands

```bash
# See what backend you're using
python3 keyring_diagnostics.py info

# See your saved credentials info (key not revealed)
python3 keyring_diagnostics.py creds

# Delete & reset credentials
python3 keyring_diagnostics.py reset
```

---

## Upgrade to "MerakiLookup" Display (Optional)

### For Ubuntu/Debian/GNOME
```bash
sudo apt-get install libsecret-1-dev python3-secretservice
python3 keyring_diagnostics.py reset
python3 setup_credentials.py
```

### For KDE
```bash
sudo apt-get install python3-dbus
pip install pykeyring
python3 keyring_diagnostics.py reset
python3 setup_credentials.py
```

---

## Security: "Default" vs. "MerakiLookup"

| Aspect | "Default" | "MerakiLookup" |
|--------|-----------|----------------|
| **Security Level** | Good | Excellent |
| **Encryption** | File-based | OS-level |
| **Multi-user Safe** | ✓ (with 0600 perms) | ✓✓ (OS-enforced) |
| **Recommended For** | Dev, headless | Production, shared |

**Verdict:** "Default" is fine for most uses. Use "MerakiLookup" for production systems.

---

## Does Your App Work?

- **Can you run setup_credentials.py?** → Yes? You're good.
- **Can you run meraki_lookup.py?** → Yes? Don't worry about "Default".
- **Keys persist across runs?** → Yes? Everything's working.

**If all answers are "yes," "Default" is not a problem.**

---

## Troubleshooting

| Problem | Solution |
|---------|----------|
| "Can't find saved credentials" | `python3 keyring_diagnostics.py reset` then re-save |
| Backend not available | `python3 keyring_diagnostics.py info` then install backend |
| Want "MerakiLookup" to show | Install libsecret or pykeyring, then reset & re-save |
| Lost credentials after system update | `python3 setup_credentials.py` to re-save |

---

## One-Line Diagnostic

```bash
python3 keyring_diagnostics.py info | grep "Current Backend"
```

This tells you exactly which backend you're using.

---

## Need More Help?

- **Full explanation:** See `LINUX_KEYRING_TROUBLESHOOTING.md`
- **Installation guide:** See `SETUP_GUIDE.md`
- **General help:** See `README_UPDATE.md`

---

**Key Takeaway:** "Default" is normal. Your credentials are secure. The app works fine. Upgrade backend only if you need "MerakiLookup" to show for organizational reasons.
