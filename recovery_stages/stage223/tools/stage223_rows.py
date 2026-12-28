#!/usr/bin/env python3
"""Stage223 row builders for CSV deliverables and Mermaid flow."""
from __future__ import annotations

from stage223_lib import (
    EXPECTED_P3_SPLIT_MAP,
    FIELDS_3713,
    GAME_EVENT_FIELDS,
    LISTENER_META,
)

TRACE_FIELDS = [
    "trace_id", "role", "event_id", "generated_event_id", "module_id",
    "package_member", "handler_or_method", "view_or_service", "payload_field_read",
    "behavior", "evidence_static", "evidence_runtime", "evidence_level",
    "source_offset", "notes",
]

RELATION_FIELDS = [
    "relation_id", "relation_type", "source_event_id", "source_kind", "source_producer",
    "target_id", "target_kind", "target_name", "dispatch_path", "gate_action",
    "evidence_static", "evidence_runtime", "evidence_level", "notes",
]

CROSSWALK_FIELDS = [
    "item_id", "source_stage", "topic", "static_evidence_A", "runtime_evidence_B",
    "corroboration_C", "speculation_or_gap_D", "stage223_conclusion", "artifact_ref",
]

UNRESOLVED_FIELDS = [
    "item_id", "priority", "category", "object", "static_status", "runtime_status",
    "evidence_level", "why_unresolved", "next_action", "source_ref",
]


def _s(v) -> str:
    if v is None:
        return ""
    if isinstance(v, bool):
        return "true" if v else "false"
    return str(v)


