import re
import uuid

from backend import ai_service, detection_service, firebase_service


MAX_CHAT_MESSAGE_LENGTH = 10_000
MAX_CONVERSATION_TITLE_LENGTH = 80


class ConversationNotFound(Exception):
    """The conversation does not exist or is not owned by the caller."""


class InvalidChatRequest(Exception):
    """A chat payload is invalid."""


def _conversation_ref(client, user_id, conversation_id):
    return (
        client.collection("users")
        .document(user_id)
        .collection("conversations")
        .document(conversation_id)
    )


def _truncate_title(value):
    normalized = re.sub(r"\s+", " ", value).strip()
    if len(normalized) <= MAX_CONVERSATION_TITLE_LENGTH:
        return normalized or "New conversation"
    return normalized[: MAX_CONVERSATION_TITLE_LENGTH - 1].rstrip() + "…"


def _serialized_time(value):
    return value.isoformat() if hasattr(value, "isoformat") else None


def create_conversation(user_id, title="New conversation"):
    client, firestore = firebase_service._firestore_client()
    reference = client.collection("users").document(user_id).collection("conversations").document()
    normalized_title = _truncate_title(title)
    reference.set(
        {
            "userId": user_id,
            "title": normalized_title,
            "createdAt": firestore.SERVER_TIMESTAMP,
            "updatedAt": firestore.SERVER_TIMESTAMP,
            "lastMessagePreview": "",
        }
    )
    return {"conversationId": reference.id, "title": normalized_title}


def list_conversations(user_id, limit=50):
    client, firestore = firebase_service._firestore_client()
    query = (
        client.collection("users")
        .document(user_id)
        .collection("conversations")
        .order_by("updatedAt", direction=firestore.Query.DESCENDING)
        .limit(limit)
    )
    conversations = []
    for document in query.stream():
        data = document.to_dict() or {}
        conversations.append(
            {
                "conversationId": document.id,
                "title": data.get("title") or "New conversation",
                "lastMessagePreview": data.get("lastMessagePreview") or "",
                "updatedAt": _serialized_time(data.get("updatedAt")),
            }
        )
    return conversations


def _require_conversation(user_id, conversation_id):
    client, _ = firebase_service._firestore_client()
    reference = _conversation_ref(client, user_id, conversation_id)
    snapshot = reference.get()
    if not snapshot.exists:
        raise ConversationNotFound
    data = snapshot.to_dict() or {}
    if data.get("userId", user_id) != user_id:
        raise ConversationNotFound
    return client, reference, data


def get_messages(user_id, conversation_id, page_size=100, page_token=None):
    if page_token is not None and not valid_conversation_id(page_token):
        raise InvalidChatRequest("The message page cursor is invalid.")
    client, firestore = firebase_service._firestore_client()
    conversation, reference, _ = _require_conversation(user_id, conversation_id)
    del conversation
    query = reference.collection("messages").order_by(
        "createdAt", direction=firestore.Query.DESCENDING
    )
    if page_token:
        cursor = reference.collection("messages").document(page_token).get()
        if not cursor.exists:
            raise InvalidChatRequest("The message page cursor is invalid.")
        query = query.start_after(cursor)
    documents = list(query.limit(page_size + 1).stream())
    has_more = len(documents) > page_size
    documents = documents[:page_size]
    messages = []
    for item in reversed(documents):
        data = item.to_dict() or {}
        messages.append(
            {
                "messageId": item.id,
                "role": data.get("role"),
                "content": data.get("content"),
                "messageType": data.get("messageType"),
                "analysisId": data.get("analysisId"),
                "structuredAnalysis": data.get("structuredAnalysis"),
                "response": data.get("response"),
                "createdAt": _serialized_time(data.get("createdAt")),
            }
        )
    next_page_token = documents[-1].id if has_more and documents else None
    return {"messages": messages, "hasMore": has_more, "nextPageToken": next_page_token}


