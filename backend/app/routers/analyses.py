"""
Analysis execution endpoints
Run statistical analyses with full reproducibility
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import Dict, Any, Optional
from pydantic import BaseModel
import pandas as pd
import os

from ..database import get_db
from ..models.analysis import Analysis
from ..models.dataset import Dataset
from ..models.project import Project
from ..utils.auth import verify_api_key
from ..utils.audit import log_operation
from ..config import settings
from ..services.statistical_analyses import (
    descriptive_statistics,
    independent_t_test,
    mann_whitney_u,
    chi_square_test,
    get_environment_info,
)

router = APIRouter(prefix="/api/analyses", tags=["analyses"])


# Pydantic schemas
class AnalysisRequest(BaseModel):
    dataset_id: str
    project_id: Optional[str] = None
    analysis_type: str
    title: Optional[str] = None
    description: Optional[str] = None
    parameters: Dict[str, Any]


@router.post("", status_code=status.HTTP_201_CREATED)
async def run_analysis(
    analysis_request: AnalysisRequest,
    db: Session = Depends(get_db),
    api_key: str = Depends(verify_api_key),
):
    """
    Run a statistical analysis with full provenance tracking

    Supported analysis types:
    - descriptive_statistics
    - independent_t_test
    - mann_whitney_u
    - chi_square
    """

    # Get dataset
    dataset = db.query(Dataset).filter(Dataset.id == analysis_request.dataset_id).first()
    if not dataset:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Dataset {analysis_request.dataset_id} not found",
        )

    # Verify project if provided
    project_id = analysis_request.project_id or dataset.project_id
    if project_id:
        project = db.query(Project).filter(Project.id == project_id).first()
        if not project:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Project {project_id} not found",
            )

    # Load dataset
    try:
        if dataset.filename.endswith('.csv'):
            df = pd.read_csv(dataset.file_path)
        else:
            df = pd.read_excel(dataset.file_path)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error loading dataset: {str(e)}",
        )

    # Run analysis
    try:
        analysis_result = _execute_analysis(
            df=df,
            analysis_type=analysis_request.analysis_type,
            parameters=analysis_request.parameters,
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Analysis error: {str(e)}",
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Unexpected error during analysis: {str(e)}",
        )

    # Create analysis record
    analysis = Analysis(
        project_id=project_id,
        dataset_id=dataset.id,
        version=1,
        analysis_type=analysis_request.analysis_type,
        title=analysis_request.title or f"{analysis_request.analysis_type.replace('_', ' ').title()}",
        description=analysis_request.description,
        parameters=analysis_request.parameters,
        results=analysis_result["results"],
        summary=analysis_result.get("summary"),
        dataset_version=dataset.version,
        dataset_hash=dataset.file_hash,
        code_used=analysis_result.get("code", ""),
        environment=analysis_result.get("environment", {}),
        random_seed=analysis_result.get("random_seed"),
        n_observations_used=analysis_result.get("n_observations_used", len(df)),
        n_excluded=analysis_result.get("n_excluded", 0),
        exclusion_criteria=analysis_result.get("exclusion_criteria"),
        transformations_applied=analysis_result.get("transformations_applied"),
        assumptions_checked=analysis_result.get("assumptions_checked"),
        warnings=analysis_result.get("warnings"),
        effect_sizes=analysis_result.get("results", {}).get("effect_size"),
        runtime_seconds=analysis_result.get("runtime_seconds"),
    )

    db.add(analysis)
    db.commit()
    db.refresh(analysis)

    # Log operation
    log_operation(
        db=db,
        operation="run_analysis",
        entity_type="analysis",
        entity_id=analysis.id,
        description=f"Ran {analysis_request.analysis_type} analysis",
        metadata={
            "analysis_type": analysis_request.analysis_type,
            "dataset_id": dataset.id,
            "project_id": project_id,
        },
        api_key_used=api_key,
    )

    return {
        **analysis.to_dict(include_code=True),
        "message": "Analysis completed successfully",
    }


def _execute_analysis(df: pd.DataFrame, analysis_type: str, parameters: Dict[str, Any]) -> Dict[str, Any]:
    """Execute the appropriate analysis based on type"""

    random_seed = parameters.pop("random_seed", settings.default_random_seed)
    alpha = parameters.pop("alpha", settings.default_alpha)

    if analysis_type == "descriptive_statistics":
        return descriptive_statistics(
            df=df,
            random_seed=random_seed,
            **parameters,
        )

    elif analysis_type == "independent_t_test":
        return independent_t_test(
            df=df,
            alpha=alpha,
            random_seed=random_seed,
            **parameters,
        )

    elif analysis_type == "mann_whitney_u":
        return mann_whitney_u(
            df=df,
            alpha=alpha,
            random_seed=random_seed,
            **parameters,
        )

    elif analysis_type == "chi_square" or analysis_type == "chi_square_test":
        return chi_square_test(
            df=df,
            alpha=alpha,
            random_seed=random_seed,
            **parameters,
        )

    else:
        raise ValueError(f"Unsupported analysis type: {analysis_type}")


@router.get("")
async def list_analyses(
    project_id: Optional[str] = None,
    dataset_id: Optional[str] = None,
    analysis_type: Optional[str] = None,
    db: Session = Depends(get_db),
    api_key: str = Depends(verify_api_key),
):
    """List all analyses with optional filtering"""
    query = db.query(Analysis)

    if project_id:
        query = query.filter(Analysis.project_id == project_id)
    if dataset_id:
        query = query.filter(Analysis.dataset_id == dataset_id)
    if analysis_type:
        query = query.filter(Analysis.analysis_type == analysis_type)

    analyses = query.order_by(Analysis.created_at.desc()).all()

    return {
        "analyses": [a.to_dict() for a in analyses],
        "total": len(analyses),
    }


@router.get("/{analysis_id}")
async def get_analysis(
    analysis_id: str,
    include_code: bool = False,
    db: Session = Depends(get_db),
    api_key: str = Depends(verify_api_key),
):
    """Get detailed analysis results"""
    analysis = db.query(Analysis).filter(Analysis.id == analysis_id).first()

    if not analysis:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Analysis {analysis_id} not found",
        )

    return analysis.to_dict(include_code=include_code)


@router.get("/{analysis_id}/provenance")
async def get_analysis_provenance(
    analysis_id: str,
    db: Session = Depends(get_db),
    api_key: str = Depends(verify_api_key),
):
    """Get complete reproducibility metadata"""
    analysis = db.query(Analysis).filter(Analysis.id == analysis_id).first()

    if not analysis:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Analysis {analysis_id} not found",
        )

    return analysis.to_provenance_dict()


@router.get("/{analysis_id}/code")
async def get_analysis_code(
    analysis_id: str,
    db: Session = Depends(get_db),
    api_key: str = Depends(verify_api_key),
):
    """Get standalone Python code to reproduce this analysis"""
    analysis = db.query(Analysis).filter(Analysis.id == analysis_id).first()

    if not analysis:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Analysis {analysis_id} not found",
        )

    # Get dataset info
    dataset = db.query(Dataset).filter(Dataset.id == analysis.dataset_id).first()

    header = f"""# Reproducible Analysis Script
