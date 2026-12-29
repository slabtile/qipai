#!/usr/bin/env python3
"""Stage225 source restoration: AsyncLoad dynamic-event producers & dispatcher.

Restores exact source slices (read-only) for the producer and dispatch chain of
events 109076 / 3713:
  - module 25143 TSDK in-game room handler (OnRoomNotify -> case 5 -> OnGameStart -> OnGameSvrMsg(109076))
  - module 97711 local GameSvrSimulator (NotifyRoomEvent / NotifyGameStart / NotifySimpleRoomEvent(5))
  - module 67313 GameSvrMsgDispatcher (OnGameSOMsg / SplitGameSvrMsgIfNeed / OnGameSvrMsgInternal / DispatchMsg / Pause / Resume)
  - module 73034 GameSvrMsg helpers (SOMsgType2EventID)
  - module 91958 StageEntries builder (AsyncLoadDefs read)
Reuses Stage224 slice/brace helpers; never touches phone, wxapkg files or prior stages.
"""
from __future__ import annotations

import argparse
import csv
import importlib.util
import json
import re
from pathlib import Path

STAGE = 225
SCRATCH = Path(r"D:/Qoder/qoder/2026-12-28/6772c4c8/scratch")
KIT224 = SCRATCH / "stage224_kit"

spec = importlib.util.spec_from_file_location("stage224_restore", str(KIT224 / "tools" / "stage224_restore.py"))
R24 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(R24)

DEFAULT_EXTRACTED = R24.DEFAULT_EXTRACTED
DEFAULT_KIT = SCRATCH / "stage225_kit"
CORE = R24.CORE
MODULEBASE = R24.MODULEBASE

# (member, module id, slug, note)
MODULE_TARGETS = [
    (CORE, 25143, "module_25143_TSDKInGameRoomHandler", "OnRoomNotify -> case 5 -> OnGameStart -> OnGameSvrMsg(109076)"),
    (CORE, 97711, "module_97711_GameSvrSimulator", "local simulator: NotifyRoomEvent / NotifyGameStart -> NotifySimpleRoomEvent(5)"),
    (CORE, 67313, "module_67313_GameSvrMsgDispatcher", "split map + OnGameSOMsg / OnGameSvrMsg / DispatchMsg / PauseForever / Resume"),
    (CORE, 73034, "module_73034_GameSvrMsgHelpers", "SOMsgType2EventID (identity, assert < 1e4)"),
    (MODULEBASE, 91958, "module_91958_StageEntriesBuilder", "GetStageEntriesByNameAfterAllModuleLoaded reads u.AsyncLoadDefs"),
]

