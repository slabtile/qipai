#!/usr/bin/env python3
"""Patch the unpacked GameBase/game.js to capture server-delivered config 810.

The source file is left untouched. A patched copy is written to --output.
On the next game entry, the eQd callback in GameBase.g.Zk writes the raw
GameDecorationNewCfg_H5 JSON text to wx.env.USER_DATA_PATH, plus a small
capture manifest. This targets the actual dynamic config response, not a
nonexistent local PBBIN file.
"""
from __future__ import annotations
import argparse
from pathlib import Path

MARKER = 'g.M.Z.eQd(a,!1,function(n,q){nNa(a);if(n==0)if(q&&q!=""){'
INJECTION = r'''g.M.Z.eQd(a,!1,function(n,q){nNa(a);if(Number(a)===810&&n===0&&typeof q==="string"&&q.length>0){try{var __s204wx=typeof wx!=="undefined"?wx:(typeof window!=="undefined"?window.wx:null);var __s204fs=__s204wx&&__s204wx.getFileSystemManager?__s204wx.getFileSystemManager():null;var __s204base=__s204wx&&__s204wx.env?__s204wx.env.USER_DATA_PATH:"";if(__s204fs&&__s204base){var __s204path=__s204base+"/GameDecorationNewCfg_H5_810.json";__s204fs.writeFileSync(__s204path,q,"utf8");var __s204meta={stage:204,config_id:810,config_name:"GameDecorationNewCfg_H5.json",captured_at:new Date().toISOString(),raw_chars:q.length,parseable_json:false,source:"GameBase.g.Zk -> g.M.Z.eQd callback, before g.zd(q)"};try{JSON.parse(q);__s204meta.parseable_json=true}catch(__s204parseError){}__s204fs.writeFileSync(__s204base+"/GameDecorationNewCfg_H5_810.capture.json",JSON.stringify(__s204meta,null,2),"utf8");g.M.m.info("[Stage204] config 810 captured path="+__s204path+" chars="+q.length)}else{g.M.m.warn("[Stage204] config 810 captured in memory but wx filesystem unavailable")}}catch(__s204error){g.M.m.warn("[Stage204] config 810 capture failed: "+(__s204error&&__s204error.message||String(__s204error)))}}if(n==0)if(q&&q!=""){'''


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--source", required=True, type=Path,
                    help="Unpacked src/GameBase/game.js from ddz.wxapkg")
    ap.add_argument("--output", required=True, type=Path,
                    help="Patched copy; source is never overwritten")
    args = ap.parse_args()
    if not args.source.is_file():
        raise SystemExit(f"source file not found: {args.source}")
    raw = args.source.read_text(encoding="utf-8", errors="strict")
    count = raw.count(MARKER)
    if count != 1:
        raise SystemExit(f"expected exactly one g.Zk/eQd callback marker, found {count}; no output written")
    patched = raw.replace(MARKER, INJECTION, 1)
    if patched.count("[Stage204] config 810 captured") != 2:
        raise SystemExit("injection self-check failed")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(patched, encoding="utf-8")
    print(f"patched: {args.output}")
    print(f"source_bytes: {len(raw.encode('utf-8'))}")
    print(f"output_bytes: {len(patched.encode('utf-8'))}")
    print("matched_insertion_points: 1")
    print("capture_target: wx.env.USER_DATA_PATH/GameDecorationNewCfg_H5_810.json")
    print("capture_manifest: wx.env.USER_DATA_PATH/GameDecorationNewCfg_H5_810.capture.json")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
