#!/usr/bin/env python3
"""Self-tests for Stage237 default-shape constructors (96 ctors, 544 fields) kit."""
from __future__ import annotations

import argparse
import csv
import datetime as _dt
import hashlib
import importlib.util
import json
import subprocess
import tempfile
from collections import Counter, defaultdict
from pathlib import Path

KIT = Path(__file__).resolve().parent.parent
TOOLS = KIT / "tools"
ANALYSIS = KIT / "analysis" / "stage237"
RESTORED = KIT / "restored"

spec = importlib.util.spec_from_file_location("stage237_restore", str(TOOLS / "stage237_restore.py"))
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
    rows = read_csv(ANALYSIS / "Stage237_Source_Index.csv")
    assert len(rows) == 96, len(rows)
    assert sum(int(r["length"]) for r in rows) == 10446
    files = sorted(p.name for p in (RESTORED / "functions/ctors").glob("*.js"))
    assert len(files) == 96, len(files)
    assert len(set(f.lower() for f in files)) == 96
    seen = set()
    for r in rows:
        assert r["restored_path"] not in seen, r["restored_path"]
        seen.add(r["restored_path"])
        assert r["restored_path"].startswith("restored/functions/ctors/65333_Ctor_"), r["restored_path"]
        member_path = r["package"][: -len(".wxapkg")] + "/" + r["member"].lstrip("/")
        src = R24.read_text(R.DEFAULT_EXTRACTED / member_path)
        s, e = int(r["start"]), int(r["end_exclusive"])
        text = (KIT / r["restored_path"]).read_text(encoding="utf-8")
        assert src[s:e] == text, "slice mismatch " + r["restored_path"]
        assert len(text.encode("utf-8")) == int(r["length"]), "len mismatch " + r["restored_path"]
        assert sha256_file(KIT / r["restored_path"]) == r["sha256"], "sha mismatch " + r["restored_path"]
        assert text.startswith("function " + r["symbol"] + "(){return{"), r["symbol"]
        assert text.endswith("}}"), r["symbol"]
    assert len(seen) == 96


@test("restored_js_syntax_valid")
def _():
    rows = read_csv(ANALYSIS / "Stage237_Source_Index.csv")
    checked = 0
    for r in rows:
        text = (KIT / r["restored_path"]).read_text(encoding="utf-8")
        with tempfile.TemporaryDirectory() as td:
            probe = Path(td) / "probe.js"
            probe.write_text(text + "\n", encoding="utf-8")
            rr = subprocess.run(["node", "--check", str(probe)], capture_output=True, text=True)
            assert rr.returncode == 0, "%s: %s" % (r["symbol"], (rr.stderr or "")[:300])
        checked += 1
    assert checked == 96, checked


@test("ctors_table")
def _():
    rows = read_csv(ANALYSIS / "Stage237_Ctors.csv")
    assert len(rows) == 96, len(rows)
    by = {r["ctor"]: r for r in rows}
    assert len(by) == 96
    exp = {"Xe": (3253547, 73, 2), "r": (3239864, 320, 19), "Be": (3253484, 63, 2), "pn": (3277560, 136, 6),
           "Pt": (3263550, 306, 20), "he": (3263856, 93, 5), "Rn": (681, None, 37), "bn": (578, None, 36),
           "X": (3242503, 376, 19), "n": (3240184, 74, 2), "$": (3266159, 54, 2), "K": (3270016, 60, 3),
           "U": (3266078, 35, 1), "Dn": (3277894, 31, 1), "Vt": (3272023, 31, 1)}
    for nm, (a, b, fc) in exp.items():
        rr = by[nm]
        if b is None:
            assert int(rr["length"]) == a and int(rr["field_count"]) == fc, nm
        else:
            assert int(rr["start"]) == a and int(rr["length"]) == b and int(rr["field_count"]) == fc, nm
    assert by["Xe"]["fields"] == "CompeteBufferLen;CompeteBuffer" and by["Xe"]["defaults"] == "0=1;bytes=1"
    assert by["Xe"]["used_by"] == "$a:CompeteBuffer"
    assert by["n"]["used_by"] == "helper:o"
    assert by["K"]["used_by"] == "helper:Ct"
    assert by["Ht"]["used_by"] == "helper:At"
    assert by["x"]["used_by"] == "helper:ht"
    assert by["bn"]["used_by"] == "helper:bt"
    assert by["he"]["defaults"] == "0=4;bytes=1"
    assert all(";" not in r["used_by"].split(":", 1)[1] for r in rows)
    assert sum(int(r["field_count"]) for r in rows) == 544


