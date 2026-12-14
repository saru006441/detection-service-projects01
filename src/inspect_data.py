"""Utilities for inspecting detection-service datasets."""

import pandas as pd

file_path = "../data/raw/sentinel_dataset_multiclass.csv"

df = pd.read_csv(file_path)

print("\n--- DATASET SIZE ---")
print("Rows and columns:", df.shape)

print("\n--- COLUMN NAMES ---")
print(df.columns.tolist())

print("\n--- FIRST 5 ROWS ---")
print(df.head())

print("\n--- MISSING VALUES ---")
print(df.isnull().sum())

print("\n--- CATEGORY COUNTS ---")
for column in ["label", "category", "category_name"]:
    if column in df.columns:
        print(f"\n{column}:")
        print(df[column].value_counts(dropna=False))
