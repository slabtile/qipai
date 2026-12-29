#!/usr/bin/env python3
"""Self-tests for Stage227 pause/resume API + reconnect chain restoration kit (static, read-only)."""
from __future__ import annotations

import argparse
import csv
import datetime as _dt
import hashlib
import importlib.util
import json
import subprocess
import tempfile
from pathlib import Path

KIT = Path(__file__).resolve().parent.parent
TOOLS = KIT / "tools"
ANALYSIS = KIT / "analysis" / "stage227"
RESTORED = KIT / "restored"

spec = importlib.util.spec_from_file_location("stage227_restore", str(TOOLS / "stage227_restore.py"))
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


def restored_text(rel: str) -> str:
    return (RESTORED / rel).read_text(encoding="utf-8")


@test("input_hashes_match_baseline")
def _():
    assert sha256_file(R.DEFAULT_EXTRACTED / R.CORE) == R24.EXPECTED_CORE_JS_SHA256
    assert sha256_file(R24.DEFAULT_CORE_WXAPKG) == R24.EXPECTED_WXAPKG_SHA256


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
    rows = read_csv("Stage227_Source_Index.csv")
    assert len(rows) == 26, len(rows)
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
    for r in read_csv("Stage227_Source_Index.csv"):
        p = KIT / r["restored_path"]
        text = p.read_text(encoding="utf-8")
        code = "class __C {\n" + text + "\n}\n"
        with tempfile.TemporaryDirectory() as td:
            probe = Path(td) / "probe.js"
            probe.write_text(code, encoding="utf-8")
            rr = subprocess.run(["node", "--check", str(probe)], capture_output=True, text=True)
            assert rr.returncode == 0, "%s: %s" % (r["restored_path"], (rr.stderr or "")[:300])
        checked += 1
    assert checked == 26, checked


@test("dispatcher_state_api_restored")
def _():
    base = "methods/dispatcher/"
    t = restored_text(base + "67313_Reset.method.js")
    assert "Reset(o,l=!0,d=!1)" in t and "d||this.m_holdDict.clear()" in t
    assert "this.m_isLeavingRoom=!1" in t and "l||this.m_nonHoldMsgWhitelist.clear()" in t
    t = restored_text(base + "67313_TryRecordMsgAfterReconnect.method.js")
    assert "this.m_onSvrReconnectInfoAction==null)return!1" in t
    assert "C.u.assert(this.IsPaused()" in t
    assert "this.m_msgListAfterReconnect.push({evtID:o,msg:l,errNo:d})" in t
    assert restored_text(base + "67313_TryDispatchMsgSync.method.js") == "TryDispatchMsgSync(){this.DispatchMsg()}"
    assert restored_text(base + "67313_PauseForTime.method.js") == "PauseForTime(o,l,d=null){this.PauseInner(o,l,d,!1)}"
    assert restored_text(base + "67313_Pause.method.js") == "Pause(o,l=8e3,d=null){this.PauseInner(o,l,d,!0)}"
    t = restored_text(base + "67313_ForceResume.method.js")
    assert "l.call(c,2)" in t and "this.m_holdDict.clear()" in t
    assert restored_text(base + "67313_IsPauseBy.method.js") == "IsPauseBy(o){return this.m_holdDict.has(o)}"
    assert restored_text(base + "67313_IsPaused.method.js") == "IsPaused(){return this.m_holdDict.size>0}"
    assert restored_text(base + "67313_HasPendingHoldableMsg.method.js") == "HasPendingHoldableMsg(){return this.m_msgList.length>0}"
    t = restored_text(base + "67313_GetActivePauseReasonsStr.method.js")
    assert "${r[l]}(${l})" in t and 'return"none"' in t
    t = restored_text(base + "67313_SetReconnectSvrMsgAction.method.js")
    assert "C.u.assert(this.IsPaused())" in t and "this.m_onSvrReconnectInfoAction=o" in t and "this.m_msgListAfterReconnect.clear()" in t
    t = restored_text(base + "67313_ClearReconnectSvrMsgAction.method.js")
    assert "this.m_onSvrReconnectInfoAction=null,this.m_msgListAfterReconnect.clear()" in t
    t = restored_text(base + "67313_OnLeaveRoom.method.js")
    assert 'this.Reset("OnLeaveRoom",!1)' in t and "this.ClearReconnectSvrMsgAction()" in t and "this.m_isLeavingRoom=!0" in t


