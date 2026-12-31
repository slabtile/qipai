#!/usr/bin/env python3
"""Self-tests for Stage234 full Ma top-level decoder map (559 rows) + 11 decoder helper functions kit."""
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
ANALYSIS = KIT / "analysis" / "stage234"
RESTORED = KIT / "restored"

spec = importlib.util.spec_from_file_location("stage234_restore", str(TOOLS / "stage234_restore.py"))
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
    rows = read_csv(ANALYSIS / "Stage234_Source_Index.csv")
    assert len(rows) == 11, len(rows)
    assert sum(int(r["length"]) for r in rows) == 6223
    exp = {"a": (3240440, 334), "L": (3241937, 384), "ce": (3244161, 1415), "Ke": (3246941, 328),
           "en": (3253884, 338), "ft": (3254703, 338), "Tt": (3260259, 381), "J": (3264878, 520),
           "H": (3267000, 449), "_e": (3267986, 1400), "kt": (3271199, 336)}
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
    rows = read_csv(ANALYSIS / "Stage234_Source_Index.csv")
    checked = 0
    for r in rows:
        text = (KIT / r["restored_path"]).read_text(encoding="utf-8")
        assert text.startswith("function " + r["symbol"] + "(Pe,Qt){let "), r["symbol"]
        assert "e.Reader" in text[:160], r["symbol"]
        with tempfile.TemporaryDirectory() as td:
            probe = Path(td) / "probe.js"
            probe.write_text(text + "\n", encoding="utf-8")
            rr = subprocess.run(["node", "--check", str(probe)], capture_output=True, text=True)
            assert rr.returncode == 0, "%s: %s" % (r["symbol"], (rr.stderr or "")[:300])
        checked += 1
    assert checked == 11, checked


@test("decoder_helpers_and_adjacency")
def _():
    rows = read_csv(ANALYSIS / "Stage234_Decoder_Helpers.csv")
    assert len(rows) == 11, len(rows)
    by = {r["helper"]: r for r in rows}
    assert set(by) == {"a", "L", "ce", "Ke", "en", "ft", "Tt", "J", "H", "_e", "kt"}
    roles = Counter(r["role"] for r in rows)
    assert roles["field_decoder"] == 10 and roles["message_helper"] == 1, roles
    assert by["Tt"]["role"] == "message_helper" and by["Tt"]["fields"] == ""
    for nm in ("a", "L", "ce", "Ke", "en", "ft", "Tt", "J", "H", "kt"):
        r = by[nm]
        assert r["adjacent_encoder"] == "yes", nm
        assert r["encoder_span"].endswith("..%d" % int(r["start"])), nm
    assert by["a"]["encoder_helper"] == "u" and by["a"]["encoder_span"] == "3240258..3240440"
    assert by["J"]["encoder_helper"] == "re" and by["J"]["encoder_span"] == "3264158..3264878"
    assert by["Tt"]["encoder_helper"] == "ct" and by["Tt"]["encoder_span"] == "3260053..3260259"
    assert by["_e"]["encoder_helper"] == "" and by["_e"]["adjacent_encoder"] == "" and by["_e"]["encoder_span"] == ""
    cnt = {"a": 2, "L": 3, "ce": 19, "Ke": 2, "en": 2, "ft": 2, "Tt": 3, "J": 5, "H": 4, "_e": 10, "kt": 2}
    for nm, c in cnt.items():
        assert int(by[nm]["subfield_count"]) == c, (nm, by[nm]["subfield_count"])
    assert by["J"]["fields"] == "PlayerMoneyChangeInfo;PlayerMoneyChangeInfoForGold"
    assert by["kt"]["fields"] == "GameMsgInfo;PBGameMsgInfo"
    assert by["ce"]["fields"] == "PrivateRoomConfigInfoV2"
    assert by["_e"]["fields"] == "SvrSocailTeamInfo"
    assert sum(int(r["length"]) for r in rows) == 6223


