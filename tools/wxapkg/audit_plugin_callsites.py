#!/usr/bin/env python3
"""Audit literal requirePlugin callsites against app-config.gamePlugins."""
import argparse,json,re
from pathlib import Path
PATTERN=re.compile(r"""requirePlugin\s*\(\s*(['"])([^'"]+)\1""")
def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("mini_game",type=Path)
    ap.add_argument("--output",type=Path,default=Path("plugin_callsite_audit.json"))
    a=ap.parse_args()
    cfg=json.loads((a.mini_game/"app-config.json").read_text(encoding="utf-8"))
    providers=cfg.get("gamePlugins",{})
    files=[a.mini_game/"game.js",a.mini_game/"src/GameBase/game.js"]
    calls=[]
    for p in files:
        if not p.exists(): continue
        src=p.read_text(encoding="utf-8",errors="replace")
        for m in PATTERN.finditer(src):
            name=m.group(2)
            info=providers.get(name,{})
            calls.append({"plugin":name,"file":p.relative_to(a.mini_game).as_posix(),"offset":m.start(),"provider":info.get("provider"),"version":info.get("version"),"configured":name in providers})
    result={"configured_plugins":providers,"literal_callsites":calls,"unmapped_names":sorted({x["plugin"] for x in calls if not x["configured"]})}
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({"calls":len(calls),"unmapped":result["unmapped_names"]},ensure_ascii=False))
if __name__=="__main__": main()