# Analysis ID: {analysis.id}
# Analysis Type: {analysis.analysis_type}
# Generated: {analysis.created_at.isoformat() if analysis.created_at else 'unknown'}
# Dataset: {dataset.filename if dataset else 'unknown'} (version {analysis.dataset_version})
# Dataset SHA-256: {analysis.dataset_hash}

# Environment:
# Python: {analysis.environment.get('python_version', 'unknown')}
# Packages: {analysis.environment.get('packages', {})}

"""

    full_code = header + analysis.code_used

    return {
        "analysis_id": analysis.id,
        "code": full_code,
        "language": "python",
        "environment": analysis.environment,
    }


@router.delete("/{analysis_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_analysis(
    analysis_id: str,
    db: Session = Depends(get_db),
    api_key: str = Depends(verify_api_key),
):
    """Delete an analysis"""
    analysis = db.query(Analysis).filter(Analysis.id == analysis_id).first()

    if not analysis:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Analysis {analysis_id} not found",
        )

    analysis_type = analysis.analysis_type

    # Log before deletion
    log_operation(
        db=db,
        operation="delete_analysis",
        entity_type="analysis",
        entity_id=analysis.id,
        description=f"Deleted {analysis_type} analysis",
        api_key_used=api_key,
    )

    db.delete(analysis)
    db.commit()

    return None
