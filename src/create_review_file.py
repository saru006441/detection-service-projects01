
from pathlib import Path
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent

INPUT_PATH = PROJECT_ROOT / "data" / "processed" / "label_review.csv"
OUTPUT_PATH = PROJECT_ROOT / "data" / "processed" / "label_review.csv"

df = pd.read_csv(INPUT_PATH)

df["suggested_category"] = "government_impersonation"
df["correct_category"] = ""

df.to_csv(OUTPUT_PATH, index=False)

print("Review file updated.")
print("Total candidates:", len(df))
print("\nSuggested labels:")
print(df["suggested_category"].value_counts())
print("\nOriginal training dataset was not changed.")
