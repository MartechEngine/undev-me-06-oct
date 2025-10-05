# Project Management System

## Overview
Complete project management system with multi-domain support (one primary + up to four competitor domains), domain validation, and integrations, following the project structure from `/New folder/00_Project_Structure_and_Codebase_Organization.md` and aligned with `sitemap.md` and the new architecture in `ADR-0004_multi_domain_projects.md`.

## 1. Backend Structure (backend/app/api/v1/routers/projects.py)

### 1.1 Project Router Implementation
```python
from fastapi import APIRouter, Depends, HTTPException
from typing import List
from app.db.schemas.project import (
    ProjectCreate,
    ProjectResponse,
    ProjectDomainCreate,
    ProjectDomainResponse,
    ProjectDomainUpdate,
)
from app.services.project_service import ProjectService
from app.services.project_domain_service import ProjectDomainService
from app.services.domain_validation_service import DomainValidationService
from app.api.dependencies import get_current_user

router = APIRouter(prefix="/projects", tags=["projects"])

@router.post("/", response_model=ProjectResponse)
async def create_project(
    project: ProjectCreate,
    current_user = Depends(get_current_user),
    project_service: ProjectService = Depends(),
):
    if current_user.verification_state != "verified":
        raise HTTPException(status_code=403, detail="Email verification required")

    return await project_service.create_project(current_user.id, project)

@router.get("/", response_model=List[ProjectResponse])
async def get_user_projects(
    current_user = Depends(get_current_user),
    project_service: ProjectService = Depends(),
):
    return await project_service.get_user_projects(current_user.id)

@router.get("/{project_id}", response_model=ProjectResponse)
async def get_project(
    project_id: int,
    current_user = Depends(get_current_user),
    project_service: ProjectService = Depends(),
):
    project = await project_service.get_project(project_id)
    if project.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Project not found")
    return project

@router.get("/{project_id}/domains", response_model=List[ProjectDomainResponse])
async def get_project_domains(
    project_id: int,
    current_user = Depends(get_current_user),
    domain_service: ProjectDomainService = Depends(),
):
    await ProjectService.ensure_access(current_user.id, project_id)
    return await domain_service.list_domains(project_id)

@router.post("/{project_id}/domains", response_model=ProjectDomainResponse)
async def add_project_domain(
    project_id: int,
    domain: ProjectDomainCreate,
    current_user = Depends(get_current_user),
    domain_service: ProjectDomainService = Depends(),
):
    await ProjectService.ensure_access(current_user.id, project_id)
    return await domain_service.add_domain(project_id, domain)

@router.patch("/{project_id}/domains/{domain_id}", response_model=ProjectDomainResponse)
async def update_project_domain(
    project_id: int,
    domain_id: int,
    payload: ProjectDomainUpdate,
    current_user = Depends(get_current_user),
    domain_service: ProjectDomainService = Depends(),
):
    await ProjectService.ensure_access(current_user.id, project_id)
    return await domain_service.update_domain(project_id, domain_id, payload)

@router.delete("/{project_id}/domains/{domain_id}")
async def delete_project_domain(
    project_id: int,
    domain_id: int,
    current_user = Depends(get_current_user),
    domain_service: ProjectDomainService = Depends(),
):
    await ProjectService.ensure_access(current_user.id, project_id)
    await domain_service.remove_domain(project_id, domain_id)
    return {"status": "deleted"}

@router.post("/{project_id}/domains/{domain_id}/validate")
async def validate_project_domain(
    project_id: int,
    domain_id: int,
    current_user = Depends(get_current_user),
    validation_service: DomainValidationService = Depends(),
):
    await ProjectService.ensure_access(current_user.id, project_id)
    return await validation_service.queue_validation(domain_id)
```


