import copy
import unittest
from unittest.mock import patch

from google.api_core.exceptions import Aborted

from backend import course_service, firebase_service
from backend.app import create_app


USER_ID = "course-user"
CLAIMS = {"uid": USER_ID, "email_verified": True}


class MemorySnapshot:
    def __init__(self, value, document_id=None):
        self.value = copy.deepcopy(value)
        self.exists = value is not None
        self.id = document_id

    def to_dict(self):
        return copy.deepcopy(self.value)


class MemoryDocument:
    def __init__(self, store, path):
        self.store = store
        self.path = path
        self.id = path[-1]

    def get(self, transaction=None):
        return MemorySnapshot(self.store.get(self.path))

    def set(self, value, merge=False):
        if merge and self.path in self.store:
            current = copy.deepcopy(self.store[self.path])
            current.update(copy.deepcopy(value))
            self.store[self.path] = current
        else:
            self.store[self.path] = copy.deepcopy(value)

    def collection(self, name):
        return MemoryCollection(self.store, self.path + (name,))


class MemoryCollection:
    def __init__(self, store, path):
        self.store = store
        self.path = path

    def document(self, document_id):
        return MemoryDocument(self.store, self.path + (document_id,))

    def stream(self):
        prefix_length = len(self.path)
        return [
            MemorySnapshot(value, path[-1])
            for path, value in self.store.items()
            if len(path) == prefix_length + 1 and path[:-1] == self.path
        ]


class MemoryFirestore:
    def __init__(self):
        self.documents = {}
        self.aborted_commits_remaining = 0

    def collection(self, name):
        return MemoryCollection(self.documents, (name,))

    def transaction(self):
        return MemoryTransaction(self)


class MemoryFirestoreAdapter:
    @staticmethod
    def transactional(callback):
        def run(transaction):
            for attempt in range(5):
                try:
                    result = callback(transaction)
                    transaction.commit()
                    return result
                except Aborted:
                    if attempt == 4:
                        raise
                    transaction = transaction.client.transaction()
                except Exception:
                    transaction.rollback()
                    raise
            raise AssertionError("Transaction retry loop ended unexpectedly.")

        return run


class MemoryTransaction:
    def __init__(self, client):
        self.client = client
        self.writes = []

    def set(self, reference, value, merge=False):
        self.writes.append((reference, copy.deepcopy(value), merge))

    def commit(self):
        if self.client.aborted_commits_remaining:
            self.client.aborted_commits_remaining -= 1
            raise Aborted("simulated transaction conflict")
        for reference, value, merge in self.writes:
            reference.set(value, merge=merge)

    def rollback(self):
        self.writes.clear()


def verify_token(token):
    if token == "invalid":
        raise firebase_service.InvalidFirebaseToken
    return CLAIMS


