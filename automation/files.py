"""
Pheobe - file and folder helpers.

Opens ANY file or folder the user names (not just a hard-coded list):
  1. Well-known folders (Desktop, Downloads ...) and drives ("D drive") open instantly.
  2. Everything else is searched for by name - first in the user's own folders,
     then across all drives - using fuzzy matching so small speech-recognition
     errors ("assignment two" / "assignment 2") still work.
"""

import difflib
import os
import re
import string
import subprocess
import sys
import time
from pathlib import Path

# ------------------------------------------------------------
# Settings
# ------------------------------------------------------------

MIN_SCORE = 60            # below this a candidate is not considered a match
PRIORITY_TIME_LIMIT = 8   # seconds spent searching the user's own folders
FULL_TIME_LIMIT = 25      # total seconds, including the other drives

# Directories that are never worth searching (system / junk / huge).
SKIP_DIRS = {
    "windows", "program files", "program files (x86)", "programdata",
    "$recycle.bin", "system volume information", "appdata", "node_modules",
    "site-packages", "venv", ".venv", "__pycache__", "recovery",
    "msocache", "perflogs", "$windows.~bt", "windows.old",
}

NUMBER_WORDS = {
    "zero": "0", "one": "1", "two": "2", "three": "3", "four": "4",
    "five": "5", "six": "6", "seven": "7", "eight": "8", "nine": "9",
    "ten": "10",
}


# ------------------------------------------------------------
# Known folders / drives
# ------------------------------------------------------------

def _user_dirs():
    home = Path.home()
    dirs = {
        "desktop": home / "Desktop",
        "documents": home / "Documents",
        "downloads": home / "Downloads",
        "pictures": home / "Pictures",
        "music": home / "Music",
        "videos": home / "Videos",
        "home": home,
    }
    # OneDrive often redirects Desktop / Documents / Pictures.
    for env in ("OneDrive", "OneDriveConsumer", "OneDriveCommercial"):
        base = os.environ.get(env)
        if not base:
            continue
        base = Path(base)
        for key, sub in (("desktop", "Desktop"), ("documents", "Documents"),
                         ("pictures", "Pictures")):
            if (base / sub).exists() and not dirs[key].exists():
                dirs[key] = base / sub
    return dirs


FOLDER_ALIASES = {
    "desktop": "desktop",
    "documents": "documents", "document": "documents", "docs": "documents",
    "downloads": "downloads", "download": "downloads",
    "pictures": "pictures", "picture": "pictures", "photos": "pictures",
    "music": "music", "songs": "music",
    "videos": "videos", "video": "videos",
    "home": "home",
}


def _drive_from_name(name):
    """'d drive' / 'drive d' / 'local disk d' -> Path('D:\\') (Windows only)."""
    if os.name != "nt":
        return None
    m = re.fullmatch(
        r"(?:(?:local disk|drive)\s+([a-z]))|(?:([a-z])\s+drive)",
        name.strip().lower(),
    )
    if m:
        letter = (m.group(1) or m.group(2)).upper()
        root = Path(f"{letter}:\\")
        if root.exists():
            return root
    return None


# ------------------------------------------------------------
# Opening
# ------------------------------------------------------------

def _open_path(path):
    path = str(path)
    if hasattr(os, "startfile"):               # Windows
        os.startfile(path)
    elif sys.platform == "darwin":
        subprocess.Popen(["open", path])
    else:
        subprocess.Popen(["xdg-open", path])


# ------------------------------------------------------------
# Matching
# ------------------------------------------------------------

def _norm(text):
    """Lower-case, number-words -> digits, punctuation -> spaces."""
    text = text.lower()
    text = re.sub(r"[_\-.]+", " ", text)
    text = re.sub(r"[^a-z0-9\s]", "", text)
    words = [NUMBER_WORDS.get(w, w) for w in text.split()]
    return " ".join(words)


def _score(query, candidate_name, is_file):
    """Return 0-100 describing how well candidate_name matches query."""
    q = _norm(query)
    if not q:
        return 0

    stem = Path(candidate_name).stem if is_file else candidate_name
    full = _norm(candidate_name)
    c = _norm(stem)
    if not c:
        return 0

    if q in (c, full):
        return 100
    if c.startswith(q):
        return 90
    q_tokens = q.split()
    c_tokens, full_tokens = set(c.split()), set(full.split())
    if all(t in c_tokens for t in q_tokens) or all(t in full_tokens for t in q_tokens):
        return 85
    if len(q) >= 3 and q in c:
        return 75
    # fuzzy fallback for mis-heard words
    ratio = difflib.SequenceMatcher(None, q, c).ratio()
    if ratio >= 0.8:
        return int(ratio * 70)
    return 0


def _search_roots():
    """(priority_roots, other_roots)."""
    dirs = _user_dirs()
    priority = []
    for key in ("desktop", "documents", "downloads", "pictures", "music", "videos"):
        p = dirs[key]
        if p.exists() and p not in priority:
            priority.append(p)

    others = []
    if os.name == "nt":
        for letter in string.ascii_uppercase:
            root = Path(f"{letter}:\\")
            if root.exists():
                others.append(root)
    else:
        others.append(dirs["home"])
    return priority, others


def _walk(root, deadline, seen):
    """os.walk with pruning of junk dirs, hidden dirs, and a time limit."""
    for current, subdirs, files in os.walk(str(root), onerror=lambda e: None):
        if time.time() > deadline:
            return
        real = os.path.realpath(current)
        if real in seen:
            subdirs[:] = []
            continue
        seen.add(real)
        subdirs[:] = [
            d for d in subdirs
            if d.lower() not in SKIP_DIRS and not d.startswith(".")
        ]
        yield current, subdirs, files


