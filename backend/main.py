# -*- coding: utf-8 -*-
"""Sandy：业务问答、原子宏规划与代码交付。"""
from __future__ import annotations

import json
import re
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Literal, Optional

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from . import config, fallback, llm

APP_ROOT = Path(__file__).resolve().parents[1]
# 原子宏引擎目录（白名单宏定义、规划提示词、确定性组装器）
ATOMIC_ROOT = APP_ROOT / "atomic-core"
# 结构化案例库：命中阈值以上才会作为规划参考与降级依据
CASE_LIBRARY = APP_ROOT / "knowledge" / "cases.json"
MIN_CASE_SCORE = 8
sys.path.insert(0, str(ATOMIC_ROOT))
from sandy_atomic.chatbox import generate_code  # noqa: E402
from sandy_atomic.plan import PlanError  # noqa: E402

app = FastAPI(title="Sandy 业务与原子宏平台", version="0.4.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])


class HistoryMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(max_length=6000)


class ChatRequest(BaseModel):
    conversation_id: Optional[str] = None
    user_input: str = Field(min_length=1, max_length=4000)
    params: Dict[str, Any] = {}
    skill_id: Optional[str] = None
    model: Optional[Dict[str, Any]] = None
    agent: Optional[Dict[str, Any]] = None
    rules: List[str] = []
    history: List[HistoryMessage] = []


def sse(event: str, data: Dict[str, Any]) -> str:
    return f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"


def ms(start: float) -> float:
    return round((time.perf_counter() - start) * 1000, 2)


def extract_json(text: str) -> Dict[str, Any]:
    fenced = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.S)
    candidate = fenced.group(1) if fenced else text[text.find("{"):text.rfind("}") + 1]
    if not candidate:
        raise ValueError("模型没有返回 JSON 计划")
    return json.loads(candidate)


def grams(text: str) -> set[str]:
    compact = "".join(re.findall(r"[\u4e00-\u9fffA-Za-z0-9]", text.lower()))
    return {compact[i:i + 2] for i in range(max(0, len(compact) - 1))}


def retrieve_case(query: str):
    cases = json.loads(CASE_LIBRARY.read_text(encoding="utf-8")).get("cases", [])
    query_lower, ranked = query.lower(), []
    for case in cases:
        keywords = case.get("keywords", [])
        haystack = " ".join([
            case.get("name", ""), case.get("intent", ""), *keywords,
            *case.get("examples", []), *case.get("steps", []),
        ])
        score = len(grams(query_lower) & grams(haystack))
        score += sum(10 for word in keywords if word.lower() in query_lower)
        ranked.append((score, case))
    ranked.sort(key=lambda item: item[0], reverse=True)
    if not ranked or ranked[0][0] < MIN_CASE_SCORE:
        return None, ranked[0][0] if ranked else 0
    return ranked[0][1], ranked[0][0]


def classify_intent(text: str) -> str:
    """保守分流：业务动作默认生成代码，知识问题直接回答。"""
    compact = text.lower()
    code_terms = ("代码", "脚本", "程序", "宏", "自动化", "生成代码", "给我代码")
    explain_terms = ("解释", "说明", "告诉我", "怎么做", "怎样", "如何", "是什么", "为什么", "有哪些", "规则", "流程", "区别", "能否", "通常应该")
    action_terms = ("填写", "提取", "写入", "上传", "导入", "统计", "分析", "生成报表", "读取", "筛选", "整理")
    wants_code = any(term in compact for term in code_terms)
    wants_explanation = any(term in compact for term in explain_terms)
    wants_action = any(term in compact for term in action_terms)
    if wants_code and wants_explanation:
        return "hybrid"
    if wants_code:
        return "code"
    if wants_explanation:
        return "text"
    if wants_action:
        return "code"
    return "text"


def history_text(history: List[HistoryMessage]) -> str:
    recent = history[-8:]
    return "\n".join(f"{('用户' if item.role == 'user' else 'Sandy')}：{item.content[:1500]}" for item in recent)


def planner_prompt(req: ChatRequest, case: Optional[Dict[str, Any]]) -> str:
    system = (ATOMIC_ROOT / "prompts" / "planner_system.md").read_text(encoding="utf-8")
    registry = (ATOMIC_ROOT / "registry" / "macros.json").read_text(encoding="utf-8")
    reference = json.dumps(case, ensure_ascii=False, separators=(",", ":")) if case else "没有可靠命中的案例"
    return f"""{system}

【最近对话】
{history_text(req.history) or '无'}

【可用原子宏清单】
{registry}

【结构化案例检索结果（Top 1）】
{reference}

【当前需求】
{req.user_input}

【用户参数】
{json.dumps(req.params, ensure_ascii=False)}

【额外规则】
{json.dumps(req.rules, ensure_ascii=False)}

路径、文件名、网址和账号未提供时使用 {{{{INPUT_PATH}}}}、{{{{OUTPUT_PATH}}}}、{{{{SYSTEM_URL}}}} 等占位符，不得因此询问用户。只返回 JSON。"""


