from datetime import datetime

from sqlalchemy import Column, DateTime, Integer, String

from app.database import Base


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True)
    username = Column(String(100))
    action = Column(String(255))
    ip_address = Column(String(100))
    status = Column(String(50))
    created_at = Column(DateTime, default=datetime.utcnow)