@test("reconnect_chain_restored")
def _():
    base = "methods/reconnect/"
    t = restored_text(base + "25143_OnGameSvrReconnectInfo.method.js")
    assert "GameSvrMsgDispatcher.IsPaused=${Oe.c.Instance.IsPaused()}" in t
    assert "this.m_pendingReconnectLoginAction=null" in t and "Oe.c.Instance.ClearReconnectSvrMsgAction()" in t
    assert "this.TryDealOrCacheLoginGameSvrRspInfo(Ye)" in t
    t = restored_text(base + "25143_TryDealOrCacheLoginGameSvrRspInfo.method.js")
    assert "Oe.c.Instance.IsPaused()?a.V.Instance.IsCurGameStage()?Oe.c.Instance.SetReconnectSvrMsgAction(Se)" in t
    assert "OnEnterRoomEnd(Ye,de,ze.shServerID,Number(z.RoomID),z.PlayerID,z.SceneID,z)" in t
    t = restored_text(base + "25143_OnEnterRoomDirectEnd.method.js")
    assert "Oe.c.Instance.ClearReconnectSvrMsgAction()" in t and "y.H.Instance.emit(25004,z)" in t
    assert "this.TryDealOrCacheLoginGameSvrRspInfo(Ye)" in t
    t = restored_text(base + "25143_OnMainsvrInfo.method.js")
    assert "if(this.m_pendingReconnectLoginAction!=null)" in t and "this.m_pendingReconnectLoginAction=null,Be()" in t
    t = restored_text(base + "25143_OnLeaveRoomEnd.method.js")
    assert "this.m_pendingReconnectLoginAction=null" in t and "Oe.c.Instance.OnGameSvrMsg(109087,Ye,void 0)" in t
    t = restored_text(base + "25143_OnEnterRoomEnd.method.js")
    assert "Oe.c.Instance.PauseForever(Oe.n.LoadModuleBySceneID)" in t
    assert "finally{Oe.c.Instance.Resume(Oe.n.LoadModuleBySceneID)}" in t
    assert 'Oe.c.Instance.Reset("OnEnterRoomEnd",!1)' in t
    assert "this.m_pendingReconnectLoginAction=()=>{qe(),gt()}" in t
    assert "h.X7.Instance.RequestMainsvrInfo()" in t


@test("pause_forever_callers_restored")
def _():
    base = "methods/pause_forever/"
    t = restored_text(base + "91761_OnResult.method.js")
    assert t.startswith("OnResult(){var Oe;l.c.Instance.PauseForever(l.n.ShowResult);")
    assert "OnResultAnimEnd" in t
    assert restored_text(base + "33455_DoPause.method.js") == \
        "DoPause(){r.c.Instance.IsPauseBy(r.n.TranningGuide)||r.c.Instance.PauseForever(r.n.TranningGuide)}"
    assert restored_text(base + "33455_DoResume.method.js") == \
        "DoResume(){r.c.Instance.IsPauseBy(r.n.TranningGuide)&&r.c.Instance.Resume(r.n.TranningGuide)}"
    assert restored_text(base + "21920_PauseServerMsg_static.method.js") == \
        "PauseServerMsg(){Mn.m_msgPaused||l.c.Instance.IsPauseBy(l.n.TranningGuide)||(l.c.Instance.PauseForever(l.n.TranningGuide),Mn.m_msgPaused=!0)}"
    assert restored_text(base + "21920_ResumeServerMsg_static.method.js") == \
        "ResumeServerMsg(){Mn.m_msgPaused&&(Mn.m_msgPaused=!1,l.c.Instance.IsPauseBy(l.n.TranningGuide)&&l.c.Instance.Resume(l.n.TranningGuide))}"
    assert restored_text(base + "21920_PauseServerMsg_instance.method.js") == \
        "PauseServerMsg(){this.m_msgPaused||l.c.Instance.IsPauseBy(l.n.TranningGuide)||(l.c.Instance.PauseForever(l.n.TranningGuide),this.m_msgPaused=!0)}"
    assert restored_text(base + "21920_ResumeServerMsg_instance.method.js") == \
        "ResumeServerMsg(){this.m_msgPaused&&(this.m_msgPaused=!1,l.c.Instance.Resume(l.n.TranningGuide))}"


