"""Check GitHub Releases for a newer version and offer to install it."""

import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Any, Callable

REPOSITORY = "SmoCloud/MerakiLookup"
LATEST_RELEASE_URL = f"https://api.github.com/repos/{REPOSITORY}/releases/latest"
INSTALLER_ASSET_NAME = "MerakiLookup-Setup.exe"
SKIP_ENVIRONMENT_VARIABLE = "MERAKI_LOOKUP_SKIP_UPDATE_CHECK"
CHECK_TIMEOUT_SECONDS = 3
DOWNLOAD_TIMEOUT_SECONDS = 60
_ALLOWED_DOWNLOAD_PREFIX = f"https://github.com/{REPOSITORY}/releases/download/"


@dataclass(frozen=True)
class ReleaseInfo:
    version: str
    page_url: str
    installer_url: str | None
    installer_sha256: str | None


def parse_version(value: str) -> tuple[int, ...] | None:
    match = re.fullmatch(r"v?(\d+(?:\.\d+){0,3})", value.strip())
    if match is None:
        return None
    return tuple(int(part) for part in match.group(1).split("."))


def _installer_asset(assets: object) -> tuple[str | None, str | None]:
    if not isinstance(assets, list):
        return None, None
    for asset in assets:
        if not isinstance(asset, dict) or asset.get("name") != INSTALLER_ASSET_NAME:
            continue
        url = asset.get("browser_download_url")
        digest = asset.get("digest")
        sha256 = (
            digest.removeprefix("sha256:").lower()
            if isinstance(digest, str) and digest.startswith("sha256:")
            else None
        )
        if isinstance(url, str) and url.startswith(_ALLOWED_DOWNLOAD_PREFIX):
            return url, sha256
    return None, None


def parse_release(payload: object, current_version: str) -> ReleaseInfo | None:
    """Return release details only when it is strictly newer than current_version."""
    if not isinstance(payload, dict):
        return None
    if payload.get("draft") or payload.get("prerelease"):
        return None
    tag = payload.get("tag_name")
    page_url = payload.get("html_url")
    if not isinstance(tag, str) or not isinstance(page_url, str):
        return None
    latest, current = parse_version(tag), parse_version(current_version)
    if latest is None or current is None or latest <= current:
        return None
    installer_url, sha256 = _installer_asset(payload.get("assets"))
    return ReleaseInfo(
        version=".".join(str(part) for part in latest),
        page_url=page_url,
        installer_url=installer_url,
        installer_sha256=sha256,
    )


def fetch_latest_release(current_version: str) -> ReleaseInfo | None:
    """Return a newer release, or None if current, unreachable, or malformed."""
    request = urllib.request.Request(
        LATEST_RELEASE_URL,
        headers={
            "Accept": "application/vnd.github+json",
            "User-Agent": f"MerakiLookup/{current_version}",
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=CHECK_TIMEOUT_SECONDS) as response:
            payload: Any = json.load(response)
    except (OSError, ValueError):
        return None
    return parse_release(payload, current_version)


def download_installer(release: ReleaseInfo) -> str:
    """Download the installer to a temp file and verify its SHA-256 digest."""
    if not release.installer_url or not release.installer_sha256:
        raise ValueError("The release has no verifiable installer.")
    request = urllib.request.Request(
        release.installer_url, headers={"User-Agent": "MerakiLookup-Updater"}
    )
    directory = tempfile.mkdtemp(prefix="MerakiLookup-Update-")
    path = os.path.join(directory, INSTALLER_ASSET_NAME)
    digest = hashlib.sha256()
    with urllib.request.urlopen(request, timeout=DOWNLOAD_TIMEOUT_SECONDS) as response, \
            open(path, "wb") as installer:
        while chunk := response.read(1024 * 1024):
            digest.update(chunk)
            installer.write(chunk)
    if digest.hexdigest() != release.installer_sha256:
        os.remove(path)
        raise ValueError("Downloaded installer failed its SHA-256 check.")
    return path


def _can_self_update() -> bool:
    return sys.platform == "win32" and bool(getattr(sys, "frozen", False))


def check_for_update(
    current_version: str,
    ask: Callable[[str], str] = input,
) -> bool:
    """Offer an available update. Return True if the installer was launched and the app should exit."""
    if os.environ.get(SKIP_ENVIRONMENT_VARIABLE):
        return False
    release = fetch_latest_release(current_version)
    if release is None:
        return False

    print(f"[*] Meraki Lookup {release.version} is available (you have {current_version}).")
    can_install = _can_self_update() and release.installer_url and release.installer_sha256
    if not can_install:
        print(f"[*] Download it from: {release.page_url}")
        return False

    answer = ask("Update now? [y/N] (N continues without updating): ").strip().lower()
    if answer not in {"y", "yes"}:
        return False

    try:
        print("[*] Downloading the installer...")
        installer = download_installer(release)
        subprocess.Popen([installer])
    except (OSError, ValueError) as error:
        print(f"[!] Update failed: {error}")
        print(f"[*] Continuing with the current version. Manual download: {release.page_url}")
        return False
    print("[*] The installer has started. Meraki Lookup will now close so it can be updated.")
    return True
