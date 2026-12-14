import os
import re
import sys
import traceback
from functools import wraps
from pathlib import Path

from flask import Flask, current_app, g, jsonify, request
from flask_cors import CORS
from dotenv import load_dotenv
from werkzeug.middleware.proxy_fix import ProxyFix

PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_ROOT / ".env")

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend import (
    ai_service,
    awareness,
    chat_service,
    course_service,
    detection_service,
    firebase_service,
)

REPORT_CATEGORIES = {
    "bank_phishing",
    "fake_customer_care_scam",
    "financial_fraud",
    "government_impersonation",
    "legit",
    "romance_parcel_sextortion",
    "screen_sharing_scam",
    "other",
}
REPORT_CATEGORY_ALIASES = {
    "Financial Fraud / UPI Scam": "financial_fraud",
    "Bank Phishing / KYC Scam": "bank_phishing",
    "Government Impersonation": "government_impersonation",
    "Fake Customer Care": "fake_customer_care_scam",
    "Screen-Sharing / Remote Access Scam": "screen_sharing_scam",
    "Romance Scam": "romance_parcel_sextortion",
    "Parcel / Delivery Scam": "romance_parcel_sextortion",
    "Sextortion": "romance_parcel_sextortion",
    "Other": "other",
}
MAX_MESSAGE_LENGTH = 10_000
MAX_DESCRIPTION_LENGTH = 2_000
DEFAULT_ALLOWED_ORIGINS = [
    "http://127.0.0.1:5173",
    "http://localhost:5173",
    "http://127.0.0.1:5174",
    "http://localhost:5174",
    "http://127.0.0.1:5175",
    "http://localhost:5175",
]


def _error(status, code, message):
    return jsonify({"code": code, "message": message}), status


def _json_body():
    body = request.get_json(silent=True)
    return body if isinstance(body, dict) else {}


def _sanitize_diagnostic_text(value):
    text = str(value)
    text = re.sub(r"\bBearer\s+\S+", "Bearer <redacted>", text, flags=re.IGNORECASE)
    text = re.sub(
        r"\beyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\b",
        "<redacted-token>",
        text,
    )
    text = re.sub(r"\bAIza[0-9A-Za-z_-]{20,}\b", "<redacted-key>", text)
    text = re.sub(
        r"(?i)\b(token|api[_ -]?key|password|secret|credential|otp|pin)\b"
        r"([\"']?\s*[:=]\s*[\"']?)[^\s,;\"']+",
        r"\1\2<redacted>",
        text,
    )
    text = re.sub(r"\busers/[^/\s?#,]+", "users/<redacted>", text)
    text = re.sub(
        r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b",
        "<redacted-email>",
        text,
    )
    return text[:4000]


def _log_course_quiz_failure(stage, error):
    details = _sanitize_diagnostic_text(error)
    trace = _sanitize_diagnostic_text("".join(traceback.format_exception(error)))
    current_app.logger.error(
        "Course quiz submission failed at stage=%s exception=%s details=%s\n%s",
        stage,
        type(error).__name__,
        details,
        trace,
    )


def _report_failure_reason(error):
    code = getattr(error, "code", None)
    reason = getattr(code, "name", None) or (str(code) if code is not None else type(error).__name__)
    return re.sub(r"[^A-Za-z0-9_.-]", "_", reason)[:80]


def _log_report_failure(stage, error):
    current_app.logger.error(
        "Report %s failed (exception=%s reason=%s).",
        stage,
        type(error).__name__,
        _report_failure_reason(error),
    )


