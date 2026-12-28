#!/usr/bin/env python3
"""Stage223 read-only analysis library.

This module only reads existing Stage220/Stage221/Stage222 artifacts and the
extracted Stage223 package copy. It never touches the phone, wxapkg files or
Stage222 raw evidence.
"""
from __future__ import annotations

import bisect
import csv
import hashlib
import json
import re
from pathlib import Path

STAGE = 223

DEFAULT_P3_CAPTURE = (
    "D:/Qoder/qoder/2026-12-28/6772c4c8/scratch/stage222_kit/"
    "analysis/stage222/runtime_p3/DDZ_Stage222_P3_Real_Capture.json"
)
DEFAULT_STAGE221_CROSSWALK = (
    "D:/Qoder/qoder/2026-12-28/6772c4c8/scratch/stage222_kit/"
    "analysis/stage222/runtime_p3/stage221_crosswalk/"
    "DDZ_Stage221_PurePB_AsyncLoad_Gate_Crosswalk.csv"
)
DEFAULT_STAGE218_CSV = (
    "F:/下载/DDZ/运行/DDZ_Stage221_AsyncLoad_PurePB_Analyzer_Kit/"
    "inputs/DDZ_Stage218_PurePB_Network_Listener_Coverage_191.csv"
)
DEFAULT_EXTRACTED_DIR = (
    "D:/Qoder/qoder/2026-12-28/6772c4c8/scratch/stage223_p1/extracted"
)
DEFAULT_WXAPKG_DIR = (
    "D:/Qoder/qoder/2026-12-28/6772c4c8/scratch/phone482"
)
DEFAULT_STAGE222_VALIDATOR = (
    "D:/Qoder/qoder/2026-12-28/6772c4c8/scratch/stage222_kit/"
    "tools/stage222_capture_validator.py"
)

CORE_MEMBER = "_-1565087784_482/src/Unity/ModuleInGameBase/game.js"
NEWBIE_MEMBER = "_-1117166294_482/src/NewbieAndBackflow/game.js"
GLOBAL_BUS_MEMBER = "_468376753_482/game.js"
FRAMEWORK_MEMBER = "_-1246739020_482/src/Unity/Framework/game.js"
TARGET_WXAPKG = "_-1565087784_482.wxapkg"

EXPECTED_CORE_JS_SHA256 = (
    "1696afbb50b118690cdbcf81cb8d00575e5b13cccbb32f995e1826d058783758"
)
EXPECTED_WXAPKG_SHA256 = (
    "49ee32230a578ee155ecdd28cc48ed0304931c46dc224d8aa3675784bc9477b3"
)
EXPECTED_P3_SPLIT_MAP = {109076: 331048, 3713: 331049}
EXPECTED_P3_DEPENDENT = [109076, 3713]
EXPECTED_RESOURCE_COUNT = 34
EXPECTED_109076_LISTENER_COUNT = 16

FIELDS_3713 = [
    ("1", "SceneID", "int32", "wire tag 8"),
    ("2", "RoundID", "string", "wire tag 18"),
    ("3", "MyChair", "int32", "wire tag 24"),
    ("4", "Section", "int32", "wire tag 32"),
    ("5", "RemainGiveTime", "int32", "wire tag 40"),
    ("6", "ReadyRechargeFlag", "bool", "wire tag 48"),
    ("7", "LeftRechargeTimeout", "int32", "wire tag 56"),
    ("8", "TurnIdx", "int32", "wire tag 64"),
    ("9", "ReplayInfo", "repeated ReplayInfo", "wire tag 74; Trust/PlayStatus/RoundUin/AccountType/ClientType/HandCardNum/GiveCardNum/DiscardCardNum/LastTurnShuangSha/GiveCards"),
    ("10", "HandCard", "CardGroup", "wire tag 82; module 3546 {cards[],cardType,cardMaxLevel}"),
    ("12", "DiscardCards", "CardGroup", "wire tag 98; module 3546"),
    ("13", "RecordGiveCards", "repeated RecordGiveCards", "wire tag 106; Chair/Rank/ZoneCards:CardGroup[]"),
]

