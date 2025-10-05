from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks, Request
from sqlalchemy.orm import Session
from typing import List, Optional, Dict, Any
from datetime import datetime

from app.core.database import get_db
from app.core.auth import get_current_user
from app.core.sse_manager import get_sse_manager
from app.models.user import User
from app.models.rbac import Role, Permission, UserRole, AuditLog, SystemSetting, AdminAction
from app.schemas.rbac import (
    RoleCreate, RoleUpdate, RoleResponse, PermissionCreate, PermissionUpdate, PermissionResponse,
    UserRoleAssign, UserRoleResponse, RolePermissionAssign, PermissionCheckRequest, PermissionCheckResponse,
    AuditLogSearch, AuditLogResponse, SystemSettingCreate, SystemSettingUpdate, SystemSettingResponse,
    AdminActionCreate, AdminActionResponse, AdminActionApproval, BulkRoleAssignment, BulkPermissionAssignment,
    BulkOperationResult, AdminDashboard, SecurityReport
)
from app.services.rbac_service import RBACService
from app.models.rbac import ResourceType, ActionType

router = APIRouter(prefix="/api/admin", tags=["admin"])

def get_rbac_service(
    db: Session = Depends(get_db),
    sse_manager = Depends(get_sse_manager)
) -> RBACService:
    return RBACService(db, sse_manager)

def require_admin(current_user: User = Depends(get_current_user), 
                 rbac_service: RBACService = Depends(get_rbac_service)):
    """Dependency to require admin privileges."""
    if not rbac_service.is_admin(current_user.id):
        raise HTTPException(status_code=403, detail="Admin privileges required")
    return current_user

# Role Management
@router.post("/roles", response_model=RoleResponse)
async def create_role(
    role_data: RoleCreate,
    current_user: User = Depends(require_admin),
    service: RBACService = Depends(get_rbac_service)
):
    """Create a new role (admin only)."""
    try:
        role = service.create_role(role_data)
        
        # Log the action
        await service.log_action(
            current_user.id,
            {
                "action": "create_role",
                "resource_type": "role",
                "resource_id": str(role.id),
                "description": f"Created role '{role.name}'"
            }
        )
        
        return RoleResponse.from_orm(role)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.get("/roles", response_model=List[RoleResponse])
async def get_roles(
    include_inactive: bool = False,
    current_user: User = Depends(require_admin),
    service: RBACService = Depends(get_rbac_service)
):
    """Get all roles (admin only)."""
    roles = service.get_roles(include_inactive)
    return [RoleResponse.from_orm(role) for role in roles]

@router.get("/roles/{role_id}", response_model=RoleResponse)
async def get_role(
    role_id: int,
    current_user: User = Depends(require_admin),
    service: RBACService = Depends(get_rbac_service)
):
    """Get a specific role (admin only)."""
    role = service.get_role(role_id)
    if not role:
        raise HTTPException(status_code=404, detail="Role not found")
    return RoleResponse.from_orm(role)

@router.put("/roles/{role_id}", response_model=RoleResponse)
async def update_role(
    role_id: int,
    role_data: RoleUpdate,
    current_user: User = Depends(require_admin),
    service: RBACService = Depends(get_rbac_service)
):
    """Update a role (admin only)."""
    role = service.update_role(role_id, role_data.dict(exclude_unset=True))
    if not role:
        raise HTTPException(status_code=404, detail="Role not found or is system role")
    
    # Log the action
    await service.log_action(
        current_user.id,
        {
            "action": "update_role",
            "resource_type": "role",
            "resource_id": str(role_id),
            "description": f"Updated role '{role.name}'"
        }
    )
    
    return RoleResponse.from_orm(role)

@router.delete("/roles/{role_id}")
async def delete_role(
    role_id: int,
    current_user: User = Depends(require_admin),
    service: RBACService = Depends(get_rbac_service)
):
    """Delete a role (admin only)."""
    success = service.delete_role(role_id)
    if not success:
        raise HTTPException(status_code=400, detail="Cannot delete role (system role or has users)")
    
    # Log the action
    await service.log_action(
        current_user.id,
        {
            "action": "delete_role",
            "resource_type": "role",
            "resource_id": str(role_id),
            "description": f"Deleted role ID {role_id}"
        }
    )
    
    return {"message": "Role deleted successfully"}

