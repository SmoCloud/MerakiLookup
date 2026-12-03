#!/usr/bin/env python3
"""
Setup script for Meraki Lookup configuration and credentials.

This script helps users configure their Meraki organization and API key.
"""

import sys
import credentials
import config


def main() -> int:
    """Run the setup wizard."""
    print("\n" + "=" * 60)
    print("Meraki Lookup - Setup and Configuration")
    print("=" * 60 + "\n")
    
    # Setup organization name
    print("[1] Setting up organization configuration...")
    if not config.setup_config():
        print("[!] Failed to configure organization.")
        return 1
    
    # Setup API key
    print("\n[2] Setting up Meraki API key...")
    print("[*] Your API key will be securely stored in your system credential manager.")
    print("    - Windows: Credential Manager")
    print("    - Linux: Keyring (SecretService, KWallet, or file-based)\n")
    
    api_key = credentials.prompt_for_api_key()
    if not api_key:
        print("[!] No API key provided.")
        return 1
    
    if not credentials.save_api_key(api_key):
        print("[!] Failed to save API key.")
        return 1
    
    print("[*] API key saved to credential store.")
    
    # Summary
    print("\n" + "-" * 60)
    print("Setup Complete!")
    print("-" * 60)
    print(f"Organization: {config.get_organization_name()}")
    print(f"Config file: {config.get_config_file()}")
    print(f"API key: Saved to system credential manager\n")
    print("You can now run MerakiLookup without entering credentials!")
    print("To reconfigure, run this setup script again.\n")
    
    return 0


if __name__ == "__main__":
    sys.exit(main())
