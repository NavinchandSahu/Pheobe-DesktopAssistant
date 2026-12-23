"""
Phoebe - NLP Desktop Assistant
"""

from speech.speech import listen, speak
from nlp.intent_classifier import predict_intent
from nlp.entity_extractor import (
    extract_entities,
    extract_account_option,
    is_open_command,
)

from automation.browser import (
    get_signed_in_accounts,
    open_account_by_number,
    open_website,
)

from automation.commands import execute_intent, extract_website_from_command


waiting_for_account = False


def handle_account_selection(command):
    global waiting_for_account

    option = extract_account_option(command)

    if option is None:
        message = "Please say an option number, such as option 1 or option 2."
        print(f"Phoebe: {message}")
        speak(message)
        return

    success, message = open_account_by_number(option)

    print(f"Phoebe: {message}")
    speak(message)

    if success:
        waiting_for_account = False


def handle_show_accounts():
    global waiting_for_account

    accounts = get_signed_in_accounts()

    if not accounts:
        message = "I could not find any signed-in Chrome accounts."
        print(f"Phoebe: {message}")
        speak(message)
        waiting_for_account = False
        return

    message = (
        f"I found {len(accounts)} signed-in Chrome accounts. "
        "Please choose an option."
    )

    print(f"Phoebe: {message}")
    speak(message)

    for index, account in enumerate(accounts, start=1):
        option_message = f"Option {index}: {account.get('email', '')}"
        print(f"Phoebe: {option_message}")
        speak(option_message)

    waiting_for_account = True


def is_show_accounts_command(command_lower):
    commands = {
        "show accounts", "show my accounts", "show account", "show my account",
        "accounts", "list accounts", "list my accounts",
        "show gmail accounts", "show my gmail accounts",
        "show chrome accounts", "show my chrome accounts",
        "what accounts are signed in", "which accounts are signed in",
        "which gmail accounts are signed in", "which accounts are available",
        "what accounts are available", "what are my accounts",
        "show available accounts", "display my accounts",
        "display my gmail accounts", "list my gmail accounts",
        "tell me my accounts", "tell me my signed in accounts",
    }
    return command_lower in commands


def is_switch_account_command(command_lower):
    commands = {
        "switch account", "switch accounts", "switch my account",
        "switch gmail account", "switch chrome account",
        "change account", "change my account",
        "change gmail account", "change chrome account",
    }
    return command_lower in commands


def is_website_command(command):
    text = command.lower().strip()

    return text.startswith((
        "open ",
        "launch ",
        "start ",
        "visit ",
        "go to ",
        "please open ",
        "can you open ",
        "could you open ",
    ))


def website_name(url):
    names = {
        "youtube": "YouTube",
        "google": "Google",
        "linkedin": "LinkedIn",
        "github": "GitHub",
        "gmail": "Gmail",
        "facebook": "Facebook",
        "instagram": "Instagram",
        "twitter": "Twitter",
        "x.com": "X",
        "whatsapp": "WhatsApp",
        "amazon": "Amazon",
        "flipkart": "Flipkart",
        "chatgpt": "ChatGPT",
    }

    lower_url = url.lower()

    for key, name in names.items():
        if key in lower_url:
            return name

    return url


def open_requested_website(command, entities=None):
    if entities is None:
        entities = {}

    url = entities.get("url")

    if not url:
        url = extract_website_from_command(command)

    if not url:
        return False

    success, message = open_website(url)

    if success:
        message = f"Opening {website_name(url)}."

    print(f"Phoebe: {message}")
    speak(message)

    return True


BROWSER_TARGETS = {
    "chrome", "google chrome", "browser", "web browser", "chrome browser",
    "internet", "the internet",
}

EXIT_PHRASES = [
    "exit", "quit", "close phoebe", "stop phoebe",
    "goodbye", "bye", "exit the assistant",
    "quit the assistant", "close the program",
    "stop the assistant",
]


