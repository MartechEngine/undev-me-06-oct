from sqlalchemy import Column, Integer, String, Text, DateTime, Boolean, JSON, ForeignKey, Enum as SQLAlchemyEnum, UniqueConstraint
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from enum import Enum

from app.db.base import Base

class RoleType(str, Enum):
    super_admin = "super_admin"
    admin = "admin"
    manager = "manager"
    analyst = "analyst"
    viewer = "viewer"
    guest = "guest"

class PermissionScope(str, Enum):
    global_scope = "global"
    organization = "organization"
    project = "project"
    resource = "resource"

class ActionType(str, Enum):
    create = "create"
    read = "read"
    update = "update"
    delete = "delete"
    execute = "execute"
    approve = "approve"
    export = "export"
    manage = "manage"

class ResourceType(str, Enum):
    user = "user"
    project = "project"
    campaign = "campaign"
    report = "report"
    evidence = "evidence"
    social_post = "social_post"
    asset = "asset"
    template = "template"
    schedule = "schedule"
    audit_log = "audit_log"
    system_setting = "system_setting"

class Role(Base):
    """
    Roles define sets of permissions that can be assigned to users.
    Supports hierarchical roles and custom permissions.
    """
    __tablename__ = "roles"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False, unique=True, index=True)
    display_name = Column(String(200), nullable=False)
    description = Column(Text)
    role_type = Column(SQLAlchemyEnum(RoleType), nullable=False, index=True)
    
    # Hierarchy
    parent_role_id = Column(Integer, ForeignKey("roles.id"))
    level = Column(Integer, default=0)  # 0 = highest level
    
    # Configuration
    is_system_role = Column(Boolean, default=False)  # Cannot be deleted
    is_active = Column(Boolean, default=True)
    color = Column(String(7))  # Hex color for UI
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    # Relationships
    parent_role = relationship("Role", remote_side=[id], back_populates="child_roles")
    child_roles = relationship(
        "Role",
        back_populates="parent_role",
        overlaps="parent_role",
    )
    permissions = relationship("RolePermission", back_populates="role")
    user_roles = relationship("UserRole", back_populates="role")

class Permission(Base):
    """
    Individual permissions that can be granted to roles.
    Supports resource-specific and action-specific permissions.
    """
    __tablename__ = "permissions"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False, unique=True, index=True)
    display_name = Column(String(200), nullable=False)
    description = Column(Text)
    
    # Permission Definition
    resource_type = Column(SQLAlchemyEnum(ResourceType), nullable=False, index=True)
    action_type = Column(SQLAlchemyEnum(ActionType), nullable=False, index=True)
    scope = Column(SQLAlchemyEnum(PermissionScope), nullable=False, index=True)
    
    # Conditions (JSON for flexible permission rules)
    conditions = Column(JSON)  # e.g., {"owner_only": true, "status": ["active"]}
    
    # Configuration
    is_system_permission = Column(Boolean, default=False)
    is_active = Column(Boolean, default=True)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    # Relationships
    role_permissions = relationship("RolePermission", back_populates="permission")

class RolePermission(Base):
    """
    Association table linking roles to permissions with optional conditions.
    """
    __tablename__ = "role_permissions"

    id = Column(Integer, primary_key=True, index=True)
    role_id = Column(Integer, ForeignKey("roles.id"), nullable=False, index=True)
    permission_id = Column(Integer, ForeignKey("permissions.id"), nullable=False, index=True)
    
    # Override conditions for this role-permission combination
    conditions = Column(JSON)
    is_granted = Column(Boolean, default=True)  # Allow explicit denials
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    role = relationship("Role", back_populates="permissions")
    permission = relationship("Permission", back_populates="role_permissions")
    
    __table_args__ = (UniqueConstraint('role_id', 'permission_id', name='unique_role_permission'),)

