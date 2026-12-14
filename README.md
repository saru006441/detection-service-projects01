# ScamSense

ScamSense combines the existing Python scam-classification model with a React/Vite UI and a Flask API. Firebase Authentication manages user credentials and email verification; Cloud Firestore stores reports and per-user AI chat history. Gemini provides optional conversational explanations while the existing classifier remains the source of scam categories and confidence. The project keeps the existing `src/`, `models/`, `data/`, and training code intact.

## Firebase project setup

1. Open [Firebase Console](https://console.firebase.google.com/) and create a Firebase project, or select an existing one.
2. In **Project settings → General**, add a **Web app** to the project. Copy its public Web App configuration values; these are Firebase client settings, not Admin credentials.
3. In **Build → Authentication → Get started → Sign-in method**, enable **Email/Password**.
4. In **Authentication → Templates**, review and enable the **Email address verification** template. Set the sender and app name, then save. Firebase sends and handles the verification link; ScamSense does not send arbitrary OTP codes.
5. In **Authentication → Settings → Authorized domains**, ensure `localhost` and `127.0.0.1` are present for local verification links, and add your production domain before deploying.
6. In **Build → Firestore Database**, create a database in a region suitable for your users. Deploy the included security rules and composite index (see below).
7. For local server credentials, open **Project settings → Service accounts → Firebase Admin SDK**. Prefer Google Application Default Credentials when available:

   ```powershell
   gcloud auth application-default login
   ```

   Select the same Firebase project for your local credentials. If you instead create a service account key, grant the service account only the permissions it needs (Firestore access, such as **Cloud Datastore User**, and Firebase Authentication administration only if your deployment requires it), download its JSON file to a directory **outside this repository**, and set `GOOGLE_APPLICATION_CREDENTIALS` to its absolute path. Never put this private key in `ui/`, a Vite variable, source control, or chat.
8. Copy [ui/.env.example](ui/.env.example) to `ui/.env` and fill in the Web App values. These `VITE_FIREBASE_*` values are public client configuration. Set `VITE_API_BASE_URL=http://127.0.0.1:5000`.
9. Copy [.env.backend.example](.env.backend.example) to the project-root `.env` and configure `FIREBASE_PROJECT_ID`, `GOOGLE_APPLICATION_CREDENTIALS` (if using a service-account JSON file), and `AUTH_ALLOWED_ORIGINS`. Flask loads this root file using `python-dotenv`; `ui/.env` is read by Vite only. Keep private credentials in the backend `.env`, never in `ui/.env`.
10. Start Flask and Vite in separate terminals. The email action returns users to the local UI; the UI requests a fresh Firebase ID token, and the backend verifies that token and its `email_verified` claim using Firebase Admin.

### Firestore rules and index

The backend uses Admin SDK access and enforces report ownership with the UID from the verified ID token. The included [firestore.rules](firestore.rules) also permits direct client reads only of a verified user's own report documents, and denies client writes. Deploy it with the included index:

```powershell
firebase deploy --only firestore:rules,firestore:indexes
```

The deployment paths are configured in [firebase.json](firebase.json). The composite indexes in [firestore.indexes.json](firestore.indexes.json) support reports sorted by creation time and retrieving the latest classifier analysis.

## Install

From the project root in PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Install and configure Firebase CLI only if you need to deploy Firestore rules and indexes:

```powershell
npm install -g firebase-tools
firebase login
firebase use --add
firebase deploy --only firestore:rules,firestore:indexes
```

### Enable ScamSense AI chat (optional)

The backend uses Google's `google-genai` SDK. Create an API key in Google AI Studio, then set it only in the backend process environment. Never put this key in `ui/.env`, a `VITE_*` setting, or source control. The model name is configurable with `GEMINI_MODEL`.

```powershell
$env:GEMINI_API_KEY = "your-google-ai-studio-key"
$env:GEMINI_MODEL = "gemini-3.5-flash-lite"
```

Keep the key in a local secret manager or project-root `.env` for development. The checked-in [.env.backend.example](.env.backend.example) contains placeholders only. Both `GEMINI_API_KEY` and `GEMINI_MODEL` may be left blank: Flask starts normally, classifier analysis still runs and is clearly labeled as classifier-only, and Ask mode returns an explicit service error. Provider connectivity and quota depend on your Google AI Studio project and are not validated by the local unit tests.

## Run the backend

Use the first PowerShell terminal from the project root:

```powershell
.\.venv\Scripts\Activate.ps1
if (-not (Test-Path .env)) { Copy-Item .env.backend.example .env }
notepad .env
# Fill in Firebase project/credential settings. Gemini variables can stay blank.
python -m backend.app
```

In `.env`, set `FIREBASE_PROJECT_ID` to your Firebase project, `GOOGLE_APPLICATION_CREDENTIALS` to a service-account JSON file (preferably outside the repository, or omit it when using Application Default Credentials), and keep `AUTH_ALLOWED_ORIGINS` as `http://127.0.0.1:5173,http://localhost:5173,http://127.0.0.1:5174,http://localhost:5174` for both Vite ports and hostnames. `HOST=127.0.0.1` and `PORT=5000` are the local defaults. `MODEL_PATH=models\scam_classifier.pkl` uses the existing trained model. Do not commit the real `.env` or private credentials. `GEMINI_API_KEY` and `GEMINI_MODEL` are optional for Flask startup and classifier-only use; they are required for Gemini explanations and Ask mode. The API listens on `http://127.0.0.1:5000`.

Check health from another PowerShell terminal:

```powershell
Invoke-RestMethod http://127.0.0.1:5000/api/health
```

## Run the frontend

In a second PowerShell terminal:

```powershell
cd "C:\Users\Sarveshwari Rao B\OneDrive\Desktop\detection-service\ui"
npm install
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
notepad .env
# Set the Firebase Web App config and keep VITE_API_BASE_URL=http://127.0.0.1:5000.
npm run dev
```

Open the Vite URL (normally `http://127.0.0.1:5173`). Add that host to Firebase Authentication's Authorized domains if it is not already present. The UI uses Firebase's in-memory auth persistence; it does not save passwords, OTPs, or Firebase ID tokens to localStorage/sessionStorage.

## API overview

- `GET /api/health` — public health status.
- `POST /api/auth/session` and `GET /api/auth/me` — require `Authorization: Bearer <Firebase ID token>` and a verified email; validate the Firebase identity.
- `POST /api/detect` — require a verified Firebase ID token; classify a message using the existing `models/scam_classifier.pkl`.
- `POST /api/reports` and `GET /api/reports/mine` — require a verified Firebase ID token; create a report and list only the caller's reports.
- `POST /api/chat/conversations`, `GET /api/chat/conversations` — create and list the authenticated user's chat history.
- `GET /api/chat/conversations/{conversationId}/messages` — page through a conversation's messages.
- `PATCH` and `DELETE /api/chat/conversations/{conversationId}` — rename or delete one of the caller's conversations and its messages.
- `POST /api/chat/conversations/{conversationId}/messages` — submit `{ "message": "...", "mode": "analyze|ask", "clientRequestId": "<uuid>" }`.
- `GET /api/awareness` — public curated prevention content.

Firebase Web SDK performs email/password registration, login, email verification links, password reset, and client logout. The old custom six-digit OTP endpoints have been removed deliberately: Firebase email verification links are the actual supported flow. Backend routes do not accept client-supplied UID/email as proof of identity.

Chat data is stored under `users/{uid}/conversations/{conversationId}` with `messages` and idempotency `requests` subcollections. Firestore client rules deny direct access to those collections; the backend uses Firebase Admin and verifies the caller's Firebase ID token and verified-email claim on every request. Deleting a conversation also deletes its child documents. Message text is sent to Google Gemini when AI generation is enabled; users are warned in the UI not to submit passwords, verification codes, or other sensitive information.

Analyze mode runs the existing classifier (`backend/detection_service.py`) and then asks Gemini to explain the result without changing its category or confidence. If Gemini is unavailable, the UI shows an explicit classifier-only result. Ask mode requires Gemini and returns an error when the provider is unavailable. The detection result's `modelConfidencePercent` is not a guarantee of prediction correctness. The model path is resolved from the project root by default and can be overridden with `MODEL_PATH`.

## Tests

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -p "test_*.py" -v
cd "C:\Users\Sarveshwari Rao B\OneDrive\Desktop\detection-service\ui"
npm run build
```

Automated backend tests exercise auth enforcement, email verification claims, report UID ownership, chat authorization/validation/idempotency and AI fallback behavior, input validation, Firestore failure handling, awareness, and the actual local model. They mock Firebase/Firestore and Gemini; they do not prove live provider connectivity or persistence. End-to-end chat persistence requires your configured Firebase project, Admin credentials, and deployed rules/indexes. Live AI responses require a valid Gemini API key and available quota.

## Production

Set `AUTH_ENV=production`, deploy behind HTTPS using a production WSGI server, and ensure the reverse proxy forwards the original scheme. If using a trusted reverse proxy set `AUTH_TRUST_PROXY=true`. Build the frontend with its API base URL on HTTPS. Firebase ID tokens are verified on each protected API request; Firebase owns password storage and verification lifecycle.
