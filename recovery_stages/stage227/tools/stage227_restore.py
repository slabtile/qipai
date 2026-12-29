#!/usr/bin/env python3
"""Stage227 source restoration: pause/resume API + reconnect cache chain.

Restores exact slices (read-only) for:
  - module 67313 GameSvrMsgDispatcher state API: Reset, TryRecordMsgAfterReconnect, TryDispatchMsgSync,
    PauseForTime, Pause, ForceResume, IsPauseBy, IsPaused, HasPendingHoldableMsg, GetActivePauseReasonsStr,
    SetReconnectSvrMsgAction, ClearReconnectSvrMsgAction, OnLeaveRoom
  - module 25143 TSDK reconnect/scene methods: OnEnterRoomDirectEnd, OnGameSvrReconnectInfo, OnLeaveRoomEnd,
    OnMainsvrInfo, OnEnterRoomEnd, TryDealOrCacheLoginGameSvrRspInfo
  - PauseForever external caller methods: 91761 OnResult, 33455 DoPause/DoResume,
    21920 PauseServerMsg/ResumeServerMsg (static + instance)
Also records pause/reconnect chain and dispatcher state facts (reason enum 0..378, IsPauseMsgCrossStageGameResult
defaults in module 20939, alias-resolved call counts).
"""
from __future__ import annotations

import argparse
import bisect
import importlib.util
import json
import re
from pathlib import Path

STAGE = 227
SCRATCH = Path(r"D:/Qoder/qoder/2026-12-28/6772c4c8/scratch")
KIT224 = SCRATCH / "stage224_kit"
spec = importlib.util.spec_from_file_location("stage224_restore", str(KIT224 / "tools" / "stage224_restore.py"))
R24 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(R24)

DEFAULT_EXTRACTED = R24.DEFAULT_EXTRACTED
DEFAULT_KIT = SCRATCH / "stage227_kit"
CORE = R24.CORE

