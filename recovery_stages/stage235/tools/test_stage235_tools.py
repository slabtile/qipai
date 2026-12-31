#!/usr/bin/env python3
"""Self-tests for Stage235 nested message codec double-table (192 rows per side) + 10 nested helper slices kit."""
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
ANALYSIS = KIT / "analysis" / "stage235"
RESTORED = KIT / "restored"

spec = importlib.util.spec_from_file_location("stage235_restore", str(TOOLS / "stage235_restore.py"))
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
    rows = read_csv(ANALYSIS / "Stage235_Source_Index.csv")
    assert len(rows) == 10, len(rows)
    assert sum(int(r["length"]) for r in rows) == 5929
    exp = {"D": (3239341, 186), "Lt": (3247824, 1364), "i": (3249188, 2370), "Gt": (3258267, 124),
           "Fe": (3258391, 310), "ee": (3258896, 310), "Q": (3259206, 470), "ct": (3260053, 206),
           "ae": (3270076, 208), "Nt": (3270284, 381)}
    assert set(r["symbol"] for r in rows) == set(exp)
    for r in rows:
        assert int(r["start"]) == exp[r["symbol"]][0] and int(r["length"]) == exp[r["symbol"]][1], r["symbol"]
        member_path = r["package"][: -len(".wxapkg")] + "/" + r["member"].lstrip("/")
        src = R24.read_text(R.DEFAULT_EXTRACTED / member_path)
        s, e = int(r["start"]), int(r["end_exclusive"])
        text = (KIT / r["restored_path"]).read_text(encoding="utf-8")
        assert src[s:e] == text, "slice mismatch " + r["restored_path"]
        assert len(text.encode("utf-8")) == int(r["length"]), "len mismatch " + r["restored_path"]
        assert sha256_file(KIT / r["restored_path"]) == r["sha256"], "sha mismatch " + r["restored_path"]


@test("restored_js_syntax_valid")
def _():
    rows = read_csv(ANALYSIS / "Stage235_Source_Index.csv")
    helpers = {r["helper"]: r for r in read_csv(ANALYSIS / "Stage235_Nested_Helpers.csv")}
    checked = 0
    for r in rows:
        text = (KIT / r["restored_path"]).read_text(encoding="utf-8")
        role = helpers[r["symbol"]]["role"]
        if role == "encoder_helper":
            assert text.startswith("function " + r["symbol"] + "(Pe,Qt=e.Writer.create()){"), r["symbol"]
        else:
            assert text.startswith("function " + r["symbol"] + "(Pe,Qt){let "), r["symbol"]
            assert "e.Reader" in text[:120], r["symbol"]
        with tempfile.TemporaryDirectory() as td:
            probe = Path(td) / "probe.js"
            probe.write_text(text + "\n", encoding="utf-8")
            rr = subprocess.run(["node", "--check", str(probe)], capture_output=True, text=True)
            assert rr.returncode == 0, "%s: %s" % (r["symbol"], (rr.stderr or "")[:300])
        checked += 1
    assert checked == 10, checked


