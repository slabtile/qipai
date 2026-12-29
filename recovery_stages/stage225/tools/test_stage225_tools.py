#!/usr/bin/env python3
"""Self-tests for Stage225 producer/dispatcher restoration kit (static, read-only)."""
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
ANALYSIS = KIT / "analysis" / "stage225"
RESTORED = KIT / "restored"

spec = importlib.util.spec_from_file_location("stage225_restore", str(TOOLS / "stage225_restore.py"))
R = importlib.util.module_from_spec(spec)
spec.loader.exec_module(R)

R24 = R.R24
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


@test("input_hashes_match_baseline")
def _():
    assert sha256_file(R.DEFAULT_EXTRACTED / R.CORE) == R24.EXPECTED_CORE_JS_SHA256
    assert sha256_file(R24.DEFAULT_CORE_WXAPKG) == R24.EXPECTED_WXAPKG_SHA256
    assert sha256_file(R.DEFAULT_EXTRACTED / R.MODULEBASE) == \
        "ce2875c69e637e8d80afefa790f94e60a80de5df88e06972feba3bfe02ed675b"


@test("restore_is_deterministic_and_matches_kit")
def _():
    with tempfile.TemporaryDirectory() as td1, tempfile.TemporaryDirectory() as td2:
        for td in (td1, td2):
            R.build(R.DEFAULT_EXTRACTED, Path(td) / "analysis", Path(td) / "restored")
        a1 = {p.relative_to(td1).as_posix(): p.read_bytes() for p in Path(td1).rglob("*") if p.is_file()}
        a2 = {p.relative_to(td2).as_posix(): p.read_bytes() for p in Path(td2).rglob("*") if p.is_file()}
        assert a1 == a2, "two runs differ"
        for rel, data in a1.items():
            kind, name = rel.split("/", 1)
            path = (ANALYSIS if kind == "analysis" else RESTORED) / name
            assert path.exists() and path.read_bytes() == data, "kit differs: " + rel


@test("restored_slices_match_source_offsets")
def _():
    rows = read_csv("Stage225_Source_Index.csv")
    assert len(rows) == 29, len(rows)
    for r in rows:
        member_path = r["package"][: -len(".wxapkg")] + "/" + r["member"].lstrip("/")
        src = R24.read_text(R.DEFAULT_EXTRACTED / member_path)
        s, e = int(r["start"]), int(r["end_exclusive"])
        text = (KIT / r["restored_path"]).read_text(encoding="utf-8")
        assert src[s:e] == text, "slice mismatch " + r["restored_path"]
        assert len(text.encode("utf-8")) == int(r["length"]), "len mismatch " + r["restored_path"]
        assert sha256_file(KIT / r["restored_path"]) == r["sha256"], "sha mismatch " + r["restored_path"]


@test("restored_js_syntax_valid")
def _():
    checked = 0
    for r in read_csv("Stage225_Source_Index.csv"):
        p = KIT / r["restored_path"]
        text = p.read_text(encoding="utf-8")
        code = ("const __M = {\n" + text + "\n};\n") if r["category"] == "module" else ("class __C {\n" + text + "\n}\n")
        with tempfile.TemporaryDirectory() as td:
            probe = Path(td) / "probe.js"
            probe.write_text(code, encoding="utf-8")
            rr = subprocess.run(["node", "--check", str(probe)], capture_output=True, text=True)
            assert rr.returncode == 0, "%s: %s" % (r["restored_path"], (rr.stderr or "")[:300])
        checked += 1
    assert checked == 29, checked


@test("109076_producers_restored")
def _():
    on_start = (RESTORED / "methods/producers/25143_OnGameStart.method.js").read_text(encoding="utf-8")
    assert "OnGameSvrMsg(109076,Se,void 0)" in on_start
    on_room = (RESTORED / "methods/producers/25143_OnRoomNotify.method.js").read_text(encoding="utf-8")
    assert "case 5:this.OnGameStart(z,Be);break" in on_room
    reg = (RESTORED / "methods/producers/25143_RegisterInGameEvent.method.js").read_text(encoding="utf-8")
    assert "InGameListener=this" in reg
    sim_notify = (RESTORED / "methods/producers/97711_NotifySimpleRoomEvent.method.js").read_text(encoding="utf-8")
    assert "EventID=Number(r)" in sim_notify and "PlayerID=-1" in sim_notify and "SeatID=-1" in sim_notify
    assert "this.NotifyRoomEvent(n)" in sim_notify
    sim_start = (RESTORED / "methods/producers/97711_NotifyGameStart.method.js").read_text(encoding="utf-8")
    assert sim_start == "NotifyGameStart(){this.NotifySimpleRoomEvent(5)}"
    core = R24.read_text(R.DEFAULT_EXTRACTED / R.CORE)
    rng = {m: (s, e) for m, s, e in R24.module_index(core)}
    m25143 = core[rng[25143][0]:rng[25143][1]]
    m21920 = core[rng[21920][0]:rng[21920][1]]
    assert "Oe=t(67313)" in m25143, "25143 must import dispatch module 67313"
    assert "t(97711)" in m21920 and "LeisurePbGameSvrSimulator" in m21920


