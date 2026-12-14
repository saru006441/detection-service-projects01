
import pandas as pd
from pathlib import Path
from sklearn.model_selection import train_test_split

# Load the prepared dataset
file_path = Path("../data/processed/scam_messages.csv")
df = pd.read_csv(file_path)

# Separate messages and their categories
X = df["text"]
y = df["category_name"]

# First split: 80% training, 20% temporary
X_train, X_temp, y_train, y_temp = train_test_split(
    X,
    y,
    test_size=0.20,
    random_state=42,
    stratify=y
)

# Second split: divide the temporary set equally
X_val, X_test, y_val, y_test = train_test_split(
    X_temp,
    y_temp,
    test_size=0.50,
    random_state=42,
    stratify=y_temp
)

# Combine messages and labels into separate DataFrames
train_df = pd.DataFrame({
    "text": X_train,
    "category_name": y_train
})

val_df = pd.DataFrame({
    "text": X_val,
    "category_name": y_val
})

test_df = pd.DataFrame({
    "text": X_test,
    "category_name": y_test
})

# Create the output folder
output_dir = Path("../data/splits")
output_dir.mkdir(parents=True, exist_ok=True)

# Save the three datasets
train_df.to_csv(output_dir / "train.csv", index=False)
val_df.to_csv(output_dir / "validation.csv", index=False)
test_df.to_csv(output_dir / "test.csv", index=False)

# Display results
print("DATASET SPLIT COMPLETED")
print("-----------------------")
print("Training messages:", len(train_df))
print("Validation messages:", len(val_df))
print("Test messages:", len(test_df))

print("\nCategory distribution in each set:")

for name, dataset in [
    ("Training", train_df),
    ("Validation", val_df),
    ("Test", test_df)
]:
    print(f"\n{name}:")
    print(dataset["category_name"].value_counts())
