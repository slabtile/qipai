#!/usr/bin/env python3
"""Self-tests for Stage229 OnRoomNotify handler + slot hold reason + Value default kit (static, read-only)."""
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
ANALYSIS = KIT / "analysis" / "stage229"
RESTORED = KIT / "restored"

spec = importlib.util.spec_from_file_location("stage229_restore", str(TOOLS / "stage229_restore.py"))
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
    return (KIT / "restored" / rel).read_text(encoding="utf-8")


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
    rows = read_csv("Stage229_Source_Index.csv")
    assert len(rows) == 20, len(rows)
    assert sum(int(r["length"]) for r in rows) == 6029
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
    for r in read_csv("Stage229_Source_Index.csv"):
        p = KIT / r["restored_path"]
        text = p.read_text(encoding="utf-8")
        cat = r["category"]
        if cat == "method":
            code = "class __C {\n" + text + "\n}\n"
        elif cat == "data":
            code = text + ";\n"
        else:
            code = text + "\n"
        with tempfile.TemporaryDirectory() as td:
            probe = Path(td) / "probe.js"
            probe.write_text(code, encoding="utf-8")
            rr = subprocess.run(["node", "--check", str(probe)], capture_output=True, text=True)
            assert rr.returncode == 0, "%s: %s" % (r["restored_path"], (rr.stderr or "")[:300])
        checked += 1
    assert checked == 20, checked


@test("room_notify_case_handlers_restored")
def _():
    base = "methods/room_notify/"
    assert restored_text(base + "25143_OnOtherSitdown.method.js") == \
        "OnOtherSitdown(z,Se){r.H.LogProtocol(Se),z==0&&Se!=null&&this.DispatchTLVFromGameSvr(Se.OtherInfoNum,Se.OtherInfo)}"
    assert restored_text(base + "25143_OnOffLine.method.js") == "OnOffLine(z,Se){}"
    assert restored_text(base + "25143_OnRelogin.method.js") == "OnRelogin(z,Se){}"
    checks = {
        "25143_OnOtherReadyResult.method.js": ["Oe.c.Instance.OnGameSvrMsg(109083,Ye,void 0)", "Ye.ResultID=z", "Ye.PlayerID=Se.PlayerID"],
        "25143_OnGameEnd.method.js": ["Oe.c.Instance.OnGameSvrMsg(109086,Se,void 0)"],
        "25143_OnKicked.method.js": ["Ye.playerId=Se.PlayerID", "Ye.reasonId=0", "Oe.c.Instance.OnGameSvrMsg(109084,Ye,void 0)"],
        "25143_OnOtherStandUp.method.js": ["Type==10013", "ExitPlayerInfo", "Be.playerId=Se.PlayerID", "Be.reasonId=-1", "OnGameSvrMsg(109084,Be,void 0)"],
        "25143_OnMoneyChange.method.js": ["Type==10006", "PlayerMoneyChangeInfo", "Type==10058", "PlayerMoneyChangeInfoForGold", "SendMoneyChangeMsg(Se,Be,0)", "SendMoneyChangeMsg(Se,Be,1)"],
        "25143_OnAvatarChange.method.js": ["Type==10031", "PlayerAvatarChangeInfo", "ChangeAvatarFromNotify", "Xe.ViewChair==0"],
        "25143_OnAvatarTeamChange.method.js": ["y.H.Instance.emit(109422,Se)"],
        "25143_OnFriendRoomClose.method.js": ["y.H.Instance.emit(109106,Se)"],
        "25143_OnSocialTeamInfoChange.method.js": ["y.H.Instance.emit(109336,Se)"],
        "25143_OnPrivateRoomRenew.method.js": ["this.DispatchTLVFromGameSvr(Se.OtherInfoNum,Se.OtherInfo)", "y.H.Instance.emit(109107,Se)"],
        "25143_OnNotifyFriendRoomVote.method.js": ["y.H.Instance.emit(109402,Se)"],
        "25143_OnNotifyFriendRoomVoteResult.method.js": ["y.H.Instance.emit(109404,Se)"],
        "25143_OnNotifySocialTeamSyncInfo.method.js": ["y.H.Instance.emit(109440,Se)"],
        "25143_OnPrivateRoomNeedReEnter.method.js": ["GetTLVValueByType(10067", "NextSceneInfo", "NextSceneID", "emit(109110,ze)"],
    }
    for fn, needles in checks.items():
        t = restored_text(base + fn)
        for nd in needles:
            assert nd in t, (fn, nd)


