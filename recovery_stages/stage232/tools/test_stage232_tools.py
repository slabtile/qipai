#!/usr/bin/env python3
"""Self-tests for Stage232 complete OtherInfo subfields + nested inline submessages kit."""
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
ANALYSIS = KIT / "analysis" / "stage232"
RESTORED = KIT / "restored"

spec = importlib.util.spec_from_file_location("stage232_restore", str(TOOLS / "stage232_restore.py"))
R = importlib.util.module_from_spec(spec)
spec.loader.exec_module(R)

R24 = R.R24
R31 = R.R31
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
    rows = read_csv(ANALYSIS / "Stage232_Source_Index.csv")
    assert len(rows) == 5, len(rows)
    assert sum(int(r["length"]) for r in rows) == 5755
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
    for r in read_csv(ANALYSIS / "Stage232_Source_Index.csv"):
        p = KIT / r["restored_path"]
        text = p.read_text(encoding="utf-8")
        code = text + "\n"
        with tempfile.TemporaryDirectory() as td:
            probe = Path(td) / "probe.js"
            probe.write_text(code, encoding="utf-8")
            rr = subprocess.run(["node", "--check", str(probe)], capture_output=True, text=True)
            assert rr.returncode == 0, "%s: %s" % (r["restored_path"], (rr.stderr or "")[:300])
        checked += 1
    assert checked == 5, checked


@test("nested_field_encoders_restored")
def _():
    base = "data/nested_fields/"
    t = restored_text(base + "PlayerDetailInfo_PlayerDetailTLV.data.js")
    assert t.startswith("M.PlayerDetailTLV!==void 0&&(function(gn,mn=e.Writer.create()){")
    assert t.endswith("(M.PlayerDetailTLV,Qe.uint32(226).fork()).ldelim()")
    assert "HL3DMJ3DMJPlayInfo" in t and "SectionScoreInfo" in t and "DDZPlayInfo" in t and "SoPlayerInfo" in t and "DNPlayInfo" in t
    assert "(un.HL3DMJ3DMJPlayInfo,kn.uint32(10).fork()).ldelim()" in t
    assert len(t) == 2277
    t = restored_text(base + "VirtualMatchInfo_MatchInfo.data.js")
    assert t.startswith("M.MatchInfo!==void 0&&(function(gn,mn=e.Writer.create()){")
    assert t.endswith("(M.MatchInfo,Qe.uint32(10).fork()).ldelim()")
    assert "mn.uint32(42).fork()).ldelim()" in t and "mn.uint32(66).fork()).ldelim()" in t
    assert len(t) == 1907
    t = restored_text(base + "TeamMatchInfo_TeamList.data.js")
    assert t.startswith("M.TeamList!==void 0&&(function(gn,mn=e.Writer.create()){")
    assert "for(let un of gn.TeamInfo)" in t and "for(let Bn of kn.TeamPlayerInfo)" in t
    assert t.endswith("(M.TeamList,Qe.uint32(42).fork()).ldelim()")
    assert len(t) == 567
    t = restored_text(base + "ConfigCardInfo_ExtraInfo.data.js")
    assert t.startswith("M.ExtraInfo!==void 0&&(function(gn,mn=e.Writer.create()){")
    assert "mn.uint32(66).fork();for(let un of gn.SkillID)mn.int32(un)" in t
    assert t.endswith("(M.ExtraInfo,Qe.uint32(18).fork()).ldelim()")
    assert len(t) == 621
    t = restored_text(base + "NtfSocailTeamInfoSyncInfo_SyncInfo.data.js")
    assert t.startswith("M.SyncInfo!==void 0&&(function(gn,mn=e.Writer.create()){")
    assert "un.TransParentData.length!==0&&kn.uint32(18).bytes(un.TransParentData)" in t
    assert t.endswith("(M.SyncInfo,Qe.uint32(18).fork()).ldelim()")
    assert len(t) == 383