@test("nested_helpers_and_adjacency")
def _():
    rows = read_csv(ANALYSIS / "Stage235_Nested_Helpers.csv")
    assert len(rows) == 10, len(rows)
    by = {r["helper"]: r for r in rows}
    assert set(by) == {"D", "Lt", "i", "Gt", "Fe", "ee", "Q", "ct", "ae", "Nt"}
    roles = Counter(r["role"] for r in rows)
    assert roles["encoder_helper"] == 6 and roles["decoder_helper"] == 4, roles
    for nm in ("Lt", "i", "Gt", "Fe", "ee", "Q", "ct", "ae", "Nt"):
        r = by[nm]
        assert r["partner_adjacent"] == "yes", nm
        if r["partner_in_stage235"] == "yes":
            other = by[r["partner"]]
            assert other["partner"] == nm, nm
            assert other["start"] == r["end_exclusive"] or other["end_exclusive"] == r["start"], nm
    assert by["ct"]["partner"] == "Tt" and by["ct"]["partner_span"] == "3260259..3260640"
    assert by["ct"]["partner_in_stage235"] == "no"
    assert by["D"]["partner"] == "" and by["D"]["partner_adjacent"] == "" and "inline" in by["D"]["note"]
    cnt = {"D": 2, "Lt": 6, "i": 6, "Gt": 2, "Fe": 2, "ee": 4, "Q": 4, "ct": 3, "ae": 3, "Nt": 3}
    for nm, c in cnt.items():
        assert int(by[nm]["direct_subfield_count"]) == c, (nm, by[nm]["direct_subfield_count"])
    assert by["ee"]["direct_subfields"] == by["Q"]["direct_subfields"] == "IsModeTrigger;UsedCardKey;HeroCardTeamCnt;HeroCardTeams"
    assert by["Gt"]["direct_subfields"] == by["Fe"]["direct_subfields"] == "ID;Seq"
    assert by["D"]["direct_subfields"] == "TransParentDataLen;TransParentData"
    assert by["i"]["direct_subfields"] == "VoteSeq;VoteType;VoteAdditionalInfo;ApplyVoteUin;VoteResult;TimeoutSec"
    assert by["ee"]["used_by_roots"] == "PlayerDetailInfo.PaiWeiCardTeamInfo;PlayerAvatarTeamChangeInfo.PaiWeiCardTeamInfo"
    assert by["D"]["used_by_roots"] == "NtfUpdateCamInfo.UpdateCamInfo"
    assert by["Lt"]["used_by_roots"] == "NewVoteInfo.VoteInfo;NotifyVoteResult.VoteInfo"
    assert len(by["Gt"]["referenced_by"].split(";")) == 4 and len(by["Fe"]["referenced_by"].split(";")) == 4
    assert "PlayerDetailInfo.PaiWeiCardTeamInfo.UsedCardKey" in by["Gt"]["referenced_by"]
    assert sum(int(r["length"]) for r in rows) == 5929


@test("nested_roots")
def _():
    rows = read_csv(ANALYSIS / "Stage235_Nested_Roots.csv")
    assert len(rows) == 31, len(rows)
    root_paths = {r["root"] for r in rows}
    assert len(root_paths) == 31
    enc_forms = Counter(r["encoder_form"].split(":")[0] for r in rows)
    dec_forms = Counter(r["decoder_form"].split(":")[0] for r in rows)
    assert enc_forms["inline"] == 11 and enc_forms["helper"] == 20, enc_forms
    assert dec_forms["inline"] == 12 and dec_forms["helper"] == 19, dec_forms
    st = Counter(r["status"] for r in rows)
    assert st["ok"] == 30 and st["unresolved_module_C"] == 1, st
    assert sum(int(r["nested_rows"]) for r in rows) == 192
    by = {r["root"]: r for r in rows}
    for root, n, maxd in (
        ("PlayerDetailInfo.PlayerDetailTLV", 27, 5),
        ("VirtualMatchInfo.MatchInfo", 15, 3),
        ("TeamMatchInfo.TeamList", 7, 4),
        ("ConfigCardInfo.ExtraInfo", 10, 2),
        ("NtfSocailTeamInfoSyncInfo.SyncInfo", 3, 3),
        ("NewVoteInfo.VoteInfo", 17, 4),
        ("PlayerDetailInfo.PaiWeiCardTeamInfo", 4, 2),
        ("StoryInfo.Actors", 12, 2),
        ("SvrSocailTeamInfo.Members", 7, 2),
        ("SvrSocailTeamInfo.Relation", 4, 2),
        ("NtfUpdateCamInfo.UpdateCamInfo", 2, 2),
        ("NewGameSvrPrivateTableInfo.PrivateRoomConfigInfoV2", 19, 2),
    ):
        r = by[root]
        assert int(r["nested_rows"]) == n and int(r["max_depth"]) == maxd, (root, r["nested_rows"], r["max_depth"])
    assert by["RelationRoomInfo.RelationRoomKey"]["nested_rows"] == "0"
    assert by["RelationRoomInfo.RelationRoomKey"]["status"] == "unresolved_module_C"
    assert by["RelationRoomInfo.RelationRoomKey"]["encoder_form"] == "helper:C.u5"
    assert by["RelationRoomInfo.RelationRoomKey"]["decoder_form"] == "helper:C.si"
    assert by["NtfUpdateCamInfo.UpdateCamInfo"]["encoder_form"] == "helper:D"
    assert by["NtfUpdateCamInfo.UpdateCamInfo"]["decoder_form"] == "inline"


