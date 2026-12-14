import { useEffect, useRef, useState } from "react";
import { onAuthStateChanged } from "firebase/auth";
import { api } from "./api.js";
import AwarenessAcademy from "./AwarenessAcademy.jsx";
import {
  createAccount,
  firebaseConfigured,
  getAuthClient,
  logout,
  reloadFirebaseUser,
  resendVerification,
  resetPassword,
  signIn,
  uploadReportEvidence,
} from "./firebase.js";

const emailPattern = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
const initialFeedback = { type: "", text: "" };

function Icon({ name, size = 20 }) {
  const common = {
    width: size,
    height: size,
    viewBox: "0 0 24 24",
    fill: "none",
    stroke: "currentColor",
    strokeWidth: 1.8,
    strokeLinecap: "round",
    strokeLinejoin: "round",
    "aria-hidden": true,
  };
  const paths = {
    shield: <><path d="M12 22s8-4 8-11V5l-8-3-8 3v6c0 7 8 11 8 11Z" /><path d="m9 12 2 2 4-4" /></>,
    scan: <><path d="M4 8V5a1 1 0 0 1 1-1h3M16 4h3a1 1 0 0 1 1 1v3M20 16v3a1 1 0 0 1-1 1h-3M8 20H5a1 1 0 0 1-1-1v-3" /><path d="M7 12h10M12 7v10" /></>,
    eye: <><path d="M2 12s3.6-7 10-7 10 7 10 7-3.6 7-10 7-10-7-10-7Z" /><circle cx="12" cy="12" r="3" /></>,
    eyeOff: <><path d="m3 3 18 18M10.6 10.6a2 2 0 0 0 2.8 2.8" /><path d="M9.9 5.2A10.7 10.7 0 0 1 12 5c6.4 0 10 7 10 7a15.4 15.4 0 0 1-3.1 3.8M6.2 6.2C3.5 8 2 12 2 12s3.6 7 10 7a10.6 10.6 0 0 0 4-.8" /></>,
    mail: <><rect x="3" y="5" width="18" height="14" rx="2" /><path d="m3 7 9 6 9-6" /></>,
    arrow: <><path d="M5 12h14M13 6l6 6-6 6" /></>,
    lock: <><rect x="4" y="10" width="16" height="11" rx="2" /><path d="M8 10V7a4 4 0 1 1 8 0v3M12 14v3" /></>,
    users: <><path d="M16 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2M10 11a4 4 0 1 0 0-8 4 4 0 0 0 0 8ZM20 8v6M23 11h-6" /></>,
    report: <><path d="M4 4h16v16H4z" /><path d="M8 8h8M8 12h8M8 16h5" /></>,
    awareness: <><circle cx="12" cy="12" r="10" /><path d="M12 11v5M12 8h.01" /></>,
    back: <><path d="M19 12H5M11 18l-6-6 6-6" /></>,
    home: <><path d="m3 10 9-7 9 7" /><path d="M5 9v11h14V9M9 20v-7h6v7" /></>,
    menu: <><path d="M4 6h16M4 12h16M4 18h16" /></>,
    close: <><path d="m18 6-12 12M6 6l12 12" /></>,
    book: <><path d="M4 5.5A2.5 2.5 0 0 1 6.5 3H20v17H6.5A2.5 2.5 0 0 1 4 17.5z" /><path d="M4 17.5A2.5 2.5 0 0 1 6.5 15H20M8 7h8M8 10h8" /></>,
    check: <><path d="m5 12 4 4L19 6" /><path d="M12 22s8-4 8-11V5l-8-3-8 3v6c0 7 8 11 8 11Z" /></>,
    link: <><path d="M10 13a5 5 0 0 0 7.5.5l3-3a5 5 0 0 0-7.1-7.1l-1.7 1.7" /><path d="M14 11a5 5 0 0 0-7.5-.5l-3 3a5 5 0 0 0 7.1 7.1l1.7-1.7" /></>,
    sparkle: <><path d="m12 3 1.7 5.3L19 10l-5.3 1.7L12 17l-1.7-5.3L5 10l5.3-1.7z" /><path d="m19 16 .8 2.2L22 19l-2.2.8L19 22l-.8-2.2L16 19l2.2-.8z" /></>,
    warning: <><path d="m10.3 3.9-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.7-3.1l-8-14a2 2 0 0 0-3.4 0Z" /><path d="M12 9v4M12 17h.01" /></>,
    chat: <><path d="M21 11.5a8.4 8.4 0 0 1-.9 3.8 8.5 8.5 0 0 1-7.6 4.7 8.4 8.4 0 0 1-3.8-.9L3 21l1.9-5.7a8.4 8.4 0 0 1-.9-3.8A8.5 8.5 0 0 1 8.7 3.9a8.4 8.4 0 0 1 3.8-.9h.5a8.5 8.5 0 0 1 8 8z" /></>,
    plus: <><path d="M12 5v14M5 12h14" /></>,
    search: <><circle cx="11" cy="11" r="7" /><path d="m20 20-4-4" /></>,
    trash: <><path d="M3 6h18M8 6V4h8v2M19 6l-1 14H6L5 6M10 11v5M14 11v5" /></>,
    edit: <><path d="M12 20h9" /><path d="M16.5 3.5a2.1 2.1 0 0 1 3 3L8 18l-4 1 1-4Z" /></>,
    send: <><path d="m22 2-7 20-4-9-9-4Z" /><path d="M22 2 11 13" /></>,
    copy: <><rect x="8" y="8" width="13" height="13" rx="2" /><path d="M16 8V5a2 2 0 0 0-2-2H5a2 2 0 0 0-2 2v9a2 2 0 0 0 2 2h3" /></>,
    retry: <><path d="M3 12a9 9 0 1 0 2.6-6.4L3 8" /><path d="M3 3v5h5" /></>,
    clock: <><circle cx="12" cy="12" r="10" /><path d="M12 6v6l4 2" /></>,
  };
  return <svg {...common}>{paths[name]}</svg>;
}

function Brand({ compact = false }) {
  return (
    <div className={`brand${compact ? " brand-compact" : ""}`}>
      <span className="brand-mark"><Icon name="shield" size={23} /></span>
      <span>Scam<span className="brand-light">Sense</span></span>
    </div>
  );
}

function InfoPanel() {
  return (
    <aside className="info-panel">
      <div className="panel-glow panel-glow-one" />
      <div className="panel-glow panel-glow-two" />
      <div className="panel-content">
        <Brand />
        <div className="hero-copy">
          <div className="eyebrow"><span /> DIGITAL CONFIDENCE, BUILT IN</div>
          <h1>Your First Line of Defence Against Online Scams</h1>
          <p>
            ScamSense helps you spot suspicious messages, understand the patterns
            behind scams, and build safer habits for everything you do online.
          </p>
        </div>
        <div className="feature-list">
          <div className="feature"><span className="feature-icon"><Icon name="scan" /></span><span><strong>AI-powered analysis</strong><small>Get clarity on suspicious messages</small></span></div>
          <div className="feature"><span className="feature-icon"><Icon name="shield" /></span><span><strong>Scam awareness</strong><small>Recognize the latest online tactics</small></span></div>
          <div className="feature"><span className="feature-icon"><Icon name="users" /></span><span><strong>Stronger together</strong><small>Help your community stay informed</small></span></div>
        </div>
        <div className="security-art" aria-hidden="true">
          <div className="orbit orbit-one" /><div className="orbit orbit-two" />
          <span className="orbit-dot dot-one" /><span className="orbit-dot dot-two" />
          <span className="orbit-dot dot-three" />
          <div className="art-shield"><Icon name="shield" size={58} /></div>
          <span className="art-lock"><Icon name="lock" size={17} /></span>
        </div>
        <div className="panel-footer"><span className="footer-line" /><p>Think Before You Trust. <strong>Verify Before You Act.</strong></p></div>
      </div>
    </aside>
  );
}

function Feedback({ feedback }) {
  if (!feedback.text) return null;
  return <div className={`feedback feedback-${feedback.type}`} role={feedback.type === "error" ? "alert" : "status"}>{feedback.text}</div>;
}

function TextField({ id, label, type, value, onChange, placeholder, error, autoComplete, trailing }) {
  return (
    <div className="field">
      <label htmlFor={id}>{label}</label>
      <div className={`input-wrap${error ? " input-error" : ""}`}>
        <input id={id} name={id} type={type} value={value} onChange={onChange} placeholder={placeholder}
          autoComplete={autoComplete} aria-invalid={Boolean(error)} aria-describedby={error ? `${id}-error` : undefined} required />
        {trailing}
      </div>
      {error && <span className="field-error" id={`${id}-error`}>{error}</span>}
    </div>
  );
}

function PasswordField({ id, label, value, onChange, placeholder, error, autoComplete }) {
  const [visible, setVisible] = useState(false);
  return (
    <TextField id={id} label={label} type={visible ? "text" : "password"} value={value} onChange={onChange}
      placeholder={placeholder} error={error} autoComplete={autoComplete}
      trailing={<button className="visibility-button" type="button" onClick={() => setVisible((current) => !current)}
        aria-label={visible ? "Hide password" : "Show password"}><Icon name={visible ? "eyeOff" : "eye"} size={19} /></button>} />
  );
}

function firebaseErrorMessage(error) {
  const messages = {
    "auth/email-already-in-use": "An account already exists for this email address. Try logging in.",
    "auth/invalid-credential": "We couldn't sign you in with those details. Check them and try again.",
    "auth/invalid-email": "Enter a valid email address.",
    "auth/weak-password": "Choose a stronger password with at least 6 characters.",
    "auth/too-many-requests": "Too many attempts. Wait a moment and try again.",
    "auth/network-request-failed": "Couldn't connect to Firebase Authentication. Check your connection.",
    "auth/unauthorized-continue-uri": "Add this frontend origin to Firebase Authentication's authorized domains.",
    "auth/user-disabled": "This account is disabled. Contact the ScamSense administrator.",
  };
  if (messages[error.code]) return messages[error.code];
  return error.message || "Authentication failed. Please try again.";
}

