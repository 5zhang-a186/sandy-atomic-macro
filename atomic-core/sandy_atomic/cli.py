import argparse,json
from .assembler import write_script
from .chatbox import generate_code
from .plan import load_plan,validate_plan

def main():
    p=argparse.ArgumentParser();sub=p.add_subparsers(dest="cmd",required=True)
    v=sub.add_parser("validate");v.add_argument("input")
    b=sub.add_parser("build");b.add_argument("input");b.add_argument("--output",required=True)
    r=sub.add_parser("render");r.add_argument("input")
    args=p.parse_args();plan=load_plan(args.input)
    if args.cmd=="validate":print(json.dumps({"valid":True,"steps":len(validate_plan(plan))},ensure_ascii=False))
    elif args.cmd=="render":print(generate_code(json.dumps(plan,ensure_ascii=False))["code"])
    else:print(write_script(plan,args.output).resolve())
if __name__=="__main__":main()