@test("nested_encoder_subfields")
def _():
    rows = read_csv(ANALYSIS / "Stage235_Nested_Encoder_Subfields.csv")
    assert len(rows) == 192, len(rows)
    assert all(int(r["field_number"]) == int(r["wire_tag"]) >> 3 for r in rows)
    depth = Counter(r["depth"] for r in rows)
    assert depth["2"] == 133 and depth["3"] == 24 and depth["4"] == 32 and depth["5"] == 3, depth
    kinds = Counter(r["encoding"] for r in rows)
    assert kinds["scalar"] == 148 and kinds["bigint"] == 11 and kinds["message"] == 19
    assert kinds["repeated_message"] == 8 and kinds["repeated_packed"] == 6, kinds
    stypes = Counter(r["wire_kind"] for r in rows if r["encoding"] == "scalar")
    assert stypes["int32"] == 103 and stypes["uint32"] == 32 and stypes["bytes"] == 11 and stypes["string"] == 2, stypes
    by = {(r["path"], r["subfield"]): r for r in rows}
    for path, tag, kind, enc in (
        ("PlayerDetailInfo.PlayerDetailTLV.Value", 26, "message(inline)", "message"),
        ("PlayerDetailInfo.PlayerDetailTLV.Value.HL3DMJ3DMJPlayInfo.InitModel", 56, "uint64", "bigint"),
        ("PlayerDetailInfo.PaiWeiCardTeamInfo.UsedCardKey", 18, "message(Gt)", "message"),
        ("PlayerDetailInfo.PaiWeiCardTeamInfo.HeroCardTeams", 34, "message(Gt)", "repeated_message"),
        ("StoryInfo.Actors.ItemID", 58, "repeated_packed", "repeated_packed"),
        ("NewVoteInfo.VoteInfo.VoteResult.VoteResultList", 26, "message(inline)", "repeated_message"),
        ("NtfUpdateCamInfo.UpdateCamInfo.TransParentData", 18, "bytes", "scalar"),
        ("NewVoteInfo.VoteInfo.VoteResult.VoteResultList.Uin", 8, "uint32", "scalar"),
    ):
        r = by[(path, path.split(".")[-1])]
        assert int(r["wire_tag"]) == tag and r["wire_kind"] == kind and r["encoding"] == enc, (path, r)
    # Stage232 nested 62-row table is a subset
    s232 = read_csv(R24.SCRATCH / "stage232_kit/analysis/stage232/Stage232_Nested_Subfields.csv")
    assert len(s232) == 62
    keys = {(r["path"], r["subfield"], int(r["wire_tag"])) for r in rows}
    assert all((r["path"], r["subfield"], int(r["wire_tag"])) in keys for r in s232)


@test("nested_decoder_and_crosscheck")
def _():
    dec = read_csv(ANALYSIS / "Stage235_Nested_Decoder_Subfields.csv")
    assert len(dec) == 192, len(dec)
    kinds = Counter(r["ma_kind"] for r in dec)
    assert kinds["scalar"] == 148 and kinds["bigint"] == 11 and kinds["message"] == 19
    assert kinds["repeated_message"] == 8 and kinds["repeated_packed"] == 6, kinds
    dby = {(r["path"], r["subfield"]): r for r in dec}
    assert dby[("StoryInfo.Actors.ItemID", "ItemID")]["ma_alt_tag"] == "56"
    assert dby[("PlayerDetailInfo.PlayerDetailTLV.Value.HL3DMJ3DMJPlayInfo.AvatarList", "AvatarList")]["ma_alt_tag"] == "24"
    rows = read_csv(ANALYSIS / "Stage235_Nested_Crosscheck.csv")
    assert len(rows) == 192, len(rows)
    assert all(r["match"] == "yes" for r in rows)
    by = {(r["path"], r["subfield"]): r for r in rows}
    r = by[("PlayerDetailInfo.PaiWeiCardTeamInfo.UsedCardKey", "UsedCardKey")]
    assert r["wire_kind"] == "message(Gt)" and r["ma_detail"] == "helper:Fe"
    assert r["note"] == "encoder helper Gt -> decoder helper Fe"
    r = by[("SvrSocailTeamInfo.Relation.RelationRoomKey", "RelationRoomKey")]
    assert r["wire_kind"] == "message(C.u5)" and r["ma_detail"] == "helper:C.si"
    r = by[("PlayerDetailInfo.PlayerDetailTLV.Value.DDZPlayInfo.TransparentInfo", "TransparentInfo")]
    assert r["wire_kind"] == "message(an)" and r["ma_detail"] == "helper:en"
    r = by[("StoryInfo.Actors.ItemID", "ItemID")]
    assert "single tag 56 and packed tag 58" in r["note"]
    r = by[("StoryInfo.Actors.HandTiles", "HandTiles")]
    assert "single tag 80 and packed tag 82" in r["note"]
    assert sum(1 for r in rows if r["note"] == "encoder helper Gt -> decoder helper Fe") == 4
    assert sum(1 for r in rows if "packed elem" in r["note"]) == 6
    assert sum(1 for r in rows if r["encoding"] == "repeated_packed") == 6


