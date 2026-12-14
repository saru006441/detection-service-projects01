from functools import lru_cache
from pathlib import Path

import joblib
import numpy as np
from flask import current_app


PROJECT_ROOT = Path(__file__).resolve().parent.parent
CATEGORY_ADVICE = {
    "legit": "Check the sender and context before acting.",
    "financial_fraud": (
        "Be cautious of suspicious financial offers, prize claims, fees, and "
        "payment requests. Verify independently."
    ),
    "government_impersonation": (
        "Verify government-related claims through official department websites "
        "or phone numbers."
    ),
    "bank_phishing": (
        "Contact your bank through its official app or number. Never share OTPs, "
        "PINs, or passwords."
    ),
    "romance_parcel_sextortion": (
        "Do not send money or sensitive information. Seek help from a trusted "
        "person if needed."
    ),
    "screen_sharing_scam": (
        "Do not share your screen or grant remote access to unknown callers."
    ),
    "fake_customer_care_scam": (
        "Find customer support details on the company's official website or app."
    ),
}


@lru_cache(maxsize=2)
def _load_model(model_path, modified_time):
    del modified_time
    return joblib.load(model_path)


def predict_message(message):
    model_path = Path(current_app.config["MODEL_PATH"]).resolve()
    if not model_path.is_file():
        raise FileNotFoundError("The scam classification model is not available.")

    model = _load_model(str(model_path), model_path.stat().st_mtime_ns)
    probabilities = model.predict_proba([message])[0]
    classes = model.classes_
    best_index = int(np.argmax(probabilities))
    category = str(classes[best_index])
    confidence = round(float(probabilities[best_index]) * 100, 2)

    return {
        "category": category,
        "modelConfidencePercent": confidence,
        "confidenceNote": (
            "Model confidence is not a guarantee that this prediction is correct."
        ),
        "advice": CATEGORY_ADVICE.get(
            category,
            "Verify the sender independently before acting.",
        ),
    }


def clear_model_cache():
    _load_model.cache_clear()
