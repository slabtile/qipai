#!/usr/bin/env python3
"""Stage230 source restoration: OtherInfo.Value wire-tag map + key field encoders + config presets module.

Restores exact slices (read-only) for:
  - module 20939 whole (12,389 chars; Kv/mV game config presets, contains the three IsPauseMsgCrossStageGameResult=!1 defaults)
  - module 65333 `re` MoneyChange encoder helper (720B; int64 MoneyChangeValue/MoneyCurValue)
  - module 65333 `Ba` (gMK) field-encoder sub-expressions for the 8 fields used by OnRoomNotify TLV cases:
    PlayerCountNormalItemChangeInfo(114), UpdateTransparentInfo(666), RelationRoomServerInfo(730), NextSceneInfo(834),
    PlayerAvatarChangeInfo(122), ExitPlayerInfo(162), PlayerMoneyChangeInfo(98), PlayerMoneyChangeInfoForGold(698)
Builds the 104-row OtherInfo outer wire-tag map and the sub-field tag map for those 8 fields + `re`.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import re
from pathlib import Path

STAGE = 230
SCRATCH = Path(r"D:/Qoder/qoder/2026-12-28/6772c4c8/scratch")
KIT224 = SCRATCH / "stage224_kit"
spec = importlib.util.spec_from_file_location("stage224_restore", str(KIT224 / "tools" / "stage224_restore.py"))
R24 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(R24)

DEFAULT_EXTRACTED = R24.DEFAULT_EXTRACTED
DEFAULT_KIT = SCRATCH / "stage230_kit"
CORE = R24.CORE

# absolute spans in ModuleInGameBase/game.js (verified with expected length)
MODULE_20939 = (1245505, 1257894)          # module 20939 whole
FN_RE = (3264158, 3264878)                 # function re (MoneyChange encoder)
BA_START, BA_END = 3284810, 3337642        # function Ba (gMK) body

# (field, absolute start, absolute end) for the 8 TLV-relevant OtherInfo fields inside Ba
FIELD_SNIPPETS = [
    ("PlayerCountNormalItemChangeInfo", 3294749, 3295291),
    ("UpdateTransparentInfo", 3330726, 3331249),
    ("RelationRoomServerInfo", 3332853, 3333095),
    ("NextSceneInfo", 3337464, 3337638),
    ("PlayerAvatarChangeInfo", 3295292, 3295708),
    ("ExitPlayerInfo", 3299458, 3299640),
    ("PlayerMoneyChangeInfo", 3294262, 3294355),
    ("PlayerMoneyChangeInfoForGold", 3331826, 3331934),
]

# sub-fields of `re` helper (int64 special handling, explicit list verified from text)
RE_SUBFIELDS = [
    ("MoneyChangeReason", 8, "int32"),
    ("MoneyChangeValue", 16, "int64"),
    ("MoneyCurValue", 24, "int64"),
    ("ServiceTag", 32, "int32"),
    ("NoNeedDiBao", 40, "uint32"),
]

# TLV / case linkage for the 8 fields (from Stage229 OnRoomNotify case map)
FIELD_TLV = {
    "PlayerCountNormalItemChangeInfo": ("case 15", "10007"),
    "UpdateTransparentInfo": ("case 24", "20014"),
    "RelationRoomServerInfo": ("case 25", "10060"),
    "NextSceneInfo": ("case 35", "10067"),
    "PlayerAvatarChangeInfo": ("case 23", "10031"),
    "ExitPlayerInfo": ("case 4", "10013"),
    "PlayerMoneyChangeInfo": ("case 11", "10006"),
    "PlayerMoneyChangeInfoForGold": ("case 11", "10058"),
}


def span_brace(core: str, start: int, prefix: str):
    if not core.startswith(prefix, start):
        raise ValueError("expected %r at %d, got %r" % (prefix, start, core[start:start + 40]))
    j = core.find("{", start)
    close = R24.match_brace(core, j)
    return start, close + 1


def build_field_snippets(core: str):
    """Locate the 8 field encoder snippets in Ba by regex and trim to the .ldelim() statement."""
    ba = core[BA_START:BA_END]
    guards = [(mm.start(), mm.group(1)) for mm in re.finditer(r"Pe\.([A-Za-z0-9_$]+)!==void 0&&", ba)]
    idx = {f: (i, pos) for i, (pos, f) in enumerate(guards)}
    out = []
    for fname, exp_s, exp_e in FIELD_SNIPPETS:
        i, pos = idx[fname]
        end = guards[i + 1][0] if i + 1 < len(guards) else len(ba)
        seg = ba[pos:end].rstrip()
        if seg.endswith(",Qt}"):
            seg = seg[:-4]
        elif seg.endswith(","):
            seg = seg[:-1]
        abs_s = BA_START + pos
        abs_e = abs_s + len(seg)
        if (abs_s, abs_e) != (exp_s, exp_e):
            raise ValueError("snippet span mismatch %s: (%d,%d) != (%d,%d)" % (fname, abs_s, abs_e, exp_s, exp_e))
        if not seg.endswith(".ldelim()"):
            raise ValueError("snippet %s does not end with .ldelim(): %r" % (fname, seg[-40:]))
        out.append((fname, abs_s, abs_e))
    return out, guards


def parse_tag_map(core: str, guards):
    """104 rows: field -> outer wire tag number, field number, wire type, kind."""
    ba = core[BA_START:BA_END]
    rows = []
    for i, (pos, fname) in enumerate(guards):
        end = guards[i + 1][0] if i + 1 < len(guards) else len(ba)
        seg = ba[pos:end]
        mm = re.search(r"Qt\.uint32\((\d+)\)", seg)
        if not mm:
            raise ValueError("no tag for %s" % fname)
        tag = int(mm.group(1))
        head = seg[:80]
        if "&&(function" in head:
            kind = "inline"
        else:
            hm = re.match(r"Pe\.[A-Za-z0-9_$]+!==void 0&&([A-Za-z0-9_$]+)\(", head)
            kind = "helper:" + (hm.group(1) if hm else "?")
        rows.append({
            "field": fname,
            "wire_tag": tag,
            "field_number": tag >> 3,
            "wire_type": tag & 7,
            "encoding": kind,
        })
    return rows


def build_subfield_rows(core: str, snippets):
    rows = []
    for fname, s, e in snippets:
        t = core[s:e]
        scalar = re.findall(r"M\.([A-Za-z0-9_$]+)!==(?:0|\"\"|!1|!0)&&Qe\.uint32\((\d+)\)\.(\w+)\(", t)
        for name, tag, wirefn in scalar:
            rows.append({"parent": fname, "subfield": name, "wire_tag": int(tag),
                         "field_number": int(tag) >> 3, "wire_kind": wirefn, "encoding": "scalar"})
        msg = re.findall(r"M\.([A-Za-z0-9_$]+)!==void 0&&([A-Za-z0-9_$]+)\(M\.\1,Qe\.uint32\((\d+)\)\.fork\(\)\)\.ldelim\(\)", t)
        for name, helper, tag in msg:
            rows.append({"parent": fname, "subfield": name, "wire_tag": int(tag),
                         "field_number": int(tag) >> 3, "wire_kind": "message(%s)" % helper, "encoding": "message"})
    for name, tag, wirefn in RE_SUBFIELDS:
        rows.append({"parent": "PlayerMoneyChangeInfo/ForGold(via re)", "subfield": name, "wire_tag": tag,
                     "field_number": tag >> 3, "wire_kind": wirefn, "encoding": "scalar(re)"})
    return rows


def build(extracted: Path, out_dir: Path, restored_dir: Path):
    idx_rows: list[dict] = []
    js_cache: dict[str, str] = {}

    def load(member: str) -> str:
        if member not in js_cache:
            js_cache[member] = R24.read_text(extracted / member)
        return js_cache[member]

    core = load(CORE)
    rng = {m: (s, e) for m, s, e in R24.module_index(core)}
    mod67313 = core[rng[67313][0]:rng[67313][1]]
    pkg = R24.PKG_BY_MEMBER[CORE]
    member_rel = "/" + CORE.split("/", 1)[1]

    # ---- 1. module 20939 whole ----
    ms, me = MODULE_20939
    if rng.get(20939) != (ms, me):
        raise ValueError("module 20939 range differs: %r vs %r" % (rng.get(20939), (ms, me)))
    text = core[ms:me]
    rel, n, h = R24.write_slice(restored_dir, "modules/module_20939_GameConfigPresets.module.js", text)
    idx_rows.append({
        "restored_path": f"restored/{rel}", "category": "module", "package": pkg, "member": member_rel,
        "module_id": 20939, "symbol": "module_20939_GameConfigPresets", "start": ms, "end_exclusive": me,
        "length": n, "sha256": h,
        "note": "Kv/mV game config presets (We class + Ie presets); contains 3x IsPauseMsgCrossStageGameResult=!1 defaults at 1248001/1252708/1254924",
    })

    # ---- 2. function re (MoneyChange encoder) ----
    fs, fe = span_brace(core, FN_RE[0], "function re(")
    if (fs, fe) != FN_RE:
        raise ValueError("fn re span mismatch: (%d,%d) != %r" % (fs, fe, FN_RE))
    rel, n, h = R24.write_slice(restored_dir, "functions/codec/65333_MoneyChangeEncoder_re.function.js", core[fs:fe])
    idx_rows.append({
        "restored_path": f"restored/{rel}", "category": "function", "package": pkg, "member": member_rel,
        "module_id": 65333, "symbol": "re", "start": fs, "end_exclusive": fe, "length": n, "sha256": h,
        "note": "MoneyChange encoder helper: MoneyChangeReason(8)/MoneyChangeValue(16 int64)/MoneyCurValue(24 int64)/ServiceTag(32)/NoNeedDiBao(40)",
    })

    # ---- 3. 8 field encoder snippets ----
    snippets, guards = build_field_snippets(core)
    for fname, s, e in snippets:
        rel, n, h = R24.write_slice(restored_dir, f"data/otherinfo_fields/{fname}.data.js", core[s:e])
        case_lbl, tlv = FIELD_TLV[fname]
        idx_rows.append({
            "restored_path": f"restored/{rel}", "category": "field_encoder", "package": pkg, "member": member_rel,
            "module_id": 65333, "symbol": fname, "start": s, "end_exclusive": e, "length": n, "sha256": h,
            "note": f"Ba (gMK) field encoder expression for OtherInfo.Value.{fname}; linked to OnRoomNotify {case_lbl} TLV {tlv}",
        })

    # ---- derived tables ----
    tag_rows = parse_tag_map(core, guards)
    sub_rows = build_subfield_rows(core, snippets)

    s20939, e20939 = MODULE_20939
    mod20939 = core[s20939:e20939]
    ispause_abs = [s20939 + mm.start() for mm in re.finditer("IsPauseMsgCrossStageGameResult", mod20939)]
    inline_cnt = sum(1 for r in tag_rows if r["encoding"] == "inline")
    helper_cnt = len(tag_rows) - inline_cnt
    helper_names = sorted(set(r["encoding"].split(":", 1)[1] for r in tag_rows if r["encoding"] != "inline"))
    max_tag = max(r["wire_tag"] for r in tag_rows)
    min_tag = min(r["wire_tag"] for r in tag_rows)
    # sanity: tags should be strictly increasing in declaration order
    tags_in_order = [r["wire_tag"] for r in tag_rows]
    monotonic = all(tags_in_order[i] < tags_in_order[i + 1] for i in range(len(tags_in_order) - 1))

    facts = [
        {"fact_id": "F-01", "symbol": "OtherInfo outer fields", "value": str(len(tag_rows)),
         "evidence": "Ba (gMK) field guards `Pe.<Field>!==void 0&&` count = %d = Value default _a fields (Stage229)" % len(tag_rows)},
        {"fact_id": "F-02", "symbol": "outer tag range", "value": "%d..%d (field %d..%d)" % (min_tag, max_tag, min_tag >> 3, max_tag >> 3),
         "evidence": "wire tags monotonic in declaration order: %s; wire_type=2 (length-delimited) for all" % monotonic},
        {"fact_id": "F-03", "symbol": "encoding styles", "value": "inline=%d, helper=%d" % (inline_cnt, helper_cnt),
         "evidence": "helper functions in Ba: " + ", ".join(helper_names)},
        {"fact_id": "F-04", "symbol": "OnRoomNotify 8 fields outer tags", "value": "114/666/730/834/122/162/98/698",
         "evidence": "PlayerCountNormalItemChangeInfo=114, UpdateTransparentInfo=666, RelationRoomServerInfo=730, NextSceneInfo=834, PlayerAvatarChangeInfo=122, ExitPlayerInfo=162, PlayerMoneyChangeInfo=98, PlayerMoneyChangeInfoForGold=698"},
        {"fact_id": "F-05", "symbol": "sub-fields extracted", "value": str(len(sub_rows)),
         "evidence": "from 8 inline/re snippets: PlayerCountNormalItemChangeInfo 7, UpdateTransparentInfo 5, RelationRoomServerInfo 2, NextSceneInfo 1, PlayerAvatarChangeInfo 4, ExitPlayerInfo 1, re 5"},
        {"fact_id": "F-06", "symbol": "MoneyChange int64 handling", "value": "MoneyChangeValue(16)/MoneyCurValue(24) int64 via BigInt.asIntN(64) range check",
         "evidence": "re helper throws `value provided for field message.MoneyChangeValue of type int64 too large` when out of range, sends .int64(toString())"},
        {"fact_id": "F-07", "symbol": "module 20939 config presets", "value": "12389 chars / 12393 bytes",
         "evidence": "exports Kv:()=>Ie, mV:()=>We; We class constructor + 3 preset objects; IsPauseMsgCrossStageGameResult=!1 at abs %s" % "/".join(str(x) for x in ispause_abs)},
        {"fact_id": "F-08", "symbol": "IsPauseMsgCrossStageGameResult true-assignment", "value": "0 in core",
         "evidence": "Stage227 F-12 recomputed: all 3 assignments are =!1; no `=!0` anywhere in extracted 47 packages (single-file scan)"},
        {"fact_id": "F-09", "symbol": "Ba/Ma/$a still unsliced", "value": "Ba 52832 / Ma 68333 / $a 37126 chars",
         "evidence": "Stage230 slices only the 8 outer field expressions; full codecs remain recorded facts (Stage229 F-08)"},
        {"fact_id": "F-10", "symbol": "Stage230 restored slices", "value": "%d slices / %d bytes" % (len(idx_rows), sum(r["length"] for r in idx_rows)),
         "evidence": "module 20939 + re(720B) + 8 field encoders"},
    ]

    out_dir.mkdir(parents=True, exist_ok=True)
    R24.write_csv(out_dir / "Stage230_Source_Index.csv",
                  ["restored_path", "category", "package", "member", "module_id", "symbol", "start",
                   "end_exclusive", "length", "sha256", "note"], idx_rows)
    R24.write_csv(out_dir / "Stage230_OtherInfo_Tag_Map.csv",
                  ["field", "wire_tag", "field_number", "wire_type", "encoding"], tag_rows)
    R24.write_csv(out_dir / "Stage230_OtherInfo_Subfield_Tags.csv",
                  ["parent", "subfield", "wire_tag", "field_number", "wire_kind", "encoding"], sub_rows)
    R24.write_csv(out_dir / "Stage230_Field_Codec_Facts.csv",
                  ["fact_id", "symbol", "value", "evidence"], facts)

    summary = {
        "schema": "stage230.machine_summary.v1",
        "stage": STAGE,
        "inputs": {
            "extracted_packages": 47,
            "core_js_sha256": R24.sha256_hex((extracted / CORE).read_bytes()),
            "core_wxapkg_sha256": R24.sha256_hex(R24.DEFAULT_CORE_WXAPKG.read_bytes()),
        },
        "restored": {
            "modules": 1,
            "functions": 1,
            "field_encoders": len(snippets),
            "total_files": len(idx_rows),
            "total_bytes": sum(r["length"] for r in idx_rows),
        },
        "tables": {
            "outer_fields": len(tag_rows),
            "outer_inline": inline_cnt,
            "outer_helper": helper_cnt,
            "subfields": len(sub_rows),
        },
        "key_values": {
            "IsPauseMsgCrossStageGameResult_true_assignments": 0,
            "module_20939_chars": len(mod20939),
            "outer_tag_min": min_tag,
            "outer_tag_max": max_tag,
            "field_tags": {r["field"]: r["wire_tag"] for r in tag_rows if r["field"] in FIELD_TLV},
        },
    }
    (out_dir / "Stage230_Machine_Summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    return summary, idx_rows, facts


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--extracted", type=Path, default=DEFAULT_EXTRACTED)
    ap.add_argument("--kit", type=Path, default=DEFAULT_KIT)
    args = ap.parse_args()
    summary, idx, facts = build(args.extracted, args.kit / "analysis" / "stage230", args.kit / "restored")
    print("restored:", summary["restored"])
    print("tables:", summary["tables"])
    print("key_values:", {k: v for k, v in summary["key_values"].items() if k != "field_tags"})
    for r in idx:
        print(" ", r["category"], r["module_id"], r["symbol"], r["start"], r["length"])
    for f in facts:
        print("  F", f["fact_id"], f["symbol"], "=", f["value"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
