#!/usr/bin/env python3
"""Self-tests for Stage233 $a (V4p) normalizer + 24 normalizer helper functions + Ma nested decoder cross-check kit."""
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
from collections import Counter
from pathlib import Path

KIT = Path(__file__).resolve().parent.parent
TOOLS = KIT / "tools"
ANALYSIS = KIT / "analysis" / "stage233"
RESTORED = KIT / "restored"

spec = importlib.util.spec_from_file_location("stage233_restore", str(TOOLS / "stage233_restore.py"))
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
    rows = read_csv(ANALYSIS / "Stage233_Source_Index.csv")
    assert len(rows) == 26, len(rows)
    assert sum(int(r["length"]) for r in rows) == 46844
    for r in rows:
        member_path = r["package"][: -len(".wxapkg")] + "/" + r["member"].lstrip("/")
        src = R24.read_text(R.DEFAULT_EXTRACTED / member_path)
        s, e = int(r["start"]), int(r["end_exclusive"])
        text = (KIT / r["restored_path"]).read_text(encoding="utf-8")
        assert src[s:e] == text, "slice mismatch " + r["restored_path"]
        assert len(text.encode("utf-8")) == int(r["length"]), "len mismatch " + r["restored_path"]
        assert sha256_file(KIT / r["restored_path"]) == r["sha256"], "sha mismatch " + r["restored_path"]
    vn = sorted([r for r in rows if r["category"] == "value_normalizer"], key=lambda r: int(r["start"]))
    assert len(vn) == 2
    assert int(vn[0]["start"]) == 3406017 and int(vn[1]["end_exclusive"]) == 3443143
    assert int(vn[0]["end_exclusive"]) == int(vn[1]["start"]) == 3424229
    core = R24.read_text(R.DEFAULT_EXTRACTED / R.CORE)
    full = "".join((KIT / r["restored_path"]).read_text(encoding="utf-8") for r in vn)
    assert full == core[3406017:3443143] and len(full) == 37126
    assert full.startswith("function $a(Pe){") and full.endswith(",Qt}")


@test("restored_js_syntax_valid")
def _():
    rows = read_csv(ANALYSIS / "Stage233_Source_Index.csv")
    vn = sorted([r for r in rows if r["category"] == "value_normalizer"], key=lambda r: int(r["start"]))
    checked = 0
    codes = ["".join((KIT / r["restored_path"]).read_text(encoding="utf-8") for r in vn)]
    codes += [(KIT / r["restored_path"]).read_text(encoding="utf-8") for r in rows if r["category"] != "value_normalizer"]
    for i, code in enumerate(codes):
        with tempfile.TemporaryDirectory() as td:
            probe = Path(td) / "probe.js"
            probe.write_text(code + "\n", encoding="utf-8")
            rr = subprocess.run(["node", "--check", str(probe)], capture_output=True, text=True)
            assert rr.returncode == 0, "slice %d: %s" % (i, (rr.stderr or "")[:300])
        checked += 1
    assert checked == 25, checked


