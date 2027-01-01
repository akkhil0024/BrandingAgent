import argparse,json,os
from pathlib import Path
from branding.runtime import run,review,approve,export
from branding.agents import AGENTS,definitions

def main():
    p=argparse.ArgumentParser()
    sub=p.add_subparsers(dest="command",required=True)
    r=sub.add_parser("run");r.add_argument("agent",choices=AGENTS);r.add_argument("sources");r.add_argument("--run-id")
    for name in ("review","approve","export"):
        s=sub.add_parser(name);s.add_argument("id")
        if name=="approve":s.add_argument("hash")
    sub.add_parser("registry")
    a=p.parse_args()
    if a.command=="run": print(run(a.agent,json.loads(Path(a.sources).read_text()),a.run_id))
    elif a.command=="review": print(json.dumps(review(a.id),indent=2))
    elif a.command=="approve": approve(a.id,a.hash)
    elif a.command=="export": print(export(a.id))
    else: print(json.dumps(definitions({t:os.environ[t.upper()+"_MODEL_ID"] for t in ("economy","balanced","premium")}),indent=2))
if __name__=="__main__": main()