### 2.1 Project Service Implementation
```python
from app.db.models.project import Project
from app.db.schemas.project import ProjectCreate, ProjectUpdate
from app.services.project_domain_service import ProjectDomainService
from app.services.domain_validation_service import DomainValidationService

MAX_PROJECTS_PER_USER = 10

class ProjectService:
    def __init__(self, db):
        self.db = db
        self.domain_service = ProjectDomainService(db)
        self.validation_service = DomainValidationService(db)

    async def create_project(self, user_id: int, project_data: ProjectCreate):
        # Enforce project limits per user
        count = await self.db.fetch_val("SELECT COUNT(*) FROM projects WHERE user_id = $1", user_id)
        if count >= MAX_PROJECTS_PER_USER:
            raise ValueError("Project limit reached")

        project = await self.db.fetch_one("""
            INSERT INTO projects (user_id, name, description)
            VALUES ($1, $2, $3)
            RETURNING *
        """, user_id, project_data.name, project_data.description)

        # Persist primary domain via domain service (handles validation queueing)
        await self.domain_service.add_primary_domain(
            project_id=project["id"],
            domain=project_data.primary_domain,
            user_id=user_id,
        )

        return await self.get_project(project["id"])

    async def get_user_projects(self, user_id: int):
        return await self.db.fetch_all("""
            SELECT p.*, 
                   COUNT(s.id) as scan_count,
                   MAX(s.completed_at) as last_scan_at,
                   d.domain AS primary_domain
            FROM projects p
            LEFT JOIN site_scans s ON p.id = s.project_id
            LEFT JOIN project_domains d ON p.primary_domain_id = d.id
            WHERE p.user_id = $1
            GROUP BY p.id, d.domain
            ORDER BY p.created_at DESC
        """, user_id)

    @staticmethod
    async def ensure_access(user_id: int, project_id: int):
        exists = await Project.query.where(
            (Project.id == project_id) & (Project.user_id == user_id)
        ).gino.first()
        if not exists:
            raise HTTPException(status_code=404, detail="Project not found")


class DomainValidationService:
    def __init__(self, db):
        self.db = db

    async def queue_validation(self, domain_id: int):
        domain = await self.db.fetch_one(
            """SELECT id, project_id, domain, type FROM project_domains WHERE id = $1""",
            domain_id,
        )
        if not domain:
            raise ValueError("Domain not found")

        await self.db.execute(
            """UPDATE project_domains SET validation_state = 'validating', updated_at = NOW()
                WHERE id = $1""",
            domain_id,
        )

        # Primary domains require ownership validation; competitors skip ownership but must resolve.
        validation_task.delay(domain_id, domain["domain"], domain["type"])
        return {"status": "queued"}

    async def apply_results(self, domain_id: int, results: dict):
        overall_status = "valid" if all(r["status"] == "passed" for r in results.values()) else "invalid"
        await self.db.execute(
            """UPDATE project_domains SET validation_state = $1, updated_at = NOW()
                WHERE id = $2""",
            overall_status,
            domain_id,
        )
        await self._record_results(domain_id, results)
        await ProjectEventService.log_event(
            project_id=results["project_id"],
            event_type="DOMAIN_VALIDATION_UPDATED",
            payload={"domain_id": domain_id, "status": overall_status},
        )
```

## 4. Frontend Structure (frontend/src/app/app/[projectId]/projects/)

### 4.1 Project List Page (frontend/src/app/app/[projectId]/projects/page.tsx)
```typescript
'use client';

import { useState, useEffect } from 'react';
import { ProjectCard } from '@/components/projects/ProjectCard';
import { CreateProjectModal } from '@/components/projects/CreateProjectModal';
import { useAuth } from '@/hooks/useAuth';
import { projectService } from '@/services/projectService';

interface Project {
  id: number;
  name: string;
  domain: string;
  domain_validation_state: string;
  scan_count: number;
  last_scan_at: string | null;
  created_at: string;
}

export default function ProjectsPage() {
  const [projects, setProjects] = useState<Project[]>([]);
  const [showCreateModal, setShowCreateModal] = useState(false);
  const [isLoading, setIsLoading] = useState(true);
  const { isVerified } = useAuth();

  useEffect(() => {
    loadProjects();
  }, []);

  const loadProjects = async () => {
    try {
      const data = await projectService.getUserProjects();
      setProjects(data);
    } catch (error) {
      console.error('Failed to load projects:', error);
    } finally {
      setIsLoading(false);
    }
  };

  const handleProjectCreated = (newProject: Project) => {
    setProjects([newProject, ...projects]);
    setShowCreateModal(false);
  };

  if (!isVerified) {
    return (
      <div className="verification-required">
        <h2>Email Verification Required</h2>
        <p>Please verify your email to create and manage projects.</p>
      </div>
    );
  }

  return (
    <div className="projects-page">
      <div className="page-header">
        <h1>Projects</h1>
        <button 
          onClick={() => setShowCreateModal(true)}
          className="create-project-btn"
        >
          Create New Project
        </button>
      </div>

      {isLoading ? (
        <div className="loading-state">Loading projects...</div>
      ) : projects.length === 0 ? (
        <div className="empty-state">
          <h3>No projects yet</h3>
          <p>Create your first project to get started with SEO analysis.</p>
          <button onClick={() => setShowCreateModal(true)}>
            Create Project
          </button>
        </div>
      ) : (
        <div className="projects-grid">
          {projects.map(project => (
            <ProjectCard 
              key={project.id} 
              project={project}
              onUpdate={loadProjects}
            />
          ))}
        </div>
      )}

      {showCreateModal && (
        <CreateProjectModal
          onClose={() => setShowCreateModal(false)}
          onProjectCreated={handleProjectCreated}
        />
      )}
    </div>
  );
}
```

