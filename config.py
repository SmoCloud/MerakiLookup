"""Configuration management for Meraki Lookup tool."""

import json
import os
import sys
from pathlib import Path
from typing import Optional


def get_config_dir() -> Path:
    """
    Get the platform-specific configuration directory.
    
    Returns:
        Path to the config directory.
    """
    if sys.platform == "win32":
        # Windows: use APPDATA
        appdata = os.getenv("APPDATA")
        if appdata:
            config_dir = Path(appdata) / "Meraki"
        else:
            config_dir = Path.home() / "AppData" / "Roaming" / "Meraki"
    else:
        # Linux/macOS: use XDG_CONFIG_HOME or ~/.config
        xdg_config = os.getenv("XDG_CONFIG_HOME")
        if xdg_config:
            config_dir = Path(xdg_config) / "meraki"
        else:
            config_dir = Path.home() / ".config" / "meraki"
    
    return config_dir


def get_config_file() -> Path:
    """Get the full path to the config file."""
    return get_config_dir() / "config.json"


def load_config() -> dict:
    """
    Load configuration from file.
    
    Returns:
        Configuration dictionary. Returns empty dict if file doesn't exist.
    """
    config_file = get_config_file()
    if not config_file.exists():
        return {}
    
    try:
        with open(config_file, "r") as f:
            return json.load(f)
    except (json.JSONDecodeError, IOError) as e:
        print(f"[!] Error reading config file: {e}")
        return {}


def save_config(config: dict) -> bool:
    """
    Save configuration to file.
    
    Args:
        config: Configuration dictionary to save.
    
    Returns:
        True if successful, False otherwise.
    """
    try:
        config_dir = get_config_dir()
        config_dir.mkdir(parents=True, exist_ok=True)
        
        config_file = get_config_file()
        with open(config_file, "w") as f:
            json.dump(config, f, indent=2)
        
        # Set restrictive permissions on config file (Unix-like systems)
        if sys.platform != "win32":
            os.chmod(config_file, 0o600)
        
        return True
    except IOError as e:
        print(f"[!] Error saving config file: {e}")
        return False


def get_organization_name() -> Optional[str]:
    """
    Get the organization name from config.
    
    Returns:
        Organization name, or None if not configured.
    """
    config = load_config()
    return config.get("organization_name")


def set_organization_name(org_name: str) -> bool:
    """
    Set the organization name in config.
    
    Args:
        org_name: Organization name to save.
    
    Returns:
        True if successful, False otherwise.
    """
    config = load_config()
    config["organization_name"] = org_name
    return save_config(config)


def get_api_key_service_name() -> Optional[str]:
    """
    Get the keyring service name from config.
    
    Returns:
        Service name, or None if using default.
    """
    config = load_config()
    return config.get("api_key_service_name")


def setup_config() -> bool:
    """
    Interactive setup for configuration.
    
    Returns:
        True if setup was successful, False otherwise.
    """
    print("\n[*] Meraki Lookup Configuration Setup")
    print("-" * 50)
    
    org_name = input("Enter your Meraki organization name: ").strip()
    if not org_name:
        print("[!] Organization name is required.")
        return False
    
    if not set_organization_name(org_name):
        return False
    
    print("[*] Configuration saved.")
    print(f"[*] Config file location: {get_config_file()}")
    return True
