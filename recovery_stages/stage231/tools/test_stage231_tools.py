#!/usr/bin/env python3
"""Self-tests for Stage231 OtherInfo helper encoders + all-104 subfield table + decoder crosscheck kit."""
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
ANALYSIS = KIT / "analysis" / "stage231"
RESTORED = KIT / "restored"

spec = importlib.util.spec_from_file_location("stage231_restore", str(TOOLS / "stage231_restore.py"))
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


def read_csv(p: Path) -> list[dict]:
    with open(p, encoding="utf-8-sig", newline="") as f:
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
    rows = read_csv(ANALYSIS / "Stage231_Source_Index.csv")
    assert len(rows) == 8, len(rows)
    assert sum(int(r["length"]) for r in rows) == 2682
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
    for r in read_csv(ANALYSIS / "Stage231_Source_Index.csv"):
        p = KIT / r["restored_path"]
        text = p.read_text(encoding="utf-8")
        code = text + "\n"
        with tempfile.TemporaryDirectory() as td:
            probe = Path(td) / "probe.js"
            probe.write_text(code, encoding="utf-8")
            rr = subprocess.run(["node", "--check", str(probe)], capture_output=True, text=True)
            assert rr.returncode == 0, "%s: %s" % (r["restored_path"], (rr.stderr or "")[:300])
        checked += 1
    assert checked == 8, checked


@test("helper_encoders_restored")
def _():
    base = "functions/codec/"
    t = restored_text(base + "65333_AppointmentKeyEncoder_u.function.js")
    assert t == "function u(Pe,Qt=e.Writer.create()){return Pe.AppointmentKeyLen!==0&&Qt.uint32(8).int32(Pe.AppointmentKeyLen),Pe.AppointmentKey.length!==0&&Qt.uint32(18).bytes(Pe.AppointmentKey),Qt}"
    t = restored_text(base + "65333_GameMsgInfoEncoder_Et.function.js")
    assert t == "function Et(Pe,Qt=e.Writer.create()){return Pe.GameMsgInfoLen!==0&&Qt.uint32(8).int32(Pe.GameMsgInfoLen),Pe.GameMsgInfoBuffer.length!==0&&Qt.uint32(18).bytes(Pe.GameMsgInfoBuffer),Qt}"
    t = restored_text(base + "65333_ClientTransparentInfoEncoder_an.function.js")
    assert t == "function an(Pe,Qt=e.Writer.create()){return Pe.TransparentInfoLen!==0&&Qt.uint32(8).int32(Pe.TransparentInfoLen),Pe.TransparentInfo.length!==0&&Qt.uint32(18).bytes(Pe.TransparentInfo),Qt}"
    t = restored_text(base + "65333_ClientTransparentInfo3DEncoder_tn.function.js")
    assert t == "function tn(Pe,Qt=e.Writer.create()){return Pe.TransparentInfoLen!==0&&Qt.uint32(8).int32(Pe.TransparentInfoLen),Pe.TransparentInfo.length!==0&&Qt.uint32(18).bytes(Pe.TransparentInfo),Qt}"
    t = restored_text(base + "65333_PrivateRoomConfigInfoEncoder_E.function.js")
    assert t.startswith("function E(Pe,Qt=e.Writer.create()){return Pe.SupportOb!==0&&Qt.uint32(8).int32(Pe.SupportOb),")
    assert "Pe.MaxRoundNum!==0&&Qt.uint32(16).uint32(Pe.MaxRoundNum)" in t
    assert "Pe.LordMaxScore!==0&&Qt.uint32(24).uint32(Pe.LordMaxScore)" in t
    assert len(t) == 213
    t = restored_text(base + "65333_PrivateRoomConfigInfoV2Encoder_Z.function.js")
    assert t.startswith("function Z(Pe,Qt=e.Writer.create()){return Pe.SupportOb!==0&&Qt.uint32(8).int32(Pe.SupportOb),")
    assert t.endswith("Pe.ReserveParam.length!==0&&Qt.uint32(154).bytes(Pe.ReserveParam),Qt}")
    assert len(t) == 1282 and t.count("Qt.uint32(") == 19
    t = restored_text(base + "65333_RelationRoomInfoEncoder_V.function.js")
    assert "Pe.Type!==0&&Qt.uint32(8).int32(Pe.Type)" in t and "Pe.InviteSrc!==0&&Qt.uint32(16).int32(Pe.InviteSrc)" in t
    assert "(0,C.u5)(Pe.RelationRoomKey,Qt.uint32(26).fork()).ldelim()" in t and "Pe.RoomNumber!==0&&Qt.uint32(32).int32(Pe.RoomNumber)" in t
    assert len(t) == 281
    t = restored_text(base + "65333_PrivateRoomConfigInfoPBVersionEncoder_Oe.function.js")
    assert t == "function Oe(Pe,Qt=e.Writer.create()){return Pe.PBConfigLen!==0&&Qt.uint32(8).int32(Pe.PBConfigLen),Pe.PBConfigBuff.length!==0&&Qt.uint32(18).bytes(Pe.PBConfigBuff),Qt}"


