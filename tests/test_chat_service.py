import unittest
from unittest.mock import Mock, patch

from backend import ai_service, chat_service, firebase_service


USER_ID = "verified-user"
CONVERSATION_ID = "conversation-123"
REQUEST_ID = "123e4567-e89b-42d3-a456-426614174000"
CLASSIFICATION = {
    "category": "bank_phishing",
    "modelConfidencePercent": 92.4,
    "confidenceNote": "Model output is not a guarantee.",
    "advice": "Contact your bank using its official number.",
}


class ChatServiceTests(unittest.TestCase):
    def _conversation_mocks(self):
        reference = Mock()
        request_reference = Mock()
        patches = [
            patch(
                "backend.chat_service._require_conversation",
                return_value=(None, reference, {"title": "New conversation"}),
            ),
            patch(
                "backend.chat_service._claim_request",
                return_value=(request_reference, None),
            ),
            patch("backend.chat_service._save_user_turn"),
            patch("backend.chat_service._load_recent_messages", return_value=[]),
            patch("backend.chat_service._save_assistant_turn"),
            patch("backend.chat_service._complete_request"),
            patch("backend.chat_service._release_request"),
        ]
        return reference, request_reference, patches

    def test_list_conversations_returns_empty_list_when_firestore_has_no_documents(self):
        client = Mock()
        firestore = Mock()
        firestore.Query.DESCENDING = "DESCENDING"
        conversations = Mock()
        query = Mock()
        client.collection.return_value.document.return_value.collection.return_value = conversations
        conversations.order_by.return_value = query
        query.limit.return_value = query
        query.stream.return_value = []

        with patch(
            "backend.chat_service.firebase_service._firestore_client",
            return_value=(client, firestore),
        ):
            result = chat_service.list_conversations(USER_ID)

        self.assertEqual(result, [])
        conversations.order_by.assert_called_once_with(
            "updatedAt",
            direction="DESCENDING",
        )
        query.stream.assert_called_once_with()

    def test_list_conversations_defaults_optional_fields_on_legacy_documents(self):
        client = Mock()
        firestore = Mock()
        firestore.Query.DESCENDING = "DESCENDING"
        document = Mock()
        document.id = CONVERSATION_ID
        document.to_dict.return_value = {}
        conversations = Mock()
        query = Mock()
        client.collection.return_value.document.return_value.collection.return_value = conversations
        conversations.order_by.return_value = query
        query.limit.return_value = query
        query.stream.return_value = [document]

        with patch(
            "backend.chat_service.firebase_service._firestore_client",
            return_value=(client, firestore),
        ):
            result = chat_service.list_conversations(USER_ID)

        self.assertEqual(
            result,
            [
                {
                    "conversationId": CONVERSATION_ID,
                    "title": "New conversation",
                    "lastMessagePreview": "",
                    "updatedAt": None,
                }
            ],
        )

    def test_legacy_conversation_without_owner_field_remains_scoped_by_user_path(self):
        client = Mock()
        reference = Mock()
        snapshot = Mock()
        snapshot.exists = True
        snapshot.to_dict.return_value = {"title": "Legacy conversation"}
        reference.get.return_value = snapshot

        with patch(
            "backend.chat_service.firebase_service._firestore_client",
            return_value=(client, Mock()),
        ), patch(
            "backend.chat_service._conversation_ref",
            return_value=reference,
        ) as conversation_ref:
            result = chat_service._require_conversation(USER_ID, CONVERSATION_ID)

        conversation_ref.assert_called_once_with(client, USER_ID, CONVERSATION_ID)
        self.assertEqual(result, (client, reference, {"title": "Legacy conversation"}))

    def test_conversation_with_a_different_owner_is_not_accessible(self):
        reference = Mock()
        snapshot = Mock()
        snapshot.exists = True
        snapshot.to_dict.return_value = {"userId": "another-user"}
        reference.get.return_value = snapshot

        with patch(
            "backend.chat_service.firebase_service._firestore_client",
            return_value=(Mock(), Mock()),
        ), patch(
            "backend.chat_service._conversation_ref",
            return_value=reference,
        ):
            with self.assertRaises(chat_service.ConversationNotFound):
                chat_service._require_conversation(USER_ID, CONVERSATION_ID)

    def test_messages_with_legacy_optional_fields_are_serialized_safely(self):
        client = Mock()
        firestore = Mock()
        firestore.Query.DESCENDING = "DESCENDING"
        reference = Mock()
        document = Mock()
        document.id = "legacy-message"
        document.to_dict.return_value = {"content": "Legacy message"}
        query = Mock()
        query.limit.return_value = query
        query.stream.return_value = [document]
        reference.collection.return_value.order_by.return_value = query

        with patch(
            "backend.chat_service.firebase_service._firestore_client",
            return_value=(client, firestore),
        ), patch(
            "backend.chat_service._require_conversation",
            return_value=(client, reference, {}),
        ):
            result = chat_service.get_messages(USER_ID, CONVERSATION_ID)

        self.assertEqual(
            result["messages"],
            [
                {
                    "messageId": "legacy-message",
                    "role": None,
                    "content": "Legacy message",
                    "messageType": None,
                    "analysisId": None,
                    "structuredAnalysis": None,
                    "response": None,
                    "createdAt": None,
                }
            ],
        )

    def test_greeting_in_analyze_mode_does_not_run_classifier(self):
        _, _, patches = self._conversation_mocks()
        with patches[0], patches[1], patches[2], patches[3], patches[4], patches[5], patches[6]:
            with patch(
                "backend.chat_service.detection_service.predict_message"
            ) as predict, patch(
                "backend.chat_service.ai_service.answer_question"
            ) as answer:
                result = chat_service.process_message(
                    USER_ID,
                    CONVERSATION_ID,
                    REQUEST_ID,
                    "Hello",
                    "analyze",
                )

        predict.assert_not_called()
        answer.assert_not_called()
        self.assertEqual(result["mode"], "ask")
        self.assertIsNone(result["classification"])
        self.assertIn("Hello", result["response"]["answer"])

    def test_conversational_phrases_do_not_run_classifier(self):
        for text in (
            "hi",
            "Hi",
            "Hello, how are you?",
            "Hi, how are you?",
            "How are you?",
            "Thank you",
            "What can you do?",
            "What is ScamSense?",
        ):
            with self.subTest(text=text):
                _, _, patches = self._conversation_mocks()
                with patches[0], patches[1], patches[2], patches[3], patches[4], patches[5], patches[6]:
                    with patch(
                        "backend.chat_service.detection_service.predict_message"
                    ) as predict:
                        result = chat_service.process_message(
                            USER_ID,
                            CONVERSATION_ID,
                            REQUEST_ID,
                            text,
                            "analyze",
                        )
                predict.assert_not_called()
                self.assertEqual(result["mode"], "ask")
                if text == "What is ScamSense?":
                    self.assertIn("scam-awareness assistant", result["response"]["answer"])

    def test_exact_follow_up_questions_receive_the_previous_analysis(self):
        previous_analysis = {
            "analysisId": REQUEST_ID,
            "structuredAnalysis": CLASSIFICATION,
        }
        questions = (
            "Why was this message flagged?",
            "What should I do now?",
            "Should I click the link?",
            "Which words are suspicious?",
            "Explain the confidence score.",
        )
        for question in questions:
            with self.subTest(question=question):
                _, _, patches = self._conversation_mocks()
                with patches[0], patches[1], patches[2], patches[3], patches[4], patches[5], patches[6], patch(
                    "backend.chat_service._last_analysis",
                    return_value=previous_analysis,
                ), patch(
                    "backend.chat_service.ai_service.answer_question",
                    return_value={
                        "answer": "This refers to the previous analysis.",
                        "referencedAnalysis": True,
                        "offerReportingOptions": False,
                    },
                ) as answer_question, patch(
                    "backend.chat_service.detection_service.predict_message"
                ) as predict:
                    result = chat_service.process_message(
                        USER_ID,
                        CONVERSATION_ID,
                        REQUEST_ID,
                        question,
                        "ask",
                    )

                answer_question.assert_called_once_with(
                    question,
                    [],
                    previous_analysis,
                )
                predict.assert_not_called()
                self.assertEqual(result["analysisId"], REQUEST_ID)
                self.assertEqual(result["classification"], CLASSIFICATION)
                self.assertTrue(result["response"]["answer"])

    def test_reporting_request_returns_both_options_without_classifier(self):
        _, _, patches = self._conversation_mocks()
        with patches[0], patches[1], patches[2], patches[3], patches[4], patches[5], patches[6]:
            with patch(
                "backend.chat_service.detection_service.predict_message"
            ) as predict, patch(
                "backend.chat_service._last_analysis",
                return_value={
                    "analysisId": REQUEST_ID,
                    "structuredAnalysis": CLASSIFICATION,
                },
            ):
                result = chat_service.process_message(
                    USER_ID,
                    CONVERSATION_ID,
                    REQUEST_ID,
                    "How do I report this?",
                    "ask",
                )

        predict.assert_not_called()
        self.assertTrue(result["response"]["offerReportingOptions"])
        self.assertIn("Report through ScamSense", result["response"]["answer"])
        self.assertIn("official real-world channel", result["response"]["answer"])
        self.assertIn("never forwards reports", result["response"]["answer"])

    def test_last_analysis_uses_latest_filtered_analysis_without_ordered_query(self):
        older = Mock()
        older.get.side_effect = {
            "createdAt": 1,
            "analysisId": "older-analysis",
            "structuredAnalysis": {"category": "legit"},
        }.get
        newer = Mock()
        newer.get.side_effect = {
            "createdAt": 2,
            "analysisId": REQUEST_ID,
            "structuredAnalysis": CLASSIFICATION,
        }.get
        query = Mock()
        query.stream.return_value = [newer, older]
        messages = Mock()
        messages.where.return_value = query
        reference = Mock()
        reference.collection.return_value = messages

        with patch(
            "backend.chat_service.firebase_service._firestore_client",
            return_value=(Mock(), Mock()),
        ):
            result = chat_service._last_analysis(reference)

        messages.where.assert_called_once_with(
            "messageType",
            "in",
            ["analysis", "analysis_classifier_only"],
        )
        query.order_by.assert_not_called()
        self.assertEqual(
            result,
            {"analysisId": REQUEST_ID, "structuredAnalysis": CLASSIFICATION},
        )

    def test_exact_reporting_question_uses_previous_analysis_without_gemini(self):
        _, _, patches = self._conversation_mocks()
        previous_analysis = {
            "analysisId": REQUEST_ID,
            "structuredAnalysis": CLASSIFICATION,
        }
        with patches[0], patches[1], patches[2], patches[3], patches[4], patches[5], patches[6], patch(
            "backend.chat_service._last_analysis",
            return_value=previous_analysis,
        ), patch(
            "backend.chat_service.detection_service.predict_message"
        ) as predict, patch(
            "backend.chat_service.ai_service.answer_question"
        ) as answer_question:
            result = chat_service.process_message(
                USER_ID,
                CONVERSATION_ID,
                REQUEST_ID,
                "How can I report it?",
                "ask",
            )

        predict.assert_not_called()
        answer_question.assert_not_called()
        self.assertEqual(result["analysisId"], REQUEST_ID)
        self.assertEqual(result["classification"], CLASSIFICATION)
        self.assertIn("cybercrime.gov.in", result["response"]["answer"])

    def test_analysis_request_without_pasted_message_requests_clarification(self):
        _, _, patches = self._conversation_mocks()
        with patches[0], patches[1], patches[2], patches[3], patches[4], patches[5], patches[6]:
            with patch(
                "backend.chat_service.detection_service.predict_message"
            ) as predict:
                result = chat_service.process_message(
                    USER_ID,
                    CONVERSATION_ID,
                    REQUEST_ID,
                    "Analyze this message",
                    "analyze",
                )

        predict.assert_not_called()
        self.assertIn("Please paste", result["response"]["answer"])

    def test_classifier_receives_the_exact_original_message(self):
        _, _, patches = self._conversation_mocks()
        original = "  Share your OTP.  "
        with patches[0], patches[1], patches[2], patches[3], patches[4], patches[5], patches[6]:
            with patch(
                "backend.chat_service.detection_service.predict_message",
                return_value=CLASSIFICATION,
            ) as predict, patch(
                "backend.chat_service.ai_service.explain_analysis",
                return_value={
                    "assessment": "Caution.",
                    "indicators": ["Share your OTP"],
                    "explanation": "The request is risky.",
                    "safetyPrecautions": ["Do not share your OTP."],
                    "followUpQuestion": "Would you like reporting help?",
                },
            ):
                result = chat_service.process_message(
                    USER_ID,
                    CONVERSATION_ID,
                    REQUEST_ID,
                    original,
                    "analyze",
                )

        predict.assert_called_once_with(original)
        self.assertEqual(result["classification"], CLASSIFICATION)

    def test_analysis_returns_explicit_classifier_only_fallback(self):
        _, _, patches = self._conversation_mocks()
        with patches[0], patches[1], patches[2], patches[3], patches[4] as save_assistant, patches[5], patches[6]:
            with patch(
                "backend.chat_service.detection_service.predict_message",
                return_value=CLASSIFICATION,
            ), patch(
                "backend.chat_service.ai_service.explain_analysis",
                side_effect=ai_service.AIUnavailable("Gemini is not configured."),
            ):
                result = chat_service.process_message(
                    USER_ID,
                    CONVERSATION_ID,
                    REQUEST_ID,
                    "Your account is locked. Verify now.",
                    "analyze",
                )

        self.assertTrue(result["classifierOnlyFallback"])
        self.assertEqual(result["classification"], CLASSIFICATION)
        self.assertFalse(result["response"]["aiAvailable"])
        self.assertIn("Gemini is not configured.", result["response"]["aiUnavailableReason"])
        self.assertEqual(save_assistant.call_args.args[3], "analysis_classifier_only")

    def test_ai_quota_failure_for_ask_mode_is_not_reported_as_success(self):
        _, request_reference, patches = self._conversation_mocks()
        with patches[0], patches[1], patches[2], patches[3], patches[4], patches[5], patches[6] as release:
            with patch(
                "backend.chat_service.ai_service.answer_question",
                side_effect=ai_service.AIQuotaExceeded("quota"),
            ), patch("backend.chat_service._last_analysis", return_value=None):
                with self.assertRaises(ai_service.AIQuotaExceeded):
                    chat_service.process_message(
                        USER_ID,
                        CONVERSATION_ID,
                        REQUEST_ID,
                        "How do I recognize phishing?",
                        "ask",
                    )

        release.assert_called_once_with(request_reference, "AI_UNAVAILABLE")

    def test_completed_request_returns_the_original_result(self):
        original_result = {"mode": "ask", "response": {"answer": "Stored reply."}}
        with patch(
            "backend.chat_service._require_conversation",
            return_value=(None, Mock(), {"title": "Conversation"}),
        ), patch(
            "backend.chat_service._claim_request",
            return_value=(Mock(), {"status": "complete", "result": original_result}),
        ), patch("backend.chat_service.detection_service.predict_message") as predict:
            result = chat_service.process_message(
                USER_ID,
                CONVERSATION_ID,
                REQUEST_ID,
                "Retry text",
                "analyze",
            )

        self.assertEqual(result, original_result)
        predict.assert_not_called()

    def test_report_link_uses_backend_stored_classifier_fields(self):
        with patch(
            "backend.chat_service.get_analysis_message",
            return_value={"message": "Original message", "classification": CLASSIFICATION},
        ), patch(
            "backend.chat_service.firebase_service.create_report",
            return_value={"reportId": "report-1", "status": "new"},
        ) as create_report:
            result = chat_service.report_link_for_analysis(
                USER_ID,
                CONVERSATION_ID,
                REQUEST_ID,
                "Original message",
                "Extra context",
            )

        self.assertEqual(result["reportId"], "report-1")
        create_report.assert_called_once_with(
            USER_ID,
            "Original message",
            "bank_phishing",
            "Extra context",
            conversation_id=CONVERSATION_ID,
            analysis_id=REQUEST_ID,
            model_confidence_percent=92.4,
        )

    def test_analysis_report_rejects_text_that_was_not_analyzed(self):
        with patch(
            "backend.chat_service.get_analysis_message",
            return_value={"message": "Original message", "classification": CLASSIFICATION},
        ), patch("backend.chat_service.firebase_service.create_report") as create_report:
            with self.assertRaisesRegex(
                chat_service.InvalidChatRequest,
                "must match the text that was analyzed",
            ):
                chat_service.report_link_for_analysis(
                    USER_ID,
                    CONVERSATION_ID,
                    REQUEST_ID,
                    "Different message",
                )

        create_report.assert_not_called()

    def test_invalid_request_id_is_rejected_before_firestore(self):
        with patch("backend.chat_service._require_conversation") as require_conversation:
            with self.assertRaises(chat_service.InvalidChatRequest):
                chat_service.process_message(
                    USER_ID,
                    CONVERSATION_ID,
                    "not-a-uuid",
                    "message",
                    "analyze",
                )
        require_conversation.assert_not_called()


if __name__ == "__main__":
    unittest.main()
