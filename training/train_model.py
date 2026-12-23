"""Train Phoebe's intent classifier."""

from pathlib import Path
import sys
BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE))
import pandas as pd
import joblib

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline

from nlp.preprocessing import clean_text

BASE = Path(__file__).resolve().parents[1]
DATA = BASE / "data" / "intents.csv"
MODEL = BASE / "nlp" / "intent_model.joblib"

def main():
    df = pd.read_csv(DATA)
    df["clean_text"] = df["text"].astype(str).map(clean_text)

    pipeline = Pipeline([
        ("tfidf", TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True)),
        ("classifier", LogisticRegression(max_iter=2000)),
    ])

    pipeline.fit(df["clean_text"], df["intent"])
    joblib.dump(pipeline, MODEL)

    print(f"Training samples: {len(df)}")
    print(f"Intents: {df['intent'].nunique()}")
    print(f"Model saved to: {MODEL}")

if __name__ == "__main__":
    main()
