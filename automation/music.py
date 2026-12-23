"""Pheobe - play music by searching YouTube."""

import urllib.parse

from automation.browser import open_website
from config import YOUTUBE_SEARCH_URL


def play_music(song):
    """Search YouTube for `song` and show the results in Chrome.

    Returns (success, message).
    """
    song = (song or "").strip()

    if not song:
        return False, "Which song should I play? Say play, followed by the song name."

    url = YOUTUBE_SEARCH_URL.format(query=urllib.parse.quote_plus(song))
    success, message = open_website(url)

    if success:
        return True, f"Showing YouTube results for {song}."

    return False, message
