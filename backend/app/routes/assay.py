import io
import json
import os
import re
import tempfile
import uuid
from difflib import SequenceMatcher
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from fastapi.responses import Response

from app.security.dependencies import current_user

router = APIRouter(prefix="/assay", tags=["Assay Engine"])

MAX_UPLOAD_BYTES = 100 * 1024 * 1024
ALLOWED_EXTENSIONS = {".pdf", ".txt", ".md"}


def extract_text(filename: str, data: bytes) -> str:
    extension = os.path.splitext(filename.lower())[1]

    if extension == ".pdf":
        from pypdf import PdfReader

        reader = PdfReader(io.BytesIO(data))
        return "\n".join(
            page.extract_text() or "" for page in reader.pages
        )

    if extension in {".txt", ".md"}:
        return data.decode("utf-8", errors="replace")

    raise HTTPException(
        status_code=400,
        detail="Only PDF, TXT and Markdown files are supported.",
    )


def normalise_line(line: str) -> str:
    line = line.strip()
    line = re.sub(r"\s+", " ", line)
    line = re.sub(r"[^A-Za-z0-9$%.,:/()-]", "", line)
    return line.lower()


def is_substantive(line: str) -> bool:
    clean = normalise_line(line)
    return len(clean) >= 12 and any(char.isalnum() for char in clean)


def compare_documents(reference_text: str, target_text: str) -> dict:
    reference_lines = [
        line for line in reference_text.splitlines() if is_substantive(line)
    ]
    target_lines = [
        line for line in target_text.splitlines() if is_substantive(line)
    ]

    matcher = SequenceMatcher(
        None,
        [normalise_line(line) for line in reference_lines],
        [normalise_line(line) for line in target_lines],
    )

    missing = []
    altered = []

    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag in {"delete", "replace"}:
            for reference_line in reference_lines[i1:i2]:
                missing.append(
                    {
                        "type": "OMITTED_CLAUSE",
                        "reference_text": reference_line.strip(),
                    }
                )

        if tag == "replace":
            for index, reference_line in enumerate(reference_lines[i1:i2]):
                target_line = (
                    target_lines[j1 + index]
                    if j1 + index < j2
                    else ""
                )

                reference_numbers = re.findall(
                    r"\d+(?:\.\d+)?", reference_line
                )
                target_numbers = re.findall(
                    r"\d+(?:\.\d+)?", target_line
                )

                if reference_numbers and reference_numbers != target_numbers:
                    altered.append(
                        {
                            "type": "ALTERED_FIGURE",
                            "reference_text": reference_line.strip(),
                            "target_text": target_line.strip(),
                            "reference_values": reference_numbers,
                            "target_values": target_numbers,
                        }
                    )

    similarity = matcher.ratio()
    difference = round((1 - similarity) * 100, 2)

    if difference >= 40 or len(missing) >= 10:
        risk = "HIGH"
    elif difference >= 15 or missing:
        risk = "MEDIUM"
    else:
        risk = "LOW"

    return {
        "assay_id": str(uuid.uuid4()),
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "reference_lines": len(reference_lines),
        "target_lines": len(target_lines),
        "similarity_percent": round(similarity * 100, 2),
        "difference_percent": difference,
        "risk_level": risk,
        "omitted_clauses": missing,
        "altered_figures": altered,
        "summary": {
            "omissions": len(missing),
            "figure_changes": len(altered),
        },
    }


def validate_upload(file: UploadFile) -> tuple[str, bytes]:
    filename = os.path.basename(file.filename or "")
    extension = os.path.splitext(filename.lower())[1]

    if extension not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail="Only PDF, TXT and Markdown files are supported.",
        )

    data = file.file.read(MAX_UPLOAD_BYTES + 1)

    if len(data) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="File exceeds 100MB limit.")

    if not data:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")

    return filename, data


@router.post("/compare")
async def compare(
    reference: UploadFile = File(...),
    target: UploadFile = File(...),
    user: dict = Depends(current_user),
):
    reference_name, reference_data = validate_upload(reference)
    target_name, target_data = validate_upload(target)

    reference_text = extract_text(reference_name, reference_data)
    target_text = extract_text(target_name, target_data)

    report = compare_documents(reference_text, target_text)
    report["reference_document"] = reference_name
    report["target_document"] = target_name

    # Zero-persistence: plaintext and extracted vectors are discarded here.
    del reference_data
    del target_data
    del reference_text
    del target_text

    return report


@router.post("/report")
async def downloadable_report(
    reference: UploadFile = File(...),
    target: UploadFile = File(...),
    user: dict = Depends(current_user),
):
    report = await compare(reference, target, user)

    filename = f"assayer-delta-report-{report['assay_id']}.json"
    content = json.dumps(report, indent=2)

    return Response(
        content=content,
        media_type="application/json",
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"'
        },
    )