function authFlowErrorMessage(error) {
  if (error.code === "API_FETCH_FAILED") {
    return `Firebase accepted the sign-in, but ScamSense could not verify the session because the browser received no response from ${error.url || "the backend"}. Check that the backend is reachable from this browser and that its CORS allowlist includes ${window.location.origin}. Browser Network/Console details can distinguish a network failure from a CORS block.`;
  }
  return firebaseErrorMessage(error);
}

function HomeView({ user, onLogout }) {
  const [section, setSection] = useState("home");
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false);
  const [mobileSidebarOpen, setMobileSidebarOpen] = useState(false);
  const [message, setMessage] = useState("");
  const [category, setCategory] = useState("");
  const [description, setDescription] = useState("");
  const [conversations, setConversations] = useState([]);
  const [conversationsLoading, setConversationsLoading] = useState(true);
  const [conversationsError, setConversationsError] = useState("");
  const [activeConversationId, setActiveConversationId] = useState(null);
  const [chatMessages, setChatMessages] = useState([]);
  const [chatLoading, setChatLoading] = useState(false);
  const [chatLoadError, setChatLoadError] = useState("");
  const [chatSending, setChatSending] = useState(false);
  const [chatSearch, setChatSearch] = useState("");
  const [chatDrawerOpen, setChatDrawerOpen] = useState(false);
  const [chatHasMore, setChatHasMore] = useState(false);
  const [chatNextPageToken, setChatNextPageToken] = useState(null);
  const [reportContext, setReportContext] = useState(null);
  const [reports, setReports] = useState([]);
  const [reportsLoading, setReportsLoading] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [feedback, setFeedback] = useState(initialFeedback);
  const [reportFormOpen, setReportFormOpen] = useState(false);
  const [reportSuccess, setReportSuccess] = useState(null);
  const [selectedReport, setSelectedReport] = useState(null);
  const [reportSearch, setReportSearch] = useState("");
  const [reportCategoryFilter, setReportCategoryFilter] = useState("");
  const [reportStatusFilter, setReportStatusFilter] = useState("");
  const [reportSort, setReportSort] = useState("newest");
  const [reportFiles, setReportFiles] = useState([]);
  const [reportClientRequestId, setReportClientRequestId] = useState("");
  const [reportForm, setReportForm] = useState({
    reporterName: "",
    reporterEmail: "",
    reporterMobile: "",
    state: "",
    city: "",
    incidentTitle: "",
    incidentDate: "",
    suspiciousItem: "",
    communicationPlatform: "",
    financialLossStatus: "No financial loss",
    amountLost: "",
    transactionId: "",
    bankPaymentApp: "",
    additionalInformation: "",
    consent: false,
  });
  const conversationsRequestRef = useRef(0);
  const conversationsLoadRef = useRef(null);
  const messagesRequestRef = useRef(0);

  async function getToken() {
    return user.getIdToken();
  }

  async function loadConversations() {
    if (conversationsLoadRef.current?.uid === user.uid) {
      return conversationsLoadRef.current.promise;
    }
    const requestId = ++conversationsRequestRef.current;
    setConversationsLoading(true);
    setConversationsError("");
    const promise = (async () => {
      try {
        const result = await api.getConversations(await getToken());
        if (requestId !== conversationsRequestRef.current) return;
        if (!Array.isArray(result.conversations)) {
          throw new Error("The chat history response was invalid. Retry loading it.");
        }
        const serverConversationIds = new Set(
          result.conversations.map((item) => item.conversationId),
        );
        setConversations((items) => [
          ...items.filter((item) => !serverConversationIds.has(item.conversationId)),
          ...result.conversations,
        ]);
      } catch (error) {
        if (requestId === conversationsRequestRef.current) {
          setConversationsError(error.message || "Chat history could not be loaded. Retry loading it.");
        }
      } finally {
        if (requestId === conversationsRequestRef.current) {
          setConversationsLoading(false);
          conversationsLoadRef.current = null;
        }
      }
    })();
    conversationsLoadRef.current = { uid: user.uid, promise };
    return promise;
  }

  useEffect(() => {
    loadConversations();
  }, [user.uid]);

  async function openConversation(conversationId) {
    const requestId = ++messagesRequestRef.current;
    setActiveConversationId(conversationId);
    setChatDrawerOpen(false);
    setChatLoading(true);
    setChatLoadError("");
    setChatMessages([]);
    setChatHasMore(false);
    setChatNextPageToken(null);
    try {
      const result = await api.getConversationMessages(conversationId, await getToken());
      if (requestId !== messagesRequestRef.current) return;
      if (!Array.isArray(result.messages)) {
        throw new Error("The conversation response was invalid. Retry loading messages.");
      }
      setChatMessages(result.messages);
      setChatHasMore(result.hasMore);
      setChatNextPageToken(result.nextPageToken);
    } catch (error) {
      if (requestId === messagesRequestRef.current) {
        setChatLoadError(error.message || "Messages could not be loaded. Retry.");
      }
    } finally {
      if (requestId === messagesRequestRef.current) {
        setChatLoading(false);
      }
    }
  }

  async function createNewConversation() {
    messagesRequestRef.current += 1;
    setChatLoading(true);
    setChatLoadError("");
    setFeedback(initialFeedback);
    try {
      const result = await api.createConversation("New conversation", await getToken());
      setConversations((items) => [
        { conversationId: result.conversationId, title: result.title, lastMessagePreview: "", updatedAt: new Date().toISOString() },
        ...items,
      ]);
      setActiveConversationId(result.conversationId);
      setChatMessages([]);
      setChatHasMore(false);
      setChatNextPageToken(null);
      setChatDrawerOpen(false);
    } catch (error) {
      setFeedback({ type: "error", text: error.message });
    } finally {
      setChatLoading(false);
    }
  }

  async function sendConversationMessage(text, mode, clientRequestId) {
    setChatSending(true);
    try {
      let conversationId = activeConversationId;
      if (!conversationId) {
        const created = await api.createConversation("New conversation", await getToken());
        conversationId = created.conversationId;
        setActiveConversationId(conversationId);
        setConversations((items) => [
          { conversationId, title: created.title, lastMessagePreview: "", updatedAt: new Date().toISOString() },
          ...items,
        ]);
      }
      const result = await api.sendChatMessage(
        conversationId,
        text,
        mode,
        clientRequestId,
        await getToken(),
      );
      const assistantContent = result.mode === "analyze"
        ? result.response?.explanation
        : result.response?.answer;
      if (typeof assistantContent !== "string" || !assistantContent.trim()) {
        const error = new Error(
          "ScamSense returned an empty reply. Retry your message.",
        );
        error.retryWithNewRequest = true;
        throw error;
      }
      const userMessage = {
        messageId: result.userMessageId || clientRequestId,
        role: "user",
        content: text,
        messageType: mode,
        createdAt: new Date().toISOString(),
      };
      const assistantMessage = {
        messageId: result.assistantMessageId || `${clientRequestId}_assistant`,
        role: "assistant",
        content: assistantContent,
        messageType: result.mode === "analyze" || result.mode === "analysis_classifier_only"
          ? (result.classifierOnlyFallback ? "analysis_classifier_only" : "analysis")
          : "answer",
        analysisId: result.analysisId,
        structuredAnalysis: result.classification,
        response: result.response,
        createdAt: new Date().toISOString(),
      };
      setChatMessages((items) => {
        const existingIds = new Set(items.map((item) => item.messageId));
        return [
          ...items,
          ...(existingIds.has(userMessage.messageId) ? [] : [userMessage]),
          ...(existingIds.has(assistantMessage.messageId) ? [] : [assistantMessage]),
        ];
      });
      setConversations((items) => {
        const current = items.find((item) => item.conversationId === conversationId);
        const next = {
          conversationId,
          title: current?.title === "New conversation" || !current?.title
            ? text.replace(/\s+/g, " ").slice(0, 79)
            : current.title,
          lastMessagePreview: (assistantMessage.content || text).slice(0, 180),
          updatedAt: new Date().toISOString(),
        };
        return [next, ...items.filter((item) => item.conversationId !== conversationId)];
      });
      return result;
    } finally {
      setChatSending(false);
    }
  }

  async function loadOlderMessages() {
    if (!activeConversationId || !chatNextPageToken || chatLoading) return;
    const requestId = messagesRequestRef.current;
    setChatLoading(true);
    try {
      const result = await api.getConversationMessages(
        activeConversationId,
        await getToken(),
        chatNextPageToken,
      );
      if (requestId !== messagesRequestRef.current) return;
      setChatMessages((items) => [...result.messages, ...items]);
      setChatHasMore(result.hasMore);
      setChatNextPageToken(result.nextPageToken);
    } catch (error) {
      if (requestId === messagesRequestRef.current) {
        setFeedback({ type: "error", text: error.message });
      }
    } finally {
      if (requestId === messagesRequestRef.current) {
        setChatLoading(false);
      }
    }
  }

  async function renameConversation(conversation) {
    const title = window.prompt("Rename conversation", conversation.title);
    if (title === null || !title.trim()) return;
    try {
      const result = await api.renameConversation(
        conversation.conversationId,
        title.trim(),
        await getToken(),
      );
      setConversations((items) => items.map((item) => item.conversationId === conversation.conversationId
        ? { ...item, title: result.title }
        : item));
    } catch (error) {
      setFeedback({ type: "error", text: error.message });
    }
  }

  async function deleteConversation(conversation) {
    if (!window.confirm(`Delete "${conversation.title}" and its messages? This cannot be undone.`)) return;
    try {
      await api.deleteConversation(conversation.conversationId, await getToken());
      setConversations((items) => items.filter((item) => item.conversationId !== conversation.conversationId));
      if (activeConversationId === conversation.conversationId) {
        messagesRequestRef.current += 1;
        setActiveConversationId(null);
        setChatMessages([]);
        setChatLoadError("");
        setChatHasMore(false);
        setChatNextPageToken(null);
      }
    } catch (error) {
      setFeedback({ type: "error", text: error.message });
    }
  }

  async function reportAnalysis(payload) {
    if (message.trim() || description.trim()) {
      const confirmReplace = window.confirm("Replace the current report draft with the analyzed message?");
      if (!confirmReplace) return;
    }
    setMessage(payload.message);
    setCategory(payload.category);
    setDescription("");
    setReportFormOpen(true);
    setReportSuccess(null);
    setReportForm((current) => ({
      ...current,
      suspiciousItem: payload.message,
      incidentTitle: `Reported suspicious message`,
      detectedCategory: payload.category,
    }));
    setReportContext({
      conversationId: payload.conversationId,
      analysisId: payload.analysisId,
    });
    changeSection("reporting");
  }

  async function submitReport(event) {
    event.preventDefault();
    const suspiciousItem = reportForm.suspiciousItem || message;
    if (!reportForm.reporterName.trim() || !reportForm.reporterEmail.trim()) {
      setFeedback({ type: "error", text: "Full name and email address are required." });
      return;
    }
    if (!emailPattern.test(reportForm.reporterEmail)) {
      setFeedback({ type: "error", text: "Enter a valid email address." });
      return;
    }
    if (!category || !reportForm.incidentTitle.trim() || !description.trim() || !reportForm.incidentDate || !reportForm.communicationPlatform) {
      setFeedback({ type: "error", text: "Complete the scam category, title, description, incident date, and platform." });
      return;
    }
    if (!suspiciousItem.trim()) {
      setFeedback({ type: "error", text: "Add the suspicious message, phone number, or website." });
      return;
    }
    if (suspiciousItem.length > 10_000 || description.length > 2_000) {
      setFeedback({ type: "error", text: "The message or description is longer than the allowed limit." });
      return;
    }
    if (!reportForm.consent) {
      setFeedback({ type: "error", text: "Confirm the accuracy and consent checkbox before submitting." });
      return;
    }
    for (const file of reportFiles) {
      const allowed = file.type.startsWith("image/") || [
        "application/pdf",
        "application/msword",
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        "text/plain",
      ].includes(file.type);
      if (!allowed) {
        setFeedback({ type: "error", text: `${file.name} is not a supported file type.` });
        return;
      }
      if (file.size > 10 * 1024 * 1024) {
        setFeedback({ type: "error", text: `${file.name} exceeds the 10 MB limit.` });
        return;
      }
    }
    setSubmitting(true);
    setFeedback(initialFeedback);
    try {
      const clientRequestId = reportClientRequestId || crypto.randomUUID();
      setReportClientRequestId(clientRequestId);
      const result = await api.createReport({
        message: suspiciousItem,
        category: category || null,
        description,
        reporterName: reportForm.reporterName,
        reporterEmail: reportForm.reporterEmail,
        reporterMobile: reportForm.reporterMobile,
        state: reportForm.state,
        city: reportForm.city,
        incidentTitle: reportForm.incidentTitle,
        suspiciousItem,
        incidentDate: reportForm.incidentDate,
        communicationPlatform: reportForm.communicationPlatform,
        financialLossStatus: reportForm.financialLossStatus,
        amountLost: reportForm.financialLossStatus === "Yes, money was lost" ? reportForm.amountLost : "",
        transactionId: reportForm.transactionId,
        bankPaymentApp: reportForm.bankPaymentApp,
        additionalInformation: reportForm.additionalInformation,
        detectedCategory: reportForm.detectedCategory || category,
        consent: true,
        clientRequestId,
        ...(reportContext ? {
          conversationId: reportContext.conversationId,
          analysisId: reportContext.analysisId,
        } : {}),
      }, await getToken());
      const reportId = result.reportId;
      if (reportFiles.length) {
        const evidenceFiles = await uploadReportEvidence(reportId, user.uid, reportFiles);
        await api.updateReportEvidence(reportId, evidenceFiles, await getToken());
      }
      setReportSuccess({
        reportId,
        createdAt: new Date().toISOString(),
        category: formatCategory(category),
        status: result.duplicate ? "Submitted" : "Submitted",
      });
      setFeedback(initialFeedback);
      setMessage("");
      setCategory("");
      setDescription("");
      setReportContext(null);
      setReportFiles([]);
      await loadReports(false);
    } catch (error) {
      setFeedback({ type: "error", text: error.message });
    } finally {
      setSubmitting(false);
    }
  }

  async function loadReports(showFeedback = true) {
    setReportsLoading(true);
    if (showFeedback) setFeedback(initialFeedback);
    try {
      const result = await api.getMyReports(await getToken());
      if (!Array.isArray(result.reports)) {
        throw new Error("The report history response was invalid. Retry loading it.");
      }
      setReports(result.reports);
    } catch (error) {
      if (showFeedback) setFeedback({ type: "error", text: error.message });
    } finally {
      setReportsLoading(false);
    }
  }

  function changeSection(nextSection) {
    setSection(nextSection);
    setMobileSidebarOpen(false);
    setFeedback(initialFeedback);
    if (nextSection === "reporting") {
      setReportForm((current) => ({
        ...current,
        reporterName: current.reporterName || user.displayName || "",
        reporterEmail: current.reporterEmail || user.email || "",
      }));
      loadReports();
    }
  }

  const navigation = [
    { id: "home", label: "Home", icon: "home" },
    { id: "detection", label: "Detection", icon: "scan" },
    { id: "reporting", label: "Reporting", icon: "report" },
    { id: "awareness", label: "Awareness", icon: "book" },
  ];

  return (
    <div className={`app-shell${sidebarCollapsed ? " sidebar-collapsed" : ""}`}>
      {mobileSidebarOpen && <button className="sidebar-backdrop" type="button" aria-label="Close navigation" onClick={() => setMobileSidebarOpen(false)} />}
      <aside className={`app-sidebar${mobileSidebarOpen ? " mobile-open" : ""}`} aria-label="Application sidebar">
        <div className="sidebar-brand">
          <Brand compact />
          {!sidebarCollapsed && <span className="sidebar-tagline">DIGITAL SAFETY PLATFORM</span>}
          <button className="sidebar-close" type="button" aria-label="Close menu" onClick={() => setMobileSidebarOpen(false)}><Icon name="close" /></button>
        </div>
        <div className="sidebar-section-label">{!sidebarCollapsed && "WORKSPACE"}</div>
        <nav className="sidebar-navigation" aria-label="Main navigation">
          {navigation.map((item) => (
            <button type="button" key={item.id} title={sidebarCollapsed ? item.label : undefined}
              className={`sidebar-link${section === item.id ? " active" : ""}`}
              aria-current={section === item.id ? "page" : undefined}
              onClick={() => changeSection(item.id)}>
              <Icon name={item.icon} size={19} /><span>{item.label}</span>
            </button>
          ))}
        </nav>
        <div className="sidebar-bottom">
          <div className="sidebar-security"><span className="security-pulse" /><span>{!sidebarCollapsed && "Email verified"}</span></div>
          <div className="sidebar-user">
            <span className="user-avatar">{(user.email || "S").slice(0, 1).toUpperCase()}</span>
            {!sidebarCollapsed && <span className="sidebar-user-email" title={user.email}>{user.email}</span>}
          </div>
          <button className="sidebar-logout" type="button" onClick={onLogout} title={sidebarCollapsed ? "Log out" : undefined}>
            <Icon name="back" size={18} /><span>{!sidebarCollapsed && "Log out"}</span>
          </button>
          <button className="sidebar-collapse" type="button" onClick={() => setSidebarCollapsed((value) => !value)}>
            <Icon name="back" size={16} /><span>{sidebarCollapsed ? "Expand sidebar" : "Collapse sidebar"}</span>
          </button>
        </div>
      </aside>
      <div className="app-content">
        <header className="workspace-header">
          <button className="mobile-menu-button" type="button" aria-label="Open navigation" onClick={() => setMobileSidebarOpen(true)}><Icon name="menu" /></button>
          <span className="workspace-breadcrumb"><span>ScamSense</span><span className="breadcrumb-divider">/</span>{navigation.find((item) => item.id === section)?.label}</span>
          <div className="workspace-user"><span className="status-dot" /> Verified account</div>
        </header>
        <main className="workspace-main">
          {section === "home" && <HomeDashboard user={user} onNavigate={changeSection} />}
          {section === "detection" && <DetectionChat
            conversations={conversations}
            conversationsLoading={conversationsLoading}
            conversationsError={conversationsError}
            onRetryConversations={loadConversations}
            activeConversationId={activeConversationId}
            messages={chatMessages}
            loading={chatLoading}
            messageLoadError={chatLoadError}
            sending={chatSending}
            search={chatSearch}
            onSearch={setChatSearch}
            drawerOpen={chatDrawerOpen}
            onDrawerChange={setChatDrawerOpen}
            hasMore={chatHasMore}
            onLoadMore={loadOlderMessages}
            feedback={feedback}
            onClearFeedback={() => setFeedback(initialFeedback)}
            onNewChat={createNewConversation}
            onSelectConversation={openConversation}
            onRenameConversation={renameConversation}
            onDeleteConversation={deleteConversation}
            onSendMessage={sendConversationMessage}
            onReportAnalysis={reportAnalysis}
          />}
          {section === "reporting" && <section className="page-section reporting-page">
            <PageHeading eyebrow="COMMUNITY REPORTING" title="ScamSense – Report a Scam" description="Report suspicious activities and online scams to help document incidents and improve digital safety awareness." />
            <Feedback feedback={feedback} />
            {selectedReport ? <div className="workspace-card report-detail">
              <button type="button" className="text-button" onClick={() => setSelectedReport(null)}><Icon name="back" size={15} /> Back to report history</button>
              <div className="report-detail-head"><div><span className="section-eyebrow">REPORT DETAILS</span><h2>{selectedReport.incidentTitle || selectedReport.message}</h2></div><span className="report-status">{selectedReport.status || "Submitted"}</span></div>
              <dl className="report-detail-grid">
                <div><dt>Report ID</dt><dd>{selectedReport.reportId}</dd></div><div><dt>Submitted</dt><dd>{formatDate(selectedReport.createdAt)}</dd></div>
                <div><dt>Reporter</dt><dd>{selectedReport.reporterName || user.displayName || "—"}<br />{selectedReport.reporterEmail || user.email || ""}</dd></div><div><dt>Contact</dt><dd>{selectedReport.reporterMobile || "—"}<br />{[selectedReport.city, selectedReport.state].filter(Boolean).join(", ") || "—"}</dd></div>
                <div><dt>Scam category</dt><dd>{formatCategory(selectedReport.scamCategory || selectedReport.reportedCategory)}</dd></div><div><dt>Platform</dt><dd>{selectedReport.communicationPlatform || "—"}</dd></div>
                <div><dt>Incident date</dt><dd>{selectedReport.incidentDate || "—"}</dd></div><div><dt>Financial loss</dt><dd>{selectedReport.financialLossStatus || "—"}{selectedReport.amountLost ? ` — ₹${selectedReport.amountLost}` : ""}</dd></div>
              </dl>
              <div className="report-detail-copy"><h3>Incident description</h3><p>{selectedReport.description || "—"}</p><h3>Suspicious item</h3><p>{selectedReport.suspiciousItem || selectedReport.message || "—"}</p>{selectedReport.additionalInformation && <><h3>Additional information</h3><p>{selectedReport.additionalInformation}</p></>}</div>
              <div className="report-status-timeline"><h3>Status timeline</h3>{(selectedReport.statusHistory?.length ? selectedReport.statusHistory : [{ status: selectedReport.status || "Submitted" }]).map((item, index) => <div className="timeline-row" key={`${item.status}-${index}`}><span className="timeline-dot" /><div><strong>{item.status}</strong>{(item.timestamp || (index === 0 && selectedReport.createdAt)) && <small>{formatDate(item.timestamp || selectedReport.createdAt)}</small>}</div></div>)}</div>
              {selectedReport.evidenceFiles?.length ? <div className="evidence-list"><h3>Evidence attachments</h3>{selectedReport.evidenceFiles.map((file, index) => <div key={`${file.storagePath}-${index}`}><Icon name="link" size={15} /><span>{file.name}</span><small>{Math.ceil((file.size || 0) / 1024)} KB</small></div>)}</div> : null}
              {(selectedReport.financialLossStatus === "Yes, money was lost") && <div className="guidance-panel"><strong>Report financial cyber fraud promptly</strong><p>Contact your bank/payment provider immediately. In India, use <a href="https://cybercrime.gov.in/" target="_blank" rel="noreferrer">cybercrime.gov.in</a> and call 1930 for applicable financial fraud. This ScamSense report does not automatically forward your complaint to authorities.</p></div>}
            </div> : reportSuccess ? <div className="workspace-card report-success">
              <span className="success-mark"><Icon name="check" size={28} /></span><h2>Report Submitted Successfully!</h2><p>Your incident report has been successfully recorded in ScamSense.</p>
              <dl className="success-grid"><div><dt>Unique Report ID</dt><dd>{reportSuccess.reportId}</dd></div><div><dt>Submission date</dt><dd>{formatDate(reportSuccess.createdAt)}</dd></div><div><dt>Scam category</dt><dd>{reportSuccess.category}</dd></div><div><dt>Report status</dt><dd>{reportSuccess.status}</dd></div></dl>
              <div className="guidance-panel"><strong>Need to report officially?</strong><p>ScamSense does not automatically send this report to police, banks or government agencies. Contact your bank for financial loss and use <a href="https://cybercrime.gov.in/" target="_blank" rel="noreferrer">cybercrime.gov.in</a> or 1930 in India where applicable.</p></div>
              <div className="form-actions"><button type="button" className="primary-button" onClick={() => { setReportSuccess(null); setReportFormOpen(false); }}>View My Reports</button><button type="button" className="secondary-button" onClick={() => {
                setReportSuccess(null); setReportFormOpen(true); setReportClientRequestId(""); setReportContext(null); setMessage(""); setCategory(""); setDescription("");
                setReportForm({ reporterName: user.displayName || "", reporterEmail: user.email || "", reporterMobile: "", state: "", city: "", incidentTitle: "", incidentDate: "", suspiciousItem: "", communicationPlatform: "", financialLossStatus: "No financial loss", amountLost: "", transactionId: "", bankPaymentApp: "", additionalInformation: "", consent: false });
              }}>Submit Another Report</button></div>
            </div> : <>
              <div className="report-summary-cards">
                {[["Total Reports Submitted", reports.length], ["Reports Under Review", reports.filter((item) => (item.status || "").toLowerCase().includes("review")).length], ["Resolved Reports", reports.filter((item) => (item.status || "").toLowerCase() === "resolved").length], ["Recently Submitted Report", reports[0] ? formatDate(reports[0].createdAt) : "None"]].map(([title, value]) => <article className="report-summary-card" key={title}><span>{title}</span><strong>{value}</strong></article>)}
              </div>
              {!reportFormOpen ? <div className="report-entry-grid">
                <button type="button" className="report-entry-card" onClick={() => { setReportFormOpen(true); setReportForm((current) => ({ ...current, reporterName: current.reporterName || user.displayName || "", reporterEmail: current.reporterEmail || user.email || "" })); }}><span className="feature-icon"><Icon name="plus" /></span><div><strong>Submit a New Report</strong><p>Document a suspicious message, call, website or financial scam.</p></div><Icon name="arrow" size={18} /></button>
                <button type="button" className="report-entry-card" onClick={() => document.querySelector(".report-history")?.scrollIntoView({ behavior: "smooth" })}><span className="feature-icon"><Icon name="report" /></span><div><strong>My Report History</strong><p>Search and review reports submitted from your account.</p></div><Icon name="arrow" size={18} /></button>
              </div> : <div className="workspace-card report-form-card">
                <div className="report-form-head"><div><span className="section-eyebrow">NEW INCIDENT REPORT</span><h2>Submit a New Report</h2></div><button type="button" className="text-button" onClick={() => setReportFormOpen(false)}>Cancel</button></div>
                {reportContext && <div className="report-context-banner"><Icon name="shield" size={18} /><div><strong>Reporting a ScamSense AI analysis.</strong><span>The original suspicious item and detected category are prefilled. Review and edit them before submission.</span></div></div>}
                <form onSubmit={submitReport}>
                  <fieldset><legend>Section A: Personal Information</legend><div className="report-form-grid">
                    <div className="field"><label htmlFor="reporterName">Full Name *</label><input id="reporterName" value={reportForm.reporterName} onChange={(event) => setReportForm({ ...reportForm, reporterName: event.target.value })} required /></div>
                    <div className="field"><label htmlFor="reporterEmail">Email Address *</label><input id="reporterEmail" type="email" value={reportForm.reporterEmail} onChange={(event) => setReportForm({ ...reportForm, reporterEmail: event.target.value })} required /></div>
                    <div className="field"><label htmlFor="reporterMobile">Mobile Number</label><input id="reporterMobile" value={reportForm.reporterMobile} onChange={(event) => setReportForm({ ...reportForm, reporterMobile: event.target.value })} /></div>
                    <div className="field"><label htmlFor="reportState">State</label><input id="reportState" value={reportForm.state} onChange={(event) => setReportForm({ ...reportForm, state: event.target.value })} /></div>
                    <div className="field"><label htmlFor="reportCity">City</label><input id="reportCity" value={reportForm.city} onChange={(event) => setReportForm({ ...reportForm, city: event.target.value })} /></div>
                  </div></fieldset>
                  <fieldset><legend>Section B: Scam Incident Information</legend><div className="report-form-grid">
                    <div className="field"><label htmlFor="scamCategory">Scam Category *</label><select id="scamCategory" value={category} onChange={(event) => setCategory(event.target.value)} required><option value="">Choose a category</option>{[["financial_fraud","Financial Fraud / UPI Scam"],["bank_phishing","Bank Phishing / KYC Scam"],["government_impersonation","Government Impersonation"],["fake_customer_care_scam","Fake Customer Care"],["screen_sharing_scam","Screen-Sharing / Remote Access Scam"],["romance_parcel_sextortion","Romance / Parcel / Sextortion Scam"],["other","Other"]].map(([value,label]) => <option value={value} key={value}>{label}</option>)}</select></div>
                    <div className="field"><label htmlFor="incidentTitle">Incident Title *</label><input id="incidentTitle" value={reportForm.incidentTitle} onChange={(event) => setReportForm({ ...reportForm, incidentTitle: event.target.value })} required /></div>
                    <div className="field field-full"><label htmlFor="incidentDescription">Incident Description *</label><textarea id="incidentDescription" rows={4} maxLength={2000} value={description} onChange={(event) => setDescription(event.target.value)} required /><div className="character-count">{description.length.toLocaleString()} / 2,000 characters</div></div>
                    <div className="field field-full"><label htmlFor="suspiciousItem">Suspicious Message / Phone Number / Website *</label><textarea id="suspiciousItem" rows={3} maxLength={10000} value={reportForm.suspiciousItem || message} onChange={(event) => { setReportForm({ ...reportForm, suspiciousItem: event.target.value }); setMessage(event.target.value); }} required readOnly={Boolean(reportContext)} /></div>
                    <div className="field"><label htmlFor="incidentDate">Date of Incident *</label><input id="incidentDate" type="date" value={reportForm.incidentDate} onChange={(event) => setReportForm({ ...reportForm, incidentDate: event.target.value })} required /></div>
                    <div className="field"><label htmlFor="communicationPlatform">Platform *</label><select id="communicationPlatform" value={reportForm.communicationPlatform} onChange={(event) => setReportForm({ ...reportForm, communicationPlatform: event.target.value })} required><option value="">Choose a platform</option>{["WhatsApp","SMS","Phone Call","Email","Website","Social Media","UPI / Payment Application","Other"].map((item) => <option key={item}>{item}</option>)}</select></div>
                    <div className="field"><label htmlFor="financialLoss">Financial Loss *</label><select id="financialLoss" value={reportForm.financialLossStatus} onChange={(event) => setReportForm({ ...reportForm, financialLossStatus: event.target.value })}><option>No financial loss</option><option>Yes, money was lost</option></select></div>
                    {reportForm.financialLossStatus === "Yes, money was lost" && <><div className="field"><label htmlFor="amountLost">Amount Lost (₹)</label><input id="amountLost" type="number" min="0" step="0.01" value={reportForm.amountLost} onChange={(event) => setReportForm({ ...reportForm, amountLost: event.target.value })} /></div><div className="field"><label htmlFor="transactionId">Transaction ID</label><input id="transactionId" value={reportForm.transactionId} onChange={(event) => setReportForm({ ...reportForm, transactionId: event.target.value })} /></div><div className="field"><label htmlFor="bankPaymentApp">Bank / Payment Application</label><input id="bankPaymentApp" value={reportForm.bankPaymentApp} onChange={(event) => setReportForm({ ...reportForm, bankPaymentApp: event.target.value })} /></div></>}
                    <div className="field field-full"><label htmlFor="additionalInformation">Additional Information</label><textarea id="additionalInformation" rows={3} maxLength={2000} value={reportForm.additionalInformation} onChange={(event) => setReportForm({ ...reportForm, additionalInformation: event.target.value })} /></div>
                  </div></fieldset>
                  <fieldset><legend>Section C: Evidence Upload</legend><div className="field"><label htmlFor="reportEvidence">Screenshots or documents</label><input id="reportEvidence" type="file" multiple accept="image/*,.pdf,.doc,.docx,.txt" onChange={(event) => setReportFiles(Array.from(event.target.files || []).slice(0, 10))} /><small>Common images and documents, up to 10 MB each. Evidence remains private to your account.</small></div>{reportFiles.length > 0 && <div className="selected-files">{reportFiles.map((file, index) => <div key={`${file.name}-${index}`}><Icon name="link" size={14} /><span>{file.name}</span><button type="button" aria-label={`Remove ${file.name}`} onClick={() => setReportFiles((current) => current.filter((_, itemIndex) => itemIndex !== index))}><Icon name="close" size={14} /></button></div>)}</div>}</fieldset>
                  <fieldset><legend>Section D: Confirmation and Consent</legend><p className="consent-note">Submitting stores this report in ScamSense’s reporting database. It does not automatically forward the complaint to police, banks or government authorities.</p><label className="consent-checkbox"><input type="checkbox" checked={reportForm.consent} onChange={(event) => setReportForm({ ...reportForm, consent: event.target.checked })} /><span>I confirm that the information provided is accurate to the best of my knowledge and agree to submit this report to ScamSense.</span></label></fieldset>
                  <div className="form-actions"><button type="button" className="secondary-button" onClick={() => setReportFormOpen(false)}>Cancel</button><button type="submit" className="primary-button" disabled={submitting}>{submitting ? <><span className="spinner" /> Submitting…</> : <>Submit Report <Icon name="arrow" size={17} /></>}</button></div>
                </form>
              </div>}
              <div className="workspace-card report-history"><div className="report-history-head"><div><span className="section-eyebrow">PRIVATE TO YOUR ACCOUNT</span><h2 className="card-title">My Report History</h2></div><button className="text-button" type="button" onClick={() => loadReports()} disabled={reportsLoading}>{reportsLoading ? "Refreshing…" : "Refresh"}</button></div>
                <div className="report-filters"><div className="filter-search"><Icon name="search" size={15} /><input aria-label="Search reports" value={reportSearch} onChange={(event) => setReportSearch(event.target.value)} placeholder="Search Report ID or title" /></div><select aria-label="Filter category" value={reportCategoryFilter} onChange={(event) => setReportCategoryFilter(event.target.value)}><option value="">All categories</option>{["financial_fraud","bank_phishing","government_impersonation","fake_customer_care_scam","screen_sharing_scam","romance_parcel_sextortion","other"].map((item) => <option value={item} key={item}>{formatCategory(item)}</option>)}</select><select aria-label="Filter status" value={reportStatusFilter} onChange={(event) => setReportStatusFilter(event.target.value)}><option value="">All statuses</option><option>Submitted</option><option>Under Review</option><option>Resolved</option><option>Rejected</option></select><select aria-label="Sort reports" value={reportSort} onChange={(event) => setReportSort(event.target.value)}><option value="newest">Newest</option><option value="oldest">Oldest</option></select></div>
                {reportsLoading && !reports.length ? <p className="empty-state">Loading your reports…</p> : (() => {
                  const filtered = reports.filter((report) => {
                    const query = reportSearch.toLowerCase();
                    const title = String(report.incidentTitle || report.message || "").toLowerCase();
                    const matchesSearch = !query || report.reportId.toLowerCase().includes(query) || title.includes(query);
                    const matchesCategory = !reportCategoryFilter || (report.reportedCategory === reportCategoryFilter || report.scamCategory === reportCategoryFilter);
                    const matchesStatus = !reportStatusFilter || (report.status || "Submitted") === reportStatusFilter;
                    return matchesSearch && matchesCategory && matchesStatus;
                  }).sort((a, b) => {
                    const aTime = new Date(a.createdAt || 0).getTime();
                    const bTime = new Date(b.createdAt || 0).getTime();
                    return reportSort === "oldest" ? aTime - bTime : bTime - aTime;
                  });
                  return filtered.length ? filtered.map((report) => <article className="report-item" key={report.reportId}><div className="report-item-heading"><strong>{report.incidentTitle || formatCategory(report.reportedCategory || "other")}</strong><span>{formatDate(report.createdAt)}</span></div><p>{formatCategory(report.scamCategory || report.reportedCategory || "other")} · Report ID: {report.reportId}</p>{report.financialLossStatus && <small>Financial loss: {report.financialLossStatus}</small>}<div className="report-item-actions"><span className="report-status">{report.status || "Submitted"}</span><button type="button" className="text-button" onClick={async () => { try { const result = await api.getReport(report.reportId, await getToken()); setSelectedReport(result.report); } catch (error) { setFeedback({ type: "error", text: error.message }); } }}>View Details</button></div></article>) : <div className="empty-state-card"><span className="feature-icon"><Icon name="report" /></span><strong>No reports found</strong><p>You haven't submitted any reports yet. Your submitted reports will appear here.</p></div>;
                })()}
              </div>
            </>}
          </section>}
          {section === "awareness" && <AwarenessAcademy user={user} />}
        </main>
        <footer className="workspace-footer"><Brand compact /><span>Think before you trust. Verify before you act.</span><nav aria-label="Footer navigation">{navigation.map((item) => <button key={item.id} type="button" onClick={() => changeSection(item.id)}>{item.label}</button>)}</nav><small>© {new Date().getFullYear()} ScamSense</small></footer>
      </div>
    </div>
  );
}