def _verified_user(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        is_course_quiz_submission = (
            request.method == "POST"
            and "/api/awareness/course/modules/" in request.path
            and "/quiz/attempts/" in request.path
            and request.path.endswith("/submit")
        )
        authorization = request.headers.get("Authorization", "")
        scheme, separator, token = authorization.partition(" ")
        if not separator or scheme.lower() != "bearer" or not token.strip():
            if is_course_quiz_submission:
                current_app.logger.warning(
                    "Course quiz submission authentication failed: missing bearer token."
                )
            return _error(401, "AUTHENTICATION_REQUIRED", "Sign in to continue.")

        verifier = current_app.config.get("FIREBASE_TOKEN_VERIFIER")
        try:
            claims = (
                verifier(token.strip())
                if verifier
                else firebase_service.verify_id_token(token.strip())
            )
        except firebase_service.FirebaseUnavailable:
            if is_course_quiz_submission:
                current_app.logger.warning(
                    "Course quiz submission authentication failed: Firebase unavailable."
                )
            return _error(
                503,
                "FIREBASE_UNAVAILABLE",
                "Authentication is temporarily unavailable. Check backend Firebase configuration.",
            )
        except firebase_service.InvalidFirebaseToken as error:
            cause = error.__cause__
            current_app.logger.warning(
                "Firebase ID token rejected (%s).",
                type(cause).__name__ if cause is not None else "unknown cause",
            )
            if is_course_quiz_submission:
                current_app.logger.warning(
                    "Course quiz submission authentication failed: invalid token."
                )
            return _error(401, "INVALID_TOKEN", "Your sign-in has expired. Please sign in again.")
        except Exception:
            current_app.logger.error("Firebase token verification failed.")
            if is_course_quiz_submission:
                current_app.logger.warning(
                    "Course quiz submission authentication failed: verifier error."
                )
            return _error(401, "INVALID_TOKEN", "Your sign-in has expired. Please sign in again.")

        if not isinstance(claims, dict) or not claims.get("uid"):
            if is_course_quiz_submission:
                current_app.logger.warning(
                    "Course quiz submission authentication failed: missing UID claim."
                )
            return _error(401, "INVALID_TOKEN", "Your sign-in has expired. Please sign in again.")
        if claims.get("email_verified") is not True:
            if is_course_quiz_submission:
                current_app.logger.warning(
                    "Course quiz submission authentication failed: email is not verified."
                )
            return _error(
                403,
                "EMAIL_NOT_VERIFIED",
                "Verify your email address before using this feature.",
            )
        if is_course_quiz_submission:
            current_app.logger.warning(
                "Course quiz submission authentication verified."
            )
        g.firebase_user = claims
        return view(*args, **kwargs)

    return wrapped


def create_app(test_config=None):
    app = Flask(__name__)
    app.config.from_mapping(
        ALLOWED_ORIGINS=[
            item.strip()
            for item in os.getenv(
                "AUTH_ALLOWED_ORIGINS",
                ",".join(DEFAULT_ALLOWED_ORIGINS),
            ).split(",")
            if item.strip()
        ],
        MODEL_PATH=str(PROJECT_ROOT / "models" / "scam_classifier.pkl"),
        AUTH_ENV=os.getenv("AUTH_ENV", "development").lower(),
        TRUST_PROXY=os.getenv("AUTH_TRUST_PROXY", "").lower() in {"1", "true", "yes", "on"},
        MAX_CONTENT_LENGTH=64 * 1024,
    )
    if test_config:
        app.config.update(test_config)
    if app.config["AUTH_ENV"] == "production" and app.config["TRUST_PROXY"]:
        app.wsgi_app = ProxyFix(app.wsgi_app, x_proto=1)

    CORS(
        app,
        resources={
            r"/api/*": {
                "origins": app.config["ALLOWED_ORIGINS"],
                "allow_headers": ["Authorization", "Content-Type"],
                "methods": ["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
            }
        },
        supports_credentials=False,
        max_age=600,
    )

    @app.get("/api/health")
    def health():
        return jsonify({"status": "ok"})

    @app.before_request
    def require_https_in_production():
        if (
            app.config["AUTH_ENV"] == "production"
            and request.path.startswith("/api/")
            and not request.is_secure
        ):
            return _error(400, "HTTPS_REQUIRED", "API requests require HTTPS.")
        return None

    @app.post("/api/auth/session")
    @_verified_user
    def validate_session():
        return jsonify(
            {
                "uid": g.firebase_user["uid"],
                "email": g.firebase_user.get("email"),
                "emailVerified": True,
            }
        )

    @app.get("/api/auth/me")
    @_verified_user
    def current_session():
        return jsonify(
            {
                "uid": g.firebase_user["uid"],
                "email": g.firebase_user.get("email"),
                "emailVerified": True,
            }
        )

    @app.post("/api/detect")
    @_verified_user
    def detect():
        message = _json_body().get("message")
        if not isinstance(message, str) or not message.strip():
            return _error(400, "INVALID_MESSAGE", "Enter a message to analyze.")
        if len(message) > MAX_MESSAGE_LENGTH:
            return _error(
                413,
                "MESSAGE_TOO_LONG",
                f"Messages must be {MAX_MESSAGE_LENGTH} characters or fewer.",
            )
        try:
            prediction = detection_service.predict_message(message)
        except FileNotFoundError:
            current_app.logger.error("Scam detection model file is missing.")
            return _error(503, "MODEL_UNAVAILABLE", "Scam analysis is temporarily unavailable.")
        except Exception:
            current_app.logger.error("Scam detection inference failed.")
            return _error(503, "MODEL_ERROR", "Scam analysis failed. Please try again later.")
        return jsonify(prediction)

    @app.post("/api/reports")
    @_verified_user
    def create_report():
        data = _json_body()
        message = data.get("message") or data.get("suspiciousItem")
        description = data.get("description", "")
        category = data.get("category") or data.get("scamCategory")
        conversation_id = data.get("conversationId")
        analysis_id = data.get("analysisId")
        if isinstance(category, str) and category in REPORT_CATEGORY_ALIASES:
            category = REPORT_CATEGORY_ALIASES[category]
        if not isinstance(message, str) or not message.strip():
            return _error(400, "INVALID_MESSAGE", "A suspicious message is required.")
        if len(message) > MAX_MESSAGE_LENGTH:
            return _error(
                413,
                "MESSAGE_TOO_LONG",
                f"Messages must be {MAX_MESSAGE_LENGTH} characters or fewer.",
            )
        if not isinstance(description, str) or len(description) > MAX_DESCRIPTION_LENGTH:
            return _error(
                400,
                "INVALID_DESCRIPTION",
                f"Description must be {MAX_DESCRIPTION_LENGTH} characters or fewer.",
            )
        if category is not None and (
            not isinstance(category, str) or category not in REPORT_CATEGORIES
        ):
            return _error(400, "INVALID_CATEGORY", "Choose a supported report category.")
        if (conversation_id is None) != (analysis_id is None):
            return _error(
                400,
                "INVALID_ANALYSIS_LINK",
                "Conversation and analysis identifiers must be provided together.",
            )

        consent = data.get("consent")
        if consent is not None and consent is not True:
            return _error(400, "CONSENT_REQUIRED", "You must confirm that the report information is accurate.")

        reporter_name = data.get("reporterName")
        reporter_email = data.get("reporterEmail")
        if reporter_name is not None and (
            not isinstance(reporter_name, str) or len(reporter_name.strip()) > 120
        ):
            return _error(400, "INVALID_REPORTER_NAME", "Enter a valid reporter name.")
        if reporter_email is not None and (
            not isinstance(reporter_email, str)
            or not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", reporter_email.strip())
            or len(reporter_email) > 254
        ):
            return _error(400, "INVALID_REPORTER_EMAIL", "Enter a valid email address.")
        if not reporter_name:
            reporter_name = g.firebase_user.get("name")
        if not reporter_email:
            reporter_email = g.firebase_user.get("email")

        amount_lost = data.get("amountLost")
        financial_status = data.get("financialLossStatus")
        if financial_status == "Yes, money was lost" and amount_lost is not None:
            try:
                amount_lost = float(amount_lost)
            except (TypeError, ValueError):
                return _error(400, "INVALID_AMOUNT_LOST", "Enter a valid amount lost.")
            if amount_lost < 0:
                return _error(400, "INVALID_AMOUNT_LOST", "Amount lost cannot be negative.")

        details = {
            "reporterName": reporter_name or "",
            "reporterEmail": reporter_email or "",
            "reporterMobile": data.get("reporterMobile") or data.get("mobileNumber") or "",
            "state": data.get("state") or "",
            "city": data.get("city") or "",
            "incidentTitle": data.get("incidentTitle") or "",
            "suspiciousItem": data.get("suspiciousItem") or data.get("suspiciousMessage") or "",
            "incidentDate": data.get("incidentDate") or "",
            "communicationPlatform": data.get("communicationPlatform") or data.get("platform") or "",
            "financialLossStatus": financial_status or "",
            "amountLost": amount_lost,
            "transactionId": data.get("transactionId") or "",
            "bankPaymentApp": data.get("bankPaymentApp") or "",
            "additionalInformation": data.get("additionalInformation") or data.get("additionalInfo") or "",
            "evidenceFiles": data.get("evidenceFiles") if isinstance(data.get("evidenceFiles"), list) else [],
            "detectedCategory": data.get("detectedCategory"),
            "detectionResult": data.get("detectionResult"),
            "clientRequestId": data.get("clientRequestId"),
        }
        details = {key: value for key, value in details.items() if value not in (None, "")}
        for key in ("reporterName", "reporterEmail", "reporterMobile", "state", "city",
                    "incidentTitle", "suspiciousItem", "incidentDate", "communicationPlatform",
                    "transactionId", "bankPaymentApp", "additionalInformation", "clientRequestId"):
            if key in details:
                if not isinstance(details[key], str):
                    return _error(400, "INVALID_REPORT_FIELD", f"{key} must be text.")
                details[key] = details[key].strip()[:5000]
        extended_keys = {
            "reporterName", "reporterEmail", "reporterMobile", "state", "city",
            "incidentTitle", "incidentDescription", "suspiciousItem", "suspiciousMessage",
            "incidentDate", "communicationPlatform", "platform", "financialLossStatus",
            "amountLost", "transactionId", "bankPaymentApp", "additionalInformation",
            "additionalInfo", "evidenceFiles", "detectedCategory", "detectionResult",
            "clientRequestId",
        }
        if not any(key in data for key in extended_keys):
            details = {}

        try:
            if conversation_id is not None:
                if (
                    not chat_service.valid_conversation_id(conversation_id)
                    or not chat_service.valid_analysis_id(analysis_id)
                ):
                    return _error(400, "INVALID_ANALYSIS_LINK", "The analysis reference is invalid.")
                result = chat_service.report_link_for_analysis(
                    g.firebase_user["uid"],
                    conversation_id,
                    analysis_id,
                    message.strip(),
                    description.strip(),
                )
                return jsonify(result), 200 if result.get("duplicate") else 201
            if details:
                result = firebase_service.create_report(
                    g.firebase_user["uid"],
                    message.strip(),
                    category,
                    description.strip(),
                    **details,
                )
            else:
                result = firebase_service.create_report(
                    g.firebase_user["uid"], message.strip(), category, description.strip()
                )
        except chat_service.InvalidChatRequest as error:
            return _error(400, "INVALID_ANALYSIS_MESSAGE", str(error))
        except chat_service.ConversationNotFound:
            return _error(404, "ANALYSIS_NOT_FOUND", "This analysis could not be found.")
        except firebase_service.FirebaseUnavailable as error:
            _log_report_failure("persistence", error)
            return _error(
                503,
                "FIRESTORE_UNAVAILABLE",
                "Report storage is temporarily unavailable.",
            )
        except Exception as error:
            _log_report_failure("persistence", error)
            return _error(
                503,
                "REPORT_SAVE_FAILED",
                f"The report could not be saved (diagnostic: {_report_failure_reason(error)}).",
            )
        return jsonify(result), 200 if result.get("duplicate") else 201

    @app.get("/api/reports/mine")
    @_verified_user
    def get_my_reports():
        try:
            reports = firebase_service.list_user_reports(g.firebase_user["uid"])
        except firebase_service.FirebaseUnavailable as error:
            _log_report_failure("history retrieval", error)
            return _error(
                503,
                "FIRESTORE_UNAVAILABLE",
                "Report storage is temporarily unavailable.",
            )
        except Exception as error:
            _log_report_failure("history retrieval", error)
            return _error(
                503,
                "REPORT_FETCH_FAILED",
                f"Your reports could not be loaded (diagnostic: {_report_failure_reason(error)}).",
            )
        return jsonify({"reports": reports})

    @app.get("/api/reports/<report_id>")
    @_verified_user
    def get_report(report_id):
        if not isinstance(report_id, str) or len(report_id) > 150:
            return _error(404, "REPORT_NOT_FOUND", "Report not found.")
        try:
            report = firebase_service.get_user_report(g.firebase_user["uid"], report_id)
        except firebase_service.FirebaseUnavailable as error:
            _log_report_failure("detail retrieval", error)
            return _error(503, "FIRESTORE_UNAVAILABLE", "Report storage is temporarily unavailable.")
        except Exception as error:
            _log_report_failure("detail retrieval", error)
            return _error(
                503,
                "REPORT_FETCH_FAILED",
                f"The report could not be loaded (diagnostic: {_report_failure_reason(error)}).",
            )
        if report is None:
            return _error(404, "REPORT_NOT_FOUND", "Report not found.")
        return jsonify({"report": report, "statusHistory": report.get("statusHistory", [])})

    @app.patch("/api/reports/<report_id>/evidence")
    @_verified_user
    def update_report_evidence(report_id):
        data = _json_body()
        evidence_files = data.get("evidenceFiles")
        if not isinstance(evidence_files, list) or len(evidence_files) > 10:
            return _error(400, "INVALID_EVIDENCE", "Evidence must be a list of at most 10 files.")
        sanitized = []
        for item in evidence_files:
            if not isinstance(item, dict):
                return _error(400, "INVALID_EVIDENCE", "Each evidence item is invalid.")
            name = str(item.get("name", "")).strip()[:255]
            storage_path = str(item.get("storagePath", "")).strip()[:500]
            content_type = str(item.get("contentType", "")).strip()[:100]
            size = item.get("size")
            if not name or not storage_path or not storage_path.startswith(
                f"scam_reports/{g.firebase_user['uid']}/{report_id}/"
            ):
                return _error(400, "INVALID_EVIDENCE", "Evidence must belong to this report and user.")
            if not isinstance(size, int) or size < 0 or size > 10 * 1024 * 1024:
                return _error(400, "INVALID_EVIDENCE", "Evidence files must be 10 MB or smaller.")
            sanitized.append({"name": name, "storagePath": storage_path, "contentType": content_type, "size": size})
        try:
            report = firebase_service.update_report_evidence(
                g.firebase_user["uid"], report_id, sanitized
            )
        except firebase_service.FirebaseUnavailable as error:
            _log_report_failure("evidence update", error)
            return _error(503, "FIRESTORE_UNAVAILABLE", "Report storage is temporarily unavailable.")
        except Exception as error:
            _log_report_failure("evidence update", error)
            return _error(
                503,
                "REPORT_UPDATE_FAILED",
                f"Evidence references could not be saved (diagnostic: {_report_failure_reason(error)}).",
            )
        if report is None:
            return _error(404, "REPORT_NOT_FOUND", "Report not found.")
        return jsonify({"report": report})

    @app.post("/api/chat/conversations")
    @_verified_user
    def create_chat_conversation():
        data = _json_body()
        title = data.get("title", "New conversation")
        if not isinstance(title, str) or len(title) > chat_service.MAX_CONVERSATION_TITLE_LENGTH:
            return _error(400, "INVALID_TITLE", "Conversation titles must be 80 characters or fewer.")
        try:
            result = chat_service.create_conversation(g.firebase_user["uid"], title)
        except firebase_service.FirebaseUnavailable:
            return _error(503, "FIRESTORE_UNAVAILABLE", "Chat history is temporarily unavailable.")
        except Exception:
            current_app.logger.error("Chat conversation creation failed.")
            return _error(503, "CHAT_STORAGE_FAILED", "A conversation could not be created.")
        return jsonify(result), 201

    @app.get("/api/chat/conversations")
    @_verified_user
    def get_chat_conversations():
        try:
            result = chat_service.list_conversations(g.firebase_user["uid"])
        except firebase_service.FirebaseUnavailable:
            return _error(503, "FIRESTORE_UNAVAILABLE", "Chat history is temporarily unavailable.")
        except Exception as error:
            current_app.logger.error(
                "Chat conversation listing failed (%s).", type(error).__name__
            )
            return _error(503, "CHAT_STORAGE_FAILED", "Chat history could not be loaded.")
        return jsonify({"conversations": result})

    @app.get("/api/chat/conversations/<conversation_id>/messages")
    @_verified_user
    def get_chat_messages(conversation_id):
        if not chat_service.valid_conversation_id(conversation_id):
            return _error(400, "INVALID_CONVERSATION_ID", "The conversation identifier is invalid.")
        page_token = request.args.get("pageToken")
        try:
            result = chat_service.get_messages(
                g.firebase_user["uid"],
                conversation_id,
                page_token=page_token,
            )
        except chat_service.ConversationNotFound:
            return _error(404, "CONVERSATION_NOT_FOUND", "This conversation is not available.")
        except chat_service.InvalidChatRequest as error:
            return _error(400, "INVALID_PAGE_TOKEN", str(error))
        except firebase_service.FirebaseUnavailable:
            return _error(503, "FIRESTORE_UNAVAILABLE", "Chat history is temporarily unavailable.")
        except Exception as error:
            current_app.logger.error(
                "Chat message retrieval failed (%s).", type(error).__name__
            )
            return _error(503, "CHAT_STORAGE_FAILED", "Messages could not be loaded.")
        return jsonify(result)

    @app.patch("/api/chat/conversations/<conversation_id>")
    @_verified_user
    def update_chat_conversation(conversation_id):
        data = _json_body()
        title = data.get("title")
        if not chat_service.valid_conversation_id(conversation_id):
            return _error(400, "INVALID_CONVERSATION_ID", "The conversation identifier is invalid.")
        if not isinstance(title, str) or not title.strip() or len(title) > chat_service.MAX_CONVERSATION_TITLE_LENGTH:
            return _error(400, "INVALID_TITLE", "Enter a title of 1 to 80 characters.")
        try:
            result = chat_service.rename_conversation(
                g.firebase_user["uid"], conversation_id, title
            )
        except chat_service.ConversationNotFound:
            return _error(404, "CONVERSATION_NOT_FOUND", "This conversation is not available.")
        except firebase_service.FirebaseUnavailable:
            return _error(503, "FIRESTORE_UNAVAILABLE", "Chat history is temporarily unavailable.")
        except Exception:
            current_app.logger.error("Chat conversation rename failed.")
            return _error(503, "CHAT_STORAGE_FAILED", "The conversation could not be renamed.")
        return jsonify(result)

    @app.delete("/api/chat/conversations/<conversation_id>")
    @_verified_user
    def delete_chat_conversation(conversation_id):
        if not chat_service.valid_conversation_id(conversation_id):
            return _error(400, "INVALID_CONVERSATION_ID", "The conversation identifier is invalid.")
        try:
            chat_service.delete_conversation(g.firebase_user["uid"], conversation_id)
        except chat_service.ConversationNotFound:
            return _error(404, "CONVERSATION_NOT_FOUND", "This conversation is not available.")
        except firebase_service.FirebaseUnavailable:
            return _error(503, "FIRESTORE_UNAVAILABLE", "Chat history is temporarily unavailable.")
        except Exception:
            current_app.logger.error("Chat conversation deletion failed.")
            return _error(503, "CHAT_STORAGE_FAILED", "The conversation could not be deleted.")
        return jsonify({"deleted": True})

    @app.post("/api/chat/conversations/<conversation_id>/messages")
    @_verified_user
    def send_chat_message(conversation_id):
        if not chat_service.valid_conversation_id(conversation_id):
            return _error(400, "INVALID_CONVERSATION_ID", "The conversation identifier is invalid.")
        data = _json_body()
        message = data.get("message")
        mode = data.get("mode")
        client_request_id = data.get("clientRequestId")
        if not isinstance(client_request_id, str):
            return _error(400, "INVALID_REQUEST_ID", "A unique client request identifier is required.")
        if not isinstance(message, str) or not message.strip():
            return _error(400, "INVALID_MESSAGE", "Enter a message before sending.")
        if len(message) > chat_service.MAX_CHAT_MESSAGE_LENGTH:
            return _error(413, "MESSAGE_TOO_LONG", "Messages must be 10,000 characters or fewer.")
        try:
            result = chat_service.process_message(
                g.firebase_user["uid"],
                conversation_id,
                client_request_id,
                message,
                mode,
            )
        except chat_service.ConversationNotFound:
            return _error(404, "CONVERSATION_NOT_FOUND", "This conversation is not available.")
        except chat_service.InvalidChatRequest as error:
            return _error(400, "INVALID_CHAT_REQUEST", str(error))
        except FileNotFoundError:
            return _error(503, "MODEL_UNAVAILABLE", "Scam analysis is temporarily unavailable.")
        except ai_service.AIQuotaExceeded:
            return _error(429, "AI_QUOTA_EXCEEDED", "The AI service quota is currently exhausted.")
        except ai_service.AIUnavailable:
            return _error(503, "AI_UNAVAILABLE", "ScamSense AI is temporarily unavailable. Try again.")
        except firebase_service.FirebaseUnavailable:
            return _error(503, "FIRESTORE_UNAVAILABLE", "Chat history is temporarily unavailable.")
        except Exception as error:
            current_app.logger.error(
                "Chat request processing failed (%s).",
                type(error).__name__,
            )
            return _error(503, "CHAT_PROCESSING_FAILED", "Your message could not be processed. Retry it.")
        return jsonify(result)

    @app.get("/api/awareness")
    def get_awareness():
        return jsonify({"items": awareness.AWARENESS_CONTENT})

    @app.get("/api/awareness/course")
    def get_awareness_course():
        return jsonify(course_service.get_course())

    @app.get("/api/awareness/course/progress")
    @_verified_user
    def get_awareness_course_progress():
        try:
            return jsonify(course_service.get_progress(g.firebase_user["uid"]))
        except firebase_service.FirebaseUnavailable:
            return _error(503, "FIRESTORE_UNAVAILABLE", "Course progress is temporarily unavailable.")
        except Exception as error:
            current_app.logger.error(
                "Course progress retrieval failed (%s).", type(error).__name__
            )
            return _error(503, "COURSE_PROGRESS_FAILED", "Course progress could not be loaded.")

    @app.get("/api/awareness/course/quiz-history")
    @_verified_user
    def get_awareness_quiz_history():
        try:
            return jsonify(
                course_service.get_quiz_history(g.firebase_user["uid"])
            )
        except firebase_service.FirebaseUnavailable:
            return _error(503, "FIRESTORE_UNAVAILABLE", "Quiz history is temporarily unavailable.")
        except Exception as error:
            current_app.logger.error(
                "Course quiz history retrieval failed (%s).",
                type(error).__name__,
            )
            return _error(503, "COURSE_QUIZ_HISTORY_FAILED", "Quiz history could not be loaded.")

    @app.get("/api/awareness/course/modules/<module_id>")
    @_verified_user
    def get_awareness_course_module(module_id):
        try:
            return jsonify(course_service.get_module(g.firebase_user["uid"], module_id))
        except course_service.InvalidCourseRequest as error:
            return _error(404, "COURSE_MODULE_NOT_FOUND", str(error))
        except course_service.CourseModuleLocked as error:
            return _error(403, "COURSE_MODULE_LOCKED", str(error))
        except firebase_service.FirebaseUnavailable:
            return _error(503, "FIRESTORE_UNAVAILABLE", "Course progress is temporarily unavailable.")
        except Exception as error:
            current_app.logger.error(
                "Course module retrieval failed (%s).", type(error).__name__
            )
            return _error(503, "COURSE_MODULE_FAILED", "Course material could not be loaded.")

    @app.post("/api/awareness/course/modules/<module_id>/lessons/<lesson_id>/complete")
    @_verified_user
    def complete_awareness_course_lesson(module_id, lesson_id):
        try:
            return jsonify(
                course_service.complete_lesson(
                    g.firebase_user["uid"], module_id, lesson_id
                )
            )
        except course_service.InvalidCourseRequest as error:
            return _error(400, "INVALID_COURSE_REQUEST", str(error))
        except course_service.CourseModuleLocked as error:
            return _error(403, "COURSE_MODULE_LOCKED", str(error))
        except firebase_service.FirebaseUnavailable:
            return _error(503, "FIRESTORE_UNAVAILABLE", "Course progress is temporarily unavailable.")
        except Exception as error:
            current_app.logger.error(
                "Course lesson completion failed (%s).", type(error).__name__
            )
            return _error(503, "COURSE_PROGRESS_FAILED", "Lesson progress could not be saved.")

    @app.post("/api/awareness/course/modules/<module_id>/complete")
    @_verified_user
    def complete_awareness_course_learning(module_id):
        try:
            return jsonify(
                course_service.complete_learning(g.firebase_user["uid"], module_id)
            )
        except course_service.InvalidCourseRequest as error:
            return _error(400, "INVALID_COURSE_REQUEST", str(error))
        except course_service.CourseModuleLocked as error:
            return _error(403, "COURSE_MODULE_LOCKED", str(error))
        except firebase_service.FirebaseUnavailable:
            return _error(503, "FIRESTORE_UNAVAILABLE", "Course progress is temporarily unavailable.")
        except Exception as error:
            current_app.logger.error(
                "Course learning completion failed (%s).", type(error).__name__
            )
            return _error(503, "COURSE_PROGRESS_FAILED", "Module completion could not be saved.")

    @app.post("/api/awareness/course/modules/<module_id>/quiz/attempts")
    @_verified_user
    def start_awareness_course_quiz(module_id):
        try:
            return jsonify(
                course_service.start_quiz(g.firebase_user["uid"], module_id)
            ), 201
        except course_service.InvalidCourseRequest as error:
            return _error(400, "INVALID_COURSE_REQUEST", str(error))
        except course_service.CourseModuleLocked as error:
            return _error(403, "COURSE_MODULE_LOCKED", str(error))
        except firebase_service.FirebaseUnavailable:
            return _error(503, "FIRESTORE_UNAVAILABLE", "Course progress is temporarily unavailable.")
        except Exception as error:
            current_app.logger.error(
                "Course quiz creation failed (%s).", type(error).__name__
            )
            return _error(503, "COURSE_QUIZ_FAILED", "The quiz could not be started.")

    @app.post(
        "/api/awareness/course/modules/<module_id>/quiz/attempts/<attempt_id>/submit"
    )
    @_verified_user
    def submit_awareness_course_quiz(module_id, attempt_id):
        answers = _json_body().get("answers")
        diagnostic = {"stage": "endpoint_entry"}

        def log_stage(stage):
            diagnostic["stage"] = stage
            current_app.logger.warning(
                "Course quiz submission diagnostic stage=%s.", stage
            )

        answer_count = len(answers) if isinstance(answers, dict) else 0
        current_app.logger.warning(
            "Course quiz submission endpoint reached; answer_count=%d.",
            answer_count,
        )
        try:
            log_stage("score_calculation")
            return jsonify(
                course_service.submit_quiz(
                    g.firebase_user["uid"],
                    module_id,
                    attempt_id,
                    answers,
                    diagnostic_callback=log_stage,
                )
            )
        except course_service.InvalidCourseRequest as error:
            current_app.logger.warning(
                "Course quiz submission rejected at stage=%s exception=%s.",
                diagnostic["stage"],
                type(error).__name__,
            )
            return _error(400, "INVALID_COURSE_REQUEST", str(error))
        except course_service.CourseAttemptNotFound:
            current_app.logger.warning(
                "Course quiz submission attempt not found at stage=%s.",
                diagnostic["stage"],
            )
            return _error(404, "COURSE_ATTEMPT_NOT_FOUND", "This quiz attempt is not available.")
        except firebase_service.FirebaseUnavailable:
            current_app.logger.warning(
                "Course quiz submission Firestore unavailable at stage=%s.",
                diagnostic["stage"],
            )
            return _error(503, "FIRESTORE_UNAVAILABLE", "Course progress is temporarily unavailable.")
        except Exception as error:
            _log_course_quiz_failure(diagnostic["stage"], error)
            return _error(503, "COURSE_QUIZ_FAILED", "The quiz result could not be saved.")

    return app


app = create_app()


if __name__ == "__main__":
    app.run(
        host=os.getenv("HOST", "127.0.0.1"),
        port=int(os.getenv("PORT", "5000")),
        debug=False,
    )
