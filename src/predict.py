
from pathlib import Path

import joblib
import numpy as np

PROJECT_ROOT = Path(__file__).resolve().parent.parent
MODEL_PATH = PROJECT_ROOT / "models" / "scam_classifier.pkl"

if not MODEL_PATH.exists():
    raise FileNotFoundError(
        "Model not found. Run train_model.py first."
    )

model = joblib.load(MODEL_PATH)


def get_trigger_words(message, category):
    vectorizer = model.named_steps["tfidf"]
    classifier = model.named_steps["classifier"]

    vector = vectorizer.transform([message])
    features = vectorizer.get_feature_names_out()

    class_index = list(classifier.classes_).index(category)

    contributions = (
        vector.multiply(
            classifier.coef_[class_index]
        ).toarray()[0]
    )

    indices = np.argsort(contributions)[::-1]

    words = []

    for index in indices:
        if contributions[index] <= 0:
            break

        word = features[index]

        if word not in words:
            words.append(word)

        if len(words) == 5:
            break

    return words


def get_advice(category):
    advice = {
        "legit":
            "Check the sender and context before acting.",

        "financial_fraud":
            "Be cautious of suspicious financial offers, "
            "prize claims, fees, and payment requests. "
            "Verify independently.",

        "government_impersonation":
            "Verify government-related claims through "
            "official department websites or phone numbers.",

        "bank_phishing":
            "Contact your bank through its official app "
            "or number. Never share OTPs, PINs, or passwords.",

        "romance_parcel_sextortion":
            "Do not send money or sensitive information. "
            "Seek help from a trusted person if needed.",

        "screen_sharing_scam":
            "Do not share your screen or grant remote "
            "access to unknown callers.",

        "fake_customer_care_scam":
            "Find customer support details on the company's "
            "official website or app."
    }

    return advice.get(
        category,
        "Verify the sender independently before acting."
    )


def predict_message(message):
    probabilities = model.predict_proba([message])[0]
    classes = model.classes_

    best_index = int(np.argmax(probabilities))
    category = classes[best_index]
    confidence = probabilities[best_index] * 100

    top_indices = np.argsort(probabilities)[::-1][:3]

    print("\nTop 3 predictions:")

    for index in top_indices:
        print(
            f"{classes[index]}: "
            f"{probabilities[index] * 100:.2f}%"
        )

    trigger_words = get_trigger_words(
        message,
        category
    )

    print("\nMessage:", message)
    print("Predicted category:", category)
    print(f"Model confidence: {confidence:.2f}%")
    print(
        "Trigger words:",
        trigger_words or ["No clear trigger words found"]
    )
    print("Advice:", get_advice(category))

    print(
        "\nNote: Model confidence is not a guarantee "
        "that the prediction is correct."
    )


if __name__ == "__main__":
    while True:
        message = input(
            "\nEnter a message (or type exit): "
        ).strip()

        if message.lower() == "exit":
            break

        if message:
            predict_message(message)
