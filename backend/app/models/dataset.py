from sqlalchemy import Column, String, Integer, DateTime, JSON, ForeignKey, Text
from sqlalchemy.orm import relationship
from datetime import datetime
from ..database import Base
import uuid


class Dataset(Base):
    """Dataset with versioning and metadata"""

    __tablename__ = "datasets"

    id = Column(String, primary_key=True, default=lambda: f"ds_{uuid.uuid4().hex[:12]}")
    project_id = Column(String, ForeignKey("projects.id"), nullable=True)

    # File information
    filename = Column(String, nullable=False)
    file_path = Column(String, nullable=False)  # Path to stored file
    file_hash = Column(String, nullable=False)  # SHA-256 hash
    file_size_bytes = Column(Integer, nullable=False)

    # Version tracking
    version = Column(Integer, default=1)
    parent_dataset_id = Column(String, nullable=True)  # Links to previous version

    # Metadata
    n_rows = Column(Integer, nullable=False)
    n_columns = Column(Integer, nullable=False)
    column_names = Column(JSON, nullable=False)  # List of column names

    # Column type information (inferred and confirmed)
    inferred_types = Column(JSON, nullable=True)  # {column: type}
    confirmed_types = Column(JSON, nullable=True)  # User-confirmed types
    column_metadata = Column(JSON, nullable=True)  # Additional info per column

    # Data quality
    missing_data_summary = Column(JSON, nullable=True)  # {column: n_missing}

    # Context
    description = Column(Text, nullable=True)
    upload_notes = Column(Text, nullable=True)

    # Timestamps
    uploaded_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    project = relationship("Project", back_populates="datasets")
    analyses = relationship("Analysis", back_populates="dataset")

    def to_dict(self, include_preview=False, preview_data=None):
        """Convert to dictionary for API responses"""
        result = {
            "dataset_id": self.id,
            "project_id": self.project_id,
            "filename": self.filename,
            "file_hash": self.file_hash,
            "file_size_bytes": self.file_size_bytes,
            "version": self.version,
            "parent_dataset_id": self.parent_dataset_id,
            "n_rows": self.n_rows,
            "n_columns": self.n_columns,
            "column_names": self.column_names,
            "inferred_types": self.inferred_types,
            "confirmed_types": self.confirmed_types,
            "column_metadata": self.column_metadata,
            "missing_data_summary": self.missing_data_summary,
            "description": self.description,
            "upload_notes": self.upload_notes,
            "uploaded_at": self.uploaded_at.isoformat() if self.uploaded_at else None,
        }

        if include_preview and preview_data is not None:
            result["preview"] = preview_data

        return result