@test("subfield_table_covers_all_104_fields")
def _():
    rows = read_csv(ANALYSIS / "Stage231_OtherInfo_Subfields_All.csv")
    assert len(rows) == 495, len(rows)
    parents = set(r["parent"] for r in rows)
    assert len(parents) == 104, len(parents)
    assert all(int(r["field_number"]) == int(r["wire_tag"]) >> 3 for r in rows)
    enc = Counter(r["encoding"] for r in rows)
    assert enc["scalar"] == 441 and enc["bigint"] == 27 and enc["message"] == 18
    assert enc["repeated_packed"] == 7 and enc["repeated_message"] == 2
    by = {(r["parent"], r["subfield"]): r for r in rows}
    assert by[("PlayerDetailInfo", "Money")]["wire_tag"] == "96" and by[("PlayerDetailInfo", "Money")]["wire_kind"] == "int64"
    assert by[("PlayerDetailInfo", "AvatarSkillID")]["encoding"] == "repeated_packed" and by[("PlayerDetailInfo", "AvatarSkillID")]["wire_tag"] == "154"
    assert by[("PlayerDetailInfo", "AvatarNewSkinItems")]["encoding"] == "repeated_message" and by[("PlayerDetailInfo", "AvatarNewSkinItems")]["wire_kind"] == "message(ct)"
    assert by[("PlayerAvatarTeamChangeInfo", "AvatarNewSkinItems")]["wire_tag"] == "34"
    assert by[("WQFriendGameInfo", "Komi")]["wire_kind"] == "float" and by[("WQFriendGameInfo", "Komi")]["wire_tag"] == "21"
    assert by[("PrivateRoomConfigInfoV2", "ReserveParam")]["wire_tag"] == "154"
    assert by[("RelationRoomInfo", "RelationRoomKey")]["wire_kind"] == "message(C.u5)"
    assert by[("PlayerMoneyChangeInfo", "MoneyChangeValue")]["encoding"] == "bigint" and by[("PlayerMoneyChangeInfo", "MoneyChangeValue")]["wire_tag"] == "16"
    assert by[("PlayerMoneyChangeInfo", "MoneyCurValue")]["wire_tag"] == "24"
    assert by[("ConfigCardInfo", "ConfigCardID")]["wire_kind"] == "int64"
    assert by[("MJCapability", "MJCapability")]["wire_tag"] == "8"
    assert by[("AppointmentKey", "AppointmentKey")]["wire_kind"] == "bytes" and by[("AppointmentKey", "AppointmentKey")]["wire_tag"] == "18"
    assert by[("ExitPlayerInfo", "nStandUpReason")]["wire_tag"] == "8"
    assert by[("PlayerCountNormalItemChangeInfo", "ItemChangeReason")]["wire_tag"] == "8"
    assert by[("UpdateTransparentInfo", "ClientTransparentInfo3D")]["wire_kind"] == "message(tn)"
    # helper parents == 11
    hp = set(r["parent"] for r in rows if r["parent_encoding"].startswith("helper:"))
    assert len(hp) == 11, len(hp)
    # parent set equals Stage230 tag map fields
    tag_rows = read_csv(R24.SCRATCH / "stage230_kit/analysis/stage230/Stage230_OtherInfo_Tag_Map.csv")
    assert set(r["field"] for r in tag_rows) == parents


