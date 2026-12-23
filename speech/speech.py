"""Speech input and text-to-speech utilities."""

import speech_recognition as sr
import pyttsx3

from config import LISTEN_TIMEOUT, PHRASE_TIME_LIMIT

_recognizer = sr.Recognizer()
_engine = pyttsx3.init()

# Why the last listen() returned nothing: "silence", "unclear", "network", "mic" or None.
last_error = None


def speak(text: str) -> None:
    """Speak text aloud."""
    _engine.say(text)
    _engine.runAndWait()


def listen() -> str:
    """Listen through the default microphone and return recognized text."""
    global last_error
    last_error = None

    with sr.Microphone() as source:
        print("Listening...")

        try:
            _recognizer.adjust_for_ambient_noise(source, duration=0.5)
            audio = _recognizer.listen(
                source,
                timeout=LISTEN_TIMEOUT,
                phrase_time_limit=PHRASE_TIME_LIMIT,
            )
        except sr.WaitTimeoutError:
            last_error = "silence"
            return ""
        except Exception as exc:
            print(f"Microphone error: {exc}")
            last_error = "mic"
            return ""

    try:
        text = _recognizer.recognize_google(audio)
        return text.strip()
    except sr.UnknownValueError:
        print("Could not understand the audio.")
        last_error = "unclear"
        return ""
    except sr.RequestError as exc:
        print(f"Speech recognition service error: {exc}")
        last_error = "network"
        return ""