@test("pair_map_and_facts")
def _():
    rows = read_csv(ANALYSIS / "Stage235_Nested_Pair_Map.csv")
    assert len(rows) == 4, len(rows)
    by = {r["enc_helper"]: r for r in rows}
    exp = {"C.u5": ("helper:C.si", 1), "Gt": ("helper:Fe", 4), "an": ("helper:en", 1), "inline": ("inline", 21)}
    assert set(by) == set(exp), set(by) ^ set(exp)
    for e, (tgt, n) in exp.items():
        assert by[e]["dec_target"] == tgt and int(by[e]["rows"]) == n, (e, by[e])
    assert sum(int(r["rows"]) for r in rows) == 27
    facts = {r["fact_id"]: r for r in read_csv(ANALYSIS / "Stage235_Field_Facts.csv")}
    assert list(facts) == ["F-%02d" % i for i in range(1, 11)]
    assert facts["F-01"]["value"] == "31 roots (23 message / 8 repeated_message)"
    assert facts["F-02"]["value"] == "192 rows / depth 2..5"
    assert facts["F-03"]["value"] == "192 rows / depth 2..5"
    assert facts["F-04"]["value"] == "192 / 192 match"
    assert facts["F-05"]["value"] == "62 / 62 contained"
    assert facts["F-06"]["value"] == "10 functions / 5929 bytes"
    assert facts["F-07"]["value"] == "5 / 5 adjacent"
    assert facts["F-08"]["value"] == "3 pairs + inline"
    assert facts["F-09"]["value"] == "30 / 31 roots expanded"
    assert facts["F-10"]["value"] == "62 subset + 31 roots + 10 new slices"
    summ = json.loads((ANALYSIS / "Stage235_Machine_Summary.json").read_text(encoding="utf-8"))
    assert summ["restored"]["total_files"] == 10 and summ["restored"]["total_bytes"] == 5929
    assert summ["restored"]["encoder_helpers"] == 6 and summ["restored"]["decoder_helpers"] == 4
    assert summ["tables"]["nested_roots"] == 31 and summ["tables"]["crosscheck_match"] == 192
    assert summ["tables"]["pair_rows"] == 4 and summ["tables"]["pair_conflicts"] == 0
    assert summ["tables"]["stage232_nested_subset"] == 62
    assert summ["key_values"]["depth"] == {"2": 133, "3": 24, "4": 32, "5": 3} or summ["key_values"]["depth"] == {2: 133, 3: 24, 4: 32, 5: 3}
    assert summ["key_values"]["adjacent_pairs"] == 5 and summ["key_values"]["unresolved_roots"] == 1
    assert summ["key_values"]["roots_expanded"] == 30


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
    assert sha256_file(s / "stage233_kit/analysis/stage233/Stage233_Progress_Report.md") == \
        "7887bf1aba9392a12e1e07fbe4446fda34b9fabb4c9f34817e53a09bfeef73ad"
    assert sha256_file(s / "stage233_kit/analysis/stage233/Stage233_Source_Index.csv") == \
        "e1e466908d7e7b73c14fc4b839853b87c4c27092d8b56732ce0f0159cb7d701a"
    assert sha256_file(s / "stage234_kit/analysis/stage234/Stage234_Progress_Report.md") == \
        "83fa5570c5918b8befd2d5e3c08fb1a175db472ae8b75533b00799e58197dc53"
    assert sha256_file(s / "stage234_kit/analysis/stage234/Stage234_Source_Index.csv") == \
        "6bac48dcfb1c19cc0a6da033d9177a4f34223bfbe326b556e6340641f5195e76"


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
            "schema": "stage235.tool_selftest.v1", "stage": 235,
            "generated_at_utc": _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "tests_total": len(RESULTS), "tests_passed": passed, "tests_failed": failed, "results": RESULTS,
        }, ensure_ascii=False, indent=2), encoding="utf-8")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