# (group, module id, method name, occurrence, expected_len, slug, note)
METHOD_TARGETS = [
    # ---- 67313 dispatcher state API ----
    ("dispatcher", 67313, "Reset", 0, 251, "67313_Reset", "Reset(reason, l=!0, d=!1): clears m_msgList/m_isDispatching/m_isLeavingRoom/m_nonHoldMsgList, optional holdDict/nonHoldMsgWhitelist"),
    ("dispatcher", 67313, "TryRecordMsgAfterReconnect", 0, 348, "67313_TryRecordMsgAfterReconnect", "If m_onSvrReconnectInfoAction!=null and evt not in whitelist: assert IsPaused, push {evtID,msg,errNo} to m_msgListAfterReconnect, return true"),
    ("dispatcher", 67313, "TryDispatchMsgSync", 0, 40, "67313_TryDispatchMsgSync", "TryDispatchMsgSync(){this.DispatchMsg()}"),
    ("dispatcher", 67313, "PauseForTime", 0, 51, "67313_PauseForTime", "PauseForTime(o,l,d=null){this.PauseInner(o,l,d,!1)}"),
    ("dispatcher", 67313, "Pause", 0, 48, "67313_Pause", "Pause(o,l=8e3,d=null){this.PauseInner(o,l,d,!0)}"),
    ("dispatcher", 67313, "ForceResume", 0, 165, "67313_ForceResume", "ForceResume(o): invokes every hold callback with 2, clears m_holdDict"),
    ("dispatcher", 67313, "IsPauseBy", 0, 43, "67313_IsPauseBy", "IsPauseBy(o){return this.m_holdDict.has(o)}"),
    ("dispatcher", 67313, "IsPaused", 0, 41, "67313_IsPaused", "IsPaused(){return this.m_holdDict.size>0}"),
    ("dispatcher", 67313, "HasPendingHoldableMsg", 0, 55, "67313_HasPendingHoldableMsg", "HasPendingHoldableMsg(){return this.m_msgList.length>0}"),
    ("dispatcher", 67313, "GetActivePauseReasonsStr", 0, 156, "67313_GetActivePauseReasonsStr", "Joins m_holdDict keys as `${r[l]}(${l})` (reason enum name + id) or 'none'"),
    ("dispatcher", 67313, "SetReconnectSvrMsgAction", 0, 164, "67313_SetReconnectSvrMsgAction", "Assert IsPaused; set m_onSvrReconnectInfoAction=o; clear m_msgListAfterReconnect"),
    ("dispatcher", 67313, "ClearReconnectSvrMsgAction", 0, 103, "67313_ClearReconnectSvrMsgAction", "m_onSvrReconnectInfoAction=null; m_msgListAfterReconnect.clear()"),
    ("dispatcher", 67313, "OnLeaveRoom", 0, 142, "67313_OnLeaveRoom", "DispatchTrialBeanMoneyBeforeLeave; Reset('OnLeaveRoom',!1); ClearReconnectSvrMsgAction; m_isLeavingRoom=!0"),
    # ---- 25143 reconnect / scene methods ----
    ("reconnect", 25143, "OnEnterRoomDirectEnd", 0, 1666, "25143_OnEnterRoomDirectEnd", "Clears pending reconnect action + ClearReconnectSvrMsgAction; emits 25004; routes result to TryDealOrCacheLoginGameSvrRspInfo"),
    ("reconnect", 25143, "OnGameSvrReconnectInfo", 0, 591, "25143_OnGameSvrReconnectInfo", "Logs dispatcher.IsPaused; pending=null; ClearReconnectSvrMsgAction; decode EN3 -> TryDealOrCacheLoginGameSvrRspInfo"),
    ("reconnect", 25143, "OnLeaveRoomEnd", 0, 421, "25143_OnLeaveRoomEnd", "pending=null; if LogoutReason==9 and ResultID==0 emits OnGameSvrMsg(109087) else event 109087"),
    ("reconnect", 25143, "OnMainsvrInfo", 0, 752, "25143_OnMainsvrInfo", "Fires m_pendingReconnectLoginAction once; handles InfoType==2 (OnGameSvrMsg 109085/109405) or RequestEnterRoomDirect"),
    ("reconnect", 25143, "OnEnterRoomEnd", 0, 2597, "25143_OnEnterRoomEnd", "PauseForever(LoadModuleBySceneID=280) ... finally Resume(LoadModuleBySceneID); Reset('OnEnterRoomEnd',!1); defers pending reconnect login until OnMainsvrInfo"),
    ("reconnect", 25143, "TryDealOrCacheLoginGameSvrRspInfo", 0, 434, "25143_TryDealOrCacheLoginGameSvrRspInfo", "If dispatcher.IsPaused && IsCurGameStage -> SetReconnectSvrMsgAction(Se) else run Se() (OnEnterRoomEnd)"),
    # ---- PauseForever external callers ----
    ("pause_forever", 91761, "OnResult", 0, 1244, "91761_OnResult", "PauseForever(ShowResult=25) at result stage start; schedules finish/result animation timers"),
    ("pause_forever", 33455, "DoPause", 0, 98, "33455_DoPause", "static DoPause(): if !IsPauseBy(TranningGuide=13) PauseForever(TranningGuide)"),
    ("pause_forever", 33455, "DoResume", 0, 93, "33455_DoResume", "DoResume(): if IsPauseBy(TranningGuide=13) Resume(TranningGuide)"),
    ("pause_forever", 21920, "PauseServerMsg", 0, 141, "21920_PauseServerMsg_static", "static PauseServerMsg(): guard Mn.m_msgPaused; PauseForever(TranningGuide=13)"),
    ("pause_forever", 21920, "ResumeServerMsg", 0, 136, "21920_ResumeServerMsg_static", "static ResumeServerMsg(): if Mn.m_msgPaused && IsPauseBy(TranningGuide) Resume(TranningGuide)"),
    ("pause_forever", 21920, "PauseServerMsg", 1, 145, "21920_PauseServerMsg_instance", "instance PauseServerMsg(): guard this.m_msgPaused; PauseForever(TranningGuide=13)"),
    ("pause_forever", 21920, "ResumeServerMsg", 1, 97, "21920_ResumeServerMsg_instance", "instance ResumeServerMsg(): if this.m_msgPaused -> Resume(TranningGuide=13)"),
]

