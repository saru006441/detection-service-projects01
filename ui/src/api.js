const API_BASE_URL = (
  import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:5000"
).replace(/\/+$/, "");

async function request(path, { method = "GET", data, token } = {}) {
  let apiUrl;
  try {
    apiUrl = new URL(API_BASE_URL);
  } catch {
    throw new Error("VITE_API_BASE_URL must be a valid absolute URL.");
  }
  if (import.meta.env.PROD && apiUrl.protocol !== "https:") {
    throw new Error("The API must use HTTPS in production.");
  }

  const headers = {};
  if (data !== undefined) headers["Content-Type"] = "application/json";
  if (token) headers.Authorization = "Bearer " + token;

  let response;
  try {
    response = await fetch(new URL(path, `${API_BASE_URL}/`), {
      method,
      headers,
      body: data === undefined ? undefined : JSON.stringify(data),
    });
  } catch (cause) {
    const error = new Error(
      `The browser could not complete the request to ${apiUrl.origin}${path}. No HTTP response was received. Check browser network access and the backend CORS allowlist for this page's origin.`,
    );
    error.code = "API_FETCH_FAILED";
    error.cause = cause;
    error.url = new URL(path, `${API_BASE_URL}/`).href;
    throw error;
  }

  const payload = await response.json().catch(() => null);
  if (!payload || typeof payload !== "object") {
    const error = new Error(
      response.ok
        ? "The API returned an invalid response."
        : `The API returned HTTP ${response.status}.`,
    );
    error.status = response.status;
    throw error;
  }
  if (!response.ok) {
    const error = new Error(
      typeof payload.message === "string"
        ? payload.message
        : `The API returned HTTP ${response.status}.`,
    );
    error.status = response.status;
    error.code = payload.code;
    throw error;
  }
  return payload;
}

export const api = {
  health: () => request("/api/health"),
  validateSession: (token) =>
    request("/api/auth/session", { method: "POST", data: {}, token }),
  getCurrentUser: (token) => request("/api/auth/me", { token }),
  detect: (message, token) =>
    request("/api/detect", { method: "POST", data: { message }, token }),
  createReport: (report, token) =>
    request("/api/reports", { method: "POST", data: report, token }),
  getMyReports: (token) => request("/api/reports/mine", { token }),
  getReport: (reportId, token) =>
    request(`/api/reports/${encodeURIComponent(reportId)}`, { token }),
  updateReportEvidence: (reportId, evidenceFiles, token) =>
    request(`/api/reports/${encodeURIComponent(reportId)}/evidence`, {
      method: "PATCH",
      data: { evidenceFiles },
      token,
    }),
  getAwareness: () => request("/api/awareness"),
  getAwarenessCourse: () => request("/api/awareness/course"),
  getAwarenessProgress: (token) =>
    request("/api/awareness/course/progress", { token }),
  getAwarenessQuizHistory: (token) =>
    request("/api/awareness/course/quiz-history", { token }),
  getAwarenessModule: (moduleId, token) =>
    request(
      `/api/awareness/course/modules/${encodeURIComponent(moduleId)}`,
      { token },
    ),
  completeAwarenessLesson: (moduleId, lessonId, token) =>
    request(
      `/api/awareness/course/modules/${encodeURIComponent(moduleId)}/lessons/${encodeURIComponent(lessonId)}/complete`,
      { method: "POST", data: {}, token },
    ),
  completeAwarenessModule: (moduleId, token) =>
    request(
      `/api/awareness/course/modules/${encodeURIComponent(moduleId)}/complete`,
      { method: "POST", data: {}, token },
    ),
  startAwarenessQuiz: (moduleId, token) =>
    request(
      `/api/awareness/course/modules/${encodeURIComponent(moduleId)}/quiz/attempts`,
      { method: "POST", data: {}, token },
    ),
  submitAwarenessQuiz: (moduleId, attemptId, answers, token) =>
    request(
      `/api/awareness/course/modules/${encodeURIComponent(moduleId)}/quiz/attempts/${encodeURIComponent(attemptId)}/submit`,
      { method: "POST", data: { answers }, token },
    ),
  createConversation: (title, token) =>
    request("/api/chat/conversations", { method: "POST", data: { title }, token }),
  getConversations: (token) => request("/api/chat/conversations", { token }),
  getConversationMessages: (conversationId, token, pageToken) => {
    const query = pageToken ? `?pageToken=${encodeURIComponent(pageToken)}` : "";
    return request(
      `/api/chat/conversations/${encodeURIComponent(conversationId)}/messages${query}`,
      { token },
    );
  },
  renameConversation: (conversationId, title, token) =>
    request(`/api/chat/conversations/${encodeURIComponent(conversationId)}`, {
      method: "PATCH",
      data: { title },
      token,
    }),
  deleteConversation: (conversationId, token) =>
    request(`/api/chat/conversations/${encodeURIComponent(conversationId)}`, {
      method: "DELETE",
      token,
    }),
  sendChatMessage: (conversationId, message, mode, clientRequestId, token) =>
    request(
      `/api/chat/conversations/${encodeURIComponent(conversationId)}/messages`,
      {
        method: "POST",
        data: { message, mode, clientRequestId },
        token,
      },
    ),
};