def rename_conversation(user_id, conversation_id, title):
    _, reference, _ = _require_conversation(user_id, conversation_id)
    normalized_title = _truncate_title(title)
    if not normalized_title:
        raise InvalidChatRequest("Conversation title cannot be empty.")
    reference.update({"title": normalized_title})
    return {"conversationId": conversation_id, "title": normalized_title}


def delete_conversation(user_id, conversation_id):
    client, reference, _ = _require_conversation(user_id, conversation_id)
    for collection_name in ("messages", "requests"):
        collection = reference.collection(collection_name)
        while True:
            batch = client.batch()
            documents = list(collection.limit(400).stream())
            if not documents:
                break
            for document in documents:
                batch.delete(document.reference)
            batch.commit()
    reference.delete()


def _load_recent_messages(reference, maximum=12):
    _, firestore = firebase_service._firestore_client()
    documents = (
        reference.collection("messages")
        .order_by("createdAt", direction=firestore.Query.DESCENDING)
        .limit(maximum)
        .stream()
    )
    return [
        {"role": item.get("role"), "content": item.get("content")}
        for item in reversed(list(documents))
    ]


def _last_analysis(reference):
    documents = (
        reference.collection("messages")
        .where("messageType", "in", ["analysis", "analysis_classifier_only"])
        .stream()
    )
    latest = None
    latest_created_at = None
    for document in documents:
        created_at = document.get("createdAt")
        if latest is None or (
            created_at is not None
            and (latest_created_at is None or created_at > latest_created_at)
        ):
            latest = document
            latest_created_at = created_at

    if latest is None:
        return None
    return {
        "analysisId": latest.get("analysisId"),
        "structuredAnalysis": latest.get("structuredAnalysis"),
    }


def _claim_request(reference, request_id):
    client, firestore = firebase_service._firestore_client()
    request_ref = reference.collection("requests").document(request_id)
    transaction = client.transaction()

    @firestore.transactional
    def claim(transaction_to_use):
        snapshot = request_ref.get(transaction=transaction_to_use)
        if snapshot.exists:
            return snapshot.to_dict()
        transaction_to_use.create(
            request_ref,
            {"status": "processing", "createdAt": firestore.SERVER_TIMESTAMP},
        )
        return None

    return request_ref, claim(transaction)


def _save_user_turn(reference, request_id, message, mode):
    _, firestore = firebase_service._firestore_client()
    message_ref = reference.collection("messages").document(request_id)
    message_ref.set(
        {
            "role": "user",
            "content": message,
            "messageType": mode,
            "createdAt": firestore.SERVER_TIMESTAMP,
        },
        merge=True,
    )
    reference.update(
        {
            "lastMessagePreview": message[:180],
            "updatedAt": firestore.SERVER_TIMESTAMP,
        }
    )


def _save_assistant_turn(
    reference,
    request_id,
    content,
    message_type,
    analysis=None,
    response=None,
):
    _, firestore = firebase_service._firestore_client()
    assistant_id = f"{request_id}_assistant"
    payload = {
        "role": "assistant",
        "content": content,
        "messageType": message_type,
        "createdAt": firestore.SERVER_TIMESTAMP,
    }
    if response is not None:
        payload["response"] = response
    if analysis:
        payload.update(
            {
                "analysisId": analysis["analysisId"],
                "structuredAnalysis": analysis["structuredAnalysis"],
            }
        )
    reference.collection("messages").document(assistant_id).set(payload)
    reference.update(
        {
            "lastMessagePreview": content[:180],
            "updatedAt": firestore.SERVER_TIMESTAMP,
        }
    )


def _existing_assistant(reference, request_id):
    snapshot = reference.collection("messages").document(f"{request_id}_assistant").get()
    if not snapshot.exists:
        return None
    return {
        "messageId": snapshot.id,
        "content": snapshot.get("content") or "",
        "messageType": snapshot.get("messageType"),
        "analysisId": snapshot.get("analysisId"),
        "structuredAnalysis": snapshot.get("structuredAnalysis"),
        "response": snapshot.get("response"),
    }


