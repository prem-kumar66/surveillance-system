"""
Interpretation Engine: converts raw event dicts (from detectors) into
human-readable interpretations. Implemented as a rules table so new
event types can be added without changing core logic.
"""

INTERPRETATION_RULES = {
    "intrusion": lambda e: "Unauthorized Access Detected",
    "loitering": lambda e: "Suspicious Loitering Detected",
    "fall": lambda e: "Possible Medical Emergency Detected",
}

# Severity used for dashboard color-coding
SEVERITY = {
    "intrusion": "high",
    "loitering": "medium",
    "fall": "critical",
}


class InterpretationEngine:
    """Stateless mapping from raw_event -> alert dict."""

    @staticmethod
    def interpret(raw_event: dict) -> dict:
        event_type = raw_event["type"]
        rule = INTERPRETATION_RULES.get(event_type, lambda e: "Unknown Event Detected")

        return {
            "event_type": event_type,
            "interpretation": rule(raw_event),
            "severity": SEVERITY.get(event_type, "low"),
            "track_id": raw_event.get("track_id"),
            "zone_id": raw_event.get("zone_id"),
            "raw": raw_event,
        }
