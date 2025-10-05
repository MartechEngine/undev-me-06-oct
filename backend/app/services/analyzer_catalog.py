from __future__ import annotations

from typing import Dict, Any, Callable, List
from app.services.rule_catalog import get_rule_catalog


class AnalyzerCatalog:
    """Registry of analyzer functions for DCS scoring rules."""

    def __init__(self):
        self._analyzers: Dict[str, Callable] = {}
        self._register_builtin_analyzers()

    def _register_builtin_analyzers(self):
        """Register built-in analyzer functions."""
        self.register_analyzer("performance_score", self._analyze_performance_score)
        self.register_analyzer("crawlable_pages", self._analyze_crawlable_pages)
        self.register_analyzer("title_presence", self._analyze_title_presence)
        self.register_analyzer("meta_description", self._analyze_meta_description)
        self.register_analyzer("serp_position", self._analyze_serp_position)
        self.register_analyzer("backlinks", self._analyze_backlinks)
        self.register_analyzer("gsc_clicks", self._analyze_gsc_clicks)
        self.register_analyzer("accessibility", self._analyze_accessibility)
        self.register_analyzer("best_practices", self._analyze_best_practices)
        self.register_analyzer("structured_data", self._analyze_structured_data)

    def register_analyzer(self, rule_name: str, analyzer_func: Callable) -> None:
        """Register an analyzer function for a rule."""
        self._analyzers[rule_name] = analyzer_func

    def get_analyzer(self, rule_name: str) -> Callable:
        """Get analyzer function for a rule."""
        if rule_name not in self._analyzers:
            raise ValueError(f"No analyzer registered for rule: {rule_name}")
        return self._analyzers[rule_name]

    def list_analyzers(self) -> List[str]:
        """List all registered analyzer names."""
        return list(self._analyzers.keys())

    def _analyze_performance_score(self, data: Dict[str, Any], rule_config: Dict[str, Any]) -> float:
        """Analyze performance score from PSI data."""
        psi_data = data.get("psi_data", {})
        if not psi_data:
            return 0.0
        scores = [item.get("performance_score", 0) for item in psi_data.values()]
        return sum(scores) / len(scores) if scores else 0.0

    def _analyze_crawlable_pages(self, data: Dict[str, Any], rule_config: Dict[str, Any]) -> float:
        """Analyze crawlable pages ratio."""
        stats = data.get("overall_stats", {})
        total = stats.get("total_pages", 0)
        crawlable = stats.get("crawlable_pages", 0)
        return (crawlable / total * 100) if total > 0 else 0.0

    def _analyze_title_presence(self, data: Dict[str, Any], rule_config: Dict[str, Any]) -> float:
        """Analyze title tag presence."""
        pages = data.get("pages", {})
        if not pages:
            return 0.0
        with_title = sum(1 for p in pages.values() if p.get("title"))
        return (with_title / len(pages)) * 100

    def _analyze_meta_description(self, data: Dict[str, Any], rule_config: Dict[str, Any]) -> float:
        """Analyze meta description presence."""
        pages = data.get("pages", {})
        if not pages:
            return 0.0
        with_meta = sum(1 for p in pages.values() if p.get("meta_description"))
        return (with_meta / len(pages)) * 100

    def _analyze_serp_position(self, data: Dict[str, Any], rule_config: Dict[str, Any]) -> float:
        """Analyze SERP positions."""
        serp_data = data.get("serp_data", {})
        if not serp_data:
            return 0.0
        positions = [item.get("position", 0) for item in serp_data.values() if item.get("position", 0) > 0]
        if not positions:
            return 0.0
        avg_pos = sum(positions) / len(positions)
        return max(0, 100 - avg_pos * 10)  # Convert to score (lower position = higher score)

    def _analyze_backlinks(self, data: Dict[str, Any], rule_config: Dict[str, Any]) -> float:
        """Analyze backlink count."""
        # Placeholder - would need backlinks data
        return 0.0

    def _analyze_gsc_clicks(self, data: Dict[str, Any], rule_config: Dict[str, Any]) -> float:
        """Analyze GSC clicks."""
        gsc_data = data.get("gsc_data", {})
        if not gsc_data:
            return 0.0
        total_clicks = sum(item.get("clicks", 0) for item in gsc_data.values())
        return min(100, total_clicks)  # Cap at 100 for scoring

    def _analyze_accessibility(self, data: Dict[str, Any], rule_config: Dict[str, Any]) -> float:
        """Analyze accessibility score."""
        psi_data = data.get("psi_data", {})
        if not psi_data:
            return 0.0
        scores = [item.get("accessibility_score", 0) for item in psi_data.values()]
        return sum(scores) / len(scores) if scores else 0.0

    def _analyze_best_practices(self, data: Dict[str, Any], rule_config: Dict[str, Any]) -> float:
        """Analyze best practices score."""
        psi_data = data.get("psi_data", {})
        if not psi_data:
            return 0.0
        scores = [item.get("best_practices_score", 0) for item in psi_data.values()]
        return sum(scores) / len(scores) if scores else 0.0

    def _analyze_structured_data(self, data: Dict[str, Any], rule_config: Dict[str, Any]) -> float:
        """Analyze structured data presence."""
        pages = data.get("pages", {})
        if not pages:
            return 0.0
        with_schema = sum(1 for p in pages.values() if p.get("has_structured_data"))
        return (with_schema / len(pages)) * 100


# Global instance
_analyzer_catalog = None

def get_analyzer_catalog() -> AnalyzerCatalog:
    """Get the global analyzer catalog instance."""
    global _analyzer_catalog
    if _analyzer_catalog is None:
        _analyzer_catalog = AnalyzerCatalog()
    return _analyzer_catalog


def analyze_rule(rule_name: str, data: Dict[str, Any]) -> float:
    """Analyze a specific rule using registered analyzer."""
    catalog = get_analyzer_catalog()
    rule_catalog = get_rule_catalog()

    analyzer = catalog.get_analyzer(rule_name)
    rule_config = rule_catalog.get_rule_by_name(rule_name) or {}

    return analyzer(data, rule_config)