def _complete_request(request_ref, result):
    request_ref.set({"status": "complete", "result": result}, merge=True)


def _release_request(request_ref, error_code):
    request_ref.set(
        {"status": "failed", "errorCode": error_code},
        merge=True,
    )


def _is_normal_conversation(message):
    normalized = re.sub(r"\s+", " ", message).strip().lower()
    normalized = normalized.rstrip("!.?")
    if not normalized:
        return False

    greeting_patterns = (
        r"^(?:hi|hello|hey|good (?:morning|afternoon|evening)|"
        r"namaste|greetings)\s*[!.]*$",
        r"^hello[,!]?\s+how (?:are|r) (?:you|u)\s*[!.?]*$",
        r"^(?:hi|hello|hey|good (?:morning|afternoon|evening))[,!]?\s+how (?:are|r) (?:you|u)$",
    )
    thanks_patterns = (
        r"^(?:thank(?:s| you)|thanks (?:a )?lot|appreciate it)\s*[!.]*$",
        r"^(?:ok|okay|great|good|got it|sounds good)\s*[!.]*$",
    )
    capability_patterns = (
        r"^(?:what can you do|how can you help|what do you do)\s*[?.!]*$",
        r"^what is scamsense\s*[?.!]*$",
        r"^help me understand scamsense\s*[?.!]*$",
    )
    if any(re.match(pattern, normalized) for pattern in greeting_patterns + thanks_patterns + capability_patterns):
        return True

    casual_questions = (
        "how are you",
        "who are you",
        "are you a bot",
    )
    return any(normalized == question or normalized.startswith(question + "?") for question in casual_questions)


def _normal_conversation_response(message):
    normalized = re.sub(r"\s+", " ", message).strip().lower().rstrip("!.?")
    if normalized.startswith(("thank", "thanks", "appreciate")):
        answer = "You're welcome. Stay alert and stay safe."
    elif normalized in {"ok", "okay", "great", "good", "got it", "sounds good"}:
        answer = "Understood. Share a suspicious message whenever you want it checked."
    elif re.match(r"^what is scamsense", normalized):
        answer = (
            "ScamSense is a scam-awareness assistant that analyzes suspicious messages, "
            "explains warning signs, and suggests safer next steps. It can also help you "
            "prepare a report, but it never forwards reports automatically."
        )
    elif re.match(r"^(?:what can you do|how can you help|what do you do)", normalized):
        answer = (
            "I can analyse suspicious messages, explain scam indicators, suggest safety "
            "precautions, and help you prepare a report."
        )
    elif re.match(r"^(?:hello[,!]?\s+how are you|how are you)", normalized):
        answer = "I'm doing well. You can share a suspicious message or ask me about online safety."
    elif re.match(r"^(?:hi|hello|hey|good (?:morning|afternoon|evening)|namaste|greetings)", normalized):
        answer = "Hello! You can share a suspicious message with me or ask me anything about online safety."
    else:
        answer = "I'm ScamSense AI. I can help with suspicious messages and online-safety questions."
    return {"answer": answer, "referencedAnalysis": False}


def _is_follow_up_question(message):
    normalized = re.sub(r"\s+", " ", message).strip().lower()
    patterns = (
        r"\bwhat should (?:i|we) do\b",
        r"\bwhy is (?:this|it) suspicious\b",
        r"\bwhy (?:was|is) (?:this|it)(?: message)? flagged\b",
        r"\bwhy (?:was|is) the message flagged\b",
        r"\bwhich words? (?:are|were) suspicious\b",
        r"\bshould i click\b",
        r"\bexplain (?:the )?confidence(?: score)?\b",
        r"\balready (?:shared|gave|entered)\b",
        r"\b(?:what if|what happens).*(?:clicked|opened|shared|gave)\b",
        r"\bhow (?:can|do) i (?:verify|identify)\b",
        r"\b(is|was) (?:this|it) dangerous\b",
        r"\bwhat (?:does|do) (?:this|the result|it) mean\b",
    )
    return any(re.search(pattern, normalized) for pattern in patterns)