@test("slot_hold_resolution_restored")
def _():
    r = restored_text("methods/slot_hold/36050_resolveHoldReason.method.js")
    assert r == "resolveHoldReason(d){var c;return(c=a.SLOT_HOLD_REASON_MAP[d])!=null?c:n.n.GiveCardAnim}"
    m = restored_text("data/36050_SLOT_HOLD_REASON_MAP.data.js")
    assert m.startswith("a.SLOT_HOLD_REASON_MAP={[r.k.WAIT_NVWA_SKILL_GIVE_ANIM]:n.n.HeroCardLianShiBuTianAnim,")
    assert m.endswith("[r.k.WAIT_XIXI_POISON]:n.n.FightSkillXiXiBianXingShiJi,[r.k.WAIT_XIAOQIAO_INFECT]:n.n.FightSkillXiaoQiao}")
    assert m.count("r.k.") == 8 and m.count("n.n.") == 8
    for s in ("[r.k.WAIT_ZHOUYU_FIRE_ANIM]:n.n.HeroCardChiKongLieYanAnim",
              "[r.k.WAIT_LIBAI_GIVE_ANIM]:n.n.HeroCardLiBaiLuoBiChengZhangAnim",
              "[r.k.WAIT_ZHOUYU_FINAL_CARDTYPE_ANIM]:n.n.HeroCardChiKongLieYanAnim",
              "[r.k.WAIT_NVWA_LIANSHI_ANIM]:n.n.HeroCardLianShiBuTianAnim"):
        assert s in m, s


@test("value_default_restored")
def _():
    t = restored_text("functions/codec/65333_Value_default__a.function.js")
    assert t.startswith("function _a(){return{AppointmentKey:void 0,CompeteBuffer:void 0,TDR2PBTClientInfo:void 0,")
    assert t.endswith("FarmTLVPBInfo:void 0,NextSceneInfo:void 0}}")
    assert t.count(":void 0") == 104
    for f in ("PlayerCountNormalItemChangeInfo:void 0", "UpdateTransparentInfo:void 0",
              "RelationRoomServerInfo:void 0", "NextSceneInfo:void 0", "PlayerDetailInfo:void 0"):
        assert f in t, f


@test("case_map_and_facts_counted")
def _():
    rows = read_csv("Stage229_OnRoomNotify_Case_Map.csv")
    assert len(rows) == 22, len(rows)
    labels = [r["case_label"] for r in rows]
    assert labels == ["3", "4", "5", "6", "7", "9", "10", "11", "12", "15", "20", "21", "22", "23", "24", "25",
                      "26-29", "30", "31", "32", "33-34", "35"]
    for r in rows:
        ref = r["restored_ref"]
        if ref.startswith("restored/"):
            assert (KIT / ref).exists(), "missing " + ref
        elif ref.startswith("stage225_kit/"):
            assert (R24.SCRATCH / ref).exists(), "missing " + ref
    facts = {r["fact_id"]: r for r in read_csv("Stage229_Case_Codec_Facts.csv")}
    assert list(facts) == ["F-%02d" % i for i in range(1, 11)]
    assert facts["F-01"]["value"] == "26"
    assert facts["F-02"]["value"] == "18 total (17 Stage229 + OnGameStart Stage225)"
    assert facts["F-03"]["value"] == "15->10007, 24->20014, 25->10060"
    assert facts["F-04"]["value"] == "10013, 10006, 10058, 10031, 10067"
    assert facts["F-05"]["value"] == "8"
    assert "WAIT_XIAOQIAO_INFECT->FightSkillXiaoQiao(75)" in facts["F-05"]["evidence"]
    assert "GiveCardAnim(30)" in facts["F-05"]["evidence"]
    assert facts["F-06"]["value"] == "(c=a.SLOT_HOLD_REASON_MAP[d])!=null?c:n.n.GiveCardAnim"
    assert facts["F-07"]["value"] == "104 fields, 2552 chars"
    assert facts["F-08"]["value"] == "gMK=Ba 52832, kCg=Ma 68333, V4p=$a 37126"
    assert facts["F-09"]["value"] == "2249 chars (Stage225)"
    assert facts["F-10"]["value"] == "20 slices / 6029 bytes"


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
    assert sha256_file(s / "stage228_kit/analysis/stage228/Stage228_Progress_Report.md") == \
        "6b8f1ce8af426cf16b7ed6c90fac1802d9093415263778073761d28ff37e23c9"
    assert sha256_file(s / "stage228_kit/analysis/stage228/Stage228_Source_Index.csv") == \
        "90a109f2b988dec1325401541a04db9aa9137fb2028b9596b121350b73cd8bff"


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
            "schema": "stage229.tool_selftest.v1", "stage": 229,
            "generated_at_utc": _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "tests_total": len(RESULTS), "tests_passed": passed, "tests_failed": failed, "results": RESULTS,
        }, ensure_ascii=False, indent=2), encoding="utf-8")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