class UserRole(Base):
    """
    Association table linking users to roles with scope restrictions.
    """
    __tablename__ = "user_roles"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    role_id = Column(Integer, ForeignKey("roles.id"), nullable=False, index=True)
    
    # Scope Restrictions
    organization_id = Column(Integer, ForeignKey("organizations.id"))  # If role is org-scoped
    project_id = Column(Integer, ForeignKey("projects.id"))  # If role is project-scoped
    
    # Validity
    is_active = Column(Boolean, default=True)
    valid_from = Column(DateTime(timezone=True), server_default=func.now())
    valid_until = Column(DateTime(timezone=True))
    
    # Assignment Info
    assigned_by = Column(Integer, ForeignKey("users.id"))
    assignment_reason = Column(Text)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    # Relationships
    user = relationship("User", foreign_keys=[user_id])
    role = relationship("Role", back_populates="user_roles")
    assigned_by_user = relationship("User", foreign_keys=[assigned_by])
    organization = relationship("Organization")
    project = relationship("Project")

class AuditLog(Base):
    """
    Audit log for tracking user actions and system events.
    """
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), index=True)
    
    # Action Details
    action = Column(String(100), nullable=False, index=True)
    resource_type = Column(String(50), nullable=False, index=True)
    resource_id = Column(String(100), index=True)  # String to support various ID types
    
    # Context
    project_id = Column(Integer, ForeignKey("projects.id"), index=True)
    organization_id = Column(Integer, ForeignKey("organizations.id"), index=True)
    
    # Details
    description = Column(Text)
    old_values = Column(JSON)  # Previous state
    new_values = Column(JSON)  # New state
    metadata_json = Column(JSON)  # Additional context
    
    # Request Info
    ip_address = Column(String(45))  # IPv6 compatible
    user_agent = Column(Text)
    request_id = Column(String(100))
    
    # Result
    success = Column(Boolean, default=True)
    error_message = Column(Text)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now(), index=True)
    
    # Relationships
    user = relationship("User")
    project = relationship("Project")
    organization = relationship("Organization")

class SystemSetting(Base):
    """
    System-wide configuration settings manageable by admins.
    """
    __tablename__ = "system_settings"

    id = Column(Integer, primary_key=True, index=True)
    key = Column(String(100), nullable=False, unique=True, index=True)
    value = Column(JSON, nullable=False)
    
    # Metadata
    category = Column(String(50), nullable=False, index=True)
    description = Column(Text)
    data_type = Column(String(20), nullable=False)  # string, number, boolean, json, etc.
    
    # Validation
    validation_rules = Column(JSON)  # JSON schema or validation rules
    is_sensitive = Column(Boolean, default=False)  # Hide value in UI
    
    # Access Control
    requires_restart = Column(Boolean, default=False)
    min_role_level = Column(Integer, default=0)  # Minimum role level to modify
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    updated_by = Column(Integer, ForeignKey("users.id"))
    
    # Relationships
    updated_by_user = relationship("User")

class AdminAction(Base):
    """
    Special admin actions that require elevated privileges and logging.
    """
    __tablename__ = "admin_actions"

    id = Column(Integer, primary_key=True, index=True)
    admin_user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    
    # Action Details
    action_type = Column(String(50), nullable=False, index=True)
    target_user_id = Column(Integer, ForeignKey("users.id"), index=True)
    target_resource_type = Column(String(50))
    target_resource_id = Column(String(100))
    
    # Action Data
    action_data = Column(JSON)
    reason = Column(Text, nullable=False)
    
    # Approval (for sensitive actions)
    requires_approval = Column(Boolean, default=False)
    approved_by = Column(Integer, ForeignKey("users.id"))
    approved_at = Column(DateTime(timezone=True))
    approval_notes = Column(Text)
    
    # Execution
    executed_at = Column(DateTime(timezone=True))
    execution_result = Column(JSON)
    success = Column(Boolean)
    error_message = Column(Text)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    admin_user = relationship("User", foreign_keys=[admin_user_id])
    target_user = relationship("User", foreign_keys=[target_user_id])
    approver = relationship("User", foreign_keys=[approved_by])





