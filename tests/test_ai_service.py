import json
import unittest
from unittest.mock import Mock, patch

from backend import ai_service
from google.genai import errors
import httpx


class AIServiceTests(unittest.TestCase):
    def test_analysis_uses_json_response_format_and_limits_output_fields(self):
        response_text = json.dumps(
            {
                "assessment": "Treat the request cautiously.",
                "indicators": [f"indicator {index}" for index in range(8)],
                "explanation": "The request asks for sensitive information.",
                "safetyPrecautions": [f"tip {index}" for index in range(7)],
                "followUpQuestion": "Did you contact the sender independently?",
            }
        )
        client = Mock()
        client.models.generate_content.return_value.text = response_text

        with patch("backend.ai_service._client", return_value=(client, "test-model")):
            result = ai_service.explain_analysis(
                "A message",
                {"category": "bank_phishing"},
                [],
            )

        request = client.models.generate_content.call_args.kwargs
        self.assertEqual(request["model"], "test-model")
        self.assertEqual(
            json.loads(request["contents"]),
            {
                "task": "explain_classifier_analysis",
                "message": "A message",
                "classifierResult": {"category": "bank_phishing"},
                "recentConversation": [],
            },
        )
        self.assertEqual(request["config"].response_mime_type, "application/json")
        self.assertEqual(len(result["indicators"]), 6)
        self.assertEqual(len(result["safetyPrecautions"]), 5)
        self.assertEqual(result["assessment"], "Treat the request cautiously.")

    def test_missing_gemini_configuration_is_an_explicit_unavailable_error(self):
        with patch.dict(
            "os.environ",
            {"GEMINI_API_KEY": "", "GEMINI_MODEL": ""},
            clear=False,
        ):
            with self.assertRaisesRegex(ai_service.AIUnavailable, "GEMINI_API_KEY"):
                ai_service._client()

    def test_gemini_quota_error_is_distinguished(self):
        client = Mock()
        client.models.generate_content.side_effect = errors.APIError(
            429,
            {"error": {"message": "quota"}},
        )
        with patch("backend.ai_service._client", return_value=(client, "test-model")):
            with self.assertRaises(ai_service.AIQuotaExceeded):
                ai_service._generate_json("System", {"task": "test"})

    def test_gemini_authentication_error_is_sanitized(self):
        client = Mock()
        client.models.generate_content.side_effect = errors.APIError(
            403,
            {"error": {"message": "invalid credential: secret"}},
        )
        with patch("backend.ai_service._client", return_value=(client, "test-model")):
            with self.assertRaisesRegex(
                ai_service.AIUnavailable,
                "credentials or permissions",
            ) as caught:
                ai_service._generate_json("System", {"task": "test"})

        self.assertNotIn("secret", str(caught.exception))

    def test_invalid_gemini_json_is_an_explicit_error(self):
        client = Mock()
        client.models.generate_content.return_value.text = "not json"
        with patch("backend.ai_service._client", return_value=(client, "test-model")):
            with self.assertRaisesRegex(ai_service.AIUnavailable, "invalid JSON"):
                ai_service._generate_json("System", {"task": "test"})

    def test_analysis_rejects_missing_or_empty_required_fields(self):
        client = Mock()
        client.models.generate_content.return_value.text = json.dumps(
            {
                "assessment": "A cautious assessment.",
                "indicators": [],
                "explanation": "   ",
                "safetyPrecautions": [],
                "followUpQuestion": "",
            }
        )
        with patch("backend.ai_service._client", return_value=(client, "test-model")):
            with self.assertRaisesRegex(
                ai_service.AIUnavailable,
                "incomplete JSON",
            ):
                ai_service.explain_analysis("A message", {"category": "legit"}, [])

    def test_answer_question_rejects_empty_or_malformed_fields(self):
        for response_text in (
            json.dumps(
                {
                    "answer": "",
                    "referencedAnalysis": False,
                    "offerReportingOptions": False,
                }
            ),
            json.dumps(
                {
                    "answer": "A nonempty answer.",
                    "referencedAnalysis": "false",
                    "offerReportingOptions": False,
                }
            ),
        ):
            with self.subTest(response_text=response_text):
                client = Mock()
                client.models.generate_content.return_value.text = response_text
                with patch(
                    "backend.ai_service._client",
                    return_value=(client, "test-model"),
                ):
                    with self.assertRaisesRegex(
                        ai_service.AIUnavailable,
                        "incomplete JSON",
                    ):
                        ai_service.answer_question("A question", [], None)

    def test_gemini_bad_request_has_a_clear_safe_error(self):
        client = Mock()
        client.models.generate_content.side_effect = errors.APIError(
            400,
            {"error": {"message": "invalid API key"}},
        )
        with patch("backend.ai_service._client", return_value=(client, "test-model")):
            with self.assertRaisesRegex(
                ai_service.AIUnavailable,
                "API key",
            ):
                ai_service._generate_json("System", {"task": "test"})

    def test_unavailable_gemini_model_has_clear_safe_error(self):
        client = Mock()
        client.models.generate_content.side_effect = errors.APIError(
            404,
            {"error": {"message": "model is not available"}},
        )
        with patch("backend.ai_service._client", return_value=(client, "test-model")):
            with self.assertRaisesRegex(ai_service.AIUnavailable, "GEMINI_MODEL"):
                ai_service._generate_json("System", {"task": "test"})

    def test_gemini_timeout_has_clear_error(self):
        client = Mock()
        client.models.generate_content.side_effect = httpx.ReadTimeout("timeout")
        with patch("backend.ai_service._client", return_value=(client, "test-model")):
            with self.assertRaisesRegex(ai_service.AIUnavailable, "timed out"):
                ai_service._generate_json("System", {"task": "test"})

    def test_gemini_server_outage_has_a_temporary_failure_message(self):
        client = Mock()
        client.models.generate_content.side_effect = errors.APIError(
            503,
            {"error": {"message": "high demand"}},
        )
        with patch("backend.ai_service._client", return_value=(client, "test-model")):
            with self.assertRaisesRegex(ai_service.AIUnavailable, "temporarily unavailable"):
                ai_service._generate_json("System", {"task": "test"})


if __name__ == "__main__":
    unittest.main()
