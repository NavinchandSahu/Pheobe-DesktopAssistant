"""
Phoebe - Intent to Action Dispatcher
Handles NLP intents and executes desktop actions.
"""

import re

from automation.browser import (
    open_chrome,
    open_gmail,
    open_website,
    search_web,
    show_accounts,
    open_account_by_number,
)

from automation.files import open_item

from automation.music import play_music

from automation.system import (
    take_screenshot,
    lock_computer,
    shutdown_computer,
    restart_computer,
    cancel_shutdown,
    volume_up,
    volume_down,
    brightness_up,
    brightness_down,
    next_tab,
    previous_tab,
    new_tab,
    new_window,
    close_tab,
    switch_window,
)


# ============================================================
# Website Resolver
# ============================================================

WEBSITE_MAP = {
    "youtube": "https://www.youtube.com",
    "google": "https://www.google.com",
    "linkedin": "https://www.linkedin.com",
    "gmail": "https://mail.google.com",
    "github": "https://github.com",
    "facebook": "https://www.facebook.com",
    "instagram": "https://www.instagram.com",
    "twitter": "https://twitter.com",
    "x": "https://x.com",
    "whatsapp": "https://web.whatsapp.com",
    "amazon": "https://www.amazon.in",
    "flipkart": "https://www.flipkart.com",
    "chatgpt": "https://chatgpt.com",
}


def extract_website_from_command(command):
    """
    Convert spoken website names into URLs.

    Examples:
        open youtube
        visit google
        open linkedin
        open youtube.com
    """

    if not command:
        return None

    text = command.lower().strip()

    # A request that names a file/folder is never a website.
    if re.search(r"\b(file|folder|directory)\b", text):
        return None

    # Remove common command words (whole words only)
    cleaned = text

    remove_words = [
        "open",
        "launch",
        "start",
        "visit",
        "go to",
        "please",
        "website",
        "site",
        "the",
        "my",
        "can you",
        "could you",
    ]

    for word in remove_words:
        cleaned = re.sub(rf"\b{re.escape(word)}\b", " ", cleaned)

    cleaned = " ".join(cleaned.split())

    # Direct known website
    if cleaned in WEBSITE_MAP:
        return WEBSITE_MAP[cleaned]

    # Check whether a known website is mentioned as a whole word
    # (single-letter names such as "x" only count for an exact match above).
    for name, url in WEBSITE_MAP.items():

        if len(name) > 1 and re.search(rf"\b{re.escape(name)}\b", text):
            return url

    # Detect normal domains
    domain_match = re.search(
        r"\b(?:https?://)?(?:www\.)?[a-zA-Z0-9-]+\."
        r"(?:com|org|net|in|edu|gov|co|io|ai)\b",
        text,
    )

    if domain_match:
        domain = domain_match.group(0)

        if not domain.startswith("http"):
            domain = "https://" + domain

        return domain

    return None


# ============================================================
# Search Query Extraction
# ============================================================

def extract_search_query(command, entities):
    """
    Get search query from entities or spoken command.
    """

    if entities:
        query = entities.get("query")

        if query:
            return query.strip()

    text = command.strip()

    patterns = [
        r"search(?: for)? (.+)",
        r"google (.+)",
        r"look up (.+)",
        r"find information about (.+)",
        r"find (.+)",
    ]

    for pattern in patterns:

        match = re.search(
            pattern,
            text,
            re.IGNORECASE,
        )

        if match:
            return match.group(1).strip()

    return ""


# ============================================================
# Account Summary
# ============================================================

def account_summary():
    """
    Return signed-in Chrome accounts.
    """

    from automation.browser import get_signed_in_accounts

    accounts = get_signed_in_accounts()

    if not accounts:

        return (
            "I could not detect any signed-in Chrome accounts."
        )

    lines = [
        f"I found {len(accounts)} signed-in Chrome accounts.",
        "Please choose an option.",
    ]

    for index, account in enumerate(accounts, start=1):

        lines.append(
            f"Option {index}: {account['email']}"
        )

    return "\n".join(lines)


