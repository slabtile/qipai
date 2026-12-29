#!/usr/bin/env python3
"""Self-tests for Stage226 dispatcher auxiliary restoration kit (static, read-only)."""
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
ANALYSIS = KIT / "analysis" / "stage226"
RESTORED = KIT / "restored"

spec = importlib.util.spec_from_file_location("stage226_restore", str(TOOLS / "stage226_restore.py"))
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
    assert sha256_file(R.DEFAULT_EXTRACTED / R.FRAMEWORK) == \
        "6e4636e1a19f08de3e0d9b745e5791af0beb74002f44d04a799a8fd81c0fa115"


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
    rows = read_csv("Stage226_Source_Index.csv")
    assert len(rows) == 20, len(rows)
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
    for r in read_csv("Stage226_Source_Index.csv"):
        p = KIT / r["restored_path"]
        text = p.read_text(encoding="utf-8")
        if r["category"] == "module":
            code = "const __M = {\n" + text + "\n};\n"
        elif r["category"] == "function":
            code = text + "\n"
        else:
            code = "class __C {\n" + text + "\n}\n"
        with tempfile.TemporaryDirectory() as td:
            probe = Path(td) / "probe.js"
            probe.write_text(code, encoding="utf-8")
            rr = subprocess.run(["node", "--check", str(probe)], capture_output=True, text=True)
            assert rr.returncode == 0, "%s: %s" % (r["restored_path"], (rr.stderr or "")[:300])
        checked += 1
    assert checked == 20, checked


@test("pause_forever_constant_restored")
def _():
    mod = restored_text("modules/module_69584_FrameworkConstants.module.js")
    assert "mm:()=>n" in mod and "n=2147483647" in mod
    assert "rC:()=>A" in mod and "A=4294967295" in mod
    assert "y$:()=>_" in mod and "_=-2147483648" in mod
    core = R24.read_text(R.DEFAULT_EXTRACTED / R.CORE)
    rng = {m: (s, e) for m, s, e in R24.module_index(core)}
    m67313 = core[rng[67313][0]:rng[67313][1]]
    assert "G=t(69584)" in m67313
    assert "u.PAUSE_FOREVER=G.mm" in m67313
    assert "o==r.LoadGameRes" in core
    assert "l>=0&&l<u.PAUSE_FOREVER" in core


@test("game_event_room_notify_codec_restored")
def _():
    ke = restored_text("functions/codec/22036_GameEvent_default.function.js")
    assert ke == "function Ke(){return{EventID:0,PlayerID:0,RoomID:0,TableID:0,SeatID:0,OtherInfoNum:0,OtherInfo:[]}}"
    ge = restored_text("functions/codec/22036_GameEvent_normalize.function.js")
    for f in ("EventID", "PlayerID", "RoomID", "TableID", "SeatID", "OtherInfoNum", "OtherInfo"):
        assert "he.%s=" % f in ge or "he.%s=" % f in ge
    assert "Ke()" in ge and "map(At=>(0,G.NF)(At))" in ge
    de = restored_text("functions/codec/22036_RoomNotify_default.function.js")
    assert de == "function $e(){return{GameEventNum:0,GameEvent:[]}}"
    kto = restored_text("functions/codec/22036_kTo_RoomNotify_create.function.js")
    assert "$e()" in kto and "Ge(J)" in kto and "he.GameEventNum" in kto
    o3l = restored_text("functions/codec/22036_o3l_GameEvent_create.function.js")
    assert o3l == "function ne(Pt){return Ge(Pt!=null?Pt:{})}"
    enc = restored_text("functions/codec/22036_GpH_RoomNotify_encode.function.js")
    assert "he.uint32(8).int32(Pt.GameEventNum)" in enc
    for tag in (8, 16, 24, 32, 40, 48, 58):
        assert "re.uint32(%d)" % tag in enc, tag
    assert "he.uint32(18)" in enc
    dec = restored_text("functions/codec/22036_Kfd_RoomNotify_decode.function.js")
    assert "case 1:if(J!==8)break;re.GameEventNum=O.int32()" in dec
    assert "case 2:if(J!==18)break;re.GameEvent.push(" in dec
    for case, tag in ((1, 8), (2, 16), (3, 24), (4, 32), (5, 40), (6, 48)):
        assert "case %d:if(N!==%d)break;" % (case, tag) in dec, case
    assert "case 7:if(N!==58)break;" in dec and "(0,G.SI)(Mt,Mt.uint32())" in dec
    oi = restored_text("modules/module_1584_OtherInfoCodec.module.js")
    assert "NF:()=>f,OX:()=>b,SI:()=>D,aM:()=>G" in oi
    assert "m.Type!==0&&h.uint32(8).int32(m.Type)" in oi
    assert "m.Len!==0&&h.uint32(16).int32(m.Len)" in oi
    assert "Value!==void 0&&(0,C.gMK)(m.Value,h.uint32(26).fork()).ldelim()" in oi
    assert "case 1:if(a!==8)break;u.Type=r.int32()" in oi
    assert "case 2:if(a!==16)break;u.Len=r.int32()" in oi
    assert "case 3:if(a!==26)break;u.Value=(0,C.kCg)(r,r.uint32())" in oi
    assert "h.Value=m.Value!==void 0&&m.Value!==null?(0,C.V4p)(m.Value):void 0" in oi


