#!/usr/bin/env python3
"""Stage231 source restoration: OtherInfo helper encoders + all-104 subfield tag table + decoder cross-check.

Restores exact slices (read-only) for the 8 remaining helper encoder functions in module 65333 that Ba (gMK)
calls for 11 of the 104 OtherInfo.Value fields (re was sliced in Stage230):
  u (AppointmentKey), E (PrivateRoomConfigInfo), Z (PrivateRoomConfigInfoV2), Et (GameMsgInfo/PBGameMsgInfo),
  an (ClientTransparentInfo), tn (ClientTransparentInfo3D), V (RelationRoomInfo), Oe (PrivateRoomConfigInfoPBVersion)
Builds:
  - Stage231_OtherInfo_Subfields_All.csv: subfield wire tags for ALL 104 outer fields (inline Ba + helper bodies; 495 rows)
  - Stage231_OtherInfo_Decoder_Crosscheck.csv: Ma (kCg) decoder outer tags vs Ba (gMK) encoder outer tags (104 rows)
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import re
from collections import Counter
from pathlib import Path

STAGE = 231
SCRATCH = Path(r"D:/Qoder/qoder/2026-12-28/6772c4c8/scratch")
KIT224 = SCRATCH / "stage224_kit"
spec = importlib.util.spec_from_file_location("stage224_restore", str(KIT224 / "tools" / "stage224_restore.py"))
R24 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(R24)

DEFAULT_EXTRACTED = R24.DEFAULT_EXTRACTED
DEFAULT_KIT = SCRATCH / "stage231_kit"
CORE = R24.CORE

BA_START, BA_END = 3284810, 3337642      # function Ba (gMK) body
MA_START, MA_END = 3337642, 3405975      # function Ma (kCg) body
HELPER_MODULE = 65333
RE_SPAN = (3264158, 3264878)             # re (already sliced in Stage230, used here only for subfield table)

# (helper name, abs start, abs end, slug, note)
HELPERS = [
    ("u", 3240258, 3240440, "65333_AppointmentKeyEncoder_u", "AppointmentKey: AppointmentKeyLen(8)/AppointmentKey(18 bytes)"),
    ("E", 3241724, 3241937, "65333_PrivateRoomConfigInfoEncoder_E", "PrivateRoomConfigInfo: SupportOb(8)/MaxRoundNum(16)/LordMaxScore(24)"),
    ("Z", 3242879, 3244161, "65333_PrivateRoomConfigInfoV2Encoder_Z", "PrivateRoomConfigInfoV2: 19 scalar fields (SupportOb 8 .. ReserveParam 154)"),
    ("Et", 3271016, 3271199, "65333_GameMsgInfoEncoder_Et", "GameMsgInfo/PBGameMsgInfo: GameMsgInfoLen(8)/GameMsgInfoBuffer(18 bytes)"),
    ("an", 3253697, 3253884, "65333_ClientTransparentInfoEncoder_an", "ClientTransparentInfo: TransparentInfoLen(8)/TransparentInfo(18 bytes)"),
    ("tn", 3254516, 3254703, "65333_ClientTransparentInfo3DEncoder_tn", "ClientTransparentInfo3D: TransparentInfoLen(8)/TransparentInfo(18 bytes)"),
    ("V", 3266719, 3267000, "65333_RelationRoomInfoEncoder_V", "RelationRoomInfo: Type(8)/InviteSrc(16)/RelationRoomKey(26 msg (0,C.u5))/RoomNumber(32)"),
    ("Oe", 3246774, 3246941, "65333_PrivateRoomConfigInfoPBVersionEncoder_Oe", "PrivateRoomConfigInfoPBVersion: PBConfigLen(8)/PBConfigBuff(18 bytes)"),
]

# ---------- regex patterns (shared with Stage230 conventions) ----------
INLINE_GUARD = re.compile(r"Pe\.([A-Za-z0-9_$]+)!==void 0&&")
S_INLINE_SCALAR = re.compile(r"M\.([A-Za-z0-9_$]+)!==(?:0|\"\"|!1|!0)&&Qe\.uint32\((\d+)\)\.(\w+)\(")
S_INLINE_BIGINT = re.compile(r"M\.([A-Za-z0-9_$]+)!==BigInt\(0\)\)\{if\(BigInt\.as(?:Uint|Int)N\(64,M\.\1\)!==M\.\1\)[^;]*;Qe\.uint32\((\d+)\)\.(\w+)\(M\.\1\.toString\(\)\)")
S_INLINE_MSG = re.compile(r"M\.([A-Za-z0-9_$]+)!==void 0&&([A-Za-z0-9_$]+)\(M\.\1,Qe\.uint32\((\d+)\)\.fork\(\)\)\.ldelim\(\)")
S_INLINE_REP_PACKED = re.compile(r"Qe\.uint32\((\d+)\)\.fork\(\);for\(let \w+ of M\.(\w+)\)")
S_INLINE_REP_MSG = re.compile(r"for\(let \w+ of M\.(\w+)\)([A-Za-z0-9_$]+)\(\w+,Qe\.uint32\((\d+)\)\.fork\(\)\)\.ldelim\(\)")
S_HELPER_SCALAR = re.compile(r"Pe\.([A-Za-z0-9_$]+)(?:\.length)?!==(?:0|\"\"|!1|!0)&&Qt\.uint32\((\d+)\)\.(\w+)\(")
S_HELPER_BIGINT = re.compile(r"Pe\.([A-Za-z0-9_$]+)!==BigInt\(0\)\)\{if\(BigInt\.as(?:Uint|Int)N\(64,Pe\.\1\)!==Pe\.\1\)[^;]*;Qt\.uint32\((\d+)\)\.(\w+)\(Pe\.\1\.toString\(\)\)")
S_HELPER_MSG = re.compile(r"Pe\.([A-Za-z0-9_$]+)!==void 0&&(?:\(0,([A-Za-z0-9_$.]+)\)|([A-Za-z0-9_$]+))\(Pe\.\1,Qt\.uint32\((\d+)\)\.fork\(\)\)\.ldelim\(\)")
S_MA_OUTER = re.compile(r"case (\d+):if\(mn!==(\d+)\)break;gn\.([A-Za-z0-9_$]+)=")


def fn_span(core: str, mod_s: int, mod_e: int, name: str):
    pat = re.compile(r"(?<![A-Za-z0-9_$])function\s+" + re.escape(name) + r"\s*\(")
    hits = [mm.start() for mm in pat.finditer(core, mod_s, mod_e)]
    if len(hits) != 1:
        raise ValueError("function %s occurrences in module: %r" % (name, hits))
    start = hits[0]
    j = core.find("{", start)
    close = R24.match_brace(core, j)
    return start, close + 1


def parse_inline(t: str):
    rows = []
    for name, tag, fn in S_INLINE_SCALAR.findall(t):
        rows.append((name, int(tag), fn, "scalar"))
    for name, tag, fn in S_INLINE_BIGINT.findall(t):
        rows.append((name, int(tag), fn, "bigint"))
    for name, helper, tag in S_INLINE_MSG.findall(t):
        rows.append((name, int(tag), "message(%s)" % helper, "message"))
    for tag, name in S_INLINE_REP_PACKED.findall(t):
        rows.append((name, int(tag), "repeated_packed", "repeated_packed"))
    for name, helper, tag in S_INLINE_REP_MSG.findall(t):
        rows.append((name, int(tag), "message(%s)" % helper, "repeated_message"))
    return rows


def parse_helper(t: str):
    rows = []
    for name, tag, fn in S_HELPER_SCALAR.findall(t):
        rows.append((name, int(tag), fn, "scalar"))
    for name, tag, fn in S_HELPER_BIGINT.findall(t):
        rows.append((name, int(tag), fn, "bigint"))
    for name, ha, hb, tag in S_HELPER_MSG.findall(t):
        rows.append((name, int(tag), "message(%s)" % (ha or hb), "message"))
    return rows


def build(extracted: Path, out_dir: Path, restored_dir: Path):
    idx_rows: list[dict] = []
    core = R24.read_text(extracted / CORE)
    rng = {m: (s, e) for m, s, e in R24.module_index(core)}
    pkg = R24.PKG_BY_MEMBER[CORE]
    member_rel = "/" + CORE.split("/", 1)[1]
    ms65333, me65333 = rng[HELPER_MODULE]

    # ---- 1. 8 helper function slices ----
    helper_text = {}
    for name, exp_s, exp_e, slug, note in HELPERS:
        fs, fe = fn_span(core, ms65333, me65333, name)
        if (fs, fe) != (exp_s, exp_e):
            raise ValueError("helper %s span mismatch: (%d,%d) != (%d,%d)" % (name, fs, fe, exp_s, exp_e))
        text = core[fs:fe]
        helper_text[name] = text
        rel, n, h = R24.write_slice(restored_dir, f"functions/codec/{slug}.function.js", text)
        idx_rows.append({
            "restored_path": f"restored/{rel}", "category": "function", "package": pkg, "member": member_rel,
            "module_id": HELPER_MODULE, "symbol": name, "start": fs, "end_exclusive": fe, "length": n, "sha256": h,
            "note": note,
        })
    helper_text["re"] = core[RE_SPAN[0]:RE_SPAN[1]]

    # ---- 2. Ba outer guards and all-104 subfield table ----
    ba = core[BA_START:BA_END]
    guards = [(mm.start(), mm.group(1)) for mm in INLINE_GUARD.finditer(ba)]
    if len(guards) != 104:
        raise ValueError("Ba guards != 104: %d" % len(guards))
    outer_order = [f for _, f in guards]
    ba_outer_tag = {}
    sub_rows = []
    for i, (pos, fname) in enumerate(guards):
        end = guards[i + 1][0] if i + 1 < len(guards) else len(ba)
        seg = ba[pos:end]
        mm = re.search(r"Qt\.uint32\((\d+)\)", seg)
        ba_outer_tag[fname] = int(mm.group(1))
        if "&&(function" in seg[:80]:
            enc = "inline"
            rows = parse_inline(seg)
        else:
            hm = re.match(r"Pe\.[A-Za-z0-9_$]+!==void 0&&([A-Za-z0-9_$]+)\(", seg[:80])
            enc = "helper:" + hm.group(1)
            rows = parse_helper(helper_text[hm.group(1)])
        for name, tag, kind, etype in rows:
            sub_rows.append({
                "parent": fname, "parent_encoding": enc, "subfield": name, "wire_tag": tag,
                "field_number": tag >> 3, "wire_kind": kind, "encoding": etype,
            })

    # ---- 3. Ma (kCg) decoder outer-tag cross-check ----
    ma = core[MA_START:MA_END]
    ma_pairs = S_MA_OUTER.findall(ma)
    ma_tag = {f: int(tag) for case_no, tag, f in ma_pairs}
    cross_rows = []
    for f in outer_order:
        cross_rows.append({"field": f, "ba_tag": ba_outer_tag[f], "ma_tag": ma_tag.get(f, ""),
                           "match": "yes" if ma_tag.get(f) == ba_outer_tag[f] else "no"})

    # ---- facts ----
    enc_counts = Counter(r["encoding"] for r in sub_rows)
    kind_counts = Counter(r["wire_kind"].split("(")[0] for r in sub_rows)
    fields_with = len(set(r["parent"] for r in sub_rows))
    helper_fields = sorted(set(r["parent"] for r in sub_rows if r["parent_encoding"].startswith("helper:")))
    cross_ok = sum(1 for r in cross_rows if r["match"] == "yes")
    unused_helpers = [n for n, *_ in HELPERS if not any(r["parent_encoding"] == "helper:" + n for r in sub_rows)]

    facts = [
        {"fact_id": "F-01", "symbol": "helper encoder slices", "value": "8 functions / %d bytes" % sum(r["length"] for r in idx_rows[:8]),
         "evidence": "u 182, E 213, Z 1282, Et 183, an 187, tn 187, V 281, Oe 167; unique `function <name>(` in module 65333"},
        {"fact_id": "F-02", "symbol": "all-104 subfield rows", "value": str(len(sub_rows)),
         "evidence": "104/104 outer fields have >=1 subfield; by encoding: " + ", ".join("%s=%d" % kv for kv in sorted(enc_counts.items()))},
        {"fact_id": "F-03", "symbol": "subfield kinds", "value": ", ".join("%s=%d" % kv for kv in sorted(kind_counts.items(), key=lambda x: -x[1])),
         "evidence": "scalar=int32/uint32/bytes/string; bigint=int64/uint64 (BigInt.asIntN/asUintN check); message=helper call; repeated_packed/repeated_message=for..of loops"},
        {"fact_id": "F-04", "symbol": "fields with subfields", "value": "%d / 104" % fields_with,
         "evidence": "every outer field parsed: inline Ba snippets (93 fields) + helper bodies (11 fields: %s)" % ", ".join(helper_fields)},
        {"fact_id": "F-05", "symbol": "helper-encoded outer fields", "value": "11",
         "evidence": "AppointmentKey(u), PrivateRoomConfigInfo(E), PrivateRoomConfigInfoV2(Z), PlayerMoneyChangeInfo(re), GameMsgInfo(Et), ClientTransparentInfo(an), PBGameMsgInfo(Et), ClientTransparentInfo3D(tn), PlayerMoneyChangeInfoForGold(re), RelationRoomInfo(V), PrivateRoomConfigInfoPBVersion(Oe)"},
        {"fact_id": "F-06", "symbol": "unused helper slices", "value": str(len(unused_helpers)),
         "evidence": "helper slices with no parsed subfield rows: " + (", ".join(unused_helpers) if unused_helpers else "none")},
        {"fact_id": "F-07", "symbol": "Ma decoder cross-check", "value": "%d / 104 match" % cross_ok,
         "evidence": "Ma (kCg) outer cases `case N:if(mn!==TAG)break;gn.<Field>=` vs Ba (gMK) outer tags; mismatches: %d" % (104 - cross_ok)},
        {"fact_id": "F-08", "symbol": "message subfields", "value": str(enc_counts.get("message", 0) + enc_counts.get("repeated_message", 0)),
         "evidence": "helper calls: " + ", ".join(sorted(set(r["wire_kind"] for r in sub_rows if r["wire_kind"].startswith("message("))))},
        {"fact_id": "F-09", "symbol": "bigint subfields", "value": str(enc_counts.get("bigint", 0)),
         "evidence": "int64/uint64 fields with BigInt range check (includes re MoneyChangeValue/MoneyCurValue = 2)"},
        {"fact_id": "F-10", "symbol": "Stage231 restored slices", "value": "%d slices / %d bytes" % (len(idx_rows), sum(r["length"] for r in idx_rows)),
         "evidence": "8 helper encoders only (tables are analysis artifacts)"},
    ]

    out_dir.mkdir(parents=True, exist_ok=True)
    R24.write_csv(out_dir / "Stage231_Source_Index.csv",
                  ["restored_path", "category", "package", "member", "module_id", "symbol", "start",
                   "end_exclusive", "length", "sha256", "note"], idx_rows)
    R24.write_csv(out_dir / "Stage231_OtherInfo_Subfields_All.csv",
                  ["parent", "parent_encoding", "subfield", "wire_tag", "field_number", "wire_kind", "encoding"], sub_rows)
    R24.write_csv(out_dir / "Stage231_OtherInfo_Decoder_Crosscheck.csv",
                  ["field", "ba_tag", "ma_tag", "match"], cross_rows)
    R24.write_csv(out_dir / "Stage231_Subfield_Facts.csv",
                  ["fact_id", "symbol", "value", "evidence"], facts)

    summary = {
        "schema": "stage231.machine_summary.v1",
        "stage": STAGE,
        "inputs": {
            "extracted_packages": 47,
            "core_js_sha256": R24.sha256_hex((extracted / CORE).read_bytes()),
            "core_wxapkg_sha256": R24.sha256_hex(R24.DEFAULT_CORE_WXAPKG.read_bytes()),
        },
        "restored": {
            "functions": len(idx_rows),
            "total_files": len(idx_rows),
            "total_bytes": sum(r["length"] for r in idx_rows),
        },
        "tables": {
            "subfield_rows": len(sub_rows),
            "subfield_fields_covered": fields_with,
            "crosscheck_rows": len(cross_rows),
            "crosscheck_match": cross_ok,
        },
        "key_values": {
            "helper_slices": len(idx_rows),
            "subfields_total": len(sub_rows),
            "subfields_encoding": dict(enc_counts),
            "ma_ba_match": cross_ok,
        },
    }
    (out_dir / "Stage231_Machine_Summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    return summary, idx_rows, facts


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--extracted", type=Path, default=DEFAULT_EXTRACTED)
    ap.add_argument("--kit", type=Path, default=DEFAULT_KIT)
    args = ap.parse_args()
    summary, idx, facts = build(args.extracted, args.kit / "analysis" / "stage231", args.kit / "restored")
    print("restored:", summary["restored"])
    print("tables:", summary["tables"])
    for r in idx:
        print(" ", r["module_id"], r["symbol"], r["start"], r["length"])
    for f in facts:
        print("  F", f["fact_id"], f["symbol"], "=", f["value"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
