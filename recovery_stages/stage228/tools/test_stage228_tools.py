#!/usr/bin/env python3
"""Self-tests for Stage228 gameplay Pause/Resume caller restoration kit (static, read-only)."""
from __future__ import annotations

import argparse
import csv
import datetime as _dt
import hashlib
import importlib.util
import json
import subprocess
import tempfile
from collections import Counter
from pathlib import Path

KIT = Path(__file__).resolve().parent.parent
TOOLS = KIT / "tools"
ANALYSIS = KIT / "analysis" / "stage228"
RESTORED = KIT / "restored"

spec = importlib.util.spec_from_file_location("stage228_restore", str(TOOLS / "stage228_restore.py"))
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
    rows = read_csv("Stage228_Source_Index.csv")
    assert len(rows) == 38, len(rows)
    assert sum(int(r["length"]) for r in rows) == 23110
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
    for r in read_csv("Stage228_Source_Index.csv"):
        p = KIT / r["restored_path"]
        text = p.read_text(encoding="utf-8")
        code = "class __C {\n" + text + "\n}\n"
        with tempfile.TemporaryDirectory() as td:
            probe = Path(td) / "probe.js"
            probe.write_text(code, encoding="utf-8")
            rr = subprocess.run(["node", "--check", str(probe)], capture_output=True, text=True)
            assert rr.returncode == 0, "%s: %s" % (r["restored_path"], (rr.stderr or "")[:300])
        checked += 1
    assert checked == 38, checked


