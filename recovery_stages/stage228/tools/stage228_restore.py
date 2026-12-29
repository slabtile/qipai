#!/usr/bin/env python3
"""Stage228 source restoration: gameplay Pause/Resume caller methods.

Restores exact slices (read-only) for the remaining dispatcher state-channel caller methods:
  - gameplay (35 methods): Hold/Release MessageOp execute (80630), card deal/insert/type anim, order/multi-up/wild,
    stage/avatar/load hooks, ForceResume callers (69641/16155/84129), HasPendingHoldableMsg caller (70327), etc.
  - reconnect_extra (2): 25143 OnEnterRoomByQuickEnd (clears pending reconnect action), 43213 LeaveRoom (calls OnLeaveRoom)
  - playback (1): 65533 Next (IsPaused branch)
Also builds the auto-extracted call map (channel + reason enum name/value) and state-call facts. Corrects the Stage227
report's remaining count (35 remaining after 14 already restored, not 43).
"""
from __future__ import annotations

import argparse
import bisect
import importlib.util
import json
import re
from collections import Counter
from pathlib import Path

STAGE = 228
SCRATCH = Path(r"D:/Qoder/qoder/2026-12-28/6772c4c8/scratch")
KIT224 = SCRATCH / "stage224_kit"
spec = importlib.util.spec_from_file_location("stage224_restore", str(KIT224 / "tools" / "stage224_restore.py"))
R24 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(R24)

DEFAULT_EXTRACTED = R24.DEFAULT_EXTRACTED
DEFAULT_KIT = SCRATCH / "stage228_kit"
CORE = R24.CORE

