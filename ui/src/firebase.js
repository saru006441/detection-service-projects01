import { getApps, initializeApp } from "firebase/app";
import { getStorage, ref, uploadBytes } from "firebase/storage";
import {
  browserLocalPersistence,
  getAuth,
  initializeAuth,
  sendEmailVerification,
  sendPasswordResetEmail,
  setPersistence,
  signInWithEmailAndPassword,
  signOut,
  createUserWithEmailAndPassword,
  reload,
} from "firebase/auth";

const firebaseConfig = {
  apiKey: import.meta.env.VITE_FIREBASE_API_KEY,
  authDomain: import.meta.env.VITE_FIREBASE_AUTH_DOMAIN,
  projectId: import.meta.env.VITE_FIREBASE_PROJECT_ID,
  appId: import.meta.env.VITE_FIREBASE_APP_ID,
  messagingSenderId: import.meta.env.VITE_FIREBASE_MESSAGING_SENDER_ID,
};

export const firebaseConfigured = Object.values(firebaseConfig).every(
  (value) =>
    typeof value === "string" &&
    value.trim().length > 0 &&
    !value.startsWith("your-"),
);

let auth = null;
let ready = Promise.resolve(null);

if (firebaseConfigured) {
  const app = getApps().length ? getApps()[0] : initializeApp(firebaseConfig);
  try {
    auth = initializeAuth(app, { persistence: browserLocalPersistence });
  } catch (error) {
    if (error.code !== "auth/already-initialized") throw error;
    auth = getAuth(app);
  }
  ready = setPersistence(auth, browserLocalPersistence);
}

export async function getAuthClient() {
  if (!firebaseConfigured || !auth) {
    throw new Error("Firebase is not configured. Add the public Firebase Web App settings to ui/.env.");
  }
  await ready;
  return auth;
}

export async function createAccount(email, password) {
  const client = await getAuthClient();
  const result = await createUserWithEmailAndPassword(client, email, password);
  try {
    await sendEmailVerification(result.user, {
      url: `${window.location.origin}/?emailVerified=1`,
    });
    return { user: result.user, verificationError: null };
  } catch (verificationError) {
    return { user: result.user, verificationError };
  }
}

export async function signIn(email, password) {
  const client = await getAuthClient();
  const result = await signInWithEmailAndPassword(client, email, password);
  await reload(result.user);
  return result.user;
}

export async function resendVerification(user) {
  await sendEmailVerification(user, {
    url: `${window.location.origin}/?emailVerified=1`,
  });
}

export async function reloadFirebaseUser(user) {
  await reload(user);
  return user;
}

export async function resetPassword(email) {
  const client = await getAuthClient();
  await sendPasswordResetEmail(client, email);
}

export async function uploadReportEvidence(reportId, uid, files) {
  if (!firebaseConfigured) {
    throw new Error("Firebase is not configured.");
  }
  const storage = getStorage(getApps()[0]);
  const evidence = [];
  for (const file of files) {
    if (file.size > 10 * 1024 * 1024) {
      throw new Error(`${file.name} exceeds the 10 MB limit.`);
    }
    const safeName = file.name.replace(/[^A-Za-z0-9._-]/g, "_").slice(0, 180);
    const storagePath = `scam_reports/${uid}/${reportId}/${crypto.randomUUID()}-${safeName}`;
    await uploadBytes(ref(storage, storagePath), file, {
      contentType: file.type || "application/octet-stream",
      customMetadata: { uid, reportId },
    });
    evidence.push({
      name: file.name,
      storagePath,
      contentType: file.type || "application/octet-stream",
      size: file.size,
    });
  }
  return evidence;
}

export async function logout() {
  const client = await getAuthClient();
  await signOut(client);
}
