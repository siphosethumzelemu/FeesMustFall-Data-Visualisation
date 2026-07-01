"""
==================================================
PROTEST PULSE — DATA GENERATOR
Living Digital Archive of Student Activism in SA
==================================================

Run this once to produce data/protest_data.csv, or re-run it
whenever you want to regenerate or extend the simulated dataset.

    python generate_data.py

The app (app.py) loads from that CSV at startup, so it doesn't
need TextBlob or any sentiment model installed at runtime — the
scoring is baked into the file here.

To use real data instead:
  1. Populate `records` from your API fetchers (see protest_pulse/
     fetchers.py in this project for Twitter/Reddit/NewsAPI/YouTube).
  2. Score sentiment with a real model (see protest_pulse/
     sentiment_analyzer.py for the transformer-based engine).
  3. Save as the same CSV schema — app.py will pick it up unchanged.
"""

import os
import pandas as pd
import numpy as np
from datetime import datetime, timedelta


# ------------------------------------------------------------------
# REFERENCE DATA
# ------------------------------------------------------------------

UNIVERSITIES = {
    "University of Cape Town": "Western Cape",
    "University of the Witwatersrand": "Gauteng",
    "University of KwaZulu-Natal": "KwaZulu-Natal",
    "University of Pretoria": "Gauteng",
    "Rhodes University": "Eastern Cape",
    "Stellenbosch University": "Western Cape",
}

ISSUES = [
    "Tuition Fees",
    "NSFAS",
    "Accommodation",
    "Financial Exclusion",
    "Language Policy",
    "Student Debt",
]

VOICES = [
    "Education is a right not a privilege.",
    "We demand accessible higher education.",
    "No student should be excluded because of fees.",
    "Our voices must be heard.",
    "We are the future of this country.",
]

ACTORS = ["Students", "SRC", "Government", "University Admin", "Activists"]


# ------------------------------------------------------------------
# SENTIMENT (KEYWORD RULES)
# ------------------------------------------------------------------
# TextBlob polarity was the original approach but it's unreliable on
# short, hashtag-heavy social text (trained on movie reviews). These
# keyword rules are a lightweight stand-in that works without any
# installed model. The transformer engine in sentiment_analyzer.py
# is the recommended upgrade for real data.

POS_KEYWORDS = {"right", "demand", "accessible", "future", "heard", "must"}
NEG_KEYWORDS = {"excluded", "exclusion", "debt", "no student", "not be"}


def classify_sentiment(text: str) -> str:
    t = text.lower()
    is_pos = any(kw in t for kw in POS_KEYWORDS)
    is_neg = any(kw in t for kw in NEG_KEYWORDS)
    if is_pos and not is_neg:
        return "Positive"
    if is_neg and not is_pos:
        return "Negative"
    return "Neutral"


# ------------------------------------------------------------------
# GENERATION
# ------------------------------------------------------------------

def generate(n: int = 700, seed: int = 7) -> pd.DataFrame:
    np.random.seed(seed)
    start = datetime(2015, 1, 1)
    records = []

    for _ in range(n):
        date = start + timedelta(days=int(np.random.randint(0, 2200)))
        uni = np.random.choice(list(UNIVERSITIES.keys()))
        province = UNIVERSITIES[uni]
        issue = np.random.choice(ISSUES)
        voice = np.random.choice(VOICES)
        text = f"{issue} discussion at {uni}. {voice}"

        records.append({
            "Date":         date.strftime("%Y-%m-%d"),
            "Year":         date.year,
            "University":   uni,
            "Province":     province,
            "Issue":        issue,
            "Posts":        int(np.random.randint(50, 2000)),
            "Participants": int(np.random.randint(100, 10000)),
            "Engagement":   int(np.random.randint(1000, 50000)),
            "Actor":        np.random.choice(ACTORS),
            "Voice":        voice,
            "Sentiment":    classify_sentiment(text),
        })

    return pd.DataFrame(records)


# ------------------------------------------------------------------
# MAIN
# ------------------------------------------------------------------

if __name__ == "__main__":
    out_dir = os.path.join(os.path.dirname(__file__), "data")
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, "protest_data.csv")

    df = generate(n=700, seed=7)
    df.to_csv(out_path, index=False)

    print(f"Saved {len(df)} rows → {out_path}")
    print("\nSentiment distribution:")
    print(df["Sentiment"].value_counts().to_string())
    print("\nYear distribution:")
    print(df["Year"].value_counts().sort_index().to_string())