@test("ctor_fields_table")
def _():
    rows = read_csv(ANALYSIS / "Stage237_Ctor_Fields.csv")
    assert len(rows) == 544, len(rows)
    dist = Counter(r["default"] for r in rows)
    assert dist["0"] == 420 and dist["new Uint8Array(0)"] == 59 and dist["BigInt(0)"] == 25, dist
    assert dist["void 0"] == 20 and dist["[]"] == 15 and dist['""'] == 5, dist
    per = defaultdict(list)
    for r in rows:
        per[r["ctor"]].append(r)
    for c, lst in per.items():
        assert [int(x["seq"]) for x in lst] == list(range(1, len(lst) + 1)), c
    assert len(per) == 96
    assert len(per["Rn"]) == 37 and len(per["bn"]) == 36 and len(per["X"]) == 19 and len(per["r"]) == 19
    by = {(r["ctor"], r["field"]): r["default"] for r in rows}
    assert by[("Xe", "CompeteBufferLen")] == "0" and by[("Xe", "CompeteBuffer")] == "new Uint8Array(0)"
    assert by[("x", "MoneyChangeValue")] == "BigInt(0)" and by[("x", "MoneyCurValue")] == "BigInt(0)"
    assert by[("K", "AvatarID")] == "0" and by[("K", "AvatarSeqNum")] == "0"
    assert by[("n", "AppointmentKey")] == "new Uint8Array(0)"
    assert any(r["ctor"] == "n" and r["default"] == "0" and r["seq"] == "1" for r in rows)
    assert per["n"][0]["field"] == "AppointmentKeyLen"
    assert by[("mi", "WxAppLetOpenID")] == '""' and by[("mi", "WxAppLetOpenKey")] == '""'
    void0 = [r for r in rows if r["default"] == "void 0"]
    assert len(void0) == 20
    arr = [r for r in rows if r["default"] == "[]"]
    assert len(arr) == 15 and any(r["field"] == "Actors" for r in arr) and any(r["field"] == "Ticket" for r in arr)


@test("normalizer_crosscheck")
def _():
    rows = read_csv(ANALYSIS / "Stage237_Normalizer_Crosscheck.csv")
    assert len(rows) == 104, len(rows)
    assert all(r["norm_match"].startswith("yes") for r in rows)
    assert all(r["decoder_match"] == "yes" for r in rows)
    by = {r["field"]: r for r in rows}
    lits = sorted(f for f, r in by.items() if r["normalizer_ctor"] == "{literal}")
    assert lits == ["LogoutPlayerInfo", "OBMatchInfo", "RtiEventScope"], lits
    for f in lits:
        assert by[f]["ma_decoder_ctor"] == "{literal}" and by[f]["norm_match"] == "yes(literal)"
    r = by["CompeteBuffer"]
    assert r["form"] == "inline" and r["normalizer_ctor"] == "Xe" and r["ctor_fields"] == "2" and r["expr_fields"] == "2"
    assert r["ma_decoder_ctor"] == "Xe"
    r = by["AppointmentKey"]
    assert r["form"] == "helper:o" and r["normalizer_ctor"] == "n" and r["ma_decoder_ctor"] == "n"
    r = by["TDR2PBTClientInfo"]
    assert r["normalizer_ctor"] == "r" and r["ctor_fields"] == "19" and r["expr_fields"] == "19"
    assert sum(1 for r in rows if r["form"] == "inline") == 83
    assert sum(1 for r in rows if r["form"].startswith("helper:")) == 21