# (member, module id, method, slug, note)
METHOD_TARGETS = [
    (CORE, 25143, "RegisterInGameEvent", "producers/25143_RegisterInGameEvent", "binds TSDK InGameListener to self"),
    (CORE, 25143, "OnRoomNotify", "producers/25143_OnRoomNotify", "RoomNotify decode + GameEvent[] switch (case 5 -> OnGameStart)"),
    (CORE, 25143, "OnGameStart", "producers/25143_OnGameStart", "OnGameSvrMsg(109076, GameEvent, undefined) into module 67313"),
    (CORE, 97711, "NotifyRoomEvent", "producers/97711_NotifyRoomEvent", "RoomNotify encode -> EventHandler.OnRoomNotify(0, bytes)"),
    (CORE, 97711, "NotifyGameStart", "producers/97711_NotifyGameStart", "NotifySimpleRoomEvent(5)"),
    (CORE, 97711, "NotifySimpleRoomEvent", "producers/97711_NotifySimpleRoomEvent", "builds GameEvent{EventID, PlayerID:-1, RoomID, TableID, SeatID:-1}"),
    (CORE, 67313, "InitEventSplitMap", "dispatcher/67313_InitEventSplitMap", "pre-registers only 109089/109090 alias splits; 109076/3713 added at runtime by 7639"),
    (CORE, 67313, "AddSplitMsg", "dispatcher/67313_AddSplitMsg", "delete + set m_eventSplitMap key r -> [n, r]"),
    (CORE, 67313, "RemoveSplitMsg", "dispatcher/67313_RemoveSplitMsg", "delete key (used by 7639 dispose)"),
    (CORE, 67313, "AddSplitMsgHandler", "dispatcher/67313_AddSplitMsgHandler", "extra split handler list"),
    (CORE, 67313, "RemoveSplitMsgHandler", "dispatcher/67313_RemoveSplitMsgHandler", ""),
    (CORE, 67313, "SplitGameSvrMsgIfNeed", "dispatcher/67313_SplitGameSvrMsgIfNeed", "for key event r: dispatches every evtID in m_eventSplitMap[r]"),
    (CORE, 67313, "OnGameSOMsg", "dispatcher/67313_OnGameSOMsg", "PurePB outer op.$case -> SOMsgType2EventID -> OnGameSvrMsg"),
    (CORE, 67313, "OnRawGameSOMsg", "dispatcher/67313_OnRawGameSOMsg", "observer-view seat filter then OnGameSOMsg"),
    (CORE, 67313, "OnGameSvrMsg", "dispatcher/67313_OnGameSvrMsg", "SplitGameSvrMsgIfNeed || OnGameSvrMsgInternal"),
    (CORE, 67313, "OnGameSvrMsgInternal", "dispatcher/67313_OnGameSvrMsgInternal", "queue into m_msgList / m_nonHoldMsgList and Dispatch*"),
    (CORE, 67313, "DispatchMsg", "dispatcher/67313_DispatchMsg", "emit(o.evtID, msg, errNo) loop; stops while IsPaused"),
    (CORE, 67313, "DispatchNonHoldMsg", "dispatcher/67313_DispatchNonHoldMsg", "non-hold queue dispatch"),
    (CORE, 67313, "PauseForever", "dispatcher/67313_PauseForever", "assert reason in enum (LoadGameRes=144 allowed), Pause(reason, PAUSE_FOREVER)"),
    (CORE, 67313, "Resume", "dispatcher/67313_Resume", "ResumeInner(reason, 0)"),
    (CORE, 67313, "PauseInner", "dispatcher/67313_PauseInner", "m_holdDict add + timeout watcher"),
    (CORE, 67313, "ResumeInner", "dispatcher/67313_ResumeInner", "m_holdDict delete + callback"),
    (CORE, 73034, "SOMsgType2EventID", "dispatcher/73034_SOMsgType2EventID", "assert(1e4 > n); return n (3713 -> 3713)"),
    (MODULEBASE, 91958, "GetStageEntriesByNameAfterAllModuleLoaded", "modulebase/91958_GetStageEntriesByNameAfterAllModuleLoaded", "reads u.AsyncLoadDefs"),
]