GAME_EVENT_FIELDS = [
    ("GameEventNum", "int32"),
    ("GameEvent", "repeated GameEvent {EventID:int32, PlayerID:int32, RoomID:int32, TableID:int32, SeatID:int32, OtherInfoNum:int32, OtherInfo:TLV[]}"),
]

# Static metadata for the 16 literal onEvent(109076, ...) listeners in module 144's package.
LISTENER_META = {
    (26476, "OnEventTSDKStartGame", 0): {
        "kind": "service",
        "name": "share-card controller (class l, adapter user)",
        "behavior": "if IsShareStart then RequestShareCard(5); does not read payload",
    },
    (75176, "OnEventResetLuckyGuardTimes", 0): {
        "kind": "service",
        "name": "LuckyGuard items controller (class f)",
        "behavior": "ResetLuckyGuardHasBoughtTimes(); does not read payload",
    },
    (6159, "OnEventTSDKStartGame", 0): {
        "kind": "service",
        "name": "in-game broadcast/game-start controller (class o)",
        "behavior": "TryTriggerBroadcast(); does not read payload",
    },
    (39617, "OnEventTSDKStartGame", 0): {
        "kind": "service",
        "name": "presence/session state controller (class D)",
        "behavior": "setStateAsBusy(); does not read payload",
    },
    (48755, "OnEventStartMatching", 0): {
        "kind": "controller",
        "name": "in-game root/UI controller (class Ye)",
        "behavior": "resetUI(); does not read payload",
    },
    (95795, "OnEventTSDKStartGame", 0): {
        "kind": "controller",
        "name": "in-game root UI controller (class Lt)",
        "behavior": "ViewChairAuto -> m_vcReadyImgs.ShowImg(_,false); does not read payload",
    },
    (33464, "OnEventStartMatching", 0): {
        "kind": "view",
        "name": "ViewCtrlCardLeftRoot",
        "behavior": "HideAll(); does not read payload",
    },
    (7767, "OnEventGameStart", 0): {
        "kind": "view",
        "name": "ViewCtrlPlayingTopMidBase",
        "behavior": "if IsCurPlayingStage() && SceneBaseInfoIsReady() then ShowTopMid(); does not read payload",
    },
    (22534, "OnEventStartMatching", 0): {
        "kind": "view",
        "name": "ViewCtrlCardContainer / ViewCtrlSelfHandCard",
        "behavior": "m_cardContainer.Clear(); does not read payload",
    },
    (96083, "OnEventStartMatching", 0): {
        "kind": "view",
        "name": "ViewCtrlSelfPreGiveCard",
        "behavior": "ClearPreGiveCardClick(); m_preGiveCardContainer.Clear(); does not read payload",
    },
    (24563, "OnEventTSDKStartGame", 0): {
        "kind": "view",
        "name": "ViewCtrlSocialTeamFriendInvite",
        "behavior": "Show(false); does not read payload",
    },
    (74518, "OnEventTSDKStartGame", 0): {
        "kind": "view",
        "name": "ViewCtrlSocialTeamPlayerInfoInGame",
        "behavior": "Show(false); does not read payload",
    },
    (11683, "OnEventTSDKStartGame", 0): {
        "kind": "view",
        "name": "ViewCtrlSocialTeamPopChangeSeatInGame",
        "behavior": "CancelTimerAndClose(); does not read payload",
    },
    (21920, "OnEventTSDKStartGame", 0): {
        "kind": "view",
        "name": "ViewCtrlGameStartAnim",
        "behavior": "m_objGameStart.SetActive(true); play Sound/Special/Special_match_game_start.ogg (unless Gxfc voice condition); PauseForTime(MjpGameStart, clip length); hide after clip; does not read payload",
    },
    (21920, "OnEventStartGame", 0): {
        "kind": "view",
        "name": "ViewCtrlInGameRuleTipsBtn",
        "behavior": "start(); does not read payload",
    },
    (21920, "OnEventTSDKStartGame", 1): {
        "kind": "view",
        "name": "ViewCtrlPlayerInfoPieceChairCtrl",
        "behavior": "RefreshPlayerInfo(); does not read payload",
    },
}