@test("helper_ctor_crosscheck")
def _():
    rows = read_csv(ANALYSIS / "Stage237_Helper_Ctor_Crosscheck.csv")
    assert len(rows) == 24, len(rows)
    m = Counter(r["match"] for r in rows)
    assert m["yes"] == 20 and m["literal"] == 4, m
    by = {r["helper"]: r for r in rows}
    for h, c, n in (("At", "Ht", 4), ("In", "Rn", 37), ("bt", "bn", 36), ("We", "X", 19), ("Ct", "K", 3),
                    ("ht", "x", 5), ("o", "n", 2), ("ye", "se", 4), ("yt", "$", 2)):
        r = by[h]
        assert r["default_ctor"] == c and r["ctor_fields"] == str(n) and r["normalized_fields"] == str(n) and r["match"] == "yes", h
    for h in ("Wt", "An", "N", "Zn"):
        assert by[h]["default_ctor"] == "{literal}" and by[h]["match"] == "literal"


@test("facts_and_summary")
def _():
    facts = {r["fact_id"]: r for r in read_csv(ANALYSIS / "Stage237_Field_Facts.csv")}
    assert list(facts) == ["F-%02d" % i for i in range(1, 11)]
    assert facts["F-01"]["value"] == "96 functions / 10446 bytes"
    assert facts["F-02"]["value"] == "544 fields"
    assert "0=420, new Uint8Array(0)=59, BigInt(0)=25, void 0=20, []=15" in facts["F-02"]["evidence"]
    assert facts["F-03"]["value"] == "96 / 96 pure ctors"
    assert facts["F-04"]["value"] == "80 / 80 ctor fields == assigned fields (+3 literal)"
    assert facts["F-05"]["value"] == "104 / 104 match"
    assert facts["F-06"]["value"] == "20 / 24 helpers (4 literal)"
    assert facts["F-07"]["value"] == "largest Rn(681B,37f); smallest Dn(31B)"
    assert facts["F-08"]["value"] == "1:1 (no shared ctor name)"
    assert facts["F-09"]["value"] == "_a top-level (104 fields void 0) + 100 per-message ctors"
    assert facts["F-10"]["value"] == "104/104 fields + 24/24 helpers + 96 new slices"
    summ = json.loads((ANALYSIS / "Stage237_Machine_Summary.json").read_text(encoding="utf-8"))
    assert summ["restored"]["total_files"] == 96 and summ["restored"]["total_bytes"] == 10446
    assert summ["tables"]["ctor_fields"] == 544 and summ["tables"]["normalizer_match"] == 104
    assert summ["tables"]["decoder_match"] == 104 and summ["tables"]["helper_match"] == 20
    kv = summ["key_values"]
    assert kv["ctor_union"] == 100 and kv["used_by_inline"] == 80 and kv["used_by_helpers"] == 20
    assert kv["new_slices"] == 96 and kv["inline_ctor_fields"] == 401 and kv["helper_ctor_fields"] == 151
    assert kv["already_sliced_stage233"] == ["Wt", "An", "N", "Zn"]
    assert kv["literal_inline_fields"] == ["LogoutPlayerInfo", "OBMatchInfo", "RtiEventScope"]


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
    assert sha256_file(s / "stage236_kit/analysis/stage236/Stage236_Progress_Report.md") == \
        "472cf31cacffeb2344fd84a265ed077eb239eb9ee91ed61bd3d900efdd6473f7"
    assert sha256_file(s / "stage236_kit/analysis/stage236/Stage236_Source_Index.csv") == \
        "3050ac59025e728b4a36afc6f98f02efb012434041aee83245bee48ba87b902f"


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
            "schema": "stage237.tool_selftest.v1", "stage": 237,
            "generated_at_utc": _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "tests_total": len(RESULTS), "tests_passed": passed, "tests_failed": failed, "results": RESULTS,
        }, ensure_ascii=False, indent=2), encoding="utf-8")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