def handle_command(command):
    """Process one command (used by both the CLI loop and the GUI).

    Returns True if the assistant should exit.
    """
    global waiting_for_account

    command = (command or "").strip()
    if not command:
        return False

    print(f"You: {command}")
    command_lower = command.lower()

    if command_lower in EXIT_PHRASES:
        message = "Goodbye."
        print(f"Phoebe: {message}")
        speak(message)
        return True

    if waiting_for_account:
        if is_show_accounts_command(command_lower) or is_switch_account_command(command_lower):
            handle_show_accounts()
            return False

        if extract_account_option(command) is not None:
            handle_account_selection(command)
            return False

        message = "Please choose an account option, for example option 1."
        print(f"Phoebe: {message}")
        speak(message)
        return False

    if is_show_accounts_command(command_lower) or is_switch_account_command(command_lower):
        handle_show_accounts()
        return False

    if extract_account_option(command) is not None:
        handle_account_selection(command)
        return False

    try:
        entities = extract_entities(command)
    except Exception as error:
        print(f"Phoebe: Entity extraction error: {error}")
        entities = {}

    # Resolve common website commands before NLP confidence can block them.
    if is_website_command(command):
        url = entities.get("url") or extract_website_from_command(command)

        if url:
            open_requested_website(command, {"url": url})
            return False

    intent = None
    confidence = 1.0

    # "play <song>" is resolved first, so a song title can never trigger
    # another command (works even before retraining).
    if "song" in entities:
        intent = "PLAY_MUSIC"

    # brightness up/down
    elif "brightness" in entities:
        intent = "BRIGHTNESS_UP" if entities["brightness"] == "up" else "BRIGHTNESS_DOWN"

    # tab / window shortcuts
    elif "shortcut" in entities:
        intent = entities["shortcut"]

    # "open chrome" / "open my browser" must never be searched for as a file.
    elif is_open_command(command) and entities.get("target") in BROWSER_TARGETS:
        intent = "OPEN_BROWSER"

    # "open <name> file/folder": the user said what it is, so skip guessing.
    elif is_open_command(command) and entities.get("target_kind"):
        intent = (
            "OPEN_FOLDER" if entities["target_kind"] == "folder" else "OPEN_FILE"
        )

    if intent is None:
        try:
            result = predict_intent(command)
        except Exception as error:
            print(f"Phoebe: NLP error: {error}")
            return False

        if isinstance(result, tuple):
            intent = result[0]
            confidence = result[1] if len(result) > 1 else 1.0
        else:
            intent = result
            confidence = 1.0

        try:
            confidence = float(confidence)
        except (TypeError, ValueError):
            confidence = 1.0

    print(f"NLP Intent: {intent} | Confidence: {confidence:.3f}")

    if intent in ["SHOW_ACCOUNTS", "SWITCH_ACCOUNT"]:
        handle_show_accounts()
        return False

    if intent == "OPEN_WEBSITE":
        if open_requested_website(command, entities):
            return False

        message = (
            "I could not identify the website. "
            "Please say something like open YouTube or open Google."
        )
        print(f"Phoebe: {message}")
        speak(message)
        return False

    try:
        response = execute_intent(intent, entities, command)
    except Exception as error:
        print(f"Phoebe: I couldn't execute that command. {error}")
        return False

    should_exit = False

    if isinstance(response, dict):
        message = response.get("message", "Done.")

        if response.get("wait_for_account", False):
            waiting_for_account = True

        should_exit = bool(response.get("exit", False))
    else:
        message = str(response)

    print(f"Phoebe: {message}")
    speak(message)

    return should_exit


def main():
    greeting = "Hello, I am Phoebe. How can I help you?"
    print(f"Phoebe: {greeting}")
    speak(greeting)

    while True:
        command = listen()

        if not command or not command.strip():
            continue

        if handle_command(command):
            break


if __name__ == "__main__":
    main()
