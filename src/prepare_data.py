"""Utilities for preparing detection-service datasets."""

import pandas as pd

file_path = "../data/raw/sentinel_dataset_multiclass.csv"
df = pd.read_csv(file_path)

# Keep only the columns needed for our first model
df = df[["text", "category_name"]].copy()

# Remove rows with missing text or category
df = df.dropna(subset=["text", "category_name"])

# Remove empty messages and empty category names
df["text"] = df["text"].astype(str).str.strip()
df["category_name"] = df["category_name"].astype(str).str.strip()

df = df[
    (df["text"] != "") &
    (df["category_name"] != "")
].copy()

print("\n--- PREPARATION RESULTS ---")
print("Total usable messages:", len(df))

print("\n--- CATEGORY COUNTS ---")
print(df["category_name"].value_counts())

print("\n--- MESSAGE LENGTH ---")
print("Shortest message:", df["text"].str.len().min(), "characters")
print("Longest message:", df["text"].str.len().max(), "characters")

# Save a prepared copy without changing the original dataset
output_path = "../data/processed/scam_messages.csv"
df.to_csv(output_path, index=False)

print("\nPrepared dataset saved to:", output_path)
