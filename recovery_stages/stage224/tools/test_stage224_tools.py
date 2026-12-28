#!/usr/bin/env python3
"""Self-tests for the Stage224 restoration kit (pure static, read-only).

Verifies input hashes, deterministic rerun, exact slice extraction against source
offsets, Node syntax checks for every restored JS slice, the 16 recovered 109076
listener handlers, CardWidgetResLoadTasks dependency closure, Newbie 3713 emit,
SetLoadDefs caller trace, and that previous-stage originals are untouched.
"""
from __future__ import annotations

import argparse
import csv
import datetime as _dt
import hashlib
import importlib.util
import json
import re
import subprocess
import tempfile
from pathlib import Path

KIT = Path(__file__).resolve().parent.parent
TOOLS = KIT / "tools"
ANALYSIS = KIT / "analysis" / "stage224"
RESTORED = KIT / "restored"

spec = importlib.util.spec_from_file_location("stage224_restore", str(TOOLS / "stage224_restore.py"))
R = importlib.util.module_from_spec(spec)
spec.loader.exec_module(R)

RESULTS: list[dict] = []


def test(name):
    def deco(fn):
        try:
            fn()
            RESULTS.append({"name": name, "passed": True})
        except AssertionError as e:
            RESULTS.append({"name": name, "passed": False, "error": str(e)})
        except Exception as e:  # noqa: BLE001
            RESULTS.append({"name": name, "passed": False, "error": "%s: %s" % (type(e).__name__, e)})
        return fn
    return deco


