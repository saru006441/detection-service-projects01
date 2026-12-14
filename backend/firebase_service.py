import os
import hashlib
from datetime import datetime

from google.api_core.exceptions import AlreadyExists


class FirebaseUnavailable(Exception):
    """Firebase credentials or services are not configured or available."""


class InvalidFirebaseToken(Exception):
    """The supplied Firebase ID token is invalid or revoked."""


def _admin_app():
    try:
        import firebase_admin
        from firebase_admin import credentials
    except ImportError as error:
        raise FirebaseUnavailable(
            "Firebase Admin SDK is not installed. Install the project requirements."
        ) from error

    try:
        return firebase_admin.get_app()
    except ValueError:
        project_id = os.getenv("FIREBASE_PROJECT_ID") or os.getenv("GOOGLE_CLOUD_PROJECT")
        if not project_id:
            raise FirebaseUnavailable("FIREBASE_PROJECT_ID is not configured.")
        try:
            credential = credentials.ApplicationDefault()
            return firebase_admin.initialize_app(
                credential,
                options={"projectId": project_id},
            )
        except Exception as error:
            raise FirebaseUnavailable(
                "Firebase Admin could not initialize with the configured credentials."
            ) from error


def verify_id_token(id_token):
    try:
        from firebase_admin import auth

        return auth.verify_id_token(id_token, app=_admin_app(), check_revoked=True)
    except FirebaseUnavailable:
        raise
    except Exception as error:
        raise InvalidFirebaseToken from error


def _firestore_client():
    try:
        from firebase_admin import firestore

        return firestore.client(app=_admin_app()), firestore
    except FirebaseUnavailable:
        raise
    except Exception as error:
        raise FirebaseUnavailable("Firestore is unavailable.") from error


def create_report(
    user_id,
    message,
    category,
    description,
    conversation_id=None,
    analysis_id=None,
    model_confidence_percent=None,
    **details,
):
    client, firestore = _firestore_client()
    report = {
        "userId": user_id,
        "message": message,
        "reportedCategory": category,
        "description": description,
        "status": "new",
        "reportStatus": "Submitted",
        "createdAt": firestore.SERVER_TIMESTAMP,
        "updatedAt": firestore.SERVER_TIMESTAMP,
        "statusHistory": [{"status": "Submitted"}],
    }
    report.update(details)
    if conversation_id and analysis_id:
        report.update(
            {
                "conversationId": conversation_id,
                "analysisId": analysis_id,
                "modelConfidencePercent": model_confidence_percent,
            }
        )
        stable_id = hashlib.sha256(
            f"{user_id}:{analysis_id}".encode("utf-8")
        ).hexdigest()
        document = client.collection("scam_reports").document(stable_id)
        try:
            document.create(report)
            return {"reportId": document.id, "status": "new", "duplicate": False}
        except AlreadyExists:
            existing = document.get()
            return {
                "reportId": document.id,
                "status": existing.get("status") or "new",
                "duplicate": True,
            }

    collection = client.collection("scam_reports")
    client_request_id = details.get("clientRequestId")
    if isinstance(client_request_id, str) and client_request_id:
        stable_id = hashlib.sha256(
            f"{user_id}:{client_request_id}".encode("utf-8")
        ).hexdigest()
        document = collection.document(stable_id)
        try:
            document.create(report)
            return {"reportId": document.id, "status": "new", "duplicate": False}
        except AlreadyExists:
            existing = document.get()
            return {
                "reportId": document.id,
                "status": existing.get("status") or "new",
                "duplicate": True,
            }

    _, document = collection.add(report)
    return {"reportId": document.id, "status": "new"}


def _report_status(report):
    status = report.get("reportStatus") or report.get("status") or "Submitted"
    return "Submitted" if status == "new" else status


def list_user_reports(user_id, limit=100):
    client, _ = _firestore_client()
    query = client.collection("scam_reports").where("userId", "==", user_id)
    reports = []
    for document in query.stream():
        report = document.to_dict()
        created_at = report.get("createdAt")
        if isinstance(created_at, datetime):
            report["createdAt"] = created_at.isoformat()
        updated_at = report.get("updatedAt")
        if isinstance(updated_at, datetime):
            report["updatedAt"] = updated_at.isoformat()
        status_history = report.get("statusHistory", [])
        if isinstance(status_history, list):
            for item in status_history:
                if isinstance(item, dict) and isinstance(item.get("timestamp"), datetime):
                    item["timestamp"] = item["timestamp"].isoformat()
        reports.append(
            {
                "reportId": document.id,
                "message": report.get("message", ""),
                "reportedCategory": report.get("reportedCategory"),
                "description": report.get("description", ""),
                "status": _report_status(report),
                "createdAt": report.get("createdAt"),
                "updatedAt": report.get("updatedAt"),
                "incidentTitle": report.get("incidentTitle", ""),
                "scamCategory": report.get("scamCategory") or report.get("reportedCategory"),
                "financialLossStatus": report.get("financialLossStatus", ""),
                "amountLost": report.get("amountLost"),
                "incidentDate": report.get("incidentDate"),
                "communicationPlatform": report.get("communicationPlatform"),
                "evidenceFiles": report.get("evidenceFiles", []),
                "statusHistory": report.get("statusHistory", []),
                "detectedCategory": report.get("detectedCategory"),
                "modelConfidencePercent": report.get("modelConfidencePercent"),
            }
        )
    reports.sort(key=lambda report: report.get("createdAt") or "", reverse=True)
    return reports[:limit]


def get_user_report(user_id, report_id):
    client, _ = _firestore_client()
    document = client.collection("scam_reports").document(report_id).get()
    if not document.exists:
        return None
    report = document.to_dict()
    if report.get("userId") != user_id:
        return None
    created_at = report.get("createdAt")
    if isinstance(created_at, datetime):
        report["createdAt"] = created_at.isoformat()
    updated_at = report.get("updatedAt")
    if isinstance(updated_at, datetime):
        report["updatedAt"] = updated_at.isoformat()
    status_history = report.get("statusHistory", [])
    if isinstance(status_history, list):
        for item in status_history:
            if isinstance(item, dict) and isinstance(item.get("timestamp"), datetime):
                item["timestamp"] = item["timestamp"].isoformat()
    report["reportId"] = document.id
    report["status"] = _report_status(report)
    return report


def update_report_evidence(user_id, report_id, evidence_files):
    client, firestore = _firestore_client()
    document = client.collection("scam_reports").document(report_id)
    snapshot = document.get()
    if not snapshot.exists:
        return None
    report = snapshot.to_dict()
    if report.get("userId") != user_id:
        return None
    document.update({
        "evidenceFiles": evidence_files,
        "updatedAt": firestore.SERVER_TIMESTAMP,
    })
    return get_user_report(user_id, report_id)
