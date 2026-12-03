#!/usr/bin/env python3
"""
Keyring Diagnostics Tool for Meraki Lookup

Helps diagnose and manage keyring backend issues on Linux systems.
"""

import sys
import keyring
from keyring.backends import fail
import credentials


def show_keyring_info():
    """Display information about the current keyring backend."""
    print("\n" + "=" * 70)
    print("KEYRING DIAGNOSTICS")
    print("=" * 70 + "\n")
    
    # Get current backend
    try:
        backend = keyring.get_keyring()
        backend_name = backend.__class__.__name__
        backend_module = backend.__class__.__module__
        print(f"Current Backend: {backend_name}")
        print(f"Backend Module:  {backend_module}")
        print(f"Backend Class:   {backend.__class__}")
    except Exception as e:
        print(f"Error getting backend: {e}")
        return
    
    # List available backends
    print("\n" + "-" * 70)
    print("Available Keyring Backends:")
    print("-" * 70)
    
    try:
        from keyring import backends
        for name, backend_class in backends.__dict__.items():
            if hasattr(backend_class, '__module__') and 'keyring' in str(backend_class):
                print(f"  • {name}")
    except Exception as e:
        print(f"  Could not list backends: {e}")
    
    # Check for specific backends
    print("\n" + "-" * 70)
    print("Backend Availability Check:")
    print("-" * 70)
    
    backends_to_check = [
        'SecretService',
        'KWallet',
        'WindowsVaultBackend',
        'MacOSKeychain',
        'PlaintextKeyring',
        'FailKeyring'
    ]
    
    for backend_name in backends_to_check:
        try:
            backend_module = __import__(f'keyring.backends.{backend_name.lower()}', 
                                       fromlist=[backend_name])
            print(f"  ✓ {backend_name}: Available")
        except ImportError:
            print(f"  ✗ {backend_name}: Not available")
    
    # Linux-specific recommendations
    if sys.platform.startswith('linux'):
        print("\n" + "-" * 70)
        print("Linux Keyring Backend Recommendations:")
        print("-" * 70)
        print("""
  For best results on Linux, install one of these:
  
  1. GNOME Secret Service (Recommended for most systems):
     sudo apt-get install libsecret-1-dev
     pip install secretservice
  
  2. KDE KWallet (For KDE desktop environments):
     sudo apt-get install python3-dbus
     pip install pykeyring
  
  3. File-based Keyring (For headless/server systems):
     pip install keyrings.alt
     
  Then restart your terminal or Python session.
        """)


def show_saved_credentials():
    """Show saved credentials information (without revealing the key)."""
    print("\n" + "=" * 70)
    print("SAVED CREDENTIALS")
    print("=" * 70 + "\n")
    
    username = credentials.get_username()
    print(f"Current User: {username}")
    
    saved_key = credentials.get_saved_api_key()
    if saved_key:
        print(f"Status:       ✓ API Key saved")
        print(f"Service:      {credentials.SERVICE_NAME}")
        print(f"Username:     {username}")
        print(f"Key Length:   {len(saved_key)} characters")
        print(f"Key Preview:  {saved_key[:5]}{'*' * max(0, len(saved_key) - 10)}{saved_key[-5:]}")
    else:
        print(f"Status:       ✗ No API Key saved")
        print(f"Service:      {credentials.SERVICE_NAME}")
        print(f"Username:     {username}")


def reset_credentials():
    """Reset/delete saved credentials."""
    print("\n" + "=" * 70)
    print("RESET CREDENTIALS")
    print("=" * 70 + "\n")
    
    response = input("Are you sure you want to delete saved API key? (yes/no): ").strip().lower()
    
    if response in ('yes', 'y'):
        if credentials.delete_saved_api_key():
            print("✓ Credentials deleted successfully")
        else:
            print("✗ Failed to delete credentials")
    else:
        print("Cancelled")


def main():
    """Main diagnostics menu."""
    if len(sys.argv) > 1:
        command = sys.argv[1].lower()
        if command == 'info':
            show_keyring_info()
        elif command == 'creds':
            show_saved_credentials()
        elif command == 'reset':
            reset_credentials()
        elif command == 'help':
            print("""
Keyring Diagnostics Tool

Usage:
  python keyring_diagnostics.py info      - Show keyring backend information
  python keyring_diagnostics.py creds     - Show saved credentials info
  python keyring_diagnostics.py reset     - Delete saved credentials
  python keyring_diagnostics.py help      - Show this help message
            """)
        else:
            print(f"Unknown command: {command}")
            print("Run 'python keyring_diagnostics.py help' for usage")
    else:
        # Interactive menu
        while True:
            print("\n" + "=" * 70)
            print("MERAKI LOOKUP - KEYRING DIAGNOSTICS")
            print("=" * 70)
            print("\nMenu:")
            print("  1. Show keyring backend information")
            print("  2. Show saved credentials info")
            print("  3. Reset/delete saved credentials")
            print("  4. Exit")
            
            choice = input("\nSelect option (1-4): ").strip()
            
            if choice == '1':
                show_keyring_info()
            elif choice == '2':
                show_saved_credentials()
            elif choice == '3':
                reset_credentials()
            elif choice == '4':
                print("\nExiting...")
                break
            else:
                print("Invalid option. Please select 1-4")


if __name__ == "__main__":
    main()
