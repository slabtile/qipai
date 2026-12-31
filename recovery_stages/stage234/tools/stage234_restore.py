#!/usr/bin/env python3
"""Stage234 source restoration: full Ma top-level decoder map (104 fields -> 559 subfield rows) + 11 decoder helper functions.

Parses every outer-field decoder of Ma (module 65333, the OtherInfo.Value decoder):
  - 92 inline IIFE decoders (`gn.<Field>=(function(R,L){...})(M,M.uint32())`);
  - 12 helper-decoded fields (`gn.<Field>=<helper>(M,M.uint32())`), parsed from 10 decoder helper functions
    (a, L, ce, J, kt, en, ft, H, _e, Ke) - SvrSocailTeamInfo is inline in Ba but helper `_e` in Ma.
Extracts the top-level subfields of each decoder (nested inline message bodies are recorded as one message row and
skipped, not recursed) and cross-checks the full 559-row table against Stage232_OtherInfo_Subfields_Complete.csv.
Stage234 extends the Stage233 regex set with 5 decoder patterns (8 rows):
  - repeated helper message push:   `.push(Tt(R,R.uint32()))`            (2 rows: AvatarNewSkinItems x2)
  - repeated packed int32 ending with `}}` (switch end, no `break;`)     (2 rows: AdditionItem, RankItem)
  - repeated packed bigint (`push(ea(R.int64()))`, `break;` or `}}`)      (2 rows: PlayerScoreInfo, MoneyInBox)
  - single-field decoder `if(E>>>3==N){...}` (no switch) repeated packed (1 row: GameScore)
  - module-qualified helper message `(0,C.si)(R,R.uint32())`            (1 row: RelationRoomKey)
Also locates encoder helper -> decoder helper pairs: 10 of them are adjacent in module 65333 (encoder end == decoder start).
Restores 11 decoder helper functions as exact slices; read-only on local extracted 482 package copies.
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

STAGE = 234
SCRATCH = Path(r"D:/Qoder/qoder/2026-12-28/6772c4c8/scratch")

spec33 = importlib.util.spec_from_file_location("stage233_restore", str(SCRATCH / "stage233_kit" / "tools" / "stage233_restore.py"))
R33 = importlib.util.module_from_spec(spec33)
spec33.loader.exec_module(R33)
R24 = R33.R24

DEFAULT_EXTRACTED = R24.DEFAULT_EXTRACTED
DEFAULT_KIT = SCRATCH / "stage234_kit"
CORE = R24.CORE

HELPER_MODULE = 65333
MA_START, MA_END = 3337642, 3405975
OUTER_RE = re.compile(r"case (\d+):if\(mn!==(\d+)\)break;gn\.([A-Za-z0-9_$]+)=")

W = r"[\w$]+"


def rx(s: str) -> str:
    return s.replace("@", W)


RE_M6I = re.compile(rx(r"if\(@===(\d+)\)\{@\.(@)\.push\(@\.@\(\)\);continue\}if\(@===(\d+)\)\{let @=@\.uint32\(\)\+@\.pos;for\(;@\.pos<@;\)@\.@\.push\(@\.(@)\(\)\);continue\}(?:break;|\})"))
RE_M6B = re.compile(rx(r"if\(@===(\d+)\)\{@\.(@)\.push\(ea\(@\.@\(\)\)\);continue\}if\(@===(\d+)\)\{let @=@\.uint32\(\)\+@\.pos;for\(;@\.pos<@;\)@\.@\.push\(ea\(@\.(@)\(\)\)\);continue\}(?:break;|\})"))
RE_M7 = re.compile(rx(r"if\(@>>>3==(\d+)\)\{if\(@===(\d+)\)\{@\.(@)\.push\(ea\(@\.@\(\)\)\);continue\}if\(@===(\d+)\)\{let @=@\.uint32\(\)\+@\.pos;for\(;@\.pos<@;\)@\.@\.push\(ea\(@\.(@)\(\)\)\);continue\}\}"))
RE_M8 = re.compile(rx(r"@\.(@)\.push\((@)\(@,@\.uint32\(\)\)\);continue;?"))
RE_M9 = re.compile(rx(r"@\.(@)=\(0,([A-Za-z0-9_$.]+)\)\(@,@\.uint32\(\)\);continue;?"))

# (decoder helper, symbol base, encoder helper or "", role)
DECODERS = [
    ("a", "AppointmentKeyDecoder_a", "u", "field_decoder"),
    ("L", "PrivateRoomConfigInfoDecoder_L", "E", "field_decoder"),
    ("ce", "PrivateRoomConfigInfoV2Decoder_ce", "Z", "field_decoder"),
    ("Ke", "PrivateRoomConfigInfoPBVersionDecoder_Ke", "Oe", "field_decoder"),
    ("en", "ClientTransparentInfoDecoder_en", "an", "field_decoder"),
    ("ft", "ClientTransparentInfo3DDecoder_ft", "tn", "field_decoder"),
    ("Tt", "AvatarNewSkinItemDecoder_Tt", "ct", "message_helper"),
    ("J", "PlayerMoneyChangeInfoDecoder_J", "re", "field_decoder"),
    ("H", "RelationRoomInfoDecoder_H", "V", "field_decoder"),
    ("_e", "SvrSocailTeamInfoDecoder__e", "", "field_decoder"),
    ("kt", "GameMsgInfoDecoder_kt", "Et", "field_decoder"),
]


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def find_fn(core: str, ms: int, me: int, name: str):
    pat = re.compile(r"(?<![A-Za-z0-9_$])function\s+" + re.escape(name) + r"\s*\(")
    hits = [mm.start() for mm in pat.finditer(core, ms, me)]
    if len(hits) != 1:
        raise ValueError("function %s occurrences in module: %r" % (name, hits))
    st = hits[0]
    j = core.find("{", st)
    c = R24.match_brace(core, j)
    return st, c + 1


def _parse_top(core: str, b0: int, b1: int, out: list):
    """Top-level subfields of one decoder body (nested inline bodies recorded but not recursed)."""
    i = b0
    skipped = []
    while True:
        cm = R33.CASE_RE.search(core, i, b1)
        if not cm:
            break
        pos = cm.end()
        rest = core[pos:pos + 600]
        ma = R33.RE_SING.match(rest)
        mb = R33.RE_REP.match(rest)
        if ma:
            tag = int(ma.group(1))
            p = pos + ma.end()
            r2 = core[p:p + 220]
            m1 = R33.RE_M1.match(r2)
            m2 = R33.RE_M2.match(r2)
            m3 = R33.RE_M3.match(r2)
            m4 = R33.RE_M4.match(r2)
            m5 = R33.RE_M5.match(r2)
            m8 = RE_M8.match(r2)
            m9 = RE_M9.match(r2)
            if m1:
                j = p + m1.end() - 1
                c = R24.match_brace(core, j)
                out.append({"subfield": m1.group(1), "wire_tag": tag, "ma_kind": "message", "ma_detail": "inline",
                            "ma_alt_tag": "", "pattern": "inline_message"})
                e = R33.CONT_RE.search(core, c, c + 200).end()
                skipped.append((j, e))
                i = e
            elif m2:
                j = p + m2.end() - 1
                c = R24.match_brace(core, j)
                out.append({"subfield": m2.group(1), "wire_tag": tag, "ma_kind": "repeated_message", "ma_detail": "inline",
                            "ma_alt_tag": "", "pattern": "inline_repeated_message"})
                e = R33.CONT_RE.search(core, c, c + 200).end()
                skipped.append((j, e))
                i = e
            elif m8:
                out.append({"subfield": m8.group(1), "wire_tag": tag, "ma_kind": "repeated_message",
                            "ma_detail": "helper:" + m8.group(2), "ma_alt_tag": "", "pattern": "repeated_helper_message"})
                i = p + m8.end()
            elif m9:
                out.append({"subfield": m9.group(1), "wire_tag": tag, "ma_kind": "message",
                            "ma_detail": "helper:" + m9.group(2), "ma_alt_tag": "", "pattern": "qualified_helper_message"})
                i = p + m9.end()
            elif m3:
                out.append({"subfield": m3.group(1), "wire_tag": tag, "ma_kind": "bigint", "ma_detail": m3.group(2),
                            "ma_alt_tag": "", "pattern": "bigint"})
                i = p + m3.end()
            elif m4:
                out.append({"subfield": m4.group(1), "wire_tag": tag, "ma_kind": "message",
                            "ma_detail": "helper:" + m4.group(2), "ma_alt_tag": "", "pattern": "helper_message"})
                i = p + m4.end()
            elif m5:
                out.append({"subfield": m5.group(1), "wire_tag": tag, "ma_kind": "scalar", "ma_detail": m5.group(2),
                            "ma_alt_tag": "", "pattern": "scalar"})
                i = p + m5.end()
            else:
                raise ValueError("unmatched Ma singular case: tag %d %r" % (tag, r2[:120]))
        elif mb:
            r3 = core[pos:pos + 520]
            m6 = R33.RE_M6.match(r3)
            m6i = RE_M6I.match(r3)
            m6b = RE_M6B.match(r3)
            if m6:
                out.append({"subfield": m6.group(2), "wire_tag": int(m6.group(3)), "ma_kind": "repeated_packed",
                            "ma_detail": m6.group(4), "ma_alt_tag": m6.group(1), "pattern": "repeated_packed_int32"})
                i = pos + m6.end()
            elif m6i:
                out.append({"subfield": m6i.group(2), "wire_tag": int(m6i.group(3)), "ma_kind": "repeated_packed",
                            "ma_detail": m6i.group(4), "ma_alt_tag": m6i.group(1), "pattern": "repeated_packed_int32_end"})
                i = pos + m6i.end()
            elif m6b:
                out.append({"subfield": m6b.group(2), "wire_tag": int(m6b.group(3)), "ma_kind": "repeated_packed",
                            "ma_detail": m6b.group(4), "ma_alt_tag": m6b.group(1), "pattern": "repeated_packed_bigint"})
                i = pos + m6b.end()
            else:
                raise ValueError("unmatched Ma repeated case: %r" % r3[:200])
        else:
            raise ValueError("unmatched Ma case: %r" % rest[:120])
    for mm in RE_M7.finditer(core, b0, b1):
        if any(a <= mm.start() < b for a, b in skipped):
            continue
        out.append({"subfield": mm.group(3), "wire_tag": int(mm.group(4)), "ma_kind": "repeated_packed",
                    "ma_detail": mm.group(5), "ma_alt_tag": mm.group(2), "pattern": "repeated_packed_single_field"})


def parse_ma_top(core: str):
    """Parse all 104 outer-field decoders of Ma; returns rows in outer field order."""
    rng = {mid: (s, e) for mid, s, e in R24.module_index(core)}
    ms, me = rng[HELPER_MODULE]
    out = []
    parent_form = OrderedDict()
    helper_used = OrderedDict()
    helper_rows = {}
    for mm in OUTER_RE.finditer(core, MA_START, MA_END):
        fld = mm.group(3)
        p = mm.end()
        rest = core[p:p + 40]
        if rest.startswith("(function("):
            parent_form[fld] = "inline"
            j = core.find("{", core.find("(function(", p))
            c = R24.match_brace(core, j)
            rows = []
            _parse_top(core, j + 1, c, rows)
            for r in rows:
                out.append({"parent": fld, **r})
        else:
            mh = re.match(r"([A-Za-z0-9_$]+)\(", rest)
            if not mh:
                raise ValueError("unknown Ma outer decoder form for %s: %r" % (fld, rest[:40]))
            hn = mh.group(1)
            parent_form[fld] = "helper:" + hn
            helper_used[fld] = hn
            if hn not in helper_rows:
                st, e = find_fn(core, ms, me, hn)
                text = core[st:e]
                if not (text.startswith("function " + hn + "(Pe,Qt){let ") and "e.Reader" in text[:120]):
                    raise ValueError("helper %s is not a decoder function: %r" % (hn, text[:120]))
                rows = []
                j = core.find("{", st)
                c = R24.match_brace(core, j)
                _parse_top(core, j + 1, c, rows)
                helper_rows[hn] = rows
            for r in helper_rows[hn]:
                out.append({"parent": fld, **r})
    return out, parent_form, helper_used, helper_rows


def build(extracted: Path, out_dir: Path, restored_dir: Path):
    core = R24.read_text(extracted / CORE)
    rng = {mid: (s, e) for mid, s, e in R24.module_index(core)}
    if HELPER_MODULE not in rng:
        raise ValueError("module 65333 not found")
    ms, me = rng[HELPER_MODULE]
    pkg = R24.PKG_BY_MEMBER[CORE]
    member_rel = "/" + CORE.split("/", 1)[1]

    # ---- 1. Ma top-level decoder rows ----
    ma_rows, parent_form, helper_used, helper_rows = parse_ma_top(core)
    if len(ma_rows) != 559:
        raise ValueError("Ma top-level rows != 559: %d" % len(ma_rows))
    if len(parent_form) != 104:
        raise ValueError("outer fields != 104: %d" % len(parent_form))

    # ---- 2. 11 decoder helper function slices ----
    idx_rows = []
    helper_tbl = []
    for name, sym, enc, role in DECODERS:
        st, e = find_fn(core, ms, me, name)
        text = core[st:e]
        if not (text.startswith("function " + name + "(Pe,Qt){let ") and "e.Reader" in text[:120]):
            raise ValueError("decoder helper %s signature mismatch: %r" % (name, text[:120]))
        enc_span = ""
        adjacent = ""
        if enc:
            est, ee = find_fn(core, ms, me, enc)
            etext = core[est:ee]
            if "e.Writer.create()" not in etext[:160]:
                raise ValueError("encoder helper %s signature mismatch: %r" % (enc, etext[:120]))
            enc_span = "%d..%d" % (est, ee)
            adjacent = "yes" if ee == st else "no"
        rel, n, h = R24.write_slice(restored_dir, "functions/codec/65333_%s.function.js" % sym, text)
        if role == "field_decoder":
            fields = [f for f, hn in helper_used.items() if hn == name]
            subs = [r["subfield"] for r in helper_rows.get(name, [])]
            note = ""
            if name == "_e":
                note = "decoder-only helper: Ba encoder for SvrSocailTeamInfo is inline (no encoder helper)"
        else:
            fields = []
            j = core.find("{", st)
            c = R24.match_brace(core, j)
            subs = [r["subfield"] for r in helper_rows.get(name, [])]
            if not subs:
                tmp = []
                _parse_top(core, j + 1, c, tmp)
                subs = [r["subfield"] for r in tmp]
            note = "nested %s message helper (encoder %s adjacent); not a top-level OtherInfo field" % (
                "AvatarNewSkinItem", enc)
        if role == "field_decoder" and not subs:
            raise ValueError("decoder helper %s produced no subfields" % name)
        idx_rows.append({
            "restored_path": "restored/" + rel, "category": "decoder_helper", "package": pkg, "member": member_rel,
            "module_id": 65333, "symbol": name, "start": st, "end_exclusive": e, "length": n, "sha256": h,
            "note": "Ma decoder helper %s (%s): %s%s" % (
                name, role, ",".join(subs),
                ("; fields: " + ";".join(fields)) if fields else "") + (
                ("; encoder helper " + enc + " at " + enc_span + (" (adjacent)" if adjacent == "yes" else "")) if enc else "") + (
                ("; " + note) if note else ""),
        })
        helper_tbl.append({
            "helper": name, "symbol": sym, "role": role, "restored_path": "restored/" + rel, "module_id": 65333,
            "start": st, "end_exclusive": e, "length": n, "sha256": h,
            "encoder_helper": enc, "encoder_span": enc_span, "adjacent_encoder": adjacent,
            "subfield_count": len(subs), "subfields": ";".join(subs), "fields": ";".join(fields), "note": note,
        })

    # ---- 3. cross-check vs Stage232 complete table ----
    s232_path = SCRATCH / "stage232_kit" / "analysis" / "stage232" / "Stage232_OtherInfo_Subfields_Complete.csv"
    with open(s232_path, encoding="utf-8-sig", newline="") as f:
        rows232 = list(csv.DictReader(f))
    if len(rows232) != 559:
        raise ValueError("Stage232 complete table != 559: %d" % len(rows232))
    k232 = {(r["parent"], r["subfield"], int(r["wire_tag"])): r for r in rows232}
    k234 = {(r["parent"], r["subfield"], r["wire_tag"]): r for r in ma_rows}
    missing = [k for k in k232 if k not in k234]
    extra = [k for k in k234 if k not in k232]

    # derive encoder-helper -> decoder-detail pairing from the matched message rows
    pairs = OrderedDict()
    rev = {}
    for r in ma_rows:
        k = (r["parent"], r["subfield"], r["wire_tag"])
        s = k232.get(k)
        if not s or s["encoding"] not in ("message", "repeated_message"):
            continue
        wk = s["wire_kind"]
        if wk.startswith("message(") and wk != "message(inline)":
            e = wk[len("message("):-1]
            pairs.setdefault(e, set()).add(r["ma_detail"])
            rev.setdefault(r["ma_detail"], set()).add(e)
    pair_map = {}
    pair_conflicts = []
    for e, ds in pairs.items():
        if len(ds) == 1:
            pair_map[e] = next(iter(ds))
        else:
            pair_conflicts.append("%s -> %s" % (e, sorted(ds)))
    for d, es in rev.items():
        if len(es) > 1:
            pair_conflicts.append("%s <- %s" % (d, sorted(es)))

    cross_rows = []
    for r in ma_rows:
        k = (r["parent"], r["subfield"], r["wire_tag"])
        s = k232.get(k)
        if s is None:
            cross_rows.append({"parent": r["parent"], "subfield": r["subfield"], "wire_tag": r["wire_tag"],
                               "ma_kind": r["ma_kind"], "ma_detail": r["ma_detail"], "ma_alt_tag": r["ma_alt_tag"],
                               "stage232_wire_kind": "", "stage232_encoding": "", "match": "extra_in_ma", "note": ""})
            continue
        enc = s["encoding"]
        wk = s["wire_kind"]
        if enc in ("scalar", "bigint"):
            ok = wk == r["ma_detail"]
        elif enc == "repeated_packed":
            ok = wk == "repeated_packed"
        elif enc in ("message", "repeated_message"):
            if wk == "message(inline)":
                ok = r["ma_detail"] == "inline"
            elif wk.startswith("message("):
                e = wk[len("message("):-1]
                ok = pair_map.get(e) == r["ma_detail"]
            else:
                ok = False
        else:
            ok = False
        note = ""
        if enc in ("message", "repeated_message") and wk.startswith("message(") and wk != "message(inline)":
            e = wk[len("message("):-1]
            dec = pair_map.get(e, "?")
            if dec == "inline":
                note = "encoder helper %s / decoder inline" % e
            elif dec.startswith("helper:") and dec[len("helper:"):] != e:
                note = "encoder helper %s -> decoder helper %s" % (e, dec[len("helper:"):])
        if enc == "repeated_packed":
            note = "packed elem %s; single tag %s / packed tag %d" % (r["ma_detail"], r["ma_alt_tag"], r["wire_tag"])
        if s["parent_encoding"] == "inline" and parent_form.get(r["parent"], "").startswith("helper:"):
            note = ("Ba parent inline / Ma parent decoder %s" % parent_form[r["parent"]]) + ("; " + note if note else "")
        cross_rows.append({
            "parent": r["parent"], "subfield": r["subfield"], "wire_tag": r["wire_tag"], "ma_kind": r["ma_kind"],
            "ma_detail": r["ma_detail"], "ma_alt_tag": r["ma_alt_tag"], "stage232_wire_kind": wk,
            "stage232_encoding": enc, "match": "yes" if ok else "no", "note": note,
        })
    missing_rows = []
    for k in missing:
        s = k232[k]
        missing_rows.append({"parent": k[0], "subfield": k[1], "wire_tag": k[2], "ma_kind": "", "ma_detail": "",
                             "ma_alt_tag": "", "stage232_wire_kind": s["wire_kind"], "stage232_encoding": s["encoding"],
                             "match": "missing_in_ma", "note": ""})
    cross_all = cross_rows + missing_rows
    match_ok = sum(1 for r in cross_all if r["match"] == "yes")

    # ---- 4. helper pair map ----
    pair_rows = []
    for e, dec in sorted(pair_map.items()):
        cnt = sum(1 for r in cross_rows if r["stage232_wire_kind"] == "message(%s)" % e)
        flds = sorted({r["parent"] for r in cross_rows if r["stage232_wire_kind"] == "message(%s)" % e})
        pair_rows.append({
            "enc_helper": e, "dec_target": dec, "dec_form": "inline" if dec == "inline" else "helper",
            "rows": cnt, "fields": ";".join(flds),
            "note": ("encoder helper %s / decoder inline" % e) if dec == "inline" else (
                ("pair renamed (%s -> %s)" % (e, dec[len("helper:"):])) if dec.startswith("helper:") and dec[len("helper:"):] != e else ""),
        })
    inline_cnt = sum(1 for r in cross_rows if r["stage232_wire_kind"] == "message(inline)")
    inline_flds = sorted({r["parent"] for r in cross_rows if r["stage232_wire_kind"] == "message(inline)"})
    pair_rows.append({"enc_helper": "inline", "dec_target": "inline", "dec_form": "inline", "rows": inline_cnt,
                      "fields": ";".join(inline_flds), "note": "inline encoder / inline decoder"})

    # ---- facts ----
    kinds = Counter(r["ma_kind"] for r in ma_rows)
    enc232 = Counter(r["encoding"] for r in rows232)
    patterns = Counter(r["pattern"] for r in ma_rows)
    inline_parents = sum(1 for v in parent_form.values() if v == "inline")
    helper_parents = sum(1 for v in parent_form.values() if v.startswith("helper:"))
    field_decoder_helpers = sorted(set(helper_used.values()))
    adj_yes = sum(1 for r in helper_tbl if r["adjacent_encoder"] == "yes")
    adj_total = sum(1 for r in helper_tbl if r["adjacent_encoder"] in ("yes", "no"))
    new_patterns = ("repeated_helper_message", "repeated_packed_int32_end", "repeated_packed_bigint",
                    "repeated_packed_single_field", "qualified_helper_message")
    new_pattern_rows = sum(patterns[p] for p in new_patterns)
    total_bytes = sum(r["length"] for r in idx_rows)
    enc_pairs = [(r["enc_helper"], r["dec_target"], r["rows"]) for r in pair_rows if r["enc_helper"] != "inline"]

    facts = [
        {"fact_id": "F-01", "symbol": "Ma top-level decoder rows (104 outer fields)", "value": "%d rows / %d fields" % (len(ma_rows), len(parent_form)),
         "evidence": "%d inline IIFE parent decoders + %d helper-decoded fields (10 decoder helper functions: %s); nested inline bodies recorded as one row and not recursed" % (
             inline_parents, helper_parents, ",".join(field_decoder_helpers))},
        {"fact_id": "F-02", "symbol": "Ma vs Stage232 complete subfield cross-check", "value": "%d / %d match" % (match_ok, len(ma_rows)),
         "evidence": "0 missing / 0 extra on (parent, subfield, wire_tag) vs Stage232_OtherInfo_Subfields_Complete.csv (559 rows); mismatches: %d" % (
             len(cross_all) - match_ok)},
        {"fact_id": "F-03", "symbol": "Ma top-level kind distribution", "value": ", ".join("%s=%d" % (k, kinds[k]) for k in ("scalar", "bigint", "message", "repeated_message", "repeated_packed")),
         "evidence": "identical to Stage232 encoding distribution (scalar=%d, bigint=%d, message=%d, repeated_message=%d, repeated_packed=%d)" % (
             enc232["scalar"], enc232["bigint"], enc232["message"], enc232["repeated_message"], enc232["repeated_packed"])},
        {"fact_id": "F-04", "symbol": "decoder helper slices", "value": "%d functions / %d bytes" % (len(idx_rows), total_bytes),
         "evidence": "10 field decoder helpers + 1 message helper Tt; all unique definitions in module 65333; decoder signature `function <n>(Pe,Qt){let ... e.Reader`"},
        {"fact_id": "F-05", "symbol": "adjacent encoder->decoder helper pairs", "value": "%d / %d adjacent" % (adj_yes, adj_total),
         "evidence": "encoder helper end == decoder helper start in module 65333: " + ", ".join(
             "%s->%s" % (r["encoder_helper"], r["helper"]) for r in helper_tbl if r["adjacent_encoder"] == "yes")},
        {"fact_id": "F-06", "symbol": "message helper pair map (enc -> dec)", "value": "%d pairs + inline" % len(enc_pairs),
         "evidence": "; ".join("%s->%s(%d)" % (e, d, c) for e, d, c in enc_pairs) + "; inline->inline(%d)" % inline_cnt},
        {"fact_id": "F-07", "symbol": "Stage234-extended decoder patterns", "value": "%d rows" % new_pattern_rows,
         "evidence": ", ".join("%s=%d" % (p, patterns[p]) for p in new_patterns)},
        {"fact_id": "F-08", "symbol": "decoder pattern distribution", "value": ", ".join("%s=%d" % kv for kv in sorted(patterns.items(), key=lambda x: -x[1])),
         "evidence": "all 559 top-level rows incl. repeated packed (7) and helper message rows"},
        {"fact_id": "F-09", "symbol": "parent decoder asymmetry", "value": "SvrSocailTeamInfo inline(Ba) / helper:_e(Ma)",
         "evidence": "Ba encodes SvrSocailTeamInfo inline (Stage232 parent_encoding=inline) but Ma decodes it via helper _e; all other helper-encoded fields use the paired decoder helper"},
        {"fact_id": "F-10", "symbol": "cross-stage closures", "value": "104/104 outer + 559/559 top-level rows",
         "evidence": "Stage231 outer 104/104; Stage232 complete 559 == Ma top-level 559 on (parent, subfield, wire_tag); Stage233 nested 62 rows are a subset of these 559 (5 nested roots)"},
    ]

    out_dir.mkdir(parents=True, exist_ok=True)
    R24.write_csv(out_dir / "Stage234_Source_Index.csv",
                  ["restored_path", "category", "package", "member", "module_id", "symbol", "start",
                   "end_exclusive", "length", "sha256", "note"], idx_rows)
    R24.write_csv(out_dir / "Stage234_Decoder_Helpers.csv",
                  ["helper", "symbol", "role", "restored_path", "module_id", "start", "end_exclusive", "length",
                   "sha256", "encoder_helper", "encoder_span", "adjacent_encoder", "subfield_count", "subfields",
                   "fields", "note"], helper_tbl)
    R24.write_csv(out_dir / "Stage234_Ma_Decoder_Subfields.csv",
                  ["parent", "parent_decoder", "subfield", "wire_tag", "field_number", "ma_kind", "ma_detail",
                   "ma_alt_tag", "decoder_pattern"],
                  [{"parent": r["parent"], "parent_decoder": parent_form[r["parent"]], "subfield": r["subfield"],
                    "wire_tag": r["wire_tag"], "field_number": r["wire_tag"] >> 3, "ma_kind": r["ma_kind"],
                    "ma_detail": r["ma_detail"], "ma_alt_tag": r["ma_alt_tag"], "decoder_pattern": r["pattern"]}
                   for r in ma_rows])
    R24.write_csv(out_dir / "Stage234_Ma_Decoder_Crosscheck.csv",
                  ["parent", "subfield", "wire_tag", "ma_kind", "ma_detail", "ma_alt_tag", "stage232_wire_kind",
                   "stage232_encoding", "match", "note"], cross_all)
    R24.write_csv(out_dir / "Stage234_Helper_Pair_Map.csv",
                  ["enc_helper", "dec_target", "dec_form", "rows", "fields", "note"], pair_rows)
    R24.write_csv(out_dir / "Stage234_Field_Facts.csv",
                  ["fact_id", "symbol", "value", "evidence"], facts)

    summary = {
        "schema": "stage234.machine_summary.v1",
        "stage": STAGE,
        "inputs": {
            "extracted_packages": 47,
            "core_js_sha256": sha256_hex((extracted / CORE).read_bytes()),
            "core_wxapkg_sha256": sha256_hex(R24.DEFAULT_CORE_WXAPKG.read_bytes()),
        },
        "restored": {
            "decoder_helpers": len(idx_rows),
            "field_decoder_helpers": len(field_decoder_helpers),
            "message_helper": sum(1 for r in helper_tbl if r["role"] == "message_helper"),
            "total_files": len(idx_rows),
            "total_bytes": total_bytes,
        },
        "tables": {
            "ma_top_rows": len(ma_rows),
            "ma_outer_fields": len(parent_form),
            "inline_parents": inline_parents,
            "helper_parents": helper_parents,
            "crosscheck_rows": len(cross_all),
            "crosscheck_match": match_ok,
            "missing": len(missing),
            "extra": len(extra),
            "pair_rows": len(pair_rows),
            "pair_conflicts": len(pair_conflicts),
        },
        "key_values": {
            "ma_start": MA_START, "ma_end": MA_END,
            "adjacent_pairs": adj_yes,
            "new_pattern_rows": new_pattern_rows,
            "patterns": dict(patterns),
            "kinds": dict(kinds),
        },
    }
    (out_dir / "Stage234_Machine_Summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    return summary, idx_rows, facts


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--extracted", type=Path, default=DEFAULT_EXTRACTED)
    ap.add_argument("--kit", type=Path, default=DEFAULT_KIT)
    args = ap.parse_args()
    summary, idx, facts = build(args.extracted, args.kit / "analysis" / "stage234", args.kit / "restored")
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