def sha256_file(path: str | Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def load_json(path: str | Path):
    with open(path, "r", encoding="utf-8-sig") as fh:
        return json.load(fh)


def load_csv(path: str | Path) -> list[dict]:
    with open(path, "r", encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))


def write_csv(path: str | Path, fieldnames: list[str], rows: list[dict]) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8-sig", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fieldnames, extrasaction="ignore")
        w.writeheader()
        for row in rows:
            w.writerow(row)


def module_ranges(js: str) -> list[tuple[int, int, int]]:
    matches = list(re.finditer(r"(?<![0-9])(\d+):function\(rn,be,t\)\{", js))
    ranges = []
    for i, m in enumerate(matches):
        end = matches[i + 1].start() if i + 1 < len(matches) else len(js)
        ranges.append((int(m.group(1)), m.start(), end))
    return ranges


def module_at(ranges: list[tuple[int, int, int]], starts: list[int], pos: int) -> int:
    idx = bisect.bisect_right(starts, pos) - 1
    return ranges[idx][0] if idx >= 0 else -1


def read_text(path: str | Path) -> str:
    return Path(path).read_text(encoding="utf-8", errors="ignore")


def scan_literal(js: str, needle: str) -> list[int]:
    pat = re.compile(r"(?<![0-9A-Za-z_])" + re.escape(str(needle)) + r"(?![0-9A-Za-z_])")
    return [m.start() for m in pat.finditer(js)]


def extract_109076_listeners(core_js: str) -> list[dict]:
    ranges = module_ranges(core_js)
    starts = [r[1] for r in ranges]
    counts: dict[tuple[int, str], int] = {}
    listeners = []
    pat = re.compile(r"this\.onEvent\(\s*109076\s*,\s*this\.(\w+)\s*\)")
    for m in pat.finditer(core_js):
        mid = module_at(ranges, starts, m.start())
        handler = m.group(1)
        key = (mid, handler)
        idx = counts.get(key, 0)
        counts[key] = idx + 1
        meta = LISTENER_META.get((mid, handler, idx), {})
        listeners.append({
            "module_id": mid,
            "handler": handler,
            "occurrence": idx,
            "offset": m.start(),
            "kind": meta.get("kind", "unknown"),
            "name": meta.get("name", "unclassified"),
            "behavior": meta.get("behavior", "handler body not classified"),
            "recognized": bool(meta),
        })
    return listeners


def extract_3713_static(core_js: str, newbie_js: str) -> dict:
    refs_core = scan_literal(core_js, 3713)
    refs_newbie = scan_literal(newbie_js, 3713)
    ranges = module_ranges(core_js)
    starts = [r[1] for r in ranges]
    core_modules = sorted({module_at(ranges, starts, p) for p in refs_core})
    global_emit = [
        {"offset": m.start(), "expr": m.group(0)}
        for m in re.finditer(r"g\.w\.U\(\s*3713\s*\)", newbie_js)
    ]
    on_3713 = len(re.findall(r"this\.onEvent\(\s*3713\s*,", core_js))
    dot_on_3713_newbie = len(re.findall(r"\.on\(\s*3713\s*,", newbie_js))
    # Whole extracted tree checks happen in analyze_packages; these are core/Newbie direct checks.
    return {
        "core_refs": refs_core,
        "core_ref_modules": core_modules,
        "newbie_refs": refs_newbie,
        "newbie_global_emits": global_emit,
        "core_onEvent_3713": on_3713,
        "newbie_dot_on_3713": dot_on_3713_newbie,
    }


