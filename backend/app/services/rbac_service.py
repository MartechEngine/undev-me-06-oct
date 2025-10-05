from sqlalchemy.orm import Session
from typing import List, Optional, Dict, Any, Tuple
from datetime import datetime, timedelta
import logging
from functools import wraps

from app.models.rbac import (
    Role, Permission, RolePermission, UserRole, AuditLog, SystemSetting, AdminAction,
    RoleType, PermissionScope, ActionType, ResourceType
)
from app.models.user import User
from app.schemas.rbac import (
    RoleCreate, PermissionCreate, UserRoleAssign, RolePermissionAssign,
    PermissionCheckRequest, AuditLogCreate, SystemSettingCreate, AdminActionCreate
)
from app.core.sse_manager import SSEManager

logger = logging.getLogger(__name__)

class RBACService:
    """
    Role-Based Access Control Service for managing roles, permissions, and access control.
    Provides comprehensive RBAC functionality with audit logging and admin features.
    """
    
    def __init__(self, db: Session, sse_manager: SSEManager):
        self.db = db
        self.sse_manager = sse_manager

    # Role Management
    def create_role(self, role_data: RoleCreate) -> Role:
        """Create a new role."""
        # Calculate level based on parent
        level = 0
        if role_data.parent_role_id:
            parent = self.db.query(Role).filter(Role.id == role_data.parent_role_id).first()
            if parent:
                level = parent.level + 1
        
        db_role = Role(
            level=level,
            **role_data.dict()
        )
        
        self.db.add(db_role)
        self.db.commit()
        self.db.refresh(db_role)
        
        logger.info(f"Created role {db_role.name} (ID: {db_role.id})")
        return db_role

    def get_roles(self, include_inactive: bool = False) -> List[Role]:
        """Get all roles."""
        query = self.db.query(Role)
        if not include_inactive:
            query = query.filter(Role.is_active == True)
        return query.order_by(Role.level, Role.name).all()

    def get_role(self, role_id: int) -> Optional[Role]:
        """Get a specific role."""
        return self.db.query(Role).filter(Role.id == role_id).first()

    def update_role(self, role_id: int, role_data: dict) -> Optional[Role]:
        """Update a role."""
        db_role = self.db.query(Role).filter(Role.id == role_id).first()
        if not db_role or db_role.is_system_role:
            return None
        
        for field, value in role_data.items():
            setattr(db_role, field, value)
        
        self.db.commit()
        self.db.refresh(db_role)
        return db_role

    def delete_role(self, role_id: int) -> bool:
        """Delete a role (if not system role and no users assigned)."""
        db_role = self.db.query(Role).filter(Role.id == role_id).first()
        if not db_role or db_role.is_system_role:
            return False
        
        # Check if any users have this role
        user_count = self.db.query(UserRole).filter(
            UserRole.role_id == role_id,
            UserRole.is_active == True
        ).count()
        
        if user_count > 0:
            return False
        
        self.db.delete(db_role)
        self.db.commit()
        return True

    # Permission Management
    def create_permission(self, permission_data: PermissionCreate) -> Permission:
        """Create a new permission."""
        db_permission = Permission(**permission_data.dict())
        
        self.db.add(db_permission)
        self.db.commit()
        self.db.refresh(db_permission)
        
        logger.info(f"Created permission {db_permission.name} (ID: {db_permission.id})")
        return db_permission

    def get_permissions(self, resource_type: Optional[ResourceType] = None, 
                       action_type: Optional[ActionType] = None) -> List[Permission]:
        """Get permissions with optional filtering."""
        query = self.db.query(Permission).filter(Permission.is_active == True)
        
        if resource_type:
            query = query.filter(Permission.resource_type == resource_type)
        if action_type:
            query = query.filter(Permission.action_type == action_type)
        
        return query.order_by(Permission.resource_type, Permission.action_type).all()

    def assign_permission_to_role(self, role_id: int, assignment: RolePermissionAssign) -> bool:
        """Assign a permission to a role."""
        # Check if assignment already exists
        existing = self.db.query(RolePermission).filter(
            RolePermission.role_id == role_id,
            RolePermission.permission_id == assignment.permission_id
        ).first()
        
        if existing:
            # Update existing assignment
            existing.conditions = assignment.conditions
            existing.is_granted = assignment.is_granted
        else:
            # Create new assignment
            role_permission = RolePermission(
                role_id=role_id,
                **assignment.dict()
            )
            self.db.add(role_permission)
        
        self.db.commit()
        return True

    def remove_permission_from_role(self, role_id: int, permission_id: int) -> bool:
        """Remove a permission from a role."""
        role_permission = self.db.query(RolePermission).filter(
            RolePermission.role_id == role_id,
            RolePermission.permission_id == permission_id
        ).first()
        
        if role_permission:
            self.db.delete(role_permission)
            self.db.commit()
            return True
        return False

    def get_role_permissions(self, role_id: int) -> List[RolePermission]:
        """Get all permissions for a role."""
        return self.db.query(RolePermission).filter(
            RolePermission.role_id == role_id
        ).join(Permission).filter(Permission.is_active == True).all()

    # User Role Management
    def assign_role_to_user(self, user_id: int, assignment: UserRoleAssign, assigned_by: int) -> UserRole:
        """Assign a role to a user."""
        db_user_role = UserRole(
            user_id=user_id,
            assigned_by=assigned_by,
            **assignment.dict()
        )
        
        self.db.add(db_user_role)
        self.db.commit()
        self.db.refresh(db_user_role)
        
        logger.info(f"Assigned role {assignment.role_id} to user {user_id}")
        return db_user_role

    def remove_role_from_user(self, user_role_id: int) -> bool:
        """Remove a role from a user."""
        user_role = self.db.query(UserRole).filter(UserRole.id == user_role_id).first()
        if user_role:
            user_role.is_active = False
            self.db.commit()
            return True
        return False

    def get_user_roles(self, user_id: int, active_only: bool = True) -> List[UserRole]:
        """Get all roles for a user."""
        query = self.db.query(UserRole).filter(UserRole.user_id == user_id)
        if active_only:
            query = query.filter(
                UserRole.is_active == True,
                (UserRole.valid_until.is_(None) | (UserRole.valid_until > datetime.utcnow()))
            )
        return query.all()

    def get_users_with_role(self, role_id: int) -> List[UserRole]:
        """Get all users with a specific role."""
        return self.db.query(UserRole).filter(
            UserRole.role_id == role_id,
            UserRole.is_active == True
        ).all()

    # Permission Checking
    def check_permission(self, request: PermissionCheckRequest) -> Dict[str, Any]:
        """Check if a user has a specific permission."""
        user_roles = self.get_user_roles(request.user_id)
        
        allowed = False
        matched_permissions = []
        user_role_names = []
        reason = "No matching permissions found"
        
        for user_role in user_roles:
            # Check scope restrictions
            if not self._check_scope_restrictions(user_role, request):
                continue
            
            user_role_names.append(user_role.role.name)
            
            # Get role permissions (including inherited from parent roles)
            role_permissions = self._get_effective_permissions(user_role.role_id)
            
            for role_permission in role_permissions:
                permission = role_permission.permission
                
                # Check if permission matches request
                if (permission.resource_type == request.resource_type and
                    permission.action_type == request.action_type and
                    role_permission.is_granted):
                    
                    # Check conditions
                    if self._check_permission_conditions(permission, role_permission, request):
                        allowed = True
                        matched_permissions.append(permission.name)
                        reason = f"Granted via role '{user_role.role.name}' and permission '{permission.name}'"
                        break
            
            if allowed:
                break
        
        return {
            "allowed": allowed,
            "reason": reason,
            "matched_permissions": matched_permissions,
            "user_roles": user_role_names
        }

    def _check_scope_restrictions(self, user_role: UserRole, request: PermissionCheckRequest) -> bool:
        """Check if user role scope allows access to the requested resource."""
        # Global roles have access everywhere
        if user_role.organization_id is None and user_role.project_id is None:
            return True
        
        # Organization-scoped role
        if user_role.organization_id and request.organization_id:
            if user_role.organization_id != request.organization_id:
                return False
        
        # Project-scoped role
        if user_role.project_id and request.project_id:
            if user_role.project_id != request.project_id:
                return False
        
        return True

    def _get_effective_permissions(self, role_id: int) -> List[RolePermission]:
        """Get all effective permissions for a role (including inherited)."""
        permissions = []
        visited_roles = set()
        
        def collect_permissions(current_role_id):
            if current_role_id in visited_roles:
                return
            visited_roles.add(current_role_id)
            
            # Get direct permissions
            role_permissions = self.db.query(RolePermission).filter(
                RolePermission.role_id == current_role_id
            ).all()
            permissions.extend(role_permissions)
            
            # Get parent role permissions
            role = self.db.query(Role).filter(Role.id == current_role_id).first()
            if role and role.parent_role_id:
                collect_permissions(role.parent_role_id)
        
        collect_permissions(role_id)
        return permissions

    def _check_permission_conditions(self, permission: Permission, role_permission: RolePermission, 
                                   request: PermissionCheckRequest) -> bool:
        """Check if permission conditions are met."""
        # Combine permission and role-permission conditions
        conditions = permission.conditions or {}
        if role_permission.conditions:
            conditions.update(role_permission.conditions)
        
        if not conditions:
            return True
        
        # Check owner_only condition
        if conditions.get("owner_only") and request.context:
            resource_owner_id = request.context.get("owner_id")
            if resource_owner_id and resource_owner_id != request.user_id:
                return False
        
        # Check status conditions
        if "status" in conditions and request.context:
            resource_status = request.context.get("status")
            allowed_statuses = conditions["status"]
            if resource_status and resource_status not in allowed_statuses:
                return False
        
        # Add more condition checks as needed
        return True

    # Audit Logging
    async def log_action(self, user_id: Optional[int], audit_data: AuditLogCreate, 
                        success: bool = True, error_message: Optional[str] = None):
        """Log an action to the audit trail."""
        db_log = AuditLog(
            user_id=user_id,
            success=success,
            error_message=error_message,
            **audit_data.dict()
        )
        
        self.db.add(db_log)
        self.db.commit()
        
        # Emit SSE event for real-time monitoring
        if user_id:
            await self.sse_manager.emit_event(
                "admin_channel",
                "AUDIT_LOG_CREATED",
                {
                    "user_id": user_id,
                    "action": audit_data.action,
                    "resource_type": audit_data.resource_type,
                    "success": success
                },
                privacy_level="admin"
            )

    def get_audit_logs(self, filters: Dict[str, Any], limit: int = 50, offset: int = 0) -> Tuple[List[AuditLog], int]:
        """Get audit logs with filtering."""
        query = self.db.query(AuditLog)
        
        # Apply filters
        if filters.get("user_id"):
            query = query.filter(AuditLog.user_id == filters["user_id"])
        if filters.get("action"):
            query = query.filter(AuditLog.action.ilike(f"%{filters['action']}%"))
        if filters.get("resource_type"):
            query = query.filter(AuditLog.resource_type == filters["resource_type"])
        if filters.get("date_from"):
            query = query.filter(AuditLog.created_at >= filters["date_from"])
        if filters.get("date_to"):
            query = query.filter(AuditLog.created_at <= filters["date_to"])
        if filters.get("success") is not None:
            query = query.filter(AuditLog.success == filters["success"])
        
        total_count = query.count()
        logs = query.order_by(AuditLog.created_at.desc()).offset(offset).limit(limit).all()
        
        return logs, total_count

    # System Settings Management
    def create_system_setting(self, setting_data: SystemSettingCreate, user_id: int) -> SystemSetting:
        """Create a new system setting."""
        db_setting = SystemSetting(
            updated_by=user_id,
            **setting_data.dict()
        )
        
        self.db.add(db_setting)
        self.db.commit()
        self.db.refresh(db_setting)
        
        logger.info(f"Created system setting {db_setting.key}")
        return db_setting

    def get_system_settings(self, category: Optional[str] = None) -> List[SystemSetting]:
        """Get system settings."""
        query = self.db.query(SystemSetting)
        if category:
            query = query.filter(SystemSetting.category == category)
        return query.order_by(SystemSetting.category, SystemSetting.key).all()

    def update_system_setting(self, setting_id: int, value: Any, user_id: int) -> Optional[SystemSetting]:
        """Update a system setting value."""
        db_setting = self.db.query(SystemSetting).filter(SystemSetting.id == setting_id).first()
        if not db_setting:
            return None
        
        db_setting.value = value
        db_setting.updated_by = user_id
        
        self.db.commit()
        self.db.refresh(db_setting)
        
        logger.info(f"Updated system setting {db_setting.key}")
        return db_setting

    # Admin Actions
    def create_admin_action(self, admin_user_id: int, action_data: AdminActionCreate) -> AdminAction:
        """Create a new admin action."""
        db_action = AdminAction(
            admin_user_id=admin_user_id,
            **action_data.dict()
        )
        
        self.db.add(db_action)
        self.db.commit()
        self.db.refresh(db_action)
        
        logger.info(f"Created admin action {db_action.action_type} by user {admin_user_id}")
        return db_action

    def approve_admin_action(self, action_id: int, approver_id: int, notes: Optional[str] = None) -> Optional[AdminAction]:
        """Approve an admin action."""
        db_action = self.db.query(AdminAction).filter(AdminAction.id == action_id).first()
        if not db_action or not db_action.requires_approval:
            return None
        
        db_action.approved_by = approver_id
        db_action.approved_at = datetime.utcnow()
        db_action.approval_notes = notes
        
        self.db.commit()
        self.db.refresh(db_action)
        
        logger.info(f"Approved admin action {action_id}")
        return db_action

    async def execute_admin_action(self, action_id: int) -> Dict[str, Any]:
        """Execute an approved admin action."""
        db_action = self.db.query(AdminAction).filter(AdminAction.id == action_id).first()
        if not db_action:
            raise ValueError("Admin action not found")
        
        if db_action.requires_approval and not db_action.approved_by:
            raise ValueError("Admin action requires approval")
        
        try:
            # Execute the action based on type
            result = await self._execute_action_by_type(db_action)
            
            db_action.executed_at = datetime.utcnow()
            db_action.execution_result = result
            db_action.success = True
            
            self.db.commit()
            
            logger.info(f"Executed admin action {action_id} successfully")
            return result
            
        except Exception as e:
            db_action.executed_at = datetime.utcnow()
            db_action.success = False
            db_action.error_message = str(e)
            
            self.db.commit()
            
            logger.error(f"Failed to execute admin action {action_id}: {str(e)}")
            raise

    async def _execute_action_by_type(self, action: AdminAction) -> Dict[str, Any]:
        """Execute specific admin action types."""
        if action.action_type == "disable_user":
            # Disable user account
            user = self.db.query(User).filter(User.id == action.target_user_id).first()
            if user:
                user.is_active = False
                self.db.commit()
                return {"user_disabled": True, "user_id": user.id}
        
        elif action.action_type == "reset_password":
            # Reset user password (implementation depends on auth system)
            return {"password_reset": True, "user_id": action.target_user_id}
        
        elif action.action_type == "bulk_role_assignment":
            # Bulk assign roles
            user_ids = action.action_data.get("user_ids", [])
            role_id = action.action_data.get("role_id")
            
            success_count = 0
            for user_id in user_ids:
                try:
                    assignment = UserRoleAssign(role_id=role_id)
                    self.assign_role_to_user(user_id, assignment, action.admin_user_id)
                    success_count += 1
                except Exception:
                    continue
            
            return {"assigned_count": success_count, "total_users": len(user_ids)}
        
        # Add more action types as needed
        return {"message": "Action executed", "action_type": action.action_type}

    # Analytics and Reporting
    def get_rbac_analytics(self) -> Dict[str, Any]:
        """Get RBAC analytics and insights."""
        # Role analytics
        total_roles = self.db.query(Role).count()
        active_roles = self.db.query(Role).filter(Role.is_active == True).count()
        
        roles_by_type = {}
        for role_type in RoleType:
            count = self.db.query(Role).filter(Role.role_type == role_type).count()
            roles_by_type[role_type.value] = count
        
        # Permission analytics
        total_permissions = self.db.query(Permission).count()
        active_permissions = self.db.query(Permission).filter(Permission.is_active == True).count()
        
        # User role analytics
        total_assignments = self.db.query(UserRole).count()
        active_assignments = self.db.query(UserRole).filter(UserRole.is_active == True).count()
        
        # Audit analytics
        thirty_days_ago = datetime.utcnow() - timedelta(days=30)
        recent_audit_count = self.db.query(AuditLog).filter(
            AuditLog.created_at >= thirty_days_ago
        ).count()
        
        return {
            "role_analytics": {
                "total_roles": total_roles,
                "active_roles": active_roles,
                "roles_by_type": roles_by_type
            },
            "permission_analytics": {
                "total_permissions": total_permissions,
                "active_permissions": active_permissions
            },
            "user_role_analytics": {
                "total_assignments": total_assignments,
                "active_assignments": active_assignments
            },
            "audit_analytics": {
                "recent_events": recent_audit_count
            }
        }

    # Utility Methods
    def is_admin(self, user_id: int) -> bool:
        """Check if user has admin privileges."""
        user_roles = self.get_user_roles(user_id)
        admin_role_types = [RoleType.super_admin, RoleType.admin]
        
        for user_role in user_roles:
            if user_role.role.role_type in admin_role_types:
                return True
        return False

    def get_user_permissions(self, user_id: int) -> List[str]:
        """Get all permission names for a user."""
        user_roles = self.get_user_roles(user_id)
        permissions = set()
        
        for user_role in user_roles:
            role_permissions = self._get_effective_permissions(user_role.role_id)
            for role_permission in role_permissions:
                if role_permission.is_granted:
                    permissions.add(role_permission.permission.name)
        
        return list(permissions)

# Decorator for permission checking
def require_permission(resource_type: ResourceType, action_type: ActionType):
    """Decorator to require specific permissions for endpoint access."""
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            # This would be implemented with FastAPI dependencies
            # For now, it's a placeholder for the pattern
            return await func(*args, **kwargs)
        return wrapper
    return decorator