class CourseServiceTests(unittest.TestCase):
    def setUp(self):
        self.firestore = MemoryFirestore()
        self.firestore_patch = patch.object(
            course_service.firebase_service,
            "_firestore_client",
            return_value=(self.firestore, MemoryFirestoreAdapter),
        )
        self.firestore_patch.start()

    def tearDown(self):
        self.firestore_patch.stop()

    def _complete_learning(self, module_id, user_id=USER_ID):
        module = course_service.get_module(user_id, module_id)
        for lesson in module["lessons"]:
            course_service.complete_lesson(user_id, module_id, lesson["id"])
        return course_service.complete_learning(user_id, module_id)

    def _answer_set(self, attempt_id, correct_count):
        attempt = self.firestore.collection("users").document(USER_ID) \
            .collection("courseProgress").document(course_service.COURSE_ID) \
            .collection("attempts").document(attempt_id).get().to_dict()
        answers = {}
        for index, question in enumerate(attempt["questions"]):
            if index < correct_count:
                answers[question["id"]] = question["correctOptionId"]
            else:
                answers[question["id"]] = next(
                    option["id"]
                    for option in question["options"]
                    if option["id"] != question["correctOptionId"]
                )
        return answers

    def test_module_and_quiz_are_locked_until_prerequisites_are_complete(self):
        with self.assertRaises(course_service.CourseModuleLocked):
            course_service.get_module(USER_ID, "financial-upi")
        with self.assertRaises(course_service.CourseModuleLocked):
            course_service.start_quiz(USER_ID, "financial-upi")
        with self.assertRaises(course_service.InvalidCourseRequest):
            course_service.complete_learning(USER_ID, "introduction")

        introduction = course_service.get_module(USER_ID, "introduction")
        with self.assertRaises(course_service.InvalidCourseRequest):
            course_service.complete_lesson(
                USER_ID, "introduction", introduction["lessons"][1]["id"]
            )

        self._complete_learning("introduction")
        course_service.get_module(USER_ID, "financial-upi")
        with self.assertRaises(course_service.InvalidCourseRequest):
            course_service.start_quiz(USER_ID, "financial-upi")

    def test_quiz_is_ten_randomized_questions_and_does_not_expose_answers(self):
        self._complete_learning("introduction")
        self._complete_learning("financial-upi")
        first = course_service.start_quiz(USER_ID, "financial-upi")
        second = course_service.start_quiz(USER_ID, "financial-upi")

        self.assertEqual(first["questionCount"], 10)
        self.assertEqual(len({question["id"] for question in first["questions"]}), 10)
        self.assertNotEqual(
            {question["id"] for question in first["questions"]},
            {question["id"] for question in second["questions"]},
        )
        self.assertTrue(all(len(question["options"]) == 4 for question in first["questions"]))
        self.assertTrue(
            all("correctOptionId" not in question for question in first["questions"])
        )
        self.assertTrue(
            all(len(bank) >= 16 for bank in course_service.QUESTION_BANKS.values())
        )

    def test_exactly_80_percent_fails_and_more_than_80_passes_without_losing_status(self):
        self._complete_learning("introduction")
        self._complete_learning("financial-upi")

        eighty_attempt = course_service.start_quiz(USER_ID, "financial-upi")
        eighty_result = course_service.submit_quiz(
            USER_ID,
            "financial-upi",
            eighty_attempt["attemptId"],
            self._answer_set(eighty_attempt["attemptId"], 8),
        )
        self.assertEqual(eighty_result["score"], 80)
        self.assertFalse(eighty_result["passed"])
        self.assertEqual(
            course_service.get_progress(USER_ID)["modules"][1]["status"],
            "needs_improvement",
        )
        self.assertFalse(course_service.get_progress(USER_ID)["modules"][2]["unlocked"])

        passing_attempt = course_service.start_quiz(USER_ID, "financial-upi")
        passing_result = course_service.submit_quiz(
            USER_ID,
            "financial-upi",
            passing_attempt["attemptId"],
            self._answer_set(passing_attempt["attemptId"], 9),
        )
        self.assertEqual(passing_result["score"], 90)
        self.assertTrue(passing_result["passed"])
        self.assertTrue(course_service.get_progress(USER_ID)["modules"][2]["unlocked"])

        retry_attempt = course_service.start_quiz(USER_ID, "financial-upi")
        retry_result = course_service.submit_quiz(
            USER_ID,
            "financial-upi",
            retry_attempt["attemptId"],
            self._answer_set(retry_attempt["attemptId"], 8),
        )
        self.assertFalse(retry_result["passed"])
        self.assertTrue(course_service.get_progress(USER_ID)["modules"][1]["passed"])

    def test_quiz_attempts_and_progress_are_persisted_per_user(self):
        self._complete_learning("introduction")
        self._complete_learning("financial-upi")
        attempt = course_service.start_quiz(USER_ID, "financial-upi")
        result = course_service.submit_quiz(
            USER_ID,
            "financial-upi",
            attempt["attemptId"],
            self._answer_set(attempt["attemptId"], 10),
        )

        stored_progress = course_service.get_progress(USER_ID)
        self.assertEqual(stored_progress["knowledgePoints"], 100)
        self.assertEqual(stored_progress["modules"][1]["attempts"], 1)
        self.assertTrue(stored_progress["modules"][1]["passed"])
        self.assertEqual(
            result["progress"]["completedModuleCount"],
            stored_progress["completedModuleCount"],
        )
        self.assertEqual(len(self.firestore.documents), 2)

    def test_quiz_history_keeps_complete_results_for_each_attempt(self):
        self._complete_learning("introduction")
        self._complete_learning("financial-upi")
        first = course_service.start_quiz(USER_ID, "financial-upi")
        first_result = course_service.submit_quiz(
            USER_ID,
            "financial-upi",
            first["attemptId"],
            self._answer_set(first["attemptId"], 9),
        )
        duplicate_result = course_service.submit_quiz(
            USER_ID,
            "financial-upi",
            first["attemptId"],
            self._answer_set(first["attemptId"], 9),
        )
        second = course_service.start_quiz(USER_ID, "financial-upi")
        second_result = course_service.submit_quiz(
            USER_ID,
            "financial-upi",
            second["attemptId"],
            self._answer_set(second["attemptId"], 8),
        )

        history = course_service.get_quiz_history(USER_ID)["attempts"]
        stored_first = (
            self.firestore.collection("users")
            .document(USER_ID)
            .collection("courseProgress")
            .document(course_service.COURSE_ID)
            .collection("attempts")
            .document(first["attemptId"])
            .get()
            .to_dict()
        )
        first_review = first_result["review"][0]
        self.assertEqual(first_result["attemptNumber"], 1)
        self.assertTrue(first_result["passed"])
        self.assertEqual(first_result["incorrectCount"], 1)
        self.assertEqual(first_result["percentage"], 90)
        self.assertEqual(stored_first["userId"], USER_ID)
        self.assertEqual(stored_first["moduleName"], "Financial Fraud and UPI Scams")
        self.assertEqual(stored_first["attemptNumber"], 1)
        self.assertEqual(len(stored_first["questions"]), 10)
        self.assertEqual(len(stored_first["answers"]), 10)
        self.assertIsNotNone(stored_first["submittedAt"])
        self.assertIsNotNone(stored_first["timeTakenSeconds"])
        self.assertEqual(len(first_review["options"]), 4)
        self.assertTrue(any(option["selected"] for option in first_review["options"]))
        self.assertTrue(any(option["correct"] for option in first_review["options"]))
        self.assertEqual(duplicate_result["attemptNumber"], 1)
        self.assertEqual(second_result["attemptNumber"], 2)
        self.assertEqual(second_result["score"], 80)
        self.assertFalse(second_result["passed"])
        self.assertEqual(len(history), 2)
        self.assertEqual(
            {item["attemptId"] for item in history},
            {first["attemptId"], second["attemptId"]},
        )
        self.assertEqual(
            course_service.get_progress(USER_ID)["modules"][1]["attempts"],
            2,
        )
        self.assertEqual(course_service.get_quiz_history("another-user")["attempts"], [])

    def test_quiz_submission_retries_an_aborted_firestore_transaction(self):
        self._complete_learning("introduction")
        self._complete_learning("financial-upi")
        attempt = course_service.start_quiz(USER_ID, "financial-upi")
        self.firestore.aborted_commits_remaining = 1

        result = course_service.submit_quiz(
            USER_ID,
            "financial-upi",
            attempt["attemptId"],
            self._answer_set(attempt["attemptId"], 10),
        )

        self.assertEqual(result["score"], 100)
        self.assertTrue(result["passed"])
        self.assertEqual(result["progress"]["knowledgePoints"], 100)
        self.assertEqual(
            result["progress"]["modules"][1]["attempts"],
            1,
        )

    def test_attempt_cannot_be_submitted_under_another_users_path(self):
        self._complete_learning("introduction")
        self._complete_learning("financial-upi")
        attempt = course_service.start_quiz(USER_ID, "financial-upi")
        with self.assertRaises(course_service.CourseAttemptNotFound):
            course_service.submit_quiz(
                "another-user",
                "financial-upi",
                attempt["attemptId"],
                self._answer_set(attempt["attemptId"], 10),
            )

    def test_final_certificate_requires_every_quiz_to_be_passed(self):
        self._complete_learning("introduction")
        for module in course_service.COURSE_MODULES[1:]:
            self._complete_learning(module["id"])
            attempt = course_service.start_quiz(USER_ID, module["id"])
            result = course_service.submit_quiz(
                USER_ID,
                module["id"],
                attempt["attemptId"],
                self._answer_set(attempt["attemptId"], 10),
            )
            self.assertTrue(result["passed"])

        progress = course_service.get_progress(USER_ID)
        self.assertTrue(progress["certificateEligible"])
        self.assertEqual(progress["completedModuleCount"], len(course_service.COURSE_MODULES))
        self.assertIsNotNone(progress["completionDate"])


