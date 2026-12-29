#!/usr/bin/env python3
"""Stage226 source restoration: dispatcher auxiliary chain.

Restores exact slices (read-only) for:
  - Framework module 69584 constants (PAUSE_FOREVER: G.mm = 2147483647)
  - module 22036 RoomNotify / GameEvent codec functions: rt(kTo), ne(o3l), Ge, $e, ut(GpH), Re(Kfd)
  - enclosing methods of AddNonHoldMsgWhitelist / RemoveNonHoldMsgWhitelist callers (7 methods)
  - enclosing methods of TryDispatchMsgSync callers (4 methods)
Also records dispatcher auxiliary facts (AddSplitMsgHandler has 0 callers, OnSplitMsg has 0 implementations,
AddSplitMsg external callers = 1 i.e. module 7639 addSplitMsgs).
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import re
from pathlib import Path

STAGE = 226
SCRATCH = Path(r"D:/Qoder/qoder/2026-12-28/6772c4c8/scratch")
KIT224 = SCRATCH / "stage224_kit"
spec = importlib.util.spec_from_file_location("stage224_restore", str(KIT224 / "tools" / "stage224_restore.py"))
R24 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(R24)

DEFAULT_EXTRACTED = R24.DEFAULT_EXTRACTED
DEFAULT_KIT = SCRATCH / "stage226_kit"
CORE = R24.CORE
FRAMEWORK = R24.FRAMEWORK

# (member, module id, slug, note)
MODULE_TARGETS = [
    (CORE, 1584, "module_1584_OtherInfoCodec", "GameEvent.OtherInfo element codec: NF=normalize f, OX=default b, SI=decode D, aM=encode G; tags 8 Type / 16 Len / 26 Value (Value codec via module 65333)"),
    (FRAMEWORK, 69584, "module_69584_FrameworkConstants", "G.mm = 2147483647 (PAUSE_FOREVER); Ah/GT/Qv/ZM/at/rC/y$ numeric limits"),
]

# (member, module id, function name, slug, note)
FUNCTION_TARGETS = [
    (CORE, 22036, "Ke", "codec/22036_GameEvent_default", "Ke: GameEvent default {EventID:0,PlayerID:0,RoomID:0,TableID:0,SeatID:0,OtherInfoNum:0,OtherInfo:[]}; used by Ge and Re"),
    (CORE, 22036, "rt", "codec/22036_kTo_RoomNotify_create", "kTo: default RoomNotify {GameEventNum, GameEvent[]} with GameEvent normalized by Ge"),
    (CORE, 22036, "ne", "codec/22036_o3l_GameEvent_create", "o3l: GameEvent default via Ge({})"),
    (CORE, 22036, "Ge", "codec/22036_GameEvent_normalize", "GameEvent 7 fields EventID/PlayerID/RoomID/TableID/SeatID/OtherInfoNum/OtherInfo"),
    (CORE, 22036, "$e", "codec/22036_RoomNotify_default", "RoomNotify default {GameEventNum:0, GameEvent:[]}"),
    (CORE, 22036, "ut", "codec/22036_GpH_RoomNotify_encode", "GpH: RoomNotify encode (field 1 varint GameEventNum, field 2 repeated GameEvent)"),
    (CORE, 22036, "Re", "codec/22036_Kfd_RoomNotify_decode", "Kfd: RoomNotify decode; GameEvent fields wire tags 8/16/24/32/40/..."),
]

# (member, module id, call pattern, slug prefix, category, note)
CALLER_GROUPS = [
    (CORE, "AddNonHoldMsgWhitelist(", "whitelist/AddNonHoldMsgWhitelist"),
    (CORE, "RemoveNonHoldMsgWhitelist(", "whitelist/RemoveNonHoldMsgWhitelist"),
    (CORE, "TryDispatchMsgSync(", "resume/TryDispatchMsgSync"),
]


def enclosing_method(js: str, pos: int):
    """Smallest `name(args){...}` method definition containing pos; returns (name, start, end) or None."""
    best = None
    for mm in re.finditer(r"(?<![A-Za-z0-9_$])([A-Za-z_$][\w$]*)\s*\(([^()]{0,200})\)\s*\{", js):
        name = mm.group(1)
        if name in ("if", "for", "while", "switch", "catch", "function", "return", "with"):
            continue
        o = mm.end() - 1
        if o > pos:
            break
        try:
            c = R24.match_brace(js, o)
        except ValueError:
            continue
        if o <= pos <= c:
            if best is None or (c - o) < (best[2] - best[1]):
                best = (name, mm.start(), c + 1)
    return best


def function_slice(js: str, mod_start: int, mod_end: int, name: str):
    pat = re.compile(r"(?<![A-Za-z0-9_$])function\s+" + re.escape(name) + r"\s*\(")
    m = pat.search(js, mod_start, mod_end)
    if not m:
        raise ValueError("function %s not found" % name)
    # find the opening brace after the matching close paren of args
    i = m.end()
    depth = 1
    while i < mod_end and depth:
        if js[i] == "(":
            depth += 1
        elif js[i] == ")":
            depth -= 1
        i += 1
    while i < mod_end and js[i] != "{":
        i += 1
    close = R24.match_brace(js, i)
    return m.start(), close + 1


def build(extracted: Path, out_dir: Path, restored_dir: Path):
    idx_rows: list[dict] = []
    js_cache: dict[str, str] = {}

    def load(member: str) -> str:
        if member not in js_cache:
            js_cache[member] = R24.read_text(extracted / member)
        return js_cache[member]

    def mod_ranges(js: str):
        return {m: (s, e) for m, s, e in R24.module_index(js)}

    for member, mid, slug, note in MODULE_TARGETS:
        js = load(member)
        s, e = mod_ranges(js)[mid]
        text = js[s:e]
        rel, n, h = R24.write_slice(restored_dir, f"modules/{slug}.module.js", text)
        idx_rows.append({
            "restored_path": f"restored/{rel}", "category": "module", "package": R24.PKG_BY_MEMBER[member],
            "member": "/" + member.split("/", 1)[1], "module_id": mid, "symbol": slug,
            "start": s, "end_exclusive": e, "length": n, "sha256": h, "note": note,
        })

    for member, mid, name, slug, note in FUNCTION_TARGETS:
        js = load(member)
        s, e = mod_ranges(js)[mid]
        ms, me = function_slice(js, s, e, name)
        text = js[ms:me]
        rel, n, h = R24.write_slice(restored_dir, f"functions/{slug}.function.js", text)
        idx_rows.append({
            "restored_path": f"restored/{rel}", "category": "function", "package": R24.PKG_BY_MEMBER[member],
            "member": "/" + member.split("/", 1)[1], "module_id": mid, "symbol": name,
            "start": ms, "end_exclusive": me, "length": n, "sha256": h, "note": note,
        })

    fact_rows = []
    core = load(CORE)
    rng = mod_ranges(core)
    starts = sorted((s, m) for m, (s, e) in rng.items())

    def mod_at(pos: int) -> int:
        import bisect
        i = bisect.bisect_right([x[0] for x in starts], pos) - 1
        return starts[i][1] if i >= 0 else -1

    seen = set()
    for member, needle, slug_prefix in CALLER_GROUPS:
        js = load(member)
        for m in re.finditer(re.escape(needle), js):
            pos = m.start()
            mid = mod_at(pos)
            enc = enclosing_method(js, pos)
            if enc is None:
                continue
            name, ms, me = enc
            key = (mid, ms, me)
            if key in seen:
                continue
            seen.add(key)
            # skip the dispatcher's own definition module 67313
            if mid == 67313:
                continue
            text = js[ms:me]
            slug = f"{slug_prefix}/{mid}_{name}"
            rel, n, h = R24.write_slice(restored_dir, f"methods/{slug}.method.js", text)
            idx_rows.append({
                "restored_path": f"restored/{rel}", "category": "caller_method", "package": R24.PKG_BY_MEMBER[member],
                "member": "/" + member.split("/", 1)[1], "module_id": mid, "symbol": name,
                "start": ms, "end_exclusive": me, "length": n, "sha256": h,
                "note": f"enclosing method containing {needle} at offset {pos}",
            })

    # ---- dispatcher auxiliary facts ----
    def count_all(js: str, needle: str) -> int:
        return js.count(needle)

    add_split_total = count_all(core, "AddSplitMsg(")
    add_split_handler_total = count_all(core, "AddSplitMsgHandler(")
    on_split_impl_total = len(re.findall(r"(?<![A-Za-z0-9_$.])OnSplitMsg\s*\([^)]*\)\s*\{", core))
    on_split_ref_total = count_all(core, "OnSplitMsg(")
    whitelist_calls = count_all(core, "AddNonHoldMsgWhitelist(")
    fact_rows = [
        {"fact_id": "F-01", "symbol": "PAUSE_FOREVER / G.mm", "value": "2147483647",
         "evidence": "Framework module 69584: `n=2147483647` exported as `mm` (G=t(69584) in module 67313; u.PAUSE_FOREVER=G.mm)"},
        {"fact_id": "F-02", "symbol": "AddSplitMsg(", "value": str(add_split_total),
         "evidence": "core package only: 1 definition (67313) + 8 calls in InitEventSplitMap + 1 external call in module 7639 addSplitMsgs -> no other registrant"},
        {"fact_id": "F-03", "symbol": "AddSplitMsgHandler(", "value": str(add_split_handler_total),
         "evidence": "definition only in 67313 (1) -> m_listGameSvrMsgSplitHandler is never populated statically"},
        {"fact_id": "F-04", "symbol": "OnSplitMsg(", "value": f"refs={on_split_ref_total}, impls={on_split_impl_total}",
         "evidence": "only call site in 67313 SplitGameSvrMsgIfNeed; no implementation anywhere -> dead branch"},
        {"fact_id": "F-05", "symbol": "AddNonHoldMsgWhitelist(", "value": str(whitelist_calls),
         "evidence": "definition in 67313 + 7 caller methods restored under restored/methods/whitelist/"},
        {"fact_id": "F-06", "symbol": "SetReconnectSvrMsgAction(", "value": str(count_all(core, "SetReconnectSvrMsgAction(")),
         "evidence": "definition in 67313 + 1 caller 25143 TryDealOrCacheLoginGameSvrRspInfo (restored in Stage225 module)"},
        {"fact_id": "F-07", "symbol": "TryDispatchMsgSync(", "value": str(count_all(core, "TryDispatchMsgSync(")),
         "evidence": "definition in 67313 + 4 caller methods restored under restored/methods/resume/"},
        {"fact_id": "F-08", "symbol": "GameEvent wire fields", "value": "7",
         "evidence": "Ge/ut/Re in module 22036: EventID(1)/PlayerID(2)/RoomID(3)/TableID(4)/SeatID(5)/OtherInfoNum(6)/OtherInfo(7)"},
        {"fact_id": "F-09", "symbol": "RoomNotify payload builders", "value": "kTo=rt, o3l=ne",
         "evidence": "97711 NotifySimpleRoomEvent: n=(0,G.kTo)(); u=(0,G.o3l)(); u.EventID=Number(r), PlayerID=-1, RoomID, TableID, SeatID=-1"},
        {"fact_id": "F-10", "symbol": "OtherInfo wire fields", "value": "Type(1/8), Len(2/16), Value(3/26)",
         "evidence": "module 1584 (G=t(1584) in module 22036): aM encode / SI decode / NF normalize / OX default; Value via module 65333 gMK/kCg/V4p"},
    ]

    out_dir.mkdir(parents=True, exist_ok=True)
    R24.write_csv(out_dir / "Stage226_Source_Index.csv",
                  ["restored_path", "category", "package", "member", "module_id", "symbol", "start",
                   "end_exclusive", "length", "sha256", "note"], idx_rows)
    R24.write_csv(out_dir / "Stage226_Dispatcher_Aux_Facts.csv",
                  ["fact_id", "symbol", "value", "evidence"], fact_rows)

    summary = {
        "schema": "stage226.machine_summary.v1",
        "stage": STAGE,
        "inputs": {
            "extracted_packages": 47,
            "core_js_sha256": R24.sha256_hex((extracted / CORE).read_bytes()),
            "framework_js_sha256": R24.sha256_hex((extracted / FRAMEWORK).read_bytes()),
            "core_wxapkg_sha256": R24.sha256_hex(R24.DEFAULT_CORE_WXAPKG.read_bytes()),
        },
        "restored": {
            "modules": sum(1 for r in idx_rows if r["category"] == "module"),
            "functions": sum(1 for r in idx_rows if r["category"] == "function"),
            "caller_methods": sum(1 for r in idx_rows if r["category"] == "caller_method"),
            "total_files": len(idx_rows),
            "total_bytes": sum(r["length"] for r in idx_rows),
        },
        "key_values": {
            "PAUSE_FOREVER": 2147483647,
            "G_mm_source": "Framework module 69584",
            "AddSplitMsg_external_callers": 1,
            "AddSplitMsgHandler_callers": 0,
            "OnSplitMsg_implementations": 0,
            "AddNonHoldMsgWhitelist_callers": 7,
            "TryDispatchMsgSync_callers": 4,
        },
    }
    (out_dir / "Stage226_Machine_Summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    return summary, idx_rows, fact_rows


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--extracted", type=Path, default=DEFAULT_EXTRACTED)
    ap.add_argument("--kit", type=Path, default=DEFAULT_KIT)
    args = ap.parse_args()
    summary, idx, facts = build(args.extracted, args.kit / "analysis" / "stage226", args.kit / "restored")
    print("restored:", summary["restored"])
    print("key_values:", summary["key_values"])
    for r in idx:
        print(" ", r["category"], r["module_id"], r["symbol"], r["start"], r["length"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