CHAIN_ROWS = [
    ("109076-01", "network_producer", 109076, "25143 OnRoomNotify", "module 25143 (core)",
     "TSDK InGameListener.OnRoomNotify(result, bytes) -> RoomNotify decode -> GameEvent[].EventID==5 -> this.OnGameStart(z, GameEvent) -> Oe.c.Instance.OnGameSvrMsg(109076, GameEvent, void 0)",
     "A (static source)"),
    ("109076-02", "local_simulator_producer", 109076, "97711 NotifyGameStart/NotifySimpleRoomEvent", "module 97711 (core), re-exported via 21920 t(97711) as LeisurePbGameSvrSimulator",
     "NotifyGameStart(){NotifySimpleRoomEvent(5)} -> builds GameEvent{EventID:5,PlayerID:-1,RoomID,TableID,SeatID:-1} -> NotifyRoomEvent -> EventHandler.OnRoomNotify(0, bytes) -> same 25143 OnRoomNotify path",
     "A (static source); Stage223 labeled this module 21920 (aggregator import), literal implementation is 97711"),
    ("109076-03", "payload_schema", 109076, "22036 GameEvent schema", "module 22036 (core)",
     "RoomNotify {GameEventNum, GameEvent[]}; GameEvent 7 fields: EventID, PlayerID, RoomID, TableID, SeatID, OtherInfoNum, OtherInfo[TLV]; OnRoomNotify reads EventID only, switch-case 5",
     "A (static source)"),
    ("109076-04", "dispatcher_entry", 109076, "67313 OnGameSvrMsg", "module 67313 (core)",
     "OnGameSvrMsg(evtID,msg,errNo) -> SplitGameSvrMsgIfNeed(evtID,msg,errNo) || OnGameSvrMsgInternal(evtID,msg,errNo)",
     "A (static source)"),
    ("109076-05", "runtime_split", 109076, "67313 SplitGameSvrMsgIfNeed + m_eventSplitMap", "module 67313 (core)",
     "m_eventSplitMap[109076] = [331048, 109076] (registered at runtime by module 7639 addSplitMsgs -> G.c.Instance.AddSplitMsg(r,[n,r])) -> OnGameSvrMsgInternal(331048,msg,errNo) + OnGameSvrMsgInternal(109076,msg,errNo)",
     "A (static); P3 runtime split map 109076->331048 confirmed by Stage222 capture"),
    ("109076-06", "dispatch_queue", 109076, "67313 OnGameSvrMsgInternal / DispatchMsg", "module 67313 (core)",
     "queues {evtID,msg,errNo} into m_msgList (or m_nonHoldMsgList) then DispatchMsg(): while m_msgList non-empty and !IsPaused(): emit(109092, evtID) then emit(evtID, msg, errNo)",
     "A (static)"),
    ("109076-07", "consumers", 109076, "16 listeners + gate callback", "modules 26476/75176/6159/39617/48755/95795/33464/7767/22534/96083/24563/74518/11683/21920 (x3) + 7639 gate",
     "Framework ECenter emit(109076,...) reaches 16 static listeners (all ignore payload) and gate callback onEvent(331048) (IsResLoadFinish/PauseForever(144)/Resume(144))",
     "A (listener source restored in Stage224); B (Register-time only runtime)"),
    ("3713-01", "network_producer_dispatch", 3713, "67313 OnGameSOMsg", "module 67313 (core)",
     "GameSOMsg Type 888 PurePB: op.$case=3713 -> SOMsgType2EventID(3713)=3713 -> OnGameSvrMsg(3713, op.value, Eno); op.value decoded by module 31633 schema (12 fields)",
     "A (static source)"),
    ("3713-02", "runtime_split", 3713, "67313 SplitGameSvrMsgIfNeed + m_eventSplitMap", "module 67313 (core)",
     "m_eventSplitMap[3713] = [331049, 3713] -> OnGameSvrMsgInternal(331049,msg,errNo) + OnGameSvrMsgInternal(3713,msg,errNo); no static ECenter listener for 3713; gate callback onEvent(331049)",
     "A (static); P3 runtime split map 3713->331049 confirmed by Stage222 capture"),
    ("3713-03", "newbie_global_bus", 3713, "Newbie CtrlNewbieAndBackflow.TTc", "module in Newbie package (txHappy global bus)",
     "g.w.U(3713) on GameGlobal.txHappy.w when activity offline; same numeric ID, separate bus, unrelated to module 67313 network dispatch",
     "A (static source, Stage224)"),
    ("shared-01", "pause_resume_state", "109076/3713", "7639 bindDependencyEvent -> 67313 PauseForever(144) / Resume(144)", "module 7639 + 67313 (core)",
     "gate callback: unfinished defs non-empty -> PauseForever(LoadGameRes=144) -> for each def WaitForLoadComplete -> last completes -> Resume(144)",
     "A (static source)"),
    ("shared-02", "pre_registered_splits", "other", "67313 InitEventSplitMap", "module 67313 (core)",
     "constructor pre-registers only AddSplitMsg for [109089,109090] aliases: 4,403,903,802,42,204,1504,2061; 109076/3713 are NOT pre-registered, only added at runtime by 7639",
     "A (static source)"),
]


def module_ranges_for(js: str):
    return R24.module_index(js)