def build_3713_rows(ctx: dict) -> list[dict]:
    cap = ctx["capture"]
    split = cap["by_source"][3713]
    gen_id = split["generated_event_id"]
    core = ctx["core_member"]
    rows = []

    def add(role, handler, service, payload, behavior, es, er, level, offset, notes="", mid=""):
        rows.append({
            "trace_id": f"3713-{len(rows)+1:02d}",
            "role": role,
            "event_id": "3713",
            "generated_event_id": gen_id if role not in ("global_bus_emit",) else "",
            "module_id": mid,
            "package_member": ctx["newbie_member"] if role == "global_bus_emit" else core,
            "handler_or_method": handler,
            "view_or_service": service,
            "payload_field_read": payload,
            "behavior": behavior,
            "evidence_static": es,
            "evidence_runtime": er,
            "evidence_level": level,
            "source_offset": _s(offset),
            "notes": notes,
        })

    add(
        "network_producer", "GameSvrMsgDispatcher.OnGameSOMsg -> OnRawGameSOMsg",
        "game-server PurePB message dispatcher", "n/a (producer)",
        "PurePB outer op case 3713 -> SOMsgType2EventID(3713) identity -> OnGameSvrMsg(3713, msg, errNo); raw path also forwards via OnGameSOMsg",
        "module 67313 OnGameSOMsg/OnRawGameSOMsg/OnGameSvrMsg; module 31633 case 3713",
        "not directly observed in P3 (only dependency/split-map registration observed)",
        "A/D", ctx["offsets"]["OnGameSOMsg"],
        "network-path producer is static; no runtime 3713 dispatch log in Stage222 P3",
        "67313",
    )
    add(
        "schema_definition", "module 31633 case 3713 encode/decode/default",
        "PurePB schema (ModuleInGameBase)", "SceneID;RoundID;MyChair;Section;RemainGiveTime;ReadyRechargeFlag;LeftRechargeTimeout;TurnIdx;ReplayInfo;HandCard;DiscardCards;RecordGiveCards",
        "12 top-level fields; nested ReplayInfo and RecordGiveCards; CardGroup via module 3546; outer wrapper tag 106",
        "module 31633 offsets 3611432/3620980/3629396/3629504; Stage218 schema payload list matches 12 names",
        "no runtime payload captured",
        "A/B", ctx["offsets"]["schema_3713_encode"],
        "B only confirms event ID membership in T/split map; payload not observed",
        "31633",
    )
    add(
        "id_conversion", "GameSvrMsgDispatcher.SOMsgType2EventID",
        "PurePB message type -> event ID mapper", "n/a",
        "assert(1e4 > Number(n)); return n; 3713 maps to itself (identity, no table lookup)",
        "module 67313 offset 14410",
        "not directly observed",
        "A", ctx["offsets"]["SOMsgType2EventID"],
        "no alias/config table involved for 3713 on network path",
        "67313",
    )
    add(
        "static_listener_scan", "this.onEvent(3713, ...) across all 47 packages",
        "Framework ECenter listeners", "none",
        "0 literal Framework ECenter listeners for 3713; Stage221 crosswalk also marks static_network_listener_found=False",
        "Stage223 full-tree scan 85 extracted files / 49 JS; Stage221 crosswalk row 3713",
        "not observed",
        "A", "0",
        "literal scan only; dynamic/indirect listener still possible (see D rows)",
        "all",
    )
    add(
        "global_bus_emit", "NewbieAndBackflow CtrlNewbieAndBackflow.TTc -> g.w.U(3713)",
        "global legacy EventCenter GameGlobal.txHappy.w (NOT Framework ECenter)",
        "no payload",
        "on activity-offline guard, call g.w.U(3713) and return true; same numeric ID but different event bus",
        "NewbieAndBackflow package offset %d; g.w definition in _468376753_482/game.js offset %d" % (
            ctx["offsets"]["newbie_3713_emit"], ctx["offsets"]["global_bus_def"]),
        "not observed",
        "A/D", ctx["offsets"]["newbie_3713_emit"],
        "0 literal g.w.on(3713) listeners in all packages; intent inferred only as activity-offline UI signal (D)",
        "NewbieAndBackflow",
    )
    add(
        "generated_mapping", "AsyncLoadEventHook.addSplitMsgs -> n=++m_useEvtID",
        "module 7639 AsyncLoadEventHook", "n/a",
        "T contains 3713; m_useEvtID starts 331047; 109076 allocated 331048 first, 3713 allocated 331049 second; m_map.set(3713,{EvtID:331049,ResList:[34 defs]}); dispatcher.AddSplitMsg(3713,[331049,3713])",
        "module 7639 addSplitMsgs; module 144 SetLoadDefs; Stage221 analyzer semantics",
        "P3 real capture: generated_split_map has 3713->331049, resource_count=34; event_id_begin=331047/end=331067",
        "C", ctx["offsets"]["addSplitMsgs"],
        "mapping is dynamic, not stored as literal 331049 in JS (0 literal hits across packages)",
        "7639",
    )
    add(
        "dispatch_split", "GameSvrMsgDispatcher.SplitGameSvrMsgIfNeed(3713,msg,errNo)",
        "module 67313 dispatcher", "payload forwarded unchanged",
        "m_eventSplitMap.get(3713) returns [331049,3713]; calls OnGameSvrMsgInternal(331049,msg,errNo) and OnGameSvrMsgInternal(3713,msg,errNo)",
        "module 67313 SplitGameSvrMsgIfNeed / OnGameSvrMsgInternal / DispatchMsg",
        "split map registration observed in P3; actual split dispatch not observed",
        "A", ctx["offsets"]["SplitGameSvrMsgIfNeed"],
        "dispatch is queued and checks IsPaused(); PauseForever(LoadGameRes=144) can hold queue",
        "67313",
    )
    add(
        "generated_consumer", "AsyncLoadEventHook.bindDependencyEvent(entry, 3713)",
        "onEvent(331049, callback) -> AsyncLoadMgr", "none",
        "callback filters 34 defs with IsResLoadFinish(def)==false; if any unfinished -> PauseForever(LoadGameRes=144) + WaitForLoadComplete(def, cb); last completion -> Resume(144)",
        "module 7639 bindDependencyEvent; module 86939 AsyncLoadMgr; module 144 LoadGameRes=144",
        "callback/listener execution and pause/resume not observed in P3",
        "A/D", ctx["offsets"]["bindDependencyEvent"],
        "only resource gate consumer for 331049; no evidence it reads 3713 payload fields",
        "7639",
    )
    add(
        "direct_consumer", "Framework ECenter 3713 listeners",
        "business/UI listeners on Framework ECenter", "none",
        "none found statically; direct 3713 dispatch would reach no static Framework ECenter listener",
        "full-tree literal scan; Stage218 row 3713 network_eventbus_listener_count=0; Stage221 row",
        "not observed",
        "A/D", "0",
        "could be dynamically registered via variable; no evidence found (D)",
        "all",
    )
    add(
        "cleanup", "AsyncLoadEventHook.dispose -> RemoveSplitMsg(3713)",
        "module 7639 hook cleanup", "n/a",
        "dispose iterates m_map keys and calls dispatcher.RemoveSplitMsg(3713); removes dynamic split mapping",
        "module 7639 dispose",
        "not observed",
        "A", ctx["offsets"]["dispose"],
        "cleanup completeness verified statically only",
        "7639",
    )
    add(
        "semantics_assessment", "payload field semantics / business phase",
        "unconfirmed", "12 fields (scene/round/chair/section/timers/turn/replay/cards)",
        "payload shape is a round/table state snapshot style structure (scene, round, chair, section, timer, turn, replay and card groups); exact business trigger/name not confirmed",
        "module 31633 schema only",
        "no runtime payload or business listener observed",
        "D", ctx["offsets"]["schema_3713_encode"],
        "NOT confirmed as resource load / scene switch / init; record as schema-supported snapshot-style payload, semantic purpose unresolved",
        "31633",
    )
    add(
        "runtime_observation", "Stage222 P3 dependent_on_events_parameter / generated_split_map",
        "real device runtime capture", "n/a",
        "P3 SetLoadDefs call: async_load_mode=true, T=[109076,3713], event range 331047-331067, split map 3713->331049 with 34 resources",
        "Stage222 validator valid=1 real_runtime=1; Stage221 crosswalk hit",
        "P3 captured 2026-12-28T16:39:14.377+08:00 pid 18692; module_js_sha256 matches extracted JS",
        "B/C", ctx["capture"]["captured_at"],
        "proves registration/dependency only, not dispatch, listener execution, pause/resume or payload consumption",
        "Stage222",
    )
    return rows


