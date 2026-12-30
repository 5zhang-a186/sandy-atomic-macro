from __future__ import annotations
import ast
import inspect
from pathlib import Path
from .plan import registry, validate_plan
from . import macros as macro_module

RESOLVER='''def resolve_refs(value, context):
    if isinstance(value, str) and value.startswith("$"):
        parts=value[1:].split("."); current=context[parts[0]]
        for part in parts[1:]: current=current[int(part)] if part.isdigit() else current[part]
        return current
    if isinstance(value, dict): return {k:resolve_refs(v,context) for k,v in value.items()}
    if isinstance(value, list): return [resolve_refs(v,context) for v in value]
    return value'''

def build_script(plan):
    specs=registry();steps=validate_plan(plan)
    funcs=sorted({specs[s["macro"]]["callable"] for s in steps})
    lines=['"""由 Sandy 原子宏组装器生成；所用函数来自已验证的固定代码宏。"""',
           "from datetime import date, timedelta", "from pathlib import Path", "import shutil", ""]
    for fn in funcs:
        lines += [inspect.getsource(getattr(macro_module, fn)).rstrip(), ""]
    lines += ["def run():","    context={}"]
    for step in steps:
        fn=specs[step["macro"]]["callable"];params=repr(dict(sorted(step["params"].items())))
        lines+= [f"    params=resolve_refs({params},context)",f"    context[{step['id']!r}]={fn}(**params)"]
    lines+=["    return context","",RESOLVER,"","if __name__=='__main__':","    result=run()","    print('流程完成，步骤数:',len(result))",""]
    code="\n".join(lines);ast.parse(code);return code

def write_script(plan,output):
    path=Path(output);path.parent.mkdir(parents=True,exist_ok=True);path.write_text(build_script(plan),encoding="utf-8");return path
