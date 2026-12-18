import os
import uuid

from fastapi import (
    APIRouter,
    Depends,
    File,
    Form,
    HTTPException,
    UploadFile,
)
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.legal import LegalDocument
from app.security.dependencies import admin_required, current_user

router = APIRouter(prefix="/library", tags=["Legal Library"])

LIBRARY_DIR = "/storage/legal-library"
ALLOWED_EXTENSIONS = {".pdf", ".doc", ".docx", ".txt", ".md"}
MAX_UPLOAD_BYTES = 100 * 1024 * 1024


@router.get("")
def list_documents(user: dict = Depends(current_user)):
    documents = LegalDocument.__table__
    return []


@router.get("/documents")
def list_all(
    user: dict = Depends(current_user),
    db: Session = Depends(get_db),
):
    return [
        {
            "id": document.id,
            "title": document.title,
            "filename": document.filename,
            "category": document.category,
            "uploaded_by": document.uploaded_by,
            "created_at": document.created_at.isoformat(),
        }
        for document in db.query(LegalDocument).all()
    ]


@router.post("/documents")
def upload_document(
    file: UploadFile = File(...),
    title: str = Form(""),
    category: str = Form("General"),
    user: dict = Depends(current_user),
    db: Session = Depends(get_db),
):
    original_name = os.path.basename(file.filename or "")
    extension = os.path.splitext(original_name.lower())[1]

    if extension not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail="Allowed file types: PDF, DOC, DOCX, TXT, MD.",
        )

    data = file.file.read(MAX_UPLOAD_BYTES + 1)

    if len(data) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="File exceeds 100MB.")

    if not data:
        raise HTTPException(status_code=400, detail="File is empty.")

    os.makedirs(LIBRARY_DIR, exist_ok=True)

    stored_name = f"{uuid.uuid4()}_{original_name}"
    path = os.path.join(LIBRARY_DIR, stored_name)

    with open(path, "wb") as output:
        output.write(data)

    document = LegalDocument(
        title=title.strip() or original_name,
        filename=stored_name,
        category=category.strip() or "General",
        uploaded_by=user["sub"],
    )

    db.add(document)
    db.commit()
    db.refresh(document)

    return {"message": "Document uploaded", "id": document.id}


@router.get("/documents/{document_id}/download")
def download_document(
    document_id: int,
    user: dict = Depends(current_user),
    db: Session = Depends(get_db),
):
    document = (
        db.query(LegalDocument)
        .filter(LegalDocument.id == document_id)
        .first()
    )

    if not document:
        raise HTTPException(status_code=404, detail="Document not found")

    path = os.path.join(LIBRARY_DIR, document.filename)

    if not os.path.exists(path):
        raise HTTPException(status_code=404, detail="File not found")

    original_name = document.filename
    extension = os.path.splitext(original_name)[1]

    return FileResponse(
        path,
        filename=f"{document.title}{extension}",
        media_type="application/octet-stream",
    )


@router.delete("/documents/{document_id}")
def delete_document(
    document_id: int,
    admin: dict = Depends(admin_required),
    db: Session = Depends(get_db),
):
    document = (
        db.query(LegalDocument)
        .filter(LegalDocument.id == document_id)
        .first()
    )

    if not document:
        raise HTTPException(status_code=404, detail="Document not found")

    path = os.path.join(LIBRARY_DIR, document.filename)

    if os.path.exists(path):
        os.remove(path)

    db.delete(document)
    db.commit()

    return {"message": "Document deleted"}
