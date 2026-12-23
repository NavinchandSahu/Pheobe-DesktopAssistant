"""Phoebe configuration."""

WAKE_WORD = "phoebe"

# Set to False if you want Phoebe to listen continuously.
USE_WAKE_WORD = False

# Speech recognition
LISTEN_TIMEOUT = 5
PHRASE_TIME_LIMIT = 10

# NLP
CONFIDENCE_THRESHOLD = 0.45

# Chrome profile discovery
CHROME_LOCAL_STATE_PATH = (
    r"%LOCALAPPDATA%\Google\Chrome\User Data\Local State"
)

# Default search engine
SEARCH_URL = "https://www.google.com/search?q={query}"

# Music: songs are searched on YouTube and the results page is shown.
YOUTUBE_SEARCH_URL = "https://www.youtube.com/results?search_query={query}"

# System controls: how much one "up" / "down" command changes things (percent).
VOLUME_STEP = 5
BRIGHTNESS_STEP = 10
