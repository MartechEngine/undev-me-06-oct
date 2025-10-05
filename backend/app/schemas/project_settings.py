from __future__ import annotations

from typing import Dict, Any, List
from pydantic import BaseModel, Field, field_validator

from app.services.domain_normalize import normalize_domain


ALLOWED_SETTINGS_KEYS = {
    "ui_industry",
    "competitor_domains",
    "crawl_depth",
    "notify_on_complete",
    # New nested settings group for feature/module availability flags
    "modules",
}

# Default settings returned to clients; API merges these with stored settings
DEFAULT_SETTINGS: Dict[str, Any] = {
    "notify_on_complete": True,
    "modules": {
        "dcs": True,            # DCS (Domain Condition Score) surfaces
        "acs": True,            # ACS (AI Citation Score) surfaces
        "visual_health": True,  # Visual Health Check / Screenshots
        "ai_summary": True,     # AI Summary views
    },
}


class ProjectSettingsOut(BaseModel):
    project_id: int = Field(..., description="Project ID")
    settings: Dict[str, Any] = Field(default_factory=dict, description="Project-level settings blob")


class ProjectSettingsUpdate(BaseModel):
    # Accept partial updates for settings blob
    settings: Dict[str, Any] = Field(default_factory=dict, description="Updated settings to merge/replace")

    @field_validator("settings")
    @classmethod
    def validate_settings(cls, value: Dict[str, Any]) -> Dict[str, Any]:
        unexpected = set(value.keys()) - ALLOWED_SETTINGS_KEYS
        if unexpected:
            raise ValueError(f"Unsupported settings keys: {sorted(unexpected)}")

        sanitized: Dict[str, Any] = {}
        if "ui_industry" in value:
            sanitized["ui_industry"] = str(value["ui_industry"]).strip() or None

        if "crawl_depth" in value:
            depth = value["crawl_depth"]
            if depth is None:
                sanitized["crawl_depth"] = None
            else:
                try:
                    depth_int = int(depth)
                except (TypeError, ValueError):
                    raise ValueError("crawl_depth must be an integer")
                if depth_int < 0:
                    raise ValueError("crawl_depth must be >= 0")
                sanitized["crawl_depth"] = depth_int

        if "notify_on_complete" in value:
            sanitized["notify_on_complete"] = bool(value["notify_on_complete"])

        if "competitor_domains" in value:
            domains = value["competitor_domains"]
            if domains is None:
                sanitized["competitor_domains"] = []
            elif not isinstance(domains, list):
                raise ValueError("competitor_domains must be a list")
            else:
                normalized_domains: List[str] = []
                for item in domains:
                    try:
                        norm = normalize_domain(str(item))
                    except ValueError as exc:
                        raise ValueError(f"Invalid competitor domain: {item} ({exc.args[0] if exc.args else exc})")
                    if norm in normalized_domains:
                        continue
                    normalized_domains.append(norm)
                sanitized["competitor_domains"] = normalized_domains[:4]

        # Nested module flags (boolean), deep-merge with defaults where not provided
        if "modules" in value:
            modules = value["modules"]
            if modules is None:
                sanitized["modules"] = dict(DEFAULT_SETTINGS.get("modules", {}))
            elif not isinstance(modules, dict):
                raise ValueError("modules must be an object")
            else:
                allowed_flags = ["dcs", "acs", "visual_health", "ai_summary"]
                merged = dict(DEFAULT_SETTINGS.get("modules", {}))
                for k in allowed_flags:
                    if k in modules:
                        merged[k] = bool(modules[k])
                sanitized["modules"] = merged

        return sanitized