@test("give_card_pipeline_and_anim_callers_restored")
def _():
    base = "methods/gameplay/"
    assert restored_text(base + "80630_execute_HoldMessageOp.method.js") == \
        'execute(d){return e.I.Info("HoldMessageOp: pause message queue"),b.c.Instance.Pause(b.n.GiveCardPipelineHold),f.F.CONTINUE}'
    assert restored_text(base + "80630_execute_ReleaseMessageOp.method.js") == \
        'execute(d){return e.I.Info(`ReleaseMessageOp[${this.slotName}]: resume message queue`),b.c.Instance.IsPauseBy(b.n.GiveCardPipelineHold)&&b.c.Instance.Resume(b.n.GiveCardPipelineHold),f.F.CONTINUE}'
    assert restored_text(base + "74326_ResumeMsg.method.js") == "ResumeMsg(){r.c.Instance.Resume(r.n.GiveCardAnim)}"
    assert restored_text(base + "29820_OnEventStageAssetsReady.method.js") == \
        "OnEventStageAssetsReady(){y.V.Instance.IsCurPlayingStage()&&(D.n.ResumeCameraRender(),e.S.WaitTime(1,()=>{G.c.Instance.Resume(G.n.TransitionAni)}))}"
    assert restored_text(base + "23427_safeReleaseMessageQueue.method.js") == \
        'safeReleaseMessageQueue(){C.c.Instance.IsPauseBy(C.n.GiveCardPipelineHold)&&(e.I.Info("GiveCardPipeline.safeReleaseMessageQueue: releasing held message queue"),C.c.Instance.Resume(C.n.GiveCardPipelineHold))}'
    t = restored_text(base + "74326_BeforeAnim.method.js")
    assert "r.c.Instance.Pause(r.n.GiveCardAnim,8e3,E=>{this.AfterAnim(v,E)})" in t
    t = restored_text(base + "73544_OnEventDealCard.method.js")
    assert "Pause(a.n.DealCardAnim)" in t and "Resume(a.n.DealCardAnim)" in t
    for fn in ("73544_OnEventDealOneCard.method.js", "73544_OnEventDealOneCardToAllSerially.method.js"):
        t = restored_text(base + fn)
        assert "Pause(a.n.DealCardAnim)" in t and "Resume(a.n.DealCardAnim)" in t
    assert "Resume(a.n.DealCardAnim)" in restored_text(base + "73544_dispose.method.js")
    t = restored_text(base + "43092_PlayInsertSelf.method.js")
    assert "Pause(f.n.BottomCardInsertHandAnim)" in t and "Resume(f.n.BottomCardInsertHandAnim)" in t
    t = restored_text(base + "48755_PlayCardTypeAnim.method.js")
    assert "IsPauseBy($e.n.GiveCardAnim)" in t and "Pause($e.n.GiveCardAnim)" in t and "Resume($e.n.GiveCardAnim)" in t
    t = restored_text(base + "630_OnEventNotifyMultiUpResult.method.js")
    assert "Pause(l.n.MultiUpEnd)" in t and "Resume(l.n.MultiUpEnd)" in t and "C.S.WaitTime(2," in t
    t = restored_text(base + "6874_PauseMsgIfAllPlayerDone.method.js")
    assert "d.c.Instance.PauseForTime(d.n.BeforeOrderResult,500)" in t
    t = restored_text(base + "6874_OnEventOrderResultRsp.method.js")
    assert "T.Kv.OrderResultPauseTimeMS!=0&&d.c.Instance.PauseForTime(d.n.OnOrderResult,T.Kv.OrderResultPauseTimeMS)" in t
    t = restored_text(base + "6874_ShowOrderResult.method.js")
    assert "Pause(d.n.OrderResult)" in t and "Resume(d.n.OrderResult)" in t
    t = restored_text(base + "62995_OnEventNotifySelectBeneathResult.method.js")
    assert "G.c.Instance.PauseForTime(G.n.OnNotifySelectBeneathResult,h)" in t and "SelectBeneathViewChair==0?2e3:3e3" in t
    t = restored_text(base + "11557_OnEventNofityUIShowWild.method.js")
    assert "Pause(u.n.DelayShowWildCard)" in t and "Resume(u.n.DelayShowWildCard)" in t
    t = restored_text(base + "16155_EnterRoomSuccessImpl.method.js")
    assert "Pause(i.n.LoadStageResDownload)" in t
    t = restored_text(base + "95795_OnEventPreEnterRoom.method.js")
    assert "Pause(d.n.InRoomLoadAvatar)" in t
    t = restored_text(base + "95795_FinishWaitForUserEnter.method.js")
    assert "Resume(d.n.InRoomLoadAvatar)" in t
    t = restored_text(base + "86939_InitCommonSettings.method.js")
    assert "Resume(b.n.LoadStageResDownload)" in t
    t = restored_text(base + "38927_ShowMultiValue.method.js")
    assert "Pause(r.n.MultiUpAnim" in t and "Resume(r.n.MultiUpAnim)" in t
    t = restored_text(base + "82602_PlayShowBottomCrdAnim.method.js")
    assert "Pause(f.n.BottomCardsRotationAnim,3e3)" in t
    assert restored_text(base + "82602_ResumeRotationAnimHold.method.js") == \
        "ResumeRotationAnimHold(){this.m_pausedForRotationAnim&&(this.m_pausedForRotationAnim=!1,f.c.Instance.Resume(f.n.BottomCardsRotationAnim))}"
    for fn in ("63415_PlayAnim.method.js", "77073_PlayAnim.method.js"):
        t = restored_text(base + fn)
        assert "Pause(f.n.RunFastOrderAnim)" in t
    for fn in ("63415_PlayTipsAnim.method.js", "77073_PlayTipsAnim.method.js"):
        t = restored_text(base + fn)
        assert "Resume(f.n.RunFastOrderAnim)" in t
    t = restored_text(base + "21920_OnEventTSDKStartGame.method.js")
    assert "PauseForTime(l.n.MjpGameStart,Number(1e3*pe))" in t


