"""Cross-platform credential management for Meraki API keys."""

import getpass
import os
import sys
from typing import Optional

import keyring
from keyring.errors import KeyringError


SERVICE_NAME = "MerakiLookup"
SERVICE_DISPLAY_NAME = "Meraki Lookup API Credentials"


def get_keyring_backend_info() -> str:
    """
    Get information about which keyring backend is being used.
    
    Returns:
        String describing the current backend.
    """
    try:
        backend = keyring.get_keyring()
        return f"{backend.__class__.__name__}"
    except Exception:
        return "Unknown backend"


def get_username() -> str:
    """Get the current system username in a cross-platform way."""
    return os.getenv("USERNAME") or os.getenv("USER") or getpass.getuser()


def get_saved_api_key() -> Optional[str]:
    """
    Retrieve the saved API key from the system credential store.
    
    Returns:
        The API key if found, None otherwise.
    """
    try:
        username = get_username()
        credential = keyring.get_credential(SERVICE_NAME, username)
        return credential.password if credential else None
    except (KeyringError, AttributeError):
        # Keyring error or no credential found
        return None
    except Exception:
        # Catch any other unexpected errors (e.g., DBus connection issues on Linux)
        return None


def prompt_for_api_key(prompt_message: str = None) -> Optional[str]:
    """
    Prompt the user to enter their Meraki API key.
    
    Args:
        prompt_message: Optional custom prompt message.
    
    Returns:
        The API key entered by the user, or None if user pressed Ctrl+C.
    
    Raises:
        KeyboardInterrupt: If the user presses Ctrl+C during input.
    """
    if prompt_message is None:
        prompt_message = "Enter your Meraki Dashboard API key (or leave blank to skip): "
    
    try:
        api_key = getpass.getpass(prompt_message).strip()
        return api_key if api_key else None
    except KeyboardInterrupt:
        raise


def save_api_key(api_key: str, show_backend: bool = False) -> bool:
    """
    Save the API key to the system credential store.
    
    Args:
        api_key: The API key to save.
        show_backend: If True, show which backend is being used (for debugging).
    
    Returns:
        True if save was successful, False otherwise.
    """
    try:
        username = get_username()
        keyring.set_password(SERVICE_NAME, username, api_key)
        
        if show_backend:
            backend = get_keyring_backend_info()
            print(f"[*] API key saved using {backend} backend")
        
        return True
    except KeyringError as e:
        print(f"[!] Failed to save API key to credential store: {e}")
        return False
    except Exception as e:
        print(f"[!] Unexpected error saving API key: {e}")
        return False


def delete_saved_api_key() -> bool:
    """
    Delete the saved API key from the system credential store.
    
    Returns:
        True if deletion was successful, False otherwise.
    """
    try:
        username = get_username()
        keyring.delete_password(SERVICE_NAME, username)
        return True
    except KeyringError:
        # Key doesn't exist, which is fine
        return True
    except Exception as e:
        print(f"[!] Error deleting saved API key: {e}")
        return False


def get_or_prompt_api_key(allow_unsaved: bool = False) -> Optional[str]:
    """
    Get the API key, either from saved credentials or by prompting the user.
    
    This is the main function to use when the application needs an API key.
    It will:
    1. Try to retrieve a saved API key
    2. If not found, prompt the user to enter one
    3. Optionally save the key after validation
    
    Args:
        allow_unsaved: If True, allow using an API key without saving it.
                      If False, the user must approve saving the key.
    
    Returns:
        The API key to use, or None if the user declined or Ctrl+C was pressed.
    """
    # Try to get saved API key first
    saved_key = get_saved_api_key()
    if saved_key:
        backend = get_keyring_backend_info()
        print(f"[*] Using saved Meraki API key from credential store ({backend}).")
        return saved_key
    
    print("[*] No saved Meraki API key found.")
    api_key = prompt_for_api_key()
    
    if not api_key:
        return None
    
    # Ask if user wants to save it
    if allow_unsaved:
        response = input("Save this API key for future use? (yes/no): ").strip().lower()
        if response in ("yes", "y", "true"):
            if save_api_key(api_key, show_backend=True):
                print("[*] API key saved to credential store.")
            else:
                print("[!] Could not save API key, but continuing without saving.")
    else:
        if save_api_key(api_key, show_backend=True):
            print("[*] API key saved to credential store.")
        else:
            print("[!] Could not save API key, but continuing without saving.")
    
    return api_key
