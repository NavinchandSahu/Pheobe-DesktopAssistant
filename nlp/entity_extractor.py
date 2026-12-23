"""
Phoebe entity extraction.

Handles:
- Account option numbers
- Basic email extraction
- File / folder names ("open my project report", "open the photos folder")
- Song names ("play shape of you")
"""

import re


# ============================================================
# Number Words
# ============================================================

NUMBER_WORDS = {
    "zero": 0,
    "one": 1,
    "two": 2,
    "three": 3,
    "four": 4,
    "five": 5,
    "six": 6,
    "seven": 7,
    "eight": 8,
    "nine": 9,
    "ten": 10,
}


# ============================================================
# Account Option Extraction
# ============================================================

def extract_account_option(text):
    """
    Detect account selection.

    Supported examples:

        option 1
        option 2
        option one
        option two
        number 1
        number two
        one
        two
        3
    """

    if not text:
        return None

    text = text.lower().strip()

    # --------------------------------------------
    # option 1
    # option 2
    # --------------------------------------------

    match = re.search(
        r"\boption\s+(\d+)\b",
        text
    )

    if match:
        return int(match.group(1))

    # --------------------------------------------
    # option one
    # option two
    # --------------------------------------------

    words = "|".join(NUMBER_WORDS.keys())

    match = re.search(
        rf"\boption\s+({words})\b",
        text
    )

    if match:
        return NUMBER_WORDS[match.group(1)]

    # --------------------------------------------
    # number 1
    # number 2
    # --------------------------------------------

    match = re.search(
        r"\bnumber\s+(\d+)\b",
        text
    )

    if match:
        return int(match.group(1))

    # --------------------------------------------
    # number one
    # number two
    # --------------------------------------------

    match = re.search(
        rf"\bnumber\s+({words})\b",
        text
    )

    if match:
        return NUMBER_WORDS[match.group(1)]

    # --------------------------------------------
    # Just "one", "two", "three"
    # --------------------------------------------

    if text in NUMBER_WORDS:

        return NUMBER_WORDS[text]

    # --------------------------------------------
    # Just "1", "2", "3"
    # --------------------------------------------

    if text.isdigit():

        return int(text)

    return None


# ============================================================
# Email Extraction
# ============================================================

def normalize_email_speech(text):
    """
    Convert spoken email symbols into normal email format.

    Examples:

        john at gmail dot com
        john at the rate gmail dot com
        john at gmail.com

    become:

        john@gmail.com
    """

    if not text:
        return ""

    text = text.lower().strip()

    replacements = {
        " at the rate ": "@",
        " at rate ": "@",
        " at ": "@",
        " dot ": ".",
        " period ": ".",
        " underscore ": "_",
        " dash ": "-",
        " hyphen ": "-",
    }

    # Apply longer phrases first.
    for old, new in replacements.items():

        text = text.replace(old, new)

    # Remove spaces around @ and .
    text = re.sub(
        r"\s*@\s*",
        "@",
        text
    )

    text = re.sub(
        r"\s*\.\s*",
        ".",
        text
    )

    # Remove remaining spaces.
    text = re.sub(
        r"\s+",
        "",
        text
    )

    return text


# ============================================================
# File / Folder Target Extraction
# ============================================================

FILE_EXTENSIONS = (
    "pdf|docx|doc|txt|pptx|ppt|xlsx|xls|csv|png|jpg|jpeg|gif|mp3|mp4|wav|"
    "zip|rar|py|java|cpp|html|json|md|ipynb"
)

OPEN_PREFIX = re.compile(
    r"^(?:(?:hey|ok|okay)\s+(?:phoebe|pheobe)\s+)?"
    r"(?:(?:please|can you|could you|would you)\s+)*"
    r"(?:find and open|locate and open|open up|open|launch|start|show me|show|"
    r"go to|locate|take me to)\s+",
    re.IGNORECASE,
)

FILLER_WORDS = {"my", "the", "a", "an", "named", "called", "name", "please", "me"}


def is_open_command(text):
    """True if the command begins with an open/launch style verb."""
    return bool(text and OPEN_PREFIX.match(text.strip()))


def extract_open_target(text):
    """
    Pull the file or folder name out of an open command.

    Returns (target, kind) where kind is "file", "folder" or None
    (None = user did not say which).

        "open my resume"                    -> ("resume", None)
        "open the project report file"      -> ("project report", "file")
        "open my college photos folder"     -> ("college photos", "folder")
        "open report dot pdf"               -> ("report.pdf", "file")
    """
    if not text:
        return "", None

    t = text.lower().strip()
    m = OPEN_PREFIX.match(t)
    if not m:
        return "", None
    t = t[m.end():]

    # spoken extension: "report dot pdf" -> "report.pdf"
    t = re.sub(rf"\s+dot\s+({FILE_EXTENSIONS})\b", r".\1", t)

    kind = None
    if re.search(r"\b(folder|directory|dir)\b", t):
        kind = "folder"
    elif re.search(r"\b(file|document)\b", t):
        kind = "file"

    t = re.sub(r"\b(folder|directory|dir|file)\b", " ", t)
    words = [w for w in t.split() if w not in FILLER_WORDS]
    target = " ".join(words).strip(" .,")

    if kind is None and re.search(rf"\.({FILE_EXTENSIONS})$", target):
        kind = "file"

    return target, kind


# ============================================================
# Song Extraction
# ============================================================

PLAY_PATTERNS = [
    r"^(?:(?:please|can you|could you|would you)\s+)*"
    r"(?:play|put on|stream)(?:\s+(.*))?$",
    r"^(?:i\s+(?:want|wanna|would like)\s+to\s+(?:listen to|hear|play))\s+(.*)$",
    r"^(?:listen to)\s+(.*)$",
]