@test("force_resume_and_state_probe_callers_restored")
def _():
    base = "methods/gameplay/"
    assert restored_text(base + "16155_LeaveRoomForChangeScene.method.js") == \
        'LeaveRoomForChangeScene(){i.c.Instance.ForceResume("ServiceRoomHelper.LeaveRoom"),Lt.D.LeaveRoom()}'
    t = restored_text(base + "69641_SendGameSoMsg.method.js")
    assert 'D.c.Instance.IsPaused()&&this.m_context.m_bSendMsgWithForceResume&&D.c.Instance.ForceResume("PbGameSvrSimulatorBase SendGameSoMsg")' in t
    t = restored_text(base + "84129_UILeaveRoomHoldService.method.js")
    assert 'k.c.Instance.ForceResume("UILeaveRoomHoldService")' in t
    t = restored_text(base + "70327_OnGiveCardTimeupCommon.method.js")
    assert "Ge.c.Instance.IsPaused()&&Ge.c.Instance.HasPendingHoldableMsg()&&c.F.IsFightMode(c.F.GetPlayModeBySceneID($e.n.SceneID))" in t
    assert "GetActivePauseReasonsStr()" in t
    t = restored_text("methods/playback/65533_Next.method.js")
    assert '!b.c.Instance.IsPaused()||a?(super.Next(),C.I.Info("PlayBack, SuperNext"))' in t
    assert "r.m_bSendMsgWithForceResume=!0" in t and "this.Resume()" in t
    t = restored_text("methods/reconnect_extra/43213_LeaveRoom.method.js")
    assert "u.c.Instance.OnLeaveRoom();let c=a.n.LeaveRoom()" in t
    assert "c==123070027&&(a.n.CancelEnterRoom(),C.S.WaitForFrames(1,()=>{" in t and "OnLeaveRoomEnd(0,null)" in t
    t = restored_text("methods/reconnect_extra/25143_OnEnterRoomByQuickEnd.method.js")
    assert "this.m_sceneIdIfLockState=!1,this.m_pendingReconnectLoginAction=null" in t
    assert "y.H.Instance.emit(25004,z)" in t


@test("call_map_matches_channels_and_reasons")
def _():
    rows = read_csv("Stage228_Pause_Resume_Call_Map.csv")
    assert len(rows) == 53, len(rows)
    assert [r["call_id"] for r in rows] == ["D-%02d" % i for i in range(1, 54)]
    ch = Counter(r["channel"] for r in rows)
    assert ch["Pause"] == 16 and ch["Resume"] == 19 and ch["PauseForTime"] == 4
    assert ch["IsPauseBy"] == 4 and ch["IsPaused"] == 3 and ch["HasPendingHoldableMsg"] == 1
    assert ch["ForceResume"] == 3 and ch["GetActivePauseReasonsStr"] == 1 and ch["OnLeaveRoom"] == 1
    assert ch["state_clear"] == 1 and ch["PauseForever"] == 0
    by_id = {r["call_id"]: r for r in rows}
    expect = {
        "D-04": ("Pause", "GiveCardPipelineHold", "364"),
        "D-09": ("Pause", "GiveCardAnim", "30"),
        "D-11": ("Resume", "DealCardAnim", "20"),
        "D-18": ("Pause", "BottomCardInsertHandAnim", "21"),
        "D-23": ("Pause", "MultiUpEnd", "22"),
        "D-25": ("PauseForTime", "BeforeOrderResult", "23"),
        "D-26": ("PauseForTime", "OnOrderResult", "39"),
        "D-27": ("Pause", "OrderResult", "24"),
        "D-29": ("PauseForTime", "OnNotifySelectBeneathResult", "27"),
        "D-30": ("Pause", "DelayShowWildCard", "1"),
        "D-33": ("Pause", "LoadStageResDownload", "372"),
        "D-35": ("Resume", "TransitionAni", "32"),
        "D-36": ("Resume", "InRoomLoadAvatar", "35"),
        "D-39": ("Pause", "MultiUpAnim", "34"),
        "D-41": ("Resume", "BottomCardsRotationAnim", "36"),
        "D-43": ("Resume", "RunFastOrderAnim", "28"),
        "D-50": ("PauseForTime", "MjpGameStart", "92"),
        "D-53": ("state_clear", "m_pendingReconnectLoginAction", ""),
    }
    for cid, (c, rn, rv) in expect.items():
        assert by_id[cid]["channel"] == c, (cid, by_id[cid]["channel"])
        assert by_id[cid]["reason_name"] == rn, (cid, by_id[cid]["reason_name"])
        assert by_id[cid]["reason_value"] == rv, (cid, by_id[cid]["reason_value"])
    for r in rows:
        assert (KIT / r["restored_ref"]).exists(), "missing " + r["restored_ref"]
    # reason values must match module 67313 enum
    core = R24.read_text(R.DEFAULT_EXTRACTED / R.CORE)
    rng = {m: (s, e) for m, s, e in R24.module_index(core)}
    rmap = R.build_reason_map(core[rng[67313][0]:rng[67313][1]])
    for r in rows:
        if r["reason_name"] and r["reason_value"]:
            assert str(rmap[r["reason_name"]]) == r["reason_value"], r["call_id"]
    assert len(rmap) == 379


