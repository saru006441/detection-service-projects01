import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path
from datetime import datetime, timezone
from unittest.mock import patch

from google.api_core.exceptions import AlreadyExists
from google.cloud.firestore_v1 import _helpers
from backend import detection_service, firebase_service
from backend.app import PROJECT_ROOT, create_app


VERIFIED_CLAIMS = {
    "uid": "firebase-user-123",
    "email": "verified@example.com",
    "email_verified": True,
}


def token_verifier(token):
    if token == "invalid":
        raise firebase_service.InvalidFirebaseToken
    if token == "unavailable":
        raise firebase_service.FirebaseUnavailable
    if token == "unverified":
        return {**VERIFIED_CLAIMS, "email_verified": False}
    return VERIFIED_CLAIMS


class BackendApiTests(unittest.TestCase):
    def setUp(self):
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.app = create_app(
            {
                "TESTING": True,
                "ALLOWED_ORIGINS": ["http://127.0.0.1:5173"],
                "MODEL_PATH": str(PROJECT_ROOT / "models" / "scam_classifier.pkl"),
                "FIREBASE_TOKEN_VERIFIER": token_verifier,
            }
        )
        self.client = self.app.test_client()

    def tearDown(self):
        detection_service.clear_model_cache()
        self.temporary_directory.cleanup()

    def _headers(self, token="verified"):
        return {
            "Authorization": f"Bearer {token}",
            "Origin": "http://127.0.0.1:5173",
        }

    def test_health_and_awareness_are_public(self):
        health = self.client.get("/api/health")
        self.assertEqual(health.status_code, 200)
        self.assertEqual(health.json, {"status": "ok"})
        awareness = self.client.get("/api/awareness")
        self.assertEqual(awareness.status_code, 200)
        self.assertGreaterEqual(len(awareness.json["items"]), 3)

    def test_health_and_flask_startup_do_not_require_gemini_configuration(self):
        with patch.dict(
            "os.environ",
            {"GEMINI_API_KEY": "", "GEMINI_MODEL": ""},
            clear=False,
        ):
            app = create_app(
                {
                    "TESTING": True,
                    "ALLOWED_ORIGINS": [],
                    "FIREBASE_TOKEN_VERIFIER": token_verifier,
                }
            )
            response = app.test_client().get("/api/health")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json, {"status": "ok"})

    def test_backend_env_example_includes_local_vite_origins(self):
        lines = (PROJECT_ROOT / ".env.backend.example").read_text(encoding="utf-8").splitlines()
        setting = next(line for line in lines if line.startswith("AUTH_ALLOWED_ORIGINS="))
        origins = setting.partition("=")[2].split(",")
        for origin in (
            "http://localhost:5173",
            "http://127.0.0.1:5173",
            "http://localhost:5174",
            "http://127.0.0.1:5174",
        ):
            with self.subTest(origin=origin):
                self.assertIn(origin, origins)

    def test_local_preflight_allows_firebase_bearer_authorization(self):
        response = self.client.options(
            "/api/auth/session",
            headers={
                "Origin": "http://127.0.0.1:5173",
                "Access-Control-Request-Method": "POST",
                "Access-Control-Request-Headers": "authorization,content-type",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.headers["Access-Control-Allow-Origin"],
            "http://127.0.0.1:5173",
        )
        self.assertIn(
            "authorization",
            response.headers["Access-Control-Allow-Headers"].lower(),
        )
        self.assertIn(
            "post",
            response.headers["Access-Control-Allow-Methods"].lower(),
        )

    def test_auth_session_preflight_allows_localhost_and_loopback_on_both_ports(self):
        origins = [
            "http://127.0.0.1:5173",
            "http://localhost:5173",
            "http://127.0.0.1:5174",
            "http://localhost:5174",
            "http://127.0.0.1:5175",
            "http://localhost:5175",
        ]
        app = create_app(
            {
                "TESTING": True,
                "ALLOWED_ORIGINS": origins,
                "FIREBASE_TOKEN_VERIFIER": token_verifier,
            }
        )
        client = app.test_client()

        for origin in origins:
            with self.subTest(origin=origin):
                preflight = client.options(
                    "/api/auth/session",
                    headers={
                        "Origin": origin,
                        "Access-Control-Request-Method": "POST",
                        "Access-Control-Request-Headers": "authorization,content-type",
                    },
                )
                self.assertEqual(preflight.status_code, 200)
                self.assertEqual(
                    preflight.headers["Access-Control-Allow-Origin"],
                    origin,
                )
                self.assertIn(
                    "authorization",
                    preflight.headers["Access-Control-Allow-Headers"].lower(),
                )
                self.assertIn(
                    "post",
                    preflight.headers["Access-Control-Allow-Methods"].lower(),
                )

        unauthenticated = client.post(
            "/api/auth/session",
            headers={"Origin": "http://localhost:5174"},
            json={},
        )
        self.assertEqual(unauthenticated.status_code, 401)
        self.assertEqual(
            unauthenticated.headers["Access-Control-Allow-Origin"],
            "http://localhost:5174",
        )

    def test_session_requires_verified_firebase_id_token(self):
        missing = self.client.post("/api/auth/session", json={})
        self.assertEqual(missing.status_code, 401)

        invalid = self.client.post(
            "/api/auth/session", headers=self._headers("invalid"), json={}
        )
        self.assertEqual(invalid.status_code, 401)

        unavailable = self.client.post(
            "/api/auth/session", headers=self._headers("unavailable"), json={}
        )
        self.assertEqual(unavailable.status_code, 503)

        unverified = self.client.post(
            "/api/auth/session", headers=self._headers("unverified"), json={}
        )
        self.assertEqual(unverified.status_code, 403)
        self.assertEqual(unverified.json["code"], "EMAIL_NOT_VERIFIED")

        verified = self.client.post(
            "/api/auth/session", headers=self._headers(), json={}
        )
        self.assertEqual(verified.status_code, 200)
        self.assertEqual(verified.json["uid"], VERIFIED_CLAIMS["uid"])
        self.assertTrue(verified.json["emailVerified"])

    def test_detection_requires_verified_user_and_valid_message(self):
        unauthorized = self.client.post("/api/detect", json={"message": "a message"})
        self.assertEqual(unauthorized.status_code, 401)

        empty = self.client.post(
            "/api/detect", headers=self._headers(), json={"message": "   "}
        )
        self.assertEqual(empty.status_code, 400)
        self.assertEqual(empty.json["code"], "INVALID_MESSAGE")

        non_string = self.client.post(
            "/api/detect", headers=self._headers(), json={"message": ["not", "text"]}
        )
        self.assertEqual(non_string.status_code, 400)

        too_long = self.client.post(
            "/api/detect",
            headers=self._headers(),
            json={"message": "x" * 10_001},
        )
        self.assertEqual(too_long.status_code, 413)

        result = self.client.post(
            "/api/detect",
            headers=self._headers(),
            json={"message": "Your bank account is locked, verify it now"},
        )
        self.assertEqual(result.status_code, 200)
        self.assertIn(result.json["category"], {
            "bank_phishing",
            "fake_customer_care_scam",
            "financial_fraud",
            "government_impersonation",
            "legit",
            "romance_parcel_sextortion",
            "screen_sharing_scam",
        })
        self.assertIsInstance(result.json["modelConfidencePercent"], float)
        self.assertIn("not a guarantee", result.json["confidenceNote"])

    def test_detection_reports_missing_model_without_traceback_to_client(self):
        missing_path = str(Path(self.temporary_directory.name) / "missing.pkl")
        app = create_app(
            {
                "TESTING": True,
                "MODEL_PATH": missing_path,
                "ALLOWED_ORIGINS": [],
                "FIREBASE_TOKEN_VERIFIER": token_verifier,
            }
        )
        response = app.test_client().post(
            "/api/detect",
            headers=self._headers(),
            json={"message": "suspicious text"},
        )
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json["code"], "MODEL_UNAVAILABLE")

    def test_reports_use_authenticated_uid_and_validate_client_fields(self):
        with patch("backend.app.firebase_service.create_report") as create_report:
            create_report.return_value = {"reportId": "report-1", "status": "new"}
            response = self.client.post(
                "/api/reports",
                headers=self._headers(),
                json={
                    "message": "Suspicious payment message",
                    "category": "financial_fraud",
                    "description": "It asked for a fee",
                    "userId": "attacker-user",
                    "status": "approved",
                    "createdAt": "client-timestamp",
                },
            )
        self.assertEqual(response.status_code, 201)
        create_report.assert_called_once_with(
            VERIFIED_CLAIMS["uid"],
            "Suspicious payment message",
            "financial_fraud",
            "It asked for a fee",
        )

        invalid = self.client.post(
            "/api/reports",
            headers=self._headers(),
            json={"message": "report", "category": ["forged"]},
        )
        self.assertEqual(invalid.status_code, 400)

        oversized_description = self.client.post(
            "/api/reports",
            headers=self._headers(),
            json={"message": "report", "description": "x" * 2_001},
        )
        self.assertEqual(oversized_description.status_code, 400)

    def test_report_retry_returns_success_without_claiming_a_new_creation(self):
        with patch(
            "backend.app.firebase_service.create_report",
            return_value={
                "reportId": "stable-report-id",
                "status": "new",
                "duplicate": True,
            },
        ):
            response = self.client.post(
                "/api/reports",
                headers=self._headers(),
                json={
                    "message": "Suspicious message",
                    "clientRequestId": "retry-key",
                },
            )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json["duplicate"])

    def test_firestore_report_writes_server_timestamp_and_uses_returned_document_id(self):
        created_report = {}
        server_timestamp = object()

        class FakeDocument:
            id = "firestore-generated-id"

        class FakeCollection:
            def add(self, report):
                created_report.update(report)
                return datetime.now(timezone.utc), FakeDocument()

        class FakeClient:
            def collection(self, name):
                self.collection_name = name
                return FakeCollection()

        class FakeFirestore:
            SERVER_TIMESTAMP = server_timestamp

        client = FakeClient()
        with patch(
            "backend.firebase_service._firestore_client",
            return_value=(client, FakeFirestore),
        ):
            result = firebase_service.create_report(
                VERIFIED_CLAIMS["uid"],
                "Suspicious message",
                "financial_fraud",
                "Unexpected payment request",
            )

        self.assertEqual(client.collection_name, "scam_reports")
        self.assertEqual(result, {"reportId": "firestore-generated-id", "status": "new"})
        self.assertEqual(created_report["userId"], VERIFIED_CLAIMS["uid"])
        self.assertIs(created_report["createdAt"], server_timestamp)
        self.assertEqual(created_report["status"], "new")
        self.assertNotIn("timestamp", created_report["statusHistory"][0])
        _helpers.encode_value(created_report["statusHistory"])

    def test_report_history_filters_by_uid_and_sorts_without_composite_index(self):
        created_at = [
            datetime(2026, 1, 1, tzinfo=timezone.utc),
            datetime(2026, 2, 1, tzinfo=timezone.utc),
        ]

        class FakeSnapshot:
            def __init__(self, report_id, timestamp):
                self.id = report_id
                self.timestamp = timestamp

            def to_dict(self):
                return {
                    "userId": VERIFIED_CLAIMS["uid"],
                    "message": self.id,
                    "createdAt": self.timestamp,
                    "status": "new",
                }

        class FakeQuery:
            def where(self, field, operator, value):
                self.filter = (field, operator, value)
                return self

            def stream(self):
                self.documents = [
                    FakeSnapshot("older", created_at[0]),
                    FakeSnapshot("newer", created_at[1]),
                ]
                return self.documents

        class FakeClient:
            def collection(self, name):
                self.collection_name = name
                self.query = FakeQuery()
                return self.query

        with patch(
            "backend.firebase_service._firestore_client",
            return_value=(FakeClient(), object()),
        ) as firestore_client:
            reports = firebase_service.list_user_reports(VERIFIED_CLAIMS["uid"])

        client = firestore_client.return_value[0]
        self.assertEqual(client.collection_name, "scam_reports")
        self.assertEqual(
            client.query.filter,
            ("userId", "==", VERIFIED_CLAIMS["uid"]),
        )
        self.assertEqual([report["reportId"] for report in reports], ["newer", "older"])

    def test_report_write_retry_uses_the_same_document(self):
        stored = {}

        class FakeSnapshot:
            def get(self, field):
                return stored.get(field)

        class FakeDocument:
            id = "stable-report-id"

            def create(self, report):
                if stored:
                    raise AlreadyExists("already written")
                stored.update(report)

            def get(self):
                return FakeSnapshot()

        class FakeCollection:
            def document(self, document_id):
                self.document_id = document_id
                return FakeDocument()

        class FakeClient:
            def collection(self, name):
                self.collection_name = name
                return FakeCollection()

        class FakeFirestore:
            SERVER_TIMESTAMP = object()

        with patch(
            "backend.firebase_service._firestore_client",
            return_value=(FakeClient(), FakeFirestore),
        ):
            first = firebase_service.create_report(
                VERIFIED_CLAIMS["uid"], "Message", "other", "",
                clientRequestId="request-1",
            )
            retry = firebase_service.create_report(
                VERIFIED_CLAIMS["uid"], "Message", "other", "",
                clientRequestId="request-1",
            )

        self.assertFalse(first["duplicate"])
        self.assertTrue(retry["duplicate"])
        self.assertEqual(first["reportId"], retry["reportId"])

    def test_analysis_linked_report_is_idempotent(self):
        stored_report = {}

        class FakeSnapshot:
            def get(self, field):
                return "new" if field == "status" else stored_report.get(field)

        class FakeDocument:
            id = "stable-analysis-report"

            def create(self, report):
                stored_report.update(report)
                raise AlreadyExists("already reported")

            def get(self):
                return FakeSnapshot()

        class FakeCollection:
            def document(self, document_id):
                self.document_id = document_id
                return FakeDocument()

        class FakeClient:
            def collection(self, name):
                self.collection_name = name
                return FakeCollection()

        class FakeFirestore:
            SERVER_TIMESTAMP = object()

        with patch(
            "backend.firebase_service._firestore_client",
            return_value=(FakeClient(), FakeFirestore),
        ):
            result = firebase_service.create_report(
                VERIFIED_CLAIMS["uid"],
                "A suspicious message",
                "bank_phishing",
                "",
                conversation_id="conversation-123",
                analysis_id="123e4567-e89b-42d3-a456-426614174000",
                model_confidence_percent=94.1,
            )

        self.assertTrue(result["duplicate"])
        self.assertEqual(result["status"], "new")

    def test_reports_are_scoped_to_uid_from_verified_token(self):
        with patch("backend.app.firebase_service.list_user_reports") as list_reports:
            list_reports.return_value = [{"reportId": "mine"}]
            response = self.client.get(
                "/api/reports/mine?userId=other-user",
                headers=self._headers(),
            )
        self.assertEqual(response.status_code, 200)
        list_reports.assert_called_once_with(VERIFIED_CLAIMS["uid"])

    def test_report_detail_hides_reports_owned_by_another_user(self):
        with patch(
            "backend.app.firebase_service.get_user_report",
            return_value=None,
        ) as get_report:
            response = self.client.get(
                "/api/reports/private-report-id",
                headers=self._headers(),
            )
        self.assertEqual(response.status_code, 404)
        get_report.assert_called_once_with(
            VERIFIED_CLAIMS["uid"],
            "private-report-id",
        )

    def test_report_history_returns_storage_unavailable_error(self):
        with patch(
            "backend.app.firebase_service.list_user_reports",
            side_effect=firebase_service.FirebaseUnavailable,
        ):
            response = self.client.get(
                "/api/reports/mine",
                headers=self._headers(),
            )
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json["code"], "FIRESTORE_UNAVAILABLE")

    def test_firestore_errors_return_safe_service_error(self):
        with patch(
            "backend.app.firebase_service.create_report",
            side_effect=firebase_service.FirebaseUnavailable,
        ):
            response = self.client.post(
                "/api/reports",
                headers=self._headers(),
                json={"message": "Suspicious message"},
            )
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json["code"], "FIRESTORE_UNAVAILABLE")

    def test_report_save_failure_returns_safe_diagnostic_without_exception_text(self):
        with patch(
            "backend.app.firebase_service.create_report",
            side_effect=TypeError("private incident contents"),
        ):
            response = self.client.post(
                "/api/reports",
                headers=self._headers(),
                json={"message": "Suspicious message"},
            )
        self.assertEqual(response.status_code, 503)
        self.assertIn("TypeError", response.json["message"])
        self.assertNotIn("private incident contents", response.json["message"])

    def test_production_rejects_plain_http(self):
        app = create_app(
            {
                "TESTING": True,
                "AUTH_ENV": "production",
                "ALLOWED_ORIGINS": [],
            }
        )
        response = app.test_client().get("/api/auth/me")
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json["code"], "HTTPS_REQUIRED")


if __name__ == "__main__":
    unittest.main()
