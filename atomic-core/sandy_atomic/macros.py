from __future__ import annotations
from datetime import date, timedelta
from pathlib import Path
import shutil

def resolve_date(expression):
    today = date.today()
    if expression in ("今日","今天"): start=end=today
    elif expression in ("昨日","昨天"): start=end=today-timedelta(days=1)
    elif expression=="上月":
        end=today.replace(day=1)-timedelta(days=1); start=end.replace(day=1)
    else: start=end=date.fromisoformat(expression)
    return {"start_date":start.isoformat(),"end_date":end.isoformat()}

def find_files(directory, pattern, latest_only=False):
    files=sorted(Path(directory).glob(pattern),key=lambda p:p.stat().st_mtime,reverse=True)
    return {"files":[str(p.resolve()) for p in (files[:1] if latest_only else files)]}

def read_table(path, sheet=None, min_row=1, max_row=None, min_col=1, max_col=None):
    import openpyxl
    book=openpyxl.load_workbook(path,data_only=True,read_only=True); ws=book[sheet] if sheet else book.active
    data=list(ws.iter_rows(min_row=min_row,max_row=max_row,min_col=min_col,max_col=max_col,values_only=True))
    if not data:return {"rows":[]}
    headers=[str(x) if x is not None else f"column_{i+1}" for i,x in enumerate(data[0])]
    return {"rows":[dict(zip(headers,row)) for row in data[1:]]}

def filter_rows(rows, conditions):
    def match(row,c):
        v,e,op=row.get(c["field"]),c.get("value"),c.get("op","eq")
        if op=="eq":return v==e
        if op=="contains":return str(e) in str(v)
        if op=="gt":return float(v)>float(e)
        if op=="gte":return float(v)>=float(e)
        if op=="lt":return float(v)<float(e)
        if op=="lte":return float(v)<=float(e)
        raise ValueError(f"不支持的条件: {op}")
    return {"rows":[r for r in rows if all(match(r,c) for c in conditions)]}

def aggregate_rows(rows, operations):
    out={}
    for name,cfg in operations.items():
        op,field=cfg["op"],cfg.get("field"); vals=[float(r[field]) for r in rows if field and r.get(field) not in (None,"")]
        if op=="count":out[name]=len(rows)
        elif op=="sum":out[name]=sum(vals)
        elif op=="avg":out[name]=sum(vals)/len(vals) if vals else 0
        elif op=="max":out[name]=max(vals) if vals else None
        elif op=="min":out[name]=min(vals) if vals else None
        else:raise ValueError(f"不支持的聚合: {op}")
    return {"values":out}

def convert_values(values, factors):
    out=dict(values)
    for k,f in factors.items():out[k]=float(out[k])*float(f)
    return {"values":out}

def map_fields(source, mapping):
    return {"values":{target:source[src] for target,src in mapping.items()}}

def write_cells(template_path, output_path, values, sheet=None, confirm=True):
    if not confirm:raise ValueError("写入需要确认")
    import openpyxl
    book=openpyxl.load_workbook(template_path); ws=book[sheet] if sheet else book.active
    for cell,value in values.items():ws[cell]=value
    target=Path(output_path);target.parent.mkdir(parents=True,exist_ok=True);book.save(target)
    return {"output_path":str(target.resolve()),"written_cells":sorted(values)}

def copy_file(source,destination,confirm=True):
    if not confirm:raise ValueError("复制需要确认")
    dst=Path(destination);dst.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(source,dst)
    return {"output_path":str(dst.resolve())}

def create_export_plan(system,report,output_path,filters=None,confirm=True):
    if not confirm:raise ValueError("导出需要确认")
    return {"plan":{"action":"export","system":system,"report":report,"output_path":output_path,"filters":filters or {}}}

def create_upload_plan(system,file_path,fields=None,confirm=True):
    if not confirm:raise ValueError("上传需要确认")
    return {"plan":{"action":"upload","system":system,"file_path":file_path,"fields":fields or {}}}

def create_email_plan(recipients,subject,attachments,body="",confirm=True):
    if not confirm:raise ValueError("发送需要确认")
    return {"plan":{"action":"email","recipients":recipients,"subject":subject,"attachments":attachments,"body":body}}

def validate_output(path,extensions=None):
    p=Path(path);valid=p.is_file() and p.stat().st_size>0
    if extensions:valid=valid and p.suffix.lower() in {x.lower() for x in extensions}
    return {"valid":valid,"size":p.stat().st_size if p.exists() else 0}