def _is_reporting_request(message):
    normalized = re.sub(r"\s+", " ", message).strip().lower()
    patterns = (
        r"\b(?:how|where).*(?:report|complain)\b",
        r"\b(?:can|could|help me).*(?:report)\b",
        r"\breport (?:this|the) (?:scam|message)\b",
        r"\bwhere (?:should|can) i complain\b",
    )
    return any(re.search(pattern, normalized) for pattern in patterns)


def _is_analysis_request_only(message):
    normalized = re.sub(r"\s+", " ", message).strip().lower()
    patterns = (
        r"^analyse(?: this)?(?: message)?[?.!]*$",
        r"^analyze(?: this)?(?: message)?[?.!]*$",
        r"^check(?: this)?(?: sms|message|email)?[?.!]*$",
        r"^is this (?:a )?(?:scam|fraudulent|fraud)[?.!]*$",
        r"^detect(?: whether)?(?: this)?(?: is)?(?: fraudulent|fraud|a scam)?[?.!]*$",
    )
    return any(re.match(pattern, normalized) for pattern in patterns)


def _reporting_response(previous_analysis):
    classification = (
        previous_analysis.get("structuredAnalysis")
        if isinstance(previous_analysis, dict)
        else None
    )
    category = classification.get("category") if isinstance(classification, dict) else None
    category_guidance = ""
    if category == "bank_phishing":
        category_guidance = "For bank-related messages, contact 1930 promptly if money was moved and use the bank's official app or number."
    elif category == "financial_fraud":
        category_guidance = "For financial fraud, preserve transaction IDs and contact the bank or UPI provider through official channels immediately."
    elif category == "government_impersonation":
        category_guidance = "For government impersonation claims, verify through the relevant official department before reporting."
    elif category in {"romance_parcel_sextortion", "screen_sharing_scam", "fake_customer_care_scam"}:
        category_guidance = "Preserve messages and evidence, stop contact or remote access where relevant, and use cybercrime reporting channels."

    return {
        "answer": (
            "You have two reporting options.\n\n"
            "**Option A: Report through ScamSense**\n"
            "Use the Report this message action to open the existing Reporting module. "
            "It can prefill the original message, predicted category, conversation ID, and analysis ID. "
            "You review and submit it yourself; ScamSense will not submit it automatically.\n\n"
            "**Option B: Report through an official real-world channel**\n"
            "For cybercrime in India, use https://cybercrime.gov.in/. "
            "For immediate financial cyber fraud, call 1930 as soon as possible. "
            "Bank, UPI, telecom, and government claims should also use verified official channels. "
            f"{category_guidance}\n\n"
            "ScamSense never forwards reports to government authorities."
        ),
        "referencedAnalysis": previous_analysis is not None,
        "offerReportingOptions": True,
    }


