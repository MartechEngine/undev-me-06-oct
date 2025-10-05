from __future__ import annotations
from typing import Protocol, Dict, Any


class ProviderAdapter(Protocol):
    def estimate(self, endpoint: str, params: Dict[str, Any]) -> int: ...
    def call(self, endpoint: str, params: Dict[str, Any]) -> Dict[str, Any]: ...




