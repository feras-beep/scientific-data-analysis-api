"""
Dataset management endpoints
Handles upload, versioning, and metadata management
"""

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, status
from sqlalchemy.orm import Session
from typing import List, Optional
from pydantic import BaseModel
import hashlib
import os
import shutil
import pandas as pd

from ..database import get_db
from ..models.dataset import Dataset
from ..models.project import Project
from ..utils.auth import verify_api_key
from ..utils.audit import log_operation
from ..config import settings

router = APIRouter(prefix="/api/datasets", tags=["datasets"])


# Pydantic schemas
class DatasetResponse(BaseModel):
    dataset_id: str
    filename: str
    n_rows: int
    n_columns: int
    file_hash: str


class DatasetLinkRequest(BaseModel):
    project_id: str


def calculate_file_hash(file_path: str) -> str:
    """Calculate SHA-256 hash of a file"""
    sha256_hash = hashlib.sha256()
    with open(file_path, "rb") as f:
        for byte_block in iter(lambda: f.read(4096), b""):
            sha256_hash.update(byte_block)
    return sha256_hash.hexdigest()


def infer_column_types(df: pd.DataFrame) -> dict:
    """Infer data types for each column"""
    type_mapping = {}

    for col in df.columns:
        # Skip if all null
        if df[col].isna().all():
            type_mapping[col] = "unknown"
            continue

        # Check for numeric
        if pd.api.types.is_numeric_dtype(df[col]):
            # Distinguish between continuous and categorical
            n_unique = df[col].nunique()
            if n_unique <= 10 and df[col].dtype in ['int64', 'int32']:
                type_mapping[col] = "categorical_numeric"
            else:
                type_mapping[col] = "numeric"
        # Check for datetime
        elif pd.api.types.is_datetime64_any_dtype(df[col]):
            type_mapping[col] = "datetime"
        # Check for boolean
        elif pd.api.types.is_bool_dtype(df[col]):
            type_mapping[col] = "boolean"
        # Check for object/string
        else:
            n_unique = df[col].nunique()
            total = len(df[col].dropna())

            # If low cardinality, likely categorical
            if n_unique <= 20 or (n_unique / total < 0.05):
                type_mapping[col] = "categorical"
            else:
                type_mapping[col] = "text"

    return type_mapping


def calculate_missing_data(df: pd.DataFrame) -> dict:
    """Calculate missing data summary"""
    missing_summary = {}
    for col in df.columns:
        n_missing = df[col].isna().sum()
        if n_missing > 0:
            missing_summary[col] = {
                "n_missing": int(n_missing),
                "percent_missing": float(n_missing / len(df) * 100),
            }
    return missing_summary


@router.post("", status_code=status.HTTP_201_CREATED)
async def upload_dataset(
    file: UploadFile = File(...),
    project_id: Optional[str] = Form(None),
    description: Optional[str] = Form(None),
    db: Session = Depends(get_db),
    api_key: str = Depends(verify_api_key),
):
    """
    Upload a dataset (CSV or Excel)
    Returns dataset ID and metadata
    """

    # Validate file extension
    filename = file.filename
    if not filename.endswith(('.csv', '.xlsx', '.xls')):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only CSV and Excel files are supported",
        )

    # Check file size
    file.file.seek(0, 2)  # Seek to end
    file_size = file.file.tell()
    file.file.seek(0)  # Reset to beginning

    max_size = settings.max_upload_size_mb * 1024 * 1024
    if file_size > max_size:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File size exceeds {settings.max_upload_size_mb}MB limit",
        )

    # Verify project exists if provided
    if project_id:
        project = db.query(Project).filter(Project.id == project_id).first()
        if not project:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Project {project_id} not found",
            )

    # Generate dataset ID
    dataset_id = f"ds_{os.urandom(6).hex()}"

    # Save file
    file_path = os.path.join(settings.datasets_dir, f"{dataset_id}_{filename}")
    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    # Calculate file hash
    file_hash = calculate_file_hash(file_path)

    # Read and analyze data
    try:
        if filename.endswith('.csv'):
            df = pd.read_csv(file_path)
        else:
            df = pd.read_excel(file_path)
    except Exception as e:
        # Clean up file if reading fails
        os.remove(file_path)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Error reading file: {str(e)}",
        )

    # Infer types and calculate missing data
    inferred_types = infer_column_types(df)
    missing_data = calculate_missing_data(df)

    # Create dataset record
    dataset = Dataset(
        id=dataset_id,
        project_id=project_id,
        filename=filename,
        file_path=file_path,
        file_hash=file_hash,
        file_size_bytes=file_size,
        version=1,
        n_rows=len(df),
        n_columns=len(df.columns),
        column_names=df.columns.tolist(),
        inferred_types=inferred_types,
        missing_data_summary=missing_data,
        description=description,
    )

    db.add(dataset)
    db.commit()
    db.refresh(dataset)

    # Log operation
    log_operation(
        db=db,
        operation="upload_dataset",
        entity_type="dataset",
        entity_id=dataset.id,
        description=f"Uploaded dataset: {filename}",
        metadata={
            "filename": filename,
            "n_rows": len(df),
            "n_columns": len(df.columns),
            "file_size_bytes": file_size,
        },
        api_key_used=api_key,
    )

    return {
        **dataset.to_dict(),
        "message": "Dataset uploaded successfully",
        "inferred_types": inferred_types,
        "missing_data_summary": missing_data,
        "suggested_next_steps": [
            "Review inferred column types",
            "Confirm variable roles for analysis",
            "Explore suggested analyses based on project context",
        ],
    }