# intent -> (function that presses the shortcut, spoken reply)
SHORTCUT_ACTIONS = {
    "NEXT_TAB": (next_tab, "Switching to the next tab."),
    "PREVIOUS_TAB": (previous_tab, "Switching to the previous tab."),
    "NEW_TAB": (new_tab, "Opening a new tab."),
    "NEW_WINDOW": (new_window, "Opening a new window."),
    "CLOSE_TAB": (close_tab, "Closing the current tab."),
    "SWITCH_WINDOW": (switch_window, "Switching window."),
}


# ============================================================
# File / Folder / Music helpers
# ============================================================

def open_path_command(entities, command, default_kind=None):
    """Open any file or folder the user named."""

    target = (entities or {}).get("target") or (entities or {}).get("file") \
        or (entities or {}).get("folder")

    kind = (entities or {}).get("target_kind") or default_kind

    if not target:

        return {
            "success": False,
            "message": "Please tell me which file or folder to open.",
            "wait_for_account": False,
        }

    print(f"Searching for {target}...")

    success, message = open_item(target, kind, progress=print)

    return {
        "success": success,
        "message": message,
        "wait_for_account": False,
    }


def play_music_command(entities, command):
    """Search the requested song on YouTube."""

    from nlp.entity_extractor import extract_song_name

    song = (entities or {}).get("song")

    if song is None:
        song = extract_song_name(command) or ""

    success, message = play_music(song)

    return {
        "success": success,
        "message": message,
        "wait_for_account": False,
    }


# ============================================================
# Main Intent Executor
# ============================================================

