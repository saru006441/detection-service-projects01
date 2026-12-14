import pandas as pd
import os
import glob

folder = r"C:\Users\Sarveshwari Rao B\OneDrive\Desktop\detection-service\data\processed"

files = glob.glob(os.path.join(folder, "*.csv"))

huge_file = next(
    f for f in files
    if "scam_messages" in os.path.basename(f).lower()
    and "fake_customer" not in os.path.basename(f).lower()
    and "scamsense_merged" not in os.path.basename(f).lower()
)

df = pd.read_csv(huge_file)

for file in files:
    if file != huge_file and "scamsense_merged" not in os.path.basename(file).lower():
        temp = pd.read_csv(file)
        df = pd.concat([df, temp], ignore_index=True)

df["message"] = df["message"].combine_first(df["text"])
df["category"] = df["category"].combine_first(df["category_name"])

df = df[["message", "category"]]

df["message"] = df["message"].fillna("").astype(str).str.strip()
df["category"] = df["category"].fillna("").astype(str).str.strip()

df = df[(df["message"] != "") & (df["category"] != "")]

df = df.drop_duplicates(subset=["message", "category"]).reset_index(drop=True)

output = os.path.join(folder, "scamsense_merged.csv")
df.to_csv(output, index=False)

print("Datasets merged and columns standardized!")
print("Total rows:", len(df))
print("Columns:", df.columns.tolist())
print("\nCategory counts:")
print(df["category"].value_counts().to_string())
import pandas as pd
import os
import glob

folder = r"C:\Users\Sarveshwari Rao B\OneDrive\Desktop\detection-service\data\processed"

files = glob.glob(os.path.join(folder, "*.csv"))

huge_file = next(
    f for f in files
    if "scam_messages" in os.path.basename(f).lower()
    and "fake_customer" not in os.path.basename(f).lower()
    and "scamsense_merged" not in os.path.basename(f).lower()
)

df = pd.read_csv(huge_file)

for file in files:
    if file != huge_file and "scamsense_merged" not in os.path.basename(file).lower():
        temp = pd.read_csv(file)
        df = pd.concat([df, temp], ignore_index=True)

df["message"] = df["message"].combine_first(df["text"])
df["category"] = df["category"].combine_first(df["category_name"])

df = df[["message", "category"]]

df["message"] = df["message"].fillna("").astype(str).str.strip()
df["category"] = df["category"].fillna("").astype(str).str.strip()

df = df[(df["message"] != "") & (df["category"] != "")]
df = df[df["category"] != "safe"].reset_index(drop=True)
df = df.drop_duplicates(subset=["message", "category"]).reset_index(drop=True)

output = os.path.join(folder, "scamsense_merged.csv")
df.to_csv(output, index=False)

print("Datasets merged and columns standardized!")
print("Total rows:", len(df))
print("Columns:", df.columns.tolist())
print("\nCategory counts:")
print(df["category"].value_counts().to_string())