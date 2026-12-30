from __future__ import annotations
import json, re
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
FORBIDDEN = {"code", "script", "imports", "callable", "python"}
# 允许引用宏输出中的嵌套字典字段或数组下标，例如：
# $s3.values.迟到次数、$s2.rows.0。校验器只验证步骤和第一层声明输出，
# 更深层路径由运行时 resolve_refs 按实际结果解析。
REF = re.compile(
    r"^\$([A-Za-z][\w-]*)\.([A-Za-z][\w]*)(?:\.[A-Za-z0-9_\-\u4e00-\u9fff]+)*$"
)

class PlanError(ValueError):
    pass

def registry():
    data = json.loads((ROOT / "registry" / "macros.json").read_text(encoding="utf-8"))
    return {x["id"]: x for x in data["macros"]}

def load_plan(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))

def _refs(value: Any, seen: dict[str, set[str]], owner: str):
    if isinstance(value, str) and value.startswith("$"):
        m = REF.match(value)
        if not m:
            raise PlanError(f"{owner} 引用格式错误: {value}")
        sid, output = m.groups()
        if sid not in seen:
            raise PlanError(f"{owner} 引用了尚未执行的步骤: {sid}")
        if output not in seen[sid]:
            raise PlanError(f"{owner} 引用了未声明输出: {value}")
    elif isinstance(value, dict):
        for item in value.values(): _refs(item, seen, owner)
    elif isinstance(value, list):
        for item in value: _refs(item, seen, owner)

def _check_entry(item, schema, owner, name, where):
    """校验 map 型参数里的单个条目对象，例如 operations 里的一条聚合配置。"""
    if not isinstance(item, dict):
        raise PlanError(f"{owner} 参数 {name}{where} 必须是对象")
    required = schema.get("required_keys") or []
    missing = [key for key in required if item.get(key) in (None, "")]
    if missing:
        raise PlanError(f"{owner} 参数 {name}{where} 缺少字段: {missing}")
    allowed = set(required) | set(schema.get("optional_keys") or [])
    unknown = [key for key in item if allowed and key not in allowed]
    if unknown:
        raise PlanError(f"{owner} 参数 {name}{where} 含未知字段: {unknown}，只允许 {sorted(allowed)}")
    for key, choices in (schema.get("enum") or {}).items():
        if item.get(key) not in (None, "") and item[key] not in choices:
            raise PlanError(f"{owner} 参数 {name}{where} 的 {key} 取值非法: {item[key]}，可选 {choices}")


def _nested(value: Any, schema: dict, owner: str, name: str):
    """按注册表 params_schema 校验一个参数的嵌套结构。

    params_schema 支持两种形状：
      kind=list  —— 数组，每个元素按 _check_entry 校验（如 conditions）
      kind=map   —— 对象，value=object 时每个值按 _check_entry 校验（如 operations），
                    value=number 时每个值必须是数字（如 factors），value=any 不校验内容
    值为 $ 开头的前序步骤引用时跳过，结构由运行时 resolve_refs 决定。
    """
    if isinstance(value, str) and value.startswith("$"):
        return
    kind = schema.get("kind")
    if kind == "list":
        if not isinstance(value, list):
            raise PlanError(f"{owner} 参数 {name} 必须是数组")
        for index, item in enumerate(value):
            _check_entry(item, schema, owner, name, f"[{index}]")
    elif kind == "map":
        if not isinstance(value, dict):
            raise PlanError(f"{owner} 参数 {name} 必须是对象")
        if schema.get("value") == "object":
            for key, item in value.items():
                _check_entry(item, schema, owner, name, f"[{key}]")
        elif schema.get("value") == "number":
            bad = [key for key, item in value.items()
                   if isinstance(item, bool) or not isinstance(item, (int, float))]
            if bad:
                raise PlanError(f"{owner} 参数 {name} 的值必须是数字: {bad}")
    else:
        raise PlanError(f"{owner} 参数 {name} 的 params_schema 缺少 kind")


def validate_plan(plan):
    macros = registry()
    if not isinstance(plan, dict):
        raise PlanError("计划必须为 JSON 对象")
    if FORBIDDEN & set(plan):
        raise PlanError("计划包含禁止的代码字段")
    if plan.get("missing_inputs"):
        raise PlanError("存在尚未补全的运行参数")
    steps = plan.get("steps")
    if not isinstance(steps, list) or not steps:
        raise PlanError("steps 必须是非空数组")
    seen, normalized = {}, []
    for raw in steps:
        if FORBIDDEN & set(raw):
            raise PlanError("步骤包含禁止的代码字段")
        sid, mid = raw.get("id"), raw.get("macro")
        if not sid or sid in seen:
            raise PlanError(f"步骤 ID 缺失或重复: {sid}")
        if mid not in macros:
            raise PlanError(f"未注册宏: {mid}")
        spec = macros[mid]
        params = dict(spec.get("optional", {}))
        params.update(raw.get("params") or {})
        missing = [x for x in spec["required"] if params.get(x) in (None, "")]
        if missing:
            raise PlanError(f"{sid}/{mid} 缺少参数: {missing}")
        if spec.get("side_effect") and params.get("confirm") is not True:
            raise PlanError(f"{sid}/{mid} 必须 confirm=true")
        _refs(params, seen, sid)
        # 嵌套参数（conditions/operations/factors/mapping/values）按注册表的 params_schema 校验，
        # 避免模型把键名写错却在组装阶段才暴露成运行期崩溃。
        for pname, pschema in (spec.get("params_schema") or {}).items():
            if pname in params:
                _nested(params[pname], pschema, sid, pname)
        seen[sid] = set(spec["produces"])
        normalized.append({"id":sid,"macro":mid,"params":params})
    return normalized
