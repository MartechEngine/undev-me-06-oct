import threading
from functools import lru_cache
from pathlib import Path
from typing import Any, Dict, Optional

import yaml

from app.core.logging import get_logger

logger = get_logger(__name__)

_RULES_FILE = Path(__file__).resolve().parent.parent / "config" / "dcs_rules.yaml"
_lock = threading.RLock()


def _load_yaml(path: Path) -> Dict[str, Any]:
    with path.open("r", encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


class RuleCatalog:
    """
    Lightweight catalog for DCS rules backed by YAML config.

    Exposes helper methods to retrieve pillars and rules by name
    and returns the underlying dicts for easy consumption.
    """

    def __init__(self, rules_path: Optional[Path] = None):
        self._path = rules_path or _RULES_FILE
        self._cache: Optional[Dict[str, Any]] = None

    def _ensure_loaded(self) -> None:
        with _lock:
            if self._cache is None:
                if not self._path.exists():
                    raise FileNotFoundError(f"Rules file not found: {self._path}")
                self._cache = _load_yaml(self._path)
                logger.info(f"Loaded DCS rules catalog from {self._path}")

    def reload(self) -> None:
        """Force-reload the catalog from disk."""
        with _lock:
            self._cache = None
        self._ensure_loaded()

    def raw(self) -> Dict[str, Any]:
        """Return the full catalog dict."""
        self._ensure_loaded()
        return dict(self._cache or {})

    def get_pillar(self, pillar_name: str) -> Optional[Dict[str, Any]]:
        self._ensure_loaded()
        pillars = (self._cache or {}).get("pillars", {})
        return pillars.get(pillar_name)

    def get_rule(self, pillar_name: str, rule_key: str) -> Optional[Dict[str, Any]]:
        pillar = self.get_pillar(pillar_name)
        if not pillar:
            return None
        rules = pillar.get("rules", {})
        return rules.get(rule_key)


@lru_cache(maxsize=1)
def get_catalog() -> RuleCatalog:
    """Singleton accessor for the RuleCatalog."""
    return RuleCatalog()