# chain CSV rows: (chain_id, kind, module_id, method, detail, reason_or_state, counterpart, restored_ref)
CHAIN_ROWS = [
    ("C-01", "pause_forever_caller", 25143, "OnEnterRoomEnd", "PauseForever(Oe.n.LoadModuleBySceneID); finally Resume(Oe.n.LoadModuleBySceneID)",
     "LoadModuleBySceneID=280", "Resume(LoadModuleBySceneID) in same method finally block",
     "restored/methods/reconnect/25143_OnEnterRoomEnd.method.js"),
    ("C-02", "pause_forever_caller", 91761, "OnResult", "PauseForever(l.n.ShowResult) at result show start",
     "ShowResult=25", "Resume(ShowResult) by 4 Stage226 callers (95795/4700 AutoStartGame; 10656/86944 dispose)",
     "restored/methods/pause_forever/91761_OnResult.method.js"),
    ("C-03", "pause_forever_caller", 7639, "bindDependencyEvent", "PauseForever(G.n.LoadGameRes) while async resources load; Resume(G.n.LoadGameRes) when all complete",
     "LoadGameRes=144", "Resume(LoadGameRes) in same method (Stage224 restored)",
     "stage224_kit/restored/methods/event_bus/module7639_bindDependencyEvent.method.js"),
    ("C-04", "pause_forever_caller", 33455, "DoPause", "static DoPause(): !IsPauseBy(TranningGuide) -> PauseForever(TranningGuide)",
     "TranningGuide=13", "DoResume(): IsPauseBy(TranningGuide) -> Resume(TranningGuide)",
     "restored/methods/pause_forever/33455_DoPause.method.js"),
    ("C-05", "pause_forever_caller", 21920, "PauseServerMsg(static)", "guard Mn.m_msgPaused; PauseForever(TranningGuide)",
     "TranningGuide=13", "static ResumeServerMsg(): m_msgPaused && IsPauseBy -> Resume(TranningGuide)",
     "restored/methods/pause_forever/21920_PauseServerMsg_static.method.js"),
    ("C-06", "pause_forever_caller", 21920, "PauseServerMsg(instance)", "guard this.m_msgPaused; PauseForever(TranningGuide)",
     "TranningGuide=13", "instance ResumeServerMsg(): m_msgPaused -> Resume(TranningGuide)",
     "restored/methods/pause_forever/21920_PauseServerMsg_instance.method.js"),
    ("C-07", "pause_resume_method", 33455, "DoResume", "if IsPauseBy(TranningGuide) Resume(TranningGuide)",
     "TranningGuide=13", "pairs with C-04 DoPause", "restored/methods/pause_forever/33455_DoResume.method.js"),
    ("C-08", "reconnect_set", 25143, "TryDealOrCacheLoginGameSvrRspInfo", "if dispatcher.IsPaused(): IsCurGameStage ? SetReconnectSvrMsgAction(Se) : log + run Se(); else run Se()",
     "m_onSvrReconnectInfoAction", "dispatcher DispatchMsg consumes m_onSvrReconnectInfoAction (Stage225 module_67313)",
     "restored/methods/reconnect/25143_TryDealOrCacheLoginGameSvrRspInfo.method.js"),
    ("C-09", "reconnect_clear", 25143, "OnGameSvrReconnectInfo", "pendingReconnectLoginAction=null; ClearReconnectSvrMsgAction(); decode EN3 -> TryDealOrCacheLoginGameSvrRspInfo",
     "m_onSvrReconnectInfoAction=null", "ClearReconnectSvrMsgAction in 67313",
     "restored/methods/reconnect/25143_OnGameSvrReconnectInfo.method.js"),
    ("C-10", "reconnect_clear", 25143, "OnEnterRoomDirectEnd", "pendingReconnectLoginAction=null; ClearReconnectSvrMsgAction(); emit 25004; result -> TryDealOrCacheLoginGameSvrRspInfo",
     "m_onSvrReconnectInfoAction=null", "ClearReconnectSvrMsgAction in 67313",
     "restored/methods/reconnect/25143_OnEnterRoomDirectEnd.method.js"),
    ("C-11", "reconnect_clear_leave", 67313, "OnLeaveRoom", "DispatchTrialBeanMoneyBeforeLeave; Reset('OnLeaveRoom',!1); ClearReconnectSvrMsgAction(); m_isLeavingRoom=!0",
     "m_isLeavingRoom=true", "Reset resets m_isLeavingRoom=false",
     "restored/methods/dispatcher/67313_OnLeaveRoom.method.js"),
    ("C-12", "reconnect_defer", 25143, "OnEnterRoomEnd", "if ReConnectPlaying(Ot) && IsCurPlayingStage(): m_pendingReconnectLoginAction=()=>{qe(),gt()}; RequestMainsvrInfo(); return",
     "m_pendingReconnectLoginAction", "fired once in OnMainsvrInfo (C-13)",
     "restored/methods/reconnect/25143_OnEnterRoomEnd.method.js"),
    ("C-13", "reconnect_fire", 25143, "OnMainsvrInfo", "if m_pendingReconnectLoginAction!=null: take, null, invoke()",
     "m_pendingReconnectLoginAction", "set in OnEnterRoomEnd (C-12)",
     "restored/methods/reconnect/25143_OnMainsvrInfo.method.js"),
    ("C-14", "reconnect_record", 67313, "TryRecordMsgAfterReconnect", "if m_onSvrReconnectInfoAction==null return false; non-whitelisted evt: assert IsPaused, push to m_msgListAfterReconnect, return true",
     "m_msgListAfterReconnect", "called at top of OnGameSvrMsgInternal (Stage225 restored)",
     "restored/methods/dispatcher/67313_TryRecordMsgAfterReconnect.method.js"),
    ("C-15", "leave_guard", 67313, "OnLeaveRoom -> OnGameSvrMsgInternal", "OnLeaveRoom sets m_isLeavingRoom=!0; OnGameSvrMsgInternal ignores evtID!=109087 while m_isLeavingRoom",
     "m_isLeavingRoom", "Reset() clears m_isLeavingRoom on re-enter",
     "restored/methods/dispatcher/67313_OnLeaveRoom.method.js"),
    ("C-16", "state_helpers", 67313, "GetActivePauseReasonsStr / IsPaused / IsPauseBy / HasPendingHoldableMsg / ForceResume", "state inspection + force clear (callbacks invoked with 2)",
     "m_holdDict", "ForceResume external callers: 69641 SendGameSoMsg, 16155 LeaveRoomForChangeScene, 84129 UILeaveRoomHoldService",
     "restored/methods/dispatcher/67313_ForceResume.method.js"),
    ("C-17", "leave_room_caller", 43213, "OnLeaveRoom caller", "dispatcher.c.Instance.OnLeaveRoom() external call site",
     "m_isLeavingRoom", "OnLeaveRoom defined in 67313 (C-11)",
     "fact F-11 (caller not sliced in Stage227)"),
]


