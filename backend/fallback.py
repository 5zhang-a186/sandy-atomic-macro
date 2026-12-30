# -*- coding: utf-8 -*-
"""模型不可用时，按命中案例的 fallback_plan 做本地规则降级。"""
from __future__ import annotations

import copy
from typing import Any, Dict, Optional


DATE_RULES = (
    (("昨天", "昨日"), "昨日"),
    (("上月", "上个月"), "上月"),
    (("今天", "今日"), "今日"),
)


def infer_date_expression(user_input: str, default: str = "今日") -> str:
    text = user_input or ""
    for words, expression in DATE_RULES:
        if any(word in text for word in words):
            return expression
    return default


def _replace_placeholders(value: Any, params: Dict[str, Any]) -> Any:
    if isinstance(value, str):
        for key, raw in params.items():
            if raw in (None, ""):
                continue
            value = value.replace("{{" + str(key).upper() + "}}", str(raw))
        return value
    if isinstance(value, dict):
        return {k: _replace_placeholders(v, params) for k, v in value.items()}
    if isinstance(value, list):
        return [_replace_placeholders(v, params) for v in value]
    return value


def _apply_date(plan: Dict[str, Any], expression: str) -> None:
    for step in plan.get("steps") or []:
        if step.get("macro") == "date.resolve":
            step.setdefault("params", {})["expression"] = expression


def build_fallback_plan(
    user_input: str,
    params: Optional[Dict[str, Any]],
    case: Optional[Dict[str, Any]],
) -> Optional[Dict[str, Any]]:
    if not case or not case.get("fallback_plan"):
        return None
    plan = copy.deepcopy(case["fallback_plan"])
    default_date = "今日"
    for step in plan.get("steps") or []:
        if step.get("macro") == "date.resolve":
            default_date = (step.get("params") or {}).get("expression") or default_date
            break
    _apply_date(plan, infer_date_expression(user_input, default_date))
    plan["request"] = user_input
    plan.setdefault("intent", case.get("intent") or "按命中案例组装原子宏")
    plan.setdefault("missing_inputs", [])
    return _replace_placeholders(plan, params or {})
