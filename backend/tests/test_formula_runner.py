from __future__ import annotations

from types import SimpleNamespace
from app.services.formula_runner import fill_missing_rule_scores


class DummyCatalog:
    def __init__(self):
        self._weights = {"technical": 1.0}
        self._rules = {
            "technical": {
                "sample_numeric": {"formula": "min(100, value)", "weight": 1.0, "enabled": True},
                "mobile_friendly": {"formula": "psi_mobile_score", "weight": 1.0, "enabled": True},
            }
        }

    def get_pillar_weights(self):
        return self._weights

    def get_rules_for_pillar(self, name: str):
        return self._rules.get(name, {})


def test_fill_missing_rule_scores_basic():
    analyzer_results = {}
    context = {"value": 75, "psi_mobile_score": 60}
    cat = DummyCatalog()

    fill_missing_rule_scores(analyzer_results, context=context, catalog=cat)  # type: ignore[arg-type]

    # Expect both rules to be populated with 0..1 badness = 1 - (value/100)
    assert "sample_numeric" in analyzer_results
    assert "mobile_friendly" in analyzer_results

    s1 = analyzer_results["sample_numeric"]["score"]
    s2 = analyzer_results["mobile_friendly"]["score"]
    assert 0.0 <= s1 <= 1.0
    assert 0.0 <= s2 <= 1.0
    # 75 -> 0.25 badness; 60 -> 0.40 badness
    assert abs(s1 - 0.25) < 1e-6
    assert abs(s2 - 0.40) < 1e-6
