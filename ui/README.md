# ScamSense UI

React + Vite frontend for Firebase Authentication and the ScamSense Flask API.

## Configure

Copy `.env.example` to `.env` and set values from Firebase Console → Project settings → General → Your apps:

- `VITE_FIREBASE_API_KEY`
- `VITE_FIREBASE_AUTH_DOMAIN`
- `VITE_FIREBASE_PROJECT_ID`
- `VITE_FIREBASE_APP_ID`
- `VITE_FIREBASE_MESSAGING_SENDER_ID`
- `VITE_API_BASE_URL` (local default: `http://127.0.0.1:5000`)

Firebase Web App configuration is public client configuration. Never put Firebase Admin service-account keys or other private server credentials in Vite environment variables.

## Run

```powershell
npm install
npm run dev
```

Enable the Firebase Authentication Email/Password provider and authorize the frontend host in Firebase Authentication settings. Firebase sends verification links; there is no six-digit OTP screen or simulated verification. The UI uses Firebase's in-memory auth persistence and sends Firebase ID tokens as Bearer tokens to protected API routes.

The authenticated workspace has Detection, Reporting, and Awareness sections. Detection is a conversational interface with saved per-user history; Analyze mode uses the existing classifier and optionally Gemini for an explanation, while Ask mode requires Gemini. Reports can be started from a classifier analysis and the backend validates the linked result. For backend and Firebase setup, Gemini configuration, API contract, Firestore rules/index deployment, and testing instructions see the [project README](../README.md).
