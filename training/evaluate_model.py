"""Evaluate Phoebe's intent classifier."""

from pathlib import Path
import sys
BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE))
import pandas as pd
import joblib
import matplotlib.pyplot as plt

from sklearn.model_selection import train_test_split
from sklearn.metrics import (
    accuracy_score,
    precision_recall_fscore_support,
    classification_report,
    ConfusionMatrixDisplay,
)

from nlp.preprocessing import clean_text

BASE = Path(__file__).resolve().parents[1]
DATA = BASE / "data" / "intents.csv"
RESULTS = BASE / "evaluation" / "results"
RESULTS.mkdir(parents=True, exist_ok=True)

def main():
    df = pd.read_csv(DATA)
    X = df["text"].astype(str).map(clean_text)
    y = df["intent"]

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.25, random_state=42, stratify=y
    )

    # Train an evaluation model on the training split.
    model = joblib.load(BASE / "nlp" / "intent_model.joblib")
    predictions = model.predict(X_test)

    accuracy = accuracy_score(y_test, predictions)
    precision, recall, f1, _ = precision_recall_fscore_support(
        y_test, predictions, average="weighted", zero_division=0
    )

    report = classification_report(y_test, predictions, zero_division=0)

    metrics = (
        f"Accuracy: {accuracy:.4f}\n"
        f"Weighted Precision: {precision:.4f}\n"
        f"Weighted Recall: {recall:.4f}\n"
        f"Weighted F1-score: {f1:.4f}\n\n"
        f"{report}"
    )

    (RESULTS / "metrics.txt").write_text(metrics, encoding="utf-8")
    print(metrics)

    fig, ax = plt.subplots(figsize=(12, 10))
    ConfusionMatrixDisplay.from_predictions(
        y_test, predictions, xticks_rotation=45, ax=ax
    )
    plt.tight_layout()
    plt.savefig(RESULTS / "confusion_matrix.png", dpi=150)
    plt.close()

    print(f"Results saved to: {RESULTS}")

if __name__ == "__main__":
    main()
