#!/usr/bin/env python3
"""Stage223 analyzer: build dynamic event trace deliverables (read-only).

Usage:
  python tools/analyze_stage223.py --out analysis/stage223
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

from stage223_lib import (
    CORE_MEMBER,
    DEFAULT_EXTRACTED_DIR,
    DEFAULT_P3_CAPTURE,
    DEFAULT_STAGE218_CSV,
    DEFAULT_STAGE221_CROSSWALK,
    DEFAULT_STAGE222_VALIDATOR,
    DEFAULT_WXAPKG_DIR,
    EXPECTED_CORE_JS_SHA256,
    EXPECTED_P3_SPLIT_MAP,
    EXPECTED_WXAPKG_SHA256,
    GLOBAL_BUS_MEMBER,
    NEWBIE_MEMBER,
    TARGET_WXAPKG,
    analyze_capture,
    extract_109076_listeners,
    extract_3713_static,
    load_csv,
    load_json,
    read_text,
    scan_all_packages,
    sha256_file,
    write_csv,
)
from stage223_rows import (
    CROSSWALK_FIELDS,
    RELATION_FIELDS,
    TRACE_FIELDS,
    UNRESOLVED_FIELDS,
    build_109076_rows,
    build_3713_rows,
    build_crosswalk_rows,
    build_flow_mermaid,
    build_relations_rows,
    build_unresolved_rows,
)


def find_offset(text: str, needle: str, start: int = 0) -> int:
    pos = text.find(needle, start)
    return pos if pos >= 0 else -1


def build_context(args) -> dict:
    extracted = Path(args.extracted_dir)
    core_path = extracted / CORE_MEMBER
    newbie_path = extracted / NEWBIE_MEMBER
    bus_path = extracted / GLOBAL_BUS_MEMBER
    core_js = read_text(core_path)
    newbie_js = read_text(newbie_path)
    bus_js = read_text(bus_path)

    capture = analyze_capture(args.p3_capture)
    scan = scan_all_packages(extracted)
    listeners = extract_109076_listeners(core_js)
    static_3713 = extract_3713_static(core_js, newbie_js)
    crosswalk_rows = load_csv(args.stage221_crosswalk)
    stage218_rows = load_csv(args.stage218_csv)
    crosswalk_by_id = {r["event_id"]: r for r in crosswalk_rows}
    stage218_by_id = {r["event_id"]: r for r in stage218_rows}

    offsets = {
        "OnGameSOMsg": find_offset(core_js, "OnGameSOMsg(o){"),
        "SOMsgType2EventID": find_offset(core_js, "SOMsgType2EventID(n){"),
        "SplitGameSvrMsgIfNeed": find_offset(core_js, "SplitGameSvrMsgIfNeed(o,l,d){"),
        "addSplitMsgs": find_offset(core_js, "addSplitMsgs(){"),
        "bindDependencyEvent": find_offset(core_js, "bindDependencyEvent(h,r){"),
        "dispose": find_offset(core_js, "dispose(){[...this.m_map.keys()]"),
        "schema_3713_encode": find_offset(core_js, "case 3713:(function"),
        "OnRoomNotify": find_offset(core_js, "OnRoomNotify(z,Se){"),
        "NotifyGameStart": find_offset(core_js, "NotifyGameStart(){"),
        "schema_GameEvent": -1,
        "global_bus_def": find_offset(bus_js, "g.w=new class"),
        "newbie_3713_emit": (re.search(r"g\.w\.U\(\s*3713\s*\)", newbie_js).start()
                             if re.search(r"g\.w\.U\(\s*3713\s*\)", newbie_js) else -1),
    }
    # Module 22036 GameEvent schema: locate module header and its first GameEventNum.
    m22036 = re.search(r"(?<![0-9])22036:function\(rn,be,t\)\{", core_js)
    if m22036:
        pos = core_js.find("GameEventNum", m22036.start())
        offsets["schema_GameEvent"] = pos

    ctx = {
        "args": args,
        "extracted_dir": extracted,
        "core_js": core_js,
        "newbie_js": newbie_js,
        "bus_js": bus_js,
        "core_member": CORE_MEMBER,
        "newbie_member": NEWBIE_MEMBER,
        "capture": capture,
        "scan": scan,
        "listeners": listeners,
        "static_3713": static_3713,
        "crosswalk_rows": crosswalk_rows,
        "crosswalk_by_id": crosswalk_by_id,
        "stage218_rows": stage218_rows,
        "stage218_by_id": stage218_by_id,
        "offsets": offsets,
        "hashes": {
            "core_js_sha256": sha256_file(core_path),
            "core_js_expected": EXPECTED_CORE_JS_SHA256,
            "core_js_match": sha256_file(core_path) == EXPECTED_CORE_JS_SHA256,
            "wxapkg_sha256": sha256_file(Path(args.wxapkg_dir) / TARGET_WXAPKG),
            "wxapkg_expected": EXPECTED_WXAPKG_SHA256,
            "wxapkg_match": sha256_file(Path(args.wxapkg_dir) / TARGET_WXAPKG) == EXPECTED_WXAPKG_SHA256,
        },
        "stage221_summary": safe_json(args.stage221_summary),
    }
    return ctx


def safe_json(path: str | Path | None):
    if not path:
        return None
    try:
        return load_json(path)
    except Exception:
        return None


def write_inputs_manifest(ctx: dict, out_dir: Path) -> Path:
    args = ctx["args"]
    manifest = {
        "schema": "stage223.input_sources.v1",
        "stage": 223,
        "note": "Read-only inputs used by Stage223; no phone/wxapkg/Stage220-222 files were modified.",
        "inputs": [
            {
                "id": "stage222_p3_real_capture",
                "kind": "file",
                "path": str(Path(args.p3_capture).resolve()).replace("\\", "/"),
                "sha256": sha256_file(args.p3_capture),
                "data_origin": ctx["capture"]["data_origin"],
                "capture_id": ctx["capture"]["capture_id"],
            },
            {
                "id": "stage221_real_crosswalk",
                "kind": "file",
                "path": str(Path(args.stage221_crosswalk).resolve()).replace("\\", "/"),
                "sha256": sha256_file(args.stage221_crosswalk),
                "rows": len(ctx["crosswalk_rows"]),
            },
            {
                "id": "stage218_purepb_listener_coverage_191",
                "kind": "file",
                "path": str(Path(args.stage218_csv).resolve()).replace("\\", "/"),
                "sha256": sha256_file(args.stage218_csv),
                "rows": len(ctx["stage218_rows"]),
            },
            {
                "id": "stage223_extracted_packages",
                "kind": "directory",
                "path": str(ctx["extracted_dir"].resolve()).replace("\\", "/"),
                "js_files": ctx["scan"]["js_files"],
                "total_js_bytes": ctx["scan"]["total_js_bytes"],
                "core_member": CORE_MEMBER,
                "core_member_sha256": ctx["hashes"]["core_js_sha256"],
            },
            {
                "id": "phone482_target_wxapkg",
                "kind": "file",
                "path": str((Path(args.wxapkg_dir) / TARGET_WXAPKG).resolve()).replace("\\", "/"),
                "sha256": ctx["hashes"]["wxapkg_sha256"],
                "matches_stage222_baseline": ctx["hashes"]["wxapkg_match"],
            },
        ],
        "safety": {
            "phone_modified": False,
            "lsposed_redeployed": False,
            "wxapkg_modified": False,
            "stage220_221_222_inputs_overwritten": False,
        },
    }
    inputs_dir = out_dir.parent.parent / "inputs"
    inputs_dir.mkdir(parents=True, exist_ok=True)
    path = inputs_dir / "Stage223_Input_Sources.json"
    path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return path


def run(args) -> dict:
    from stage223_report import build_report

    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    ctx = build_context(args)

    trace3713 = build_3713_rows(ctx)
    trace109076 = build_109076_rows(ctx)
    relations = build_relations_rows(ctx)
    crosswalk = build_crosswalk_rows(ctx)
    unresolved = build_unresolved_rows(ctx)
    mermaid = build_flow_mermaid(ctx)

    write_csv(out_dir / "Stage223_Event_3713_Trace.csv", TRACE_FIELDS, trace3713)
    write_csv(out_dir / "Stage223_Event_109076_Trace.csv", TRACE_FIELDS, trace109076)
    write_csv(out_dir / "Stage223_AsyncLoad_Event_Relations.csv", RELATION_FIELDS, relations)
    write_csv(out_dir / "Stage223_Static_Runtime_Crosswalk.csv", CROSSWALK_FIELDS, crosswalk)
    write_csv(out_dir / "Stage223_Unresolved_Items.csv", UNRESOLVED_FIELDS, unresolved)
    (out_dir / "Stage223_Event_Flow.mmd").write_text(mermaid, encoding="utf-8")

    summary = {
        "stage": 223,
        "capture": {
            "capture_id": ctx["capture"]["capture_id"],
            "captured_at": ctx["capture"]["captured_at"],
            "data_origin": ctx["capture"]["data_origin"],
            "observer_technique_verified": ctx["capture"]["observer"].get("technique_verified"),
            "async_load_mode": ctx["capture"]["async_load_mode"],
            "dependent_on_events": ctx["capture"]["dependent_on_events"],
            "event_id_begin": ctx["capture"]["event_id_begin"],
            "event_id_end": ctx["capture"]["event_id_end"],
            "definition_count": ctx["capture"]["definition_count"],
            "resource_kinds": ctx["capture"]["resource_kinds"],
            "generated_split_map": [
                {
                    "source_event_id": int(e["source_event_id"]),
                    "generated_event_id": int(e["generated_event_id"]),
                    "resource_count": len(e["resources"]),
                }
                for e in ctx["capture"]["split_map"]
            ],
        },
        "analysis_counts": {
            "purepb_schema_events": len(ctx["crosswalk_rows"]),
            "purepb_direct_listeners": sum(
                1 for r in ctx["crosswalk_rows"] if r["static_network_listener_found"] == "True"
            ),
            "purepb_gate_only": int(ctx["stage221_summary"].get("purepb_events_with_gate_but_no_static_listener", 1))
            if ctx["stage221_summary"] else 1,
            "purepb_no_listener_or_gate": sum(
                1 for r in ctx["stage218_rows"]
                if r["static_network_listener_found"] == "False" and r["event_id"] != "3713"
            ),
            "listeners_109076": len(ctx["listeners"]),
            "listeners_109076_recognized": sum(1 for l in ctx["listeners"] if l["recognized"]),
            "services_109076": sum(1 for l in ctx["listeners"] if l["kind"] == "service"),
            "views_109076": sum(1 for l in ctx["listeners"] if l["kind"] == "view"),
            "controllers_109076": sum(1 for l in ctx["listeners"] if l["kind"] == "controller"),
            "unique_modules_109076": len({l["module_id"] for l in ctx["listeners"]}),
            "static_listeners_3713": len(ctx["scan"]["listeners_3713"]),
            "global_bus_3713_emits": sum(
                1 for x in ctx["scan"]["global_bus_events"].get("emits", []) if x == 3713
            ),
            "on_3713_any_bus": len(ctx["scan"]["on_3713_any_bus"]),
            "set_load_defs_files": ctx["scan"]["set_load_defs_files"],
            "generated_id_literal_hits": {
                k: len(ctx["scan"]["refs"][k]) for k in ("331047", "331048", "331049")
            },
            "refs_3713_by_file": count_refs_by_file(ctx["scan"]["refs"]["3713"]),
            "refs_109076_by_file": count_refs_by_file(ctx["scan"]["refs"]["109076"]),
        },
        "hashes": ctx["hashes"],
        "outputs": {
            "rows": {
                "Stage223_Event_3713_Trace.csv": len(trace3713),
                "Stage223_Event_109076_Trace.csv": len(trace109076),
                "Stage223_AsyncLoad_Event_Relations.csv": len(relations),
                "Stage223_Static_Runtime_Crosswalk.csv": len(crosswalk),
                "Stage223_Unresolved_Items.csv": len(unresolved),
            },
            "mermaid_lines": len(mermaid.splitlines()),
        },
    }
    (out_dir / "Stage223_Event_3713_Trace.csv").exists()
    report = build_report(ctx, summary)
    (out_dir / "Stage223_Progress_Report.md").write_text(report, encoding="utf-8")
    (out_dir / "Stage223_Machine_Summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    write_inputs_manifest(ctx, out_dir)
    return summary


def count_refs_by_file(entries: list[dict]) -> dict:
    out: dict[str, int] = {}
    for e in entries:
        out[e["file"]] = out.get(e["file"], 0) + 1
    return dict(sorted(out.items()))


def parse_args(argv=None):
    p = argparse.ArgumentParser(description="Stage223 async-load dynamic event analyzer")
    p.add_argument("--out", default="analysis/stage223")
    p.add_argument("--p3-capture", default=DEFAULT_P3_CAPTURE)
    p.add_argument("--stage221-crosswalk", default=DEFAULT_STAGE221_CROSSWALK)
    p.add_argument("--stage218-csv", default=DEFAULT_STAGE218_CSV)
    p.add_argument("--extracted-dir", default=DEFAULT_EXTRACTED_DIR)
    p.add_argument("--wxapkg-dir", default=DEFAULT_WXAPKG_DIR)
    p.add_argument("--stage221-summary", default=None)
    return p.parse_args(argv)


def main(argv=None) -> int:
    args = parse_args(argv)
    if not args.stage221_summary:
        candidate = Path(args.stage221_crosswalk).parent / "DDZ_Stage221_Machine_Summary.json"
        if candidate.exists():
            args.stage221_summary = str(candidate)
    summary = run(args)
    print(json.dumps({
        "stage": summary["stage"],
        "outputs": summary["outputs"],
        "listeners_109076": summary["analysis_counts"]["listeners_109076"],
        "listeners_3713": summary["analysis_counts"]["static_listeners_3713"],
        "core_js_match": summary["hashes"]["core_js_match"],
        "wxapkg_match": summary["hashes"]["wxapkg_match"],
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
