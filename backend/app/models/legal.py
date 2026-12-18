from datetime import datetime

from sqlalchemy import Column, DateTime, Integer, String

from app.database import Base


class LegalDocument(Base):
    __tablename__ = "legal_documents"

    id = Column(Integer, primary_key=True)
    title = Column(String(255), nullable=False)
    filename = Column(String(255), nullable=False)
    category = Column(String(100), default="General")
    uploaded_by = Column(String(100))
    created_at = Column(DateTime, default=datetime.utcnow)