@test("decoder_crosscheck_matches_encoder")
def _():
    rows = read_csv(ANALYSIS / "Stage231_OtherInfo_Decoder_Crosscheck.csv")
    assert len(rows) == 104, len(rows)
    assert all(r["match"] == "yes" for r in rows)
    assert all(r["ba_tag"] == r["ma_tag"] for r in rows)
    by = {r["field"]: r for r in rows}
    assert by["AppointmentKey"]["ba_tag"] == "10" and by["NextSceneInfo"]["ba_tag"] == "834"
    assert by["PlayerMoneyChangeInfo"]["ba_tag"] == "98" and by["PlayerMoneyChangeInfoForGold"]["ba_tag"] == "698"
    assert [r["field"] for r in rows] == [r["field"] for r in read_csv(R24.SCRATCH / "stage230_kit/analysis/stage230/Stage230_OtherInfo_Tag_Map.csv")]


@test("stage231_facts_counted")
def _():
    facts = {r["fact_id"]: r for r in read_csv(ANALYSIS / "Stage231_Subfield_Facts.csv")}
    assert list(facts) == ["F-%02d" % i for i in range(1, 11)]
    assert facts["F-01"]["value"] == "8 functions / 2682 bytes"
    assert facts["F-02"]["value"] == "495"
    assert facts["F-03"]["value"] == "int32=355, uint32=72, int64=20, message=20, bytes=7, repeated_packed=7, uint64=7, string=6, float=1"
    assert facts["F-04"]["value"] == "104 / 104"
    assert facts["F-05"]["value"] == "11"
    assert facts["F-06"]["value"] == "0"
    assert facts["F-07"]["value"] == "104 / 104 match"
    assert facts["F-08"]["value"] == "20"
    assert facts["F-09"]["value"] == "27"
    assert facts["F-10"]["value"] == "8 slices / 2682 bytes"
    summ = json.loads((ANALYSIS / "Stage231_Machine_Summary.json").read_text(encoding="utf-8"))
    assert summ["restored"]["total_bytes"] == 2682 and summ["tables"]["subfield_rows"] == 495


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
    assert sha256_file(s / "stage229_kit/analysis/stage229/Stage229_Progress_Report.md") == \
        "584e347661f3740cc2b2318cda452f4d4b40c91061ae0c6a665bfb9fa3731460"
    assert sha256_file(s / "stage229_kit/analysis/stage229/Stage229_Source_Index.csv") == \
        "063d361aeeef8acd4e941169f75f001675d16a99589a57ef33aa7c841871a535"
    assert sha256_file(s / "stage230_kit/analysis/stage230/Stage230_Progress_Report.md") == \
        "00b1dfe1faf46df424b600e3d3b42f90d2f68ed2f3a340fd31888b417b1e0aaa"
    assert sha256_file(s / "stage230_kit/analysis/stage230/Stage230_Source_Index.csv") == \
        "0b714f8a4a7d55de88eb32def2ec9a0084080853644b5b15201a9375b1c0727b"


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
            "schema": "stage231.tool_selftest.v1", "stage": 231,
            "generated_at_utc": _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "tests_total": len(RESULTS), "tests_passed": passed, "tests_failed": failed, "results": RESULTS,
        }, ensure_ascii=False, indent=2), encoding="utf-8")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