@test("ma_decoder_subfields")
def _():
    rows = read_csv(ANALYSIS / "Stage234_Ma_Decoder_Subfields.csv")
    assert len(rows) == 559, len(rows)
    parents = {r["parent"] for r in rows}
    assert len(parents) == 104
    assert all(int(r["field_number"]) == int(r["wire_tag"]) >> 3 for r in rows)
    kinds = Counter(r["ma_kind"] for r in rows)
    assert kinds["scalar"] == 494 and kinds["bigint"] == 27 and kinds["message"] == 23
    assert kinds["repeated_message"] == 8 and kinds["repeated_packed"] == 7, kinds
    pdec = {}
    for r in rows:
        pdec[r["parent"]] = r["parent_decoder"]
    assert sum(1 for v in pdec.values() if v == "inline") == 92
    assert sum(1 for v in pdec.values() if v.startswith("helper:")) == 12
    assert pdec["SvrSocailTeamInfo"] == "helper:_e" and pdec["ConfigCardInfo"] == "inline"
    assert pdec["PlayerMoneyChangeInfoForGold"] == "helper:J" and pdec["PBGameMsgInfo"] == "helper:kt"
    pat = Counter(r["decoder_pattern"] for r in rows)
    assert pat["scalar"] == 494 and pat["bigint"] == 27 and pat["helper_message"] == 16
    assert pat["inline_message"] == 6 and pat["inline_repeated_message"] == 6
    assert pat["repeated_packed_int32"] == 2 and pat["repeated_helper_message"] == 2
    assert pat["repeated_packed_bigint"] == 2 and pat["repeated_packed_int32_end"] == 2
    assert pat["repeated_packed_single_field"] == 1 and pat["qualified_helper_message"] == 1, pat
    by = {(r["parent"], r["subfield"], int(r["wire_tag"])): r for r in rows}
    for k, kind, detail, alt, pattern in (
        (("AppointmentKey", "AppointmentKey", 18), "scalar", "bytes", "", "scalar"),
        (("ConfigCardInfo", "ExtraInfo", 18), "message", "inline", "", "inline_message"),
        (("GameScoreValue", "GameScore", 10), "repeated_packed", "int64", "8", "repeated_packed_single_field"),
        (("RelationRoomInfo", "RelationRoomKey", 26), "message", "helper:C.si", "", "qualified_helper_message"),
        (("PlayerDetailInfo", "AvatarNewSkinItems", 290), "repeated_message", "helper:Tt", "", "repeated_helper_message"),
        (("TeamMatchInfo", "TeamList", 42), "message", "inline", "", "inline_message"),
        (("PVEStartParam", "AdditionItem", 18), "repeated_packed", "int32", "16", "repeated_packed_int32_end"),
        (("PrivateTableInfo", "PlayerScoreInfo", 90), "repeated_packed", "int64", "88", "repeated_packed_bigint"),
    ):
        r = by[k]
        assert r["ma_kind"] == kind and r["ma_detail"] == detail and r["ma_alt_tag"] == alt, (k, r)
        assert r["decoder_pattern"] == pattern, (k, r["decoder_pattern"])


@test("ma_stage232_crosscheck")
def _():
    rows = read_csv(ANALYSIS / "Stage234_Ma_Decoder_Crosscheck.csv")
    assert len(rows) == 559, len(rows)
    assert all(r["match"] == "yes" for r in rows)
    by = {(r["parent"], r["subfield"], int(r["wire_tag"])): r for r in rows}
    assert sum(1 for r in rows if r["ma_kind"] == "repeated_packed") == 7
    for k, mdetail, alt, note_part in (
        (("GameScoreValue", "GameScore", 10), "int64", "8", "single tag 8 / packed tag 10"),
        (("PrivateTableInfo", "PlayerScoreInfo", 90), "int64", "88", "single tag 88 / packed tag 90"),
        (("ReliefFundsInfo", "MoneyInBox", 18), "int64", "16", "single tag 16 / packed tag 18"),
        (("PVEStartParam", "AdditionItem", 18), "int32", "16", "packed elem int32"),
        (("MJSpecificInfo", "RankItem", 18), "int32", "16", "packed elem int32"),
        (("PlayerDetailInfo", "AvatarSkillID", 154), "int32", "152", "packed elem int32"),
    ):
        r = by[k]
        assert r["ma_kind"] == "repeated_packed" and r["ma_detail"] == mdetail and r["ma_alt_tag"] == alt, k
        assert note_part in r["note"], (k, r["note"])
    r = by[("NtfUpdateCamInfo", "UpdateCamInfo", 10)]
    assert r["ma_detail"] == "inline" and r["stage232_wire_kind"] == "message(D)" and "decoder inline" in r["note"]
    r = by[("RelationRoomInfo", "RelationRoomKey", 26)]
    assert r["ma_detail"] == "helper:C.si" and r["stage232_wire_kind"] == "message(C.u5)"
    r = by[("PlayerDetailInfo", "AvatarNewSkinItems", 290)]
    assert r["ma_detail"] == "helper:Tt" and r["stage232_wire_kind"] == "message(ct)"
    assert r["stage232_encoding"] == "repeated_message"
    r = by[("SvrSocailTeamInfo", "TeamType", 8)]
    assert "helper:_e" in r["note"] and r["match"] == "yes"
    r = by[("SvrSocailTeamInfo", "Relation", 74)]
    assert r["ma_detail"] == "helper:H" and r["stage232_wire_kind"] == "message(V)"
    assert sum(1 for r in rows if "Ba parent inline / Ma parent decoder helper:_e" in r["note"]) == 10