# Spoken file-type words -> extensions ("open the excel file budget").
TYPE_WORDS = {
    "excel": (".xlsx", ".xls", ".csv"), "spreadsheet": (".xlsx", ".xls", ".csv"),
    "word": (".docx", ".doc"), "powerpoint": (".pptx", ".ppt"),
    "ppt": (".pptx", ".ppt"), "pdf": (".pdf",), "text": (".txt",),
    "image": (".png", ".jpg", ".jpeg", ".gif"), "photo": (".png", ".jpg", ".jpeg"),
    "picture": (".png", ".jpg", ".jpeg"), "video": (".mp4", ".mkv", ".avi"),
    "audio": (".mp3", ".wav"), "python": (".py",),
}


def _split_type_word(name):
    """'excel budget' -> ('budget', ('.xlsx', '.xls', '.csv')); else (name, None)."""
    words = name.lower().split()
    if len(words) >= 2:
        for i in (0, len(words) - 1):
            if words[i] in TYPE_WORDS:
                rest = " ".join(words[:i] + words[i + 1:])
                return rest, TYPE_WORDS[words[i]]
    return name, None


def search(name, prefer="file", exts=None, progress=None):
    """
    Walk the disk once, looking for BOTH files and folders called `name`.

    Returns {"file": (Path|None, score), "folder": (Path|None, score)}.
    `prefer` decides which kind decides whether the other drives are searched.
    """
    start = time.time()
    priority, others = _search_roots()
    best = {"file": [None, 0, 0.0], "folder": [None, 0, 0.0]}  # path, score, mtime
    seen = set()

    def consider(kind, path, score):
        if score < MIN_SCORE:
            return
        try:
            mtime = path.stat().st_mtime
        except OSError:
            mtime = 0.0
        if (score, mtime) > (best[kind][1], best[kind][2]):
            best[kind][:] = [path, score, mtime]

    def scan(roots, deadline):
        for root in roots:
            for current, subdirs, files in _walk(root, deadline, seen):
                base = Path(current)
                for d in subdirs:
                    consider("folder", base / d, _score(name, d, False))
                for f in files:
                    if exts and not f.lower().endswith(exts):
                        continue
                    consider("file", base / f, _score(name, f, True))
            if best[prefer][1] == 100 or time.time() > deadline:
                return

    scan(priority, start + PRIORITY_TIME_LIMIT)

    # A strong match of the wanted kind in the user's own folders is enough;
    # otherwise look across every drive too.
    if best[prefer][1] < 85 and time.time() < start + FULL_TIME_LIMIT:
        if progress:
            progress("Still searching your other drives...")
        scan(others, start + FULL_TIME_LIMIT)

    return {k: (v[0], v[1]) for k, v in best.items()}


def find_path(name, kind="file", progress=None):
    """Best match for one kind: (Path, score) or (None, 0)."""
    return search(name, prefer=kind, progress=progress)[kind]


# ------------------------------------------------------------
# Public API (used by automation/commands.py)
# ------------------------------------------------------------

def _known_folder(name):
    """Instant paths: Desktop, Downloads ... and 'D drive'. Returns (Path, label) or None."""
    alias = FOLDER_ALIASES.get(name.strip().lower())
    if alias:
        path = _user_dirs().get(alias)
        if path and path.exists():
            return path, alias
    drive = _drive_from_name(name)
    if drive:
        return drive, f"{drive.drive} drive"
    return None


def open_item(name, kind=None, progress=None):
    """
    Open the file or folder called `name`.

    kind: 'file', 'folder' or None (unknown). The preferred kind is tried
    first, and the other kind is used if nothing matches, so a misclassified
    command still works. Returns (success, message).
    """
    name = str(name or "").strip()
    if not name:
        return False, "Which file or folder should I open?"

    # 1) well-known folders and drives open instantly
    known = _known_folder(name)
    if known and kind != "file":
        _open_path(known[0])
        return True, f"Opening {known[1]}."

    prefer = kind or "file"

    # 2) "resume" should also find a CV
    queries = [name]
    if name.lower() in ("resume", "cv"):
        queries = ["resume", "cv"]

    exts = None
    clean_name, type_exts = _split_type_word(name) if prefer == "file" else (name, None)

    attempts = [(q, None) for q in queries]
    if type_exts:
        attempts.insert(0, (clean_name, type_exts))   # try the typed search first

    for query, ext_filter in attempts:
        found = search(query, prefer=prefer, exts=ext_filter, progress=progress)
        order = ["folder", "file"] if prefer == "folder" else ["file", "folder"]
        if ext_filter:
            order = ["file"]
        for k in order:
            path, _ = found[k]
            if path:
                _open_path(path)
                label = "folder " if k == "folder" else ""
                return True, f"Opening {label}{path.name}."
        # strong enough result found for the first query -> stop trying aliases
    return False, f"I could not find a file or folder named {name}."


def open_folder(folder, progress=None):
    """Open a folder by (spoken) name. Returns (success, message)."""
    if not folder or not str(folder).strip():
        return False, "Which folder should I open?"
    return open_item(folder, "folder", progress)


def open_file(name, progress=None):
    """Open a file by (spoken) name. Returns (success, message)."""
    if not name or not str(name).strip():
        return False, "Which file should I open?"
    return open_item(name, "file", progress)
