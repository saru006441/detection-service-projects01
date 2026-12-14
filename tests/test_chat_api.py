import unittest
from unittest.mock import patch

from backend import ai_service, chat_service, firebase_service
from backend.app import create_app


VERIFIED_CLAIMS = {
    "uid": "verified-user",
    "email": "verified@example.com",
    "email_verified": True,
}
REQUEST_ID = "123e4567-e89b-42d3-a456-426614174000"


def token_verifier(token):
    if token == "invalid":
        raise firebase_service.InvalidFirebaseToken
    if token == "unverified":
        return {**VERIFIED_CLAIMS, "email_verified": False}
    return VERIFIED_CLAIMS


class ChatApiTests(unittest.TestCase):
    def setUp(self):
        app = create_app(
            {
                "TESTING": True,
                "ALLOWED_ORIGINS": ["http://127.0.0.1:5173"],
                "FIREBASE_TOKEN_VERIFIER": token_verifier,
            }
        )
        self.client = app.test_client()

    def _headers(self, token="verified"):
        return {"Authorization": f"Bearer {token}"}

    def test_chat_routes_require_a_verified_firebase_user(self):
        missing = self.client.get("/api/chat/conversations")
        invalid = self.client.get(
            "/api/chat/conversations",
            headers=self._headers("invalid"),
        )
        unverified = self.client.get(
            "/api/chat/conversations",
            headers=self._headers("unverified"),
        )
        self.assertEqual(missing.status_code, 401)
        self.assertEqual(invalid.status_code, 401)
        self.assertEqual(invalid.json["code"], "INVALID_TOKEN")
        self.assertEqual(unverified.status_code, 403)
        self.assertEqual(unverified.json["code"], "EMAIL_NOT_VERIFIED")

    def test_chat_write_routes_allow_patch_and_delete_cors_preflights(self):
        for method in ("PATCH", "DELETE"):
            with self.subTest(method=method):
                response = self.client.options(
                    "/api/chat/conversations/conversation-123",
                    headers={
                        "Origin": "http://127.0.0.1:5173",
                        "Access-Control-Request-Method": method,
                        "Access-Control-Request-Headers": "authorization,content-type",
                    },
                )
                self.assertEqual(response.status_code, 200)
                self.assertIn(method.lower(), response.headers["Access-Control-Allow-Methods"].lower())

    def test_list_conversations_is_scoped_to_the_verified_uid(self):
        with patch(
            "backend.app.chat_service.list_conversations",
            return_value=[{"conversationId": "mine", "title": "My history"}],
        ) as list_conversations:
            response = self.client.get(
                "/api/chat/conversations",
                headers=self._headers(),
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json["conversations"][0]["conversationId"], "mine")
        list_conversations.assert_called_once_with(VERIFIED_CLAIMS["uid"])

    def test_list_conversations_returns_an_empty_list_for_a_user_without_history(self):
        with patch(
            "backend.app.chat_service.list_conversations",
            return_value=[],
        ) as list_conversations:
            response = self.client.get(
                "/api/chat/conversations",
                headers=self._headers(),
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json, {"conversations": []})
        list_conversations.assert_called_once_with(VERIFIED_CLAIMS["uid"])

    def test_conversation_list_firestore_failure_is_an_explicit_service_error(self):
        with patch(
            "backend.app.chat_service.list_conversations",
            side_effect=RuntimeError("storage unavailable"),
        ):
            response = self.client.get(
                "/api/chat/conversations",
                headers=self._headers(),
            )

        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json["code"], "CHAT_STORAGE_FAILED")
        self.assertIn("could not be loaded", response.json["message"])

    def test_message_history_passes_page_cursor_and_hides_other_users_conversations(self):
        with patch(
            "backend.app.chat_service.get_messages",
            return_value={"messages": [], "hasMore": True, "nextPageToken": "cursor"},
        ) as get_messages:
            response = self.client.get(
                "/api/chat/conversations/conversation-123/messages?pageToken=older",
                headers=self._headers(),
            )

        self.assertEqual(response.status_code, 200)
        get_messages.assert_called_once_with(
            VERIFIED_CLAIMS["uid"],
            "conversation-123",
            page_token="older",
        )

        with patch(
            "backend.app.chat_service.get_messages",
            side_effect=chat_service.ConversationNotFound,
        ):
            missing = self.client.get(
                "/api/chat/conversations/not-owned/messages",
                headers=self._headers(),
            )
        self.assertEqual(missing.status_code, 404)
        self.assertEqual(missing.json["code"], "CONVERSATION_NOT_FOUND")

    def test_message_history_firestore_failure_returns_a_retryable_service_error(self):
        with patch(
            "backend.app.chat_service.get_messages",
            side_effect=RuntimeError("storage unavailable"),
        ):
            response = self.client.get(
                "/api/chat/conversations/conversation-123/messages",
                headers=self._headers(),
            )

        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json["code"], "CHAT_STORAGE_FAILED")
        self.assertEqual(response.json["message"], "Messages could not be loaded.")

    def test_create_and_delete_conversation_use_verified_uid(self):
        with patch(
            "backend.app.chat_service.create_conversation",
            return_value={"conversationId": "new-id", "title": "New conversation"},
        ) as create_conversation:
            created = self.client.post(
                "/api/chat/conversations",
                headers=self._headers(),
                json={"title": "New conversation"},
            )
        self.assertEqual(created.status_code, 201)
        create_conversation.assert_called_once_with(
            VERIFIED_CLAIMS["uid"],
            "New conversation",
        )

        with patch(
            "backend.app.chat_service.delete_conversation"
        ) as delete_conversation:
            deleted = self.client.delete(
                "/api/chat/conversations/new-id",
                headers=self._headers(),
            )
        self.assertEqual(deleted.status_code, 200)
        delete_conversation.assert_called_once_with(VERIFIED_CLAIMS["uid"], "new-id")

    def test_send_returns_analysis_only_after_service_success(self):
        result = {
            "mode": "analyze",
            "analysisId": REQUEST_ID,
            "classification": {"category": "bank_phishing"},
            "response": {"explanation": "Review this request carefully."},
            "classifierOnlyFallback": False,
        }
        with patch(
            "backend.app.chat_service.process_message",
            return_value=result,
        ) as process_message:
            response = self.client.post(
                "/api/chat/conversations/conversation-123/messages",
                headers=self._headers(),
                json={
                    "message": "A message to analyze",
                    "mode": "analyze",
                    "clientRequestId": REQUEST_ID,
                },
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json, result)
        process_message.assert_called_once_with(
            VERIFIED_CLAIMS["uid"],
            "conversation-123",
            REQUEST_ID,
            "A message to analyze",
            "analyze",
        )

    def test_ask_ai_unavailable_is_an_explicit_service_error(self):
        with patch(
            "backend.app.chat_service.process_message",
            side_effect=ai_service.AIUnavailable("not configured"),
        ):
            response = self.client.post(
                "/api/chat/conversations/conversation-123/messages",
                headers=self._headers(),
                json={
                    "message": "How do I recognize phishing?",
                    "mode": "ask",
                    "clientRequestId": REQUEST_ID,
                },
            )

        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json["code"], "AI_UNAVAILABLE")
        self.assertIn("temporarily unavailable", response.json["message"])

    def test_ai_quota_error_remains_distinct(self):
        with patch(
            "backend.app.chat_service.process_message",
            side_effect=ai_service.AIQuotaExceeded,
        ):
            response = self.client.post(
                "/api/chat/conversations/conversation-123/messages",
                headers=self._headers(),
                json={
                    "message": "How do I recognize phishing?",
                    "mode": "ask",
                    "clientRequestId": REQUEST_ID,
                },
            )

        self.assertEqual(response.status_code, 429)
        self.assertEqual(response.json["code"], "AI_QUOTA_EXCEEDED")

    def test_analysis_report_endpoint_does_not_forward_client_category(self):
        with patch(
            "backend.app.chat_service.report_link_for_analysis",
            return_value={"reportId": "report-id", "duplicate": False},
        ) as report_analysis:
            response = self.client.post(
                "/api/reports",
                headers=self._headers(),
                json={
                    "message": "Suspicious message",
                    "category": "financial_fraud",
                    "conversationId": "conversation-123",
                    "analysisId": REQUEST_ID,
                },
            )

        self.assertEqual(response.status_code, 201)
        report_analysis.assert_called_once_with(
            VERIFIED_CLAIMS["uid"],
            "conversation-123",
            REQUEST_ID,
            "Suspicious message",
            "",
        )

        forged = self.client.post(
            "/api/reports",
            headers=self._headers(),
            json={
                "message": "Suspicious message",
                "category": "invalid-category",
                "conversationId": "conversation-123",
                "analysisId": REQUEST_ID,
            },
        )
        self.assertEqual(forged.status_code, 400)
        self.assertEqual(forged.json["code"], "INVALID_CATEGORY")

    def test_analysis_report_rejects_message_mismatch(self):
        with patch(
            "backend.app.chat_service.report_link_for_analysis",
            side_effect=chat_service.InvalidChatRequest(
                "The report message must match the text that was analyzed."
            ),
        ):
            response = self.client.post(
                "/api/reports",
                headers=self._headers(),
                json={
                    "message": "Different message",
                    "conversationId": "conversation-123",
                    "analysisId": REQUEST_ID,
                },
            )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json["code"], "INVALID_ANALYSIS_MESSAGE")


if __name__ == "__main__":
    unittest.main()
