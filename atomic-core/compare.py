from __future__ import annotations
import argparse,json
from pathlib import Path

LEGACY=Path(r"D:\Artificial\master\实习任务\千沐科技\src\WorkFile\Skills")

def legacy(request):
    rows=[]
    for path in LEGACY.glob("*/skill.json"):
        data=json.loads(path.read_text(encoding="utf-8"));hits=[k for k in data.get("keywords",[]) if k in request]
        score=len(hits)*4+(8 if data.get("name","") in request else 0)
        if score:rows.append({"skill_id":data["id"],"name":data["name"],"score":score,"hits":hits})
    return sorted(rows,key=lambda x:x["score"],reverse=True)[:3]

def atomic(request):
    if "日志" in request and ("分析" in request or "故障" in request):
        return {"macros":["date.resolve","file.find","excel.read_table","transform.filter","transform.aggregate"],"missing_inputs":["日志目录","工作表名称","故障字段名称","停机时长字段名称"]}
    if "省调" in request and ("月运行" in request or "月报" in request):
        return {"macros":["date.resolve","file.find","excel.read_table","transform.filter","transform.aggregate","transform.map_fields","excel.write_cells","validate.output"],"missing_inputs":["统计月份","日常数据表路径","模板路径","字段映射","输出路径"]}
    return {"macros":[],"missing_inputs":["数据来源","处理规则","交付目标"]}

def main():
    p=argparse.ArgumentParser();p.add_argument("--request",required=True);a=p.parse_args()
    print(json.dumps({"request":a.request,"legacy_whole_flow":{"candidates":legacy(a.request)},"atomic_composition":atomic(a.request)},ensure_ascii=False,indent=2))
if __name__=="__main__":main()