@test("whitelist_callers_restored")
def _():
    base = "methods/whitelist/AddNonHoldMsgWhitelist/"
    expect = {
        "82924_RequestStartGame": ("AddNonHoldMsgWhitelist(109084,!1)", "RemoveNonHoldMsgWhitelist(109084)", "Reset(g)"),
        "52549_OnEventEnterRoomSuccess": ("AddNonHoldMsgWhitelist(67,!0)",),
        "45058_OnEventEnterRoomSuccess": ("AddNonHoldMsgWhitelist(2300,!0)",),
        "13288_OnEventEnterRoomSuccess": ("AddNonHoldMsgWhitelist(109088,!1)", "IsNewSimulator"),
        "94753_OnEventEnterRoomSuccess": ("AddNonHoldMsgWhitelist(64,!0)",),
        "71349_OnEventEnterRoomSuccess": ("AddNonHoldMsgWhitelist(109083,!1)",),
        "90_OnEventNotifyTrainRoomStatus": ("AddNonHoldMsgWhitelist(2033,!0)", "notifyTrainRoomStatusTv"),
    }
    for slug, needles in expect.items():
        text = restored_text(base + slug + ".method.js")
        for nd in needles:
            assert nd in text, (slug, nd)
    whitelist_removes = [p for p in (RESTORED / base).glob("*RemoveNonHoldMsgWhitelist*")]
    assert whitelist_removes == [], whitelist_removes
    # RemoveNonHoldMsgWhitelist only occurs inside the same RequestStartGame method
    req = restored_text(base + "82924_RequestStartGame.method.js")
    assert req.count("RemoveNonHoldMsgWhitelist(") == 1


@test("resume_callers_restored")
def _():
    base = "methods/resume/TryDispatchMsgSync/"
    a = restored_text(base + "95795_AutoStartGame.method.js")
    assert "IsPauseMsgCrossStageGameResult" in a and "Resume(d.n.ShowResult)" in a and "TryDispatchMsgSync()" in a
    assert "ShouldHoldAutoStart()" in a and "DoStartGameRequest" in a
    b = restored_text(base + "4700_AutoStartGame.method.js")
    assert "IsPauseMsgCrossStageGameResult" in b and "Resume(u.n.ShowResult)" in b and "TryDispatchMsgSync()" in b
    assert "DoStartGameRequest" in b
    for slug, mod in (("10656_dispose", "b"), ("86944_dispose", "f")):
        d = restored_text(base + slug + ".method.js")
        assert "IsPauseMsgCrossStageGameResult||(" in d
        assert "%s.c.Instance.Resume(%s.n.ShowResult)" % (mod, mod) in d
        assert "%s.c.Instance.TryDispatchMsgSync()" % mod in d
        assert "ReleaseOthersAvatarIfLeave()" in d and "super.dispose()" in d


@test("dispatcher_aux_facts_counted")
def _():
    core = R24.read_text(R.DEFAULT_EXTRACTED / R.CORE)
    facts = {r["fact_id"]: r for r in read_csv("Stage226_Dispatcher_Aux_Facts.csv")}
    assert list(facts) == ["F-01", "F-02", "F-03", "F-04", "F-05", "F-06", "F-07", "F-08", "F-09", "F-10"]
    assert facts["F-01"]["value"] == "2147483647"
    assert int(facts["F-02"]["value"]) == core.count("AddSplitMsg(") == 10
    assert int(facts["F-03"]["value"]) == core.count("AddSplitMsgHandler(") == 1
    on_split_impl = len(re.findall(r"(?<![A-Za-z0-9_$.])OnSplitMsg\s*\([^)]*\)\s*\{", core))
    assert facts["F-04"]["value"] == "refs=%d, impls=%d" % (core.count("OnSplitMsg("), on_split_impl)
    assert on_split_impl == 0 and core.count("OnSplitMsg(") == 1
    assert int(facts["F-05"]["value"]) == core.count("AddNonHoldMsgWhitelist(") == 8
    assert int(facts["F-06"]["value"]) == core.count("SetReconnectSvrMsgAction(") == 2
    assert int(facts["F-07"]["value"]) == core.count("TryDispatchMsgSync(") == 5
    assert facts["F-08"]["value"] == "7"
    assert facts["F-09"]["value"] == "kTo=rt, o3l=ne"
    assert facts["F-10"]["value"] == "Type(1/8), Len(2/16), Value(3/26)"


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
            "schema": "stage226.tool_selftest.v1", "stage": 226,
            "generated_at_utc": _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "tests_total": len(RESULTS), "tests_passed": passed, "tests_failed": failed, "results": RESULTS,
        }, ensure_ascii=False, indent=2), encoding="utf-8")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