# Permission Management
@router.post("/permissions", response_model=PermissionResponse)
async def create_permission(
    permission_data: PermissionCreate,
    current_user: User = Depends(require_admin),
    service: RBACService = Depends(get_rbac_service)
):
    """Create a new permission (admin only)."""
    try:
        permission = service.create_permission(permission_data)
        
        # Log the action
        await service.log_action(
            current_user.id,
            {
                "action": "create_permission",
                "resource_type": "permission",
                "resource_id": str(permission.id),
                "description": f"Created permission '{permission.name}'"
            }
        )
        
        return PermissionResponse.from_orm(permission)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.get("/permissions", response_model=List[PermissionResponse])
async def get_permissions(
    resource_type: Optional[str] = None,
    action_type: Optional[str] = None,
    current_user: User = Depends(require_admin),
    service: RBACService = Depends(get_rbac_service)
):
    """Get all permissions (admin only)."""
    resource_filter = ResourceType(resource_type) if resource_type else None
    action_filter = ActionType(action_type) if action_type else None
    
    permissions = service.get_permissions(resource_filter, action_filter)
    return [PermissionResponse.from_orm(permission) for permission in permissions]

# Role-Permission Assignment
@router.post("/roles/{role_id}/permissions")
async def assign_permission_to_role(
    role_id: int,
    assignment: RolePermissionAssign,
    current_user: User = Depends(require_admin),
    service: RBACService = Depends(get_rbac_service)
):
    """Assign a permission to a role (admin only)."""
    success = service.assign_permission_to_role(role_id, assignment)
    if not success:
        raise HTTPException(status_code=400, detail="Failed to assign permission")
    
    # Log the action
    await service.log_action(
        current_user.id,
        {
            "action": "assign_permission",
            "resource_type": "role_permission",
            "resource_id": f"{role_id}_{assignment.permission_id}",
            "description": f"Assigned permission {assignment.permission_id} to role {role_id}"
        }
    )
    
    return {"message": "Permission assigned successfully"}

@router.delete("/roles/{role_id}/permissions/{permission_id}")
async def remove_permission_from_role(
    role_id: int,
    permission_id: int,
    current_user: User = Depends(require_admin),
    service: RBACService = Depends(get_rbac_service)
):
    """Remove a permission from a role (admin only)."""
    success = service.remove_permission_from_role(role_id, permission_id)
    if not success:
        raise HTTPException(status_code=404, detail="Permission assignment not found")
    
    # Log the action
    await service.log_action(
        current_user.id,
        {
            "action": "remove_permission",
            "resource_type": "role_permission",
            "resource_id": f"{role_id}_{permission_id}",
            "description": f"Removed permission {permission_id} from role {role_id}"
        }
    )
    
    return {"message": "Permission removed successfully"}

@router.get("/roles/{role_id}/permissions")
async def get_role_permissions(
    role_id: int,
    current_user: User = Depends(require_admin),
    service: RBACService = Depends(get_rbac_service)
):
    """Get all permissions for a role (admin only)."""
    permissions = service.get_role_permissions(role_id)
    return [
        {
            "id": rp.id,
            "role_id": rp.role_id,
            "permission_id": rp.permission_id,
            "permission_name": rp.permission.name,
            "permission_display_name": rp.permission.display_name,
            "conditions": rp.conditions,
            "is_granted": rp.is_granted,
            "created_at": rp.created_at
        }
        for rp in permissions
    ]

# User Role Management
@router.post("/users/{user_id}/roles", response_model=UserRoleResponse)
async def assign_role_to_user(
    user_id: int,
    assignment: UserRoleAssign,
    current_user: User = Depends(require_admin),
    service: RBACService = Depends(get_rbac_service)
):
    """Assign a role to a user (admin only)."""
    try:
        user_role = service.assign_role_to_user(user_id, assignment, current_user.id)
        
        # Log the action
        await service.log_action(
            current_user.id,
            {
                "action": "assign_user_role",
                "resource_type": "user_role",
                "resource_id": str(user_role.id),
                "description": f"Assigned role {assignment.role_id} to user {user_id}"
            }
        )
        
        return UserRoleResponse.from_orm(user_role)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.delete("/user-roles/{user_role_id}")
