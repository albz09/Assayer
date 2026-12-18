import io
import json
import os
import re
import tempfile
import uuid
from difflib import SequenceMatcher
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, File, HTTPException, Request, UploadFile
from fastapi.responses import Response

from sqlalchemy.orm import Session

from app.database import get_db
from app.models.audit import AuditLog
from app.security.dependencies import current_user

router = APIRouter(prefix="/assay", tags=["Assay Engine"])

MAX_UPLOAD_BYTES = 100 * 1024 * 1024
ALLOWED_EXTENSIONS = {".pdf", ".txt", ".md"}


MAX_OCR_PAGES = 30


def ocr_pdf(data: bytes) -> str:
    import pypdfium2 as pdfium
    import pytesseract

    pdf = pdfium.PdfDocument(data)
    try:
        try:
            pdf.init_forms()
        except Exception:
            pass
        if len(pdf) > MAX_OCR_PAGES:
            raise HTTPException(
                status_code=413,
                detail=f"Scanned PDFs are limited to {MAX_OCR_PAGES} pages.",
            )
        parts = []
        for index in range(len(pdf)):
            image = pdf[index].render(scale=3).to_pil()
            parts.append(pytesseract.image_to_string(image, config="--psm 6"))
        return "\n".join(parts)
    finally:
        pdf.close()


def extract_text(filename: str, data: bytes) -> str:
    extension = os.path.splitext(filename.lower())[1]

    if extension == ".pdf":
        from pypdf import PdfReader

        reader = PdfReader(io.BytesIO(data))
        text = "\n".join(
            page.extract_text() or "" for page in reader.pages
        )
        if len(substantive_lines(text)) >= MIN_LINES:
            return text
        return ocr_pdf(data)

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


MIN_LINES = 3


def substantive_lines(text: str) -> list[str]:
    return [line for line in text.splitlines() if is_substantive(line)]


def require_text(text: str, role: str, filename: str) -> None:
    if len(substantive_lines(text)) < MIN_LINES:
        raise HTTPException(
            status_code=422,
            detail=(
                f"The {role} document ({filename}) has no extractable text. "
                "It may be a scanned image or a form-field PDF. "
                "Flatten it or run OCR, then try again."
            ),
        )


try:
    from rapidfuzz import fuzz as _fuzz

    def line_ratio(a: str, b: str) -> float:
        return _fuzz.ratio(a, b) / 100
except ImportError:
    def line_ratio(a: str, b: str) -> float:
        return SequenceMatcher(None, a, b).ratio()


FUZZY_THRESHOLD = 0.85
NUMBER_RE = re.compile(r"\d+(?:\.\d+)?")
BOILERPLATE_RE = re.compile(
    r"\u00a9|all rights reserved|\bpage\s*\d*\s*(?:of|/)\s*\d+|^\s*[A-Za-z]{0,2}\d{8,}\b",
    re.I,
)


def is_noise(line: str) -> bool:
    if BOILERPLATE_RE.search(line):
        return True
    compact = re.sub(r"\s+", "", line)
    if not compact:
        return True
    if any(ch.isdigit() for ch in compact):
        return False
    letters = sum(ch.isalpha() for ch in compact)
    return letters / len(compact) < 0.5


def numbers_compatible(ref: list, tgt: list, ratio: float) -> bool:
    if ref == tgt:
        return True
    if ratio >= 0.9:
        remaining = list(tgt)
        for n in ref:
            if n in remaining:
                remaining.remove(n)
            else:
                return False
        return True
    return False