def find_method_def(js: str, mod_start: int, mod_end: int, name: str, occurrence: int = 0):
    """Find the occurrence-th `name(args){...}` definition inside a module; returns (start, end) at name."""
    found = []
    pat = re.compile(r"(?<![A-Za-z0-9_$])" + re.escape(name) + r"\s*\(")
    for mm in pat.finditer(js, mod_start, mod_end):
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
        try:
            close = R24.match_brace(js, i)
        except ValueError:
            continue
        found.append((mm.start(), close + 1))
    if len(found) <= occurrence:
        raise ValueError("method %s#%d not found" % (name, occurrence))
    return found[occurrence]


def alias_calls(core: str, rng: dict, channel: str) -> dict:
    """Count alias-resolved `<alias>.c.Instance.<channel>(` calls per module (excluding 67313)."""
    starts = sorted((s, m) for m, (s, e) in rng.items())
    alias = {}
    for mid, (s, e) in rng.items():
        head = core[s:min(e, s + 3000)]
        for mm in re.finditer(r"(?<![A-Za-z0-9_$])([A-Za-z_$][\w$]*)\s*=\s*t\(67313\)", head):
            alias.setdefault(mid, set()).add(mm.group(1))
    total = 0
    hits = []
    for mid, (s, e) in rng.items():
        if mid == 67313 or mid not in alias:
            continue
        mod = core[s:e]
        c = 0
        for al in alias[mid]:
            c += len(re.findall(r"(?<![A-Za-z0-9_$])" + re.escape(al) + r"\.c\.Instance\." + re.escape(channel) + r"\(", mod))
        if c:
            total += c
            hits.append({"module_id": mid, "count": c})
    return {"total": total, "hits": hits}