@test("normalizer_field_map")
def _():
    rows = read_csv(ANALYSIS / "Stage233_Normalizer_Field_Map.csv")
    assert len(rows) == 104, len(rows)
    assert [int(r["order"]) for r in rows] == list(range(1, 105))
    forms = Counter(r["form"] for r in rows)
    assert forms["inline"] == 83 and forms["helper"] == 21, forms
    core = R24.read_text(R.DEFAULT_EXTRACTED / R.CORE)
    for r in rows:
        s, e = int(r["expr_start"]), int(r["expr_end_exclusive"])
        assert e - s == int(r["expr_length"])
        assert 3406017 <= s < e <= 3443143
        assert hashlib.sha256(core[s:e].encode("utf-8")).hexdigest() == r["expr_sha256"], r["field"]
    by = {r["field"]: r for r in rows}
    for field, form, helper, ctor, length in (
        ("AppointmentKey", "helper", "o", "", 80),
        ("CompeteBuffer", "inline", "", "Xe", 208),
        ("PlayerMoneyChangeInfo", "helper", "ht", "", 102),
        ("PlayerCountNormalItemChangeInfo", "helper", "me", "", 132),
        ("PlayerAvatarChangeInfo", "inline", "", "Wt", 444),
        ("ExitPlayerInfo", "inline", "", "An", 144),
        ("UpdateTransparentInfo", "helper", "li", "", 102),
        ("PlayerMoneyChangeInfoForGold", "helper", "ht", "", 123),
        ("RelationRoomInfo", "helper", "ye", "", 87),
        ("RelationRoomServerInfo", "inline", "", "N", 200),
        ("NextSceneInfo", "inline", "", "Zn", 135),
        ("LogoutPlayerInfo", "inline", "", "{literal}", 129),
        ("OBMatchInfo", "inline", "", "{literal}", 119),
        ("RtiEventScope", "inline", "", "{literal}", 128),
    ):
        r = by[field]
        assert r["form"] == form and r["helper"] == helper and r["default_ctor"] == ctor, (field, r)
        assert int(r["expr_length"]) == length, (field, r["expr_length"])
    # $a field order equals Stage229 _a default field order
    t = (R24.SCRATCH / "stage229_kit/restored/functions/codec/65333_Value_default__a.function.js").read_text(encoding="utf-8")
    names = re.findall(r"([A-Za-z0-9_$]+):void 0", t)
    assert names == [r["field"] for r in rows]


@test("normalizer_helpers_restored")
def _():
    rows = read_csv(ANALYSIS / "Stage233_Normalizer_Helpers.csv")
    assert len(rows) == 24, len(rows)
    by = {r["helper"]: r for r in rows}
    exp_len = {"At": 231, "B": 182, "In": 2078, "Li": 912, "Ot": 175, "Se": 163, "Ut": 171, "We": 1131,
               "Xi": 94, "bt": 1945, "de": 135, "ht": 323, "li": 486, "me": 390, "ne": 155, "o": 169,
               "qe": 175, "ye": 276, "yt": 130, "Ct": 179, "Wt": 97, "An": 39, "N": 46, "Zn": 36}
    assert set(by) == set(exp_len) and sum(exp_len.values()) == 9718
    core = R24.read_text(R.DEFAULT_EXTRACTED / R.CORE)
    for nm, L in exp_len.items():
        r = by[nm]
        assert int(r["length"]) == L, (nm, r["length"])
        s, e = int(r["start"]), int(r["end_exclusive"])
        text = (KIT / r["restored_path"]).read_text(encoding="utf-8")
        assert e - s == L and core[s:e] == text, nm
        assert sha256_file(KIT / r["restored_path"]) == r["sha256"], nm
        assert text.startswith("function " + nm + "("), nm
    cats = Counter(r["category"] for r in rows)
    assert cats["normalizer_helper"] == 19 and cats["inline_helper"] == 5, cats
    assert by["ht"]["fields_using"] == "PlayerMoneyChangeInfo;PlayerMoneyChangeInfoForGold"
    assert by["Ut"]["fields_using"] == "GameMsgInfo;PBGameMsgInfo"
    assert by["Ct"]["fields_using"] == "PlayerAvatarChangeInfo" and by["Wt"]["fields_using"] == "PlayerAvatarChangeInfo"
    assert by["An"]["fields_using"] == "ExitPlayerInfo"
    assert by["N"]["fields_using"] == "RelationRoomServerInfo"
    assert by["Zn"]["fields_using"] == "NextSceneInfo"
    assert int(by["ht"]["normalized_field_count"]) == 5 and int(by["me"]["normalized_field_count"]) == 7
    assert int(by["In"]["normalized_field_count"]) == 37 and int(by["bt"]["normalized_field_count"]) == 36
    assert int(by["We"]["normalized_field_count"]) == 19 and int(by["Li"]["normalized_field_count"]) == 11
    assert by["ht"]["default_ctor"] == "x" and by["me"]["default_ctor"] == "Le" and by["li"]["default_ctor"] == "Cn"
    assert by["Wt"]["default_ctor"] == "{literal}" and by["An"]["default_ctor"] == "{literal}"