NO_SONG = {"", "music", "song", "songs", "a song", "some music", "something",
           "some songs", "a track", "track"}


def extract_song_name(text):
    """
    Detect a "play <song>" request.

    Returns None if the command is not a play request, "" if it is a play
    request without a song title, otherwise the song title.

        "play shape of you"                 -> "shape of you"
        "play the song believer on youtube" -> "believer"
        "can you play kesariya please"      -> "kesariya"
        "play music"                        -> ""
        "open chrome"                       -> None
    """
    if not text:
        return None

    t = text.strip()

    for pattern in PLAY_PATTERNS:
        m = re.match(pattern, t, re.IGNORECASE)
        if not m:
            continue

        song = (m.group(1) or "").strip()
        song = re.sub(r"\s+(?:on|in|from|using)\s+(?:youtube|you tube|yt)\b.*$", "",
                      song, flags=re.IGNORECASE)
        song = re.sub(r"\s+please$", "", song, flags=re.IGNORECASE)
        song = re.sub(r"^(?:me\s+)?(?:the\s+|some\s+|a\s+)?"
                      r"(?:song|songs|music|track|video)\s+"
                      r"(?:called\s+|named\s+)?", "", song, flags=re.IGNORECASE)
        song = song.strip(" .,")

        return "" if song.lower() in NO_SONG else song

    return None


# ============================================================
# Brightness Direction
# ============================================================

BRIGHT_UP_WORDS = r"increase|raise|up|more|higher|brighter|boost|brighten|maximum|max"
BRIGHT_DOWN_WORDS = r"decrease|lower|down|less|reduce|dim|dimmer|darker|reduced|minimum"


def extract_brightness_direction(text):
    """
    Detect brightness commands.

    Returns "up", "down", or None if the command is not about brightness.

        "increase the brightness"   -> "up"
        "make the screen brighter"  -> "up"
        "lower brightness"          -> "down"
        "dim the screen"            -> "down"
        "turn up the volume"        -> None
    """
    if not text:
        return None

    t = text.lower()

    mentions = re.search(
        r"\bbrightness\b|\bbrighter\b|\bdimmer\b|\bdarker\b|\bdim\b|\bbrighten\b", t
    )
    if not mentions:
        return None

    # words that already say the direction ("brighter", "dim") count too
    if re.search(rf"\b({BRIGHT_DOWN_WORDS})\b", t):
        return "down"
    if re.search(rf"\b({BRIGHT_UP_WORDS})\b", t):
        return "up"
    return None


# ============================================================
# Tab / Window Shortcut Detection
# ============================================================

def extract_shortcut(text):
    """
    Detect tab and window commands.

    Returns one of NEXT_TAB, PREVIOUS_TAB, NEW_TAB, CLOSE_TAB, NEW_WINDOW,
    SWITCH_WINDOW - or None if the command is not about tabs or windows.

        "switch tab" / "next tab" / "control tab"   -> NEXT_TAB
        "previous tab" / "go back a tab"             -> PREVIOUS_TAB
        "open a new tab"                             -> NEW_TAB
        "close this tab" / "remove tab"              -> CLOSE_TAB
        "open new window"                            -> NEW_WINDOW
        "switch window" / "alt tab"                  -> SWITCH_WINDOW
    """
    if not text:
        return None

    t = text.lower().strip()

    # spoken key combinations
    if re.search(r"\balt\s*-?\s*tab\b", t):
        return "SWITCH_WINDOW"
    if re.search(r"\b(?:ctrl|control)\s*-?\s*shift\s*-?\s*tab\b", t):
        return "PREVIOUS_TAB"
    if re.search(r"\b(?:ctrl|control)\s*-?\s*tab\b", t):
        return "NEXT_TAB"

    has_tab = re.search(r"\btabs?\b", t)
    has_window = re.search(r"\bwindow\b", t)          # singular only: avoids "windows settings"

    if has_tab:
        if re.search(r"\ball\b", t):                  # never close "all tabs" by accident
            return None
        if re.search(r"\b(close|remove|delete|kill|shut)\b", t):
            return "CLOSE_TAB"
        if re.search(r"\b(new|open|create|add)\b", t):
            return "NEW_TAB"
        if re.search(r"\b(previous|prev|back|last|left|before)\b", t):
            return "PREVIOUS_TAB"
        if re.search(r"\b(next|switch|change|move|forward|right|go|another|other)\b", t):
            return "NEXT_TAB"

    if has_window:
        if re.search(r"\bnew\b", t):
            return "NEW_WINDOW"
        if re.search(r"\b(switch|change|next|another|other|alternate|toggle)\b", t):
            return "SWITCH_WINDOW"

    if re.search(r"\bswitch\s+(?:the\s+|between\s+)?(?:app|apps|application|applications)\b", t):
        return "SWITCH_WINDOW"

    return None


# ============================================================
# General Entity Extraction
# ============================================================

def extract_entities(text):
    """
    Extract entities from Phoebe command.
    """

    entities = {}

    option = extract_account_option(text)

    if option is not None:

        entities["account_option"] = option

    normalized_email = normalize_email_speech(text)

    email_match = re.search(
        r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}",
        normalized_email
    )

    if email_match:

        entities["email"] = email_match.group(0).lower()

    direction = extract_brightness_direction(text)

    if direction:

        entities["brightness"] = direction

    shortcut = extract_shortcut(text)

    if shortcut:

        entities["shortcut"] = shortcut

    song = extract_song_name(text)

    if song is not None:

        entities["song"] = song

    if is_open_command(text):

        target, kind = extract_open_target(text)

        if target:

            entities["target"] = target

        if kind:

            entities["target_kind"] = kind

    return entities