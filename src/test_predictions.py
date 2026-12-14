
from pathlib import Path
import joblib

PROJECT_ROOT = Path(__file__).resolve().parent.parent
MODEL_PATH = PROJECT_ROOT / "models" / "scam_classifier.pkl"

model = joblib.load(MODEL_PATH)

messages = [
    "This is Inspector Kavita Joshi from SEBI. Your account is under investigation. Contact us immediately.",
    "Your bank account will be blocked today. Verify your KYC using the link provided.",
    "Congratulations! You have won a lottery prize. Pay a processing fee to claim it.",
    "Hi, how are you? Hope you are having a good day."
]

for message in messages:
    prediction = model.predict([message])[0]
    probabilities = model.predict_proba([message])[0]
    confidence = max(probabilities) * 100

    print("\nMessage:", message)
    print("Predicted category:", prediction)
    print("Model confidence:", round(confidence, 2), "%")
