# Compatibility adapter for legacy dependency imports
# This provides a bridge for endpoints using old import paths

from app.core.dependencies import get_db, get_current_user
from app.models.project import Project
from app.models.user import User
from app.crud import project as project_crud
from app.services.credit_service import CreditService
from app.core.sse_manager import sse_manager, SSEManager
from fastapi import Depends, HTTPException, status, Path
from sqlalchemy.orm import Session

# Legacy compatibility exports
get_current_active_user = get_current_user  # Alias for active user check
get_current_admin_user = None  # will be set to superuser alias below

def get_current_active_superuser(current_user: User = Depends(get_current_user)) -> User:
    """Get current superuser - placeholder implementation"""
    # TODO: Implement proper superuser check via RBAC
    if not hasattr(current_user, 'is_superuser') or not current_user.is_superuser:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Superuser privileges required"
        )
    return current_user

# Admin user alias for legacy imports
get_current_admin_user = get_current_active_superuser

def get_owned_project(
    project_id: int = Path(..., description="Target project ID"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Project:
    """Get project owned by current user"""
    project = project_crud.get_owned_project(db, project_id=project_id, user_id=current_user.id)
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found or access denied"
        )
    return project

def get_credit_service(db: Session = Depends(get_db)) -> CreditService:
    """Get credit service instance"""
    return CreditService(db)

def get_sse_manager() -> SSEManager:
    """Get SSE manager instance"""
    # Return the global singleton so all publishers/subscribers share the same bus
    return sse_manager