@router.get("")
async def list_datasets(
    project_id: Optional[str] = None,
    db: Session = Depends(get_db),
    api_key: str = Depends(verify_api_key),
):
    """List all datasets, optionally filtered by project"""
    query = db.query(Dataset)

    if project_id:
        query = query.filter(Dataset.project_id == project_id)

    datasets = query.order_by(Dataset.uploaded_at.desc()).all()

    return {
        "datasets": [d.to_dict() for d in datasets],
        "total": len(datasets),
    }


@router.get("/{dataset_id}")
async def get_dataset(
    dataset_id: str,
    include_preview: bool = True,
    preview_rows: int = 10,
    db: Session = Depends(get_db),
    api_key: str = Depends(verify_api_key),
):
    """Get dataset metadata and optional preview"""
    dataset = db.query(Dataset).filter(Dataset.id == dataset_id).first()

    if not dataset:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Dataset {dataset_id} not found",
        )

    preview_data = None
    if include_preview:
        try:
            if dataset.filename.endswith('.csv'):
                df = pd.read_csv(dataset.file_path, nrows=preview_rows)
            else:
                df = pd.read_excel(dataset.file_path, nrows=preview_rows)

            preview_data = df.to_dict(orient='records')
        except Exception as e:
            preview_data = {"error": f"Could not read preview: {str(e)}"}

    return dataset.to_dict(include_preview=include_preview, preview_data=preview_data)


@router.get("/{dataset_id}/versions")
async def get_dataset_versions(
    dataset_id: str,
    db: Session = Depends(get_db),
    api_key: str = Depends(verify_api_key),
):
    """Get all versions of a dataset"""
    # Find the base dataset
    dataset = db.query(Dataset).filter(Dataset.id == dataset_id).first()

    if not dataset:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Dataset {dataset_id} not found",
        )

    # Find all versions (this and children)
    # For now, just return this dataset's info
    # In future, implement proper version tracking
    return {
        "dataset_id": dataset_id,
        "current_version": dataset.version,
        "versions": [dataset.to_dict()],
    }


@router.post("/{dataset_id}/link-project")
async def link_dataset_to_project(
    dataset_id: str,
    link_data: DatasetLinkRequest,
    db: Session = Depends(get_db),
    api_key: str = Depends(verify_api_key),
):
    """Associate dataset with a research project"""
    dataset = db.query(Dataset).filter(Dataset.id == dataset_id).first()

    if not dataset:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Dataset {dataset_id} not found",
        )

    # Verify project exists
    project = db.query(Project).filter(Project.id == link_data.project_id).first()
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Project {link_data.project_id} not found",
        )

    dataset.project_id = link_data.project_id
    db.commit()
    db.refresh(dataset)

    # Log operation
    log_operation(
        db=db,
        operation="link_dataset",
        entity_type="dataset",
        entity_id=dataset.id,
        description=f"Linked dataset to project {link_data.project_id}",
        metadata={"project_id": link_data.project_id},
        api_key_used=api_key,
    )

    return {
        **dataset.to_dict(),
        "message": f"Dataset linked to project {link_data.project_id}",
    }


@router.delete("/{dataset_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_dataset(
    dataset_id: str,
    db: Session = Depends(get_db),
    api_key: str = Depends(verify_api_key),
):
    """Delete a dataset and its file"""
    dataset = db.query(Dataset).filter(Dataset.id == dataset_id).first()

    if not dataset:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Dataset {dataset_id} not found",
        )

    filename = dataset.filename
    file_path = dataset.file_path

    # Log before deletion
    log_operation(
        db=db,
        operation="delete_dataset",
        entity_type="dataset",
        entity_id=dataset.id,
        description=f"Deleted dataset: {filename}",
        api_key_used=api_key,
    )

    # Delete from database
    db.delete(dataset)
    db.commit()

    # Delete file
    if os.path.exists(file_path):
        os.remove(file_path)

    return None