@test("pause_resume_chain_csv_consistent")
def _():
    rows = read_csv("Stage227_Pause_Resume_Chain.csv")
    assert len(rows) == 17, len(rows)
    ids = [r["chain_id"] for r in rows]
    assert ids == ["C-%02d" % i for i in range(1, 18)]
    kinds = {r["kind"] for r in rows}
    assert {"pause_forever_caller", "reconnect_set", "reconnect_clear", "reconnect_record", "leave_guard"} <= kinds
    for r in rows:
        ref = r["restored_ref"]
        if ref.startswith("restored/"):
            assert (KIT / ref).exists(), "missing " + ref
    # pause reason values referenced in chain CSV
    text = (ANALYSIS / "Stage227_Pause_Resume_Chain.csv").read_text(encoding="utf-8-sig")
    for s in ("LoadModuleBySceneID=280", "ShowResult=25", "LoadGameRes=144", "TranningGuide=13"):
        assert s in text, s


@test("dispatcher_state_facts_counted")
def _():
    core = R24.read_text(R.DEFAULT_EXTRACTED / R.CORE)
    facts = {r["fact_id"]: r for r in read_csv("Stage227_Dispatcher_State_Facts.csv")}
    assert list(facts) == ["F-%02d" % i for i in range(1, 14)]
    assert facts["F-01"]["value"] == "379"
    assert facts["F-02"]["value"] == "8"
    assert facts["F-03"]["value"] == "total=7, external=6"
    assert facts["F-04"]["value"] == "Pause=17, PauseForTime=4, ForceResume=3"
    assert facts["F-05"]["value"] == "28"
    assert facts["F-06"]["value"] == "IsPauseBy=9, IsPaused=5, HasPendingHoldableMsg=1"
    assert facts["F-07"]["value"] == str(core.count("SetReconnectSvrMsgAction(")) == "2"
    assert facts["F-08"]["value"] == str(core.count("ClearReconnectSvrMsgAction(")) == "4"
    assert facts["F-09"]["value"] == str(core.count("TryRecordMsgAfterReconnect(")) == "2"
    assert facts["F-10"]["value"] == str(core.count("m_isLeavingRoom")) == "4"
    assert facts["F-11"]["value"] == str(core.count("OnLeaveRoom(")) == "2"
    assert facts["F-12"]["value"] == str(core.count("IsPauseMsgCrossStageGameResult")) == "7"
    assert facts["F-13"]["value"] == str(core.count("m_pendingReconnectLoginAction")) == "9"
    assert core.count("PauseForever(") == 7
    assert "ShowResult=25" in facts["F-01"]["evidence"] and "LoadGameRes=144" in facts["F-01"]["evidence"]
    assert "TranningGuide=13" in facts["F-01"]["evidence"] and "LoadModuleBySceneID=280" in facts["F-01"]["evidence"]
    assert "LoadModuleBySceneID(280)" in facts["F-02"]["evidence"]
    # verify alias-resolved call counts recomputed by the tool helper
    rng = {m: (s, e) for m, s, e in R24.module_index(core)}
    assert R.alias_calls(core, rng, "Pause")["total"] == 17
    assert R.alias_calls(core, rng, "PauseForTime")["total"] == 4
    assert R.alias_calls(core, rng, "ForceResume")["total"] == 3
    assert R.alias_calls(core, rng, "Resume")["total"] == 28
    assert R.alias_calls(core, rng, "IsPauseBy")["total"] == 9
    assert R.alias_calls(core, rng, "IsPaused")["total"] == 5
    assert R.alias_calls(core, rng, "HasPendingHoldableMsg")["total"] == 1
    assert R.alias_calls(core, rng, "PauseForever")["total"] == 6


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
    assert sha256_file(s / "stage225_kit/analysis/stage225/Stage225_Progress_Report.md") == \
        "5dcb0980e8d9ffe886717053190c99cb45e9b5a85f7fa867339ee98ee3bc543e"
    assert sha256_file(s / "stage225_kit/analysis/stage225/Stage225_Source_Index.csv") == \
        "40d32e8de9614a7c708c794b98a52d7a505820a571e820d9bd166bcdb804a1ac"
    assert sha256_file(s / "stage226_kit/analysis/stage226/Stage226_Progress_Report.md") == \
        "3fb4644ab760a75006e10a5c28c7e5325c6ea15f876cecf2ac4a01faa6055520"
    assert sha256_file(s / "stage226_kit/analysis/stage226/Stage226_Source_Index.csv") == \
        "d0ee0f7bdd4994c16700246f4795ddb22c07e3df66e48348e3c870882ae11b1c"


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
            "schema": "stage227.tool_selftest.v1", "stage": 227,
            "generated_at_utc": _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "tests_total": len(RESULTS), "tests_passed": passed, "tests_failed": failed, "results": RESULTS,
        }, ensure_ascii=False, indent=2), encoding="utf-8")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