### 4.2 Project Card Component (frontend/src/components/projects/ProjectCard.tsx)
```typescript
import { useState } from 'react';
import { formatDistanceToNow } from 'date-fns';

interface ProjectCardProps {
  project: Project;
  onUpdate: () => void;
}

export const ProjectCard: React.FC<ProjectCardProps> = ({ project, onUpdate }) => {
  const [isValidating, setIsValidating] = useState(false);

  const getValidationStatusColor = (state: string) => {
    const colors = {
      pending: 'gray',
      validating: 'blue',
      valid: 'green',
      invalid: 'red',
      failed: 'red'
    };
    return colors[state] || 'gray';
  };

  const handleValidateDomain = async () => {
    setIsValidating(true);
    try {
      await projectService.validateDomain(project.id);
      onUpdate();
    } catch (error) {
      console.error('Validation failed:', error);
    } finally {
      setIsValidating(false);
    }
  };

  return (
    <div className="project-card">
      <div className="card-header">
        <h3>{project.name}</h3>
        <div className={`validation-badge ${getValidationStatusColor(project.domain_validation_state)}`}>
          {project.domain_validation_state}
        </div>
      </div>

      <div className="card-content">
        <div className="domain-info">
          <span className="label">Domain:</span>
          <span className="domain">{project.domain}</span>
        </div>

        <div className="project-stats">
          <div className="stat">
            <span className="value">{project.scan_count}</span>
            <span className="label">Scans</span>
          </div>
          <div className="stat">
            <span className="value">
              {project.last_scan_at 
                ? formatDistanceToNow(new Date(project.last_scan_at), { addSuffix: true })
                : 'Never'
              }
            </span>
            <span className="label">Last Scan</span>
          </div>
        </div>
      </div>

      <div className="card-actions">
        <button onClick={() => window.location.href = `/app/${project.id}/dashboard`}>
          Open Project
        </button>
        
        {project.domain_validation_state === 'pending' && (
          <button 
            onClick={handleValidateDomain}
            disabled={isValidating}
          >
            {isValidating ? 'Validating...' : 'Validate Domain'}
          </button>
        )}
      </div>
    </div>
  );
};
```

## 5. Database Models (backend/app/db/models/project.py)

### 5.1 SQLAlchemy Models
```python
from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, JSON, Enum
from sqlalchemy.orm import relationship
from app.db.base import Base

class Project(Base):
    __tablename__ = "projects"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    name = Column(String(255), nullable=False)
    description = Column(Text)
    status = Column(String(20), default="active")
    settings = Column(JSON, default={})
    primary_domain = Column(String(255))
    primary_domain_id = Column(Integer, ForeignKey("project_domains.id"))
    created_at = Column(DateTime)
    updated_at = Column(DateTime)
    
    # Relationships
    user = relationship("User", back_populates="projects")
    scans = relationship("SiteScan", back_populates="project")
    primary_domain_ref = relationship("ProjectDomain", foreign_keys=[primary_domain_id])
    domains = relationship("ProjectDomain", back_populates="project")

class ProjectDomain(Base):
    __tablename__ = "project_domains"

    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False)
    domain = Column(String(255), nullable=False)
    type = Column(Enum("primary", "competitor", name="project_domain_type"), nullable=False)
    position = Column(Integer, default=0)
    validation_state = Column(String(20), default="pending")
    integrations = Column(JSON, default={})
    created_at = Column(DateTime)
    updated_at = Column(DateTime)

    project = relationship("Project", back_populates="domains")
    validation_results = relationship("DomainValidationResult", back_populates="domain")

class DomainValidationResult(Base):
    __tablename__ = "domain_validation_results"

    id = Column(Integer, primary_key=True, index=True)
    domain_id = Column(Integer, ForeignKey("project_domains.id"), nullable=False)
    validation_type = Column(String(50), nullable=False)
    status = Column(String(20), nullable=False)
    result_data = Column(JSON)
    error_message = Column(Text)
    validated_at = Column(DateTime)

    domain = relationship("ProjectDomain", back_populates="validation_results")

class ProjectEvent(Base):
    __tablename__ = "project_events"

    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False)
    event_type = Column(String(50), nullable=False)
    payload = Column(JSON, default={})
    created_at = Column(DateTime)
```

## Next Steps
Proceed to **05_DCS_SCORING_ENGINE.md** for the site audit and scoring system implementation.