def build_109076_rows(ctx: dict) -> list[dict]:
    cap = ctx["capture"]
    split = cap["by_source"][109076]
    gen_id = split["generated_event_id"]
    core = ctx["core_member"]
    rows = []

    def add(role, handler, service, payload, behavior, es, er, level, offset, notes="", mid=""):
        rows.append({
            "trace_id": f"109076-{len(rows)+1:02d}",
            "role": role,
            "event_id": "109076",
            "generated_event_id": gen_id if role not in ("payload_schema", "schema_membership") else "",
            "module_id": mid,
            "package_member": core,
            "handler_or_method": handler,
            "view_or_service": service,
            "payload_field_read": payload,
            "behavior": behavior,
            "evidence_static": es,
            "evidence_runtime": er,
            "evidence_level": level,
            "source_offset": _s(offset),
            "notes": notes,
        })

    add(
        "producer_network_tsdk", "TSDK OnRoomNotify -> OnGameStart",
        "TSDK room notify callback (module 25143)", "GameEvent (Be) for EventID=5",
        "OnRoomNotify decodes RoomNotify (Ge.Kfd), loops GameEventNum; case 5 -> OnGameStart(z, Be); if z==0 -> GameSvrMsgDispatcher.OnGameSvrMsg(109076, Be, undefined)",
        "module 25143 OnRoomNotify/OnGameStart; module 22036 GameEvent schema",
        "not directly observed; P3 only observed 109076 as dependency argument to SetLoadDefs",
        "A/D", ctx["offsets"]["OnRoomNotify"],
        "TSDK callback path supplies Be as payload; payload not read by any of 16 listeners",
        "25143",
    )
    add(
        "producer_local_simulator", "GameSvrSimulator.NotifyGameStart -> NotifySimpleRoomEvent(5)",
        "local room-event simulator / debug or single-player flow", "synthetic GameEvent EventID=5",
        "NotifySimpleRoomEvent(5) builds GameEvent{EventID:5,PlayerID:-1,RoomID,TableID,SeatID:-1}, pushes to RoomNotify, calls NotifyRoomEvent -> OnRoomNotify",
        "module 21920 simulator region offsets 555949/555997",
        "not observed",
        "A/D", ctx["offsets"]["NotifyGameStart"],
        "local simulator path confirms 109076 is NOT PurePB network-only; same internal event from local events",
        "21920",
    )
    add(
        "payload_schema", "module 22036 GameEvent schema",
        "local TSDK RoomNotify GameEvent payload", "EventID;PlayerID;RoomID;TableID;SeatID;OtherInfoNum;OtherInfo[]",
        "GameEventNum:int32; GameEvent:[{EventID:int32,PlayerID:int32,RoomID:int32,TableID:int32,SeatID:int32,OtherInfoNum:int32,OtherInfo:TLV[]}]; EventID=5 selected",
        "module 22036 schema offsets ~12749/13765/14699; module 25143 decode",
        "no runtime 109076 payload captured",
        "A/D", ctx["offsets"]["schema_GameEvent"],
        "payload passed to OnGameSvrMsg/ECenter unchanged; no listener reads any field",
        "22036",
    )
    add(
        "schema_membership", "191 PurePB schema membership check",
        "Stage221 crosswalk / Stage218 CSV", "none",
        "109076 is absent from the 191 PurePB schema list; not in Stage218 crosswalk; no independent protocol schema found",
        "Stage221 Machine Summary dependency_event_ids_not_in_purepb_schema=[109076]; Stage218 rows 191 lack 109076",
        "P3 dependent_on_events_parameter includes 109076 and split map has 109076->331048",
        "C", "0",
        "classify as local internal/TKDK event (EventID=5) not PurePB network protocol message, while original RoomNotify itself arrives via TSDK callback",
        "Stage221",
    )
    add(
        "generated_mapping", "AsyncLoadEventHook.addSplitMsgs -> n=++m_useEvtID",
        "module 7639 AsyncLoadEventHook", "n/a",
        "T=[109076,3713]; m_useEvtID=331047; first allocation for 109076 -> 331048; AddSplitMsg(109076,[331048,109076])",
        "module 7639 addSplitMsgs; module 144 SetLoadDefs",
        "P3 real capture: 109076->331048, resource_count=34",
        "C", ctx["offsets"]["addSplitMsgs"],
        "mapping dynamic; 0 literal 331048 in JS",
        "7639",
    )
    add(
        "generated_gate_consumer", "AsyncLoadEventHook.bindDependencyEvent(entry,109076)",
        "onEvent(331048, callback) -> AsyncLoadMgr", "none",
        "callback checks 34 defs IsResLoadFinish; unfinished -> PauseForever(LoadGameRes=144)+WaitForLoadComplete; last done -> Resume(144)",
        "module 7639 bindDependencyEvent; module 86939",
        "registration observed in P3; callback/gate execution not observed",
        "A/D", ctx["offsets"]["bindDependencyEvent"],
        "same 34 resource definitions as 3713; gate does not read payload",
        "7639",
    )
    for i, l in enumerate(ctx["listeners"]):
        add(
            "direct_listener_%02d" % (i + 1), l["handler"],
            f"{l['kind']}: {l['name']}", "none",
            l["behavior"],
            "this.onEvent(109076,this.%s) at offset %d (module %s)" % (
                l["handler"], l["offset"], l["module_id"]),
            "not observed",
            "A", l["offset"],
            "all 16 handlers ignore the payload argument (or take no argument)",
            str(l["module_id"]),
        )
    add(
        "payload_consumption_summary", "16 listener handler signatures/bodies",
        "all direct 109076 listeners", "none of 7 GameEvent fields read",
        "None of the 16 listeners reads EventID/PlayerID/RoomID/TableID/SeatID/OtherInfoNum/OtherInfo; payload is only carried through dispatcher/ECenter as opaque message",
        "handler bodies at modules " + ",".join(str(m) for m in sorted({l["module_id"] for l in ctx["listeners"]})),
        "not observed",
        "A/D", "0",
        "payload structure recovered statically; runtime payload not captured; field consumption absent in static listeners",
        "all",
    )
    add(
        "runtime_observation", "Stage222 P3 dependency/split map",
        "real device runtime capture", "n/a",
        "P3 sees 109076 in dependent_on_events_parameter and generated_split_map 109076->331048 (34 resources)",
        "P3 validator valid=1 real_runtime=1; Stage221 crosswalk dependency ids not in PurePB",
        "2026-12-28T16:39:14.377+08:00; PID 18692; module_sha256 match",
        "B/C", ctx["capture"]["captured_at"],
        "proves dynamic gate mapping only; OnGameStart/OnRoomNotify EventID=5 trigger not observed in P3 log",
        "Stage222",
    )
    add(
        "classification", "event category",
        "local internal TSDK/room event with dynamic async-load gate", "GameEvent payload",
        "network-origin RoomNotify decoded by TSDK -> local internal dispatch 109076; also generated locally by simulator; not a PurePB schema event; 16 static internal listeners + 1 generated gate",
        "module 25143/22036/67313; Stage218/221 absence",
        "P3 split map observed",
        "C/A", "0",
        "Do not conflate with PurePB network event: source is TSDK RoomNotify EventID=5, dispatch uses same GameSvrMsgDispatcher/ECenter bus",
        "Stage223",
    )
    return rows


