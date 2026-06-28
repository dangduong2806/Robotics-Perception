class VlmIntentClassifier:
    """
    Simulated VLM Intent Classifier.
    Translates raw natural language chats into structured autonomy intents.
    Could be extended to call external VLM APIs (e.g. Qwen2.5-VL) in production.
    """
    @staticmethod
    def classify(message: str) -> dict:
        msg = message.lower()
        intent = {"target": None, "mode": "explore", "question": None}

        if "phòng" in msg or "phong" in msg or "door" in msg or "cửa" in msg:
            intent["target"] = "door"
            intent["mode"] = "navigate"
        elif "hành lang" in msg or "hanh lang" in msg or "explore" in msg:
            intent["target"] = None
            intent["mode"] = "explore"
        elif "người" in msg or "nguoi" in msg or "person" in msg:
            intent["target"] = "person"
            intent["mode"] = "navigate"
        elif "dừng" in msg or "stop" in msg:
            intent["target"] = None
            intent["mode"] = "stop"
        else:
            intent["target"] = "unknown"
            intent["mode"] = "explore"
            intent["question"] = message
            
        return intent
