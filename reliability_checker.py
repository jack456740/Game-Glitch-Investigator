def get_reliability_message(confidence: float):
    """Map confidence score to a human-readable reliability message."""
    if confidence >= 0.85:
        return "High reliability: safe to apply with a quick code review."
    if confidence >= 0.65:
        return "Medium reliability: validate with tests before applying."
    return "Low reliability: investigate manually before applying any fix."
