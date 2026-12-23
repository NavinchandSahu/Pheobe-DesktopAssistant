"""
Phoebe NLP Intent Classifier

Loads the trained intent classification model and predicts
the intent of a user's spoken command.
"""

from pathlib import Path
import joblib


# ============================================================
# MODEL PATH
# ============================================================

BASE_DIR = Path(__file__).resolve().parent

MODEL_PATH = BASE_DIR / "intent_model.joblib"


# ============================================================
# LOAD MODEL
# ============================================================

_model = None


def load_model():
    """
    Load the trained NLP model.

    The model is loaded only once and then reused.
    """

    global _model

    if _model is None:

        if not MODEL_PATH.exists():

            raise FileNotFoundError(
                f"Intent model not found:\n{MODEL_PATH}\n\n"
                "Please train the model first using:\n"
                "python training\\train_model.py"
            )

        _model = joblib.load(MODEL_PATH)

    return _model


# ============================================================
# PREDICT INTENT
# ============================================================

def predict_intent(text):
    """
    Predict the intent and confidence score.

    Returns:
        (intent, confidence)

    Example:
        ("SHOW_ACCOUNTS", 0.96)
    """

    if not text or not text.strip():

        return "UNKNOWN", 0.0

    model = load_model()

    text = text.strip()

    # --------------------------------------------------------
    # Predict intent
    # --------------------------------------------------------

    intent = model.predict([text])[0]

    # --------------------------------------------------------
    # Calculate confidence
    # --------------------------------------------------------

    confidence = 0.0

    if hasattr(model, "predict_proba"):

        probabilities = model.predict_proba([text])[0]

        confidence = float(max(probabilities))

    return intent, confidence


# ============================================================
# PREDICT WITH CONFIDENCE THRESHOLD
# ============================================================

def classify_command(text, threshold=0.55):
    """
    Classify a command using a confidence threshold.

    If confidence is below the threshold, return UNKNOWN.

    Returns:
        {
            "intent": "...",
            "confidence": 0.95,
            "accepted": True
        }
    """

    intent, confidence = predict_intent(text)

    accepted = confidence >= threshold

    if not accepted:

        return {
            "intent": "UNKNOWN",
            "confidence": confidence,
            "accepted": False,
        }

    return {
        "intent": intent,
        "confidence": confidence,
        "accepted": True,
    }


# ============================================================
# GET ALL INTENTS
# ============================================================

def get_intents():
    """
    Return the intent classes learned by the model.
    """

    model = load_model()

    if hasattr(model, "classes_"):

        return list(model.classes_)

    return []


# ============================================================
# TESTING
# ============================================================

if __name__ == "__main__":

    print("Phoebe Intent Classifier")
    print("=" * 40)

    print(f"Model: {MODEL_PATH}")

    try:

        model = load_model()

        print("Model loaded successfully.")

        print("\nAvailable intents:")

        for intent in get_intents():

            print(f" - {intent}")

        print("\nTest commands:")

        test_commands = [
            "show my accounts",
            "show accounts",
            "switch account",
            "open gmail",
            "open chrome",
            "take a screenshot",
            "increase volume",
            "open my resume",
        ]

        for command in test_commands:

            intent, confidence = predict_intent(command)

            print(
                f"\nCommand: {command}"
            )

            print(
                f"Intent: {intent}"
            )

            print(
                f"Confidence: {confidence:.4f}"
            )

    except Exception as error:

        print(
            f"\nError: {error}"
        )