@test("complete_subfield_table_and_delta")
def _():
    rows = read_csv(ANALYSIS / "Stage232_OtherInfo_Subfields_Complete.csv")
    assert len(rows) == 559, len(rows)
    assert len(set(r["parent"] for r in rows)) == 104
    assert all(int(r["field_number"]) == int(r["wire_tag"]) >> 3 for r in rows)
    enc = Counter(r["encoding"] for r in rows)
    assert enc["scalar"] == 494 and enc["bigint"] == 27 and enc["message"] == 23
    assert enc["repeated_message"] == 8 and enc["repeated_packed"] == 7
    by = {(r["parent"], r["subfield"]): r for r in rows}
    for parent, sub, tag, kind, etype in (
        ("CompeteBuffer", "CompeteBuffer", 18, "bytes", "scalar"),
        ("PlayerDetailInfo", "Nick", 58, "bytes", "scalar"),
        ("PlayerDetailInfo", "PlayerDetailTLV", 226, "message(inline)", "message"),
        ("VirtualMatchInfo", "MatchInfo", 10, "message(inline)", "message"),
        ("VirtualMatchInfo", "OpnInfo", 26, "message(inline)", "repeated_message"),
        ("TaoDouInfo", "RewardList", 50, "message(inline)", "repeated_message"),
        ("MatchTicket", "Ticket", 18, "message(inline)", "repeated_message"),
        ("MatchPersistVirtualFixRoundInfo", "PlayerMatchRankInfo", 66, "message(inline)", "repeated_message"),
        ("StoryInfo", "Actors", 50, "message(inline)", "repeated_message"),
        ("StoryInfo", "StoryRuleInfo", 66, "bytes", "scalar"),
        ("SvrSocailTeamInfo", "Members", 66, "message(inline)", "repeated_message"),
        ("SvrSocailTeamInfo", "ResultStr", 34, "bytes", "scalar"),
        ("TeamMatchInfo", "TeamList", 42, "message(inline)", "message"),
        ("TeamMatchInfo", "TransParent", 58, "bytes", "scalar"),
        ("ConfigCardInfo", "ExtraInfo", 18, "message(inline)", "message"),
        ("NtfSocailTeamInfoSyncInfo", "SyncInfo", 18, "message(inline)", "message"),
        ("LocationInfo", "Nation", 26, "bytes", "scalar"),
        ("PrivateTableInfo", "TableKey", 18, "bytes", "scalar"),
        ("PlayerDetailInfo", "Money", 96, "int64", "bigint"),
        ("WQFriendGameInfo", "Komi", 21, "float", "scalar"),
    ):
        r = by[(parent, sub)]
        assert int(r["wire_tag"]) == tag, (parent, sub, r["wire_tag"])
        assert r["wire_kind"] == kind, (parent, sub, r["wire_kind"])
        assert r["encoding"] == etype, (parent, sub, r["encoding"])
    delta = read_csv(ANALYSIS / "Stage232_Subfield_Delta.csv")
    assert len(delta) == 64, len(delta)
    dc = Counter(r["delta_category"] for r in delta)
    assert dc["bytes_length_guard"] == 53 and dc["inline_message"] == 5 and dc["repeated_inline_message"] == 6
    # complete minus delta must equal Stage231 rows (as (parent, subfield, wire_tag) triples)
    s231 = read_csv(R24.SCRATCH / "stage231_kit/analysis/stage231/Stage231_OtherInfo_Subfields_All.csv")
    full_keys = {(r["parent"], r["subfield"], r["wire_tag"]) for r in rows}
    delta_keys = {(r["parent"], r["subfield"], r["wire_tag"]) for r in delta}
    s231_keys = {(r["parent"], r["subfield"], r["wire_tag"]) for r in s231}
    assert len(s231_keys) == 495
    assert s231_keys | delta_keys == full_keys
    assert s231_keys & delta_keys == set()