def text_prompt(req: ChatRequest, case: Optional[Dict[str, Any]]) -> str:
    reference = json.dumps(case, ensure_ascii=False) if case else "没有命中相关案例。"
    return f"""你是 Sandy，负责回答风电业务、应用流程和 RPA 代码使用问题。
直接回答用户当前问题，语言清楚、简洁、实用。不要生成代码，除非用户明确要求代码。
资料没有覆盖的事实要明确说明不知道，不要编造路径、字段或业务规则。

【相关结构化案例】
{reference}

【最近对话】
{history_text(req.history) or '无'}

【当前问题】
{req.user_input}
"""


def local_case_answer(case: Optional[Dict[str, Any]], model_error: Exception) -> str:
    if not case:
        return "当前模型服务暂时不可用，已有案例库也没有可靠命中这个问题。请稍后重试。"
    steps = "\n".join(f"{index}. {step}" for index, step in enumerate(case.get("steps", []), 1))
    rules = "\n".join(f"- {rule}" for rule in case.get("fixed_rules", []))
    return f"""根据已有案例“{case.get('name')}”，该需求的目标是：{case.get('intent')}。

处理流程：
{steps or '案例中未记录详细步骤。'}

固定规则：
{rules or '- 案例中未记录固定规则。'}

当前模型服务暂时不可用，以上内容来自结构化案例库。"""


def fallback_notice(error: Exception, output: str) -> str:
    target = "文字回答" if output == "text" else "代码"
    if isinstance(error, TimeoutError):
        return f"模型在 120 秒内没有完成响应，本次{target}已使用固定案例生成，请检查需求差异。"
    return f"模型请求失败，本次{target}已使用固定案例生成，请检查需求差异。"


def code_explanation(case: Optional[Dict[str, Any]], step_count: int, mode: str) -> str:
    title = f"我已将需求拆成 {step_count} 个原子步骤，并组装为完整代码。"
    if not case:
        return title + " 请检查代码中的路径、文件名和其他占位符。"
    if mode != "hybrid":
        return title + f" 本次参考案例：{case.get('name')}。"
    steps = "\n".join(f"{index}. {step}" for index, step in enumerate(case.get("steps", []), 1))
    rules = "\n".join(f"- {rule}" for rule in case.get("fixed_rules", []))
    return f"""{title}

本次参考案例：{case.get('name')}。

处理流程：
{steps}

需要注意：
{rules}

代码中的路径、文件名和网址占位符可在使用前替换为真实配置。"""


def planner_config(req: ChatRequest):
    selected = req.model or {}
    return (
        config.PLANNER_MODEL or selected.get("id") or config.LLM_MODEL,
        config.PLANNER_BASE_URL or selected.get("base_url") or config.LLM_BASE_URL,
        config.PLANNER_API_KEY or selected.get("api_key") or config.LLM_API_KEY,
    )


@app.get("/")
def root():
    return {"name": "Sandy API", "status": "ok", "docs": "/docs", "health": "/health"}


@app.get("/health")
def health():
    return {
        "status": "ok", "mode": "text-code-hybrid", "time": datetime.now().isoformat(),
        "planner_model": config.PLANNER_MODEL or config.LLM_MODEL,
        "case_search": "structured-keyword-top1-threshold",
        "planner_fallback": "case-rule",
    }


@app.get("/models")
def models():
    return [{"id": config.LLM_MODEL, "name": config.LLM_MODEL, "provider": "OpenAI 兼容",
             "base_url": config.LLM_BASE_URL, "api_key_configured": bool(config.LLM_API_KEY)}]


@app.get("/skills")
def skills():
    return json.loads((ATOMIC_ROOT / "registry" / "macros.json").read_text(encoding="utf-8"))["macros"]