# (group, module id, method name, expected_start, expected_len, slug, note)
METHOD_TARGETS = [
    ("gameplay", 23427, "safeReleaseMessageQueue", 266533, 207, "23427_safeReleaseMessageQueue", "GiveCardPipeline: IsPauseBy(GiveCardPipelineHold) && Resume(GiveCardPipelineHold)"),
    ("gameplay", 36050, "execute", 272057, 1376, "36050_execute", "WaitForAnimationOp execute: IsPauseBy(resolved hold reason) gate"),
    ("gameplay", 80630, "execute", 275639, 123, "80630_execute_HoldMessageOp", "class n HoldMessageOp execute: Pause(GiveCardPipelineHold=364)"),
    ("gameplay", 80630, "execute", 276730, 196, "80630_execute_ReleaseMessageOp", "class a ReleaseMessageOp execute: IsPauseBy+Resume(GiveCardPipelineHold=364)"),
    ("gameplay", 69641, "SendGameSoMsg", 629705, 351, "69641_SendGameSoMsg", "IsPaused()/ForceResume call in simulator send path"),
    ("gameplay", 74326, "BeforeAnim", 829285, 541, "74326_BeforeAnim", "Pause(GiveCardAnim=30, 8e3, cb)"),
    ("gameplay", 74326, "ResumeMsg", 829826, 50, "74326_ResumeMsg", "Resume(GiveCardAnim=30)"),
    ("gameplay", 73544, "dispose", 988418, 194, "73544_dispose", "Resume(DealCardAnim=20) on dispose"),
    ("gameplay", 73544, "OnEventDealCard", 990563, 1180, "73544_OnEventDealCard", "Pause/Resume(DealCardAnim=20)"),
    ("gameplay", 73544, "OnEventDealOneCard", 991743, 213, "73544_OnEventDealOneCard", "Pause/Resume(DealCardAnim=20)"),
    ("gameplay", 73544, "OnEventDealOneCardToAllSerially", 991956, 239, "73544_OnEventDealOneCardToAllSerially", "Pause/Resume(DealCardAnim=20)"),
    ("gameplay", 43092, "PlayInsertSelf", 994375, 495, "43092_PlayInsertSelf", "Pause/Resume(BottomCardInsertHandAnim=21)"),
    ("gameplay", 48755, "PlayCardTypeAnim", 1004740, 867, "48755_PlayCardTypeAnim", "IsPauseBy/Pause/Resume(GiveCardAnim=30)"),
    ("gameplay", 630, "OnEventNotifyMultiUpResult", 1020583, 434, "630_OnEventNotifyMultiUpResult", "Pause/Resume(MultiUpEnd=22)"),
    ("gameplay", 6874, "PauseMsgIfAllPlayerDone", 1024468, 159, "6874_PauseMsgIfAllPlayerDone", "PauseForTime(BeforeOrderResult=23, 500)"),
    ("gameplay", 6874, "OnEventOrderResultRsp", 1025527, 337, "6874_OnEventOrderResultRsp", "PauseForTime(OnOrderResult=39, OrderResultPauseTimeMS)"),
    ("gameplay", 6874, "ShowOrderResult", 1026094, 1135, "6874_ShowOrderResult", "Pause/Resume(OrderResult=24)"),
    ("gameplay", 62995, "OnEventNotifySelectBeneathResult", 1038828, 187, "62995_OnEventNotifySelectBeneathResult", "PauseForTime(OnNotifySelectBeneathResult=27, 2e3/3e3)"),
    ("gameplay", 11557, "OnEventNofityUIShowWild", 1042360, 1132, "11557_OnEventNofityUIShowWild", "Pause/Resume(DelayShowWildCard=1)"),
    ("gameplay", 16155, "LeaveRoomForChangeScene", 1049996, 99, "16155_LeaveRoomForChangeScene", "ForceResume call when leaving room for scene change"),
    ("gameplay", 16155, "EnterRoomSuccessImpl", 1058300, 2946, "16155_EnterRoomSuccessImpl", "Pause(LoadStageResDownload=372) in enter-room success flow"),
    ("gameplay", 84129, "UILeaveRoomHoldService", 1075018, 206, "84129_UILeaveRoomHoldService", "ForceResume call in UI leave-room hold service"),
    ("gameplay", 29820, "OnEventStageAssetsReady", 1085150, 148, "29820_OnEventStageAssetsReady", "Resume(TransitionAni=32)"),
    ("gameplay", 95795, "FinishWaitForUserEnter", 1202967, 340, "95795_FinishWaitForUserEnter", "Resume(InRoomLoadAvatar=35)"),
    ("gameplay", 95795, "OnEventPreEnterRoom", 1203722, 899, "95795_OnEventPreEnterRoom", "Pause(InRoomLoadAvatar=35)"),
    ("gameplay", 86939, "InitCommonSettings", 1259544, 494, "86939_InitCommonSettings", "Resume(LoadStageResDownload=372)"),
    ("gameplay", 38927, "ShowMultiValue", 1482261, 735, "38927_ShowMultiValue", "Pause/Resume(MultiUpAnim=34, 3e3)"),
    ("gameplay", 82602, "ResumeRotationAnimHold", 1485817, 138, "82602_ResumeRotationAnimHold", "Resume(BottomCardsRotationAnim=36)"),
    ("gameplay", 82602, "PlayShowBottomCrdAnim", 1486005, 694, "82602_PlayShowBottomCrdAnim", "Pause(BottomCardsRotationAnim=36, 3e3)"),
    ("gameplay", 63415, "PlayTipsAnim", 1516873, 676, "63415_PlayTipsAnim", "Resume(RunFastOrderAnim=28)"),
    ("gameplay", 63415, "PlayAnim", 1519539, 249, "63415_PlayAnim", "Pause(RunFastOrderAnim=28)"),
    ("gameplay", 77073, "PlayTipsAnim", 1521007, 584, "77073_PlayTipsAnim", "Resume(RunFastOrderAnim=28)"),
    ("gameplay", 77073, "PlayAnim", 1523581, 249, "77073_PlayAnim", "Pause(RunFastOrderAnim=28)"),
    ("gameplay", 70327, "OnGiveCardTimeupCommon", 1651188, 1027, "70327_OnGiveCardTimeupCommon", "IsPaused() && HasPendingHoldableMsg() && IsFightMode branch"),
    ("gameplay", 21920, "OnEventTSDKStartGame", 4260865, 705, "21920_OnEventTSDKStartGame", "PauseForTime(MjpGameStart=92, 1e3*clip.length)"),
    ("reconnect_extra", 25143, "OnEnterRoomByQuickEnd", 651194, 2285, "25143_OnEnterRoomByQuickEnd", "Clears m_sceneIdIfLockState=false and m_pendingReconnectLoginAction=null"),
    ("reconnect_extra", 43213, "LeaveRoom", 487564, 274, "43213_LeaveRoom", "Calls dispatcher.OnLeaveRoom(); on 123070027 calls listener.OnLeaveRoomEnd(0,null)"),
    ("playback", 65533, "Next", 575413, 918, "65533_Next", "PlayBack Next(): IsPaused() branch logs PlayBack and defers super.Next"),
]