def process_message(user_id, conversation_id, request_id, message, mode):
    if not isinstance(message, str) or not message.strip():
        raise InvalidChatRequest("Enter a message before sending.")
    if len(message) > MAX_CHAT_MESSAGE_LENGTH:
        raise InvalidChatRequest(
            f"Messages must be {MAX_CHAT_MESSAGE_LENGTH} characters or fewer."
        )
    if mode not in {"analyze", "ask"}:
        raise InvalidChatRequest("Choose Analyze message or Ask ScamSense AI.")
    try:
        request_id = str(uuid.UUID(request_id))
    except (ValueError, TypeError, AttributeError) as error:
        raise InvalidChatRequest("A valid clientRequestId is required.") from error

    _, reference, conversation = _require_conversation(user_id, conversation_id)
    request_ref, existing_request = _claim_request(reference, request_id)
    if existing_request and existing_request.get("status") == "complete":
        return existing_request["result"]
    if existing_request and existing_request.get("status") == "processing":
        assistant = _existing_assistant(reference, request_id)
        if assistant:
            return _result_from_assistant(assistant)
        raise InvalidChatRequest("This message is already being processed. Try again shortly.")

    _save_user_turn(reference, request_id, message, mode)
    if not conversation.get("title") or conversation.get("title") == "New conversation":
        reference.update({"title": _truncate_title(message)})

    history = _load_recent_messages(reference)
    history = [item for item in history if not (
        item.get("role") == "user" and item.get("content") == message
    )]

    try:
        if _is_normal_conversation(message):
            answer = _normal_conversation_response(message)
            result = {
                "userMessageId": request_id,
                "assistantMessageId": f"{request_id}_assistant",
                "mode": "ask",
                "analysisId": None,
                "classification": None,
                "response": answer,
                "classifierOnlyFallback": False,
            }
            _save_assistant_turn(
                reference,
                request_id,
                answer["answer"],
                "answer",
            )
        elif _is_reporting_request(message):
            previous_analysis = _last_analysis(reference)
            answer = _reporting_response(previous_analysis)
            result = {
                "userMessageId": request_id,
                "assistantMessageId": f"{request_id}_assistant",
                "mode": "ask",
                "analysisId": (
                    previous_analysis.get("analysisId") if previous_analysis else None
                ),
                "classification": (
                    previous_analysis.get("structuredAnalysis")
                    if previous_analysis else None
                ),
                "response": answer,
                "classifierOnlyFallback": False,
            }
            _save_assistant_turn(
                reference,
                request_id,
                answer["answer"],
                "answer",
                previous_analysis,
                answer,
            )
        elif _is_follow_up_question(message):
            previous_analysis = _last_analysis(reference)
            answer = ai_service.answer_question(message, history, previous_analysis)
            result = {
                "userMessageId": request_id,
                "assistantMessageId": f"{request_id}_assistant",
                "mode": "ask",
                "analysisId": (
                    previous_analysis.get("analysisId") if previous_analysis else None
                ),
                "classification": (
                    previous_analysis.get("structuredAnalysis")
                    if previous_analysis else None
                ),
                "response": answer,
                "classifierOnlyFallback": False,
            }
            _save_assistant_turn(
                reference,
                request_id,
                answer["answer"],
                "answer",
                previous_analysis,
                answer,
            )
        elif mode == "analyze" and _is_analysis_request_only(message):
            answer = {
                "answer": (
                    "Please paste the complete suspicious message you want me to analyse. "
                    "I will use the trained classifier and then explain the actual result."
                ),
                "referencedAnalysis": False,
                "offerReportingOptions": False,
            }
            result = {
                "userMessageId": request_id,
                "assistantMessageId": f"{request_id}_assistant",
                "mode": "ask",
                "analysisId": None,
                "classification": None,
                "response": answer,
                "classifierOnlyFallback": False,
            }
            _save_assistant_turn(
                reference,
                request_id,
                answer["answer"],
                "answer",
            )
        elif mode == "analyze":
            classification = detection_service.predict_message(message)
            analysis_id = request_id
            analysis = {
                "analysisId": analysis_id,
                "structuredAnalysis": classification,
            }
            try:
                explanation = ai_service.explain_analysis(message, classification, history)
                response = {
                    "aiAvailable": True,
                    "assessment": explanation["assessment"],
                    "indicators": explanation["indicators"],
                    "explanation": explanation["explanation"],
                    "safetyPrecautions": explanation["safetyPrecautions"],
                    "followUpQuestion": explanation["followUpQuestion"],
                }
                message_type = "analysis"
                content = explanation["explanation"]
                result = {
                    "userMessageId": request_id,
                    "assistantMessageId": f"{request_id}_assistant",
                    "mode": mode,
                    "analysisId": analysis_id,
                    "classification": classification,
                    "response": response,
                    "classifierOnlyFallback": False,
                }
            except ai_service.AIUnavailable as error:
                response = {
                    "aiAvailable": False,
                    "assessment": "Classifier result only — AI explanation unavailable.",
                    "indicators": [],
                    "explanation": (
                        "The classifier analyzed this message, but an AI explanation "
                        "could not be generated. This classifier output is not a guarantee."
                    ),
                    "safetyPrecautions": [classification.get("advice", "")],
                    "followUpQuestion": "",
                    "aiUnavailableReason": str(error),
                }
                message_type = "analysis_classifier_only"
                content = response["explanation"]
                result = {
                    "userMessageId": request_id,
                    "assistantMessageId": f"{request_id}_assistant",
                    "mode": mode,
                    "analysisId": analysis_id,
                    "classification": classification,
                    "response": response,
                    "classifierOnlyFallback": True,
                }
            _save_assistant_turn(
                reference,
                request_id,
                content,
                message_type,
                analysis,
                response,
            )
        else:
            previous_analysis = _last_analysis(reference)
            answer = ai_service.answer_question(message, history, previous_analysis)
            result = {
                "userMessageId": request_id,
                "assistantMessageId": f"{request_id}_assistant",
                "mode": mode,
                "analysisId": (
                    previous_analysis.get("analysisId") if previous_analysis else None
                ),
                "classification": None,
                "response": answer,
                "classifierOnlyFallback": False,
            }
            _save_assistant_turn(
                reference,
                request_id,
                answer["answer"],
                "answer",
                previous_analysis,
                answer,
            )
        _complete_request(request_ref, result)
        return result
    except ai_service.AIUnavailable as error:
        _release_request(request_ref, "AI_UNAVAILABLE")
        raise error
    except Exception:
        _release_request(request_ref, "PROCESSING_FAILED")
        raise