def build(extracted: Path, out_dir: Path, restored_dir: Path):
    js_cache: dict[str, str] = {}

    def load(member: str) -> str:
        if member not in js_cache:
            js_cache[member] = R24.read_text(extracted / member)
        return js_cache[member]

    idx_rows: list[dict] = []
    for member, mid, slug, note in MODULE_TARGETS:
        js = load(member)
        idxx = {m: (s, e) for m, s, e in module_ranges_for(js)}
        if mid not in idxx:
            raise SystemExit("module %d not found in %s" % (mid, member))
        s, e = idxx[mid]
        text = js[s:e]
        rel, n, h = R24.write_slice(restored_dir, f"modules/{slug}.module.js", text)
        idx_rows.append({
            "restored_path": f"restored/{rel}", "category": "module", "package": R24.PKG_BY_MEMBER[member],
            "member": "/" + member.split("/", 1)[1], "module_id": mid, "symbol": slug,
            "start": s, "end_exclusive": e, "length": n, "sha256": h, "note": note,
        })

    for member, mid, name, slug, note in METHOD_TARGETS:
        js = load(member)
        idxx = {m: (s, e) for m, s, e in module_ranges_for(js)}
        s, e = idxx[mid]
        ms, me = R24.find_method_slice(js, s, e, name, None)
        text = js[ms:me]
        rel, n, h = R24.write_slice(restored_dir, f"methods/{slug}.method.js", text)
        idx_rows.append({
            "restored_path": f"restored/{rel}", "category": "method", "package": R24.PKG_BY_MEMBER[member],
            "member": "/" + member.split("/", 1)[1], "module_id": mid, "symbol": name,
            "start": ms, "end_exclusive": me, "length": n, "sha256": h, "note": note,
        })

    out_dir.mkdir(parents=True, exist_ok=True)
    R24.write_csv(out_dir / "Stage225_Source_Index.csv",
                  ["restored_path", "category", "package", "member", "module_id", "symbol", "start",
                   "end_exclusive", "length", "sha256", "note"], idx_rows)
    R24.write_csv(out_dir / "Stage225_Producer_Chain.csv",
                  ["chain_id", "role", "event_id", "handler_or_method", "module_scope", "behavior", "evidence_level"],
                  [dict(zip(["chain_id", "role", "event_id", "handler_or_method", "module_scope", "behavior", "evidence_level"], r))
                   for r in CHAIN_ROWS])

    core = load(CORE)
    rng = {m: (s, e) for m, s, e in module_ranges_for(core)}
    # invariants
    s67313, e67313 = rng[67313]
    m67313 = core[s67313:e67313]
    ims, ime = R24.find_method_slice(core, s67313, e67313, "InitEventSplitMap", None)
    init_body = core[ims:ime]
    m25143 = core[rng[25143][0]:rng[25143][1]]
    summary = {
        "schema": "stage225.machine_summary.v1",
        "stage": STAGE,
        "inputs": {
            "extracted_packages": 47,
            "core_js_sha256": R24.sha256_hex((extracted / CORE).read_bytes()),
            "core_wxapkg_sha256": R24.sha256_hex(R24.DEFAULT_CORE_WXAPKG.read_bytes()),
            "package_js_sha256": {R24.PKG_BY_MEMBER[m]: R24.sha256_hex((extracted / m).read_bytes())
                                  for m in (CORE, MODULEBASE)},
        },
        "restored": {
            "modules": sum(1 for r in idx_rows if r["category"] == "module"),
            "methods": sum(1 for r in idx_rows if r["category"] == "method"),
            "total_files": len(idx_rows),
            "total_bytes": sum(r["length"] for r in idx_rows),
        },
        "producer_chain": {
            "109076_network": "25143 OnRoomNotify case 5 -> OnGameStart -> Oe(t(67313)).c.Instance.OnGameSvrMsg(109076, GameEvent, undefined)",
            "109076_simulator": "97711 NotifyGameStart -> NotifySimpleRoomEvent(5) -> NotifyRoomEvent -> OnRoomNotify(0, bytes); imported by 21920 as t(97711)",
            "3713_network": "67313 OnGameSOMsg: Type 888 PurePB op.$case=3713 -> SOMsgType2EventID(3713)=3713 -> OnGameSvrMsg(3713, value, Eno)",
            "split_registration": "67313 AddSplitMsg(r,[n,r]) called by 7639 addSplitMsgs at SetLoadDefs; InitEventSplitMap only pre-registers 109089/109090 aliases",
            "dispatch": "SplitGameSvrMsgIfNeed(r) iterates m_eventSplitMap[r] -> OnGameSvrMsgInternal per id -> m_msgList -> DispatchMsg emit(evtID,msg,errNo), halted while IsPaused()",
        },
        "facts": {
            "25143_ongamestart_calls_GameSvrMsg_109076": m25143.count("OnGameSvrMsg(109076"),
            "67313_init_split_pairs": init_body.count("this.AddSplitMsg("),
            "67313_AddSplitMsg_total": m67313.count("AddSplitMsg("),
            "67313_SplitGameSvrMsgIfNeed_refs": m67313.count("SplitGameSvrMsgIfNeed"),
            "67313_pause_forever_loadgameres": "LoadGameRes" in m67313 and "PauseForever" in m67313,
            "97711_notify_simple_room_event": "NotifySimpleRoomEvent" in core[rng[97711][0]:rng[97711][1]],
            "25143_imports_67313": "Oe=t(67313)" in m25143,
        },
    }
    (out_dir / "Stage225_Machine_Summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    return summary, idx_rows


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--extracted", type=Path, default=DEFAULT_EXTRACTED)
    ap.add_argument("--kit", type=Path, default=DEFAULT_KIT)
    args = ap.parse_args()
    summary, idx = build(args.extracted, args.kit / "analysis" / "stage225", args.kit / "restored")
    print("restored:", summary["restored"])
    print("facts:", summary["facts"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
