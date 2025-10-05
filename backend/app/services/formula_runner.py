from __future__ import annotations

import ast
from typing import Any, Dict

from app.services.rule_catalog import RuleCatalog


_ALLOWED_FUNCS = {"min": min, "max": max}
_ALLOWED_NODES = (
    ast.Expression,
    ast.BinOp,
    ast.UnaryOp,
    ast.Num,
    ast.Load,
    ast.Name,
    ast.Add,
    ast.Sub,
    ast.Mult,
    ast.Div,
    ast.Pow,
    ast.Mod,
    ast.Call,
    ast.Tuple,
)


def _safe_eval(expr: str, context: Dict[str, Any]) -> float:
    """Safely evaluate a simple arithmetic expression against a numeric context.

    Supports +, -, *, /, %, **, Name lookups from context, and min/max(...).
    Returns float value; raises ValueError on invalid input.
    """
    try:
        tree = ast.parse(expr, mode="eval")
    except Exception as e:
        raise ValueError(f"Invalid formula: {expr}") from e

    def _eval(node: ast.AST) -> float:
        if not isinstance(node, _ALLOWED_NODES):
            raise ValueError("Disallowed expression in formula")
        if isinstance(node, ast.Expression):
            return _eval(node.body)
        if isinstance(node, ast.Num):
            return float(node.n)
        if isinstance(node, ast.Name):
            if node.id not in context:
                raise ValueError(f"Unknown variable: {node.id}")
            return float(context[node.id])
        if isinstance(node, ast.UnaryOp):
            v = _eval(node.operand)
            if isinstance(node.op, ast.USub):
                return -v
            if isinstance(node.op, ast.UAdd):
                return +v
            raise ValueError("Unsupported unary op")
        if isinstance(node, ast.BinOp):
            a = _eval(node.left)
            b = _eval(node.right)
            if isinstance(node.op, ast.Add):
                return a + b
            if isinstance(node.op, ast.Sub):
                return a - b
            if isinstance(node.op, ast.Mult):
                return a * b
            if isinstance(node.op, ast.Div):
                return a / b
            if isinstance(node.op, ast.Mod):
                return a % b
            if isinstance(node.op, ast.Pow):
                return a ** b
            raise ValueError("Unsupported binary op")
        if isinstance(node, ast.Call):
            if not isinstance(node.func, ast.Name) or node.func.id not in _ALLOWED_FUNCS:
                raise ValueError("Unsupported function")
            fn = _ALLOWED_FUNCS[node.func.id]
            args = [_eval(a) for a in node.args]
            return float(fn(*args))
        if isinstance(node, ast.Tuple):
            # Evaluate to last element value
            vals = [_eval(elt) for elt in node.elts]
            return float(vals[-1] if vals else 0.0)
        raise ValueError("Unsupported expression node")

    return float(_eval(tree))


def fill_missing_rule_scores(
    analyzer_results: Dict[str, Any],
    *,
    context: Dict[str, Any],
    catalog: RuleCatalog,
) -> None:
    """Fill missing analyzer_results[rule_id]['score'] using catalog formulas and context.

    - Interprets formulas found in YAML when analyzer score is absent.
    - Converts values in 0..100 range to a 0..1 badness score where lower=better.
    - Known formula alias: 'direct_value' expects a numeric variable 'value' or
      a context variable with the rule_id name.
    """
    pillars = catalog.get_pillar_weights().keys()
    for pillar in pillars:
        rules = catalog.get_rules_for_pillar(pillar)
        for rule_id, cfg in rules.items():
            if rule_id in analyzer_results and isinstance(analyzer_results[rule_id], dict) and "score" in analyzer_results[rule_id]:
                continue
            # Compute from formula
            formula = str(cfg.get("formula") or "direct_value").strip()
            try:
                if formula == "direct_value":
                    # Try: direct 0..100 value from context under rule_id
                    val = float(context.get(rule_id) if rule_id in context else context.get("value", 0.0))
                else:
                    # Evaluate expression in context
                    val = _safe_eval(formula, context)
                # Normalize to 0..1 badness (lower is better)
                score = 1.0 - max(0.0, min(1.0, (val / 100.0)))
                analyzer_results[rule_id] = {"score": score}
            except Exception:
                # Skip if we cannot compute
                continue