CHANNELS = ["PauseForTime", "PauseForever", "Pause", "Resume", "IsPauseBy", "IsPaused", "HasPendingHoldableMsg",
            "ForceResume", "GetActivePauseReasonsStr", "OnLeaveRoom"]
CALL_RE = re.compile(r"(?<![A-Za-z0-9_$])([A-Za-z_$][\w$]*)\.c\.Instance\.(" + "|".join(CHANNELS) + r")\(")


def find_exact(js: str, mod_start: int, mod_end: int, name: str, expected_start: int):
    """Find `name(args){...}` definition whose start == expected_start; returns (start, end)."""
    pat = re.compile(r"(?<![A-Za-z0-9_$])" + re.escape(name) + r"\s*\(")
    for mm in pat.finditer(js, mod_start, mod_end):
        if mm.start() != expected_start:
            continue
        i = mm.end()
        depth = 1
        while i < mod_end and depth:
            if js[i] == "(":
                depth += 1
            elif js[i] == ")":
                depth -= 1
            i += 1
        while i < mod_end and js[i] in " \t\r\n":
            i += 1
        if i >= mod_end or js[i] != "{":
            continue
        close = R24.match_brace(js, i)
        return mm.start(), close + 1
    raise ValueError("method %s @%d not found" % (name, expected_start))


def build_alias_map(core: str, rng: dict) -> dict:
    alias = {}
    for mid, (s, e) in rng.items():
        head = core[s:min(e, s + 3000)]
        for mm in re.finditer(r"(?<![A-Za-z0-9_$])([A-Za-z_$][\w$]*)\s*=\s*t\(67313\)", head):
            alias.setdefault(mid, set()).add(mm.group(1))
    return alias


def build_reason_map(mod67313: str) -> dict:
    out = {}
    for name, val in re.findall(r"n\.([A-Za-z0-9_$]+)=(\d+)\]", mod67313[:19342]):
        out[name] = int(val)
    return out


def first_arg(text: str, open_idx: int):
    """Extract first top-level argument of a call starting at open_idx=='('; returns (arg0, has_more)."""
    i = open_idx + 1
    n = len(text)
    depth = 0
    quote = None
    start = i
    while i < n:
        c = text[i]
        if quote:
            if c == "\\":
                i += 2
                continue
            if c == quote:
                quote = None
            i += 1
            continue
        if c in ("'", '"', "`"):
            quote = c
            i += 1
            continue
        if c in "([{":
            depth += 1
            i += 1
            continue
        if c in ")]}":
            if depth == 0 and c == ")":
                return text[start:i].strip(), False
            depth -= 1
            i += 1
            continue
        if c == "," and depth == 0:
            return text[start:i].strip(), True
        i += 1
    return text[start:].strip(), False


def extract_calls(slice_text: str, aliases: set, reason_map: dict):
    rows = []
    for mm in CALL_RE.finditer(slice_text):
        al = mm.group(1)
        if al not in aliases:
            continue
        ch = mm.group(2)
        open_idx = mm.end() - 1
        arg0, more = first_arg(slice_text, open_idx)
        rname = rval = ""
        rm = re.match(r"^[A-Za-z_$][\w$]*\.n\.([A-Za-z_$][\w$]*)$", arg0)
        if rm and rm.group(1) in reason_map:
            rname = rm.group(1)
            rval = str(reason_map[rm.group(1)])
        shown = "%s()" % ch if ch in ("IsPaused", "HasPendingHoldableMsg", "GetActivePauseReasonsStr", "OnLeaveRoom") and not arg0 else \
            "%s(%s%s)" % (ch, arg0, ", ..." if more else "")
        rows.append({"channel": ch, "call_expr": shown, "reason_name": rname, "reason_value": rval})
    return rows