def build_relations_rows(ctx: dict) -> list[dict]:
    cap = ctx["capture"]
    rows = []
    listeners = ctx["listeners"]

    def add(rtype, sid, skind, sprod, tid, tkind, tname, dispatch, gate, es, er, level, notes):
        rows.append({
            "relation_id": f"REL-{len(rows)+1:03d}",
            "relation_type": rtype,
            "source_event_id": _s(sid),
            "source_kind": skind,
            "source_producer": sprod,
            "target_id": _s(tid),
            "target_kind": tkind,
            "target_name": tname,
            "dispatch_path": dispatch,
            "gate_action": gate,
            "evidence_static": es,
            "evidence_runtime": er,
            "evidence_level": level,
            "notes": notes,
        })

    gate = "PauseForever(LoadGameRes=144) on unfinished defs; WaitForLoadComplete per def; Resume(144) when all complete"
    for src in (109076, 3713):
        sp = cap["by_source"][src]
        gid = sp["generated_event_id"]
        if src == 109076:
            skind = "local internal TSDK/room event (EventID=5)"
            sprod = "TSDK OnRoomNotify case 5 -> OnGameStart (module 25143) / local simulator NotifySimpleRoomEvent(5)"
            dispatch = "OnGameSvrMsg(109076) -> SplitGameSvrMsgIfNeed -> OnGameSvrMsgInternal(331048) & OnGameSvrMsgInternal(109076) -> DispatchMsg -> ECenter.emit"
            es = "module 25143/22036/67313/7639/144"
        else:
            skind = "PurePB network game-server event (outer case 3713)"
            sprod = "GameSvrMsgDispatcher.OnGameSOMsg / OnRawGameSOMsg -> OnGameSvrMsg(3713)"
            dispatch = "OnGameSvrMsg(3713) -> SplitGameSvrMsgIfNeed -> OnGameSvrMsgInternal(331049) & OnGameSvrMsgInternal(3713) -> DispatchMsg -> ECenter.emit"
            es = "module 31633/67313/7639/144"
        add(
            "event_to_generated_event", src, skind, sprod, gid, "generated internal event",
            f"{src}->{gid} async-load gate", dispatch, gate,
            es + "; AsyncLoadEventHook.addSplitMsgs + SetLoadDefs T",
            f"P3 split_map source={src} generated={gid} resources={len(sp['resources'])}",
            "C/B",
            "mapping dynamic in range 331047-331067; payload forwarded unchanged; gate registration only",
        )
        add(
            "generated_event_gate", gid, "generated internal event", "AsyncLoadEventHook.addSplitMsgs",
            "LoadGameRes=144", "pause reason", f"AsyncLoad gate for {src}",
            f"ECenter.emit({gid}) -> bindDependencyEvent callback -> AsyncLoadMgr",
            gate,
            "module 7639 bindDependencyEvent/IsResLoadFinish/WaitForLoadComplete; module 67313 PauseForever/Resume",
            "not executed/observed in P3; only mapping + resource list observed",
            "A/D",
            "34 defs all have dependent_on_events=[109076,3713]; no payload field read",
        )
        for r in sp["resources"]:
            ridx = r.get("index", "")
            name = r.get("description") or r.get("path") or r.get("task_name") or r.get("name") or ""
            add(
                "generated_event_to_resource", gid, "generated internal event",
                "AsyncLoadEventHook.addSplitMsgs",
                f"RES:{ridx:02d}" if isinstance(ridx, int) else ridx,
                r.get("kind", "resource"), name,
                f"m_map.get({src}).ResList -> IsResLoadFinish/WaitForLoadComplete",
                gate,
                "P3 generated_split_map resources[] (real runtime) + module 7639 static gate",
                "P3 real capture resource_count=%d" % len(sp["resources"]),
                "B/C",
                "same order/list for both events: %s" % ("yes" if cap["resource_lists_equal"] else "no"),
            )
    for l in listeners:
        add(
            "event_to_listener", 109076, "local internal TSDK/room event", "TSDK OnRoomNotify / simulator",
            f"handler:{l['handler']}", l["kind"], f"{l['name']} :: {l['handler']}",
            "ECenter.emit(109076,msg,errNo) -> EventListener.onEvent(109076,...)",
            "none (direct listener; no gate action)",
            "this.onEvent(109076,this.%s) module %s offset %s" % (l["handler"], l["module_id"], l["offset"]),
            "not observed",
            "A",
            "payload ignored; " + l["behavior"],
        )
    add(
        "event_to_listener", 3713, "PurePB network event", "GameSvrMsgDispatcher",
        "none", "listener", "(no static Framework ECenter listener)",
        "ECenter.emit(3713) -> 0 literal listeners",
        "none",
        "full-tree scan; Stage218 row 3713 listener count=0",
        "not observed",
        "A/D",
        "direct dispatch path has no static business consumer",
    )
    add(
        "event_to_listener", 3713, "global legacy EventCenter emit (different bus)", "NewbieAndBackflow CtrlNewbieAndBackflow.TTc",
        "none", "listener", "(no literal g.w.on(3713) listener)",
        "GameGlobal.txHappy.w.U(3713) -> 0 literal .on(3713) listeners",
        "none",
        "Newbie package offset %s; full-tree scan" % ctx["offsets"]["newbie_3713_emit"],
        "not observed",
        "A/D",
        "same numeric 3713 but NOT Framework ECenter; do not merge with PurePB event",
    )
    return rows


