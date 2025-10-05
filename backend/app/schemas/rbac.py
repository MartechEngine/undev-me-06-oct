from pydantic import BaseModel, Field, validator, ConfigDict
from typing import List, Optional, Dict, Any, Union
from datetime import datetime
from enum import Enum

from app.models.rbac import RoleType, PermissionScope, ActionType, ResourceType

# Role Models
class RoleCreate(BaseModel):
    name: str = Field(..., max_length=100)
    display_name: str = Field(..., max_length=200)
    description: Optional[str] = None
    role_type: RoleType
    parent_role_id: Optional[int] = None
    color: Optional[str] = Field(None, pattern=r'^#[0-9A-Fa-f]{6}$')

class RoleUpdate(BaseModel):
    display_name: Optional[str] = Field(None, max_length=200)
    description: Optional[str] = None
    color: Optional[str] = Field(None, pattern=r'^#[0-9A-Fa-f]{6}$')
    is_active: Optional[bool] = None

class RoleResponse(BaseModel):
    id: int
    name: str
    display_name: str
    description: Optional[str]
    role_type: RoleType
    parent_role_id: Optional[int]
    level: int
    is_system_role: bool
    is_active: bool
    color: Optional[str]
    permission_count: int = 0
    user_count: int = 0
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)

# Permission Models
class PermissionCreate(BaseModel):
    name: str = Field(..., max_length=100)
    display_name: str = Field(..., max_length=200)
    description: Optional[str] = None
    resource_type: ResourceType
    action_type: ActionType
    scope: PermissionScope
    conditions: Optional[Dict[str, Any]] = None

class PermissionUpdate(BaseModel):
    display_name: Optional[str] = Field(None, max_length=200)
    description: Optional[str] = None
    conditions: Optional[Dict[str, Any]] = None
    is_active: Optional[bool] = None

class PermissionResponse(BaseModel):
    id: int
    name: str
    display_name: str
    description: Optional[str]
    resource_type: ResourceType
    action_type: ActionType
    scope: PermissionScope
    conditions: Optional[Dict[str, Any]]
    is_system_permission: bool
    is_active: bool
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)

# Role Permission Assignment
class RolePermissionAssign(BaseModel):
    permission_id: int
    conditions: Optional[Dict[str, Any]] = None
    is_granted: bool = True

class RolePermissionResponse(BaseModel):
    id: int
    role_id: int
    permission_id: int
    permission_name: str
    permission_display_name: str
    conditions: Optional[Dict[str, Any]]
    is_granted: bool
    created_at: datetime

    class Config:
        from_attributes = True

# User Role Assignment
class UserRoleAssign(BaseModel):
    role_id: int
    organization_id: Optional[int] = None
    project_id: Optional[int] = None
    valid_until: Optional[datetime] = None
    assignment_reason: Optional[str] = None

class UserRoleUpdate(BaseModel):
    is_active: Optional[bool] = None
    valid_until: Optional[datetime] = None

class UserRoleResponse(BaseModel):
    id: int
    user_id: int
    role_id: int
    role_name: str
    role_display_name: str
    organization_id: Optional[int]
    project_id: Optional[int]
    is_active: bool
    valid_from: datetime
    valid_until: Optional[datetime]
    assigned_by: Optional[int]
    assignment_reason: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True

# Permission Check
class PermissionCheckRequest(BaseModel):
    user_id: int
    resource_type: ResourceType
    action_type: ActionType
    resource_id: Optional[str] = None
    project_id: Optional[int] = None
    organization_id: Optional[int] = None
    context: Optional[Dict[str, Any]] = None

class PermissionCheckResponse(BaseModel):
    allowed: bool
    reason: Optional[str] = None
    matched_permissions: List[str] = []
    user_roles: List[str] = []

# Audit Log Models
class AuditLogCreate(BaseModel):
    action: str
    resource_type: str
    resource_id: Optional[str] = None
    project_id: Optional[int] = None
    organization_id: Optional[int] = None
    description: Optional[str] = None
    old_values: Optional[Dict[str, Any]] = None
    new_values: Optional[Dict[str, Any]] = None
    metadata: Optional[Dict[str, Any]] = None
    ip_address: Optional[str] = None
    user_agent: Optional[str] = None
    request_id: Optional[str] = None

class AuditLogResponse(BaseModel):
    id: int
    user_id: Optional[int]
    action: str
    resource_type: str
    resource_id: Optional[str]
    project_id: Optional[int]
    organization_id: Optional[int]
    description: Optional[str]
    old_values: Optional[Dict[str, Any]]
    new_values: Optional[Dict[str, Any]]
    metadata: Optional[Dict[str, Any]]
    ip_address: Optional[str]
    user_agent: Optional[str]
    request_id: Optional[str]
    success: bool
    error_message: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True

