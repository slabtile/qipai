#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Stage222 static evidence extractor (read-only).

Parses a directory of wxapkg packages (phone-pulled 482 set) plus an optional
decompressed wasmcode.wasm and emits a machine-readable evidence JSON:

- package manifest (size / md5 / sha256 / members)
- keyword hit matrix across packages
- focused webpack module bodies (offsets / sha256 / invariant checks) for the
  AsyncLoadEventHook + SetLoadDefs call chain
- cross-package occurrence index for call-chain identifiers
- host bridge strings from the main bundle (puer / launcher / wx.loadSubpackage)
- engine markers from wasmcode.wasm (Unity version string, wasm magic)

The extractor never writes to the packages directory.
"""
from __future__ import annotations

import argparse
import datetime as _dt
import hashlib
import json
import os
import re
import struct
import sys
from pathlib import Path

SCHEMA = "stage222.static_evidence.v1"

KEYWORDS = [
    "SetLoadDefs",
    "InGameAsyncLoadUIManager",
    "AsyncLoadEventHook",
    "AsyncLoadMgr",
    "SetAsyncLoadMgr",
    "GetAsyncLoadMgr",
    "dependentOnEvents",
    "AsyncLoadDefs",
    "m_asyncLoadDefs",
    "CreateStageEntriesCfg",
    "GetStageEntriesCfg",
    "AddSplitMsg(",
    "PauseForever(",
    "LoadGameRes",
    "puer",
    "launcher",
    "wx.loadSubpackage",
    "registerBuildinModule",
]

MODULE_START_RE = re.compile(
    r"(?<=[},{\s])(\d+):function\([A-Za-z_$][\w$]*,[A-Za-z_$][\w$]*,[A-Za-z_$][\w$]*\)\{"
)

# module id -> (role, invariant substrings that must each occur >= 1 time)
FOCUS_MODULES = {
    144: (
        "InGameAsyncLoadUIManager (class o extends C.Instance.IUnknown, export h)",
        [
            "SetLoadDefs(d,c,g,S,T)",
            "this.m_isAsyncLoadMode=!D.V.IsGameStage(D.V.PrevStageName)",
            "d.forEach(v=>v.dependentOnEvents=T)",
            "new h.m(d,g,S)",
            "this.m_eventHook.init()",
            "StartLoad(d=null)",
            "RequestLoad(d,c)",
            "WaitForLoadComplete(d,c)",
            "LoadView(d,c)",
            "LoadTask(d,c)",
            "TryProcessNextTask(d=null,c=0)",
            "GetPreloadTasks(d,c)",
        ],
    ),
    7639: (
        "AsyncLoadEventHook (class f extends e.Q, export m) + split entry class b",
        [
            "addSplitMsgs()",
            "++this.m_useEvtID",
            "throw`AsyncLoadEventHook init",
            "AddSplitMsg(r,[n,r])",
            "RemoveSplitMsg(",
            "bindDependencyEvent(",
            "IsResLoadFinish(l)",
            "WaitForLoadComplete(l,",
            "PauseForever(G.n.LoadGameRes)",
            "Resume(G.n.LoadGameRes)",
        ],
    ),
    86939: (
        "AsyncLoadMgr (class c extends D.i, export _) owning m_asyncLoadMgr=new m.h",
        ["new m.h", "GetAsyncLoadMgr()", "SetAsyncLoadMgr()", "m_asyncLoadMgr.dispose()"],
    ),
    67313: (
        "GameSvrMsgDispatcher (class u, export c) + pause reason enum n (export n)",
        ["AddSplitMsg(", "RemoveSplitMsg(", "PauseForever(", "Resume(", "LoadStageResDownload"],
    ),
    52133: (
        "event base classes Q/G (module export G:()=>I, Q:()=>_)",
        ["bindAllEvents()", "class I extends _"],
    ),
    25209: (
        "StageEntriesCfg (class i, export PY) with AsyncLoadDefs getter/setter",
        ["set AsyncLoadDefs(S)", "get AsyncLoadDefs()", "CreateStageEntriesCfg()"],
    ),
    60205: (
        "resource definition helpers V (isViewDef/isPrefabDef/isTaskDef/GetDescription)",
        ["isPrefabDef(S)", "isViewDef(S)", "isTaskDef(S)", "GetDescription(S)", "CheckDuplicate(S)"],
    ),
    90494: (
        "stage base class c (export i) - base of AsyncLoadMgr",
        ["m_groupLoader", "onLoadFinished()", "IsLoadFinished()"],
    ),
}

CHAIN_IDENTIFIERS = [
    "GetAsyncLoadMgr",
    "SetAsyncLoadMgr",
    "t(86939)",
    "t(7639)",
    "t(144)",
    "m_eventHook",
    "StartLoad(",
    "RequestLoad(",
    "WaitForLoadComplete(",
    "IsResLoadFinish(",
    "DoPreloadAllAsyncTask",
    "AsyncLoadDefs",
    "InitCommonSettings",
]

HOST_PATTERNS = {
    "puer_register_buildin_csharp": 'puer.registerBuildinModule("csharp",w.CS)',
    "puer_register_buildin_bridge": "puer.registerBuildinModule=(w,c)=>{launcher.registerBuildinModule(w,c)}",
    "puer_require_bridge": "puer.$require=function(w){return launcher.require(w)}",
    "puerts_eval": "PuertsWebGL.Eval=",
    "puerts_get_module_executor": "PuertsWebGL.GetModuleExecutor=()=>",
    "wx_loadSubpackage_call": "wx.loadSubpackage(",
    "hlddz4WebGL_global": "window.hlddz4WebGL=",
    "requirePlugin_unity": "requirePlugin('UnityPlugin'",
    "loadScriptMina": "loadScriptMina(",
    "wasmcode_ref": "wasmcode",
}


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def md5_hex(data: bytes) -> str:
    return hashlib.md5(data).hexdigest()


def parse_wxapkg(raw: bytes) -> dict:
    if len(raw) < 18 or raw[0] != 0xBE:
        raise ValueError("not a wxapkg (bad magic)")
    idx_len = int.from_bytes(raw[5:9], "big")
    data_len = int.from_bytes(raw[9:13], "big")
    count = int.from_bytes(raw[14:18], "big")
    pos = 18
    entries = []
    for _ in range(count):
        if pos + 4 > len(raw):
            raise ValueError("truncated index")
        nlen = int.from_bytes(raw[pos:pos + 4], "big")
        pos += 4
        name = raw[pos:pos + nlen].decode("utf-8", "replace")
        pos += nlen
        if pos + 8 > len(raw):
            raise ValueError("truncated entry")
        off, size = struct.unpack_from(">II", raw, pos)
        pos += 8
        entries.append({"name": name, "offset": off, "size": size})
    return {
        "idx_len": idx_len,
        "data_len": data_len,
        "count": count,
        "index_end": 14 + idx_len,
        "entries": entries,
    }


def member_text(raw: bytes, entry: dict) -> str:
    return raw[entry["offset"]:entry["offset"] + entry["size"]].decode("utf-8", "replace")


def module_index(js: str) -> dict:
    idx = {}
    for m in MODULE_START_RE.finditer(js):
        mid = int(m.group(1))
        if mid not in idx:
            idx[mid] = m.start()
    return idx


def module_bounds(js: str, idx: dict, mid: int):
    if mid not in idx:
        return None
    start = idx[mid]
    later = [v for v in idx.values() if v > start]
    end = (min(later) - 2) if later else len(js)
    if end < start:
        end = len(js)
    return start, end


def count_all(hay: str, needle: str) -> int:
    return hay.count(needle)


def find_offsets(hay: str, needle: str, limit: int = 24) -> list:
    out = []
    start = 0
    while len(out) < limit:
        i = hay.find(needle, start)
        if i < 0:
            break
        out.append(i)
        start = i + max(1, len(needle))
    return out


def snippet(text: str, pos: int, before: int, after: int) -> str:
    a = max(0, pos - before)
    b = min(len(text), pos + after)
    return text[a:b].replace("\n", " ")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--packages-dir", type=Path, required=True,
                    help="directory containing *.wxapkg (e.g. phone482)")
    ap.add_argument("--wasm-file", type=Path, default=None,
                    help="optional decompressed wasmcode.wasm for engine markers")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--out-manifest", type=Path, default=None,
                    help="optional separate manifest JSON output path")
    args = ap.parse_args()

    pkg_paths = sorted(args.packages_dir.glob("*.wxapkg"))
    if not pkg_paths:
        print("no wxapkg found in %s" % args.packages_dir, file=sys.stderr)
        return 2

    manifest = []
    texts = {}  # (pkg_name, member_name) -> text
    pkg_meta = {}
    for p in pkg_paths:
        raw = p.read_bytes()
        try:
            info = parse_wxapkg(raw)
        except ValueError as e:
            manifest.append({"file": p.name, "bytes": len(raw), "parse_error": str(e)})
            continue
        members = []
        for ent in info["entries"]:
            members.append({"name": ent["name"], "size": ent["size"]})
            if ent["name"].endswith((".js", ".json")) or ent["size"] < 4 * 1024 * 1024:
                if ent["name"].endswith(".js"):
                    texts[(p.name, ent["name"])] = member_text(raw, ent)
        manifest.append({
            "file": p.name,
            "bytes": len(raw),
            "md5": md5_hex(raw),
            "sha256": sha256_hex(raw),
            "wxapkg": {
                "idx_len": info["idx_len"],
                "data_len": info["data_len"],
                "member_count": info["count"],
                "data_start": info["index_end"],
            },
            "members": members,
        })
        pkg_meta[p.name] = {"info": info, "raw": raw}

    # ---- keyword matrix across decoded JS members ----
    keyword_matrix = {}
    for kw in KEYWORDS:
        hits = []
        total = 0
        for (pkg, member), text in sorted(texts.items()):
            c = text.count(kw)
            if c:
                total += c
                hits.append({
                    "package": pkg,
                    "member": member,
                    "occurrences": c,
                    "offsets_sample": find_offsets(text, kw, 12),
                })
        keyword_matrix[kw] = {"total_occurrences": total, "packages": hits}

    # ---- module index per package ----
    indexes = {k: module_index(v) for k, v in texts.items()}

    modules = []
    for mid, (role, checks) in FOCUS_MODULES.items():
        found_in = [(k, idx[mid]) for k, idx in indexes.items() if mid in idx]
        if not found_in:
            modules.append({"id": mid, "role": role, "found": False})
            continue
        # expect exactly one package; record all if more
        for (pkg, member), _start in found_in:
            js = texts[(pkg, member)]
            idx = indexes[(pkg, member)]
            bounds = module_bounds(js, idx, mid)
            if not bounds:
                continue
            start, end = bounds
            body = js[start:end]
            check_counts = {c: count_all(body, c) for c in checks}
            rec = {
                "id": mid,
                "role": role,
                "found": True,
                "package": pkg,
                "member": member,
                "start": start,
                "end": end,
                "length": end - start,
                "sha256": sha256_hex(body.encode("utf-8")),
                "checks": check_counts,
                "checks_all_passed": all(v >= 1 for v in check_counts.values()),
            }
            if mid == 144:
                mpos = body.find("SetLoadDefs(")
                if mpos >= 0:
                    abs_pos = start + mpos
                    init_end = js.find("this.m_eventHook.init()", abs_pos)
                    anchor = init_end + len("this.m_eventHook.init()") if init_end >= 0 else abs_pos + 900
                    rec["setloaddefs"] = {
                        "offset_in_js": abs_pos,
                        "offset_in_module": mpos,
                        "signature": "SetLoadDefs(d,c,g,S,T)",
                        "definition_start": abs_pos,
                        "definition_end_exclusive": anchor,
                        "definition_length": anchor - abs_pos,
                        "definition_sha256": sha256_hex(js[abs_pos:anchor].encode("utf-8")),
                        "stage220_hook_anchor_context": js[max(0, anchor - 12):anchor + 14],
                        "definition_excerpt": js[abs_pos:anchor],
                    }
            if mid == 7639:
                p1 = body.find("addSplitMsgs(){")
                if p1 >= 0:
                    rec["addSplitMsgs_excerpt"] = body[p1:p1 + 620]
                p2 = body.find("bindDependencyEvent(")
                if p2 >= 0:
                    rec["bindDependencyEvent_excerpt"] = body[p2:p2 + 760]
            if mid == 67313:
                enum_vals = {}
                for name in ("LoadGameRes", "LoadStageResDownload"):
                    mm = re.search(r"n\.%s=(\d+)" % name, body)
                    if mm:
                        enum_vals[name] = int(mm.group(1))
                rec["pause_reason_enum_subset"] = enum_vals
            if mid == 144:
                rec["method_name_presence"] = {
                    name: (name + "(") in body
                    for name in (
                        "dispose", "IsAllLoadFinished", "PushFinishTask", "GetPreloadTasks",
                        "SetLoadDefs", "FindEntry", "IsResLoadFinish", "WaitForLoadComplete",
                        "LoadTask", "LoadView", "TryProcessNextTask", "OnUpdate",
                        "StartLoad", "RequestLoad",
                    )
                }
            modules.append(rec)

    # ---- cross-package occurrences of chain identifiers ----
    chain_occurrences = {}
    for ident in CHAIN_IDENTIFIERS:
        occ = []
        total = 0
        for (pkg, member), text in sorted(texts.items()):
            offs = find_offsets(text, ident, 20)
            c = text.count(ident)
            if c:
                total += c
                occ.append({
                    "package": pkg,
                    "member": member,
                    "occurrences": c,
                    "offsets_sample": offs[:12],
                    "context_samples": [snippet(text, o, 70, 110) for o in offs[:3]],
                })
        chain_occurrences[ident] = {"total_occurrences": total, "locations": occ}

    # ---- SetLoadDefs call-site analysis ----
    set_occ = []
    for (pkg, member), text in sorted(texts.items()):
        for o in find_offsets(text, "SetLoadDefs", 50):
            set_occ.append({"package": pkg, "member": member, "offset": o,
                            "context": snippet(text, o, 60, 80)})
    focus_144 = next((m for m in modules if m.get("id") == 144 and m.get("found")), None)
    def_count = 0
    if focus_144:
        def_count = sum(1 for x in set_occ
                        if x["package"] == focus_144["package"] and x["offset"] == focus_144["setloaddefs"]["offset_in_js"])
    call_site_count = len(set_occ) - def_count

    # ---- host bridge evidence from main bundle ----
    host = {"main_package": None, "main_member": None, "patterns": {}}
    main_key = None
    for (pkg, member), text in texts.items():
        if member == "/game.js" and "registerBuildinModule" in text:
            main_key = (pkg, member)
            break
    if main_key:
        host["main_package"], host["main_member"] = main_key
        text = texts[main_key]
        for name, pat in HOST_PATTERNS.items():
            c = text.count(pat)
            first = text.find(pat)
            host["patterns"][name] = {
                "pattern": pat,
                "occurrences": c,
                "first_offset": first,
                "first_context": snippet(text, first, 90, 190) if first >= 0 else "",
            }
    fw_key = next(((p, m) for (p, m) in texts if m == "/framework/game.js"), None)
    if fw_key:
        fw = texts[fw_key]
        host["framework"] = {
            "package": fw_key[0],
            "member": fw_key[1],
            "has_puer": "puer" in fw,
            "has_launcher": "launcher" in fw,
            "has_loadSubpackage": "loadSubpackage" in fw,
        }

    # ---- wasm / engine markers ----
    wasm = {"provided": False}
    if args.wasm_file and args.wasm_file.exists():
        wb = args.wasm_file.read_bytes()
        wtext = wb.decode("latin1")
        ver = re.search(r"2022\.3\.\d+[a-z]\d+_[0-9a-f]{8,}", wtext)
        wasm = {
            "provided": True,
            "file": args.wasm_file.name,
            "bytes": len(wb),
            "sha256": sha256_hex(wb),
            "wasm_magic_ok": wb[:8] == b"\x00asm\x01\x00\x00\x00",
            "unity_version_marker": ver.group(0) if ver else None,
            "unity_version_marker_offset": ver.start() if ver else None,
            "emscripten_marker_found": "emscripten_get_now" in wtext,
        }

    # ---- wasmcode package member check ----
    wasmcode_pkg = None
    for p in manifest:
        names = [m["name"] for m in p.get("members", [])]
        if any(n.startswith("/wasmcode/") and n.endswith(".wasm.br") for n in names):
            wasmcode_pkg = {
                "file": p["file"],
                "bytes": p["bytes"],
                "md5": p.get("md5"),
                "members": p.get("members"),
            }
            break

    out = {
        "schema": SCHEMA,
        "stage": 222,
        "generated_by": "tools/extract_stage222_js_evidence.py",
        "generated_at_utc": _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "inputs": {
            "packages_dir": str(args.packages_dir),
            "package_count": len(pkg_paths),
            "wasm_file": str(args.wasm_file) if args.wasm_file else None,
        },
        "package_manifest": manifest,
        "keyword_matrix": keyword_matrix,
        "modules": modules,
        "call_chain_occurrences": chain_occurrences,
        "call_site_analysis": {
            "SetLoadDefs_definition_count": def_count,
            "SetLoadDefs_call_site_count": call_site_count,
            "SetLoadDefs_total_occurrences": len(set_occ),
            "SetLoadDefs_occurrences": set_occ,
            "note": "A zero call-site count means no static JS caller exists in the decoded package set; the call site must be resolved at runtime (dynamic property / host side) and is NOT yet verified.",
        },
        "host_bridge": host,
        "wasmcode_package": wasmcode_pkg,
        "wasm": wasm,
        "limitations": [
            "Static text search only; obfuscated/dynamic call sites would not appear as plain identifiers.",
            "Module boundaries are inferred from the numeric webpack module table; bodies exclude the leading separator.",
            "No device runtime data is included in this file.",
        ],
    }

    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    if args.out_manifest:
        args.out_manifest.write_text(json.dumps({
            "schema": "stage222.package_manifest.v1",
            "stage": 222,
            "packages_dir": str(args.packages_dir),
            "package_count": len(manifest),
            "packages": manifest,
        }, ensure_ascii=False, indent=2), encoding="utf-8")
    print("wrote", args.out, "packages:", len(manifest), "modules found:",
          sum(1 for m in modules if m.get("found")), "/", len(modules))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