def build_crosswalk_rows(ctx: dict) -> list[dict]:
    cap = ctx["capture"]
    scan = ctx["scan"]
    c3713 = ctx["crosswalk_by_id"]["3713"]
    n3713 = ctx["stage218_by_id"]["3713"]
    rows = []
    def add(stage, topic, a, b, c, d, conclusion, ref):
        rows.append({
            "item_id": f"CW-{len(rows)+1:02d}",
            "source_stage": stage,
            "topic": topic,
            "static_evidence_A": a,
            "runtime_evidence_B": b,
            "corroboration_C": c,
            "speculation_or_gap_D": d,
            "stage223_conclusion": conclusion,
            "artifact_ref": ref,
        })
    add("Stage211", "ModelCard state write / event flow",
        "No Stage211 artifact in current Stage223 workspace/kit; no direct link found to 3713/109076 in extracted modules",
        "none", "none",
        "Stage211 evidence not revalidated; possible ModelCard state interactions unresolved (D)",
        "No direct linkage established; keep as unresolved dependency to Stage211 artifact",
        "Stage211 artifact absent")
    add("Stage212", "GameSvrMsgDispatcher split/dispatch",
        "module 67313: OnGameSvrMsg -> SplitGameSvrMsgIfNeed -> OnGameSvrMsgInternal -> DispatchMsg -> ECenter.emit; queue respects IsPaused; AddSplitMsg/RemoveSplitMsg dynamic",
        "P3 split map registration (109076->331048, 3713->331049) proves AddSplitMsg executed",
        "Static split map logic + P3 generated IDs/range 331047-331067 match exactly",
        "Actual dispatch of 3713/109076 and pause/resume execution not observed in runtime",
        "Dispatcher mechanism confirmed; runtime dispatch still only static",
        "module 67313; P3 capture")
    add("Stage213", "PurePB event schema",
        "Stage218 CSV: 191 PurePB events, 3713 schema module 31633 12 fields; 109076 absent; Stage223 verifies 12 field names/types",
        "P3 capture dependent list [109076,3713]; 3713 in 191 schema; 109076 not",
        "3713 schema + Stage221 crosswalk + P3 T membership consistent",
        "No proto name/business semantic label; 109076 has no PurePB schema; payload never observed live",
        "3713 is PurePB-schema event; 109076 is local TSDK/room event",
        "Stage218 CSV; module 31633; Stage221")
    add("Stage214", "event subscription evidence",
        "Stage223 full-tree scan: 16 literal onEvent(109076) listeners; 0 literal onEvent(3713) listeners; 0 g.w.on(3713)",
        "P3 shows generated gate registration for both events; listener execution not observed",
        "16 listeners enumerated in ModuleInGameBase package (14 modules); generated gate listener static + P3 mapping",
        "Runtime subscriptions/indirect variable listeners not observed; 16 handlers ignore payload",
        "109076 has rich static listener set; 3713 has only generated gate consumer",
        "Stage214 artifacts not locally present; Stage223 scan")
    add("Stage215-216", "Legacy Value field decoding",
        "No Stage215/216 artifacts in current workspace; no linkage found in Stage223 scan",
        "none", "none",
        "Field decoding for 3713/109076 not validated; 3713 fields decoded from schema only; 109076 GameEvent fields from schema only (D)",
        "Not linked; retain as unresolved until artifacts supplied",
        "Stage215/216 artifacts absent")
    add("Stage217", "Business consumers",
        "16 direct 109076 listeners mapped by module/view/handler; 3713 0 static business listeners; 3507/4212/3501 direct network handlers consume 0/some fields",
        "none",
        "109076 listener inventory consistent with module 25143 producer and split map",
        "No Stage217 artifact locally; exact business state consumers for 3713 12 fields unresolved; 16 listeners ignore payload",
        "109076 consumer list recovered statically; 3713 business consumer absent",
        "Stage223 trace CSVs; Stage217 artifact absent")
    add("Stage218", "Network message -> listener coverage",
        "191 rows: 7 direct network listeners, 184 no literal listener; Stage223 corrects undercount of Newbie g.w.U emits (3701/3706/3709/3712/3713/3717/3723; Stage218 reported 0 g_w hits for these)",
        "P3 crosswalk hits 3713 event ID in schema/T; no runtime listener execution",
        "Stage221 crosswalk counts 7 direct / 183 no listener-or-gate / 1 gate-only match Stage218+Stage223",
        "Indirect forwarding / indirect listeners still unproven; Stage218 g_w undercount shows static coverage gaps",
        "Coverage baseline updated with Newbie global-bus correction; 183 events remain open",
        "Stage218 CSV; Stage221 crosswalk; Stage223 scan")
    add("Stage219", "WaitManager waiting events",
        "WaitManager module 55886 (ModuleBase) handles config download waitForCfgsReload and waitForEventsEmit; AsyncLoad gate uses GameSvrMsgDispatcher.PauseForever(LoadGameRes=144), not WaitManager.waitForEventsEmit",
        "none",
        "Static code shows two separate wait mechanisms; no direct WaitManager coverage relation found for 3713/109076 gate",
        "Stage219 artifacts absent locally; WaitManager coverage list and non-covered events cannot be enumerated (D)",
        "Record separation: AsyncLoad gate != WaitManager; Stage219 list still needed",
        "module 55886 offset 749545; Stage219 artifact absent")
    add("Stage220", "AsyncLoadEventHook static design",
        "module 144 SetLoadDefs; module 7639 AsyncLoadEventHook addSplitMsgs/bindDependencyEvent/dispose; module 86939 AsyncLoadMgr; module 67313 AddSplitMsg/PauseForever",
        "P3 real SetLoadDefs capture: async mode true, range 331047-331067, 34 defs, 2 split maps",
        "Static generated-ID formula (pre-increment from m_evtBegin) reproduces 331048/331049 exactly; 34 definitions match split map resource lists",
        "SetLoadDefs static caller not located (1 definition, 0 call sites); gate execution/pause/resume not observed",
        "Hook mechanism fully corroborated; caller and runtime gate execution remain open",
        "modules 144/7639/86939/67313; P3 capture")
    add("Stage221", "PurePB listener coverage 191",
        "191 rows: 7 direct listeners, 1 gate-only (3713), 183 no listener-or-gate; actual generated ID range valid",
        "P3 real capture re-run crosswalk: valid=1; 3713->331049; 109076 outside schema",
        "P3 real runtime output = Stage221 crosswalk 3713 row exactly; 109076 classified outside 191",
        "Coverage beyond 3713/109076 not runtime validated; 183 events remain speculative/static",
        "Stage221 baseline preserved and extended; 3713 gate-only interpretation confirmed",
        "Stage221 crosswalk; Stage221 Machine Summary")
    add("Stage222", "real runtime capture",
        "observer.technique_verified=true; capture data_origin=wechat_runtime; module_js_sha256 matches extracted JS hash; validator valid=1 invalid=0 stage221_compatible=1 real_runtime=1",
        "captures=1: SetLoadDefs call at 2026-12-28T16:39:14.377+08:00, pid 18692, mode true, dependent [109076,3713], 34 defs (prefab 23/view 10/task 1), 2 split maps",
        "P3 event IDs/resources exactly align with module 7639 static logic",
        "P3 proves registration only; no runtime event dispatch, listener invocation, payload, pause/resume, or scene transition observed",
        "Single real capture is baseline; do not equate with complete runtime recovery",
        "P3 capture; validator; Stage222 report")
    add("Stage223", "3713 dynamic semantic trace",
        "Network producer module 67313; schema 31633; Newbie separate global-bus emit; 0 static Framework listener; generated 331049 -> 34 resources gate",
        "P3 dependent/split map registration only; no dispatch/gate execution",
        "3713->331049 static formula = P3 real split map; resource count 34 matches",
        "Exact business meaning of 3713 payload and caller of SetLoadDefs unresolved; global-bus 3713 intent inferred only as activity-offline UI (D)",
        "3713 classified as PurePB schema event with async-gate-only consumer; separate Newbie bus collision documented",
        "3713 trace CSV")
    add("Stage223", "109076 dynamic semantic trace",
        "TSDK OnRoomNotify EventID=5 -> OnGameStart -> OnGameSvrMsg(109076); local simulator NotifySimpleRoomEvent(5); GameEvent payload; not in 191 PurePB; 16 listeners ignore payload; generated 331048 -> 34 resources",
        "P3 dependent/split map registration only; no OnGameStart trigger observed",
        "109076->331048 static formula = P3 real split map; 16 listeners static count matches scan",
        "Payload runtime content and exact business state transition unresolved; whether local/network distinction affects consumers unproven",
        "109076 classified as local internal TSDK/room event with gate + 16 static listeners; not PurePB protocol",
        "109076 trace CSV")
    return rows