function DetectionChat({
  conversations,
  conversationsLoading,
  conversationsError,
  onRetryConversations,
  activeConversationId,
  messages,
  loading,
  messageLoadError,
  sending,
  search,
  onSearch,
  drawerOpen,
  onDrawerChange,
  hasMore,
  onLoadMore,
  feedback,
  onClearFeedback,
  onNewChat,
  onSelectConversation,
  onRenameConversation,
  onDeleteConversation,
  onSendMessage,
  onReportAnalysis,
}) {
  const [mode, setMode] = useState("analyze");
  const [draft, setDraft] = useState("");
  const [sendError, setSendError] = useState("");
  const [copiedMessageId, setCopiedMessageId] = useState("");
  const [sendingRequest, setSendingRequest] = useState(null);
  const composerRef = useRef(null);
  const messageScrollRef = useRef(null);
  const bottomRef = useRef(null);
  const lastMessageIdRef = useRef(null);
  const filteredConversations = conversations.filter((conversation) =>
    [conversation.title, conversation.lastMessagePreview]
      .some((value) => String(value || "").toLowerCase().includes(search.trim().toLowerCase())),
  );
  const visibleError = sendError ? { type: "error", text: sendError } : feedback;

  useEffect(() => {
    const newestMessageId = messages.at(-1)?.messageId || null;
    if (newestMessageId !== lastMessageIdRef.current || sending) {
      bottomRef.current?.scrollIntoView({ behavior: "smooth", block: "end" });
    }
    lastMessageIdRef.current = newestMessageId;
  }, [messages, sending]);

  async function sendMessage(text = draft, retryRequest = null) {
    if (!text.trim() || loading || sending || (sendingRequest && !retryRequest)) return;
    if (text.length > 10_000) {
      setSendError("Messages must be 10,000 characters or fewer.");
      return;
    }

    const request = retryRequest || {
      message: text,
      mode,
      id: crypto.randomUUID(),
    };
    setSendingRequest(request);
    setSendError("");
    onClearFeedback();
    try {
      await onSendMessage(request.message, request.mode, request.id);
      setDraft("");
      setSendingRequest(null);
    } catch (error) {
      setSendError(error.message || "Your message could not be sent. Please try again.");
      setSendingRequest(error.retryWithNewRequest
        ? { ...request, id: crypto.randomUUID() }
        : request);
    }
  }

  function handleComposerKeyDown(event) {
    if (event.key === "Enter" && !event.shiftKey && !event.nativeEvent.isComposing) {
      event.preventDefault();
      sendMessage();
    }
  }

  async function copyMessage(message) {
    try {
      await navigator.clipboard.writeText(message.content);
      setCopiedMessageId(message.messageId);
      window.setTimeout(() => setCopiedMessageId(""), 1500);
    } catch {
      setSendError("Clipboard access is unavailable in this browser.");
    }
  }

  async function loadOlderPreservingScroll() {
    const scrollElement = messageScrollRef.current;
    const previousHeight = scrollElement?.scrollHeight || 0;
    await onLoadMore();
    window.requestAnimationFrame(() => {
      if (scrollElement) {
        scrollElement.scrollTop += scrollElement.scrollHeight - previousHeight;
      }
    });
  }

  function useSuggestion(suggestionMode, text) {
    setMode(suggestionMode);
    setDraft(text);
    composerRef.current?.focus();
  }

  return (
    <section className="detection-chat" aria-label="ScamSense AI chat">
      {drawerOpen && <button className="chat-drawer-backdrop" type="button" aria-label="Close conversation history" onClick={() => onDrawerChange(false)} />}
      <aside className={`chat-history${drawerOpen ? " chat-history-open" : ""}`} aria-label="Conversation history">
        <div className="chat-history-header">
          <div><span className="section-eyebrow">YOUR WORKSPACE</span><h2>Conversations</h2></div>
          <div className="chat-history-header-actions">
            <button type="button" className="chat-icon-button" aria-label="Refresh conversation history" onClick={onRetryConversations} disabled={conversationsLoading}><Icon name="retry" size={15} /></button>
            <button type="button" className="chat-icon-button chat-mobile-close" aria-label="Close history" onClick={() => onDrawerChange(false)}><Icon name="close" size={18} /></button>
          </div>
        </div>
        <button type="button" className="chat-new-button" onClick={onNewChat} disabled={loading || sending}>
          <Icon name="plus" size={17} /> New conversation
        </button>
        <label className="chat-search">
          <Icon name="search" size={17} />
          <input value={search} onChange={(event) => onSearch(event.target.value)} placeholder="Search conversations" aria-label="Search conversations" />
        </label>
        <div className="chat-conversation-list" aria-label="Saved conversations">
          {conversationsLoading
            ? <p className="chat-history-empty" role="status">Loading conversation history…</p>
            : conversationsError
              ? <div className="chat-history-empty" role="alert"><p>{conversationsError}</p><button type="button" className="text-button" onClick={onRetryConversations}>Retry loading history</button></div>
              : filteredConversations.map((conversation) => (
            <div className={`chat-conversation${conversation.conversationId === activeConversationId ? " chat-conversation-active" : ""}`} key={conversation.conversationId}>
              <button type="button" className="chat-conversation-select" onClick={() => onSelectConversation(conversation.conversationId)} disabled={loading || sending}>
                <span className="chat-conversation-icon"><Icon name="chat" size={17} /></span>
                <span className="chat-conversation-copy"><strong>{conversation.title}</strong><small>{conversation.lastMessagePreview || "No messages yet"}</small></span>
              </button>
              <div className="chat-conversation-actions">
                <button type="button" className="chat-icon-button" aria-label={`Rename ${conversation.title}`} title="Rename" onClick={() => onRenameConversation(conversation)} disabled={loading || sending}><Icon name="edit" size={15} /></button>
                <button type="button" className="chat-icon-button chat-delete-button" aria-label={`Delete ${conversation.title}`} title="Delete" onClick={() => onDeleteConversation(conversation)} disabled={loading || sending}><Icon name="trash" size={15} /></button>
              </div>
            </div>
          ))}
          {!conversationsLoading && !conversationsError && !filteredConversations.length && <p className="chat-history-empty">{search ? "No conversations match your search." : "Your saved conversations will appear here."}</p>}
        </div>
        <div className="chat-history-note"><Icon name="lock" size={14} /><span>Your chat history is private to your account.</span></div>
      </aside>

      <div className="chat-workspace">
        <header className="chat-topbar">
          <button type="button" className="chat-icon-button chat-mobile-history" aria-label="Open conversation history" onClick={() => onDrawerChange(true)}><Icon name="menu" size={19} /></button>
          <div><span className="section-eyebrow">SCAMSENSE AI</span><h1>{conversations.find((item) => item.conversationId === activeConversationId)?.title || "Scam detection"}</h1></div>
          <span className="chat-status"><span /> AI assistant</span>
        </header>

        <Feedback feedback={visibleError} />
        <div className="chat-message-scroll" ref={messageScrollRef} aria-live="polite" aria-busy={loading || sending}>
          {loading && <div className="chat-loading"><span className="spinner" /> Loading conversation…</div>}
          {messageLoadError && !loading && <div className="feedback feedback-error" role="alert"><span>{messageLoadError}</span><button type="button" className="text-button" onClick={() => onSelectConversation(activeConversationId)} disabled={!activeConversationId}>Retry loading messages</button></div>}
          {hasMore && !loading && <button type="button" className="chat-load-older" onClick={loadOlderPreservingScroll}>Load earlier messages</button>}
          {!messages.length && !loading && !messageLoadError && (
            <div className="chat-welcome">
              <span className="chat-welcome-icon"><Icon name="shield" size={27} /></span>
              <span className="section-eyebrow">A SAFER WAY TO GET CLARITY</span>
              <h2>How can I help you today?</h2>
              <p>Analyze a suspicious message or ask a question about common scam tactics. ScamSense AI is an awareness tool, not a guarantee of safety.</p>
              <div className="chat-suggestions">
                <button type="button" onClick={() => useSuggestion("analyze", "")}><Icon name="scan" size={17} /><span><strong>Analyze a message</strong><small>Check an email, text, or DM for scam indicators</small></span><Icon name="arrow" size={16} /></button>
                <button type="button" onClick={() => useSuggestion("ask", "What are common warning signs of a phishing message?")}><Icon name="awareness" size={17} /><span><strong>Learn about scam tactics</strong><small>Ask how to recognize suspicious requests</small></span><Icon name="arrow" size={16} /></button>
              </div>
            </div>
          )}
          {messages.map((item) => {
            const relatedMessage = item.analysisId
              ? messages.find((candidate) => candidate.messageId === item.analysisId)
              : null;
            const classification = item.structuredAnalysis;
            const isAnalysis = ["analysis", "analysis_classifier_only"].includes(item.messageType)
              && Boolean(classification);
            return (
              <article className={`chat-turn chat-turn-${item.role}`} key={item.messageId}>
                <span className="chat-avatar">{item.role === "assistant" ? <Icon name="shield" size={17} /> : "You"}</span>
                <div className="chat-turn-content">
                  <div className="chat-turn-heading"><strong>{item.role === "assistant" ? "ScamSense AI" : "You"}</strong><time>{formatChatTime(item.createdAt)}</time></div>
                  {isAnalysis && (
                    <div className={`analysis-result${classification.category === "legit" ? " analysis-result-legit" : ""}`}>
                      <div className="analysis-result-heading"><span className="analysis-result-icon"><Icon name={classification.category === "legit" ? "check" : "warning"} size={19} /></span><span><small>CLASSIFIER ASSESSMENT</small><strong>{formatCategory(classification.category)}</strong></span></div>
                      <div className="analysis-confidence"><span>Model confidence</span><strong>{Number.isFinite(classification.modelConfidencePercent) ? `${classification.modelConfidencePercent.toFixed(1)}%` : "Unavailable"}</strong></div>
                      <p>{classification.confidenceNote || "Classifier predictions are not a guarantee of real-world risk."}</p>
                      {item.response?.assessment && <p className="analysis-ai-assessment">{item.response.assessment}</p>}
                      {item.response?.aiAvailable === false && <p className="analysis-ai-unavailable">AI explanation unavailable: {item.response.aiUnavailableReason || "showing the existing classifier result only."}</p>}
                    </div>
                  )}
                  {item.content && <p className="chat-message-content">{item.content}</p>}
                  {item.role === "assistant"
                    && (typeof item.content !== "string" || !item.content.trim())
                    && <p className="chat-message-content">No reply was saved for this message. Send it again to retry.</p>}
                  {Array.isArray(item.response?.indicators) && item.response.indicators.length > 0 && <div className="chat-response-list"><strong>Possible indicators</strong><ul>{item.response.indicators.map((indicator, index) => <li key={`${item.messageId}-indicator-${index}`}>{indicator}</li>)}</ul></div>}
                  {Array.isArray(item.response?.safetyPrecautions) && item.response.safetyPrecautions.length > 0 && <div className="chat-response-list chat-safety-list"><strong>Safer next steps</strong><ul>{item.response.safetyPrecautions.map((tip, index) => <li key={`${item.messageId}-tip-${index}`}>{tip}</li>)}</ul></div>}
                  <div className="chat-message-actions">
                    <button type="button" className="chat-copy-button" onClick={() => copyMessage(item)}><Icon name="copy" size={14} />{copiedMessageId === item.messageId ? "Copied" : "Copy"}</button>
                    {isAnalysis && item.response?.aiAvailable === false && relatedMessage && <button type="button" className="chat-copy-button" onClick={() => sendMessage(relatedMessage.content, {
                      message: relatedMessage.content,
                      mode: "analyze",
                      id: crypto.randomUUID(),
                    })}><Icon name="retry" size={14} /> Retry AI explanation</button>}
                    {isAnalysis && classification.category !== "legit" && relatedMessage && <button type="button" className="chat-copy-button" onClick={() => onReportAnalysis({
                      message: relatedMessage.content,
                      category: classification.category,
                      conversationId: activeConversationId,
                      analysisId: item.analysisId,
                    })}><Icon name="report" size={14} /> Report this message</button>}
                    {!isAnalysis && item.response?.offerReportingOptions && relatedMessage && classification?.category !== "legit" && <button type="button" className="chat-copy-button" onClick={() => onReportAnalysis({
                      message: relatedMessage.content,
                      category: classification.category,
                      conversationId: activeConversationId,
                      analysisId: item.analysisId,
                    })}><Icon name="report" size={14} /> Report through ScamSense</button>}
                  </div>
                </div>
              </article>
            );
          })}
          {sending && <div className="chat-typing"><span /><span /><span /><span>ScamSense AI is thinking</span></div>}
          <div ref={bottomRef} />
        </div>

        <div className="chat-composer-area">
          <div className="chat-mode-switch" role="group" aria-label="Message mode">
            <button type="button" className={mode === "analyze" ? "selected" : ""} aria-pressed={mode === "analyze"} onClick={() => setMode("analyze")} disabled={loading || sending}><Icon name="scan" size={15} /> Analyze message</button>
            <button type="button" className={mode === "ask" ? "selected" : ""} aria-pressed={mode === "ask"} onClick={() => setMode("ask")} disabled={loading || sending}><Icon name="chat" size={15} /> Ask ScamSense AI</button>
          </div>
          {sendError && sendingRequest &&           <button type="button" className="chat-retry-button" onClick={() => sendMessage(sendingRequest.message, sendingRequest)} disabled={loading || sending}><Icon name="retry" size={14} /> Retry sending</button>}
          <form className="chat-composer" onSubmit={(event) => { event.preventDefault(); sendMessage(); }}>
            <label className="sr-only" htmlFor="chat-message">{mode === "analyze" ? "Message to analyze" : "Question for ScamSense AI"}</label>
            <textarea id="chat-message" ref={composerRef} value={draft} onChange={(event) => setDraft(event.target.value)} onKeyDown={handleComposerKeyDown}
              placeholder={mode === "analyze" ? "Paste a suspicious message to analyze…" : "Ask about scam warning signs or safer online habits…"}
              rows={2} maxLength={10_000} disabled={loading || sending} />
            <div className="chat-composer-footer"><span>{draft.length.toLocaleString()} / 10,000 · Enter to send, Shift+Enter for a new line</span><button type="submit" className="chat-send-button" disabled={loading || sending || !draft.trim()} aria-label={sending ? "Sending message" : loading ? "Loading conversation" : "Send message"}>{sending || loading ? <span className="spinner" /> : <Icon name="send" size={18} />}</button></div>
          </form>
          <p className="chat-disclaimer">Messages are stored in your private chat history and sent to Gemini only for AI explanations. Do not share passwords, verification codes, or other sensitive information.</p>
        </div>
      </div>
    </section>
  );
}