@test("nested_subfields_complete")
def _():
    rows = read_csv(ANALYSIS / "Stage232_Nested_Subfields.csv")
    assert len(rows) == 62, len(rows)
    depth = Counter(r["depth"] for r in rows)
    assert depth["2"] == 25 and depth["3"] == 14 and depth["4"] == 20 and depth["5"] == 3
    assert max(int(r["depth"]) for r in rows) == 5
    enc = Counter(r["encoding"] for r in rows)
    assert enc["scalar"] == 42 and enc["message"] == 8 and enc["bigint"] == 6
    assert enc["repeated_message"] == 4 and enc["repeated_packed"] == 2
    by = {r["path"]: r for r in rows}
    for path, sub, tag, kind in (
        ("ConfigCardInfo.ExtraInfo.Title", "Title", 8, "int32"),
        ("ConfigCardInfo.ExtraInfo.Medal", "Medal", 16, "int32"),
        ("ConfigCardInfo.ExtraInfo.Duan", "Duan", 24, "int32"),
        ("ConfigCardInfo.ExtraInfo.Star", "Star", 32, "int32"),
        ("ConfigCardInfo.ExtraInfo.AvatarID", "AvatarID", 40, "int32"),
        ("ConfigCardInfo.ExtraInfo.AvatarLevel", "AvatarLevel", 48, "int32"),
        ("ConfigCardInfo.ExtraInfo.SkillNum", "SkillNum", 56, "int32"),
        ("ConfigCardInfo.ExtraInfo.SkillID", "SkillID", 66, "repeated_packed"),
        ("ConfigCardInfo.ExtraInfo.AvatarSkinID", "AvatarSkinID", 72, "int32"),
        ("ConfigCardInfo.ExtraInfo.AvatarType", "AvatarType", 80, "int32"),
        ("NtfSocailTeamInfoSyncInfo.SyncInfo.SocialTeamUpdateCam", "SocialTeamUpdateCam", 10, "message(inline)"),
        ("NtfSocailTeamInfoSyncInfo.SyncInfo.SocialTeamUpdateCam.TransParentData", "TransParentData", 18, "bytes"),
        ("VirtualMatchInfo.MatchInfo.MatchScore", "MatchScore", 24, "int64"),
        ("VirtualMatchInfo.MatchInfo.CarryScore", "CarryScore", 72, "int64"),
        ("VirtualMatchInfo.MatchInfo.GameItem.GameScore", "GameScore", 16, "int64"),
        ("TeamMatchInfo.TeamList.TeamNum", "TeamNum", 8, "int32"),
        ("TeamMatchInfo.TeamList.TeamInfo.PlayerNum", "PlayerNum", 8, "int32"),
        ("TeamMatchInfo.TeamList.TeamInfo.TeamPlayerInfo.Uin", "Uin", 8, "uint32"),
        ("PlayerDetailInfo.PlayerDetailTLV.Type", "Type", 8, "int32"),
        ("PlayerDetailInfo.PlayerDetailTLV.Value.HL3DMJ3DMJPlayInfo", "HL3DMJ3DMJPlayInfo", 10, "message(inline)"),
        ("PlayerDetailInfo.PlayerDetailTLV.Value.HL3DMJ3DMJPlayInfo.SectionScoreInfo.ProtectSection", "ProtectSection", 24, "int32"),
        ("PlayerDetailInfo.PlayerDetailTLV.Value.HL3DMJ3DMJPlayInfo.AvatarList", "AvatarList", 26, "repeated_packed"),
        ("PlayerDetailInfo.PlayerDetailTLV.Value.HL3DMJ3DMJPlayInfo.InitModel", "InitModel", 56, "uint64"),
        ("PlayerDetailInfo.PlayerDetailTLV.Value.DDZPlayInfo.TransparentInfo", "TransparentInfo", 34, "message(an)"),
        ("PlayerDetailInfo.PlayerDetailTLV.Value.DDZPlayInfo.ExtraInfoBuf", "ExtraInfoBuf", 50, "bytes"),
        ("PlayerDetailInfo.PlayerDetailTLV.Value.SoPlayerInfo.PlayerInfo", "PlayerInfo", 18, "bytes"),
    ):
        r = by[path]
        assert r["subfield"] == sub, (path, r["subfield"])
        assert int(r["wire_tag"]) == tag, (path, r["wire_tag"])
        assert r["wire_kind"] == kind, (path, r["wire_kind"])
    roots = set(".".join(p.split(".")[:2]) for p in by)
    assert roots == {"PlayerDetailInfo.PlayerDetailTLV", "VirtualMatchInfo.MatchInfo", "TeamMatchInfo.TeamList",
                     "ConfigCardInfo.ExtraInfo", "NtfSocailTeamInfoSyncInfo.SyncInfo"}, roots


@test("qe_uint32_audit_and_facts")
def _():
    audit = read_csv(ANALYSIS / "Stage232_Qe_Audit.csv")
    assert len(audit) == 93, len(audit)
    assert all(r["match"] == "yes" for r in audit)
    assert sum(int(r["subfields"]) for r in audit) == 511
    facts = {r["fact_id"]: r for r in read_csv(ANALYSIS / "Stage232_Field_Facts.csv")}
    assert list(facts) == ["F-%02d" % i for i in range(1, 11)]
    assert facts["F-01"]["value"] == "5 slices / 5755 bytes"
    assert facts["F-02"]["value"] == "559"
    assert facts["F-03"]["value"] == "64 rows"
    assert facts["F-04"]["value"] == "62"
    assert facts["F-05"]["value"] == "93 / 93 match"
    assert facts["F-06"]["value"] == "int32=355, uint32=72, bytes=60, message=31, int64=20, repeated_packed=7, uint64=7, string=6, float=1"
    assert facts["F-07"]["value"] == "10 subfields"
    assert facts["F-08"]["value"] == "depth 5"
    assert facts["F-09"]["value"] == "7 nested rows"
    assert facts["F-10"]["value"] == "5 slices / 5755 bytes"
    summ = json.loads((ANALYSIS / "Stage232_Machine_Summary.json").read_text(encoding="utf-8"))
    assert summ["tables"]["complete_subfield_rows"] == 559 and summ["tables"]["delta_rows"] == 64 and summ["tables"]["nested_rows"] == 62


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
            "schema": "stage232.tool_selftest.v1", "stage": 232,
            "generated_at_utc": _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "tests_total": len(RESULTS), "tests_passed": passed, "tests_failed": failed, "results": RESULTS,
        }, ensure_ascii=False, indent=2), encoding="utf-8")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