def build_unresolved_rows(ctx: dict) -> list[dict]:
    rows = []
    def add(priority, category, obj, static_status, runtime_status, level, why, next_action, ref):
        rows.append({
            "item_id": f"UNR-{len(rows)+1:03d}",
            "priority": priority,
            "category": category,
            "object": obj,
            "static_status": static_status,
            "runtime_status": runtime_status,
            "evidence_level": level,
            "why_unresolved": why,
            "next_action": next_action,
            "source_ref": ref,
        })
    newbie_emits = set(ctx["scan"].get("global_bus_events", {}).get("emit_ids_unique", []))
    for r in ctx["stage218_rows"]:
        eid = r["event_id"]
        if eid == "3713" or r["static_network_listener_found"] == "True":
            continue
        ec = int(r.get("local_ECenter_listener_count_same_numeric_id") or 0)
        gw = int(r.get("local_g_w_emit_hits_same_numeric_id") or 0)
        newbie_hit = int(eid) in newbie_emits
        if ec > 0 or gw > 0 or newbie_hit:
            pr = "high"
            note = []
            if ec > 0:
                note.append(f"local_ECenter_listeners={ec}")
            if gw > 0 or newbie_hit:
                note.append("local_g_w_bus_evidence")
            if newbie_hit:
                note.append("Stage223_newbie_emit_correction")
            static_status = "no literal network listener; other-bus/local-bus evidence exists (" + ",".join(note) + ")"
        else:
            pr = "low"
            static_status = "no literal network listener; no local-bus hit in Stage218/Stage223"
        add(
            pr, "purepb_event_without_static_listener_or_gate", eid,
            static_status,
            "no Stage222 P3 runtime evidence; not in P3 dependent list/split map",
            "D",
            "No literal network listener and no async load gate in P3; schema " + r.get("schema_module_id", "") + ", fields=" + r.get("schema_payload_fields", ""),
            "Prioritize runtime capture or static call-graph expansion for high-priority local-bus hits; otherwise keep as coverage baseline",
            "Stage221 crosswalk; Stage218 row; Stage223 scan",
        )
    add("high", "event_3713_semantics", "3713 business meaning / call flow",
        "Payload schema 12 fields; network producer module 67313; 0 Framework listeners; generated 331049 gate; separate Newbie g.w.U(3713) bus",
        "P3 observes only dependency list and split map registration",
        "D",
        "No payload runtime sample, no business listener, no scene/phase log tied to 3713; exact semantics unconfirmed",
        "Capture actual 3713 dispatch + payload + gate pause/resume/log evidence in a future authorized runtime stage",
        "Stage223 3713 trace")
    add("high", "event_3713_caller", "SetLoadDefs caller / trigger phase",
        "SetLoadDefs has 1 definition and 0 static call sites across 47 packages; P3 observes call once entering DouXian room",
        "P3 timing: after launcher.require(ModuleInGameBase), entering DouXian novice room; caller stack not captured",
        "D",
        "Caller not located statically; runtime wrapper captured arguments but not full stack",
        "Add stack/caller observation in future runtime capture (no phone change now)",
        "Stage222 report; P3 capture")
    add("high", "event_109076_trigger", "109076 runtime trigger and payload",
        "TSDK OnRoomNotify EventID=5 -> OnGameStart; simulator NotifySimpleRoomEvent(5); GameEvent schema; 16 listeners ignore payload",
        "P3 does not log OnGameStart/109076 dispatch; only dependency/split map",
        "D",
        "Payload fields recovered statically but never captured at runtime; listener payload non-use means why payload passed is unclear",
        "Capture OnGameStart/OnRoomNotify EventID=5 runtime payload and confirm dispatch path",
        "Stage223 109076 trace")
    add("medium", "async_load_gate_execution", "PauseForever(144)/WaitForLoadComplete/Resume(144) runtime behavior",
        "Module 7639 callback logic; module 86939 AsyncLoadMgr; 34 defs",
        "P3 does not observe callback execution, pause reason 144 active state, per-resource completion or resume",
        "D",
        "Static logic clear but runtime gate behavior unverified",
        "Run runtime capture with message dispatch/gate events in future stage",
        "module 7639; module 86939; P3")
    add("medium", "async_load_resource_defs", "34 resource definitions semantics (23 prefab, 10 view, 1 task)",
        "P3 real capture lists 34 definitions; all dependent on [109076,3713]; task CardWidgetResLoadTasks semantics not statically located in Stage223 scan",
        "P3 captured definitions and split map only; no load completion states",
        "B/D",
        "Definition names/paths known; per-resource load state, completion order and task internals unknown",
        "Map CardWidgetResLoadTasks implementation and capture IsResLoadFinish states at runtime",
        "P3 capture; 7639")
    add("medium", "async_load_unused_ids", "Generated ID range 331047-331067 capacity 21, used 2 (331048/331049)",
        "m_useEvtID incremental; m_evtEnd=331067; only 2 dependent events in P3 call",
        "P3 capture only one SetLoadDefs call with 2 events",
        "B/A",
        "Other calls/scenes may use remaining IDs or different T lists; not captured",
        "Capture SetLoadDefs across other scenes/modes in future authorized runtime stage",
        "P3 capture; module 7639")
    add("medium", "stage218_indirect_forward", "3507 SectionID unread (OnEventNotifySectionStart only logs), 4212 fields unread, 3501 HandScoreCards unread",
        "module 31633 handlers; 3507 handler only LogProtocol; 4212 handler ignores payload; 3501 reads HandCards/SyncType only",
        "no runtime evidence",
        "A/D",
        "Direct listener exists but final consumer missing/unread field",
        "Trace downstream UI/logic consumers for these fields in next static pass",
        "Stage218 CSV; module 31633")
    add("medium", "stage218_newbie_global_bus_correction", "Stage218 g_w emit undercount for Newbie package events 3701/3706/3709/3712/3713/3717/3723",
        "Stage223 scan finds 8 unique g.w.U IDs in Newbie package incl. 3713; 0 literal matching g.w.on listeners",
        "no runtime evidence",
        "A/D",
        "Stage218 row reported local_g_w_emit_hits_same_numeric_id=0 for these; Stage223 full-tree scan corrects that; listener intent remains unknown",
        "Re-run Stage218-style local-bus coverage with corrected scanner when Stage218 artifacts are supplied",
        "Newbie package; Stage223 scan")
    add("low", "stage217_artifact_absence", "Stage217 fields without consumer / Stage211 / Stage215-216 artifacts",
        "Stage223 workspace lacks Stage211/215-216/217/219 artifacts; only Stage218 CSV + Stage221/222 kit present",
        "none",
        "D",
        "Cannot cross-check Stage217 remaining fields or Stage219 WaitManager coverage list",
        "Supply or restore prior-stage artifacts then run crosswalk update",
        "workspace inventory")
    add("low", "wait_manager_separation", "Stage219 WaitManager non-covered events",
        "WaitManager module 55886 in ModuleBase has waitForCfgsReload/waitForEventsEmit; AsyncLoad uses dispatcher PauseForever(144) instead",
        "no runtime evidence",
        "A/D",
        "Stage219 coverage list absent; cannot enumerate non-covered events; static separation established",
        "When Stage219 list available, diff WaitManager waitForEventsEmit coverage against 183 open events",
        "module 55886 offset 749545")
    return rows