@test("helper_pair_map")
def _():
    rows = read_csv(ANALYSIS / "Stage234_Helper_Pair_Map.csv")
    assert len(rows) == 15, len(rows)
    by = {r["enc_helper"]: r for r in rows}
    exp = {"C.u5": ("helper:C.si", 1), "D": ("inline", 1), "E": ("helper:L", 1), "Et": ("helper:kt", 1),
           "Lt": ("helper:i", 2), "Oe": ("helper:Ke", 1), "V": ("helper:H", 1), "Z": ("helper:ce", 1),
           "ae": ("helper:Nt", 2), "an": ("helper:en", 1), "ct": ("helper:Tt", 3), "ee": ("helper:Q", 2),
           "tn": ("helper:ft", 2), "u": ("helper:a", 1), "inline": ("inline", 11)}
    assert set(by) == set(exp), set(by) ^ set(exp)
    for e, (tgt, n) in exp.items():
        r = by[e]
        assert r["dec_target"] == tgt and int(r["rows"]) == n, (e, r["dec_target"], r["rows"])
        assert r["dec_form"] == ("inline" if tgt == "inline" else "helper"), e
    assert "re" not in by
    assert int(by["inline"]["rows"]) == 11
    assert sum(int(r["rows"]) for r in rows) == 31
    assert by["D"]["note"] == "encoder helper D / decoder inline"
    assert "renamed" in by["ct"]["note"] and "renamed" in by["C.u5"]["note"]


@test("facts_and_summary")
def _():
    facts = {r["fact_id"]: r for r in read_csv(ANALYSIS / "Stage234_Field_Facts.csv")}
    assert list(facts) == ["F-%02d" % i for i in range(1, 11)]
    assert facts["F-01"]["value"] == "559 rows / 104 fields"
    assert facts["F-02"]["value"] == "559 / 559 match"
    assert facts["F-03"]["value"] == "scalar=494, bigint=27, message=23, repeated_message=8, repeated_packed=7"
    assert facts["F-04"]["value"] == "11 functions / 6223 bytes"
    assert facts["F-05"]["value"] == "10 / 10 adjacent"
    assert facts["F-06"]["value"] == "14 pairs + inline"
    assert facts["F-07"]["value"] == "8 rows"
    assert facts["F-08"]["value"] == "scalar=494, bigint=27, helper_message=16, inline_message=6, inline_repeated_message=6, repeated_packed_int32=2, repeated_helper_message=2, repeated_packed_bigint=2, repeated_packed_int32_end=2, repeated_packed_single_field=1, qualified_helper_message=1"
    assert facts["F-09"]["value"] == "SvrSocailTeamInfo inline(Ba) / helper:_e(Ma)"
    assert facts["F-10"]["value"] == "104/104 outer + 559/559 top-level rows"
    summ = json.loads((ANALYSIS / "Stage234_Machine_Summary.json").read_text(encoding="utf-8"))
    assert summ["restored"]["total_files"] == 11 and summ["restored"]["total_bytes"] == 6223
    assert summ["restored"]["decoder_helpers"] == 11 and summ["restored"]["field_decoder_helpers"] == 10
    assert summ["tables"]["ma_top_rows"] == 559 and summ["tables"]["ma_outer_fields"] == 104
    assert summ["tables"]["crosscheck_match"] == 559 and summ["tables"]["missing"] == 0 and summ["tables"]["extra"] == 0
    assert summ["tables"]["inline_parents"] == 92 and summ["tables"]["helper_parents"] == 12
    assert summ["tables"]["pair_rows"] == 15 and summ["tables"]["pair_conflicts"] == 0
    assert summ["key_values"]["adjacent_pairs"] == 10 and summ["key_values"]["new_pattern_rows"] == 8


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
            "schema": "stage234.tool_selftest.v1", "stage": 234,
            "generated_at_utc": _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "tests_total": len(RESULTS), "tests_passed": passed, "tests_failed": failed, "results": RESULTS,
        }, ensure_ascii=False, indent=2), encoding="utf-8")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
