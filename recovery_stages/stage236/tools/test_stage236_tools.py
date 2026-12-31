#!/usr/bin/env python3
"""Self-tests for Stage236 module 72595 (namespace C) RelationRoomKey codec + RelationRoomInviteInfo decoder kit."""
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
ANALYSIS = KIT / "analysis" / "stage236"
RESTORED = KIT / "restored"

spec = importlib.util.spec_from_file_location("stage236_restore", str(TOOLS / "stage236_restore.py"))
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
    rows = read_csv(ANALYSIS / "Stage236_Source_Index.csv")
    assert len(rows) == 6, len(rows)
    assert sum(int(r["length"]) for r in rows) == 3975
    exp = {"module_72595_RelationRoomKey": (3443236, 2031), "C": (3443321, 86), "y": (3443407, 325),
           "G": (3443732, 513), "D": (3444245, 263), "b": (3444508, 757)}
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
    rows = read_csv(ANALYSIS / "Stage236_Source_Index.csv")
    checked = 0
    for r in rows:
        text = (KIT / r["restored_path"]).read_text(encoding="utf-8")
        if r["category"] == "module":
            code = "const __M = {" + text + "};"
        else:
            code = text + "\n"
        with tempfile.TemporaryDirectory() as td:
            probe = Path(td) / "probe.js"
            probe.write_text(code, encoding="utf-8")
            rr = subprocess.run(["node", "--check", str(probe)], capture_output=True, text=True)
            assert rr.returncode == 0, "%s: %s" % (r["symbol"], (rr.stderr or "")[:300])
        checked += 1
    assert checked == 6, checked


@test("c_namespace_functions")
def _():
    rows = read_csv(ANALYSIS / "Stage236_C_Namespace_Functions.csv")
    assert len(rows) == 5, len(rows)
    by = {r["function"]: r for r in rows}
    assert [r["function"] for r in rows] == ["C", "y", "G", "D", "b"]
    assert [r["export"] for r in rows] == ["", "u5", "si", "F4", "ms"]
    assert [r["role"] for r in rows] == ["default_ctor", "encoder", "decoder", "normalizer", "decoder"]
    assert [int(r["fields_count"]) for r in rows] == [6, 6, 6, 6, 8]
    assert [int(r["length"]) for r in rows] == [86, 325, 513, 263, 757]
    for a, b in zip(rows, rows[1:]):
        assert a["end_exclusive"] == b["start"], (a["function"], b["function"])
    assert by["C"]["fields"] == "CreateUin,ServerId,RoomId,TableId,CreateTs,CreateSeq"
    exp = "CreateUin(8),ServerId(16),RoomId(24),TableId(32),CreateTs(40),CreateSeq(48)"
    assert by["y"]["fields"] == exp and by["G"]["fields"] == exp
    assert by["D"]["fields"] == "CreateUin,ServerId,RoomId,TableId,CreateTs,CreateSeq"
    assert by["b"]["fields"] == "RelationRoomKey(10),SceneId(16),InviteSrc(24),NickLen(32),Nick(42),HeadUrlLen(48),HeadUrl(58),RoomNumber(64)"


@test("relation_room_key_fields")
def _():
    rows = read_csv(ANALYSIS / "Stage236_RelationRoomKey_Fields.csv")
    assert len(rows) == 6, len(rows)
    exp = [("CreateUin", 8, "uint32"), ("ServerId", 16, "int32"), ("RoomId", 24, "int32"),
           ("TableId", 32, "int32"), ("CreateTs", 40, "uint32"), ("CreateSeq", 48, "uint32")]
    for r, (field, tag, typ) in zip(rows, exp):
        assert r["field"] == field and int(r["wire_tag"]) == tag and int(r["field_number"]) == tag >> 3, r
        assert r["enc_wire_kind"] == typ and r["dec_wire_kind"] == typ, r
        assert r["normalizer_default"] == "0" and r["in_ctor"] == "yes" and r["match"] == "yes", r


@test("invite_info_fields")
def _():
    rows = read_csv(ANALYSIS / "Stage236_RelationRoomInviteInfo_Fields.csv")
    assert len(rows) == 8, len(rows)
    exp = [("RelationRoomKey", 10, "message", "message(G)"), ("SceneId", 16, "scalar", "int32"),
           ("InviteSrc", 24, "scalar", "int32"), ("NickLen", 32, "scalar", "int32"),
           ("Nick", 42, "scalar", "bytes"), ("HeadUrlLen", 48, "scalar", "int32"),
           ("HeadUrl", 58, "scalar", "bytes"), ("RoomNumber", 64, "scalar", "int32")]
    for r, (field, tag, kind, detail) in zip(rows, exp):
        assert r["field"] == field and int(r["wire_tag"]) == tag and int(r["field_number"]) == tag >> 3, r
        assert r["ma_kind"] == kind and r["ma_detail"] == detail, r
    by = {r["field"]: r for r in rows}
    assert by["RelationRoomKey"]["default"] == "void 0" and "G (si)" in by["RelationRoomKey"]["note"]
    assert by["Nick"]["default"] == "new Uint8Array(0)" and by["HeadUrl"]["default"] == "new Uint8Array(0)"