function formatChatTime(value) {
  if (!value) return "";
  const date = new Date(value);
  return Number.isNaN(date.getTime())
    ? ""
    : date.toLocaleString(undefined, { month: "short", day: "numeric", hour: "numeric", minute: "2-digit" });
}

function PageHeading({ eyebrow, title, description }) {
  return <div className="home-heading page-heading"><span className="eyebrow">{eyebrow}</span><h1>{title}</h1><p>{description}</p></div>;
}

function formatCategory(category) {
  const names = {
    legit: "Legitimate message",
    financial_fraud: "Financial fraud",
    government_impersonation: "Government impersonation",
    bank_phishing: "Bank phishing",
    romance_parcel_sextortion: "Romance, parcel & sextortion scams",
    screen_sharing_scam: "Screen-sharing scam",
    fake_customer_care_scam: "Fake customer care scam",
    other: "Other",
  };
  return names[category] || String(category).replaceAll("_", " ");
}

function formatDate(value) {
  if (!value) return "Recently submitted";
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? "Recently submitted" : date.toLocaleDateString();
}

function HomeDashboard({ user, onNavigate }) {
  const features = [
    { section: "detection", icon: "scan", title: "Scam Detection", description: "Chat with ScamSense AI, analyze suspicious messages with the existing classifier, and revisit private conversation history.", action: "Detect scams" },
    { section: "reporting", icon: "report", title: "Scam Reporting", description: "Report suspicious messages and keep a private record of the reports you submit.", action: "Report a scam" },
    { section: "awareness", icon: "book", title: "Scam Awareness", description: "Recognize common tactics, spot warning signs, and learn practical ways to stay protected.", action: "Learn more" },
  ];
  const categories = [
    ["legit", "Legitimate message"], ["financial_fraud", "Financial fraud"],
    ["government_impersonation", "Government impersonation"], ["bank_phishing", "Bank phishing"],
    ["romance_parcel_sextortion", "Romance, parcel & sextortion"],
    ["screen_sharing_scam", "Screen-sharing scams"],
    ["fake_customer_care_scam", "Fake customer care"],
  ];

  return (
    <div className="dashboard-home">
      <div className="welcome-strip"><div><span className="section-eyebrow">YOUR DIGITAL SAFETY WORKSPACE</span><h1>Welcome to ScamSense{user.displayName ? `, ${user.displayName.split(" ")[0]}` : ""}</h1><p>Your intelligent companion for safer digital communication.</p></div><div className="security-status"><span className="status-icon"><Icon name="shield" /></span><span><strong>Safety tools ready</strong><small>Verify before you act</small></span><span className="status-dot" /></div></div>

      <section className="dashboard-hero">
        <div className="hero-dashboard-copy"><span className="hero-eyebrow"><span /> AI-POWERED DIGITAL SAFETY</span>
          <h2>Think Before You Click.<br /><span>Stay Safe Online.</span></h2>
          <p>ScamSense helps you identify suspicious messages, report potential scams, and learn how to protect yourself from digital fraud — all in one place.</p>
          <div className="hero-actions"><button className="primary-button" type="button" onClick={() => onNavigate("detection")}>Analyze a Message <Icon name="arrow" size={18} /></button><button className="secondary-button" type="button" onClick={() => onNavigate("awareness")}>Explore Scam Awareness</button></div>
        </div>
        <div className="hero-illustration" aria-hidden="true"><div className="illustration-glow" /><div className="illustration-orbit orbit-a" /><div className="illustration-orbit orbit-b" /><div className="illustration-shield"><Icon name="shield" size={76} /></div><div className="illustration-message"><span className="message-dot" /><span><b>Message checked</b><small>Take a moment to verify</small></span><Icon name="check" size={19} /></div><div className="illustration-tag"><Icon name="lock" size={16} /><span>Stay protected</span></div><span className="illustration-node node-a" /><span className="illustration-node node-b" /></div>
      </section>

      <section className="feature-overview"><div className="section-header"><div><span className="section-eyebrow">YOUR TOOLS</span><h2>One platform. Safer decisions.</h2></div><p>Choose a tool to get started</p></div><div className="feature-cards">{features.map((feature) => <article className="feature-card" key={feature.section}><span className={`feature-card-icon icon-${feature.section}`}><Icon name={feature.icon} size={21} /></span><h3>{feature.title}</h3><p>{feature.description}</p><button type="button" onClick={() => onNavigate(feature.section)}>{feature.action}<Icon name="arrow" size={16} /></button></article>)}</div></section>

      <section className="how-section"><div className="section-header"><div><span className="section-eyebrow">A CLEARER WAY FORWARD</span><h2>How ScamSense works</h2></div></div><div className="steps-grid">{[["01", "Start a conversation", "Analyze suspicious text or ask a question about common scam tactics."], ["02", "Classifier-led analysis", "The existing model predicts a category; Gemini can explain the result when configured."], ["03", "Choose a safer next step", "Review indicators and precautions, then report an analyzed message if needed."]].map(([number, title, description], index) => <article className="step-card" key={number}><span className="step-number">{number}</span><div><h3>{title}</h3><p>{description}</p></div>{index < 2 && <span className="step-connector" />}</article>)}</div><p className="section-footnote">Classifier predictions can be wrong and are not a guarantee of real-world risk.</p></section>

      <section className="category-section"><div className="section-header"><div><span className="section-eyebrow">SUPPORTED BY THE CLASSIFIER</span><h2>Categories ScamSense can recognize</h2></div><button className="text-button" type="button" onClick={() => onNavigate("detection")}>Analyze a message <Icon name="arrow" size={15} /></button></div><div className="category-chips">{categories.map(([id, label]) => <span className="category-chip" key={id}><span className="category-chip-dot" />{label}</span>)}</div></section>

      <section className="safety-banner"><span className="safety-banner-icon"><Icon name="shield" size={24} /></span><div><span className="section-eyebrow">A LITTLE CAUTION GOES A LONG WAY</span><h2>Stay one step ahead of scammers.</h2><p>Never share OTPs, passwords, or banking PINs. Verify links and sender identities before taking action. Be cautious of urgent payment requests or unrealistic rewards. Contact banks and organizations through their official channels.</p></div><button className="secondary-button" type="button" onClick={() => onNavigate("awareness")}>Explore safety tips <Icon name="arrow" size={16} /></button></section>
    </div>
  );
}

