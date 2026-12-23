"""
Phoebe browser and Chrome account management.

Features:
- Detect Chrome profiles
- Detect signed-in Gmail accounts
- Display numbered accounts
- Open Gmail using a selected Chrome profile
- Open websites
- Search the web
- Open Chrome using a specific Gmail account
"""

import json
import os
import subprocess
import urllib.parse
import webbrowser
from pathlib import Path


# ============================================================
# Chrome Local State
# ============================================================

def get_chrome_local_state_path():
    """
    Return the Chrome Local State file location on Windows.
    """

    local_app_data = os.environ.get("LOCALAPPDATA", "")
    program_files = os.environ.get("PROGRAMFILES", "")
    program_files_x86 = os.environ.get("PROGRAMFILES(X86)", "")

    possible_paths = [
        Path(local_app_data)
        / "Google"
        / "Chrome"
        / "User Data"
        / "Local State",

        Path(program_files)
        / "Google"
        / "Chrome"
        / "User Data"
        / "Local State",

        Path(program_files_x86)
        / "Google"
        / "Chrome"
        / "User Data"
        / "Local State",
    ]

    for path in possible_paths:
        if path.exists():
            return path

    return None


# ============================================================
# Chrome User Data Directory
# ============================================================

def get_chrome_user_data_dir():
    """
    Return Chrome's User Data directory.
    """

    local_app_data = os.environ.get("LOCALAPPDATA", "")

    path = (
        Path(local_app_data)
        / "Google"
        / "Chrome"
        / "User Data"
    )

    if path.exists():
        return path

    return None


# ============================================================
# Chrome Executable
# ============================================================

def get_chrome_executable():
    """
    Find Google Chrome executable.
    """

    possible_paths = [
        Path(os.environ.get("PROGRAMFILES", ""))
        / "Google"
        / "Chrome"
        / "Application"
        / "chrome.exe",

        Path(os.environ.get("PROGRAMFILES(X86)", ""))
        / "Google"
        / "Chrome"
        / "Application"
        / "chrome.exe",

        Path(os.environ.get("LOCALAPPDATA", ""))
        / "Google"
        / "Chrome"
        / "Application"
        / "chrome.exe",
    ]

    for path in possible_paths:
        if path.exists():
            return str(path)

    return None


# ============================================================
# Read Chrome Profiles
# ============================================================

def get_chrome_profiles():
    """
    Read Chrome profile information from Local State.

    Returns:
        list[dict]
    """

    local_state = get_chrome_local_state_path()

    if not local_state:
        return []

    try:
        with open(
            local_state,
            "r",
            encoding="utf-8"
        ) as file:

            data = json.load(file)

    except (
        OSError,
        json.JSONDecodeError
    ):

        return []

    profile_info = (
        data
        .get("profile", {})
        .get("info_cache", {})
    )

    profiles = []

    for profile_directory, info in profile_info.items():

        if not isinstance(info, dict):
            continue

        email = (
            info.get("user_name")
            or info.get("email")
            or ""
        )

        name = (
            info.get("name")
            or info.get("gaia_name")
            or profile_directory
        )

        profiles.append({
            "profile": profile_directory,
            "email": str(email).strip().lower(),
            "name": str(name).strip(),
        })

    return profiles


# ============================================================
# Signed-in Accounts
# ============================================================

def get_signed_in_accounts():
    """
    Return Chrome profiles containing a Google/Gmail account.
    """

    profiles = get_chrome_profiles()

    accounts = []

    for profile in profiles:

        email = profile.get("email", "").strip().lower()

        if not email:
            continue

        if "@" not in email:
            continue

        accounts.append({
            "email": email,
            "name": profile.get("name", ""),
            "profile": profile.get("profile", ""),
        })

    return accounts


# ============================================================
# Find Profile by Email
# ============================================================

def find_chrome_profile_by_email(email):
    """
    Find a Chrome profile using its Gmail/Google email address.
    """

    if not email:
        return None

    target = str(email).strip().lower()

    accounts = get_signed_in_accounts()

    for account in accounts:

        account_email = (
            account.get("email", "")
            .strip()
            .lower()
        )

        if account_email == target:
            return account

    return None


# ============================================================
# Find Profile by Name
# ============================================================