@test("deep_nested_extension")
def _():
    rows = read_csv(ANALYSIS / "Stage236_Deep_Nested_Extension.csv")
    assert len(rows) == 12, len(rows)
    assert all(r["match"] == "yes" for r in rows)
    assert all(r["encoding"] == "scalar" for r in rows)
    d = Counter(r["depth"] for r in rows)
    assert d["2"] == 6 and d["3"] == 6, d
    r2 = [r for r in rows if r["depth"] == "2"]
    r3 = [r for r in rows if r["depth"] == "3"]
    assert all(r["root"] == "RelationRoomInfo.RelationRoomKey" for r in r2)
    assert all(r["root"] == "SvrSocailTeamInfo.Relation" for r in r3)
    assert all(r["path"].startswith("RelationRoomInfo.RelationRoomKey.") for r in r2)
    assert all(r["path"].startswith("SvrSocailTeamInfo.Relation.RelationRoomKey.") for r in r3)
    assert [int(r["wire_tag"]) for r in r2] == [8, 16, 24, 32, 40, 48]
    assert [r["subfield"] for r in r2] == ["CreateUin", "ServerId", "RoomId", "TableId", "CreateTs", "CreateSeq"]
    assert all(r["enc_wire_kind"] == r["dec_wire_kind"] for r in rows)
    assert "C.u5" in r2[0]["note"] and "C.si" in r2[0]["note"]


@test("facts_and_summary")
def _():
    facts = {r["fact_id"]: r for r in read_csv(ANALYSIS / "Stage236_Field_Facts.csv")}
    assert list(facts) == ["F-%02d" % i for i in range(1, 11)]
    assert facts["F-01"]["value"] == "2031 bytes + 5 functions / 1944 bytes"
    assert facts["F-02"]["value"] == "6 fields"
    assert facts["F-03"]["value"] == "6 / 6 match"
    assert facts["F-04"]["value"] == "8 fields"
    assert facts["F-05"]["value"] == "module 22036 decoder Ze field 4 tag 34"
    assert facts["F-06"]["value"] == "2 instances / 12 extension rows / 12 match"
    assert facts["F-07"]["value"] == "192 + 12 = 204 rows; 31 / 31 roots expanded"
    assert facts["F-08"]["value"] == "6 slices / 3975 bytes"
    assert facts["F-09"]["value"] == "module 65333 (C) + module 22036 (y) + bootstrap"
    assert facts["F-10"]["value"] == "Stage235 192 + 12 = 204; pair map unchanged"
    summ = json.loads((ANALYSIS / "Stage236_Machine_Summary.json").read_text(encoding="utf-8"))
    assert summ["restored"]["total_files"] == 6 and summ["restored"]["total_bytes"] == 3975
    assert summ["restored"]["module_slices"] == 1 and summ["restored"]["function_slices"] == 5
    assert summ["tables"]["c_functions"] == 5 and summ["tables"]["relation_room_key_fields"] == 6
    assert summ["tables"]["relation_room_key_match"] == 6 and summ["tables"]["relation_room_invite_info_fields"] == 8
    assert summ["tables"]["deep_nested_extension_rows"] == 12 and summ["tables"]["deep_nested_extension_match"] == 12
    kv = summ["key_values"]
    assert kv["module_id"] == 72595 and kv["module_bytes"] == 2031 and kv["function_bytes"] == 1944
    assert kv["stage235_nested_rows"] == 192 and kv["nested_rows_after"] == 204
    assert kv["unresolved_roots_after"] == 0 and kv["ms_call_site"] == 3229462
    assert kv["ze_span"] == [3228934, 3229729]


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
    assert sha256_file(s / "stage235_kit/analysis/stage235/Stage235_Progress_Report.md") == \
        "a0b0304ccaa89259a30ff5fca5d2de46397d8bd40afed5dd98557c6823a93383"
    assert sha256_file(s / "stage235_kit/analysis/stage235/Stage235_Source_Index.csv") == \
        "0c37a48a88b91e337d3c60b371f3e4329368afdf443e0e0d765e4b21656b1452"
    assert sha256_file(s / "stage235_kit/analysis/stage235/Stage235_Nested_Encoder_Subfields.csv") == \
        "ac5100593a4f3f4c99bfea083f63a7967878c9772763ad397fd5bf2ff3948c4b"
    assert sha256_file(s / "stage235_kit/analysis/stage235/Stage235_Nested_Crosscheck.csv") == \
        "f170fed0389d555ce1ae4e5bf9f82852f7db084d9fc037eb1d4364f7104e983d"
    assert sha256_file(s / "stage235_kit/analysis/stage235/Stage235_Nested_Roots.csv") == \
        "20a8aa7e0f2496ecc507fd41b26b9b8b99201f2330502573112b675dd99a4d68"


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
            "schema": "stage236.tool_selftest.v1", "stage": 236,
            "generated_at_utc": _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "tests_total": len(RESULTS), "tests_passed": passed, "tests_failed": failed, "results": RESULTS,
        }, ensure_ascii=False, indent=2), encoding="utf-8")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