def build(extracted: Path, out_dir: Path, restored_dir: Path):
    idx_rows: list[dict] = []
    js_cache: dict[str, str] = {}

    def load(member: str) -> str:
        if member not in js_cache:
            js_cache[member] = R24.read_text(extracted / member)
        return js_cache[member]

    core = load(CORE)
    rng = {m: (s, e) for m, s, e in R24.module_index(core)}
    alias_map = build_alias_map(core, rng)
    mod67313 = core[rng[67313][0]:rng[67313][1]]
    reason_map = build_reason_map(mod67313)

    call_rows: list[dict] = []
    call_seq = 0
    for group, mid, name, exp_start, exp_len, slug, note in METHOD_TARGETS:
        s, e = rng[mid]
        ms, me = find_exact(core, s, e, name, exp_start)
        if me - ms != exp_len:
            raise ValueError("length mismatch %s %s @%d: got %d expected %d" % (mid, name, exp_start, me - ms, exp_len))
        text = core[ms:me]
        rel, n, h = R24.write_slice(restored_dir, f"methods/{group}/{slug}.method.js", text)
        ref = f"restored/{rel}"
        idx_rows.append({
            "restored_path": ref, "category": "method", "package": R24.PKG_BY_MEMBER[CORE],
            "member": "/" + CORE.split("/", 1)[1], "module_id": mid, "symbol": name,
            "start": ms, "end_exclusive": me, "length": n, "sha256": h, "note": note,
        })
        for cr in extract_calls(text, alias_map.get(mid, set()), reason_map):
            call_seq += 1
            call_rows.append({
                "call_id": "D-%02d" % call_seq, "module_id": mid, "method": name,
                "channel": cr["channel"], "call_expr": cr["call_expr"],
                "reason_name": cr["reason_name"], "reason_value": cr["reason_value"],
                "restored_ref": ref,
            })
    # manual non-dispatcher-call row for reconnect pending clear
    call_seq += 1
    call_rows.append({
        "call_id": "D-%02d" % call_seq, "module_id": 25143, "method": "OnEnterRoomByQuickEnd",
        "channel": "state_clear", "call_expr": "m_sceneIdIfLockState=!1; m_pendingReconnectLoginAction=null",
        "reason_name": "m_pendingReconnectLoginAction", "reason_value": "",
        "restored_ref": "restored/methods/reconnect_extra/25143_OnEnterRoomByQuickEnd.method.js",
    })

    chan_counts = Counter(r["channel"] for r in call_rows)
    reason_counts = Counter(r["reason_name"] for r in call_rows if r["channel"] != "state_clear" and r["reason_name"])
    call_total = sum(1 for r in call_rows if r["channel"] != "state_clear")

    facts = [
        {"fact_id": "F-01", "symbol": "Stage228 caller methods", "value": str(len(idx_rows)),
         "evidence": "35 gameplay state-channel callers + 2 reconnect_extra (25143 OnEnterRoomByQuickEnd, 43213 LeaveRoom) + 1 playback (65533 Next)"},
        {"fact_id": "F-02", "symbol": "Stage228 dispatcher state calls", "value": str(call_total),
         "evidence": "auto-extracted alias-resolved `.c.Instance.<channel>(` calls + 1 state_clear row; by channel: " + ", ".join(
             "%s=%d" % (k, chan_counts.get(k, 0)) for k in CHANNELS + ["state_clear"])},
        {"fact_id": "F-03", "symbol": "Stage227 remaining-count correction", "value": "35 (Stage227 report said 43)",
         "evidence": "Stage227 scan had 49 unique caller methods = 14 already restored (Stage224 1: 7639 bindDependencyEvent; Stage226 5: 82924 RequestStartGame, 95795 AutoStartGame, 10656/86944 dispose, 4700 AutoStartGame; Stage227 8: 25143 OnEnterRoomEnd, 91761 OnResult, 33455 DoPause/DoResume, 21920 PauseServerMsg/ResumeServerMsg x2) + 35 remaining"},
        {"fact_id": "F-04", "symbol": "ForceResume callers", "value": str(chan_counts.get("ForceResume", 0)),
         "evidence": "69641 SendGameSoMsg, 16155 LeaveRoomForChangeScene, 84129 UILeaveRoomHoldService (all restored in Stage228)"},
        {"fact_id": "F-05", "symbol": "OnLeaveRoom callers", "value": "2 total (67313 def + 1 caller)",
         "evidence": "43213 LeaveRoom calls u.c.Instance.OnLeaveRoom(); on result 123070027 invokes InGameListener.OnLeaveRoomEnd(0,null)"},
        {"fact_id": "F-06", "symbol": "GiveCardPipelineHold pairing", "value": "364",
         "evidence": "80630 HoldMessageOp.execute: Pause(GiveCardPipelineHold=364); ReleaseMessageOp.execute: IsPauseBy+Resume(same); 23427 safeReleaseMessageQueue also IsPauseBy+Resume"},
        {"fact_id": "F-07", "symbol": "HasPendingHoldableMsg caller", "value": "1",
         "evidence": "70327 OnGiveCardTimeupCommon: IsPaused() && HasPendingHoldableMsg() && IsFightMode(GetPlayModeBySceneID(...)) branch"},
        {"fact_id": "F-08", "symbol": "IsPaused callers total", "value": "5",
         "evidence": "65533 Next (restored here); 69641 SendGameSoMsg (restored here); 25143 OnGameSvrReconnectInfo + TryDealOrCacheLoginGameSvrRspInfo (Stage227); 70327 OnGiveCardTimeupCommon (restored here)"},
        {"fact_id": "F-09", "symbol": "OnEnterRoomByQuickEnd", "value": "2285B",
         "evidence": "25143: m_sceneIdIfLockState=!1, m_pendingReconnectLoginAction=null, notifies m_pEvtRecord.OnEnterRoomByQuickEnd"},
        {"fact_id": "F-10", "symbol": "Distinct literal pause reasons used in Stage228", "value": str(len(reason_counts)),
         "evidence": ", ".join("%s=%s(x%d)" % (k, reason_map.get(k, "?"), v) for k, v in reason_counts.most_common())},
    ]

    out_dir.mkdir(parents=True, exist_ok=True)
    R24.write_csv(out_dir / "Stage228_Source_Index.csv",
                  ["restored_path", "category", "package", "member", "module_id", "symbol", "start",
                   "end_exclusive", "length", "sha256", "note"], idx_rows)
    R24.write_csv(out_dir / "Stage228_Pause_Resume_Call_Map.csv",
                  ["call_id", "module_id", "method", "channel", "call_expr", "reason_name", "reason_value", "restored_ref"],
                  call_rows)
    R24.write_csv(out_dir / "Stage228_State_Call_Facts.csv",
                  ["fact_id", "symbol", "value", "evidence"], facts)

    summary = {
        "schema": "stage228.machine_summary.v1",
        "stage": STAGE,
        "inputs": {
            "extracted_packages": 47,
            "core_js_sha256": R24.sha256_hex((extracted / CORE).read_bytes()),
            "core_wxapkg_sha256": R24.sha256_hex(R24.DEFAULT_CORE_WXAPKG.read_bytes()),
        },
        "restored": {
            "methods": len(idx_rows),
            "gameplay": sum(1 for t in METHOD_TARGETS if t[0] == "gameplay"),
            "reconnect_extra": sum(1 for t in METHOD_TARGETS if t[0] == "reconnect_extra"),
            "playback": sum(1 for t in METHOD_TARGETS if t[0] == "playback"),
            "total_files": len(idx_rows),
            "total_bytes": sum(r["length"] for r in idx_rows),
        },
        "calls": {
            "total": call_total,
            "by_channel": {k: chan_counts.get(k, 0) for k in CHANNELS},
            "distinct_literal_reasons": len(reason_counts),
        },
        "key_values": {
            "PauseReason_enum_entries": len(reason_map),
            "ForceResume_callers": chan_counts.get("ForceResume", 0),
            "HasPendingHoldableMsg_callers": chan_counts.get("HasPendingHoldableMsg", 0),
            "OnLeaveRoom_calls": chan_counts.get("OnLeaveRoom", 0),
            "Stage227_remaining_actual": 35,
        },
    }
    (out_dir / "Stage228_Machine_Summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    return summary, idx_rows, call_rows, facts


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--extracted", type=Path, default=DEFAULT_EXTRACTED)
    ap.add_argument("--kit", type=Path, default=DEFAULT_KIT)
    args = ap.parse_args()
    summary, idx, calls, facts = build(args.extracted, args.kit / "analysis" / "stage228", args.kit / "restored")
    print("restored:", summary["restored"])
    print("calls:", summary["calls"])
    for r in idx:
        print(" ", r["module_id"], r["symbol"], r["start"], r["length"])
    for c in calls:
        print("  ", c["call_id"], c["module_id"], c["method"], c["channel"], "|", c["call_expr"], "|", c["reason_name"], c["reason_value"])
    for f in facts:
        print("  F", f["fact_id"], f["symbol"], "=", f["value"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