@test("ma_nested_crosscheck")
def _():
    rows = read_csv(ANALYSIS / "Stage233_Ma_Nested_Crosscheck.csv")
    assert len(rows) == 62, len(rows)
    assert all(r["match"] == "yes" for r in rows)
    kinds = Counter(r["ma_kind"] for r in rows)
    assert kinds["scalar"] == 42 and kinds["bigint"] == 6 and kinds["message"] == 8
    assert kinds["repeated_message"] == 4 and kinds["repeated_packed"] == 2, kinds
    det = Counter(r["ma_detail"] for r in rows)
    assert det["int32"] == 40 and det["inline"] == 11 and det["int64"] == 5 and det["bytes"] == 3
    assert det["uint64"] == 1 and det["helper:en"] == 1 and det["uint32"] == 1, det
    by = {r["path"]: r for r in rows}
    assert len(by) == 62
    for path, tag, kind, detail in (
        ("VirtualMatchInfo.MatchInfo.GameItem.GameScore", 16, "bigint", "int64"),
        ("VirtualMatchInfo.MatchInfo.CarryScore", 72, "bigint", "int64"),
        ("PlayerDetailInfo.PlayerDetailTLV.Value.HL3DMJ3DMJPlayInfo.InitModel", 56, "bigint", "uint64"),
        ("ConfigCardInfo.ExtraInfo.SkillID", 66, "repeated_packed", "int32"),
        ("PlayerDetailInfo.PlayerDetailTLV.Value.HL3DMJ3DMJPlayInfo.AvatarList", 26, "repeated_packed", "int32"),
        ("TeamMatchInfo.TeamList.TeamInfo.TeamPlayerInfo.Uin", 8, "scalar", "uint32"),
        ("NtfSocailTeamInfoSyncInfo.SyncInfo.SocialTeamUpdateCam.TransParentData", 18, "scalar", "bytes"),
        ("ConfigCardInfo.ExtraInfo.Title", 8, "scalar", "int32"),
        ("PlayerDetailInfo.PlayerDetailTLV.Value.DDZPlayInfo.TransparentInfo", 34, "message", "helper:en"),
        ("VirtualMatchInfo.MatchInfo.GameItem", 42, "repeated_message", "inline"),
        ("TeamMatchInfo.TeamList.TeamInfo.TeamPlayerInfo", 18, "repeated_message", "inline"),
    ):
        r = by[path]
        assert int(r["wire_tag"]) == tag and r["ma_kind"] == kind and r["ma_detail"] == detail, (path, r)
    assert by["ConfigCardInfo.ExtraInfo.SkillID"]["ma_alt_tag"] == "64"
    assert by["PlayerDetailInfo.PlayerDetailTLV.Value.HL3DMJ3DMJPlayInfo.AvatarList"]["ma_alt_tag"] == "24"
    assert by["PlayerDetailInfo.PlayerDetailTLV.Value.DDZPlayInfo.TransparentInfo"]["stage232_wire_kind"] == "message(an)"
    assert by["ConfigCardInfo.ExtraInfo.SkillID"]["stage232_wire_kind"] == "repeated_packed"


@test("onroomnotify_field_normalizers")
def _():
    rows = read_csv(ANALYSIS / "Stage233_OnRoomNotify_Field_Normalizers.csv")
    assert len(rows) == 9, len(rows)
    assert sum(1 for r in rows if r["kind"] == "onroomnotify_tlv") == 8
    fmap = {r["field"]: r for r in read_csv(ANALYSIS / "Stage233_Normalizer_Field_Map.csv")}
    by = {r["field"]: r for r in rows}
    for field, otag, tlv_type, case, handler, form, hc in (
        ("ExitPlayerInfo", 162, "10013", "4", "OnOtherStandUp", "inline", "An"),
        ("PlayerMoneyChangeInfo", 98, "10006", "11", "OnMoneyChange", "helper", "ht"),
        ("PlayerMoneyChangeInfoForGold", 698, "10058", "11", "OnMoneyChange", "helper", "ht"),
        ("PlayerCountNormalItemChangeInfo", 114, "10007", "15", "inline", "helper", "me"),
        ("PlayerAvatarChangeInfo", 122, "10031", "23", "OnAvatarChange", "inline", "Wt"),
        ("UpdateTransparentInfo", 666, "20014", "24", "inline", "helper", "li"),
        ("RelationRoomServerInfo", 730, "10060", "25", "inline", "inline", "N"),
        ("NextSceneInfo", 834, "10067", "35", "OnPrivateRoomNeedReEnter", "inline", "Zn"),
    ):
        r = by[field]
        assert int(r["outer_wire_tag"]) == otag and r["tlv_type"] == tlv_type, (field, r)
        assert r["onroomnotify_case"] == case and r["handler"] == handler, (field, r)
        assert r["normalizer_form"] == form and r["helper_or_ctor"] == hc, (field, r)
        assert r["expr_start"] == fmap[field]["expr_start"] and r["expr_length"] == fmap[field]["expr_length"]
        assert r["expr_sha256"] == fmap[field]["expr_sha256"]
    rr = by["RelationRoomInfo"]
    assert rr["kind"] == "related_relation_field" and rr["helper_or_ctor"] == "ye" and rr["tlv_type"] == ""
    assert int(rr["outer_wire_tag"]) == 706 and rr["normalizer_form"] == "helper"
    assert by["PlayerAvatarChangeInfo"]["note"].find("Ct()") >= 0


