#!/usr/bin/env python3
"""Repeatable self-tests for Stage223 analysis tools (read-only on baseline)."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
import traceback
from pathlib import Path

# Allow running as `python tools/test_stage223_tools.py`
sys.path.insert(0, str(Path(__file__).resolve().parent))

from stage223_lib import (  # noqa: E402
    CORE_MEMBER,
    DEFAULT_EXTRACTED_DIR,
    DEFAULT_P3_CAPTURE,
    DEFAULT_STAGE218_CSV,
    DEFAULT_STAGE221_CROSSWALK,
    DEFAULT_STAGE222_VALIDATOR,
    DEFAULT_WXAPKG_DIR,
    EXPECTED_CORE_JS_SHA256,
    EXPECTED_P3_DEPENDENT,
    EXPECTED_P3_SPLIT_MAP,
    EXPECTED_WXAPKG_SHA256,
    FIELDS_3713,
    GAME_EVENT_FIELDS,
    TARGET_WXAPKG,
    analyze_capture,
    extract_109076_listeners,
    extract_3713_static,
    load_csv,
    load_json,
    read_text,
    scan_all_packages,
    sha256_file,
)
import analyze_stage223  # noqa: E402

TEST_RESULTS = []


def test(fn):
    TEST_RESULTS.append(fn)
    return fn


def assert_eq(a, b, msg=""):
    if a != b:
        raise AssertionError(f"{msg}: expected {b!r}, got {a!r}")


def assert_true(cond, msg=""):
    if not cond:
        raise AssertionError(msg or "condition false")


def _ctx():
    if not hasattr(_ctx, "cache"):
        class A:
            pass
        a = A()
        a.out = "analysis/stage223"
        a.p3_capture = DEFAULT_P3_CAPTURE
        a.stage221_crosswalk = DEFAULT_STAGE221_CROSSWALK
        a.stage218_csv = DEFAULT_STAGE218_CSV
        a.extracted_dir = DEFAULT_EXTRACTED_DIR
        a.wxapkg_dir = DEFAULT_WXAPKG_DIR
        a.stage221_summary = str(Path(DEFAULT_STAGE221_CROSSWALK).parent / "DDZ_Stage221_Machine_Summary.json")
        _ctx.cache = analyze_stage223.build_context(a)
    return _ctx.cache


@test
def test_real_runtime_capture_baseline():
    cap = analyze_capture(DEFAULT_P3_CAPTURE)
    assert_eq(cap["data_origin"], "wechat_runtime", "data_origin")
    assert_eq(cap["capture_status"], "ok", "capture_status")
    assert_true(cap["observer"].get("technique_verified") is True, "technique_verified")
    assert_eq(cap["observer"].get("hook_style"), "js_monkey_patch_wrapper_passthrough", "hook_style")
    assert_eq(cap["async_load_mode"], True, "async_load_mode")
    assert_eq(cap["dependent_on_events"], EXPECTED_P3_DEPENDENT, "dependent_on_events")
    assert_eq(cap["event_id_begin"], 331047, "begin")
    assert_eq(cap["event_id_end"], 331067, "end")
    assert_eq(cap["definition_count"], 34, "definition_count")
    assert_eq(cap["split_map_count"], 2, "split_map_count")


@test
def test_p3_split_map_and_resources():
    cap = analyze_capture(DEFAULT_P3_CAPTURE)
    assert_eq(cap["sources"], [109076, 3713], "split map source order")
    assert_eq(cap["generated"], [331048, 331049], "generated IDs")
    assert_true(all(cap["generated_ids_match"].values()), "generated ID mapping")
    assert_eq(cap["resource_kinds"], {"view": 10, "prefab": 23, "task": 1}, "resource kinds")
    assert_true(cap["resource_lists_equal"], "both split entries share identical 34-resource list")
    for src in (109076, 3713):
        assert_eq(len(cap["by_source"][src]["resources"]), 34, f"{src} resource count")
    assert_eq(
        {tuple(d["dependent_on_events"]) for d in cap["definitions"]},
        {(109076, 3713)},
        "all 34 definitions depend on both events",
    )
    # generated IDs must stay inside [begin, end]
    assert_true(all(331047 <= gid <= 331067 for gid in cap["generated"]), "generated IDs in range")


@test
def test_hash_and_source_baseline():
    core = Path(DEFAULT_EXTRACTED_DIR) / CORE_MEMBER
    wx = Path(DEFAULT_WXAPKG_DIR) / TARGET_WXAPKG
    assert_eq(sha256_file(core), EXPECTED_CORE_JS_SHA256, "extracted module JS hash")
    assert_eq(sha256_file(wx), EXPECTED_WXAPKG_SHA256, "phone482 wxapkg hash")
    cap = analyze_capture(DEFAULT_P3_CAPTURE)
    assert_eq(cap["process"]["module_js_sha256"], sha256_file(core), "runtime JS hash == extracted JS hash")


@test
def test_3713_static_findings():
    ctx = _ctx()
    st = ctx["static_3713"]
    assert_eq(len(st["core_refs"]), 4, "3713 literal refs in ModuleInGameBase")
    assert_eq(st["core_ref_modules"], [31633], "all core 3713 refs belong to schema module")
    assert_eq(len(st["newbie_refs"]), 1, "3713 literal refs in Newbie package")
    assert_eq(len(st["newbie_global_emits"]), 1, "Newbie g.w.U(3713) emit count")
    assert_eq(st["core_onEvent_3713"], 0, "Framework onEvent(3713) listeners")
    assert_eq(st["newbie_dot_on_3713"], 0, "Newbie .on(3713) listeners")
    refs = ctx["scan"]["refs"]
    assert_eq(len(refs["3713"]), 5, "total literal 3713 refs (4+1)")
    assert_eq(len(ctx["scan"]["listeners_3713"]), 0, "all-package onEvent(3713) listeners")
    assert_eq(len(ctx["scan"]["on_3713_any_bus"]), 0, "all-package .on(3713) listeners")
    for gid in ("331047", "331048", "331049"):
        assert_eq(len(refs[gid]), 0, f"no literal {gid} in JS (dynamic generation)")


@test
def test_109076_static_findings():
    ctx = _ctx()
    lst = ctx["listeners"]
    assert_eq(len(lst), 16, "literal onEvent(109076) listeners")
    assert_eq(len({l["module_id"] for l in lst}), 14, "unique listener modules")
    assert_true(all(l["recognized"] for l in lst), "all 16 listeners classified")
    kinds = {}
    for l in lst:
        kinds[l["kind"]] = kinds.get(l["kind"], 0) + 1
    assert_eq(kinds, {"service": 4, "controller": 2, "view": 10}, "listener kind distribution")
    assert_true(all("does not read payload" in l["behavior"] for l in lst), "all listeners ignore payload")
    assert_eq(len(ctx["scan"]["refs"]["109076"]), 17, "109076 literal refs (16 listeners + producer)")


@test
def test_key_source_logic_evidence():
    core = read_text(Path(DEFAULT_EXTRACTED_DIR) / CORE_MEMBER)
    for needle in [
        "SetLoadDefs(d,c,g,S,T){",
        "this.m_isAsyncLoadMode=!D.V.IsGameStage(D.V.PrevStageName)",
        "d.forEach(v=>v.dependentOnEvents=T)",
        "this.m_eventHook=new h.m(d,g,S)",
        "addSplitMsgs(){",
        "let n=++this.m_useEvtID;",
        "G.c.Instance.AddSplitMsg(r,[n,r])",
        "bindDependencyEvent(h,r){",
        "PauseForever(G.n.LoadGameRes)",
        "WaitForLoadComplete(l,",
        "G.c.Instance.Resume(G.n.LoadGameRes)",
        "OnGameSvrMsg(109076,Se,void 0)",
        "this.NotifySimpleRoomEvent(5)",
        "SOMsgType2EventID(n){return e.u.assert(1e4>Number(n)),n}",
    ]:
        assert_true(needle in core, f"source snippet missing: {needle}")
    assert_eq(core.count("SetLoadDefs"), 1, "SetLoadDefs only 1 definition / 0 static call sites")
    assert_eq(len(FIELDS_3713), 12, "3713 schema field count")
    assert_eq(len(GAME_EVENT_FIELDS), 2, "GameEvent schema fields")


@test
def test_stage221_crosswalk_and_stage218_counts():
    ctx = _ctx()
    cw = ctx["crosswalk_rows"]
    assert_eq(len(cw), 191, "Stage221 crosswalk rows")
    assert_eq(len(ctx["stage218_rows"]), 191, "Stage218 rows")
    assert_true("109076" not in ctx["crosswalk_by_id"], "109076 absent from 191 PurePB crosswalk")
    r = ctx["crosswalk_by_id"]["3713"]
    assert_eq(r["generated_internal_event_id"], "331049", "3713 generated ID")
    assert_eq(r["async_resource_gate_confirmed"], "True", "3713 gate confirmed")
    assert_eq(r["static_network_listener_found"], "False", "3713 no static listener")
    assert_eq(r["schema_module_id"], "31633", "3713 schema module")
    assert_eq(r["schema_field_count"], "12", "3713 field count")
    direct = [x for x in cw if x["static_network_listener_found"] == "True"]
    assert_eq(len(direct), 7, "direct network listeners")
    no_listener = [x for x in ctx["stage218_rows"] if x["static_network_listener_found"] == "False"]
    assert_eq(len(no_listener), 184, "Stage218 no literal listener count")
    assert_eq(len([x for x in no_listener if x["event_id"] != "3713"]), 183, "open events without listener or gate")
    s218 = ctx["stage218_by_id"]["3713"]
    assert_eq(s218["schema_field_count"], "12", "Stage218 3713 fields")
    fields = set(s218["schema_payload_fields"].split(";"))
    assert_eq(fields, {f[1] for f in FIELDS_3713}, "Stage218 3713 field names == schema fields")


@test
def test_newbie_global_bus_correction():
    ctx = _ctx()
    bus = ctx["scan"]["global_bus_events"]
    assert_eq(bus["file"], "_-1117166294_482/src/NewbieAndBackflow/game.js", "Newbie bus file")
    ids = set(bus["emit_ids_unique"])
    for eid in (3223, 3701, 3706, 3709, 3712, 3713, 3717, 3723):
        assert_true(eid in ids, f"Newbie g.w.U({eid}) found")
    assert_eq(len(ctx["scan"]["listeners_3713"]), 0, "no 3713 listener anywhere")
    # Stage218 undercount evidence: these events had 0 g_w hits in Stage218 CSV
    for eid in ("3701", "3706", "3709", "3712", "3713", "3717"):
        assert_eq(ctx["stage218_by_id"][eid]["local_g_w_emit_hits_same_numeric_id"], "0", f"Stage218 {eid} g_w=0")


@test
def test_analyzer_outputs_and_determinism():
    with tempfile.TemporaryDirectory() as tdir:
        d1 = Path(tdir) / "run1"
        d2 = Path(tdir) / "run2"
        r1 = subprocess.run([
            sys.executable, str(Path(__file__).with_name("analyze_stage223.py")),
            "--out", str(d1),
        ], capture_output=True, text=True, encoding="utf-8")
        assert_eq(r1.returncode, 0, "analyzer run1 exit code: " + (r1.stderr or "")[-400:])
        r2 = subprocess.run([
            sys.executable, str(Path(__file__).with_name("analyze_stage223.py")),
            "--out", str(d2),
        ], capture_output=True, text=True, encoding="utf-8")
        assert_eq(r2.returncode, 0, "analyzer run2 exit code")
        required = [
            "Stage223_Progress_Report.md",
            "Stage223_Event_3713_Trace.csv",
            "Stage223_Event_109076_Trace.csv",
            "Stage223_AsyncLoad_Event_Relations.csv",
            "Stage223_Static_Runtime_Crosswalk.csv",
            "Stage223_Unresolved_Items.csv",
            "Stage223_Event_Flow.mmd",
            "Stage223_Machine_Summary.json",
        ]
        for name in required:
            assert_true((d1 / name).exists(), f"missing output {name}")
            h1 = hashlib.sha256((d1 / name).read_bytes()).hexdigest()
            h2 = hashlib.sha256((d2 / name).read_bytes()).hexdigest()
            assert_eq(h1, h2, f"deterministic output changed: {name}")
        # expected row counts
        counts = {
            "Stage223_Event_3713_Trace.csv": 12,
            "Stage223_Event_109076_Trace.csv": 25,
            "Stage223_AsyncLoad_Event_Relations.csv": 90,
            "Stage223_Static_Runtime_Crosswalk.csv": 13,
            "Stage223_Unresolved_Items.csv": 193,
        }
        loaded = {}
        for name, n in counts.items():
            rows = load_csv(d1 / name)
            assert_eq(len(rows), n, f"{name} row count")
            loaded[name] = rows
        # header contract
        for name in ("Stage223_Event_3713_Trace.csv", "Stage223_Event_109076_Trace.csv"):
            rows = loaded[name]
            assert_true("evidence_level" in rows[0] and "source_offset" in rows[0], "trace header")
        t3713 = loaded["Stage223_Event_3713_Trace.csv"]
        roles3713 = {r["role"] for r in t3713}
        for role in ("network_producer", "schema_definition", "global_bus_emit", "generated_mapping",
                     "generated_consumer", "runtime_observation", "semantics_assessment"):
            assert_true(role in roles3713, f"3713 trace role {role}")
        t109 = loaded["Stage223_Event_109076_Trace.csv"]
        direct109 = [r for r in t109 if r["role"].startswith("direct_listener_")]
        assert_eq(len(direct109), 16, "16 direct listener trace rows")
        assert_true(all(r["payload_field_read"] == "none" for r in direct109), "listener rows payload none")
        rel = loaded["Stage223_AsyncLoad_Event_Relations.csv"]
        from collections import Counter
        rc = Counter(r["relation_type"] for r in rel)
        assert_eq(rc["event_to_generated_event"], 2, "relation event->generated")
        assert_eq(rc["generated_event_gate"], 2, "relation gate")
        assert_eq(rc["event_to_listener"], 18, "relation listeners (16+2 none)")
        assert_eq(rc["generated_event_to_resource"], 68, "relation resource rows")
        unres = loaded["Stage223_Unresolved_Items.csv"]
        pcounts = Counter(r["priority"] for r in unres)
        assert_true(pcounts.get("high", 0) == 43, f"high unresolved count {pcounts.get('high')}")
        assert_eq(len([r for r in unres if r["category"] == "purepb_event_without_static_listener_or_gate"]), 183,
                  "183 open PurePB events")
        mmd = (d1 / "Stage223_Event_Flow.mmd").read_text(encoding="utf-8")
        for token in ("3713", "109076", "331048", "331049", "PauseForever(LoadGameRes=144)",
                      "txHappy.w", "WaitForLoadComplete", "ViewCtrlGameStartAnim"):
            assert_true(token in mmd, f"Mermaid missing token {token}")
        report = (d1 / "Stage223_Progress_Report.md").read_text(encoding="utf-8")
        for token in ("任务1", "任务2", "任务3", "任务4", "任务5", "58.25%", "证据等级", "未完成事项"):
            assert_true(token in report, f"report missing token {token}")


@test
def test_stage222_validator_regression():
    with tempfile.TemporaryDirectory() as tdir:
        out_export = Path(tdir) / "export.json"
        out_report = Path(tdir) / "report.json"
        r = subprocess.run([
            sys.executable, DEFAULT_STAGE222_VALIDATOR,
            "--input", DEFAULT_P3_CAPTURE,
            "--out-export", str(out_export),
            "--out-report", str(out_report),
        ], capture_output=True, text=True, encoding="utf-8")
        assert_eq(r.returncode, 0, "Stage222 validator exit: " + (r.stderr or "")[-300:])
        rep = load_json(out_report)
        assert_eq(rep["records_total"], 1, "validator records_total")
        assert_eq(rep["valid_records"], 1, "validator valid_records")
        assert_eq(rep["invalid_records"], 0, "validator invalid_records")
        assert_eq(rep["stage221_compatible_records"], 1, "validator stage221_compatible_records")
        exp = load_json(out_export)
        blob = json.dumps(exp, ensure_ascii=False)
        assert_true("contains_real_runtime_data" in blob or "wechat_runtime" in blob, "real runtime flag in export")


@test
def test_kit_layout_and_no_production_source_mix():
    kit = Path(__file__).resolve().parent.parent
    for rel in [
        "tools/stage223_lib.py",
        "tools/stage223_rows.py",
        "tools/analyze_stage223.py",
        "tools/stage223_report.py",
        "tools/test_stage223_tools.py",
        "analysis/stage223/Stage223_Progress_Report.md",
        "analysis/stage223/Stage223_Event_3713_Trace.csv",
        "analysis/stage223/Stage223_Event_109076_Trace.csv",
        "analysis/stage223/Stage223_AsyncLoad_Event_Relations.csv",
        "analysis/stage223/Stage223_Static_Runtime_Crosswalk.csv",
        "analysis/stage223/Stage223_Unresolved_Items.csv",
        "analysis/stage223/Stage223_Event_Flow.mmd",
    ]:
        assert_true((kit / rel).exists(), f"kit layout missing {rel}")
    # tools should not contain phone-modifying commands or LSPosed module sources
    for py in (kit / "tools").glob("*.py"):
        if py.name == "test_stage223_tools.py":
            continue
        text = py.read_text(encoding="utf-8").lower()
        for forbidden in ("adb shell", "su -c", "mount -o", "setenforce 0"):
            assert_true(forbidden not in text, f"forbidden command {forbidden} in {py.name}")
    # no production hook module / wxapkg copy inside kit
    assert_eq(list(kit.rglob("*.wxapkg")), [], "kit must not bundle wxapkg")
    assert_eq(list(kit.rglob("*.apk")), [], "kit must not bundle apk")
    assert_eq(list(kit.rglob("*.java")), [], "kit must not bundle hook module java")


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("--out", default="analysis/stage223/Stage223_Test_Results.json")
    args = p.parse_args(argv)
    results = []
    passed = 0
    failed = 0
    for fn in TEST_RESULTS:
        try:
            fn()
            results.append({"name": fn.__name__, "status": "pass", "error": ""})
            passed += 1
        except Exception as exc:  # noqa: BLE001
            results.append({
                "name": fn.__name__,
                "status": "fail",
                "error": f"{type(exc).__name__}: {exc}",
                "traceback": traceback.format_exc(limit=4),
            })
            failed += 1
    out = {
        "stage": 223,
        "schema": "stage223.test_results.v1",
        "total": len(results),
        "passed": passed,
        "failed": failed,
        "all_passed": failed == 0,
        "tests": results,
    }
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"total": len(results), "passed": passed, "failed": failed, "all_passed": failed == 0}, ensure_ascii=False))
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
