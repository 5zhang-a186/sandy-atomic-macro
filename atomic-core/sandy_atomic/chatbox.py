"""Chatbox 后端适配层：只接收文本并返回文本，不读取或执行用户业务文件。"""
from __future__ import annotations

import json

from .assembler import build_script
from .plan import validate_plan


def generate_code(llm_plan_text: str) -> dict:
    """把 LLM 返回的 JSON 文本转换为供前端展示的完整代码。"""
    plan = json.loads(llm_plan_text)
    steps = validate_plan(plan)
    return {
        "ok": True,
        "intent": plan.get("intent", ""),
        "step_count": len(steps),
        "code": build_script(plan),
    }
