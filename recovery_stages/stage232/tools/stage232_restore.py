#!/usr/bin/env python3
"""Stage232 source restoration: complete OtherInfo subfields (fix Stage231 gaps) + nested inline submessages.

Stage231's Ba extraction missed 3 subfield patterns; Stage232 adds them and re-parses all 104 outer fields:
  - bytes length-guard scalar:  `M.<X>.length!==0&&Qe.uint32(N).bytes(M.<X>)`                    -> 53 rows
  - inline nested message:      `M.<X>!==void 0&&(function(v,w=...){...})(M.<X>,Qe.uint32(N).fork()).ldelim()` -> 5 rows
  - repeated inline message:    `for(let x of M.<X>)(function(v,w=...){...})(x,Qe.uint32(N).fork()).ldelim()`   -> 6 rows
Complete table = 495 (Stage231) + 64 = 559 rows (Stage232_OtherInfo_Subfields_Complete.csv).
Also restores the 5 nested inline submessage encoder expressions as exact Ba substrings and recursively
extracts their nested subfields (Stage232_Nested_Subfields.csv).
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import re
from collections import Counter
from pathlib import Path

STAGE = 232
SCRATCH = Path(r"D:/Qoder/qoder/2026-12-28/6772c4c8/scratch")
KIT224 = SCRATCH / "stage224_kit"
spec = importlib.util.spec_from_file_location("stage224_restore", str(KIT224 / "tools" / "stage224_restore.py"))
R24 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(R24)

spec31 = importlib.util.spec_from_file_location("stage231_restore", str(SCRATCH / "stage231_kit" / "tools" / "stage231_restore.py"))
R31 = importlib.util.module_from_spec(spec31)
spec31.loader.exec_module(R31)

DEFAULT_EXTRACTED = R24.DEFAULT_EXTRACTED
DEFAULT_KIT = SCRATCH / "stage232_kit"
CORE = R24.CORE

BA_START, BA_END = 3284810, 3337642
GUARD_RE = re.compile(r"Pe\.([A-Za-z0-9_$]+)!==void 0&&")

# Stage231-built patterns (reused)
S_SCALAR = R31.S_INLINE_SCALAR
S_BIGINT = R31.S_INLINE_BIGINT
S_MSG = R31.S_INLINE_MSG
S_REP_PACKED = R31.S_INLINE_REP_PACKED
S_REP_MSG = R31.S_INLINE_REP_MSG

# Stage232 new patterns
S_LEN_SCALAR = re.compile(r"M\.([A-Za-z0-9_$]+)\.length!==0&&Qe\.uint32\((\d+)\)\.(\w+)\(M\.\1\)")
S_INLINE_MSG_RE = re.compile(r"M\.([A-Za-z0-9_$]+)!==void 0&&\(function\((\w+),(\w+)=e\.Writer\.create\(\)\)\{")
S_REP_INLINE_MSG_RE = re.compile(r"for\(let (\w+) of M\.([A-Za-z0-9_$]+)\)\(function\((\w+),(\w+)=e\.Writer\.create\(\)\)\{")

# nested inline submessage slices (outer field, subfield, abs start, abs end, outer tag)
NESTED = [
    ("PlayerDetailInfo", "PlayerDetailTLV", 3289288, 3291565, 226),
    ("VirtualMatchInfo", "MatchInfo", 3307421, 3309328, 10),
    ("TeamMatchInfo", "TeamList", 3315618, 3316185, 42),
    ("ConfigCardInfo", "ExtraInfo", 3328080, 3328701, 18),
    ("NtfSocailTeamInfoSyncInfo", "SyncInfo", 3336597, 3336980, 18),
]


def parse_inline_full(seg: str):
    """All subfields of one inline Ba field segment (Stage231 patterns + 3 new patterns)."""
    rows = []
    for name, tag, fn in S_SCALAR.findall(seg):
        rows.append((name, int(tag), fn, "scalar"))
    for name, tag, fn in S_LEN_SCALAR.findall(seg):
        rows.append((name, int(tag), fn, "scalar"))
    for name, tag, fn in S_BIGINT.findall(seg):
        rows.append((name, int(tag), fn, "bigint"))
    for name, helper, tag in S_MSG.findall(seg):
        rows.append((name, int(tag), "message(%s)" % helper, "message"))
    for mm in S_INLINE_MSG_RE.finditer(seg):
        sub = mm.group(1)
        j = mm.end() - 1
        c = R24.match_brace(seg, j)
        tail = seg[c + 1:c + 1 + 200]
        tm = re.match(r"\)\(M\." + re.escape(sub) + r",Qe\.uint32\((\d+)\)\.fork\(\)\)\.ldelim\(\)", tail)
        if not tm:
            raise ValueError("inline message tag not found for %s: %r" % (sub, tail[:80]))
        rows.append((sub, int(tm.group(1)), "message(inline)", "message"))
    for tag, name in S_REP_PACKED.findall(seg):
        rows.append((name, int(tag), "repeated_packed", "repeated_packed"))
    for name, helper, tag in S_REP_MSG.findall(seg):
        rows.append((name, int(tag), "message(%s)" % helper, "repeated_message"))
    for mm in S_REP_INLINE_MSG_RE.finditer(seg):
        sub = mm.group(2)
        j = mm.end() - 1
        c = R24.match_brace(seg, j)
        tail = seg[c + 1:c + 1 + 220]
        tm = re.match(r"\)\(\w+,Qe\.uint32\((\d+)\)\.fork\(\)\)\.ldelim\(\)", tail)
        if not tm:
            raise ValueError("repeated inline message tag not found for %s: %r" % (sub, tail[:80]))
        rows.append((sub, int(tm.group(1)), "message(inline)", "repeated_message"))
    return rows


def parse_nested_body(core: str, base: int, text: str, var: str, wr: str, path: str, depth: int, out: list):
    """Recursively parse an inline nested message body (var=msg var, wr=writer var)."""
    for mm in re.finditer(re.escape(var) + r"\.([A-Za-z0-9_$]+)!==void 0&&\(function\((\w+),(\w+)=e\.Writer\.create\(\)\)\{", text):
        sub = mm.group(1)
        v2, w2 = mm.group(2), mm.group(3)
        j = base + mm.end() - 1
        c = R24.match_brace(core, j)
        tail = core[c + 1:c + 1 + 160]
        tm = re.match(r"\)\(" + re.escape(var) + r"\." + re.escape(sub) + r",\s*" + re.escape(wr) + r"\.uint32\((\d+)\)\.fork\(\)\)\.ldelim\(\)", tail)
        if not tm:
            raise ValueError("nested inline message tag not found for %s: %r" % (path + "." + sub, tail[:80]))
        out.append((path + "." + sub, depth + 1, sub, int(tm.group(1)), "message(inline)", "message"))
        parse_nested_body(core, j + 1, core[j + 1:c], v2, w2, path + "." + sub, depth + 1, out)
    for mm in re.finditer(r"for\(let (\w+) of " + re.escape(var) + r"\.([A-Za-z0-9_$]+)\)\(function\((\w+),(\w+)=e\.Writer\.create\(\)\)\{", text):
        it = mm.group(1)
        sub = mm.group(2)
        v2, w2 = mm.group(3), mm.group(4)
        j = base + mm.end() - 1
        c = R24.match_brace(core, j)
        tail = core[c + 1:c + 1 + 160]
        tm = re.match(r"\)\(" + re.escape(it) + r",\s*" + re.escape(wr) + r"\.uint32\((\d+)\)\.fork\(\)\)\.ldelim\(\)", tail)
        if not tm:
            raise ValueError("nested repeated inline message tag not found for %s: %r" % (path + "." + sub, tail[:80]))
        out.append((path + "." + sub, depth + 1, sub, int(tm.group(1)), "message(inline)", "repeated_message"))
        parse_nested_body(core, j + 1, core[j + 1:c], v2, w2, path + "." + sub, depth + 1, out)
    for mm in re.finditer(re.escape(var) + r"\.([A-Za-z0-9_$]+)!==void 0&&([A-Za-z0-9_$]+)\(" + re.escape(var) + r"\.\1," + re.escape(wr) + r"\.uint32\((\d+)\)\.fork\(\)\)\.ldelim\(\)", text):
        out.append((path + "." + mm.group(1), depth + 1, mm.group(1), int(mm.group(3)), "message(%s)" % mm.group(2), "message"))
    for mm in re.finditer(re.escape(var) + r"\.([A-Za-z0-9_$]+)!==(?:0|\"\"|!1|!0)&&" + re.escape(wr) + r"\.uint32\((\d+)\)\.(\w+)\(", text):
        out.append((path + "." + mm.group(1), depth + 1, mm.group(1), int(mm.group(2)), mm.group(3), "scalar"))
    for mm in re.finditer(re.escape(var) + r"\.([A-Za-z0-9_$]+)\.length!==0&&" + re.escape(wr) + r"\.uint32\((\d+)\)\.(\w+)\(" + re.escape(var) + r"\.\1\)", text):
        out.append((path + "." + mm.group(1), depth + 1, mm.group(1), int(mm.group(2)), mm.group(3), "scalar"))
    for mm in re.finditer(re.escape(var) + r"\.([A-Za-z0-9_$]+)!==BigInt\(0\)\)\{if\(BigInt\.as(?:Uint|Int)N\(64," + re.escape(var) + r"\.\1\)!==" + re.escape(var) + r"\.\1\)[^;]*;" + re.escape(wr) + r"\.uint32\((\d+)\)\.(\w+)\(" + re.escape(var) + r"\.\1\.toString\(\)\)", text):
        out.append((path + "." + mm.group(1), depth + 1, mm.group(1), int(mm.group(2)), mm.group(3), "bigint"))
    for mm in re.finditer(re.escape(wr) + r"\.uint32\((\d+)\)\.fork\(\);for\(let \w+ of " + re.escape(var) + r"\.(\w+)\)", text):
        out.append((path + "." + mm.group(2), depth + 1, mm.group(2), int(mm.group(1)), "repeated_packed", "repeated_packed"))


def build(extracted: Path, out_dir: Path, restored_dir: Path):
    idx_rows: list[dict] = []
    core = R24.read_text(extracted / CORE)
    rng = {m: (s, e) for m, s, e in R24.module_index(core)}
    pkg = R24.PKG_BY_MEMBER[CORE]
    member_rel = "/" + CORE.split("/", 1)[1]

    # ---- 1. 5 nested inline submessage slices ----
    for outer, sub, exp_s, exp_e, exp_tag in NESTED:
        if not core.startswith("M." + sub + "!==void 0&&(function(", exp_s):
            raise ValueError("nested prefix mismatch %s at %d: %r" % (sub, exp_s, core[exp_s:exp_s + 40]))
        j = core.find("{", exp_s)
        c = R24.match_brace(core, j)
        tail = core[c + 1:c + 1 + 160]
        tm = re.match(r"\)\(M\." + re.escape(sub) + r",Qe\.uint32\((\d+)\)\.fork\(\)\)\.ldelim\(\)", tail)
        end = c + 1 + tm.end()
        if (exp_s, end, int(tm.group(1))) != (exp_s, exp_e, exp_tag):
            raise ValueError("nested span mismatch %s: (%d,%d,%s) != (%d,%d,%d)" % (sub, exp_s, end, tm.group(1), exp_s, exp_e, exp_tag))
        text = core[exp_s:exp_e]
        rel, n, h = R24.write_slice(restored_dir, f"data/nested_fields/{outer}_{sub}.data.js", text)
        idx_rows.append({
            "restored_path": f"restored/{rel}", "category": "nested_field_encoder", "package": pkg, "member": member_rel,
            "module_id": 65333, "symbol": f"{outer}.{sub}", "start": exp_s, "end_exclusive": exp_e,
            "length": n, "sha256": h,
            "note": f"Ba (gMK) nested inline submessage encoder for OtherInfo.Value.{outer}.{sub} (outer wire tag {exp_tag})",
        })

    # ---- 2. complete top-level subfield table ----
    ba = core[BA_START:BA_END]
    guards = [(mm.start(), mm.group(1)) for mm in GUARD_RE.finditer(ba)]
    if len(guards) != 104:
        raise ValueError("Ba guards != 104: %d" % len(guards))
    # helper bodies for the 11 helper-encoded fields (same spans as Stage231)
    helpers = {}
    ms65333, me65333 = rng[R31.HELPER_MODULE]
    for name, *_ in R31.HELPERS:
        fs, fe = R31.fn_span(core, ms65333, me65333, name)
        helpers[name] = core[fs:fe]
    helpers["re"] = core[R31.RE_SPAN[0]:R31.RE_SPAN[1]]

    complete_rows = []
    per_field_count = {}
    qe_audit = []
    for i, (pos, fname) in enumerate(guards):
        end = guards[i + 1][0] if i + 1 < len(guards) else len(ba)
        seg = ba[pos:end]
        if "&&(function" in seg[:80]:
            enc = "inline"
            rows = parse_inline_full(seg)
            qe = seg.count("Qe.uint32(")
            qe_audit.append({"field": fname, "subfields": len(rows), "qe_uint32_calls": qe,
                             "match": "yes" if qe == len(rows) else "no"})
        else:
            hm = re.match(r"Pe\.[A-Za-z0-9_$]+!==void 0&&([A-Za-z0-9_$]+)\(", seg[:80])
            enc = "helper:" + hm.group(1)
            rows = R31.parse_helper(helpers[hm.group(1)])
        per_field_count[fname] = len(rows)
        for name, tag, kind, etype in rows:
            complete_rows.append({
                "parent": fname, "parent_encoding": enc, "subfield": name, "wire_tag": tag,
                "field_number": tag >> 3, "wire_kind": kind, "encoding": etype,
            })

    # ---- 3. Stage231 delta (rows added by Stage232 patterns) ----
    s231_path = SCRATCH / "stage231_kit" / "analysis" / "stage231" / "Stage231_OtherInfo_Subfields_All.csv"
    s231 = []
    if s231_path.exists():
        import csv as _csv
        with open(s231_path, encoding="utf-8-sig", newline="") as f:
            s231 = list(_csv.DictReader(f))
    s231_keys = {(r["parent"], r["subfield"], r["wire_tag"]) for r in s231}
    delta_rows = []
    for r in complete_rows:
        k = (r["parent"], r["subfield"], str(r["wire_tag"]))
        if k not in s231_keys:
            if r["wire_kind"] == "bytes":
                cat = "bytes_length_guard"
            elif r["encoding"] == "message":
                cat = "inline_message"
            elif r["encoding"] == "repeated_message":
                cat = "repeated_inline_message"
            else:
                cat = "other"
            delta_rows.append({"parent": r["parent"], "subfield": r["subfield"], "wire_tag": r["wire_tag"],
                               "wire_kind": r["wire_kind"], "encoding": r["encoding"], "delta_category": cat})

    # ---- 4. nested subfields (recursive) ----
    nested_rows = []
    for outer, sub, exp_s, exp_e, exp_tag in NESTED:
        j = core.find("{", exp_s)
        c = R24.match_brace(core, j)
        mm = re.search(r"\(function\((\w+),(\w+)=e\.Writer\.create\(\)\)\{", core[exp_s:j + 1])
        out = []
        parse_nested_body(core, j + 1, core[j + 1:c], mm.group(1), mm.group(2), outer + "." + sub, 1, out)
        for path, depth, subf, tag, kind, etype in out:
            nested_rows.append({"path": path, "depth": depth, "subfield": subf, "wire_tag": tag,
                                "field_number": tag >> 3, "wire_kind": kind, "encoding": etype})

    # ---- facts ----
    audit_ok = sum(1 for a in qe_audit if a["match"] == "yes")
    delta_cat = Counter(r["delta_category"] for r in delta_rows)
    enc_counts = Counter(r["encoding"] for r in complete_rows)
    kind_counts = Counter(r["wire_kind"].split("(")[0] for r in complete_rows)
    depth_counts = Counter(r["depth"] for r in nested_rows)
    nested_total = sum(r["length"] for r in idx_rows)
    max_depth = max(r["depth"] for r in nested_rows) if nested_rows else 0

    facts = [
        {"fact_id": "F-01", "symbol": "nested inline submessage slices", "value": "%d slices / %d bytes" % (len(idx_rows), nested_total),
         "evidence": ", ".join("%s.%s %dB tag %d" % (o, s, e - s0, t) for o, s, s0, e, t in NESTED)},
        {"fact_id": "F-02", "symbol": "complete top-level subfield rows", "value": str(len(complete_rows)),
         "evidence": "Stage231 495 + Stage232 delta %d; 104/104 fields; by encoding: %s" % (
             len(delta_rows), ", ".join("%s=%d" % kv for kv in sorted(enc_counts.items())))},
        {"fact_id": "F-03", "symbol": "Stage231 gap categories", "value": "%d rows" % len(delta_rows),
         "evidence": ", ".join("%s=%d" % kv for kv in sorted(delta_cat.items())) + "; .length bytes scalar, inline message, repeated inline message were missing in Stage231 inline regexes"},
        {"fact_id": "F-04", "symbol": "nested subfield rows", "value": str(len(nested_rows)),
         "evidence": "5 nested submessages, max depth %d; by depth: %s" % (
             max_depth, ", ".join("d%d=%d" % kv for kv in sorted(depth_counts.items())))},
        {"fact_id": "F-05", "symbol": "Qe.uint32 call audit (inline fields)", "value": "%d / %d match" % (audit_ok, len(qe_audit)),
         "evidence": "subfield count == `Qe.uint32(` occurrences in each inline Ba segment after completion; mismatches: %d" % (len(qe_audit) - audit_ok)},
        {"fact_id": "F-06", "symbol": "complete wire_kind distribution", "value": ", ".join("%s=%d" % kv for kv in sorted(kind_counts.items(), key=lambda x: -x[1])),
         "evidence": "all 559 complete rows including bytes/inline-message/message(inline)"},
        {"fact_id": "F-07", "symbol": "ConfigCardInfo.ExtraInfo", "value": "10 subfields",
         "evidence": "Title(8) Medal(16) Duan(24) Star(32) AvatarID(40) AvatarLevel(48) SkillNum(56) SkillID(66,repeated_packed) AvatarSkinID(72) AvatarType(80)"},
        {"fact_id": "F-08", "symbol": "PlayerDetailTLV depth", "value": "depth %d" % max((r["depth"] for r in nested_rows if r["path"].startswith("PlayerDetailInfo.PlayerDetailTLV")), default=0),
         "evidence": "PlayerDetailInfo.PlayerDetailTLV(226) -> Value(26) -> HL3DMJ3DMJPlayInfo(10)/DNPlayInfo(18)/DDZPlayInfo(26)/SoPlayerInfo(34) -> SectionScoreInfo(34) ..."},
        {"fact_id": "F-09", "symbol": "TeamMatchInfo.TeamList", "value": "7 nested rows",
         "evidence": "TeamNum(8) TeamInfo(18) x TeamPlayerInfo(18): Uin(8)/TeamLeader(16)/SeatID(24) + PlayerNum(8)"},
        {"fact_id": "F-10", "symbol": "Stage232 restored slices", "value": "%d slices / %d bytes" % (len(idx_rows), nested_total),
         "evidence": "5 nested inline submessage encoder expressions only (tables are analysis artifacts)"},
    ]

    out_dir.mkdir(parents=True, exist_ok=True)
    R24.write_csv(out_dir / "Stage232_Source_Index.csv",
                  ["restored_path", "category", "package", "member", "module_id", "symbol", "start",
                   "end_exclusive", "length", "sha256", "note"], idx_rows)
    R24.write_csv(out_dir / "Stage232_OtherInfo_Subfields_Complete.csv",
                  ["parent", "parent_encoding", "subfield", "wire_tag", "field_number", "wire_kind", "encoding"], complete_rows)
    R24.write_csv(out_dir / "Stage232_Subfield_Delta.csv",
                  ["parent", "subfield", "wire_tag", "wire_kind", "encoding", "delta_category"], delta_rows)
    R24.write_csv(out_dir / "Stage232_Nested_Subfields.csv",
                  ["path", "depth", "subfield", "wire_tag", "field_number", "wire_kind", "encoding"], nested_rows)
    R24.write_csv(out_dir / "Stage232_Qe_Audit.csv",
                  ["field", "subfields", "qe_uint32_calls", "match"], qe_audit)
    R24.write_csv(out_dir / "Stage232_Field_Facts.csv",
                  ["fact_id", "symbol", "value", "evidence"], facts)

    summary = {
        "schema": "stage232.machine_summary.v1",
        "stage": STAGE,
        "inputs": {
            "extracted_packages": 47,
            "core_js_sha256": R24.sha256_hex((extracted / CORE).read_bytes()),
            "core_wxapkg_sha256": R24.sha256_hex(R24.DEFAULT_CORE_WXAPKG.read_bytes()),
        },
        "restored": {
            "nested_field_encoders": len(idx_rows),
            "total_files": len(idx_rows),
            "total_bytes": nested_total,
        },
        "tables": {
            "complete_subfield_rows": len(complete_rows),
            "delta_rows": len(delta_rows),
            "nested_rows": len(nested_rows),
            "qe_audit_fields": len(qe_audit),
            "qe_audit_match": audit_ok,
        },
        "key_values": {
            "stage231_rows": len(s231),
            "complete_rows": len(complete_rows),
            "delta": len(delta_rows),
            "delta_categories": dict(delta_cat),
            "nested_rows": len(nested_rows),
            "nested_max_depth": max_depth,
        },
    }
    (out_dir / "Stage232_Machine_Summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    return summary, idx_rows, facts


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--extracted", type=Path, default=DEFAULT_EXTRACTED)
    ap.add_argument("--kit", type=Path, default=DEFAULT_KIT)
    args = ap.parse_args()
    summary, idx, facts = build(args.extracted, args.kit / "analysis" / "stage232", args.kit / "restored")
    print("restored:", summary["restored"])
    print("tables:", summary["tables"])
    print("key_values:", summary["key_values"])
    for r in idx:
        print(" ", r["module_id"], r["symbol"], r["start"], r["length"])
    for f in facts:
        print("  F", f["fact_id"], f["symbol"], "=", f["value"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