class CourseApiTests(unittest.TestCase):
    def setUp(self):
        self.app = create_app(
            {
                "TESTING": True,
                "ALLOWED_ORIGINS": [],
                "FIREBASE_TOKEN_VERIFIER": verify_token,
            }
        )
        self.client = self.app.test_client()

    def test_course_outline_is_public_but_user_progress_requires_authentication(self):
        outline = self.client.get("/api/awareness/course")
        self.assertEqual(outline.status_code, 200)
        self.assertEqual(len(outline.json["modules"]), 8)
        self.assertNotIn("lessons", outline.json["modules"][1])

        missing = self.client.get("/api/awareness/course/progress")
        invalid = self.client.get(
            "/api/awareness/course/progress",
            headers={"Authorization": "Bearer invalid"},
        )
        self.assertEqual(missing.status_code, 401)
        self.assertEqual(invalid.status_code, 401)

    def test_authenticated_progress_request_returns_default_for_new_user(self):
        memory_firestore = MemoryFirestore()
        with patch.object(
            course_service.firebase_service,
            "_firestore_client",
            return_value=(memory_firestore, MemoryFirestoreAdapter),
        ):
            response = self.client.get(
                "/api/awareness/course/progress",
                headers={"Authorization": "Bearer verified"},
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json["courseId"], course_service.COURSE_ID)
        self.assertEqual(response.json["completedModuleCount"], 0)
        self.assertEqual(response.json["remainingModules"], 8)
        self.assertEqual(response.json["progressPercent"], 0)
        self.assertEqual(response.json["currentModule"], "introduction")
        self.assertFalse(response.json["certificateEligible"])

    def test_quiz_history_requires_authentication_and_returns_user_attempts(self):
        missing = self.client.get("/api/awareness/course/quiz-history")
        invalid = self.client.get(
            "/api/awareness/course/quiz-history",
            headers={"Authorization": "Bearer invalid"},
        )
        self.assertEqual(missing.status_code, 401)
        self.assertEqual(invalid.status_code, 401)

        memory_firestore = MemoryFirestore()
        with patch.object(
            course_service.firebase_service,
            "_firestore_client",
            return_value=(memory_firestore, MemoryFirestoreAdapter),
        ):
            response = self.client.get(
                "/api/awareness/course/quiz-history",
                headers={"Authorization": "Bearer verified"},
            )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json["attempts"], [])

    def test_quiz_history_reports_firestore_errors(self):
        with patch.object(
            course_service,
            "get_quiz_history",
            side_effect=firebase_service.FirebaseUnavailable,
        ):
            response = self.client.get(
                "/api/awareness/course/quiz-history",
                headers={"Authorization": "Bearer verified"},
            )
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json["code"], "FIRESTORE_UNAVAILABLE")

    def test_locked_lesson_and_quiz_routes_reject_access(self):
        headers = {"Authorization": "Bearer verified"}
        with patch.object(
            course_service,
            "get_module",
            side_effect=course_service.CourseModuleLocked,
        ):
            locked = self.client.get(
                "/api/awareness/course/modules/financial-upi",
                headers=headers,
            )
        with patch.object(
            course_service,
            "start_quiz",
            side_effect=course_service.CourseModuleLocked,
        ):
            quiz = self.client.post(
                "/api/awareness/course/modules/financial-upi/quiz/attempts",
                headers=headers,
                json={},
            )
        self.assertEqual(locked.status_code, 403)
        self.assertEqual(quiz.status_code, 403)

    def test_quiz_submission_diagnostics_log_stage_and_redact_tokens(self):
        with patch.object(
            course_service,
            "submit_quiz",
            side_effect=RuntimeError("Firestore rejected Bearer eyJabc.eyJdef.ghi"),
        ):
            with self.assertLogs("backend.app", level="WARNING") as captured:
                response = self.client.post(
                    "/api/awareness/course/modules/financial-upi/quiz/attempts/test-attempt/submit",
                    headers={"Authorization": "Bearer verified"},
                    json={"answers": {"question": "option"}},
                )

        self.assertEqual(response.status_code, 503)
        logs = "\n".join(captured.output)
        self.assertIn("authentication verified", logs)
        self.assertIn("answer_count=1", logs)
        self.assertIn("stage=score_calculation", logs)
        self.assertIn("exception=RuntimeError", logs)
        self.assertIn("Bearer <redacted>", logs)
        self.assertNotIn("eyJabc.eyJdef.ghi", logs)


if __name__ == "__main__":
    unittest.main()
