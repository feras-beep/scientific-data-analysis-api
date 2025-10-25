from sqlalchemy import Column, String, Integer, Float, DateTime, JSON, ForeignKey, Text
from sqlalchemy.orm import relationship
from datetime import datetime
from ..database import Base
import uuid


class Analysis(Base):
    """Analysis with full provenance and reproducibility metadata"""

    __tablename__ = "analyses"

    id = Column(String, primary_key=True, default=lambda: f"an_{uuid.uuid4().hex[:12]}")
    project_id = Column(String, ForeignKey("projects.id"), nullable=True)
    dataset_id = Column(String, ForeignKey("datasets.id"), nullable=False)

    # Version tracking
    version = Column(Integer, default=1)
    parent_analysis_id = Column(String, nullable=True)  # For re-runs with different parameters

    # Analysis details
    analysis_type = Column(String, nullable=False)  # t_test, anova, regression, etc.
    title = Column(String, nullable=True)
    description = Column(Text, nullable=True)

    # Parameters used
    parameters = Column(JSON, nullable=False)  # Analysis-specific parameters

    # Results
    results = Column(JSON, nullable=False)  # Statistical results
    summary = Column(Text, nullable=True)  # Human-readable summary

    # Reproducibility metadata
    dataset_version = Column(Integer, nullable=False)
    dataset_hash = Column(String, nullable=False)
    code_used = Column(Text, nullable=False)  # Python code that generated this
    environment = Column(JSON, nullable=False)  # {python_version, packages}
    random_seed = Column(Integer, nullable=True)

    # Data processing
    n_observations_used = Column(Integer, nullable=False)
    n_excluded = Column(Integer, default=0)
    exclusion_criteria = Column(Text, nullable=True)
    transformations_applied = Column(JSON, nullable=True)  # Log, standardization, etc.

    # Statistical metadata
    assumptions_checked = Column(JSON, nullable=True)  # {assumption: result}
    warnings = Column(JSON, nullable=True)  # Statistical warnings
    effect_sizes = Column(JSON, nullable=True)  # Cohen's d, odds ratios, etc.

    # Visualizations
    visualization_paths = Column(JSON, nullable=True)  # Paths to generated charts

    # Performance
    runtime_seconds = Column(Float, nullable=True)

    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    project = relationship("Project", back_populates="analyses")
    dataset = relationship("Dataset", back_populates="analyses")

    def to_dict(self, include_code=False, include_visualizations=False):
        """Convert to dictionary for API responses"""
        result = {
            "analysis_id": self.id,
            "project_id": self.project_id,
            "dataset_id": self.dataset_id,
            "version": self.version,
            "parent_analysis_id": self.parent_analysis_id,
            "analysis_type": self.analysis_type,
            "title": self.title,
            "description": self.description,
            "parameters": self.parameters,
            "results": self.results,
            "summary": self.summary,
            "dataset_version": self.dataset_version,
            "dataset_hash": self.dataset_hash,
            "environment": self.environment,
            "random_seed": self.random_seed,
            "n_observations_used": self.n_observations_used,
            "n_excluded": self.n_excluded,
            "exclusion_criteria": self.exclusion_criteria,
            "transformations_applied": self.transformations_applied,
            "assumptions_checked": self.assumptions_checked,
            "warnings": self.warnings,
            "effect_sizes": self.effect_sizes,
            "runtime_seconds": self.runtime_seconds,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }

        if include_code:
            result["code_used"] = self.code_used

        if include_visualizations:
            result["visualization_paths"] = self.visualization_paths

        return result

    def to_provenance_dict(self):
        """Full provenance metadata for reproducibility"""
        return {
            "analysis_id": self.id,
            "version": self.version,
            "timestamp": self.created_at.isoformat() if self.created_at else None,
            "dataset_id": self.dataset_id,
            "dataset_version": self.dataset_version,
            "dataset_hash": self.dataset_hash,
            "project_id": self.project_id,
            "analysis_type": self.analysis_type,
            "parameters": self.parameters,
            "code_used": self.code_used,
            "environment": self.environment,
            "random_seed": self.random_seed,
            "n_observations_used": self.n_observations_used,
            "n_excluded": self.n_excluded,
            "exclusion_criteria": self.exclusion_criteria,
            "transformations_applied": self.transformations_applied,
            "runtime_seconds": self.runtime_seconds,
        }