def sha256_file(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def read_csv(name: str) -> list[dict]:
    with open(ANALYSIS / name, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def node_check(code: str) -> tuple[int, str]:
    with tempfile.TemporaryDirectory() as td:
        probe = Path(td) / "probe.js"
        probe.write_text(code, encoding="utf-8")
        r = subprocess.run(["node", "--check", str(probe)], capture_output=True, text=True)
        return r.returncode, (r.stderr or "").strip()


@test("input_hashes_match_baseline")
def _():
    assert sha256_file(R.DEFAULT_EXTRACTED / R.CORE) == R.EXPECTED_CORE_JS_SHA256
    assert sha256_file(R.DEFAULT_CORE_WXAPKG) == R.EXPECTED_WXAPKG_SHA256
    assert sha256_file(R.DEFAULT_WASM) == "bd3d80e8c5a17f691ff3bec8c18b3d2d9c180ed85281dedfca3eaec3c68c8a17"
    assert sha256_file(R.DEFAULT_EXTRACTED / R.NEWBIE) == "85664681fb5baf19a4c627441797619efe900895596a545d43dd90d62610edce"


@test("restore_is_deterministic_and_matches_kit")
def _():
    with tempfile.TemporaryDirectory() as td1, tempfile.TemporaryDirectory() as td2:
        for td in (td1, td2):
            R.build(R.DEFAULT_EXTRACTED, Path(td) / "analysis", Path(td) / "restored",
                    R.DEFAULT_WASM, R.DEFAULT_CORE_WXAPKG)
        a1 = {p.relative_to(td1).as_posix(): p.read_bytes() for p in Path(td1).rglob("*") if p.is_file()}
        a2 = {p.relative_to(td2).as_posix(): p.read_bytes() for p in Path(td2).rglob("*") if p.is_file()}
        assert a1 == a2, "two runs differ"
        for rel, data in a1.items():
            kind, name = rel.split("/", 1)
            base = ANALYSIS if kind == "analysis" else RESTORED
            path = base / name
            assert path.exists(), "missing kit output " + rel
            assert path.read_bytes() == data, "kit output differs from fresh run: " + rel


@test("restored_slices_match_source_offsets")
def _():
    rows = read_csv("Stage224_Source_Index.csv")
    assert len(rows) == 32, len(rows)
    for r in rows:
        member = r["member"].lstrip("/")
        member_path = r["package"][:-len(".wxapkg")] + "/" + member
        src = R.read_text(R.DEFAULT_EXTRACTED / member_path)
        s, e = int(r["start"]), int(r["end_exclusive"])
        text = (KIT / r["restored_path"]).read_text(encoding="utf-8")
        assert src[s:e] == text, "slice mismatch " + r["restored_path"]
        assert len(text.encode("utf-8")) == int(r["length"]), "length mismatch " + r["restored_path"]
        assert hashlib.sha256(text.encode("utf-8")).hexdigest() == r["sha256"], "sha mismatch " + r["restored_path"]


@test("restored_js_syntax_valid")
def _():
    rows = read_csv("Stage224_Source_Index.csv")
    checked = 0
    for r in rows:
        p = KIT / r["restored_path"]
        if p.suffix != ".js":
            continue
        text = p.read_text(encoding="utf-8")
        if r["category"] == "module":
            code = "const __M = {\n" + text + "\n};\n"
        elif r["category"] in ("method", "listener"):
            code = "class __C {\n" + text + "\n}\n"
        else:
            continue
        rc, err = node_check(code)
        assert rc == 0, "%s syntax error: %s" % (r["restored_path"], err[:300])
        checked += 1
    assert checked == 31, checked


@test("listeners_109076_count_structure_and_payload_unused")
def _():
    rows = read_csv("Stage224_Listener_Source_Map.csv")
    assert len(rows) == 16, len(rows)
    kinds = {k: sum(1 for r in rows if r["kind"] == k) for k in ("service", "controller", "view")}
    assert kinds == {"service": 4, "controller": 2, "view": 10}, kinds
    assert len({r["module_id"] for r in rows}) == 14
    core = R.read_text(R.DEFAULT_EXTRACTED / R.CORE)
    for r in rows:
        off = int(r["registration_offset"])
        assert core[off:off + len(r["registration_expr"])] == r["registration_expr"], "reg mismatch " + r["index"]
        assert r["registration_expr"] == "this.onEvent(109076,this.%s)" % r["handler"]
        text = (KIT / r["restored_path"]).read_text(encoding="utf-8")
        assert text == core[int(r["def_start"]):int(r["def_end_exclusive"])]
        m = re.match(r"(\w+)\s*\(([^)]*)\)\s*\{", text)
        assert m and m.group(1) == r["handler"], "handler name mismatch " + r["index"]
        params = [x.strip() for x in m.group(2).split(",") if x.strip()]
        body = text[m.end():]
        used = [p for p in params if re.search(r"(?<![A-Za-z0-9_$])" + re.escape(p) + r"(?![A-Za-z0-9_$])", body)]
        assert used == [], "payload parameter used in listener %s: %s" % (r["index"], used)


@test("card_widget_res_load_tasks_closure")
def _():
    m11670 = (RESTORED / "modules/module_11670_CardWidgetResLoadTasks.module.js").read_text(encoding="utf-8")
    assert 'taskName:"CardWidgetResLoadTasks"' in m11670
    assert "C.q.Instance.Init()" in m11670 and "e.t.Instance.AsyncInit()" in m11670
    m91779 = (RESTORED / "modules/module_91779_CardResLoader.module.js").read_text(encoding="utf-8")
    m43751 = (RESTORED / "modules/module_43751_DDZPool.module.js").read_text(encoding="utf-8")
    assert re.search(r"(?<![A-Za-z0-9_$])Init\s*\([^)]*\)\s*\{", m91779)
    assert re.search(r"(?<![A-Za-z0-9_$])AsyncInit\s*\([^)]*\)\s*\{", m43751)
    loadtask = (RESTORED / "methods/module144/LoadTask.method.js").read_text(encoding="utf-8")
    assert "loadTask" in loadtask


@test("newbie_3713_emit_and_gate_restored")
def _():
    ttc = (RESTORED / "methods/newbie/CtrlNewbieAndBackflow_TTc.method.js").read_text(encoding="utf-8")
    assert "g.w.U(3713)" in ttc and "isActivityOffline" in ttc
    newbie = R.read_text(R.DEFAULT_EXTRACTED / R.NEWBIE)
    assert newbie.count("g.w.U(3713)") == 1
    core = R.read_text(R.DEFAULT_EXTRACTED / R.CORE)
    assert core.count("onEvent(3713") == 0
    gate = (RESTORED / "methods/event_bus/module7639_bindDependencyEvent.method.js").read_text(encoding="utf-8")
    assert "GetAsyncLoadMgr()" in gate and "IsResLoadFinish(" in gate
    assert "PauseForever(G.n.LoadGameRes)" in gate or "PauseForever(" in gate


@test("setloaddefs_caller_trace_invariants")
def _():
    rows = read_csv("Stage224_SetLoadDefs_Caller_Trace.csv")
    by_order = {int(r["order"]): r for r in rows}
    assert by_order[1]["occurrences"] == "1", by_order[1]
    assert by_order[2]["occurrences"] == "0", by_order[2]
    assert by_order[3]["occurrences"] == "0", by_order[3]
    assert "21920" in by_order[4]["details"] and "86939" in by_order[4]["details"]
    assert "non-literal" in by_order[8]["details"]
    total = 0
    for p in sorted(R.DEFAULT_EXTRACTED.rglob("*.js")):
        total += R.read_text(p).count("SetLoadDefs")
    assert total == 1, total


@test("previous_stage_sentinels_unchanged")
def _():
    assert sha256_file(R.SCRATCH / "stage222_kit/analysis/stage222/runtime_p3/DDZ_Stage222_P3_Real_Capture.json") == \
        "5eed4e4a93c612d046b79985be5bdfa0ee0fe7fda0927d0c294cdc02d9cd156a"
    assert sha256_file(R.SCRATCH / "stage223_kit/analysis/stage223/Stage223_Progress_Report.md") == \
        "e2c0a00275af2361240501902330297dadcd270fa19851ff33dfdbc9c73adf5a"
    assert sha256_file(R.DEFAULT_EXTRACTED / R.CORE) == R.EXPECTED_CORE_JS_SHA256


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", type=Path, default=None)
    args = ap.parse_args()
    passed = sum(1 for r in RESULTS if r["passed"])
    failed = len(RESULTS) - passed
    for r in RESULTS:
        print(("PASS " if r["passed"] else "FAIL ") + r["name"] + ("" if r["passed"] else " :: " + r["error"]))
    print("tests=%d passed=%d failed=%d" % (len(RESULTS), passed, failed))
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps({
            "schema": "stage224.tool_selftest.v1",
            "stage": 224,
            "generated_at_utc": _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "tests_total": len(RESULTS),
            "tests_passed": passed,
            "tests_failed": failed,
            "results": RESULTS,
        }, ensure_ascii=False, indent=2), encoding="utf-8")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