@test("all_state_channel_callers_now_covered")
def _():
    # Stage228 counts + prior-stage counts must equal Stage227 alias-resolved totals
    rows = read_csv("Stage228_Pause_Resume_Call_Map.csv")
    ch = Counter(r["channel"] for r in rows)
    assert ch["Pause"] + 1 == 17          # +1 Stage226 82924 RequestStartGame
    assert ch["Resume"] + 9 == 28         # +9: Stage224 7639(1); Stage226 95795/4700/10656/86944(4); Stage227 33455 DoResume(1), 25143 OnEnterRoomEnd(1), 21920 x2(2)
    assert ch["PauseForTime"] == 4
    assert ch["IsPauseBy"] + 5 == 9       # +5: Stage227 33455 x2, 21920 x3
    assert ch["IsPaused"] + 2 == 5        # +2: Stage227 25143 x2
    assert ch["HasPendingHoldableMsg"] == 1
    assert ch["ForceResume"] == 3
    assert ch["GetActivePauseReasonsStr"] == 1
    assert ch["OnLeaveRoom"] == 1
    # cross-check prior-stage Source Index files contain the referenced method starts
    def has(idx, mid, start):
        p = R24.SCRATCH / idx
        with open(p, encoding="utf-8-sig", newline="") as f:
            return any(int(r["module_id"]) == mid and int(r["start"]) == start for r in csv.DictReader(f))
    assert has("stage226_kit/analysis/stage226/Stage226_Source_Index.csv", 82924, 46740)
    assert has("stage224_kit/analysis/stage224/Stage224_Source_Index.csv", 7639, 1185493)
    for mid, st in ((95795, 1199134), (10656, 1261244), (86944, 1262323), (4700, 1708552)):
        assert has("stage226_kit/analysis/stage226/Stage226_Source_Index.csv", mid, st)
    for mid, st in ((33455, 1272790), (25143, 659952), (21920, 4222725), (21920, 4222873), (21920, 4227656), (21920, 4227801)):
        assert has("stage227_kit/analysis/stage227/Stage227_Source_Index.csv", mid, st)
    assert has("stage227_kit/analysis/stage227/Stage227_Source_Index.csv", 33455, 1272890)


@test("stage228_facts_counted")
def _():
    core = R24.read_text(R.DEFAULT_EXTRACTED / R.CORE)
    facts = {r["fact_id"]: r for r in read_csv("Stage228_State_Call_Facts.csv")}
    assert list(facts) == ["F-%02d" % i for i in range(1, 11)]
    assert facts["F-01"]["value"] == "38"
    assert facts["F-02"]["value"] == "52"
    assert facts["F-03"]["value"] == "35 (Stage227 report said 43)"
    assert facts["F-04"]["value"] == "3"
    assert facts["F-05"]["value"] == "2 total (67313 def + 1 caller)"
    assert facts["F-06"]["value"] == "364"
    assert facts["F-07"]["value"] == "1"
    assert facts["F-08"]["value"] == "5"
    assert facts["F-09"]["value"] == "2285B"
    assert facts["F-10"]["value"] == "17"
    assert "GiveCardAnim=30(x" in facts["F-10"]["evidence"]
    assert core.count("GiveCardPipelineHold") >= 6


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
    assert sha256_file(s / "stage227_kit/analysis/stage227/Stage227_Progress_Report.md") == \
        "914d035e4863475e4c28e7dac0f61b9d09005b1f837cccd94580800fabf2c258"
    assert sha256_file(s / "stage227_kit/analysis/stage227/Stage227_Source_Index.csv") == \
        "7ef149052c914150bfc07aef8fb8d7486e0fb9365ff9515c320de1b7957ef380"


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
            "schema": "stage228.tool_selftest.v1", "stage": 228,
            "generated_at_utc": _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "tests_total": len(RESULTS), "tests_passed": passed, "tests_failed": failed, "results": RESULTS,
        }, ensure_ascii=False, indent=2), encoding="utf-8")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