def find_chrome_profile_by_name(profile_name):
    """
    Find a Chrome profile by profile name or email.
    """

    if not profile_name:
        return None

    target = (
        str(profile_name)
        .strip()
        .lower()
    )

    accounts = get_signed_in_accounts()

    # Exact match first
    for account in accounts:

        email = (
            account.get("email", "")
            .strip()
            .lower()
        )

        name = (
            account.get("name", "")
            .strip()
            .lower()
        )

        profile = (
            account.get("profile", "")
            .strip()
            .lower()
        )

        if target in (
            email,
            name,
            profile,
        ):
            return account

    # Partial match
    for account in accounts:

        email = (
            account.get("email", "")
            .strip()
            .lower()
        )

        name = (
            account.get("name", "")
            .strip()
            .lower()
        )

        profile = (
            account.get("profile", "")
            .strip()
            .lower()
        )

        if (
            target in email
            or target in name
            or target in profile
        ):
            return account

    return None


# ============================================================
# Display Accounts
# ============================================================

def show_accounts():
    """
    Return a human-readable numbered list of accounts.
    """

    accounts = get_signed_in_accounts()

    if not accounts:

        return (
            "I could not find any signed-in Chrome accounts."
        )

    lines = [
        f"I found {len(accounts)} signed-in Chrome accounts.",
        "Please choose an option."
    ]

    for index, account in enumerate(
        accounts,
        start=1
    ):

        lines.append(
            f"Option {index}: {account['email']}"
        )

    return "\n".join(lines)


# ============================================================
# Open Chrome
# ============================================================

def open_chrome(
    url,
    profile_directory=None,
    email=None
):
    """
    Open a URL in Google Chrome.

    You can specify either:
        profile_directory
    or:
        email
    """

    chrome = get_chrome_executable()

    # --------------------------------------------------------
    # Resolve email to Chrome profile
    # --------------------------------------------------------

    if email and not profile_directory:

        profile = find_chrome_profile_by_email(email)

        if profile:

            profile_directory = profile.get(
                "profile"
            )

        else:

            return (
                False,
                f"I could not find the Chrome profile "
                f"for {email}."
            )

    # --------------------------------------------------------
    # Chrome not found
    # --------------------------------------------------------

    if not chrome:

        webbrowser.open(url)

        return (
            True,
            "Google Chrome was not found, so I opened "
            "the website in the default browser."
        )

    # --------------------------------------------------------
    # Open Chrome
    # --------------------------------------------------------

    try:

        command = [
            chrome
        ]

        if profile_directory:

            command.append(
                f"--profile-directory={profile_directory}"
            )

        command.append(url)

        subprocess.Popen(
            command,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL
        )

        return (
            True,
            "Opening."
        )

    except Exception as error:

        return (
            False,
            f"I could not open Chrome: {error}"
        )


# ============================================================
# Open Selected Account
# ============================================================

def open_account_by_number(option_number):
    """
    Open Gmail using the Chrome profile selected by number.
    """

    accounts = get_signed_in_accounts()

    if not accounts:

        return (
            False,
            "I could not find any signed-in Chrome accounts."
        )

    try:

        option_number = int(option_number)

    except (
        ValueError,
        TypeError
    ):

        return (
            False,
            "That is not a valid account option."
        )

    if (
        option_number < 1
        or option_number > len(accounts)
    ):

        return (
            False,
            f"Please choose an option from 1 to {len(accounts)}."
        )

    selected_account = accounts[
        option_number - 1
    ]

    email = selected_account["email"]
    profile = selected_account["profile"]

    success, _ = open_chrome(
        "https://mail.google.com",
        profile_directory=profile
    )

    if not success:

        return (
            False,
            f"I could not open Gmail for {email}."
        )

    return (
        True,
        f"Opening Gmail for {email}."
    )


# ============================================================
# Open Gmail
# ============================================================

def open_gmail(email=None):
    """
    Open Gmail.

    If email is supplied, use that Chrome account.
    """

    success, message = open_chrome(
        "https://mail.google.com",
        email=email
    )

    return (
        success,
        message
    )


# ============================================================
# Open Website
# ============================================================

def open_website(
    url,
    email=None
):
    """
    Open a website in Chrome.

    If email is supplied, use that Chrome profile.
    """

    if not url:

        return (
            False,
            "No website was provided."
        )

    url = str(url).strip()

    if not url.startswith(
        ("http://", "https://")
    ):

        url = "https://" + url

    return open_chrome(
        url,
        email=email
    )


# ============================================================
# Search Web
# ============================================================

def search_web(
    query,
    email=None
):
    """
    Search Google for a query.
    """

    if not query:

        return (
            False,
            "No search query was provided."
        )

    encoded_query = urllib.parse.quote_plus(
        str(query).strip()
    )

    url = (
        "https://www.google.com/search?q="
        + encoded_query
    )

    return open_chrome(
        url,
        email=email
    )