class AuditLogSearch(BaseModel):
    user_id: Optional[int] = None
    action: Optional[str] = None
    resource_type: Optional[str] = None
    resource_id: Optional[str] = None
    project_id: Optional[int] = None
    date_from: Optional[datetime] = None
    date_to: Optional[datetime] = None
    success: Optional[bool] = None
    limit: int = Field(50, ge=1, le=100)
    offset: int = Field(0, ge=0)

# System Settings Models
class SystemSettingCreate(BaseModel):
    key: str = Field(..., max_length=100)
    value: Any
    category: str = Field(..., max_length=50)
    description: Optional[str] = None
    data_type: str = Field(..., max_length=20)
    validation_rules: Optional[Dict[str, Any]] = None
    is_sensitive: bool = False
    requires_restart: bool = False
    min_role_level: int = 0

class SystemSettingUpdate(BaseModel):
    value: Optional[Any] = None
    description: Optional[str] = None
    validation_rules: Optional[Dict[str, Any]] = None
    is_sensitive: Optional[bool] = None
    requires_restart: Optional[bool] = None
    min_role_level: Optional[int] = None

class SystemSettingResponse(BaseModel):
    id: int
    key: str
    value: Any
    category: str
    description: Optional[str]
    data_type: str
    validation_rules: Optional[Dict[str, Any]]
    is_sensitive: bool
    requires_restart: bool
    min_role_level: int
    created_at: datetime
    updated_at: datetime
    updated_by: Optional[int]

    class Config:
        from_attributes = True

# Admin Action Models
class AdminActionCreate(BaseModel):
    action_type: str = Field(..., max_length=50)
    target_user_id: Optional[int] = None
    target_resource_type: Optional[str] = Field(None, max_length=50)
    target_resource_id: Optional[str] = Field(None, max_length=100)
    action_data: Optional[Dict[str, Any]] = None
    reason: str
    requires_approval: bool = False

class AdminActionResponse(BaseModel):
    id: int
    admin_user_id: int
    action_type: str
    target_user_id: Optional[int]
    target_resource_type: Optional[str]
    target_resource_id: Optional[str]
    action_data: Optional[Dict[str, Any]]
    reason: str
    requires_approval: bool
    approved_by: Optional[int]
    approved_at: Optional[datetime]
    approval_notes: Optional[str]
    executed_at: Optional[datetime]
    execution_result: Optional[Dict[str, Any]]
    success: Optional[bool]
    error_message: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True

class AdminActionApproval(BaseModel):
    approval_notes: Optional[str] = None

# Analytics Models
class RoleAnalytics(BaseModel):
    total_roles: int
    active_roles: int
    roles_by_type: Dict[str, int]
    role_hierarchy_depth: int
    most_assigned_roles: List[Dict[str, Any]]

class PermissionAnalytics(BaseModel):
    total_permissions: int
    active_permissions: int
    permissions_by_resource: Dict[str, int]
    permissions_by_action: Dict[str, int]
    most_used_permissions: List[Dict[str, Any]]

class UserRoleAnalytics(BaseModel):
    total_assignments: int
    active_assignments: int
    assignments_by_role: Dict[str, int]
    users_with_multiple_roles: int
    recent_assignments: List[Dict[str, Any]]

class AuditAnalytics(BaseModel):
    total_events: int
    events_by_action: Dict[str, int]
    events_by_resource: Dict[str, int]
    events_by_user: List[Dict[str, Any]]
    success_rate: float
    recent_activity: List[Dict[str, Any]]

class AdminDashboard(BaseModel):
    role_analytics: RoleAnalytics
    permission_analytics: PermissionAnalytics
    user_role_analytics: UserRoleAnalytics
    audit_analytics: AuditAnalytics
    system_health: Dict[str, Any]

# Bulk Operations
class BulkRoleAssignment(BaseModel):
    user_ids: List[int]
    role_id: int
    organization_id: Optional[int] = None
    project_id: Optional[int] = None
    assignment_reason: Optional[str] = None

class BulkPermissionAssignment(BaseModel):
    role_id: int
    permission_ids: List[int]
    conditions: Optional[Dict[str, Any]] = None

class BulkOperationResult(BaseModel):
    success_count: int
    failed_count: int
    errors: List[str]
    warnings: List[str]

# Security Models
class SecurityAlert(BaseModel):
    alert_type: str
    severity: str  # low, medium, high, critical
    title: str
    description: str
    user_id: Optional[int] = None
    resource_type: Optional[str] = None
    resource_id: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None
    created_at: datetime

class SecurityReport(BaseModel):
    report_period: str
    total_alerts: int
    alerts_by_severity: Dict[str, int]
    top_security_events: List[Dict[str, Any]]
    user_activity_summary: Dict[str, Any]
    recommendations: List[str]




