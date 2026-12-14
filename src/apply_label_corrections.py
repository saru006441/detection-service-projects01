import pandas as pd
from pathlib import Path
import sys

print("=== SCAMSENSE LABEL CORRECTION TOOL V2 ===", flush=True)

BASE_DIR = Path(__file__).resolve().parent.parent

DATASET_PATH = BASE_DIR / "data" / "processed" / "scamsense_merged_categories.csv"
REVIEW_PATH = BASE_DIR / "data" / "processed" / "label_review.csv"
OUTPUT_PATH = BASE_DIR / "data" / "processed" / "scamsense_corrected.csv"

REQUIRED_DATA_COLUMNS = {"message", "category"}
REQUIRED_REVIEW_COLUMNS = {
    "original_index",
    "message",
    "correct_category"
}

def stop(message):
    print("\nERROR:", message, flush=True)
    sys.exit(1)

print("Script location:", Path(__file__).resolve(), flush=True)
print("Dataset:", DATASET_PATH, flush=True)
print("Review file:", REVIEW_PATH, flush=True)

if not DATASET_PATH.exists():
    stop("Original dataset file was not found.")

if not REVIEW_PATH.exists():
    stop("Review CSV file was not found.")

df = pd.read_csv(DATASET_PATH)
review = pd.read_csv(REVIEW_PATH)

print("\n--- INITIAL CHECKS ---", flush=True)
print("Original dataset rows:", len(df), flush=True)
print("Review file rows:", len(review), flush=True)

if not REQUIRED_DATA_COLUMNS.issubset(df.columns):
    stop("Dataset must contain message and category columns.")

if not REQUIRED_REVIEW_COLUMNS.issubset(review.columns):
    stop("Review file is missing required columns.")

if df["message"].isna().any():
    stop("Original dataset contains empty messages.")

review["original_index"] = pd.to_numeric(
    review["original_index"], errors="coerce"
)

if review["original_index"].isna().any():
    stop("Some original_index values are missing or invalid.")

if (review["original_index"] % 1 != 0).any():
    stop("Some original_index values are not whole numbers.")

review["original_index"] = review["original_index"].astype(int)

if review["original_index"].duplicated().any():
    duplicates = review.loc[
        review["original_index"].duplicated(keep=False),
        "original_index"
    ].tolist()
    stop(f"Duplicate review indices found: {duplicates[:20]}")

review["correct_category"] = (
    review["correct_category"].fillna("").astype(str).str.strip()
)

review = review[review["correct_category"] != ""].copy()

if review.empty:
    stop("No corrected labels found. Fill correct_category and save the CSV.")

print("Rows with corrections:", len(review), flush=True)

valid_categories = set(df["category"].dropna().unique())
new_categories = set(review["correct_category"].unique())

invalid_categories = new_categories - valid_categories

if invalid_categories:
    stop(f"Unknown category labels: {sorted(invalid_categories)}")

print("\n--- VERIFYING MESSAGE MATCHES ---", flush=True)

verified = 0

for _, row in review.iterrows():
    index = row["original_index"]

    if index < 0 or index >= len(df):
        stop(f"Index {index} is outside the dataset.")

    original_message = str(df.iloc[index]["message"]).strip()
    review_message = str(row["message"]).strip()

    if original_message != review_message:
        stop(
            f"Message mismatch at index {index}.\n"
            f"Original: {original_message[:150]}\n"
            f"Review: {review_message[:150]}"
        )

    verified += 1

print("Verified message matches:", verified, flush=True)

corrected = df.copy()
changed = 0

for _, row in review.iterrows():
    index = row["original_index"]
    new_label = row["correct_category"]
    old_label = corrected.iloc[index]["category"]

    if old_label != new_label:
        corrected.iloc[
            index, corrected.columns.get_loc("category")
        ] = new_label
        changed += 1

if len(corrected) != len(df):
    stop("Dataset row count changed unexpectedly.")

if corrected["message"].tolist() != df["message"].tolist():
    stop("Message data changed unexpectedly.")

OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
corrected.to_csv(OUTPUT_PATH, index=False)

check = pd.read_csv(OUTPUT_PATH)

if len(check) != len(df):
    stop("Saved output row count does not match original.")

if not check["category"].equals(corrected["category"]):
    stop("Saved output labels do not match the corrected data.")

print("\n=== VERIFICATION PASSED ===", flush=True)
print("Messages verified:", verified, flush=True)
print("Labels changed:", changed, flush=True)
print("Rows in output:", len(check), flush=True)
print("Saved file:", OUTPUT_PATH, flush=True)
print("\nFinal category counts:", flush=True)
print(check["category"].value_counts().to_string(), flush=True)
print("\n=== PROCESS COMPLETED SUCCESSFULLY ===", flush=True)