def compare_documents(reference_text: str, target_text: str, fuzzy: bool = True) -> dict:
    reference_lines = substantive_lines(reference_text)
    target_lines = substantive_lines(target_text)
    if fuzzy:
        reference_lines = [l for l in reference_lines if not is_noise(l)]
        target_lines = [l for l in target_lines if not is_noise(l)]

    ref_norm = [normalise_line(l) for l in reference_lines]
    tgt_norm = [normalise_line(l) for l in target_lines]

    matcher = SequenceMatcher(None, ref_norm, tgt_norm, autojunk=False)
    matched = {}
    used = set()
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag == "equal":
            for k in range(i2 - i1):
                matched[i1 + k] = (j1 + k, 1.0)
                used.add(j1 + k)

    if fuzzy:
        for i in range(len(reference_lines)):
            if i in matched:
                continue
            best_j, best_r = None, 0.0
            for j in range(len(target_lines)):
                if j in used:
                    continue
                r = line_ratio(ref_norm[i], tgt_norm[j])
                if r > best_r:
                    best_j, best_r = j, r
            if best_j is not None and best_r >= FUZZY_THRESHOLD:
                matched[i] = (best_j, best_r)
                used.add(best_j)

    missing = []
    altered = []
    variations = []
    for i, line in enumerate(reference_lines):
        if i not in matched:
            missing.append({"type": "OMITTED_CLAUSE", "reference_text": line.strip()})
            continue
        j, r = matched[i]
        if r >= 1.0:
            continue
        target_line = target_lines[j]
        rn = NUMBER_RE.findall(line)
        tn = NUMBER_RE.findall(target_line)
        if rn and not numbers_compatible(rn, tn, r):
            altered.append(
                {
                    "type": "ALTERED_FIGURE",
                    "reference_text": line.strip(),
                    "target_text": target_line.strip(),
                    "reference_values": rn,
                    "target_values": tn,
                }
            )
        else:
            variations.append(
                {
                    "type": "WORDING_VARIATION",
                    "reference_text": line.strip(),
                    "target_text": target_line.strip(),
                    "match_percent": round(r * 100, 1),
                }
            )

    total = len(reference_lines) + len(target_lines)
    similarity = (2 * sum(r for _, r in matched.values()) / total) if total else 1.0
    difference = round((1 - similarity) * 100, 2)

    if difference >= 40 or len(missing) >= 10:
        risk = "HIGH"
    elif difference >= 15 or missing or altered:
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
        "wording_variations": variations,
        "summary": {
            "omissions": len(missing),
            "figure_changes": len(altered),
            "wording_variations": len(variations),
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


def client_ip(request: Request) -> str:
    ip = (
        request.headers.get("cf-connecting-ip")
        or request.headers.get("x-real-ip")
        or (request.client.host if request.client else "")
    )
    return ip[:100]


def log_assay(
    db: Session,
    request: Request,
    user: dict,
    status: str,
    action: str = "Assay run",
) -> None:
    try:
        username = user.get("username") or user.get("sub") or "unknown"
        db.add(
            AuditLog(
                username=str(username)[:100],
                action=action[:255],
                ip_address=client_ip(request),
                status=status[:50],
            )
        )
        db.commit()
    except Exception:
        db.rollback()


@router.post("/compare")
async def compare(
    request: Request,
    reference: UploadFile = File(...),
    target: UploadFile = File(...),
    user: dict = Depends(current_user),
    db: Session = Depends(get_db),
):
    try:
        reference_name, reference_data = validate_upload(reference)
        target_name, target_data = validate_upload(target)

        reference_text = extract_text(reference_name, reference_data)
        target_text = extract_text(target_name, target_data)

        require_text(reference_text, "reference", reference_name)
        require_text(target_text, "target", target_name)

        report = compare_documents(reference_text, target_text)
        report["reference_document"] = reference_name
        report["target_document"] = target_name
    except HTTPException as exc:
        log_assay(db, request, user, f"FAILED {exc.status_code}")
        raise
    except Exception:
        log_assay(db, request, user, "FAILED 500")
        raise

    # Zero-persistence: plaintext and extracted text are discarded here.
    del reference_data
    del target_data
    del reference_text
    del target_text

    log_assay(
        db,
        request,
        user,
        "SUCCESS",
        f"Assay run ({report['risk_level']})",
    )
    return report


@router.post("/report")
async def downloadable_report(
    request: Request,
    reference: UploadFile = File(...),
    target: UploadFile = File(...),
    user: dict = Depends(current_user),
    db: Session = Depends(get_db),
):
    report = await compare(request, reference, target, user, db)

    filename = f"assayer-delta-report-{report['assay_id']}.json"
    content = json.dumps(report, indent=2)

    return Response(
        content=content,
        media_type="application/json",
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"'
        },
    )
