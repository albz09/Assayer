from difflib import SequenceMatcher


def compare_documents(reference: str, target: str) -> list[dict]:
    similarity = SequenceMatcher(None, reference, target).ratio()
    difference = round((1 - similarity) * 100, 2)

    if difference > 40:
        risk = "HIGH"
        message = "Major document differences detected"
    elif difference > 15:
        risk = "MEDIUM"
        message = "Moderate document changes detected"
    else:
        risk = "LOW"
        message = "Minor differences detected"

    return [
        {
            "risk": risk,
            "message": message,
            "difference_percent": difference,
        }
    ]
