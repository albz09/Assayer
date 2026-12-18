def calculate_risk(findings: list[dict]) -> str:
    levels = {finding.get("risk") for finding in findings}

    if "HIGH" in levels:
        return "HIGH"
    if "MEDIUM" in levels:
        return "MEDIUM"
    return "LOW"
