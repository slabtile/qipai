#!/usr/bin/env python3
"""Stage229 source restoration: OnRoomNotify case handlers + slot hold reason map + OtherInfo.Value default.

Restores exact slices (read-only) for:
  - module 25143 OnRoomNotify GameEvent case handlers (17 methods; OnGameStart already Stage225)
  - module 36050 WaitForAnimationOp.resolveHoldReason + a.SLOT_HOLD_REASON_MAP assignment (8 entries)
  - module 65333 OtherInfo.Value default message `_a` (104 fields, 2552B)
Also builds the OnRoomNotify case map (event id -> handler / inline TLV / emits) and records codec size facts
(gMK=Ba 52832B, kCg=Ma 68333B, V4p=$a 37126B not sliced).
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import re
from pathlib import Path

STAGE = 229
SCRATCH = Path(r"D:/Qoder/qoder/2026-12-28/6772c4c8/scratch")
KIT224 = SCRATCH / "stage224_kit"
spec = importlib.util.spec_from_file_location("stage224_restore", str(KIT224 / "tools" / "stage224_restore.py"))
R24 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(R24)

DEFAULT_EXTRACTED = R24.DEFAULT_EXTRACTED
DEFAULT_KIT = SCRATCH / "stage229_kit"
CORE = R24.CORE

# (group, category, module id, symbol, expected_start, expected_len, slug_file, note)
TARGETS = [
    # ---- 25143 OnRoomNotify event handlers ----
    ("room_notify", "method", 25143, "OnOtherSitdown", 664644, 115, "methods/room_notify/25143_OnOtherSitdown.method.js", "case 3: LogProtocol + DispatchTLVFromGameSvr when z==0"),
    ("room_notify", "method", 25143, "OnOtherReadyResult", 664759, 132, "methods/room_notify/25143_OnOtherReadyResult.method.js", "case 7: z==0 -> OnGameSvrMsg(109083, {ResultID, PlayerID})"),
    ("room_notify", "method", 25143, "OnGameEnd", 664891, 113, "methods/room_notify/25143_OnGameEnd.method.js", "case 6: OnGameSvrMsg(109086, Se)"),
    ("room_notify", "method", 25143, "OnKicked", 665004, 179, "methods/room_notify/25143_OnKicked.method.js", "case 12: OnGameSvrMsg(109084, {playerId, reasonId:0})"),
    ("room_notify", "method", 25143, "OnOtherStandUp", 665183, 358, "methods/room_notify/25143_OnOtherStandUp.method.js", "case 4: scans TLV 10013 ExitPlayerInfo.nStandUpReason -> OnGameSvrMsg(109084)"),
    ("room_notify", "method", 25143, "OnMoneyChange", 665541, 367, "methods/room_notify/25143_OnMoneyChange.method.js", "case 11: scans TLV 10006 PlayerMoneyChangeInfo / 10058 PlayerMoneyChangeInfoForGold -> SendMoneyChangeMsg(Se,Be,0/1)"),
    ("room_notify", "method", 25143, "OnOffLine", 666241, 17, "methods/room_notify/25143_OnOffLine.method.js", "case 10: empty handler"),
    ("room_notify", "method", 25143, "OnRelogin", 666258, 17, "methods/room_notify/25143_OnRelogin.method.js", "case 9: empty handler"),
    ("room_notify", "method", 25143, "OnAvatarChange", 666275, 747, "methods/room_notify/25143_OnAvatarChange.method.js", "case 23: scans TLV 10031 PlayerAvatarChangeInfo -> ChangeAvatarFromNotify (ViewChair==0)"),
    ("room_notify", "method", 25143, "OnAvatarTeamChange", 667022, 115, "methods/room_notify/25143_OnAvatarTeamChange.method.js", "case 32: emit(109422, Se)"),
    ("room_notify", "method", 25143, "OnFriendRoomClose", 667137, 53, "methods/room_notify/25143_OnFriendRoomClose.method.js", "case 20: emit(109106, Se)"),
    ("room_notify", "method", 25143, "OnSocialTeamInfoChange", 667190, 58, "methods/room_notify/25143_OnSocialTeamInfoChange.method.js", "cases 26-29: emit(109336, Se)"),
    ("room_notify", "method", 25143, "OnPrivateRoomRenew", 667248, 128, "methods/room_notify/25143_OnPrivateRoomRenew.method.js", "case 22: DispatchTLVFromGameSvr (z==0) + emit(109107, Se)"),
    ("room_notify", "method", 25143, "OnNotifyFriendRoomVote", 667376, 58, "methods/room_notify/25143_OnNotifyFriendRoomVote.method.js", "case 30: emit(109402, Se)"),
    ("room_notify", "method", 25143, "OnNotifyFriendRoomVoteResult", 667434, 64, "methods/room_notify/25143_OnNotifyFriendRoomVoteResult.method.js", "case 31: emit(109404, Se)"),
    ("room_notify", "method", 25143, "OnNotifySocialTeamSyncInfo", 667498, 62, "methods/room_notify/25143_OnNotifySocialTeamSyncInfo.method.js", "cases 33-34: emit(109440, Se)"),
    ("room_notify", "method", 25143, "OnPrivateRoomNeedReEnter", 667560, 300, "methods/room_notify/25143_OnPrivateRoomNeedReEnter.method.js", "case 35: TLV 10067 NextSceneInfo.NextSceneID -> emit(109110, ze)"),
    # ---- 36050 slot hold reason ----
    ("slot_hold", "method", 36050, "resolveHoldReason", 271969, 88, "methods/slot_hold/36050_resolveHoldReason.method.js", "static resolveHoldReason(d): a.SLOT_HOLD_REASON_MAP[d] ?? n.n.GiveCardAnim"),
    ("slot_hold", "data", 36050, "SLOT_HOLD_REASON_MAP", 273434, 506, "data/36050_SLOT_HOLD_REASON_MAP.data.js", "a.SLOT_HOLD_REASON_MAP: 8 WAIT_* slots -> 5 reasons (HeroCard/FightSkill)"),
    # ---- 65333 OtherInfo.Value default ----
    ("codec", "function", 65333, "_a", 3282258, 2552, "functions/codec/65333_Value_default__a.function.js", "OtherInfo.Value default message (104 fields) used by gMK/kCg/V4p"),
]

# OnRoomNotify case map: (case_label, handler, tlv_type, effect, restored_ref)
CASE_ROWS = [
    ("3", "OnOtherSitdown", "", "LogProtocol + DispatchTLVFromGameSvr when z==0", "restored/methods/room_notify/25143_OnOtherSitdown.method.js"),
    ("4", "OnOtherStandUp", "10013 ExitPlayerInfo", "nStandUpReason -> OnGameSvrMsg(109084)", "restored/methods/room_notify/25143_OnOtherStandUp.method.js"),
    ("5", "OnGameStart", "", "OnGameSvrMsg(109076) (Stage225)", "stage225_kit/restored/methods/producers/25143_OnGameStart.method.js"),
    ("6", "OnGameEnd", "", "OnGameSvrMsg(109086)", "restored/methods/room_notify/25143_OnGameEnd.method.js"),
    ("7", "OnOtherReadyResult", "", "z==0 -> OnGameSvrMsg(109083)", "restored/methods/room_notify/25143_OnOtherReadyResult.method.js"),
    ("9", "OnRelogin", "", "empty", "restored/methods/room_notify/25143_OnRelogin.method.js"),
    ("10", "OnOffLine", "", "empty", "restored/methods/room_notify/25143_OnOffLine.method.js"),
    ("11", "OnMoneyChange", "10006 PlayerMoneyChangeInfo; 10058 PlayerMoneyChangeInfoForGold", "SendMoneyChangeMsg(Se,Be,0/1)", "restored/methods/room_notify/25143_OnMoneyChange.method.js"),
    ("12", "OnKicked", "", "OnGameSvrMsg(109084, reasonId 0)", "restored/methods/room_notify/25143_OnKicked.method.js"),
    ("15", "inline", "10007 PlayerCountNormalItemChangeInfo", "Storage.UpdateItemInfoWithTimeInner; emit(13026) if OnceRecordCardIDList; emit(109093)", "Stage225 OnRoomNotify (module_25143)"),
    ("20", "OnFriendRoomClose", "", "emit(109106, Se)", "restored/methods/room_notify/25143_OnFriendRoomClose.method.js"),
    ("21", "inline(no-op)", "", "break", "Stage225 OnRoomNotify (module_25143)"),
    ("22", "OnPrivateRoomRenew", "", "DispatchTLVFromGameSvr (z==0) + emit(109107)", "restored/methods/room_notify/25143_OnPrivateRoomRenew.method.js"),
    ("23", "OnAvatarChange", "10031 PlayerAvatarChangeInfo", "ChangeAvatarFromNotify (ViewChair==0)", "restored/methods/room_notify/25143_OnAvatarChange.method.js"),
    ("24", "inline", "20014 UpdateTransparentInfo", "emit(109094, UpdateTransparentInfo)", "Stage225 OnRoomNotify (module_25143)"),
    ("25", "inline", "10060 RelationRoomServerInfo", "SetRoomInfoRoomNum + emit(109095)", "Stage225 OnRoomNotify (module_25143)"),
    ("26-29", "OnSocialTeamInfoChange", "", "emit(109336, Se)", "restored/methods/room_notify/25143_OnSocialTeamInfoChange.method.js"),
    ("30", "OnNotifyFriendRoomVote", "", "emit(109402, Se)", "restored/methods/room_notify/25143_OnNotifyFriendRoomVote.method.js"),
    ("31", "OnNotifyFriendRoomVoteResult", "", "emit(109404, Se)", "restored/methods/room_notify/25143_OnNotifyFriendRoomVoteResult.method.js"),
    ("32", "OnAvatarTeamChange", "", "emit(109422, Se)", "restored/methods/room_notify/25143_OnAvatarTeamChange.method.js"),
    ("33-34", "OnNotifySocialTeamSyncInfo", "", "emit(109440, Se)", "restored/methods/room_notify/25143_OnNotifySocialTeamSyncInfo.method.js"),
    ("35", "OnPrivateRoomNeedReEnter", "10067 NextSceneInfo", "NextSceneID -> emit(109110, ze)", "restored/methods/room_notify/25143_OnPrivateRoomNeedReEnter.method.js"),
]


def span_at(js: str, start: int, name: str | None, expect_brace: bool = True):
    if name is not None and not js.startswith(name, start):
        raise ValueError("expected %s at %d, got %r" % (name, start, js[start:start + 30]))
    j = js.find("{", start)
    if j < 0:
        raise ValueError("no brace after %d" % start)
    close = R24.match_brace(js, j)
    return start, close + 1


def build(extracted: Path, out_dir: Path, restored_dir: Path):
    idx_rows: list[dict] = []
    js_cache: dict[str, str] = {}

    def load(member: str) -> str:
        if member not in js_cache:
            js_cache[member] = R24.read_text(extracted / member)
        return js_cache[member]

    core = load(CORE)
    rng = {m: (s, e) for m, s, e in R24.module_index(core)}

    for group, category, mid, symbol, exp_start, exp_len, rel_out, note in TARGETS:
        s, e = rng[mid]
        if category == "function":
            ms, me = span_at(core, exp_start, "function " + symbol)
        elif category == "data":
            ms, me = span_at(core, exp_start, "a." + symbol + "={")
            # span_at finds first '{' after start which is the '=' object brace
        else:
            ms, me = span_at(core, exp_start, symbol)
        if me - ms != exp_len:
            raise ValueError("length mismatch %s %s @%d: got %d expected %d" % (mid, symbol, exp_start, me - ms, exp_len))
        if ms != exp_start:
            raise ValueError("start mismatch %s %s: got %d expected %d" % (mid, symbol, ms, exp_start))
        text = core[ms:me]
        rel, n, h = R24.write_slice(restored_dir, rel_out, text)
        idx_rows.append({
            "restored_path": f"restored/{rel}", "category": category, "package": R24.PKG_BY_MEMBER[CORE],
            "member": "/" + CORE.split("/", 1)[1], "module_id": mid, "symbol": symbol,
            "start": ms, "end_exclusive": me, "length": n, "sha256": h, "note": note,
        })

    # ---- facts ----
    s25143, e25143 = rng[25143]
    on_room = core[648408:650657]
    case_labels = re.findall(r"case (\d+):", on_room)
    tlv_types = re.findall(r"GetTLVValueByType\((\d+)", on_room)
    tlv_all = sorted(set(int(t) for t in re.findall(r"GetTLVValueByType\((\d+)", core[s25143:e25143])))

    s67313, e67313 = rng[67313]
    mod67313 = core[s67313:e67313]
    def rv(nm: str) -> str:
        mm = re.search(r"n\.%s=(\d+)" % re.escape(nm), mod67313)
        return mm.group(1) if mm else "?"

    map_text = core[273434:273940]
    map_keys = re.findall(r"r\.k\.([A-Za-z0-9_$]+)\]:n\.n\.([A-Za-z0-9_$]+)", map_text)
    val_text = core[3282258:3284810]
    val_fields = re.findall(r"([A-Za-z0-9_$]+):void 0", val_text)

    # codec function sizes in module 65333
    def fn_span_decl(mid: int, name: str):
        s, e = rng[mid]
        mm = re.search(r"(?<![A-Za-z0-9_$])function\s+" + re.escape(name) + r"\s*\(", core[s:e])
        if not mm:
            return None
        pos = s + mm.start()
        j = s + mm.end()
        depth = 1
        while depth and j < e:
            if core[j] == "(":
                depth += 1
            elif core[j] == ")":
                depth -= 1
            j += 1
        while j < e and core[j] in " \t\r\n":
            j += 1
        c = R24.match_brace(core, j)
        return pos, c + 1, c + 1 - pos

    ba = fn_span_decl(65333, "Ba")
    ma = fn_span_decl(65333, "Ma")
    va = fn_span_decl(65333, "$a")

    facts = [
        {"fact_id": "F-01", "symbol": "OnRoomNotify case labels", "value": str(len(case_labels)),
         "evidence": "switch cases: " + ", ".join(case_labels) + "; cases 26-29 share OnSocialTeamInfoChange, 33-34 share OnNotifySocialTeamSyncInfo"},
        {"fact_id": "F-02", "symbol": "OnRoomNotify handler methods", "value": "18 total (17 Stage229 + OnGameStart Stage225)",
         "evidence": "17 sliced under restored/methods/room_notify/; OnGameStart restored in Stage225; 3 inline TLV cases (15/24/25) + 1 no-op (21) stay in Stage225 OnRoomNotify"},
        {"fact_id": "F-03", "symbol": "Inline TLV cases in OnRoomNotify", "value": "15->10007, 24->20014, 25->10060",
         "evidence": "GetTLVValueByType calls inside OnRoomNotify: " + ", ".join(tlv_types)},
        {"fact_id": "F-04", "symbol": "Handler-scanned TLV types", "value": "10013, 10006, 10058, 10031, 10067",
         "evidence": "OnOtherStandUp 10013; OnMoneyChange 10006/10058; OnAvatarChange 10031; OnPrivateRoomNeedReEnter 10067. All GetTLVValueByType in 25143: " + ", ".join(str(t) for t in tlv_all)},
        {"fact_id": "F-05", "symbol": "SLOT_HOLD_REASON_MAP entries", "value": str(len(map_keys)),
         "evidence": ", ".join("%s->%s(%s)" % (k, r, rv(r)) for k, r in map_keys) + "; fallback GiveCardAnim(" + rv("GiveCardAnim") + ")"},
        {"fact_id": "F-06", "symbol": "resolveHoldReason", "value": "(c=a.SLOT_HOLD_REASON_MAP[d])!=null?c:n.n.GiveCardAnim",
         "evidence": "module 36050 WaitForAnimationOp.resolveHoldReason; called by execute() (Stage228 slice) to IsPauseBy(c)"},
        {"fact_id": "F-07", "symbol": "OtherInfo.Value default `_a`", "value": "%d fields, %d chars" % (len(val_fields), 3284810 - 3282258),
         "evidence": "key fields present: PlayerCountNormalItemChangeInfo/UpdateTransparentInfo/RelationRoomServerInfo/NextSceneInfo; first=" + ",".join(val_fields[:5]) + "; last=" + ",".join(val_fields[-5:])},
        {"fact_id": "F-08", "symbol": "OtherInfo.Value codecs (not sliced)", "value": "gMK=Ba %d, kCg=Ma %d, V4p=$a %d" % (ba[2], ma[2], va[2]),
         "evidence": "module 65333 (204357B) exports gMK:()=>Ba, kCg:()=>Ma, V4p:()=>$a; too large for single-method slices, recorded as facts"},
        {"fact_id": "F-09", "symbol": "OnRoomNotify span", "value": "2249 chars (Stage225)",
         "evidence": "restored in Stage225 producers/25143_OnRoomNotify.method.js; Stage229 only adds case handlers"},
        {"fact_id": "F-10", "symbol": "Stage229 restored slices", "value": "20 slices / 6029 bytes",
         "evidence": "17 handlers 2883B + resolveHoldReason 88B + SLOT_HOLD_REASON_MAP 506B + _a 2552B"},
    ]

    out_dir.mkdir(parents=True, exist_ok=True)
    R24.write_csv(out_dir / "Stage229_Source_Index.csv",
                  ["restored_path", "category", "package", "member", "module_id", "symbol", "start",
                   "end_exclusive", "length", "sha256", "note"], idx_rows)
    R24.write_csv(out_dir / "Stage229_OnRoomNotify_Case_Map.csv",
                  ["case_label", "handler", "tlv_type", "effect", "restored_ref"],
                  [dict(zip(["case_label", "handler", "tlv_type", "effect", "restored_ref"], r)) for r in CASE_ROWS])
    R24.write_csv(out_dir / "Stage229_Case_Codec_Facts.csv",
                  ["fact_id", "symbol", "value", "evidence"], facts)

    summary = {
        "schema": "stage229.machine_summary.v1",
        "stage": STAGE,
        "inputs": {
            "extracted_packages": 47,
            "core_js_sha256": R24.sha256_hex((extracted / CORE).read_bytes()),
            "core_wxapkg_sha256": R24.sha256_hex(R24.DEFAULT_CORE_WXAPKG.read_bytes()),
        },
        "restored": {
            "total_files": len(idx_rows),
            "room_notify_handlers": sum(1 for r in idx_rows if r["restored_path"].startswith("restored/methods/room_notify/")),
            "slot_hold": sum(1 for r in idx_rows if r["restored_path"].startswith(("restored/methods/slot_hold/", "restored/data/"))),
            "codec": sum(1 for r in idx_rows if r["restored_path"].startswith("restored/functions/")),
            "total_bytes": sum(r["length"] for r in idx_rows),
        },
        "key_values": {
            "on_room_notify_case_labels": len(case_labels),
            "on_room_notify_handlers_restored": 17,
            "slot_hold_map_entries": len(map_keys),
            "value_default_fields": len(val_fields),
            "slot_reasons": {k: rv(r) for k, r in map_keys},
        },
    }
    (out_dir / "Stage229_Machine_Summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    return summary, idx_rows, facts


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--extracted", type=Path, default=DEFAULT_EXTRACTED)
    ap.add_argument("--kit", type=Path, default=DEFAULT_KIT)
    args = ap.parse_args()
    summary, idx, facts = build(args.extracted, args.kit / "analysis" / "stage229", args.kit / "restored")
    print("restored:", summary["restored"])
    print("key_values:", summary["key_values"])
    for r in idx:
        print(" ", r["category"], r["module_id"], r["symbol"], r["start"], r["length"])
    for f in facts:
        print("  F", f["fact_id"], f["symbol"], "=", f["value"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