def execute_intent(intent, entities=None, command=""):
    """
    Execute an NLP intent.

    Returns:
        dict:
            success
            message
            wait_for_account
    """

    if entities is None:
        entities = {}

    command = command or ""

    # ========================================================
    # SHOW ACCOUNTS
    # ========================================================

    if intent == "SHOW_ACCOUNTS":

        return {
            "success": True,
            "message": account_summary(),
            "wait_for_account": True,
        }

    # ========================================================
    # SWITCH ACCOUNT
    # ========================================================

    if intent == "SWITCH_ACCOUNT":

        return {
            "success": True,
            "message": account_summary(),
            "wait_for_account": True,
        }

    # ========================================================
    # ACCOUNT OPTION
    # ========================================================

    option = entities.get("account_option")

    if option is not None:

        success, message = open_account_by_number(
            option
        )

        return {
            "success": success,
            "message": message,
            "wait_for_account": False,
        }

    # ========================================================
    # OPEN BROWSER
    # ========================================================

    if intent == "OPEN_BROWSER":

        success, message = open_chrome(
            "https://www.google.com"
        )

        return {
            "success": success,
            "message": (
                "Opening Google Chrome."
                if success
                else message
            ),
            "wait_for_account": False,
        }

    # ========================================================
    # OPEN GMAIL
    # ========================================================

    if intent == "OPEN_GMAIL":

        success, message = open_gmail()

        return {
            "success": success,
            "message": message,
            "wait_for_account": False,
        }

    # ========================================================
    # OPEN WEBSITE
    # ========================================================

    if intent == "OPEN_WEBSITE":

        # First try entity extractor
        url = entities.get("url")

        # If entity extractor didn't find URL,
        # resolve it directly from the spoken command.
        if not url:

            url = extract_website_from_command(
                command
            )

        if not url:

            return {
                "success": False,
                "message": (
                    "I could not identify the website. "
                    "Please say something like "
                    "open YouTube or open Google."
                ),
                "wait_for_account": False,
            }

        success, message = open_website(url)

        if success:

            # Make response more natural
            website_name = url

            if "youtube" in url:
                website_name = "YouTube"

            elif "google" in url:
                website_name = "Google"

            elif "linkedin" in url:
                website_name = "LinkedIn"

            elif "github" in url:
                website_name = "GitHub"

            elif "gmail" in url:
                website_name = "Gmail"

            return {
                "success": True,
                "message": f"Opening {website_name}.",
                "wait_for_account": False,
            }

        return {
            "success": False,
            "message": message,
            "wait_for_account": False,
        }

    # ========================================================
    # SEARCH WEB
    # ========================================================

    if intent == "SEARCH_WEB":

        query = extract_search_query(
            command,
            entities,
        )

        if not query:

            return {
                "success": False,
                "message": (
                    "Please tell me what you want me "
                    "to search for."
                ),
                "wait_for_account": False,
            }

        success, message = search_web(query)

        return {
            "success": success,
            "message": (
                f"Searching Google for {query}."
                if success
                else message
            ),
            "wait_for_account": False,
        }

    # ========================================================
    # OPEN FILE
    # ========================================================

    if intent == "OPEN_FILE":

        return open_path_command(entities, command, "file")

    # ========================================================
    # OPEN FOLDER
    # ========================================================

    if intent == "OPEN_FOLDER":

        return open_path_command(entities, command, "folder")

    # ========================================================
    # PLAY MUSIC
    # ========================================================

    if intent == "PLAY_MUSIC":

        return play_music_command(entities, command)

    # ========================================================
    # SCREENSHOT
    # ========================================================

    if intent == "TAKE_SCREENSHOT":

        try:

            path = take_screenshot()

            return {
                "success": True,
                "message": (
                    f"Screenshot saved to {path}."
                ),
                "wait_for_account": False,
            }

        except Exception:

            return {
                "success": False,
                "message": (
                    "I could not take the screenshot."
                ),
                "wait_for_account": False,
            }

    # ========================================================
    # VOLUME UP
    # ========================================================

    if intent == "VOLUME_UP":

        level = volume_up()

        return {
            "success": True,
            "message": (
                f"Volume increased to {level} percent."
                if level is not None
                else "Volume increased."
            ),
            "wait_for_account": False,
        }

    # ========================================================
    # VOLUME DOWN
    # ========================================================

    if intent == "VOLUME_DOWN":

        level = volume_down()

        return {
            "success": True,
            "message": (
                f"Volume decreased to {level} percent."
                if level is not None
                else "Volume decreased."
            ),
            "wait_for_account": False,
        }

    # ========================================================
    # BRIGHTNESS UP / DOWN
    # ========================================================

    if intent in ("BRIGHTNESS_UP", "BRIGHTNESS_DOWN"):

        going_up = intent == "BRIGHTNESS_UP"

        try:
            level = brightness_up() if going_up else brightness_down()
        except Exception:
            return {
                "success": False,
                "message": (
                    "I could not change the brightness. Your display "
                    "may not support software brightness control."
                ),
                "wait_for_account": False,
            }

        return {
            "success": True,
            "message": (
                f"Brightness {'increased' if going_up else 'decreased'} "
                f"to {level} percent."
            ),
            "wait_for_account": False,
        }

    # ========================================================
    # TABS AND WINDOWS (keyboard shortcuts)
    # ========================================================

    if intent in SHORTCUT_ACTIONS:

        action, message = SHORTCUT_ACTIONS[intent]

        try:
            action()
        except Exception:
            return {
                "success": False,
                "message": (
                    "I could not send that keyboard shortcut. "
                    "This feature works on Windows only."
                ),
                "wait_for_account": False,
            }

        return {
            "success": True,
            "message": message,
            "wait_for_account": False,
        }

    # ========================================================
    # LOCK
    # ========================================================

    if intent == "LOCK_COMPUTER":

        lock_computer()

        return {
            "success": True,
            "message": "Locking the computer.",
            "wait_for_account": False,
        }

    # ========================================================
    # SHUTDOWN
    # ========================================================

    if intent == "SHUTDOWN":

        shutdown_computer()

        return {
            "success": True,
            "message": (
                "The computer will shut down in "
                "10 seconds. Say cancel shutdown "
                "if needed."
            ),
            "wait_for_account": False,
        }

    # ========================================================
    # RESTART
    # ========================================================

    if intent == "RESTART":

        restart_computer()

        return {
            "success": True,
            "message": (
                "The computer will restart in "
                "10 seconds."
            ),
            "wait_for_account": False,
        }

    # ========================================================
    # CANCEL SHUTDOWN
    # ========================================================

    if intent == "CANCEL_SHUTDOWN":

        cancel_shutdown()

        return {
            "success": True,
            "message": (
                "The pending shutdown or restart "
                "has been cancelled."
            ),
            "wait_for_account": False,
        }

    # ========================================================
    # EXIT
    # ========================================================

    if intent == "EXIT":

        return {
            "success": True,
            "message": "Goodbye.",
            "wait_for_account": False,
            "exit": True,
        }

    # ========================================================
    # UNKNOWN
    # ========================================================

    return {
        "success": False,
        "message": (
            "I understood the command, but I do not "
            "have an action for it yet."
        ),
        "wait_for_account": False,
    }