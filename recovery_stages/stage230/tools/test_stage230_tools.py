#!/usr/bin/env python3
"""Self-tests for Stage230 OtherInfo tag map + field encoders + module 20939 kit (static, read-only)."""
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
ANALYSIS = KIT / "analysis" / "stage230"
RESTORED = KIT / "restored"

spec = importlib.util.spec_from_file_location("stage230_restore", str(TOOLS / "stage230_restore.py"))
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
    rows = read_csv("Stage230_Source_Index.csv")
    assert len(rows) == 10, len(rows)
    assert sum(int(r["length"]) for r in rows) == 15393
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
    for r in read_csv("Stage230_Source_Index.csv"):
        p = KIT / r["restored_path"]
        text = p.read_text(encoding="utf-8")
        if r["category"] == "module":
            code = "const __M = {\n" + text + "\n};\n"
        else:
            code = text + "\n"
        with tempfile.TemporaryDirectory() as td:
            probe = Path(td) / "probe.js"
            probe.write_text(code, encoding="utf-8")
            rr = subprocess.run(["node", "--check", str(probe)], capture_output=True, text=True)
            assert rr.returncode == 0, "%s: %s" % (r["restored_path"], (rr.stderr or "")[:300])
        checked += 1
    assert checked == 10, checked


@test("module_20939_presets_restored")
def _():
    t = restored_text("modules/module_20939_GameConfigPresets.module.js")
    assert t.startswith("20939:function(rn,be,t){t.d(be,{Kv:()=>Ie,mV:()=>We});")
    assert t.endswith("Ie.IsLordViewChair=()=>!1},")
    assert len(t.encode("utf-8")) == 12393
    assert t.count("IsPauseMsgCrossStageGameResult") == 3
    assert t.count("IsPauseMsgCrossStageGameResult=!1") == 3
    assert "IsPauseMsgCrossStageGameResult=!0" not in t
    assert t.count("=") == 483


@test("money_change_encoder_restored")
def _():
    t = restored_text("functions/codec/65333_MoneyChangeEncoder_re.function.js")
    assert t.startswith("function re(Pe,Qt=e.Writer.create()){if(Pe.MoneyChangeReason!==0&&Qt.uint32(8).int32(Pe.MoneyChangeReason),")
    assert len(t) == 720
    assert t.count("BigInt.asIntN(64,") == 2
    assert "value provided for field message.MoneyChangeValue of type int64 too large" in t
    assert "value provided for field message.MoneyCurValue of type int64 too large" in t
    assert "Qt.uint32(16).int64(Pe.MoneyChangeValue.toString())" in t
    assert "Qt.uint32(24).int64(Pe.MoneyCurValue.toString())" in t
    assert "Pe.ServiceTag!==0&&Qt.uint32(32).int32(Pe.ServiceTag)" in t
    assert "Pe.NoNeedDiBao!==0&&Qt.uint32(40).uint32(Pe.NoNeedDiBao)" in t


@test("field_encoders_restored")
def _():
    base = "data/otherinfo_fields/"
    expect = {
        "PlayerCountNormalItemChangeInfo": (542, 114),
        "UpdateTransparentInfo": (523, 666),
        "RelationRoomServerInfo": (242, 730),
        "NextSceneInfo": (174, 834),
        "PlayerAvatarChangeInfo": (416, 122),
        "ExitPlayerInfo": (182, 162),
        "PlayerMoneyChangeInfo": (93, 98),
        "PlayerMoneyChangeInfoForGold": (108, 698),
    }
    for f, (ln, tag) in expect.items():
        t = restored_text(base + f + ".data.js")
        assert len(t) == ln, (f, len(t))
        assert t.startswith("Pe." + f + "!==void 0&&"), f
        assert t.endswith("Qt.uint32(%d).fork()).ldelim()" % tag), (f, t[-50:])
    t = restored_text(base + "PlayerCountNormalItemChangeInfo.data.js")
    for s in ("Qe.uint32(8).int32(M.ItemChangeReason)", "Qe.uint32(16).int32(M.ItemID)", "Qe.uint32(24).int32(M.ItemChangeCount)",
              "Qe.uint32(32).int32(M.ItemCurCount)", "Qe.uint32(40).int32(M.ItemValidTime)", "Qe.uint32(48).int32(M.ItemSeq)",
              "Qe.uint32(56).int32(M.IsAirDropBox)"):
        assert s in t, s
    t = restored_text(base + "NextSceneInfo.data.js")
    assert "M.NextSceneID!==0&&Qe.uint32(8).int32(M.NextSceneID)" in t
    t = restored_text(base + "RelationRoomServerInfo.data.js")
    assert 'M.RoomNumber!==""&&Qe.uint32(10).string(M.RoomNumber)' in t and "M.OwnerUin!==0&&Qe.uint32(16).uint32(M.OwnerUin)" in t
    t = restored_text(base + "UpdateTransparentInfo.data.js")
    assert "M.Uin!==0&&Qe.uint32(8).uint32(M.Uin)" in t and "an(M.ClientTransparentInfo,Qe.uint32(26).fork())" in t and "tn(M.ClientTransparentInfo3D,Qe.uint32(42).fork())" in t
    t = restored_text(base + "PlayerAvatarChangeInfo.data.js")
    assert "M.ChangeType!==0&&Qe.uint32(8).int32(M.ChangeType)" in t and "ae(M.CurAvatar,Qe.uint32(18).fork())" in t and "ct(M.CurAvatarNewSkinInfo,Qe.uint32(34).fork())" in t
    t = restored_text(base + "ExitPlayerInfo.data.js")
    assert "M.nStandUpReason!==0&&Qe.uint32(8).int32(M.nStandUpReason)" in t
    assert restored_text(base + "PlayerMoneyChangeInfo.data.js") == \
        "Pe.PlayerMoneyChangeInfo!==void 0&&re(Pe.PlayerMoneyChangeInfo,Qt.uint32(98).fork()).ldelim()"
    assert restored_text(base + "PlayerMoneyChangeInfoForGold.data.js") == \
        "Pe.PlayerMoneyChangeInfoForGold!==void 0&&re(Pe.PlayerMoneyChangeInfoForGold,Qt.uint32(698).fork()).ldelim()"


