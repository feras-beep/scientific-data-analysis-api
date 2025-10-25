from sqlalchemy import Column, String, DateTime, JSON, Text
from datetime import datetime
from ..database import Base
import uuid


class AuditLog(Base):
    """Append-only audit trail for all operations"""

    __tablename__ = "audit_logs"

    id = Column(String, primary_key=True, default=lambda: f"log_{uuid.uuid4().hex[:12]}")

    # Operation details
    operation = Column(String, nullable=False)  # upload_dataset, run_analysis, create_project, etc.
    entity_type = Column(String, nullable=False)  # project, dataset, analysis
    entity_id = Column(String, nullable=False)

    # Operation details (renamed from metadata to avoid SQLAlchemy conflict)
    operation_metadata = Column(JSON, nullable=True)  # Operation-specific details
    user_id = Column(String, nullable=True)  # For multi-user systems
    api_key_used = Column(String, nullable=True)  # Which API key was used

    # Context
    description = Column(Text, nullable=True)
    status = Column(String, default="success")  # success, failed, warning

    # Timestamp
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)

    def to_dict(self):
        """Convert to dictionary for API responses"""
        return {
            "log_id": self.id,
            "operation": self.operation,
            "entity_type": self.entity_type,
            "entity_id": self.entity_id,
            "metadata": self.operation_metadata,
            "user_id": self.user_id,
            "description": self.description,
            "status": self.status,
            "timestamp": self.timestamp.isoformat() if self.timestamp else None,
        }