def build_flow_mermaid(ctx: dict) -> str:
    cap = ctx["capture"]
    return f'''flowchart TD
    subgraph NET["网络事件 PurePB (Game Server)"]
        N1["Server PurePB msg outer case 3713"] --> N2["GameSvrMsgDispatcher.OnGameSOMsg / OnRawGameSOMsg"]
        N2 --> N3["SOMsgType2EventID(3713) = 3713 (identity)"]
        N3 --> N4["OnGameSvrMsg(3713, msg, errNo)"]
    end

    subgraph TSDK["本地 TSDK/房间事件 (非 PurePB Schema)"]
        T1["TSDK OnRoomNotify RoomNotify"] --> T2["decode GameEvent[]; EventID=5"]
        T2 --> T3["OnGameStart(result==0, GameEvent)"]
        T3 --> T4["OnGameSvrMsg(109076, GameEvent, undefined)"]
        S1["Local Simulator NotifySimpleRoomEvent(5)"] --> T1
    end

    subgraph DISP["GameSvrMsgDispatcher (module 67313) 共享事件总线"]
        D1["SplitGameSvrMsgIfNeed(source)"] --> D2["OnGameSvrMsgInternal(generated) + OnGameSvrMsgInternal(source)"]
        D2 --> D3["DispatchMsg: IsPaused? queue"]
        D3 --> D4["Framework ECenter.emit(evtID, msg, errNo) module 19102"]
    end

    N4 --> D1
    T4 --> D1

    subgraph ASYNC["AsyncLoadEventHook (module 7639)"]
        H1["SetLoadDefs(d,c,g,S,T): async mode, T=[109076,3713]"] --> H2["addSplitMsgs: m_useEvtID++"]
        H2 --> H3["109076 -> 331048 (34 res)"]
        H2 --> H4["3713 -> 331049 (34 res)"]
        H3 --> H5["AddSplitMsg(109076,[331048,109076])"]
        H4 --> H6["AddSplitMsg(3713,[331049,3713])"]
        H5 --> D0["m_eventSplitMap (dynamic)"]
        H6 --> D0
        D0 --> D1
        H7["bindDependencyEvent onEvent(331048/331049)"] --> H8["IsResLoadFinish(def) false?"]
        H8 -->|"yes"| H9["PauseForever(LoadGameRes=144)"]
        H9 --> H10["WaitForLoadComplete(def) per def"]
        H10 -->|"all done"| H11["Resume(144)"]
        H8 -->|"no"| H12["return (no pause)"]
    end

    subgraph GATE["异步加载门控事件 (generated internal)"]
        G1["331048: 109076 gate event"]
        G2["331049: 3713 gate event"]
        G1 --> H7
        G2 --> H7
    end
    H3 -.-> G1
    H4 -.-> G2
    D4 -->|"emit 331048"| G1
    D4 -->|"emit 331049"| G2

    subgraph CONSUMERS["消费者"]
        C0["Framework ECenter 3713: 0 static literal listeners"]
        C1["109076: 16 static listeners (14 modules, payload ignored)"]
        C2["UI/controllers e.g. ViewCtrlGameStartAnim / resetUI / Clear containers / group view hide"]
        C1 --> C2
    end
    D4 -->|"emit 3713"| C0
    D4 -->|"emit 109076"| C1

    subgraph NEWBIE["独立遗留全局总线 GameGlobal.txHappy.w (非 Framework ECenter)"]
        B1["NewbieAndBackflow CtrlNewbieAndBackflow.TTc"] --> B2["g.w.U(3713)"]
        B2 --> B3["txHappy.w listeners: 0 literal .on(3713)"]
    end

    subgraph WAITMGR["WaitManager (module 55886, ModuleBase)"]
        W1["waitForCfgsReload / waitForEventsEmit"] --> W2["config download wait; NOT AsyncLoad gate"]
    end

    LEGEND["类别图例: 网络PurePB | 本地TSDK/房间 | 本地UI/业务监听 | 异步加载门控 | 内部生成事件 | 定时器/任务调度(本阶段未见独立事件)"]
'''
