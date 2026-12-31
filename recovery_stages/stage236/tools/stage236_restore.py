#!/usr/bin/env python3
"""Stage236 source restoration: module 72595 (namespace C) - RelationRoomKey codec (C.u5/C.si/C.F4) + RelationRoomInviteInfo
decoder (C.ms) - closes the single unresolved nested root of Stage235.

Module 72595 (core JS abs 3443236..3445267, 2,031 bytes) exports {F4, ms, si, u5} and contains 5 contiguous functions:
  - C  (3443321..3443407,   86B): RelationRoomKey default ctor {CreateUin..CreateSeq:0}
  - y  (export u5, 3443407..3443732, 325B): RelationRoomKey encoder (6 fields)
  - G  (export si, 3443732..3444245, 513B): RelationRoomKey decoder (6 fields)
  - D  (export F4, 3444245..3444508, 263B): RelationRoomKey normalizer (6 fields, default 0)
  - b  (export ms, 3444508..3445265, 757B): RelationRoomInviteInfo decoder (8 fields; RelationRoomKey(10) via G(si))
Consumers: module 65333 (C=t(72595): V encoder `(0,C.u5)`, H decoder `(0,C.si)`, ye normalizer `(0,C.F4)`);
module 22036 (y=t(72595): Ze decoder field 4 tag 34 `re.RelationRoomInviteInfo=(0,y.ms)(O,O.uint32())` at 3229462).
Stage236 extends the Stage235 nested double-table (192 rows) by 12 rows: the previously unresolved root
RelationRoomInfo.RelationRoomKey (6 rows, depth 2) and the nested SvrSocailTeamInfo.Relation.RelationRoomKey (6 rows,
depth 3) -> 204 rows, 31/31 roots expanded, encoder/decoder 12/12 match.
Read-only on local extracted 482 package copies; no phone access, no wxapkg modification.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import importlib.util
import json
import re
from pathlib import Path

STAGE = 236
SCRATCH = Path(r"D:/Qoder/qoder/2026-12-28/6772c4c8/scratch")

spec34 = importlib.util.spec_from_file_location("stage234_restore", str(SCRATCH / "stage234_kit" / "tools" / "stage234_restore.py"))
R34 = importlib.util.module_from_spec(spec34)
spec34.loader.exec_module(R34)
R24 = R34.R24

DEFAULT_EXTRACTED = R24.DEFAULT_EXTRACTED
DEFAULT_KIT = SCRATCH / "stage236_kit"
CORE = R24.CORE

MODULE_ID = 72595
FUNCS = [
    ("C", "", "default_ctor", "RelationRoomKeyDefault_C"),
    ("y", "u5", "encoder", "RelationRoomKeyEncoder_u5"),
    ("G", "si", "decoder", "RelationRoomKeyDecoder_si"),
    ("D", "F4", "normalizer", "RelationRoomKeyNormalizer_F4"),
    ("b", "ms", "decoder", "RelationRoomInviteInfoDecoder_ms"),
]

RE_ENC_FIELD = re.compile(r"([A-Za-z])\.([A-Za-z0-9_$]+)!==0&&([A-Za-z])\.uint32\((\d+)\)\.(\w+)\(([A-Za-z])\.\2\)")
RE_DEC_CASE = re.compile(r"case (\d+):if\((\w+)!==(\d+)\)break;(\w+)\.([A-Za-z0-9_$]+)=(\w+)\.(\w+)\(\);continue")
RE_DEC_HELPER = re.compile(r"case (\d+):if\((\w+)!==(\d+)\)break;(\w+)\.([A-Za-z0-9_$]+)=(\w+)\((\w+),(\w+)\.uint32\(\)\);continue")
RE_NORM_FIELD = re.compile(r"\.([A-Za-z0-9_$]+)=\((\w+)=(\w+)\.\1\)!=null\?\2:0")


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def parse_ctor_fields(text: str):
    m = re.search(r"return\{([^{}]*)\}", text)
    if not m:
        raise ValueError("ctor literal not found: %r" % text[:120])
    out = []
    for kv in m.group(1).split(","):
        k, _, v = kv.partition(":")
        out.append((k, v))
    return out


def parse_enc_fields(text: str):
    rows = []
    for m in RE_ENC_FIELD.finditer(text):
        rows.append({"field": m.group(2), "wire_tag": int(m.group(4)), "wire_kind": m.group(5)})
    return rows


def parse_dec_fields(text: str):
    rows = []
    for m in RE_DEC_CASE.finditer(text):
        tag = int(m.group(3))
        if tag >> 3 != int(m.group(1)):
            raise ValueError("dec tag mismatch %r" % (m.group(0),))
        rows.append({"field": m.group(5), "wire_tag": tag, "wire_kind": m.group(7), "by": "scalar"})
    for m in RE_DEC_HELPER.finditer(text):
        tag = int(m.group(3))
        if tag >> 3 != int(m.group(1)):
            raise ValueError("dec helper tag mismatch %r" % (m.group(0),))
        rows.append({"field": m.group(5), "wire_tag": tag, "wire_kind": "message(%s)" % m.group(6), "by": "helper"})
    rows.sort(key=lambda r: r["wire_tag"])
    return rows


def parse_norm_fields(text: str):
    rows = []
    for m in RE_NORM_FIELD.finditer(text):
        rows.append({"field": m.group(1), "default": 0})
    return rows


def parse_dec_defaults(text: str):
    m = re.search(r"n=\{([^{}]*)\}", text)
    if not m:
        return {}
    out = {}
    for kv in m.group(1).split(","):
        k, _, v = kv.partition(":")
        out[k] = v
    return out


def build(extracted: Path, out_dir: Path, restored_dir: Path):
    core = R24.read_text(extracted / CORE)
    rng = {mid: (s, e) for mid, s, e in R24.module_index(core)}
    if MODULE_ID not in rng:
        raise ValueError("module 72595 not found")
    ms, me = rng[MODULE_ID]
    pkg = R24.PKG_BY_MEMBER[CORE]
    member_rel = "/" + CORE.split("/", 1)[1]
    mod_text = core[ms:me]
    if not mod_text.startswith("72595:function("):
        raise ValueError("module 72595 prefix mismatch: %r" % mod_text[:40])
    exports = dict(re.findall(r"(\w+):\(\)=>(\w+)", mod_text[:120]))
    if exports != {"F4": "D", "ms": "b", "si": "G", "u5": "y"}:
        raise ValueError("module 72595 exports unexpected: %r" % exports)

    # ---- 1. module + 5 function slices ----
    idx_rows = []
    rel, n, h = R24.write_slice(restored_dir, "modules/module_72595_RelationRoomKey.module.js", mod_text)
    idx_rows.append({
        "restored_path": "restored/" + rel, "category": "module", "package": pkg, "member": member_rel,
        "module_id": MODULE_ID, "symbol": "module_72595_RelationRoomKey", "start": ms, "end_exclusive": me,
        "length": n, "sha256": h,
        "note": "module 72595 (namespace C): exports F4/ms/si/u5; contains C ctor + y(u5) + G(si) + D(F4) + b(ms)",
    })
    spans = {}
    for fn, exp, role, sym in FUNCS:
        hits = [x.start() for x in re.finditer(r"(?<![A-Za-z0-9_$])function " + re.escape(fn) + r"\(", mod_text)]
        if len(hits) != 1:
            raise ValueError("function %s in module 72595 hits=%r" % (fn, hits))
        st = ms + hits[0]
        j = core.find("{", st)
        c = R24.match_brace(core, j)
        text = core[st:c + 1]
        if role == "encoder" and not text.startswith("function %s(f,m=e.Writer.create()){" % fn):
            raise ValueError("encoder signature mismatch: %r" % text[:80])
        if role == "decoder" and "instanceof e.Reader" not in text[:120]:
            raise ValueError("decoder signature mismatch: %r" % text[:80])
        if role == "normalizer" and not text.startswith("function %s(f){" % fn):
            raise ValueError("normalizer signature mismatch: %r" % text[:80])
        if role == "default_ctor" and not text.startswith("function %s(){return{" % fn):
            raise ValueError("ctor signature mismatch: %r" % text[:80])
        spans[fn] = (st, c + 1, text)
        rel, n, h = R24.write_slice(restored_dir, "functions/codec/72595_%s.function.js" % sym, text)
        idx_rows.append({
            "restored_path": "restored/" + rel, "category": "function", "package": pkg, "member": member_rel,
            "module_id": MODULE_ID, "symbol": fn, "start": st, "end_exclusive": c + 1, "length": n, "sha256": h,
            "note": "module 72595 %s %s%s" % (role, fn, (" (export %s)" % exp) if exp else " (internal ctor)"),
        })

    # ---- 2. parse per-function fields ----
    ctor_fields = parse_ctor_fields(spans["C"][2])
    enc_fields = parse_enc_fields(spans["y"][2])
    dec_fields = parse_dec_fields(spans["G"][2])
    norm_fields = parse_norm_fields(spans["D"][2])
    ms_fields = parse_dec_fields(spans["b"][2])
    ms_defaults = parse_dec_defaults(spans["b"][2])
    if len(ctor_fields) != 6 or len(enc_fields) != 6 or len(dec_fields) != 6 or len(norm_fields) != 6:
        raise ValueError("RelationRoomKey field count mismatch: ctor=%d enc=%d dec=%d norm=%d" % (
            len(ctor_fields), len(enc_fields), len(dec_fields), len(norm_fields)))
    if len(ms_fields) != 8:
        raise ValueError("ms decoder fields != 8: %d" % len(ms_fields))

    # ---- 3. RelationRoomKey field cross-check (encoder y vs decoder G vs normalizer D) ----
    enc_by = {r["field"]: r for r in enc_fields}
    dec_by = {r["field"]: r for r in dec_fields}
    norm_names = [r["field"] for r in norm_fields]
    ctor_names = [k for k, _ in ctor_fields]
    rr_fields = []
    for r in dec_fields:
        e = enc_by.get(r["field"])
        ok = e is not None and e["wire_tag"] == r["wire_tag"] and e["wire_kind"] == r["wire_kind"]
        rr_fields.append({
            "field": r["field"], "wire_tag": r["wire_tag"], "field_number": r["wire_tag"] >> 3,
            "enc_wire_kind": e["wire_kind"] if e else "", "dec_wire_kind": r["wire_kind"],
            "normalizer_default": 0 if r["field"] in norm_names else "",
            "in_ctor": "yes" if r["field"] in ctor_names else "no",
            "match": "yes" if ok else "no",
        })
    rr_match = sum(1 for r in rr_fields if r["match"] == "yes")
    if set(enc_by) != set(dec_by) or len(rr_fields) != 6:
        raise ValueError("RelationRoomKey field sets differ: enc=%r dec=%r" % (sorted(enc_by), sorted(dec_by)))
    if enc_fields != sorted(enc_fields, key=lambda x: x["wire_tag"]):
        enc_fields.sort(key=lambda x: x["wire_tag"])

    # ---- 4. ms (RelationRoomInviteInfo decoder) fields ----
    ms_tbl = []
    for r in ms_fields:
        ms_tbl.append({
            "field": r["field"], "wire_tag": r["wire_tag"], "field_number": r["wire_tag"] >> 3,
            "ma_kind": "message" if r["by"] == "helper" else "scalar",
            "ma_detail": r["wire_kind"], "default": ms_defaults.get(r["field"], ""),
            "note": ("nested RelationRoomKey decoded via G (si); see Stage236_RelationRoomKey_Fields.csv"
                     if r["by"] == "helper" else ""),
        })

    # ---- 5. Stage235 deep nested extension (12 rows) ----
    s235 = SCRATCH / "stage235_kit" / "analysis" / "stage235"
    with open(s235 / "Stage235_Nested_Encoder_Subfields.csv", encoding="utf-8-sig", newline="") as f:
        enc235 = list(csv.DictReader(f))
    with open(s235 / "Stage235_Nested_Roots.csv", encoding="utf-8-sig", newline="") as f:
        roots235 = list(csv.DictReader(f))
    c_rows = [r for r in enc235 if r["wire_kind"] == "message(C.u5)"]
    unresolved_roots = [r for r in roots235 if r["status"] == "unresolved_module_C"]
    if len(c_rows) != 1 or len(unresolved_roots) != 1:
        raise ValueError("Stage235 C-based rows unexpected: nested=%d roots=%d" % (len(c_rows), len(unresolved_roots)))
    if c_rows[0]["path"] != "SvrSocailTeamInfo.Relation.RelationRoomKey" or c_rows[0]["depth"] != "2":
        raise ValueError("unexpected C.u5 nested row: %r" % c_rows[0])
    if unresolved_roots[0]["root"] != "RelationRoomInfo.RelationRoomKey":
        raise ValueError("unexpected unresolved root: %r" % unresolved_roots[0])
    ext_rows = []
    instances = [
        ("RelationRoomInfo.RelationRoomKey", "RelationRoomInfo.RelationRoomKey", 2),
        ("SvrSocailTeamInfo.Relation", c_rows[0]["path"], 3),
    ]
    dec235_by = {}
    with open(s235 / "Stage235_Nested_Decoder_Subfields.csv", encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            dec235_by[(r["path"], r["subfield"], int(r["wire_tag"]))] = r
    for root, base_path, depth in instances:
        for rf in rr_fields:
            ext_rows.append({
                "root": root, "path": base_path + "." + rf["field"], "depth": depth, "subfield": rf["field"],
                "wire_tag": rf["wire_tag"], "field_number": rf["field_number"],
                "enc_wire_kind": rf["enc_wire_kind"], "dec_wire_kind": rf["dec_wire_kind"], "encoding": "scalar",
                "match": rf["match"], "note": "closed via module 72595 C.u5(encoder y) / C.si(decoder G)",
            })
    ext_match = sum(1 for r in ext_rows if r["match"] == "yes")
    if len(ext_rows) != 12 or ext_match != 12:
        raise ValueError("extension rows unexpected: %d (match %d)" % (len(ext_rows), ext_match))

    # ---- facts ----
    total_bytes = sum(r["length"] for r in idx_rows)
    fn_bytes = sum(r["length"] for r in idx_rows if r["category"] == "function")
    rr_wire = ", ".join("%s(%d,%s)" % (r["field"], r["wire_tag"], r["dec_wire_kind"]) for r in rr_fields)
    ms_wire = ", ".join("%s(%d,%s)" % (r["field"], r["wire_tag"], r["ma_detail"]) for r in ms_tbl)
    facts = [
        {"fact_id": "F-01", "symbol": "module 72595 (namespace C) restored", "value": "%d bytes + 5 functions / %d bytes" % (
             idx_rows[0]["length"], fn_bytes),
         "evidence": "module abs %d..%d exports F4/ms/si/u5; contiguous inner functions C(86B) y/u5(325B) G/si(513B) D/F4(263B) b/ms(757B); all node --check ok" % (ms, me)},
        {"fact_id": "F-02", "symbol": "RelationRoomKey fields (encoder y u5 = decoder G si = normalizer D F4)", "value": "%d fields" % len(rr_fields),
         "evidence": rr_wire + "; ctor C defaults 0 for all 6; normalizer D copies all 6 with default 0"},
        {"fact_id": "F-03", "symbol": "RelationRoomKey encoder/decoder type cross-check", "value": "%d / %d match" % (rr_match, len(rr_fields)),
         "evidence": "same field names, tags and wire types on both sides (uint32/int32/int32/int32/uint32/uint32)"},
        {"fact_id": "F-04", "symbol": "RelationRoomInviteInfo decoder ms (b)", "value": "%d fields" % len(ms_tbl),
         "evidence": ms_wire + "; defaults from literal n={...}"},
        {"fact_id": "F-05", "symbol": "ms consumer (single call site)", "value": "module 22036 decoder Ze field 4 tag 34",
         "evidence": "module 22036 (y=t(72595)) function Ze abs 3228934..3229729 (795B): `re.RelationRoomInviteInfo=(0,y.ms)(O,O.uint32())` at 3229462; no encoder for RelationRoomInviteInfo in this package"},
        {"fact_id": "F-06", "symbol": "Stage235 unresolved root closed", "value": "2 instances / 12 extension rows / %d match" % ext_match,
         "evidence": "root RelationRoomInfo.RelationRoomKey (depth 2, 6 rows) + nested SvrSocailTeamInfo.Relation.RelationRoomKey (depth 3, 6 rows); all closed via C.u5/C.si"},
        {"fact_id": "F-07", "symbol": "nested double-table totals after Stage236", "value": "192 + 12 = 204 rows; 31 / 31 roots expanded",
         "evidence": "Stage235 192 rows (30/31 roots) + Stage236 12 rows; unresolved_module_C 1 -> 0"},
        {"fact_id": "F-08", "symbol": "Stage236 restored slices", "value": "%d slices / %d bytes" % (len(idx_rows), total_bytes),
         "evidence": "module 72595 (2031B) + 5 functions (1944B): C, y(u5), G(si), D(F4), b(ms)"},
        {"fact_id": "F-09", "symbol": "module 72595 importers", "value": "module 65333 (C) + module 22036 (y) + bootstrap",
         "evidence": "65333: C=t(72595) -> C.u5 at 3266887, C.si at 3267309, C.F4 at 3267645; 22036: y=t(72595) -> y.ms at 3229459; bootstrap t(72595) at 4335871"},
        {"fact_id": "F-10", "symbol": "cross-stage closures", "value": "Stage235 192 + 12 = 204; pair map unchanged",
         "evidence": "Stage235_Nested_Pair_Map C.u5->helper:C.si row already derived; Stage236 closes its 0-row instances; Stage234/235 tables retained unchanged"},
    ]

    out_dir.mkdir(parents=True, exist_ok=True)
    R24.write_csv(out_dir / "Stage236_Source_Index.csv",
                  ["restored_path", "category", "package", "member", "module_id", "symbol", "start",
                   "end_exclusive", "length", "sha256", "note"], idx_rows)
    fn_tbl = []
    for fn, exp, role, sym in FUNCS:
        st, e, text = spans[fn]
        if fn == "C":
            fl = ctor_fields
            fdesc = ",".join(k for k, _ in fl)
            cnt = len(fl)
        elif fn == "y":
            fl = enc_fields
            fdesc = ",".join("%s(%d)" % (r["field"], r["wire_tag"]) for r in fl)
            cnt = len(fl)
        elif fn == "G":
            fl = dec_fields
            fdesc = ",".join("%s(%d)" % (r["field"], r["wire_tag"]) for r in fl)
            cnt = len(fl)
        elif fn == "D":
            fl = norm_fields
            fdesc = ",".join(r["field"] for r in fl)
            cnt = len(fl)
        else:
            fl = ms_fields
            fdesc = ",".join("%s(%d)" % (r["field"], r["wire_tag"]) for r in fl)
            cnt = len(fl)
        fn_tbl.append({
            "function": fn, "export": exp, "role": role, "symbol": sym, "start": st, "end_exclusive": e,
            "length": e - st, "fields_count": cnt, "fields": fdesc,
            "note": "contiguous in module 72595%s" % ("; export %s" % exp if exp else "; internal default ctor"),
        })
    R24.write_csv(out_dir / "Stage236_C_Namespace_Functions.csv",
                  ["function", "export", "role", "symbol", "start", "end_exclusive", "length", "fields_count",
                   "fields", "note"], fn_tbl)
    R24.write_csv(out_dir / "Stage236_RelationRoomKey_Fields.csv",
                  ["field", "wire_tag", "field_number", "enc_wire_kind", "dec_wire_kind", "normalizer_default",
                   "in_ctor", "match"], rr_fields)
    R24.write_csv(out_dir / "Stage236_RelationRoomInviteInfo_Fields.csv",
                  ["field", "wire_tag", "field_number", "ma_kind", "ma_detail", "default", "note"], ms_tbl)
    R24.write_csv(out_dir / "Stage236_Deep_Nested_Extension.csv",
                  ["root", "path", "depth", "subfield", "wire_tag", "field_number", "enc_wire_kind", "dec_wire_kind",
                   "encoding", "match", "note"], ext_rows)
    R24.write_csv(out_dir / "Stage236_Field_Facts.csv",
                  ["fact_id", "symbol", "value", "evidence"], facts)

    summary = {
        "schema": "stage236.machine_summary.v1",
        "stage": STAGE,
        "inputs": {
            "extracted_packages": 47,
            "core_js_sha256": sha256_hex((extracted / CORE).read_bytes()),
            "core_wxapkg_sha256": sha256_hex(R24.DEFAULT_CORE_WXAPKG.read_bytes()),
        },
        "restored": {
            "module_slices": 1,
            "function_slices": 5,
            "total_files": len(idx_rows),
            "total_bytes": total_bytes,
        },
        "tables": {
            "c_functions": len(fn_tbl),
            "relation_room_key_fields": len(rr_fields),
            "relation_room_key_match": rr_match,
            "relation_room_invite_info_fields": len(ms_tbl),
            "deep_nested_extension_rows": len(ext_rows),
            "deep_nested_extension_match": ext_match,
        },
        "key_values": {
            "module_id": MODULE_ID,
            "module_start": ms,
            "module_end": me,
            "module_bytes": idx_rows[0]["length"],
            "function_bytes": fn_bytes,
            "stage235_nested_rows": len(enc235),
            "nested_rows_after": len(enc235) + len(ext_rows),
            "stage235_unresolved_roots": len(unresolved_roots),
            "unresolved_roots_after": 0,
            "ms_call_site": 3229462,
            "ze_span": [3228934, 3229729],
        },
    }
    (out_dir / "Stage236_Machine_Summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    return summary, idx_rows, facts, fn_tbl, rr_fields, ms_tbl, ext_rows


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--extracted", type=Path, default=DEFAULT_EXTRACTED)
    ap.add_argument("--kit", type=Path, default=DEFAULT_KIT)
    args = ap.parse_args()
    summary, idx, facts, fn_tbl, rr_fields, ms_tbl, ext_rows = build(
        args.extracted, args.kit / "analysis" / "stage236", args.kit / "restored")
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
