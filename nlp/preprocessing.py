"""NLP text preprocessing."""

import re

def clean_text(text: str) -> str:
    """Normalize user text while retaining meaningful words and symbols."""
    text = text.lower().strip()
    text = re.sub(r"https?://\S+", " ", text)
    text = re.sub(r"[^a-z0-9@._\-\s]", " ", text)
    text = re.sub(r"\s+", " ", text)
    return text