def scan_all_packages(extracted_dir: str | Path) -> dict:
    base = Path(extracted_dir)
    result = {
        "js_files": 0,
        "total_js_bytes": 0,
        "refs": {k: [] for k in ("3713", "331047", "331048", "331049", "109076")},
        "listeners_3713": [],
        "on_3713_any_bus": [],
        "listeners_109076_on_event": [],
        "global_bus_events": {},
        "txhappy_packages": [],
        "set_load_defs_files": [],
        "add_split_msg_sites": [],
    }
    for p in sorted(base.rglob("*.js")):
        rel = p.relative_to(base).as_posix()
        js = read_text(p)
        result["js_files"] += 1
        result["total_js_bytes"] += len(js.encode("utf-8", errors="ignore"))
        for needle in result["refs"]:
            for pos in scan_literal(js, needle):
                line = js.count("\n", 0, pos) + 1
                result["refs"][needle].append({
                    "file": rel, "offset": pos, "line": line,
                    "context": js[max(0, pos - 90):pos + 110].replace("\n", " "),
                })
        for m in re.finditer(r"this\.onEvent\(\s*3713\s*,\s*this\.(\w+)\s*\)", js):
            result["listeners_3713"].append({"file": rel, "offset": m.start(), "handler": m.group(1)})
        for m in re.finditer(r"\.on\(\s*3713\s*,", js):
            result["on_3713_any_bus"].append({"file": rel, "offset": m.start()})
        for m in re.finditer(r"this\.onEvent\(\s*109076\s*,\s*this\.(\w+)\s*\)", js):
            result["listeners_109076_on_event"].append({"file": rel, "offset": m.start(), "handler": m.group(1)})
        if "GameGlobal.txHappy=GameGlobal.txHappy||{}" in js or "txHappy" in js:
            emits = [int(x) for x in re.findall(r"g\.w\.U\(\s*(\d+)\s*\)", js)]
            ons = [int(x) for x in re.findall(r"g\.w\.on\(\s*(\d+)\s*,", js)]
            if emits or ons:
                result["txhappy_packages"].append({
                    "file": rel, "emits": len(emits), "ons": len(ons),
                    "emit_ids": sorted(set(emits)) if rel == NEWBIE_MEMBER else [],
                    "on_ids_sample": sorted(set(ons))[:20],
                })
            if rel == NEWBIE_MEMBER:
                result["global_bus_events"] = {
                    "file": rel,
                    "emits": emits,
                    "emit_ids_unique": sorted(set(emits)),
                    "ons": ons,
                }
        if "SetLoadDefs" in js:
            result["set_load_defs_files"].append({"file": rel, "count": js.count("SetLoadDefs")})
        if "AddSplitMsg" in js:
            result["add_split_msg_sites"].append({"file": rel, "count": js.count("AddSplitMsg")})
    # de-dup repeated event IDs in Newbie emits for report
    return result


def analyze_capture(capture_path: str | Path) -> dict:
    data = load_json(capture_path)
    captures = data.get("captures") if isinstance(data, dict) else None
    if not captures:
        raise ValueError("capture file has no captures[]")
    cap = captures[0]
    split = cap["generated_split_map"]
    sources = [int(e["source_event_id"]) for e in split]
    generated = [int(e["generated_event_id"]) for e in split]
    by_source = {int(e["source_event_id"]): e for e in split}
    return {
        "raw": data,
        "capture": cap,
        "capture_id": cap.get("capture_id"),
        "captured_at": cap.get("captured_at"),
        "data_origin": cap.get("data_origin"),
        "capture_status": cap.get("capture_status"),
        "observer": cap.get("observer", {}),
        "process": cap.get("process", {}),
        "async_load_mode": cap.get("async_load_mode"),
        "event_id_begin": cap.get("event_id_begin"),
        "event_id_end": cap.get("event_id_end"),
        "dependent_on_events": cap.get("dependent_on_events_parameter"),
        "definition_count": cap.get("async_load_definition_count"),
        "split_map_count": cap.get("generated_split_map_count"),
        "split_map": split,
        "sources": sources,
        "generated": generated,
        "by_source": by_source,
        "definitions": cap.get("async_load_definitions", []),
        "resource_kinds": _count_kinds(cap.get("async_load_definitions", [])),
        "resource_count_per_event": {int(e["source_event_id"]): len(e["resources"]) for e in split},
        "generated_ids_match": {
            s: int(by_source[s]["generated_event_id"]) == EXPECTED_P3_SPLIT_MAP[s]
            for s in by_source
        },
        "resource_lists_equal": (
            len(split) == 2 and split[0]["resources"] == split[1]["resources"]
        ),
    }


def _count_kinds(defs: list[dict]) -> dict:
    out: dict[str, int] = {}
    for d in defs:
        k = d.get("kind", "unknown")
        out[k] = out.get(k, 0) + 1
    return out