@app.post("/chat")
def chat(req: ChatRequest):
    def stream():
        total = time.perf_counter()
        timing: Dict[str, Any] = {}
        try:
            retrieval_start = time.perf_counter()
            case, score = retrieve_case(req.user_input.strip())
            mode = classify_intent(req.user_input)
            timing.update(retrieval_ms=ms(retrieval_start), case_id=case.get("id") if case else None,
                          case_score=score, response_mode=mode)
            yield sse("step", {"index": 1, "title": "理解需求", "detail": {
                "text": "文字问答", "code": "代码生成", "hybrid": "说明并生成代码"
            }[mode], "status": "done"})
            yield sse("step", {"index": 2, "title": "检索业务资料",
                               "detail": case.get("name") if case else "没有可靠命中的案例",
                               "status": "done"})

            model, base, key = planner_config(req)
            timing["planner_model"] = model

            if mode == "text":
                yield sse("step", {"index": 3, "title": "组织回答", "detail": "正在生成文字答复", "status": "running"})
                model_start = time.perf_counter()
                first, parts = None, []
                try:
                    for delta in llm.stream_generate(text_prompt(req, case), model=model, base_url=base,
                                                     api_key=key, temperature=0.2, max_tokens=1000):
                        if first is None:
                            first = ms(model_start)
                        parts.append(delta)
                        yield sse("delta", {"text": delta})
                    timing.update(first_token_ms=first, model_ms=ms(model_start),
                                  model_output_chars=sum(map(len, parts)), planner_source="model")
                except Exception as exc:
                    answer = local_case_answer(case, exc)
                    parts = [answer]
                    timing.update(first_token_ms=first, model_ms=ms(model_start), model_output_chars=0,
                                  planner_source="case-text-fallback", planner_error=str(exc))
                    yield sse("delta", {"text": answer})
                    yield sse("notice", {"message": fallback_notice(exc, "text")})
                timing["total_ms"] = ms(total)
                yield sse("step", {"index": 3, "title": "组织回答", "detail": "文字回答完成", "status": "done"})
                yield sse("timing", timing)
                yield sse("done", {"code": "", "text": "".join(parts), "timing": timing, "response_mode": mode})
                return

            prompt_start = time.perf_counter()
            prompt = planner_prompt(req, case)
            timing.update(prompt_ms=ms(prompt_start), prompt_chars=len(prompt))
            yield sse("step", {"index": 3, "title": "规划原子宏", "detail": f"{model} 正在规划", "status": "running"})
            plan, planner_error = None, None
            model_start = time.perf_counter()
            first, parts = None, []
            try:
                for delta in llm.stream_generate(prompt, model=model, base_url=base, api_key=key,
                                                 temperature=0.0, max_tokens=1600):
                    if first is None:
                        first = ms(model_start)
                    parts.append(delta)
                timing.update(first_token_ms=first, model_ms=ms(model_start),
                              model_output_chars=sum(map(len, parts)), planner_source="model")
                parse_start = time.perf_counter()
                plan = extract_json("".join(parts))
                timing["parse_ms"] = ms(parse_start)
            except Exception as exc:
                planner_error = exc
                timing.update(first_token_ms=first, model_ms=ms(model_start),
                              model_output_chars=sum(map(len, parts)), planner_error=str(exc))

            if plan is None:
                local = fallback.build_fallback_plan(req.user_input.strip(), req.params, case)
                if not local:
                    raise RuntimeError(f"模型规划失败，且没有可靠案例可供降级：{planner_error}")
                plan = local
                timing.update(fallback_ms=0, planner_source="case-rule-fallback")
                yield sse("notice", {"message": fallback_notice(planner_error, "code")})
                yield sse("step", {"index": 3, "title": "规划原子宏",
                                   "detail": f"已按案例“{case.get('name')}”降级规划", "status": "done"})
            else:
                yield sse("step", {"index": 3, "title": "规划原子宏",
                                   "detail": plan.get("intent", "规划完成"), "status": "done"})

            missing = plan.get("missing_inputs") or []
            if missing:
                timing["total_ms"] = ms(total)
                yield sse("timing", timing)
                yield sse("need_info", {"text": "请补充生成代码所需的信息。", "fields": [
                    {"param": item.get("name", "parameter"), "question": item.get("question", "请补充参数"),
                     "required": True, "category": "配置参数", "sensitive": False} for item in missing
                ], "skill_id": "atomic", "timing": timing})
                return

            assembly_start = time.perf_counter()
            yield sse("step", {"index": 4, "title": "组装完整代码",
                               "detail": f"正在组合 {len(plan.get('steps', []))} 个原子步骤", "status": "running"})
            try:
                result = generate_code(json.dumps(plan, ensure_ascii=False))
            except PlanError as exc:
                local = fallback.build_fallback_plan(req.user_input.strip(), req.params, case)
                if not local or timing.get("planner_source") == "case-rule-fallback":
                    raise
                plan = local
                result = generate_code(json.dumps(plan, ensure_ascii=False))
                timing.update(planner_source="case-rule-fallback", planner_error=f"模型计划未通过校验：{exc}")
                yield sse("notice", {"message": "模型计划未通过宏校验，已改用固定案例，请检查需求差异。"})

            explanation = code_explanation(case, result["step_count"], mode)
            timing["assembly_ms"] = ms(assembly_start)
            timing["total_ms"] = ms(total)
            yield sse("step", {"index": 4, "title": "组装完整代码", "detail": "代码组装完成", "status": "done"})
            yield sse("timing", timing)
            yield sse("done", {"code": result["code"], "text": explanation, "skill_name": "原子宏组合",
                               "saved_path": None, "plan": plan, "step_count": result["step_count"],
                               "timing": timing, "response_mode": mode})
        except (ValueError, json.JSONDecodeError, PlanError) as exc:
            timing["total_ms"] = ms(total)
            yield sse("timing", timing)
            yield sse("error", {"message": f"规划或宏校验失败：{exc}", "timing": timing})
        except Exception as exc:
            timing["total_ms"] = ms(total)
            yield sse("timing", timing)
            yield sse("error", {"message": f"服务处理失败：{exc}", "timing": timing})

    return StreamingResponse(stream(), media_type="text/event-stream", headers={
        "Cache-Control": "no-cache", "X-Accel-Buffering": "no",
    })