async def remove_role_from_user(
    user_role_id: int,
    current_user: User = Depends(require_admin),
    service: RBACService = Depends(get_rbac_service)
):
    """Remove a role from a user (admin only)."""
    success = service.remove_role_from_user(user_role_id)
    if not success:
        raise HTTPException(status_code=404, detail="User role not found")
    
    # Log the action
    await service.log_action(
        current_user.id,
        {
            "action": "remove_user_role",
            "resource_type": "user_role",
            "resource_id": str(user_role_id),
            "description": f"Removed user role {user_role_id}"
        }
    )
    
    return {"message": "Role removed from user successfully"}

@router.get("/users/{user_id}/roles", response_model=List[UserRoleResponse])
async def get_user_roles(
    user_id: int,
    active_only: bool = True,
    current_user: User = Depends(require_admin),
    service: RBACService = Depends(get_rbac_service)
):
    """Get all roles for a user (admin only)."""
    user_roles = service.get_user_roles(user_id, active_only)
    return [UserRoleResponse.from_orm(user_role) for user_role in user_roles]

# Permission Checking
@router.post("/check-permission", response_model=PermissionCheckResponse)
async def check_permission(
    request: PermissionCheckRequest,
    current_user: User = Depends(require_admin),
    service: RBACService = Depends(get_rbac_service)
):
    """Check if a user has a specific permission (admin only)."""
    result = service.check_permission(request)
    return PermissionCheckResponse(**result)

# Audit Logs
@router.get("/audit-logs", response_model=List[AuditLogResponse])
async def get_audit_logs(
    search: AuditLogSearch = Depends(),
    current_user: User = Depends(require_admin),
    service: RBACService = Depends(get_rbac_service)
):
    """Get audit logs with filtering (admin only)."""
    filters = search.dict(exclude_unset=True, exclude={"limit", "offset"})
    logs, total_count = service.get_audit_logs(filters, search.limit, search.offset)
    
    return [AuditLogResponse.from_orm(log) for log in logs]

# System Settings
@router.post("/settings", response_model=SystemSettingResponse)
async def create_system_setting(
    setting_data: SystemSettingCreate,
    current_user: User = Depends(require_admin),
    service: RBACService = Depends(get_rbac_service)
):
    """Create a new system setting (admin only)."""
    try:
        setting = service.create_system_setting(setting_data, current_user.id)
        
        # Log the action
        await service.log_action(
            current_user.id,
            {
                "action": "create_setting",
                "resource_type": "system_setting",
                "resource_id": str(setting.id),
                "description": f"Created system setting '{setting.key}'"
            }
        )
        
        return SystemSettingResponse.from_orm(setting)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.get("/settings", response_model=List[SystemSettingResponse])
async def get_system_settings(
    category: Optional[str] = None,
    current_user: User = Depends(require_admin),
    service: RBACService = Depends(get_rbac_service)
):
    """Get system settings (admin only)."""
    settings = service.get_system_settings(category)
    return [SystemSettingResponse.from_orm(setting) for setting in settings]

@router.put("/settings/{setting_id}")
async def update_system_setting(
    setting_id: int,
    value: Any,
    current_user: User = Depends(require_admin),
    service: RBACService = Depends(get_rbac_service)
):
    """Update a system setting value (admin only)."""
    setting = service.update_system_setting(setting_id, value, current_user.id)
    if not setting:
        raise HTTPException(status_code=404, detail="Setting not found")
    
    # Log the action
    await service.log_action(
        current_user.id,
        {
            "action": "update_setting",
            "resource_type": "system_setting",
            "resource_id": str(setting_id),
            "description": f"Updated system setting '{setting.key}'"
        }
    )
    
    return {"message": "Setting updated successfully"}

# Admin Actions
@router.post("/actions", response_model=AdminActionResponse)
async def create_admin_action(
    action_data: AdminActionCreate,
    current_user: User = Depends(require_admin),
    service: RBACService = Depends(get_rbac_service)
):
    """Create a new admin action (admin only)."""
    try:
        action = service.create_admin_action(current_user.id, action_data)
        return AdminActionResponse.from_orm(action)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.post("/actions/{action_id}/approve")
async def approve_admin_action(
    action_id: int,
    approval: AdminActionApproval,
    current_user: User = Depends(require_admin),
    service: RBACService = Depends(get_rbac_service)
):
    """Approve an admin action (admin only)."""
    action = service.approve_admin_action(action_id, current_user.id, approval.approval_notes)
    if not action:
        raise HTTPException(status_code=404, detail="Action not found or doesn't require approval")
    
    return {"message": "Action approved successfully"}

