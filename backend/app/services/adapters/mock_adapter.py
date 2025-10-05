from __future__ import annotations
from typing import Dict, Any

from .base import ProviderAdapter


class MockAdapter(ProviderAdapter):
    """Deterministic mock adapter for Phase 3 tests.

    - estimate: returns a constant cost per call unless overridden by params["_estimate"].
    - call: returns a simple echo payload; raises if endpoint == "fail".
    """

    DEFAULT_COST = 10

    def estimate(self, endpoint: str, params: Dict[str, Any]) -> int:
        override = params.get("_estimate")
        try:
            return int(override) if override is not None else self.DEFAULT_COST
        except Exception:
            return self.DEFAULT_COST

    def call(self, endpoint: str, params: Dict[str, Any]) -> Dict[str, Any]:
        if endpoint == "fail":
            raise RuntimeError("Injected provider failure")
        return {
            "provider": "mock",
            "endpoint": endpoint,
            "params": params,
            "ok": True,
        }