function App() {
  const [screen, setScreen] = useState("login");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [user, setUser] = useState(null);
  const [countdown, setCountdown] = useState(0);
  const [loading, setLoading] = useState(false);
  const [feedback, setFeedback] = useState(initialFeedback);
  const [fieldErrors, setFieldErrors] = useState({});
  const [existingAccount, setExistingAccount] = useState(false);

  useEffect(() => {
    const params = new URLSearchParams(window.location.search);
    if (params.get("emailVerified") === "1") {
      setScreen("email-confirmed");
      setFeedback({ type: "info", text: "If you completed Firebase's verification link, sign in to continue. ScamSense will confirm your verification status." });
      window.history.replaceState({}, "", window.location.pathname);
    }
  }, []);

  useEffect(() => {
    if (!firebaseConfigured) return undefined;

    let active = true;
    let unsubscribe = () => {};
    (async () => {
      try {
        const client = await getAuthClient();
        if (!active) return;

        let initialStateHandled = false;
        unsubscribe = onAuthStateChanged(client, (currentUser) => {
          if (initialStateHandled) return;
          initialStateHandled = true;
          unsubscribe();
          if (!currentUser) return;

          (async () => {
            try {
              const restoredUser = await reloadFirebaseUser(currentUser);
              if (!active) return;
              setEmail(restoredUser.email || "");
              if (!restoredUser.emailVerified) {
                setUser(restoredUser);
                setScreen("verify-email");
                setFeedback({
                  type: "info",
                  text: "Verify your email address before accessing ScamSense.",
                });
                return;
              }
              await establishBackendSession(restoredUser);
            } catch (error) {
              if (active) {
                setFeedback({ type: "error", text: authFlowErrorMessage(error) });
              }
            }
          })();
        }, (error) => {
          if (active) {
            setFeedback({ type: "error", text: authFlowErrorMessage(error) });
          }
        });
      } catch (error) {
        if (active) {
          setFeedback({ type: "error", text: authFlowErrorMessage(error) });
        }
      }
    })();

    return () => {
      active = false;
      unsubscribe();
    };
  }, []);

  useEffect(() => {
    if (countdown <= 0) return undefined;
    const timer = window.setTimeout(() => setCountdown((seconds) => seconds - 1), 1000);
    return () => window.clearTimeout(timer);
  }, [countdown]);

  function changeScreen(nextScreen) {
    setScreen(nextScreen);
    setFeedback(initialFeedback);
    setFieldErrors({});
    setExistingAccount(false);
    setPassword("");
    setConfirmPassword("");
  }

  function validateCredentials() {
    const errors = {};
    if (!emailPattern.test(email.trim())) errors.email = "Enter a valid email address.";
    if (!password) errors.password = "Enter your password.";
    else if (screen === "register" && password.length < 6) errors.password = "Use at least 6 characters.";
    if (screen === "register" && password !== confirmPassword) errors.confirmPassword = "Your passwords don't match.";
    setFieldErrors(errors);
    return Object.keys(errors).length === 0;
  }

  async function establishBackendSession(firebaseUser) {
    const token = await firebaseUser.getIdToken(true);
    await api.validateSession(token);
    setUser(firebaseUser);
    setScreen("home");
    setFeedback(initialFeedback);
    window.history.replaceState({}, "", "/home");
  }

  async function submitCredentials(event) {
    event.preventDefault();
    setFeedback(initialFeedback);
    if (!validateCredentials()) return;
    setLoading(true);
    try {
      const cleanEmail = email.trim().toLowerCase();
      if (screen === "register") {
        const { user: newUser, verificationError } = await createAccount(cleanEmail, password);
        setEmail(cleanEmail);
        setUser(newUser);
        setScreen("verify-email");
        setCountdown(verificationError ? 0 : 60);
        setPassword("");
        setConfirmPassword("");
        setFeedback(verificationError
          ? { type: "error", text: `Your account was created, but Firebase couldn't send the verification link: ${firebaseErrorMessage(verificationError)}` }
          : { type: "success", text: "A Firebase email verification link has been sent. Verify your email before continuing." });
      } else {
        const signedInUser = await signIn(cleanEmail, password);
        setEmail(cleanEmail);
        setPassword("");
        if (!signedInUser.emailVerified) {
          setUser(signedInUser);
          setScreen("verify-email");
          setFeedback({ type: "info", text: "Verify your email address before accessing ScamSense." });
        } else {
          await establishBackendSession(signedInUser);
        }
      }
    } catch (error) {
      if (error.code === "auth/email-already-in-use") setExistingAccount(true);
      setFeedback({ type: "error", text: authFlowErrorMessage(error) });
    } finally {
      setLoading(false);
    }
  }

  async function refreshVerification() {
    setLoading(true);
    setFeedback(initialFeedback);
    try {
      const client = await getAuthClient();
      const currentUser = client.currentUser;
      if (!currentUser) {
        setScreen("email-confirmed");
        setFeedback({ type: "info", text: "Sign in again to continue with your verified account." });
        return;
      }
      const refreshedUser = await reloadFirebaseUser(currentUser);
      setUser(refreshedUser);
      if (!client.currentUser?.emailVerified) {
        setFeedback({ type: "error", text: "Firebase has not confirmed this email yet. Open the link in your inbox, then try again." });
        return;
      }
      await establishBackendSession(refreshedUser);
    } catch (error) {
      setFeedback({ type: "error", text: authFlowErrorMessage(error) });
    } finally {
      setLoading(false);
    }
  }

  async function resendVerificationEmail() {
    if (!user || countdown > 0 || loading) return;
    setLoading(true);
    setFeedback(initialFeedback);
    try {
      await resendVerification(user);
      setCountdown(60);
      setFeedback({ type: "success", text: "A new Firebase verification link has been sent." });
    } catch (error) {
      setFeedback({ type: "error", text: firebaseErrorMessage(error) });
    } finally {
      setLoading(false);
    }
  }

  async function handleForgotPassword() {
    const cleanEmail = email.trim().toLowerCase();
    if (!emailPattern.test(cleanEmail)) {
      setFeedback({ type: "error", text: "Enter your email address first to request a password reset." });
      return;
    }
    setLoading(true);
    try {
      await resetPassword(cleanEmail);
      setFeedback({ type: "success", text: "If an account exists for that email, Firebase will send password reset instructions." });
    } catch (error) {
      setFeedback({ type: "error", text: firebaseErrorMessage(error) });
    } finally {
      setLoading(false);
    }
  }

  async function handleLogout() {
    try {
      await logout();
    } catch (error) {
      setFeedback({ type: "error", text: firebaseErrorMessage(error) });
    } finally {
      setUser(null);
      changeScreen("login");
      window.history.replaceState({}, "", "/");
    }
  }

  if (screen === "home" && user?.emailVerified) return <HomeView user={user} onLogout={handleLogout} />;

  return (
    <main className="page-shell">
      <InfoPanel />
      <section className="auth-side" aria-label="Account access">
        <div className="auth-card">
          <div className="card-topline"><span>YOUR DIGITAL SAFETY, STARTS HERE</span><span className="secure-label"><Icon name="lock" size={13} /> FIREBASE SECURE ACCESS</span></div>
          {screen === "verify-email" ? (
            <div className="auth-content otp-content">
              <button className="back-button" type="button" onClick={async () => { if (user) await logout(); setUser(null); changeScreen("login"); }} disabled={loading}><Icon name="back" size={17} /> Back to login</button>
              <div className="screen-icon"><Icon name="mail" size={25} /></div>
              <h2>Verify Your Email</h2>
              <p className="subheading">Firebase sent a verification link to <strong>{email}</strong>. Open it, then return here.</p>
              <Feedback feedback={feedback} />
              <button className="primary-button" type="button" onClick={refreshVerification} disabled={loading}>
                {loading ? <><span className="spinner" /> Checking…</> : <>I've verified my email <Icon name="arrow" size={18} /></>}
              </button>
              <div className="resend-row"><span>Need another link?</span>
                <button type="button" onClick={resendVerificationEmail} disabled={loading || countdown > 0}>
                  {countdown > 0 ? `Resend in 0:${String(countdown).padStart(2, "0")}` : "Resend verification link"}
                </button>
              </div>
              <p className="privacy-note"><Icon name="lock" size={14} /> Unverified accounts cannot access ScamSense features.</p>
            </div>
          ) : screen === "email-confirmed" ? (
            <div className="auth-content otp-content">
              <div className="screen-icon"><Icon name="mail" size={25} /></div>
              <h2>Email verification</h2>
              <Feedback feedback={feedback} />
              <p className="subheading">After opening Firebase's verification link, sign in to confirm your account and continue.</p>
              <button className="primary-button" type="button" onClick={() => changeScreen("login")}>Go to Login <Icon name="arrow" size={18} /></button>
            </div>
          ) : (
            <div className="auth-content">
              <div className="welcome-icon"><Icon name={screen === "login" ? "shield" : "users"} size={24} /></div>
              <h2>{screen === "login" ? "Welcome back" : "Create your account"}</h2>
              <p className="subheading">{screen === "login" ? "Sign in to stay one step ahead." : "A safer digital life starts with ScamSense."}</p>
              {!firebaseConfigured && <Feedback feedback={{ type: "info", text: "Firebase is not configured yet. Add the public Web App settings to ui/.env to enable account access." }} />}
              <form onSubmit={submitCredentials} noValidate>
                <TextField id="email" label="Email address" type="email" value={email}
                  onChange={(event) => { setEmail(event.target.value); setFieldErrors((current) => ({ ...current, email: "" })); }}
                  placeholder="you@example.com" autoComplete="email" error={fieldErrors.email} />
                <PasswordField id="password" label="Password" value={password}
                  onChange={(event) => { setPassword(event.target.value); setFieldErrors((current) => ({ ...current, password: "" })); }}
                  placeholder={screen === "register" ? "At least 6 characters" : "Enter your password"}
                  autoComplete={screen === "login" ? "current-password" : "new-password"} error={fieldErrors.password} />
                {screen === "register" && <>
                  <p className="password-hint">Use at least 6 characters. Firebase enforces the project password policy.</p>
                  <PasswordField id="confirmPassword" label="Confirm password" value={confirmPassword}
                    onChange={(event) => { setConfirmPassword(event.target.value); setFieldErrors((current) => ({ ...current, confirmPassword: "" })); }}
                    placeholder="Re-enter your password" autoComplete="new-password" error={fieldErrors.confirmPassword} />
                </>}
                {screen === "login" && <div className="forgot-row"><button type="button" className="text-button" onClick={handleForgotPassword} disabled={loading}>Forgot password?</button></div>}
                <Feedback feedback={feedback} />
                {existingAccount && <button className="switch-login-button" type="button" onClick={() => changeScreen("login")}>Go to Login <Icon name="arrow" size={16} /></button>}
                <button className="primary-button" type="submit" disabled={loading || !firebaseConfigured}>
                  {loading ? <><span className="spinner" /> {screen === "login" ? "Signing in…" : "Creating account…"}</> : <>{screen === "login" ? "Continue with Email" : "Create Account"} <Icon name="arrow" size={18} /></>}
                </button>
              </form>
              <div className="switch-auth"><span>{screen === "login" ? "Don't have an account?" : "Already have an account?"}</span>
                <button type="button" className="text-button" onClick={() => changeScreen(screen === "login" ? "register" : "login")} disabled={loading}>{screen === "login" ? "Create account" : "Login"}</button>
              </div>
              <p className="privacy-note"><Icon name="lock" size={14} /> Your information is protected by Firebase Authentication.</p>
            </div>
          )}
        </div>
        <p className="side-note">Protected by ScamSense <span>·</span> A more confident way to be online</p>
      </section>
    </main>
  );
}

export default App;
