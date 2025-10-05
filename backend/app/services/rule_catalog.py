from __future__ import annotations

import yaml
import os
from typing import Dict, Any, Optional
from pathlib import Path
from app.core.config import settings
import json
import os


class RuleCatalog:
    """Loader and manager for DCS scoring rules from YAML manifest."""

    def __init__(self, config_path: Optional[str] = None):
        if config_path is None:
            # Default path relative to this file
            config_path = Path(__file__).parent.parent / "config" / "dcs_rules.yaml"

        self.config_path = Path(config_path)
        self._rules = None
        self._load_rules()

    def _load_rules(self) -> None:
        """Load rules from YAML file."""
        if not self.config_path.exists():
            raise FileNotFoundError(f"Rule catalog not found: {self.config_path}")

        with open(self.config_path, 'r', encoding='utf-8') as f:
            self._rules = yaml.safe_load(f)

        if not self._rules:
            raise ValueError("Empty or invalid rule catalog")

        # Validate structure
        self._validate_rules()

    def _validate_rules(self) -> None:
        """Validate the loaded rules structure."""
        required_keys = ['version', 'scoring_version', 'pillars']
        for key in required_keys:
            if key not in self._rules:
                raise ValueError(f"Missing required key: {key}")

        if 'pillars' not in self._rules:
            raise ValueError("No pillars defined")

        for pillar_name, pillar_data in self._rules['pillars'].items():
            if 'weight' not in pillar_data or 'rules' not in pillar_data:
                raise ValueError(f"Invalid pillar structure: {pillar_name}")

    def get_version(self) -> str:
        """Get the scoring version."""
        return self._rules['scoring_version']

    def get_pillar_weights(self) -> Dict[str, float]:
        """Get pillar weights as a dict."""
        return {name: data['weight'] for name, data in self._rules['pillars'].items()}

    def get_rules_for_pillar(self, pillar_name: str) -> Dict[str, Any]:
        """Get all rules for a specific pillar."""
        pillar = self._rules['pillars'].get(pillar_name)
        if not pillar:
            return {}
        return pillar.get('rules', {})

    def get_all_rules(self) -> Dict[str, Dict[str, Any]]:
        """Get all rules organized by pillar."""
        result = {}
        for pillar_name, pillar_data in self._rules['pillars'].items():
            result[pillar_name] = pillar_data.get('rules', {})
        return result

    def get_rule(self, pillar_name: str, rule_name: str) -> Optional[Dict[str, Any]]:
        """Get a specific rule."""
        rules = self.get_rules_for_pillar(pillar_name)
        return rules.get(rule_name)

    def get_rule_by_name(self, rule_name: str) -> Optional[Dict[str, Any]]:
        """Find a rule by its machine key or human-friendly display name across all pillars.

        - Machine key example: 'performance_score'
        - Display name example: 'Performance Score'
        """
        # First pass: match by machine key
        all_rules = self.get_all_rules()
        for _pillar, rules in all_rules.items():
            if rule_name in rules:
                return rules[rule_name]
        # Second pass: match by display name
        for _pillar, rules in all_rules.items():
            for _key, cfg in rules.items():
                if isinstance(cfg, dict) and cfg.get("name") == rule_name:
                    return cfg
        return None

    def reload(self) -> None:
        """Reload rules from file (useful for development)."""
        self._load_rules()


# Global instance
_rule_catalog = None

def _active_catalog_path_from_settings_or_file() -> Optional[str]:
    """Resolve an override catalog path from settings or a local config file.

    Priority:
    1) settings.ACTIVE_CATALOG_PATH (absolute path to YAML)
    2) <LOCAL_STORAGE_DIR>/config/active_catalog.json {"config_path": "/abs/path.yaml"}
    """
    # Env/settings override
    path = getattr(settings, "ACTIVE_CATALOG_PATH", None)
    if isinstance(path, str) and path.strip():
        return path
    # Local file override
    try:
        base = os.path.join(settings.LOCAL_STORAGE_DIR, "config")
        os.makedirs(base, exist_ok=True)
        cfg_path = os.path.join(base, "active_catalog.json")
        if os.path.exists(cfg_path):
            with open(cfg_path, "r", encoding="utf-8") as f:
                obj = json.load(f)
                cpath = obj.get("config_path")
                if isinstance(cpath, str) and os.path.exists(cpath):
                    return cpath
    except Exception:
        return None
    return None

def get_rule_catalog() -> RuleCatalog:
    """Get the global rule catalog instance."""
    global _rule_catalog
    if _rule_catalog is None:
        override = _active_catalog_path_from_settings_or_file()
        _rule_catalog = RuleCatalog(override) if override else RuleCatalog()
    return _rule_catalog


def load_rule_catalog(config_path: Optional[str] = None) -> RuleCatalog:
    """Load a new rule catalog instance."""
    return RuleCatalog(config_path)


def activate_catalog_path(config_path: str) -> Dict[str, Any]:
    """Activate a specific catalog YAML path and reset the global cache.

    Persists the selection under LOCAL_STORAGE_DIR/config/active_catalog.json so it survives restarts.
    """
    if not isinstance(config_path, str) or not os.path.exists(config_path):
        raise FileNotFoundError(f"Catalog path not found: {config_path}")
    base = os.path.join(settings.LOCAL_STORAGE_DIR, "config")
    os.makedirs(base, exist_ok=True)
    cfg_path = os.path.join(base, "active_catalog.json")
    with open(cfg_path, "w", encoding="utf-8") as f:
        json.dump({"config_path": os.path.abspath(config_path)}, f)
    # Reset global to force reload on next access
    global _rule_catalog
    _rule_catalog = None
    return {"config_path": os.path.abspath(config_path)}


def get_active_catalog_info() -> Dict[str, Any]:
    """Return information about the currently active catalog (path, version)."""
    rc = get_rule_catalog()
    return {
        "config_path": str(getattr(rc, "config_path", "")),
        "scoring_version": rc.get_version(),
    }




