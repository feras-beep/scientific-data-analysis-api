from sqlalchemy.orm import Session
from ..models.audit_log import AuditLog
from typing import Dict, Any, Optional


def log_operation(
    db: Session,
    operation: str,
    entity_type: str,
    entity_id: str,
    metadata: Optional[Dict[str, Any]] = None,
    user_id: Optional[str] = None,
    api_key_used: Optional[str] = None,
    description: Optional[str] = None,
    status: str = "success",
) -> AuditLog:
    """
    Log an operation to the audit trail

    Args:
        db: Database session
        operation: Type of operation (e.g., 'create_project', 'upload_dataset')
        entity_type: Type of entity (e.g., 'project', 'dataset', 'analysis')
        entity_id: ID of the entity
        metadata: Additional metadata about the operation
        user_id: User who performed the operation
        api_key_used: API key used for the operation
        description: Human-readable description
        status: Operation status (success, failed, warning)

    Returns:
        Created AuditLog entry
    """
    log_entry = AuditLog(
        operation=operation,
        entity_type=entity_type,
        entity_id=entity_id,
        operation_metadata=metadata,
        user_id=user_id,
        api_key_used=api_key_used,
        description=description,
        status=status,
    )

    db.add(log_entry)
    db.commit()
    db.refresh(log_entry)

    return log_entry