@test("outer_tag_map_matches_value_default_fields")
def _():
    rows = read_csv("Stage230_OtherInfo_Tag_Map.csv")
    assert len(rows) == 104, len(rows)
    tags = [int(r["wire_tag"]) for r in rows]
    assert tags == sorted(tags) and len(set(tags)) == 104, "tags not strictly increasing"
    assert all(int(r["wire_type"]) == 2 for r in rows)
    assert all(int(r["field_number"]) == int(r["wire_tag"]) >> 3 for r in rows)
    assert tags[0] == 10 and tags[-1] == 834
    assert [int(r["field_number"]) for r in rows] == list(range(1, 105))
    by = {r["field"]: r for r in rows}
    for f, tag in (("AppointmentKey", 10), ("PlayerMoneyChangeInfo", 98), ("PlayerCountNormalItemChangeInfo", 114),
                   ("PlayerAvatarChangeInfo", 122), ("ExitPlayerInfo", 162), ("UpdateTransparentInfo", 666),
                   ("PlayerMoneyChangeInfoForGold", 698), ("RelationRoomServerInfo", 730), ("NextSceneInfo", 834)):
        assert int(by[f]["wire_tag"]) == tag, (f, by[f]["wire_tag"])
    assert by["PlayerMoneyChangeInfo"]["encoding"] == "helper:re"
    assert by["AppointmentKey"]["encoding"] == "helper:u"
    assert by["NextSceneInfo"]["encoding"] == "inline"
    inline = sum(1 for r in rows if r["encoding"] == "inline")
    assert inline == 93 and 104 - inline == 11
    # field set equals Stage229 Value default `_a` fields
    val_txt = (R24.SCRATCH / "stage229_kit/restored/functions/codec/65333_Value_default__a.function.js").read_text(encoding="utf-8")
    val_fields = re.findall(r"([A-Za-z0-9_$]+):void 0", val_txt)
    assert set(val_fields) == set(by), "outer map field set differs from _a"
    assert [r["field"] for r in rows] == val_fields, "declaration order differs from _a"


@test("subfield_tags_and_facts_counted")
def _():
    rows = read_csv("Stage230_OtherInfo_Subfield_Tags.csv")
    assert len(rows) == 25, len(rows)
    by = {(r["parent"], r["subfield"]): r for r in rows}
    assert by[("PlayerCountNormalItemChangeInfo", "ItemChangeReason")]["wire_tag"] == "8"
    assert by[("PlayerCountNormalItemChangeInfo", "IsAirDropBox")]["wire_tag"] == "56"
    assert by[("UpdateTransparentInfo", "ClientTransparentInfo")]["wire_kind"] == "message(an)"
    assert by[("UpdateTransparentInfo", "ClientTransparentInfo3D")]["wire_kind"] == "message(tn)"
    assert by[("PlayerAvatarChangeInfo", "CurAvatarNewSkinInfo")]["wire_kind"] == "message(ct)"
    assert by[("NextSceneInfo", "NextSceneID")]["wire_tag"] == "8"
    assert by[("RelationRoomServerInfo", "RoomNumber")]["wire_kind"] == "string"
    assert by[("ExitPlayerInfo", "nStandUpReason")]["wire_tag"] == "8"
    assert by[("PlayerMoneyChangeInfo/ForGold(via re)", "MoneyChangeValue")]["wire_kind"] == "int64"
    assert by[("PlayerMoneyChangeInfo/ForGold(via re)", "MoneyCurValue")]["wire_tag"] == "24"
    facts = {r["fact_id"]: r for r in read_csv("Stage230_Field_Codec_Facts.csv")}
    assert list(facts) == ["F-%02d" % i for i in range(1, 11)]
    assert facts["F-01"]["value"] == "104"
    assert facts["F-02"]["value"] == "10..834 (field 1..104)"
    assert facts["F-03"]["value"] == "inline=93, helper=11"
    assert facts["F-04"]["value"] == "114/666/730/834/122/162/98/698"
    assert facts["F-05"]["value"] == "25"
    assert facts["F-06"]["value"] == "MoneyChangeValue(16)/MoneyCurValue(24) int64 via BigInt.asIntN(64) range check"
    assert facts["F-07"]["value"] == "12389 chars / 12393 bytes"
    assert "1248001/1252708/1254924" in facts["F-07"]["evidence"]
    assert facts["F-08"]["value"] == "0 in core"
    assert facts["F-09"]["value"] == "Ba 52832 / Ma 68333 / $a 37126 chars"
    assert facts["F-10"]["value"] == "10 slices / 15393 bytes"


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
            "schema": "stage230.tool_selftest.v1", "stage": 230,
            "generated_at_utc": _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "tests_total": len(RESULTS), "tests_passed": passed, "tests_failed": failed, "results": RESULTS,
        }, ensure_ascii=False, indent=2), encoding="utf-8")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
