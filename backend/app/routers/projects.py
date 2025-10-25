from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List, Optional
from pydantic import BaseModel
from ..database import get_db
from ..models.project import Project
from ..models.dataset import Dataset
from ..utils.auth import verify_api_key
from ..utils.audit import log_operation
from ..services.analysis_suggestions import suggest_analyses, match_analysis_to_study_design

router = APIRouter(prefix="/api/projects", tags=["projects"])


# Pydantic schemas
class VariablesSchema(BaseModel):
    primary_outcome: Optional[str] = None
    independent_variable: Optional[str] = None
    covariates: Optional[List[str]] = None
    confounders: Optional[List[str]] = None


class SampleSchema(BaseModel):
    population: Optional[str] = None
    n_target: Optional[int] = None
    inclusion: Optional[str] = None
    exclusion: Optional[str] = None


class ProjectCreate(BaseModel):
    title: str
    research_question: str
    hypothesis: Optional[str] = None
    study_design: Optional[str] = None
    variables: Optional[VariablesSchema] = None
    sample: Optional[SampleSchema] = None
    analysis_plan: Optional[str] = None
    notes: Optional[str] = None


class ProjectUpdate(BaseModel):
    title: Optional[str] = None
    research_question: Optional[str] = None
    hypothesis: Optional[str] = None
    study_design: Optional[str] = None
    variables: Optional[VariablesSchema] = None
    sample: Optional[SampleSchema] = None
    analysis_plan: Optional[str] = None
    notes: Optional[str] = None


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_project(
    project_data: ProjectCreate,
    db: Session = Depends(get_db),
    api_key: str = Depends(verify_api_key),
):
    """Create a new research project with context"""

    # Convert Pydantic models to dicts
    variables_dict = project_data.variables.dict() if project_data.variables else None
    sample_dict = project_data.sample.dict() if project_data.sample else None

    project = Project(
        title=project_data.title,
        research_question=project_data.research_question,
        hypothesis=project_data.hypothesis,
        study_design=project_data.study_design,
        variables=variables_dict,
        sample=sample_dict,
        analysis_plan=project_data.analysis_plan,
        notes=project_data.notes,
    )

    db.add(project)
    db.commit()
    db.refresh(project)

    # Log operation
    log_operation(
        db=db,
        operation="create_project",
        entity_type="project",
        entity_id=project.id,
        description=f"Created project: {project.title}",
        api_key_used=api_key,
    )

    return {
        **project.to_dict(),
        "suggested_next_steps": [
            "Upload your dataset and link it to this project",
            "I'll suggest appropriate analyses based on your research design",
        ],
    }


@router.get("")
async def list_projects(
    db: Session = Depends(get_db),
    api_key: str = Depends(verify_api_key),
):
    """List all research projects"""
    projects = db.query(Project).order_by(Project.created_at.desc()).all()
    return {"projects": [p.to_dict() for p in projects], "total": len(projects)}


@router.get("/{project_id}")
async def get_project(
    project_id: str,
    db: Session = Depends(get_db),
    api_key: str = Depends(verify_api_key),
):
    """Get project details, context, and linked analyses"""
    project = db.query(Project).filter(Project.id == project_id).first()

    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Project {project_id} not found",
        )

    result = project.to_dict()

    # Add linked datasets
    result["datasets"] = [d.to_dict() for d in project.datasets]

    # Add linked analyses
    result["analyses"] = [a.to_dict() for a in project.analyses]

    return result


@router.put("/{project_id}")
async def update_project(
    project_id: str,
    project_data: ProjectUpdate,
    db: Session = Depends(get_db),
    api_key: str = Depends(verify_api_key),
):
    """Update research context"""
    project = db.query(Project).filter(Project.id == project_id).first()

    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Project {project_id} not found",
        )

    # Update fields if provided
    update_data = project_data.dict(exclude_unset=True)

    # Convert Pydantic models to dicts
    if "variables" in update_data and update_data["variables"]:
        update_data["variables"] = update_data["variables"]
    if "sample" in update_data and update_data["sample"]:
        update_data["sample"] = update_data["sample"]

    for field, value in update_data.items():
        setattr(project, field, value)

    db.commit()
    db.refresh(project)

    # Log operation
    log_operation(
        db=db,
        operation="update_project",
        entity_type="project",
        entity_id=project.id,
        description=f"Updated project: {project.title}",
        metadata={"updated_fields": list(update_data.keys())},
        api_key_used=api_key,
    )

    return project.to_dict()


@router.delete("/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_project(
    project_id: str,
    db: Session = Depends(get_db),
    api_key: str = Depends(verify_api_key),
):
    """Delete a project and all associated data"""
    project = db.query(Project).filter(Project.id == project_id).first()

    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Project {project_id} not found",
        )

    project_title = project.title

    # Log before deletion
    log_operation(
        db=db,
        operation="delete_project",
        entity_type="project",
        entity_id=project.id,
        description=f"Deleted project: {project_title}",
        api_key_used=api_key,
    )

    db.delete(project)
    db.commit()

    return None


@router.post("/{project_id}/suggest-analyses")
async def suggest_analyses_for_project(
    project_id: str,
    dataset_id: Optional[str] = None,
    db: Session = Depends(get_db),
    api_key: str = Depends(verify_api_key),
):
    """
    Get AI-suggested analyses based on project context and dataset

    If dataset_id is not provided, uses the most recently uploaded dataset for this project
    """
    project = db.query(Project).filter(Project.id == project_id).first()

    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Project {project_id} not found",
        )

    # Get dataset
    if dataset_id:
        dataset = db.query(Dataset).filter(Dataset.id == dataset_id).first()
        if not dataset:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Dataset {dataset_id} not found",
            )
    else:
        # Get most recent dataset for this project
        dataset = (
            db.query(Dataset)
            .filter(Dataset.project_id == project_id)
            .order_by(Dataset.uploaded_at.desc())
            .first()
        )

        if not dataset:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"No datasets found for project {project_id}. Please upload a dataset first.",
            )

    # Prepare project context
    project_context = {
        "title": project.title,
        "research_question": project.research_question,
        "hypothesis": project.hypothesis,
        "study_design": project.study_design,
        "variables": project.variables or {},
        "sample": project.sample or {},
    }

    # Prepare dataset metadata
    dataset_metadata = {
        "column_names": dataset.column_names,
        "inferred_types": dataset.inferred_types,
        "confirmed_types": dataset.confirmed_types,
        "n_rows": dataset.n_rows,
        "n_columns": dataset.n_columns,
        "missing_data_summary": dataset.missing_data_summary,
    }

    # Get suggestions
    suggestions = suggest_analyses(
        project_context=project_context,
        dataset_metadata=dataset_metadata,
        confirmed_types=dataset.confirmed_types,
    )

    # Get study-design-specific recommendations
    design_recommendations = []
    if project.study_design:
        design_recommendations = match_analysis_to_study_design(project.study_design)

    return {
        "project_id": project_id,
        "dataset_id": dataset.id,
        "suggested_analyses": suggestions,
        "study_design_recommendations": design_recommendations,
        "message": f"Found {len(suggestions)} suggested analyses based on your research design and data",
    }