@test("facts_and_summary")
def _():
    facts = {r["fact_id"]: r for r in read_csv(ANALYSIS / "Stage233_Field_Facts.csv")}
    assert list(facts) == ["F-%02d" % i for i in range(1, 11)]
    assert facts["F-01"]["value"] == "37126 bytes / 2 parts"
    assert facts["F-02"]["value"] == "104 fields (83 inline / 21 helper-form)"
    assert facts["F-03"]["value"] == "24 functions / 9718 bytes"
    assert facts["F-04"]["value"] == "21 helper-form fields / 19 helpers"
    assert facts["F-05"]["value"] == "62 / 62 match"
    assert facts["F-06"]["value"] == "scalar=42, bigint=6, message=8, repeated_message=4, repeated_packed=2"
    assert facts["F-07"]["value"] == "int32=40, inline=11, int64=5, bytes=3, uint64=1, helper:en=1, uint32=1"
    assert facts["F-08"]["value"] == "8 fields"
    assert facts["F-09"]["value"] == "26 slices / 46844 bytes"
    assert facts["F-10"]["value"] == "104/104 field order + 62/62 Ma rows + 9/9 key fields"
    summ = json.loads((ANALYSIS / "Stage233_Machine_Summary.json").read_text(encoding="utf-8"))
    assert summ["restored"]["total_files"] == 26 and summ["restored"]["total_bytes"] == 46844
    assert summ["tables"]["normalizer_fields"] == 104 and summ["tables"]["normalizer_helper_form"] == 21
    assert summ["tables"]["ma_crosscheck_rows"] == 62 and summ["tables"]["ma_crosscheck_match"] == 62
    assert summ["key_values"]["a_bytes"] == 37126 and summ["key_values"]["helper_bytes"] == 9718
    assert summ["key_values"]["ma_missing"] == 0 and summ["key_values"]["ma_extra"] == 0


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
    assert sha256_file(s / "stage231_kit/analysis/stage231/Stage231_Progress_Report.md") == \
        "e8bd5f1399496e3fcb8cb97bedf449489cc4fb46fd67f109ba81c516e1a09fff"
    assert sha256_file(s / "stage231_kit/analysis/stage231/Stage231_Source_Index.csv") == \
        "5243055a653ca9b5d231ef077f6c617409ee0b300dddd9991720b2b453e6f2a1"
    assert sha256_file(s / "stage232_kit/analysis/stage232/Stage232_Progress_Report.md") == \
        "d23a9632a834f24f90aeb7069dcf707ad5d1f9d9201839cdd5c642518b9590d5"
    assert sha256_file(s / "stage232_kit/analysis/stage232/Stage232_Source_Index.csv") == \
        "306a6187387462f2518025e31ac20672407fc4e6d2cea5b088b8599fba31b28f"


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
            "schema": "stage233.tool_selftest.v1", "stage": 233,
            "generated_at_utc": _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "tests_total": len(RESULTS), "tests_passed": passed, "tests_failed": failed, "results": RESULTS,
        }, ensure_ascii=False, indent=2), encoding="utf-8")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
