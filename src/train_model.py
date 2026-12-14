
from pathlib import Path

import joblib
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, classification_report
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline

PROJECT_ROOT = Path(__file__).resolve().parent.parent

DATA_PATH = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "scamsense_corrected.csv"
)

MODEL_PATH = PROJECT_ROOT / "models" / "scam_classifier.pkl"

df = pd.read_csv(DATA_PATH)

df = df.dropna(subset=["message", "category"])
df["message"] = df["message"].astype(str).str.strip()
df["category"] = df["category"].astype(str).str.strip()

df = df[
    (df["message"] != "")
    & (df["category"] != "")
]

X = df["message"]
y = df["category"]

print("Dataset used:", DATA_PATH)
print("Total messages:", len(df))
print("\nCategory counts:")
print(y.value_counts().to_string())

X_train, X_test, y_train, y_test = train_test_split(
    X,
    y,
    test_size=0.20,
    random_state=42,
    stratify=y
)

model = Pipeline([
    (
        "tfidf",
        TfidfVectorizer(
            lowercase=True,
            ngram_range=(1, 2),
            max_features=50000,
            sublinear_tf=True
        )
    ),
    (
        "classifier",
        LogisticRegression(
            max_iter=2000,
            class_weight="balanced",
            random_state=42
        )
    )
])

print("\nTraining model...")
model.fit(X_train, y_train)

predictions = model.predict(X_test)

print("\nAccuracy:", round(accuracy_score(y_test, predictions) * 100, 2), "%")

print("\nClassification Report:")
print(
    classification_report(
        y_test,
        predictions,
        zero_division=0
    )
)

MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
joblib.dump(model, MODEL_PATH)

print("\nModel saved successfully!")
print("Model location:", MODEL_PATH)

print("\nCategories:")
for category in sorted(y.unique()):
    print(category)
