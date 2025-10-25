"""
History and audit trail endpoints
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import Optional
from datetime import datetime, timedelta

from ..database import get_db
from ..models.audit_log import AuditLog
from ..models.project import Project
from ..utils.auth import verify_api_key

router = APIRouter(prefix="/api/history", tags=["history"])


@router.get("")
async def get_history(
    entity_type: Optional[str] = None,
    entity_id: Optional[str] = None,
    operation: Optional[str] = None,
    limit: int = 100,
    db: Session = Depends(get_db),
    api_key: str = Depends(verify_api_key),
):
    """
    Get audit trail of all operations

    Optional filters:
    - entity_type: project, dataset, analysis
    - entity_id: specific entity ID
    - operation: specific operation type
    - limit: max number of records (default 100)
    """
    query = db.query(AuditLog)

    if entity_type:
        query = query.filter(AuditLog.entity_type == entity_type)
    if entity_id:
        query = query.filter(AuditLog.entity_id == entity_id)
    if operation:
        query = query.filter(AuditLog.operation == operation)

    logs = query.order_by(AuditLog.timestamp.desc()).limit(limit).all()

    return {
        "logs": [log.to_dict() for log in logs],
        "total": len(logs),
        "filters_applied": {
            "entity_type": entity_type,
            "entity_id": entity_id,
            "operation": operation,
            "limit": limit,
        },
    }


@router.get("/timeline")
async def get_timeline(
    project_id: Optional[str] = None,
    days: int = 30,
    db: Session = Depends(get_db),
    api_key: str = Depends(verify_api_key),
):
    """
    Get timeline view of operations

    Args:
        project_id: Filter by project (optional)
        days: Number of days to include (default 30)
    """
    cutoff_date = datetime.utcnow() - timedelta(days=days)

    query = db.query(AuditLog).filter(AuditLog.timestamp >= cutoff_date)

    if project_id:
        # Get logs for this project and its related entities
        project = db.query(Project).filter(Project.id == project_id).first()
        if not project:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Project {project_id} not found",
            )

        # Get dataset IDs and analysis IDs for this project
        dataset_ids = [d.id for d in project.datasets]
        analysis_ids = [a.id for a in project.analyses]

        query = query.filter(
            (AuditLog.entity_id == project_id)
            | (AuditLog.entity_id.in_(dataset_ids))
            | (AuditLog.entity_id.in_(analysis_ids))
        )

    logs = query.order_by(AuditLog.timestamp.desc()).all()

    # Group by date
    timeline = {}
    for log in logs:
        date_key = log.timestamp.strftime("%Y-%m-%d") if log.timestamp else "unknown"
        if date_key not in timeline:
            timeline[date_key] = []
        timeline[date_key].append(log.to_dict())

    return {
        "timeline": timeline,
        "total_operations": len(logs),
        "date_range": {
            "start": cutoff_date.isoformat(),
            "end": datetime.utcnow().isoformat(),
        },
        "project_id": project_id,
    }


@router.get("/projects/{project_id}")
async def get_project_history(
    project_id: str,
    db: Session = Depends(get_db),
    api_key: str = Depends(verify_api_key),
):
    """Get complete history for a specific project"""
    project = db.query(Project).filter(Project.id == project_id).first()

    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Project {project_id} not found",
        )

    # Get all related entity IDs
    dataset_ids = [d.id for d in project.datasets]
    analysis_ids = [a.id for a in project.analyses]

    # Get logs for project and all related entities
    logs = (
        db.query(AuditLog)
        .filter(
            (AuditLog.entity_id == project_id)
            | (AuditLog.entity_id.in_(dataset_ids))
            | (AuditLog.entity_id.in_(analysis_ids))
        )
        .order_by(AuditLog.timestamp.desc())
        .all()
    )

    return {
        "project_id": project_id,
        "project_title": project.title,
        "history": [log.to_dict() for log in logs],
        "total_operations": len(logs),
        "related_entities": {
            "datasets": dataset_ids,
            "analyses": analysis_ids,
        },
    }


@router.get("/stats")
async def get_history_stats(
    db: Session = Depends(get_db),
    api_key: str = Depends(verify_api_key),
):
    """Get statistics about system usage"""
    from sqlalchemy import func

    # Count operations by type
    operation_counts = (
        db.query(AuditLog.operation, func.count(AuditLog.id))
        .group_by(AuditLog.operation)
        .all()
    )

    # Count by entity type
    entity_counts = (
        db.query(AuditLog.entity_type, func.count(AuditLog.id))
        .group_by(AuditLog.entity_type)
        .all()
    )

    # Recent activity (last 7 days)
    seven_days_ago = datetime.utcnow() - timedelta(days=7)
    recent_count = db.query(AuditLog).filter(AuditLog.timestamp >= seven_days_ago).count()

    return {
        "total_operations": db.query(AuditLog).count(),
        "operations_by_type": {op: count for op, count in operation_counts},
        "operations_by_entity": {entity: count for entity, count in entity_counts},
        "recent_activity_7_days": recent_count,
    }
