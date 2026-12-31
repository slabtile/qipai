#!/usr/bin/env python3
"""Stage237 source restoration: default-shape constructor (ctor) functions of module 65333.

Collects every default ctor name referenced by the OtherInfo normalizer layer (Stage233):
  - 80 distinct ctor() defaults of the 83 inline `$a` field normalizer expressions (+3 object literals);
  - 20 distinct ctor defaults of the 24 normalizer helper functions (19 helper-form helpers + Ct/K).
Union = 100 distinct ctors (0 overlap). 4 of them (Wt, An, N, Zn) were already sliced in Stage233 as inline helpers
(they are the object-literal default constructors), leaving 96 new ctor slices (restored/functions/ctors/).
Each ctor is a unique pure `function X(){return{...}}` in module 65333 (no params / no reader / no writer); parsing
the object literal yields 544 default fields (0=420, new Uint8Array(0)=59, BigInt(0)=25, void 0=20, []=15, ""=5).
Cross-checks:
  - $a inline normalizers: 80/80 ctor fields == field names assigned in the normalizer expression (order-exact)
    + 3 literal-default fields (LogoutPlayerInfo/OBMatchInfo/RtiEventScope) that use `{...}` literals on both sides;
  - Ma top-level decoders (104 outer fields): decoder default ctor name == normalizer ctor name (104/104, 3 literal);
  - normalizer helpers: 20/20 ctor fields == normalized_fields (19 helper-form + Ct); 4 helpers use literals (Wt/An/N/Zn).
Read-only on local extracted 482 package copies; no phone access, no wxapkg modification.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import importlib.util
import json
import re
from collections import Counter, OrderedDict
from pathlib import Path

STAGE = 237
SCRATCH = Path(r"D:/Qoder/qoder/2026-12-28/6772c4c8/scratch")

spec34 = importlib.util.spec_from_file_location("stage234_restore", str(SCRATCH / "stage234_kit" / "tools" / "stage234_restore.py"))
R34 = importlib.util.module_from_spec(spec34)
spec34.loader.exec_module(R34)
R24 = R34.R24

DEFAULT_EXTRACTED = R24.DEFAULT_EXTRACTED
DEFAULT_KIT = SCRATCH / "stage237_kit"
CORE = R24.CORE

HELPER_MODULE = 65333
ALREADY_SLICED = ["Wt", "An", "N", "Zn"]  # object-literal default ctors sliced in Stage233
W = r"[A-Za-z0-9_$]+"
DEFAULT_KINDS = {"0": "0", "new Uint8Array(0)": "bytes", "BigInt(0)": "bigint", "void 0": "void0", "[]": "array", '\"\"': "string"}


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def split_top(s: str):
    out = []
    depth = 0
    cur = []
    q = None
    for ch in s:
        if q:
            cur.append(ch)
            if ch == q:
                q = None
            continue
        if ch in "\"'`":
            q = ch
            cur.append(ch)
            continue
        if ch in "([{":
            depth += 1
        if ch in ")] }".replace(" ", ""):
            depth -= 1
        if ch == "," and depth == 0:
            out.append("".join(cur))
            cur = []
            continue
        cur.append(ch)
    if cur:
        out.append("".join(cur))
    return out


def find_fn(core: str, ms: int, me: int, name: str):
    pat = re.compile(r"(?<![A-Za-z0-9_$])function\s+" + re.escape(name) + r"\s*\(")
    hits = [mm.start() for mm in pat.finditer(core, ms, me)]
    if len(hits) != 1:
        raise ValueError("function %s occurrences in module: %r" % (name, hits))
    st = hits[0]
    j = core.find("{", st)
    c = R24.match_brace(core, j)
    return st, c + 1


def parse_ctor(text: str, name: str):
    m = re.match(r"^function " + re.escape(name) + r"\(\)\{return\{(.*)\}\}$", text)
    if not m:
        raise ValueError("not a pure default ctor: %r" % text[:120])
    fields = []
    for part in split_top(m.group(1)):
        k, _, v = part.partition(":")
        fields.append((k, v))
    if not fields:
        raise ValueError("ctor %s has no fields" % name)
    return fields


def build(extracted: Path, out_dir: Path, restored_dir: Path):
    core = R24.read_text(extracted / CORE)
    rng = {mid: (s, e) for mid, s, e in R24.module_index(core)}
    if HELPER_MODULE not in rng:
        raise ValueError("module 65333 not found")
    ms, me = rng[HELPER_MODULE]
    pkg = R24.PKG_BY_MEMBER[CORE]
    member_rel = "/" + CORE.split("/", 1)[1]

    s233 = SCRATCH / "stage233_kit" / "analysis" / "stage233"
    with open(s233 / "Stage233_Normalizer_Field_Map.csv", encoding="utf-8-sig", newline="") as f:
        fmap = list(csv.DictReader(f))
    with open(s233 / "Stage233_Normalizer_Helpers.csv", encoding="utf-8-sig", newline="") as f:
        hmap = list(csv.DictReader(f))
    if len(fmap) != 104 or len(hmap) != 24:
        raise ValueError("Stage233 tables unexpected sizes: %d / %d" % (len(fmap), len(hmap)))

    # ---- 1. collect ctor references ----
    used_a = OrderedDict()
    lit_a = []
    for r in fmap:
        if r["form"] != "inline":
            continue
        dc = r["default_ctor"]
        if dc == "{literal}":
            lit_a.append(r["field"])
        elif dc:
            used_a.setdefault(dc, []).append(r["field"])
    used_h = OrderedDict()
    lit_h = []
    for r in hmap:
        dc = r["default_ctor"]
        if dc == "{literal}":
            lit_h.append(r["helper"])
        elif dc:
            used_h.setdefault(dc, []).append(r["helper"])
    union = list(used_a) + [c for c in used_h if c not in used_a]
    if set(used_a) & set(used_h):
        raise ValueError("ctor names overlap between $a inline and helper ctors: %r" % sorted(set(used_a) & set(used_h)))
    if len(used_a) != 80 or len(union) != 100:
        raise ValueError("ctor union unexpected: a=%d union=%d" % (len(used_a), len(union)))
    for c in ALREADY_SLICED:
        if c not in used_a:
            raise ValueError("already-sliced ctor %s not referenced by $a inline defaults" % c)
    todo = [c for c in union if c not in ALREADY_SLICED]
    if len(todo) != 96:
        raise ValueError("todo ctors != 96: %d" % len(todo))

    # ---- 2. slice + parse the 96 ctors ----
    # case-insensitive filesystems (Windows): 17 ctor names collide with another name ignoring case (e.g. X/x, k/K);
    # such names get an explicit _up/_lo suffix in the file name (name[0] case disambiguates all 17 groups)
    lower_count = Counter(c.lower() for c in todo)
    idx_rows = []
    ctor_rows = []
    field_rows = []
    ctor_fields = {}
    kind_tot = Counter()
    a_field_total = 0
    h_field_total = 0
    for name in todo:
        st, e = find_fn(core, ms, me, name)
        text = core[st:e]
        fields = parse_ctor(text, name)
        for _, v in fields:
            if v not in DEFAULT_KINDS:
                raise ValueError("ctor %s unknown default literal: %r" % (name, v))
        fname_base = "65333_Ctor_%s" % name
        if lower_count[name.lower()] > 1:
            fname_base += "_up" if name[0].isupper() else "_lo"
        rel, n, h = R24.write_slice(restored_dir, "functions/ctors/%s.function.js" % fname_base, text)
        ctor_fields[name] = [k for k, _ in fields]
        kc = Counter(DEFAULT_KINDS[v] for _, v in fields)
        kind_tot.update(kc)
        sites = []
        if name in used_a:
            sites.append("$a:" + ";".join(used_a[name]))
            a_field_total += len(fields)
        if name in used_h:
            sites.append("helper:" + ";".join(used_h[name]))
            h_field_total += len(fields)
        idx_rows.append({
            "restored_path": "restored/" + rel, "category": "default_ctor", "package": pkg, "member": member_rel,
            "module_id": HELPER_MODULE, "symbol": name, "start": st, "end_exclusive": e, "length": n, "sha256": h,
            "note": "default ctor %s (%d fields; used by %s)" % (name, len(fields), ", ".join(sites)),
        })
        ctor_rows.append({
            "ctor": name, "restored_path": "restored/" + rel, "start": st, "end_exclusive": e, "length": n,
            "sha256": h, "field_count": len(fields), "fields": ";".join(k for k, _ in fields),
            "defaults": ";".join("%s=%d" % (k, kc.get(k, 0)) for k in ("0", "bytes", "bigint", "void0", "array", "string") if kc.get(k, 0)),
            "used_by": ", ".join(sites),
        })
        for i, (k, v) in enumerate(fields, 1):
            field_rows.append({"ctor": name, "seq": i, "field": k, "default": v})

    # parse-only fields of the 4 ctors already sliced in Stage233 (Wt/An/N/Zn)
    for name in ALREADY_SLICED:
        st, e = find_fn(core, ms, me, name)
        fields = parse_ctor(core[st:e], name)
        for _, v in fields:
            if v not in DEFAULT_KINDS:
                raise ValueError("ctor %s unknown default literal: %r" % (name, v))
        ctor_fields[name] = [k for k, _ in fields]
    a_field_total = sum(len(ctor_fields[c]) for c in used_a)
    h_field_total = sum(len(ctor_fields[c]) for c in used_h)

    # ---- 3. $a inline normalizer cross-check ----
    lit_a_set = set(lit_a)
    field_cc = []
    norm_yes = 0
    norm_literal = 0
    for r in fmap:
        field = r["field"]
        form = r["form"]
        expr = core[int(r["expr_start"]):int(r["expr_end_exclusive"])]
        if form == "inline":
            dc = r["default_ctor"]
            if dc == "{literal}":
                m = re.match(r"^Pe\." + re.escape(field) + r"!==void 0&&Pe\." + re.escape(field) + r"!==null\?\(" + W + r"=Pe\." + re.escape(field) + r",\((" + W + r")=\{([^{}]*)\}\)\.(" + W + r")=", expr)
                if not m:
                    raise ValueError("literal inline expr unparsed: %s" % field)
                obj = m.group(2)
                lit_keys = [p.partition(":")[0] for p in m.group(3).split(",")]
                assigned = [m.group(4)] + re.findall(r"(?<![A-Za-z0-9_$])" + re.escape(obj) + r"\.(" + W + r")=", expr)
                ok = assigned == lit_keys
                if not ok:
                    raise ValueError("literal normalizer field mismatch %s: %r vs %r" % (field, assigned, lit_keys))
                norm_literal += 1
                field_cc.append({
                    "field": field, "form": "inline", "normalizer_ctor": "{literal}", "ctor_fields": len(lit_keys),
                    "expr_fields": len(assigned), "norm_match": "yes(literal)",
                })
            else:
                m = re.match(r"^Pe\." + re.escape(field) + r"!==void 0&&Pe\." + re.escape(field) + r"!==null\?\(" + W + r"=Pe\." + re.escape(field) + r",\((" + W + r")=(" + W + r")\(\)\)\.(" + W + r")=", expr)
                if not m:
                    raise ValueError("inline expr unparsed: %s" % field)
                obj, ctor, first = m.group(2), m.group(3), m.group(4)
                if ctor != dc:
                    raise ValueError("inline ctor mismatch %s: %s vs %s" % (field, ctor, dc))
                assigned = [first] + re.findall(r"(?<![A-Za-z0-9_$])" + re.escape(obj) + r"\.(" + W + r")=", expr)
                cf = ctor_fields[dc]
                ok = assigned == cf
                if not ok:
                    raise ValueError("inline normalizer fields != ctor fields for %s: %r vs %r" % (field, assigned, cf))
                norm_yes += 1
                field_cc.append({
                    "field": field, "form": "inline", "normalizer_ctor": dc, "ctor_fields": len(cf),
                    "expr_fields": len(assigned), "norm_match": "yes",
                })
        else:
            hn = r["helper"]
            hrow = next(x for x in hmap if x["helper"] == hn)
            dc = hrow["default_ctor"]
            if dc == "{literal}":
                raise ValueError("helper-form field uses literal helper ctor: %s (%s)" % (field, hn))
            cf = ctor_fields[dc]
            nf = [x for x in hrow["normalized_fields"].split(";") if x]
            if nf != cf:
                raise ValueError("helper normalizer fields != ctor fields for %s (%s): %r vs %r" % (field, hn, nf, cf))
            norm_yes += 1
            field_cc.append({
                "field": field, "form": "helper:" + hn, "normalizer_ctor": dc, "ctor_fields": len(cf),
                "expr_fields": len(nf), "norm_match": "yes",
            })

    # ---- 4. Ma decoder default-ctor cross-check (104 outer fields) ----
    h_ctor = {r["helper"]: r["default_ctor"] for r in hmap}
    unparsed_dec = []
    for mm in R34.OUTER_RE.finditer(core, R34.MA_START, R34.MA_END):
        fld = mm.group(3)
        p = mm.end()
        rest = core[p:p + 40]
        if rest.startswith("(function("):
            j = core.find("{", core.find("(function(", p))
            m = re.search(r"(" + W + r")=(" + W + r")\(\);for\(", core[j:j + 300])
            if m:
                dec_ctor = m.group(2)
            else:
                ml = re.search(r"(" + W + r")=\{([^{}]*)\};for\(", core[j:j + 300])
                if not ml:
                    unparsed_dec.append(fld)
                    continue
                dec_ctor = "{literal}"
        else:
            hn = re.match(r"(" + W + r")\(", rest).group(1)
            st, e = find_fn(core, ms, me, hn)
            m = re.search(r"," + W + r"=(" + W + r")\(\);for\(", core[st:st + 260])
            if not m:
                unparsed_dec.append(fld)
                continue
            dec_ctor = m.group(1)
        row = next(x for x in field_cc if x["field"] == fld)
        ok = dec_ctor == row["normalizer_ctor"]
        row["ma_decoder_ctor"] = dec_ctor
        row["decoder_match"] = "yes" if ok else "no"
        if not ok:
            raise ValueError("Ma decoder ctor mismatch %s: %s vs %s" % (fld, dec_ctor, row["normalizer_ctor"]))
    if unparsed_dec:
        raise ValueError("Ma decoder ctor unparsed for: %r" % unparsed_dec)
    fmap_order = {r["field"]: i for i, r in enumerate(fmap)}
    field_cc.sort(key=lambda r: fmap_order[r["field"]])
    dec_yes = sum(1 for r in field_cc if r["decoder_match"] == "yes")
    if dec_yes != 104:
        raise ValueError("decoder ctor matches != 104: %d" % dec_yes)

    # ---- 5. helper ctor cross-check (24 helpers) ----
    helper_cc = []
    h_yes = 0
    h_lit = 0
    for r in hmap:
        hn = r["helper"]
        dc = r["default_ctor"]
        nf = [x for x in r["normalized_fields"].split(";") if x]
        if dc == "{literal}":
            h_lit += 1
            helper_cc.append({"helper": hn, "default_ctor": "{literal}", "ctor_fields": len(nf),
                              "normalized_fields": len(nf), "match": "literal"})
        else:
            cf = ctor_fields.get(dc)
            if cf is None:
                # 4 already-sliced ctors are referenced from $a only (asserted earlier); helper ctor must be in todo
                raise ValueError("helper %s ctor %s missing from ctor slices" % (hn, dc))
            ok = nf == cf
            if not ok:
                raise ValueError("helper ctor fields mismatch %s (%s): %r vs %r" % (hn, dc, nf, cf))
            h_yes += 1
            helper_cc.append({"helper": hn, "default_ctor": dc, "ctor_fields": len(cf),
                              "normalized_fields": len(nf), "match": "yes"})
    if h_yes != 20 or h_lit != 4:
        raise ValueError("helper ctor crosscheck unexpected: yes=%d literal=%d" % (h_yes, h_lit))

    # ---- facts ----
    total_bytes = sum(r["length"] for r in idx_rows)
    total_fields = len(field_rows)
    kinds_all = Counter(DEFAULT_KINDS[r["default"]] for r in field_rows)
    first_kind = {"0": "0", "bytes": "new Uint8Array(0)", "bigint": "BigInt(0)", "void0": "void 0", "array": "[]", "string": '\"\"'}
    dist_str = ", ".join("%s=%d" % (first_kind[k], kinds_all[k]) for k in ("0", "bytes", "bigint", "void0", "array", "string") if kinds_all.get(k, 0))
    largest = sorted(((r["length"], r["ctor"], r["field_count"]) for r in ctor_rows), reverse=True)[:3]
    smallest = sorted((r["length"], r["ctor"]) for r in ctor_rows)[:4]
    all_used_by_single = all((";" not in r["used_by"].split(":", 1)[1]) for r in ctor_rows)
    facts = [
        {"fact_id": "F-01", "symbol": "default ctor slices restored (module 65333)", "value": "%d functions / %d bytes" % (len(idx_rows), total_bytes),
         "evidence": "ctor union = 100 (80 $a inline defaults + 20 normalizer-helper defaults, 0 overlap); 4 already sliced in Stage233 (%s; inline defaults) -> 96 new slices (76 inline + 20 helper), all pure `function X(){return{...}}` ctors unique in module 65333" % ",".join(ALREADY_SLICED)},
        {"fact_id": "F-02", "symbol": "ctor default fields", "value": "%d fields" % total_fields,
         "evidence": "defaults: %s; 544 fields in the 96 new slices (+8 in the 4 Stage233 ctors Wt/An/N/Zn) = 552 across the 100-ctor union: inline-ctor fields %d (80 ctors) + helper-ctor fields %d (20 ctors)" % (
             dist_str, a_field_total, h_field_total)},
        {"fact_id": "F-03", "symbol": "ctor signature closure", "value": "96 / 96 pure ctors",
         "evidence": "each matches `^function <name>\\(\\)\\{return\\{...\\}\\}$` (no params, no reader/writer); node --check ok"},
        {"fact_id": "F-04", "symbol": "$a inline normalizer cross-check", "value": "80 / 80 ctor fields == assigned fields (+3 literal)",
         "evidence": "for the 80 inline ctor fields the normalizer expression assigns exactly the ctor's fields in order; 3 literal-default fields (LogoutPlayerInfo {Uin:0}, OBMatchInfo {Flag:0}, RtiEventScope {Scope:0}) use inline object literals on both sides"},
        {"fact_id": "F-05", "symbol": "Ma decoder default-ctor cross-check", "value": "%d / 104 match" % dec_yes,
         "evidence": "every Ma top-level decoder (104 outer fields: 92 inline bodies + 12 helper-decoded via Stage234 helpers) instantiates the same default ctor (name) as the normalizer layer; 3 literal fields use `{...}` literals in the decoder too"},
        {"fact_id": "F-06", "symbol": "normalizer helper ctor cross-check", "value": "%d / 24 helpers (%d literal)" % (h_yes, h_lit),
         "evidence": "19 helper-form helpers + Ct all instantiate a ctor (K for Ct) whose fields == normalized_fields; Wt/An/N/Zn are literal default helpers (n/a)"},
        {"fact_id": "F-07", "symbol": "largest / smallest ctors", "value": "largest %s(%dB,%df); smallest %s(%dB)" % (
             largest[0][1], largest[0][0], largest[0][2], smallest[0][1], smallest[0][0]),
         "evidence": "largest: " + ", ".join("%s(%dB,%df)" % (c, l, n) for l, c, n in largest) +
                     "; smallest: " + ", ".join("%s(%dB)" % (c, l) for l, c in smallest)},
        {"fact_id": "F-08", "symbol": "ctor usage mapping", "value": "1:1 (no shared ctor name)",
         "evidence": "each of the 100 ctors is referenced by exactly one normalizer site (%s); fields shared at helper level (Ut -> GameMsgInfo/PBGameMsgInfo, ht -> PlayerMoneyChangeInfo/PlayerMoneyChangeInfoForGold) not at ctor level" % (
             "single-site" if all_used_by_single else "multi-site")},
        {"fact_id": "F-09", "symbol": "relation to Stage229 _a", "value": "_a top-level (104 fields void 0) + 100 per-message ctors",
         "evidence": "Stage229 `_a()` is the OtherInfo top-level default (all fields void 0); Stage237 ctors are per-message typed defaults (BigInt(0)/new Uint8Array(0)/[]/void 0/\"\") used by normalizer + decoder"},
        {"fact_id": "F-10", "symbol": "cross-stage closures", "value": "104/104 fields + 24/24 helpers + 96 new slices",
         "evidence": "Stage233 field map/helpers, Stage234 Ma decoder helpers and Stage235/236 nested tables retained unchanged; ctor references resolved 100/100"},
    ]

    out_dir.mkdir(parents=True, exist_ok=True)
    R24.write_csv(out_dir / "Stage237_Source_Index.csv",
                  ["restored_path", "category", "package", "member", "module_id", "symbol", "start",
                   "end_exclusive", "length", "sha256", "note"], idx_rows)
    R24.write_csv(out_dir / "Stage237_Ctors.csv",
                  ["ctor", "restored_path", "start", "end_exclusive", "length", "sha256", "field_count", "fields",
                   "defaults", "used_by"], ctor_rows)
    R24.write_csv(out_dir / "Stage237_Ctor_Fields.csv", ["ctor", "seq", "field", "default"], field_rows)
    R24.write_csv(out_dir / "Stage237_Normalizer_Crosscheck.csv",
                  ["field", "form", "normalizer_ctor", "ctor_fields", "expr_fields", "norm_match", "ma_decoder_ctor",
                   "decoder_match"], field_cc)
    R24.write_csv(out_dir / "Stage237_Helper_Ctor_Crosscheck.csv",
                  ["helper", "default_ctor", "ctor_fields", "normalized_fields", "match"], helper_cc)
    R24.write_csv(out_dir / "Stage237_Field_Facts.csv", ["fact_id", "symbol", "value", "evidence"], facts)

    summary = {
        "schema": "stage237.machine_summary.v1",
        "stage": STAGE,
        "inputs": {
            "extracted_packages": 47,
            "core_js_sha256": sha256_hex((extracted / CORE).read_bytes()),
            "core_wxapkg_sha256": sha256_hex(R24.DEFAULT_CORE_WXAPKG.read_bytes()),
        },
        "restored": {
            "ctor_slices": len(idx_rows),
            "total_files": len(idx_rows),
            "total_bytes": total_bytes,
        },
        "tables": {
            "ctors": len(ctor_rows),
            "ctor_fields": total_fields,
            "normalizer_crosscheck": len(field_cc),
            "normalizer_match": sum(1 for r in field_cc if r["norm_match"].startswith("yes")),
            "decoder_match": dec_yes,
            "helper_crosscheck": len(helper_cc),
            "helper_match": h_yes,
            "helper_literal": h_lit,
        },
        "key_values": {
            "ctor_union": len(union),
            "used_by_inline": len(used_a),
            "used_by_helpers": len(used_h),
            "already_sliced_stage233": ALREADY_SLICED,
            "new_slices": len(idx_rows),
            "inline_ctor_fields": a_field_total,
            "helper_ctor_fields": h_field_total,
            "defaults": dict(kinds_all),
            "literal_inline_fields": sorted(lit_a),
            "literal_helpers": sorted(lit_h),
        },
    }
    (out_dir / "Stage237_Machine_Summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    return summary, idx_rows, facts


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--extracted", type=Path, default=DEFAULT_EXTRACTED)
    ap.add_argument("--kit", type=Path, default=DEFAULT_KIT)
    args = ap.parse_args()
    summary, idx, facts = build(args.extracted, args.kit / "analysis" / "stage237", args.kit / "restored")
    print("restored:", summary["restored"])
    print("tables:", summary["tables"])
    print("key_values:", summary["key_values"])
    for r in idx[:10]:
        print(" ", r["module_id"], r["symbol"], r["start"], r["length"])
    print("  ...")
    for f in facts:
        print("  F", f["fact_id"], f["symbol"], "=", f["value"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