@test("3713_dispatch_and_split_map_restored")
def _():
    som = (RESTORED / "methods/dispatcher/67313_OnGameSOMsg.method.js").read_text(encoding="utf-8")
    assert "o.Type===888" in som and "SOMsgType2EventID" in som and "OnGameSvrMsg(" in som
    raw = (RESTORED / "methods/dispatcher/67313_OnRawGameSOMsg.method.js").read_text(encoding="utf-8")
    assert "this.OnGameSOMsg(o.GameData)" in raw
    entry = (RESTORED / "methods/dispatcher/67313_OnGameSvrMsg.method.js").read_text(encoding="utf-8")
    assert "this.SplitGameSvrMsgIfNeed(o,l,d)||this.OnGameSvrMsgInternal(o,l,d)" in entry
    split = (RESTORED / "methods/dispatcher/67313_SplitGameSvrMsgIfNeed.method.js").read_text(encoding="utf-8")
    assert "this.m_eventSplitMap.get(o)" in split and "this.OnGameSvrMsgInternal(g[S],l,d)" in split
    init = (RESTORED / "methods/dispatcher/67313_InitEventSplitMap.method.js").read_text(encoding="utf-8")
    assert init.count("this.AddSplitMsg(") == 8
    assert "109089" in init and "109090" in init
    assert "109076" not in init and "3713" not in init
    add = (RESTORED / "methods/dispatcher/67313_AddSplitMsg.method.js").read_text(encoding="utf-8")
    assert "this.m_eventSplitMap.delete(o),this.m_eventSplitMap.set(o,l)" in add
    internal = (RESTORED / "methods/dispatcher/67313_OnGameSvrMsgInternal.method.js").read_text(encoding="utf-8")
    assert "this.m_msgList.push" in internal and "this.DispatchMsg()" in internal
    disp = (RESTORED / "methods/dispatcher/67313_DispatchMsg.method.js").read_text(encoding="utf-8")
    assert "e.H.Instance.emit(o.evtID,o.msg,o.errNo)" in disp and "this.IsPaused()" in disp
    pf = (RESTORED / "methods/dispatcher/67313_PauseForever.method.js").read_text(encoding="utf-8")
    assert "r.LoadGameRes" in pf and "this.Pause(o,u.PAUSE_FOREVER,l)" in pf
    resume = (RESTORED / "methods/dispatcher/67313_Resume.method.js").read_text(encoding="utf-8")
    assert "this.ResumeInner(o,0)" in resume
    conv = (RESTORED / "methods/dispatcher/73034_SOMsgType2EventID.method.js").read_text(encoding="utf-8")
    assert "SOMsgType2EventID(n){return e.u.assert(1e4>Number(n)),n}" == conv


@test("modulebase_async_load_defs_reader_restored")
def _():
    m = (RESTORED / "methods/modulebase/91958_GetStageEntriesByNameAfterAllModuleLoaded.method.js").read_text(encoding="utf-8")
    assert "u.AsyncLoadDefs" in m and "GetStagePreloadAssetsAfterAllModuleLoaded(C,u,p)" in m
    mod = (RESTORED / "modules/module_91958_StageEntriesBuilder.module.js").read_text(encoding="utf-8")
    assert "AsyncLoadDefs" in mod and len(mod.encode("utf-8")) == 2742


@test("previous_stage_sentinels_unchanged")
def _():
    s = R24.SCRATCH
    assert sha256_file(s / "stage222_kit/analysis/stage222/runtime_p3/DDZ_Stage222_P3_Real_Capture.json") == \
        "5eed4e4a93c612d046b79985be5bdfa0ee0fe7fda0927d0c294cdc02d9cd156a"
    assert sha256_file(s / "stage223_kit/analysis/stage223/Stage223_Progress_Report.md") == \
        "e2c0a00275af2361240501902330297dadcd270fa19851ff33dfdbc9c73adf5a"
    assert sha256_file(s / "stage224_kit/analysis/stage224/Stage224_Progress_Report.md") == \
        "544772a9c98e54033699deaceb1860bc2081833bfb38fcc82a16f435fba73f19"
    assert sha256_file(s / "stage224_kit/analysis/stage224/Stage224_Source_Index.csv") == \
        "0da0d1f8f3ebb0b12925c238db0130e094b28e6484f63bc289b119b205788085"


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
            "schema": "stage225.tool_selftest.v1", "stage": 225,
            "generated_at_utc": _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "tests_total": len(RESULTS), "tests_passed": passed, "tests_failed": failed, "results": RESULTS,
        }, ensure_ascii=False, indent=2), encoding="utf-8")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
