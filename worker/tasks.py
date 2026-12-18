import os

from celery import Celery

from engine.comparator import compare_documents
from engine.report import generate_report
from engine.risk import calculate_risk

redis_host = os.getenv("REDIS_HOST", "redis")
redis_password = os.environ["REDIS_PASSWORD"]

app = Celery(
    "assayer",
    broker=f"redis://:{redis_password}@{redis_host}:6379/0",
    backend=f"redis://:{redis_password}@{redis_host}:6379/1",
)


@app.task
def process_assay(reference: str, target: str) -> dict:
    findings = compare_documents(reference, target)
    risk = calculate_risk(findings)

    return generate_report(
        {
            "risk": risk,
            "findings": findings,
        }
    )
