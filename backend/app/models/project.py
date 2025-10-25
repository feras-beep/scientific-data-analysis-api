from sqlalchemy import Column, String, Text, DateTime, JSON
from sqlalchemy.orm import relationship
from datetime import datetime
from ..database import Base
import uuid


class Project(Base):
    """Research project with context and methodology"""

    __tablename__ = "projects"

    id = Column(String, primary_key=True, default=lambda: f"proj_{uuid.uuid4().hex[:12]}")
    title = Column(String, nullable=False)
    research_question = Column(Text, nullable=False)
    hypothesis = Column(Text, nullable=True)
    study_design = Column(String, nullable=True)  # RCT, observational, cohort, etc.

    # Variables as JSON
    variables = Column(JSON, nullable=True)  # {primary_outcome, independent_variable, covariates, confounders}

    # Sample information as JSON
    sample = Column(JSON, nullable=True)  # {population, n_target, inclusion, exclusion}

    # Additional context
    analysis_plan = Column(Text, nullable=True)
    notes = Column(Text, nullable=True)

    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    datasets = relationship("Dataset", back_populates="project", cascade="all, delete-orphan")
    analyses = relationship("Analysis", back_populates="project", cascade="all, delete-orphan")

    def to_dict(self):
        """Convert to dictionary for API responses"""
        return {
            "project_id": self.id,
            "title": self.title,
            "research_question": self.research_question,
            "hypothesis": self.hypothesis,
            "study_design": self.study_design,
            "variables": self.variables,
            "sample": self.sample,
            "analysis_plan": self.analysis_plan,
            "notes": self.notes,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
