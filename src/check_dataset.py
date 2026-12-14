
import pandas as pd

file_path = "../data/raw/sentinel_dataset_multiclass.csv"
df = pd.read_csv(file_path)

# 1. Check duplicate messages
print("\n--- DUPLICATE MESSAGES ---")
print(df["text"].duplicated().sum())

# 2. Check duplicate rows
print("\n--- DUPLICATE ROWS ---")
print(df.duplicated().sum())

# 3. Check unique categories
print("\n--- CATEGORY MAPPING ---")
print(
    df[["category", "category_name"]]
    .drop_duplicates()
    .sort_values("category")
    .to_string(index=False)
)

# 4. Display 3 sample messages from each category
print("\n--- SAMPLE MESSAGES ---")

for category_name in df["category_name"].unique():
    print(f"\n### {category_name}")

    samples = df[df["category_name"] == category_name]["text"].head(3)

    for i, message in enumerate(samples, start=1):
        print(f"{i}. {message}")

# 5. Check whether each category has enough examples
print("\n--- CATEGORY DISTRIBUTION ---")
print(df["category_name"].value_counts())