@router.post("/actions/{action_id}/execute")
async def execute_admin_action(
    action_id: int,
    current_user: User = Depends(require_admin),
    service: RBACService = Depends(get_rbac_service)
):
    """Execute an admin action (admin only)."""
    try:
        result = await service.execute_admin_action(action_id)
        return {"message": "Action executed successfully", "result": result}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

# Bulk Operations
@router.post("/bulk/role-assignment", response_model=BulkOperationResult)
async def bulk_assign_roles(
    assignment: BulkRoleAssignment,
    current_user: User = Depends(require_admin),
    service: RBACService = Depends(get_rbac_service)
):
    """Bulk assign roles to users (admin only)."""
    success_count = 0
    failed_count = 0
    errors = []
    
    for user_id in assignment.user_ids:
        try:
            user_role_assign = UserRoleAssign(
                role_id=assignment.role_id,
                organization_id=assignment.organization_id,
                project_id=assignment.project_id,
                assignment_reason=assignment.assignment_reason
            )
            service.assign_role_to_user(user_id, user_role_assign, current_user.id)
            success_count += 1
        except Exception as e:
            failed_count += 1
            errors.append(f"User {user_id}: {str(e)}")
    
    # Log the bulk action
    await service.log_action(
        current_user.id,
        {
            "action": "bulk_role_assignment",
            "resource_type": "user_role",
            "description": f"Bulk assigned role {assignment.role_id} to {len(assignment.user_ids)} users"
        }
    )
    
    return BulkOperationResult(
        success_count=success_count,
        failed_count=failed_count,
        errors=errors,
        warnings=[]
    )

# Analytics and Dashboard
@router.get("/dashboard", response_model=AdminDashboard)
async def get_admin_dashboard(
    current_user: User = Depends(require_admin),
    service: RBACService = Depends(get_rbac_service)
):
    """Get admin dashboard analytics (admin only)."""
    analytics = service.get_rbac_analytics()
    
    # Create dashboard response
    return AdminDashboard(
        role_analytics=analytics["role_analytics"],
        permission_analytics=analytics["permission_analytics"],
        user_role_analytics=analytics["user_role_analytics"],
        audit_analytics=analytics["audit_analytics"],
        system_health={
            "status": "healthy",
            "uptime": "99.9%",
            "active_users": 150,  # This would come from actual metrics
            "system_load": "normal"
        }
    )

@router.get("/security-report", response_model=SecurityReport)
async def get_security_report(
    current_user: User = Depends(require_admin),
    service: RBACService = Depends(get_rbac_service)
):
    """Get security report (admin only)."""
    # This would generate a comprehensive security report
    return SecurityReport(
        report_period="Last 30 days",
        total_alerts=5,
        alerts_by_severity={"low": 2, "medium": 2, "high": 1, "critical": 0},
        top_security_events=[
            {"event": "Failed login attempts", "count": 15},
            {"event": "Permission escalation", "count": 2}
        ],
        user_activity_summary={
            "total_logins": 1250,
            "unique_users": 85,
            "admin_actions": 23
        },
        recommendations=[
            "Enable two-factor authentication for all admin users",
            "Review and update role permissions quarterly",
            "Implement session timeout for inactive users"
        ]
    )

# User Management Helpers
@router.get("/users/{user_id}/permissions")
async def get_user_permissions(
    user_id: int,
    current_user: User = Depends(require_admin),
    service: RBACService = Depends(get_rbac_service)
):
    """Get all permissions for a user (admin only)."""
    permissions = service.get_user_permissions(user_id)
    return {"user_id": user_id, "permissions": permissions}

@router.get("/users/with-role/{role_id}")
async def get_users_with_role(
    role_id: int,
    current_user: User = Depends(require_admin),
    service: RBACService = Depends(get_rbac_service)
):
    """Get all users with a specific role (admin only)."""
    user_roles = service.get_users_with_role(role_id)
    return [
        {
            "user_role_id": ur.id,
            "user_id": ur.user_id,
            "user_email": ur.user.email if ur.user else None,
            "assigned_at": ur.created_at,
            "is_active": ur.is_active
        }
        for ur in user_roles
    ]