def build(extracted: Path, out_dir: Path, restored_dir: Path):
    idx_rows: list[dict] = []
    js_cache: dict[str, str] = {}

    def load(member: str) -> str:
        if member not in js_cache:
            js_cache[member] = R24.read_text(extracted / member)
        return js_cache[member]

    core = load(CORE)
    rng = {m: (s, e) for m, s, e in R24.module_index(core)}

    for group, mid, name, occ, expected_len, slug, note in METHOD_TARGETS:
        s, e = rng[mid]
        ms, me = find_method_def(core, s, e, name, occ)
        if me - ms != expected_len:
            raise ValueError("length mismatch %s %s#%d: got %d expected %d" % (mid, name, occ, me - ms, expected_len))
        text = core[ms:me]
        rel, n, h = R24.write_slice(restored_dir, f"methods/{group}/{slug}.method.js", text)
        idx_rows.append({
            "restored_path": f"restored/{rel}", "category": "method", "package": R24.PKG_BY_MEMBER[CORE],
            "member": "/" + CORE.split("/", 1)[1], "module_id": mid, "symbol": name,
            "start": ms, "end_exclusive": me, "length": n, "sha256": h,
            "note": note if occ == 0 else f"{note} (occurrence #{occ})",
        })

    # ---- facts ----
    mod67313 = core[rng[67313][0]:rng[67313][1]]
    def reason_value(nm: str) -> int:
        mm = re.search(r"n\.%s=(\d+)" % re.escape(nm), mod67313)
        if not mm:
            raise ValueError("reason %s not found" % nm)
        return int(mm.group(1))

    enum_entries = len(re.findall(r"\[n\.([A-Za-z0-9_$]+)=\d+\]=", mod67313[:19342]))
    pause_calls = alias_calls(core, rng, "Pause")
    pft_calls = alias_calls(core, rng, "PauseForTime")
    pf_calls = alias_calls(core, rng, "PauseForever")
    fr_calls = alias_calls(core, rng, "ForceResume")
    resume_calls = alias_calls(core, rng, "Resume")
    ipb_calls = alias_calls(core, rng, "IsPauseBy")
    ip_calls = alias_calls(core, rng, "IsPaused")
    hph_calls = alias_calls(core, rng, "HasPendingHoldableMsg")
    fact_rows = [
        {"fact_id": "F-01", "symbol": "PauseReason enum (67313 r/n)", "value": str(enum_entries),
         "evidence": "module 67313 head `(n=r||(r={}))[...]`: 379 entries 0..378; key values ShowResult=%d, LoadGameRes=%d, TranningGuide=%d, LoadModuleBySceneID=%d" % (
             reason_value("ShowResult"), reason_value("LoadGameRes"), reason_value("TranningGuide"), reason_value("LoadModuleBySceneID"))},
        {"fact_id": "F-02", "symbol": "PauseForever allowed reasons", "value": "8",
         "evidence": "assert list: ShowResult(%d), FinaResult(%d), NewbieGuideJJP(%d), TranningGuide(%d), GuideJL(%d), LoadGameRes(%d), LoadModuleBySceneID(%d), PlayMatchVS(%d)" % (
             reason_value("ShowResult"), reason_value("FinaResult"), reason_value("NewbieGuideJJP"), reason_value("TranningGuide"),
             reason_value("GuideJL"), reason_value("LoadGameRes"), reason_value("LoadModuleBySceneID"), reason_value("PlayMatchVS"))},
        {"fact_id": "F-03", "symbol": "PauseForever( call sites", "value": "total=7, external=%d" % pf_calls["total"],
         "evidence": "67313 def + external: " + ", ".join("mod%d x%d" % (h["module_id"], h["count"]) for h in pf_calls["hits"])},
        {"fact_id": "F-04", "symbol": "Pause / PauseForTime / ForceResume calls", "value": "Pause=%d, PauseForTime=%d, ForceResume=%d" % (
             pause_calls["total"], pft_calls["total"], fr_calls["total"]),
         "evidence": "alias-resolved `.c.Instance.<channel>(` calls in core excluding 67313; ForceResume callers: " + ", ".join(
             "mod%d" % h["module_id"] for h in fr_calls["hits"])},
        {"fact_id": "F-05", "symbol": "Resume( calls", "value": str(resume_calls["total"]),
         "evidence": "alias-resolved `.c.Instance.Resume(` calls in core excluding 67313 (%d modules)" % len(resume_calls["hits"])},
        {"fact_id": "F-06", "symbol": "IsPauseBy / IsPaused / HasPendingHoldableMsg calls", "value": "IsPauseBy=%d, IsPaused=%d, HasPendingHoldableMsg=%d" % (
             ipb_calls["total"], ip_calls["total"], hph_calls["total"]),
         "evidence": "alias-resolved calls (HasPendingHoldableMsg callers: %s)" % ", ".join("mod%d" % h["module_id"] for h in hph_calls["hits"])},
        {"fact_id": "F-07", "symbol": "SetReconnectSvrMsgAction(", "value": str(core.count("SetReconnectSvrMsgAction(")),
         "evidence": "67313 def + 1 caller 25143 TryDealOrCacheLoginGameSvrRspInfo (IsPaused && IsCurGameStage)"},
        {"fact_id": "F-08", "symbol": "ClearReconnectSvrMsgAction(", "value": str(core.count("ClearReconnectSvrMsgAction(")),
         "evidence": "67313 def + OnLeaveRoom call + 25143 OnEnterRoomDirectEnd + 25143 OnGameSvrReconnectInfo"},
        {"fact_id": "F-09", "symbol": "TryRecordMsgAfterReconnect(", "value": str(core.count("TryRecordMsgAfterReconnect(")),
         "evidence": "67313 def + 1 call at top of OnGameSvrMsgInternal; non-whitelisted evt -> m_msgListAfterReconnect when m_onSvrReconnectInfoAction != null"},
        {"fact_id": "F-10", "symbol": "m_isLeavingRoom", "value": str(core.count("m_isLeavingRoom")),
         "evidence": "ctor init false; Reset sets false; OnGameSvrMsgInternal guard evt!=109087; OnLeaveRoom sets true"},
        {"fact_id": "F-11", "symbol": "OnLeaveRoom(", "value": str(core.count("OnLeaveRoom(")),
         "evidence": "67313 def + 1 external caller mod43213"},
        {"fact_id": "F-12", "symbol": "IsPauseMsgCrossStageGameResult", "value": str(core.count("IsPauseMsgCrossStageGameResult")),
         "evidence": "3 defaults =!1 in module 20939 presets (offsets 1248001/1252708/1254924) + 4 checks (95795/4700 AutoStartGame, 10656/86944 dispose); no true assignment in core"},
        {"fact_id": "F-13", "symbol": "m_pendingReconnectLoginAction", "value": str(core.count("m_pendingReconnectLoginAction")),
         "evidence": "25143 only: ctor null; OnEnterRoomByQuickEnd/OnEnterRoomDirectEnd/OnGameSvrReconnectInfo/OnLeaveRoomEnd null; OnMainsvrInfo invokes once; OnEnterRoomEnd defers"},
    ]

    out_dir.mkdir(parents=True, exist_ok=True)
    R24.write_csv(out_dir / "Stage227_Source_Index.csv",
                  ["restored_path", "category", "package", "member", "module_id", "symbol", "start",
                   "end_exclusive", "length", "sha256", "note"], idx_rows)
    R24.write_csv(out_dir / "Stage227_Pause_Resume_Chain.csv",
                  ["chain_id", "kind", "module_id", "method", "detail", "reason_or_state", "counterpart", "restored_ref"],
                  [dict(zip(["chain_id", "kind", "module_id", "method", "detail", "reason_or_state", "counterpart", "restored_ref"], r))
                   for r in CHAIN_ROWS])
    R24.write_csv(out_dir / "Stage227_Dispatcher_State_Facts.csv",
                  ["fact_id", "symbol", "value", "evidence"], fact_rows)

    summary = {
        "schema": "stage227.machine_summary.v1",
        "stage": STAGE,
        "inputs": {
            "extracted_packages": 47,
            "core_js_sha256": R24.sha256_hex((extracted / CORE).read_bytes()),
            "core_wxapkg_sha256": R24.sha256_hex(R24.DEFAULT_CORE_WXAPKG.read_bytes()),
        },
        "restored": {
            "methods": len(idx_rows),
            "dispatcher_methods": sum(1 for g, *_ in METHOD_TARGETS if g == "dispatcher"),
            "reconnect_methods": sum(1 for g, *_ in METHOD_TARGETS if g == "reconnect"),
            "pause_forever_callers": sum(1 for g, *_ in METHOD_TARGETS if g == "pause_forever"),
            "total_files": len(idx_rows),
            "total_bytes": sum(r["length"] for r in idx_rows),
        },
        "key_values": {
            "PauseReason_enum_entries": enum_entries,
            "ShowResult": reason_value("ShowResult"),
            "LoadGameRes": reason_value("LoadGameRes"),
            "TranningGuide": reason_value("TranningGuide"),
            "LoadModuleBySceneID": reason_value("LoadModuleBySceneID"),
            "PauseForever_external_callers": pf_calls["total"],
            "Pause_calls": pause_calls["total"],
            "PauseForTime_calls": pft_calls["total"],
            "ForceResume_calls": fr_calls["total"],
            "Resume_calls": resume_calls["total"],
            "IsPauseMsgCrossStageGameResult_occurrences": core.count("IsPauseMsgCrossStageGameResult"),
            "SetReconnectSvrMsgAction_total": core.count("SetReconnectSvrMsgAction("),
            "ClearReconnectSvrMsgAction_total": core.count("ClearReconnectSvrMsgAction("),
            "TryRecordMsgAfterReconnect_total": core.count("TryRecordMsgAfterReconnect("),
        },
    }
    (out_dir / "Stage227_Machine_Summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    return summary, idx_rows, fact_rows


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--extracted", type=Path, default=DEFAULT_EXTRACTED)
    ap.add_argument("--kit", type=Path, default=DEFAULT_KIT)
    args = ap.parse_args()
    summary, idx, facts = build(args.extracted, args.kit / "analysis" / "stage227", args.kit / "restored")
    print("restored:", summary["restored"])
    print("key_values:", summary["key_values"])
    for r in idx:
        print(" ", r["module_id"], r["symbol"], r["start"], r["length"])
    for f in facts:
        print("  F", f["fact_id"], f["symbol"], "=", f["value"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
