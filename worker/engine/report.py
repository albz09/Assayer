from datetime import datetime, timezone


def generate_report(data: dict) -> dict:
    return {
        "generated": datetime.now(timezone.utc).isoformat(),
        "risk": data["risk"],
        "findings": data["findings"],
    }