def _result_from_assistant(assistant):
    result = {
        "assistantMessageId": assistant["messageId"],
        "mode": assistant["messageType"],
        "response": assistant.get("response") or {"answer": assistant["content"]},
        "classification": None,
    }
    if assistant["messageType"] in {"analysis", "analysis_classifier_only"}:
        result.update(
            {
                "mode": "analyze",
                "analysisId": assistant["analysisId"],
                "classification": assistant["structuredAnalysis"],
                "response": {
                    "aiAvailable": assistant["messageType"] == "analysis",
                    **(assistant.get("response") or {"explanation": assistant["content"]}),
                },
                "classifierOnlyFallback": (
                    assistant["messageType"] == "analysis_classifier_only"
                ),
            }
        )
    return result


def get_analysis_message(user_id, conversation_id, analysis_id):
    _, reference, _ = _require_conversation(user_id, conversation_id)
    assistant_snapshot = (
        reference.collection("messages")
        .document(f"{analysis_id}_assistant")
        .get()
    )
    if (
        not assistant_snapshot.exists
        or assistant_snapshot.get("analysisId") != analysis_id
        or not isinstance(assistant_snapshot.get("structuredAnalysis"), dict)
    ):
        raise ConversationNotFound
    user_snapshot = reference.collection("messages").document(analysis_id).get()
    if not user_snapshot.exists or user_snapshot.get("role") != "user":
        raise ConversationNotFound
    return {
        "message": user_snapshot.get("content"),
        "classification": assistant_snapshot.get("structuredAnalysis"),
    }


def report_link_for_analysis(user_id, conversation_id, analysis_id, message, description=""):
    analysis = get_analysis_message(user_id, conversation_id, analysis_id)
    if message != analysis["message"]:
        raise InvalidChatRequest(
            "The report message must match the text that was analyzed. Analyze it again to report an edited message."
        )
    classification = analysis["classification"]
    return firebase_service.create_report(
        user_id,
        message,
        classification.get("category"),
        description,
        conversation_id=conversation_id,
        analysis_id=analysis_id,
        model_confidence_percent=classification.get("modelConfidencePercent"),
    )


def valid_conversation_id(conversation_id):
    return (
        isinstance(conversation_id, str)
        and 1 <= len(conversation_id) <= 150
        and re.fullmatch(r"[A-Za-z0-9_-]+", conversation_id) is not None
    )


def valid_analysis_id(analysis_id):
    if not isinstance(analysis_id, str):
        return False
    try:
        return str(uuid.UUID(analysis_id)) == analysis_id
    except ValueError:
        return False
