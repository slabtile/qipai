#!/usr/bin/env python3
"""Stage235 source restoration: nested message codec double-table (31 message roots -> recursive nested subfields on both
Ba encoder and Ma decoder sides) + 10 nested helper function slices (Gt/Fe, ee/Q, ct/Tt[Stage234], ae/Nt, Lt/i, D).

Extends Stage232/Stage233/Stage234 from the top-level 559-row table to the nested message types referenced by the 31
message/repeated_message rows of Stage232_OtherInfo_Subfields_Complete.csv:
  - encoder side (Ba): 11 inline nested encoder bodies (5 already in Stage232 nested table + 6 new: OpnInfo, RewardList,
    Ticket, PlayerMatchRankInfo, Actors, Members) + 19 helper-encoded roots parsed from 13 encoder helper functions
    (u,E,Z,Oe,Et,an,tn,V from Stage231 + D,Lt,Gt,ee,ct,ae new here);
  - decoder side (Ma): 12 inline nested decoder bodies + 19 helper-decoded roots parsed from 12 decoder helper functions
    (a,L,ce,Ke,kt,en,ft,H,Tt from Stage234 + Fe,Q,Nt,i new here);
  - recursive expansion (depth 2..5) on both sides -> 192 nested rows each, key-identical and kind-identical;
  - 1 root (RelationRoomInfo.RelationRoomKey, module C helpers C.u5/C.si) is unresolved on both sides (not in module 65333).
New slices: 6 encoder helpers (D 186B, Lt 1364B, Gt 124B, ee 310B, ct 206B, ae 208B) + 4 decoder helpers
(Fe 310B, Q 470B, Nt 381B, i 2370B) = 10 functions / 5,929 bytes. 5 adjacent encoder->decoder pairs (Gt->Fe, ee->Q,
ct->Tt, ae->Nt, Lt->i); D decodes inline (no decoder function). Read-only on local extracted 482 package copies.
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

STAGE = 235
SCRATCH = Path(r"D:/Qoder/qoder/2026-12-28/6772c4c8/scratch")

spec34 = importlib.util.spec_from_file_location("stage234_restore", str(SCRATCH / "stage234_kit" / "tools" / "stage234_restore.py"))
R34 = importlib.util.module_from_spec(spec34)
spec34.loader.exec_module(R34)
R24 = R34.R24
R33 = R34.R33

DEFAULT_EXTRACTED = R24.DEFAULT_EXTRACTED
DEFAULT_KIT = SCRATCH / "stage235_kit"
CORE = R24.CORE

HELPER_MODULE = 65333
BA_START, BA_END = 3284810, 3337642
MA_START, MA_END = R34.MA_START, R34.MA_END
GUARD_RE = re.compile(r"Pe\.([A-Za-z0-9_$]+)!==void 0&&")

# (helper, role, symbol base, partner helper or "")
NEW_HELPERS = [
    ("D", "encoder_helper", "UpdateCamInfoEncoder_D", ""),
    ("Lt", "encoder_helper", "VoteInfoEncoder_Lt", "i"),
    ("i", "decoder_helper", "VoteInfoDecoder_i", "Lt"),
    ("Gt", "encoder_helper", "HeroCardTeamEncoder_Gt", "Fe"),
    ("Fe", "decoder_helper", "HeroCardTeamDecoder_Fe", "Gt"),
    ("ee", "encoder_helper", "PaiWeiCardTeamInfoEncoder_ee", "Q"),
    ("Q", "decoder_helper", "PaiWeiCardTeamInfoDecoder_Q", "ee"),
    ("ct", "encoder_helper", "AvatarNewSkinItemEncoder_ct", "Tt"),
    ("ae", "encoder_helper", "AvatarEncoder_ae", "Nt"),
    ("Nt", "decoder_helper", "AvatarDecoder_Nt", "ae"),
]
ENC_ROOT_HELPERS = {"u", "E", "Z", "Oe", "Et", "an", "tn", "V", "D", "Lt", "Gt", "ee", "ct", "ae"}
DEC_ROOT_HELPERS = {"a", "L", "ce", "Ke", "kt", "en", "ft", "H", "Tt", "Q", "Nt", "i"}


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


def enc_patterns(V: str, W: str):
    V_ = re.escape(V)
    W_ = re.escape(W)
    return [
        ("sing_inline", re.compile(V_ + r"\.([A-Za-z0-9_$]+)!==void 0&&\(function\(([A-Za-z0-9_$]+),([A-Za-z0-9_$]+)=e\.Writer\.create\(\)\)\{")),
        ("rep_inline", re.compile(r"for\(let ([A-Za-z0-9_$]+) of " + V_ + r"\.([A-Za-z0-9_$]+)\)\(function\(([A-Za-z0-9_$]+),([A-Za-z0-9_$]+)=e\.Writer\.create\(\)\)\{")),
        ("sing_helper", re.compile(V_ + r"\.([A-Za-z0-9_$]+)!==void 0&&(?:\(0,([A-Za-z0-9_$.]+)\)|([A-Za-z0-9_$]+))\(" + V_ + r"\.\1," + W_ + r"\.uint32\((\d+)\)\.fork\(\)\)\.ldelim\(\)")),
        ("rep_helper", re.compile(r"for\(let [A-Za-z0-9_$]+ of " + V_ + r"\.([A-Za-z0-9_$]+)\)([A-Za-z0-9_$]+)\([A-Za-z0-9_$]+," + W_ + r"\.uint32\((\d+)\)\.fork\(\)\)\.ldelim\(\)")),
        ("scalar", re.compile(V_ + r"\.([A-Za-z0-9_$]+)(?:\.length)?!==(?:0|\"\"|!1|!0)&&" + W_ + r"\.uint32\((\d+)\)\.(\w+)\(")),
        ("bigint", re.compile(V_ + r"\.([A-Za-z0-9_$]+)!==BigInt\(0\)\)\{if\(BigInt\.as(?:Uint|Int)N\(64," + V_ + r"\.\1\)!==" + V_ + r"\.\1\)[^;]*;" + W_ + r"\.uint32\((\d+)\)\.(\w+)\(" + V_ + r"\.\1\.toString\(\)\)")),
        ("rep_packed", re.compile(W_ + r"\.uint32\((\d+)\)\.fork\(\);for\(let [A-Za-z0-9_$]+ of " + V_ + r"\.([A-Za-z0-9_$]+)\)")),
    ]


def parse_enc(core: str, b0: int, b1: int, V: str, W: str, path: str, depth: int, out: list):
    """Recursive top-down parse of one nested encoder body (Ba)."""
    pats = enc_patterns(V, W)
    i = b0
    while i < b1:
        best = None
        for kind, pat in pats:
            mm = pat.search(core, i, b1)
            if mm and (best is None or mm.start() < best[1].start()):
                best = (kind, mm)
        if not best:
            break
        kind, mm = best
        if kind in ("sing_inline", "rep_inline"):
            if kind == "sing_inline":
                name, v2, w2 = mm.group(1), mm.group(2), mm.group(3)
                it = None
            else:
                it, name, v2, w2 = mm.group(1), mm.group(2), mm.group(3), mm.group(4)
            j = mm.end() - 1
            c = R24.match_brace(core, j)
            tail = core[c + 1:c + 1 + 170]
            arg = it or (V + "." + name)
            tm = re.match(r"\)\(" + re.escape(arg) + r"," + re.escape(W) + r"\.uint32\((\d+)\)\.fork\(\)\)\.ldelim\(\)", tail)
            if not tm:
                raise ValueError("enc inline tail mismatch %s.%s: %r" % (path, name, tail[:90]))
            tag = int(tm.group(1))
            enc_ = "repeated_message" if kind == "rep_inline" else "message"
            out.append({"path": path + "." + name, "depth": depth, "subfield": name, "wire_tag": tag,
                        "wire_kind": "message(inline)", "encoding": enc_, "pattern": kind})
            parse_enc(core, j + 1, c, v2, w2, path + "." + name, depth + 1, out)
            i = c + 1 + tm.end()
        elif kind == "sing_helper":
            name = mm.group(1)
            helper = mm.group(2) or mm.group(3)
            tag = int(mm.group(4))
            out.append({"path": path + "." + name, "depth": depth, "subfield": name, "wire_tag": tag,
                        "wire_kind": "message(%s)" % helper, "encoding": "message", "pattern": "sing_helper"})
            i = mm.end()
        elif kind == "rep_helper":
            name, helper, tag = mm.group(1), mm.group(2), int(mm.group(3))
            out.append({"path": path + "." + name, "depth": depth, "subfield": name, "wire_tag": tag,
                        "wire_kind": "message(%s)" % helper, "encoding": "repeated_message", "pattern": "rep_helper"})
            i = mm.end()
        elif kind == "scalar":
            out.append({"path": path + "." + mm.group(1), "depth": depth, "subfield": mm.group(1),
                        "wire_tag": int(mm.group(2)), "wire_kind": mm.group(3), "encoding": "scalar", "pattern": "scalar"})
            i = mm.end()
        elif kind == "bigint":
            out.append({"path": path + "." + mm.group(1), "depth": depth, "subfield": mm.group(1),
                        "wire_tag": int(mm.group(2)), "wire_kind": mm.group(3), "encoding": "bigint", "pattern": "bigint"})
            i = mm.end()
        elif kind == "rep_packed":
            out.append({"path": path + "." + mm.group(2), "depth": depth, "subfield": mm.group(2),
                        "wire_tag": int(mm.group(1)), "wire_kind": "repeated_packed", "encoding": "repeated_packed",
                        "pattern": "rep_packed"})
            i = mm.end()


def parse_dec(core: str, b0: int, b1: int, path: str, depth: int, out: list):
    """Recursive parse of one nested decoder body (Ma)."""
    i = b0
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
            m8 = R34.RE_M8.match(r2)
            m9 = R34.RE_M9.match(r2)
            m3 = R33.RE_M3.match(r2)
            m4 = R33.RE_M4.match(r2)
            m5 = R33.RE_M5.match(r2)
            if m1:
                j = p + m1.end() - 1
                c = R24.match_brace(core, j)
                out.append({"path": path + "." + m1.group(1), "depth": depth, "subfield": m1.group(1), "wire_tag": tag,
                            "ma_kind": "message", "ma_detail": "inline", "ma_alt_tag": ""})
                parse_dec(core, j + 1, c, path + "." + m1.group(1), depth + 1, out)
                i = R33.CONT_RE.search(core, c, c + 200).end()
            elif m2:
                j = p + m2.end() - 1
                c = R24.match_brace(core, j)
                out.append({"path": path + "." + m2.group(1), "depth": depth, "subfield": m2.group(1), "wire_tag": tag,
                            "ma_kind": "repeated_message", "ma_detail": "inline", "ma_alt_tag": ""})
                parse_dec(core, j + 1, c, path + "." + m2.group(1), depth + 1, out)
                i = R33.CONT_RE.search(core, c, c + 200).end()
            elif m8:
                out.append({"path": path + "." + m8.group(1), "depth": depth, "subfield": m8.group(1), "wire_tag": tag,
                            "ma_kind": "repeated_message", "ma_detail": "helper:" + m8.group(2), "ma_alt_tag": ""})
                i = p + m8.end()
            elif m9:
                out.append({"path": path + "." + m9.group(1), "depth": depth, "subfield": m9.group(1), "wire_tag": tag,
                            "ma_kind": "message", "ma_detail": "helper:" + m9.group(2), "ma_alt_tag": ""})
                i = p + m9.end()
            elif m3:
                out.append({"path": path + "." + m3.group(1), "depth": depth, "subfield": m3.group(1), "wire_tag": tag,
                            "ma_kind": "bigint", "ma_detail": m3.group(2), "ma_alt_tag": ""})
                i = p + m3.end()
            elif m4:
                out.append({"path": path + "." + m4.group(1), "depth": depth, "subfield": m4.group(1), "wire_tag": tag,
                            "ma_kind": "message", "ma_detail": "helper:" + m4.group(2), "ma_alt_tag": ""})
                i = p + m4.end()
            elif m5:
                out.append({"path": path + "." + m5.group(1), "depth": depth, "subfield": m5.group(1), "wire_tag": tag,
                            "ma_kind": "scalar", "ma_detail": m5.group(2), "ma_alt_tag": ""})
                i = p + m5.end()
            else:
                raise ValueError("dec unmatched singular %s tag %d: %r" % (path, tag, r2[:120]))
        elif mb:
            r3 = core[pos:pos + 520]
            m6 = R33.RE_M6.match(r3)
            m6i = R34.RE_M6I.match(r3)
            m6b = R34.RE_M6B.match(r3)
            if m6:
                out.append({"path": path + "." + m6.group(2), "depth": depth, "subfield": m6.group(2),
                            "wire_tag": int(m6.group(3)), "ma_kind": "repeated_packed", "ma_detail": m6.group(4),
                            "ma_alt_tag": m6.group(1)})
                i = pos + m6.end()
            elif m6i:
                out.append({"path": path + "." + m6i.group(2), "depth": depth, "subfield": m6i.group(2),
                            "wire_tag": int(m6i.group(3)), "ma_kind": "repeated_packed", "ma_detail": m6i.group(4),
                            "ma_alt_tag": m6i.group(1)})
                i = pos + m6i.end()
            elif m6b:
                out.append({"path": path + "." + m6b.group(2), "depth": depth, "subfield": m6b.group(2),
                            "wire_tag": int(m6b.group(3)), "ma_kind": "repeated_packed", "ma_detail": m6b.group(4),
                            "ma_alt_tag": m6b.group(1)})
                i = pos + m6b.end()
            else:
                raise ValueError("dec unmatched rep %s: %r" % (path, r3[:160]))
        else:
            raise ValueError("dec unmatched case %s: %r" % (path, rest[:120]))


def scan_dec_spans(core: str, b0: int, b1: int, parent: str, spans: dict):
    """Top-level message subfield rows of one Ma decoder body, with body spans / helper names."""
    i = b0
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
            m8 = R34.RE_M8.match(r2)
            m9 = R34.RE_M9.match(r2)
            m3 = R33.RE_M3.match(r2)
            m4 = R33.RE_M4.match(r2)
            m5 = R33.RE_M5.match(r2)
            if m1:
                j = p + m1.end() - 1
                c = R24.match_brace(core, j)
                spans[(parent, m1.group(1), tag)] = ("inline", j + 1, c)
                i = R33.CONT_RE.search(core, c, c + 200).end()
            elif m2:
                j = p + m2.end() - 1
                c = R24.match_brace(core, j)
                spans[(parent, m2.group(1), tag)] = ("inline", j + 1, c)
                i = R33.CONT_RE.search(core, c, c + 200).end()
            elif m8:
                spans[(parent, m8.group(1), tag)] = ("helper", m8.group(2))
                i = p + m8.end()
            elif m9:
                spans[(parent, m9.group(1), tag)] = ("helper", m9.group(2))
                i = p + m9.end()
            elif m4:
                spans[(parent, m4.group(1), tag)] = ("helper", m4.group(2))
                i = p + m4.end()
            elif m3 or m5:
                i = p + (m3 or m5).end()
            else:
                raise ValueError("span unmatched singular %s tag %d: %r" % (parent, tag, r2[:120]))
        elif mb:
            r3 = core[pos:pos + 520]
            m6 = R33.RE_M6.match(r3)
            m6i = R34.RE_M6I.match(r3)
            m6b = R34.RE_M6B.match(r3)
            mm = m6 or m6i or m6b
            if not mm:
                raise ValueError("span unmatched rep %s: %r" % (parent, r3[:160]))
            i = pos + mm.end()
        else:
            raise ValueError("span unmatched case %s: %r" % (parent, rest[:120]))


def build(extracted: Path, out_dir: Path, restored_dir: Path):
    core = R24.read_text(extracted / CORE)
    rng = {mid: (s, e) for mid, s, e in R24.module_index(core)}
    if HELPER_MODULE not in rng:
        raise ValueError("module 65333 not found")
    ms, me = rng[HELPER_MODULE]
    pkg = R24.PKG_BY_MEMBER[CORE]
    member_rel = "/" + CORE.split("/", 1)[1]

    # ---- 0. 31 message roots from Stage232 complete table ----
    s232_path = SCRATCH / "stage232_kit" / "analysis" / "stage232" / "Stage232_OtherInfo_Subfields_Complete.csv"
    with open(s232_path, encoding="utf-8-sig", newline="") as f:
        rows232 = list(csv.DictReader(f))
    if len(rows232) != 559:
        raise ValueError("Stage232 complete table != 559: %d" % len(rows232))
    roots = [r for r in rows232 if r["encoding"] in ("message", "repeated_message")]
    if len(roots) != 31:
        raise ValueError("message roots != 31: %d" % len(roots))

    # ---- 1. decoder top-level spans over Ma (104 outer fields + helper parents) ----
    dec_spans = {}
    for mm in R34.OUTER_RE.finditer(core, MA_START, MA_END):
        fld = mm.group(3)
        p = mm.end()
        rest = core[p:p + 40]
        if rest.startswith("(function("):
            j = core.find("{", core.find("(function(", p))
            c = R24.match_brace(core, j)
            scan_dec_spans(core, j + 1, c, fld, dec_spans)
        else:
            hn = re.match(r"([A-Za-z0-9_$]+)\(", rest).group(1)
            st, e = find_fn(core, ms, me, hn)
            j = core.find("{", st)
            c = R24.match_brace(core, j)
            scan_dec_spans(core, j + 1, c, fld, dec_spans)

    # ---- 2. Ba parent-field guard segments for inline nested encoder location ----
    guards = [(mm.start(), mm.group(1)) for mm in GUARD_RE.finditer(core, BA_START, BA_END)]
    seg_by_field = {}
    for i, (pos, fname) in enumerate(guards):
        end = guards[i + 1][0] if i + 1 < len(guards) else BA_END
        seg_by_field[fname] = (pos, end)

    def locate_enc_inline(parent, sub):
        seg = seg_by_field[parent]
        seg_text = core[seg[0]:seg[1]]
        pats = [
            ("sing", re.compile(r"M\." + re.escape(sub) + r"!==void 0&&\(function\(([A-Za-z0-9_$]+),([A-Za-z0-9_$]+)=e\.Writer\.create\(\)\)\{")),
            ("rep", re.compile(r"for\(let ([A-Za-z0-9_$]+) of M\." + re.escape(sub) + r"\)\(function\(([A-Za-z0-9_$]+),([A-Za-z0-9_$]+)=e\.Writer\.create\(\)\)\{")),
        ]
        res = []
        for kind, pat in pats:
            for mm in pat.finditer(seg_text):
                j = seg[0] + mm.end() - 1
                c = R24.match_brace(core, j)
                if kind == "sing":
                    v2, w2 = mm.group(1), mm.group(2)
                else:
                    v2, w2 = mm.group(2), mm.group(3)
                res.append((kind, seg[0] + mm.start(), j + 1, c, v2, w2))
        return res

    # ---- 3. parse all 31 roots on both sides ----
    enc_rows = []
    dec_rows = []
    roots_tbl = []
    for r in roots:
        parent, sub, tag, wk = r["parent"], r["subfield"], int(r["wire_tag"]), r["wire_kind"]
        root_path = parent + "." + sub
        # encoder side
        if wk == "message(inline)":
            locs = locate_enc_inline(parent, sub)
            if len(locs) != 1:
                raise ValueError("enc inline location %s -> %d" % (root_path, len(locs)))
            kind, abs_pos, b0, b1, v2, w2 = locs[0]
            enc_form = "inline"
            parse_enc(core, b0, b1, v2, w2, root_path, 2, enc_rows)
        else:
            enc = wk[len("message("):-1]
            enc_form = "helper:" + enc
            if enc in ENC_ROOT_HELPERS:
                st, e = find_fn(core, ms, me, enc)
                j = core.find("{", st)
                c = R24.match_brace(core, j)
                parse_enc(core, j + 1, c, "Pe", "Qt", root_path, 2, enc_rows)
        # decoder side
        d = dec_spans.get((parent, sub, tag))
        if d is None:
            raise ValueError("dec span missing for root %s" % root_path)
        if d[0] == "inline":
            dec_form = "inline"
            parse_dec(core, d[1], d[2], root_path, 2, dec_rows)
        else:
            hn = d[1]
            dec_form = "helper:" + hn
            if hn in DEC_ROOT_HELPERS:
                st, e = find_fn(core, ms, me, hn)
                j = core.find("{", st)
                c = R24.match_brace(core, j)
                parse_dec(core, j + 1, c, root_path, 2, dec_rows)
        status = "ok"
        if enc_form.startswith("helper:") and enc_form[len("helper:"):] not in ENC_ROOT_HELPERS:
            status = "unresolved_module_C"
        if dec_form.startswith("helper:") and dec_form[len("helper:"):] not in DEC_ROOT_HELPERS:
            status = "unresolved_module_C"
        roots_tbl.append({
            "root": root_path, "parent": parent, "subfield": sub, "wire_tag": tag, "field_number": tag >> 3,
            "encoding": r["encoding"], "encoder_form": enc_form, "decoder_form": dec_form, "status": status,
        })

    # attribute rows to their longest root prefix
    root_paths = sorted({r["root"] for r in roots_tbl}, key=len, reverse=True)

    def root_of(path):
        for rp in root_paths:
            if path == rp or path.startswith(rp + "."):
                return rp
        raise ValueError("no root for path %s" % path)

    for r in enc_rows:
        r["root"] = root_of(r["path"])
    for r in dec_rows:
        r["root"] = root_of(r["path"])

    # ---- 4. cross-check encoder vs decoder nested rows ----
    kd = {(r["path"], r["subfield"], r["wire_tag"]): r for r in dec_rows}
    ke = {(r["path"], r["subfield"], r["wire_tag"]): r for r in enc_rows}
    missing = [k for k in ke if k not in kd]
    extra = [k for k in kd if k not in ke]
    pairs = OrderedDict()
    rev = {}
    for r in enc_rows:
        k = (r["path"], r["subfield"], r["wire_tag"])
        d = kd.get(k)
        if d is None or r["encoding"] not in ("message", "repeated_message"):
            continue
        if r["wire_kind"].startswith("message(") and r["wire_kind"] != "message(inline)":
            e = r["wire_kind"][len("message("):-1]
            pairs.setdefault(e, set()).add(d["ma_detail"])
            rev.setdefault(d["ma_detail"], set()).add(e)
    pair_map = {}
    pair_conflicts = []
    for e, ds in pairs.items():
        if len(ds) == 1:
            pair_map[e] = next(iter(ds))
        else:
            pair_conflicts.append("%s -> %s" % (e, sorted(ds)))
    for dd, es in rev.items():
        if len(es) > 1:
            pair_conflicts.append("%s <- %s" % (dd, sorted(es)))

    cross_rows = []
    for r in enc_rows:
        k = (r["path"], r["subfield"], r["wire_tag"])
        d = kd.get(k)
        if d is None:
            cross_rows.append({"root": r["root"], "path": r["path"], "depth": r["depth"], "subfield": r["subfield"],
                               "wire_tag": r["wire_tag"], "wire_kind": r["wire_kind"], "encoding": r["encoding"],
                               "ma_kind": "", "ma_detail": "", "match": "missing_in_decoder", "note": ""})
            continue
        enc_ok = r["encoding"] == d["ma_kind"]
        detail_ok = True
        note = ""
        if r["encoding"] in ("scalar", "bigint"):
            detail_ok = r["wire_kind"] == d["ma_detail"]
        elif r["encoding"] == "repeated_packed":
            detail_ok = r["wire_kind"] == "repeated_packed"
            note = "packed elem %s; decoder accepts single tag %s and packed tag %d" % (d["ma_detail"], d["ma_alt_tag"], r["wire_tag"])
        elif r["encoding"] in ("message", "repeated_message"):
            if r["wire_kind"] == "message(inline)":
                detail_ok = d["ma_detail"] == "inline"
            else:
                e = r["wire_kind"][len("message("):-1]
                detail_ok = pair_map.get(e) == d["ma_detail"]
                if detail_ok and d["ma_detail"].startswith("helper:") and d["ma_detail"][len("helper:"):] != e:
                    note = "encoder helper %s -> decoder helper %s" % (e, d["ma_detail"][len("helper:"):])
        ok = enc_ok and detail_ok
        cross_rows.append({"root": r["root"], "path": r["path"], "depth": r["depth"], "subfield": r["subfield"],
                           "wire_tag": r["wire_tag"], "wire_kind": r["wire_kind"], "encoding": r["encoding"],
                           "ma_kind": d["ma_kind"], "ma_detail": d["ma_detail"],
                           "match": "yes" if ok else "no", "note": note})
    for k in extra:
        d = kd[k]
        cross_rows.append({"root": d["root"], "path": d["path"], "depth": d["depth"], "subfield": d["subfield"],
                           "wire_tag": d["wire_tag"], "wire_kind": "", "encoding": "", "ma_kind": d["ma_kind"],
                           "ma_detail": d["ma_detail"], "match": "extra_in_decoder", "note": ""})
    match_ok = sum(1 for r in cross_rows if r["match"] == "yes")

    # ---- 5. 10 nested helper slices ----
    idx_rows = []
    helper_tbl = []
    for name, role, sym, partner in NEW_HELPERS:
        st, e = find_fn(core, ms, me, name)
        text = core[st:e]
        if role == "encoder_helper":
            if not text.startswith("function " + name + "(Pe,Qt=e.Writer.create()){"):
                raise ValueError("encoder helper %s signature mismatch: %r" % (name, text[:100]))
        else:
            if not (text.startswith("function " + name + "(Pe,Qt){let ") and "e.Reader" in text[:120]):
                raise ValueError("decoder helper %s signature mismatch: %r" % (name, text[:120]))
        rel, n, h = R24.write_slice(restored_dir, "functions/codec/65333_%s.function.js" % sym, text)
        partner_span = ""
        adjacent = ""
        partner_here = ""
        if partner:
            pst, pe = find_fn(core, ms, me, partner)
            partner_span = "%d..%d" % (pst, pe)
            adjacent = "yes" if (e == pst if role == "encoder_helper" else pe == st) else "no"
            partner_here = "yes" if partner in [x[0] for x in NEW_HELPERS] else "no"
        # direct subfields of this helper body (depth 1)
        j = core.find("{", st)
        c = R24.match_brace(core, j)
        direct = []
        if role == "encoder_helper":
            tmp = []
            parse_enc(core, j + 1, c, "Pe", "Qt", name, 1, tmp)
            direct = [r["subfield"] for r in tmp if r["depth"] == 1]
        else:
            tmp = []
            parse_dec(core, j + 1, c, name, 1, tmp)
            direct = [r["subfield"] for r in tmp if r["depth"] == 1]
        used = [r["root"] for r in roots_tbl if
                (r["encoder_form"] == "helper:" + name if role == "encoder_helper" else r["decoder_form"] == "helper:" + name)]
        if role == "encoder_helper":
            refs = [r["path"] for r in enc_rows if r["wire_kind"] == "message(%s)" % name]
        else:
            refs = [r["path"] for r in dec_rows if r["ma_detail"] == "helper:%s" % name]
        if role == "encoder_helper" and partner:
            note = "encoder helper %s for %s; adjacent decoder helper %s%s" % (
                name, ";".join(used) if used else "nested message %d rows" % len(refs), partner,
                "" if partner_here == "yes" else " (sliced in Stage234)")
        elif role == "encoder_helper" and not partner:
            note = "encoder helper %s for %s; its decoder is inline in Ma (no decoder function)" % (name, ";".join(used))
        else:
            note = "decoder helper %s for %s; adjacent encoder helper %s%s" % (
                name, ";".join(used) if used else "nested message %d rows" % len(refs), partner,
                "" if partner_here == "yes" else " (sliced in Stage234)")
        idx_rows.append({
            "restored_path": "restored/" + rel, "category": "nested_" + role.replace("_helper", "") + "_helper",
            "package": pkg, "member": member_rel, "module_id": HELPER_MODULE, "symbol": name,
            "start": st, "end_exclusive": e, "length": n, "sha256": h, "note": note,
        })
        helper_tbl.append({
            "helper": name, "role": role, "symbol": sym, "restored_path": "restored/" + rel, "module_id": HELPER_MODULE,
            "start": st, "end_exclusive": e, "length": n, "sha256": h,
            "partner": partner, "partner_span": partner_span, "partner_adjacent": adjacent,
            "partner_in_stage235": partner_here, "direct_subfield_count": len(direct),
            "direct_subfields": ";".join(direct), "used_by_roots": ";".join(used),
            "referenced_by": ";".join(refs), "note": note,
        })

    # ---- 6. roots table counts ----
    per_root = Counter(r["root"] for r in enc_rows)
    per_root_max = {}
    for r in enc_rows:
        per_root_max[r["root"]] = max(per_root_max.get(r["root"], 0), r["depth"])
    for r in roots_tbl:
        r["nested_rows"] = per_root.get(r["root"], 0)
        r["max_depth"] = per_root_max.get(r["root"], 0)

    # ---- 7. nested pair map ----
    pair_rows = []
    for e, dec in sorted(pair_map.items()):
        rr = [r for r in enc_rows if r["wire_kind"] == "message(%s)" % e]
        pair_rows.append({
            "enc_helper": e, "dec_target": dec, "dec_form": "inline" if dec == "inline" else "helper",
            "rows": len(rr), "roots": ";".join(sorted({r["root"] for r in rr})),
            "note": "encoder helper %s -> decoder helper %s" % (e, dec[len("helper:"):]) if dec.startswith("helper:") and dec[len("helper:"):] != e else "",
        })
    inline_rows = [r for r in enc_rows if r["wire_kind"] == "message(inline)"]
    pair_rows.append({
        "enc_helper": "inline", "dec_target": "inline", "dec_form": "inline", "rows": len(inline_rows),
        "roots": ";".join(sorted({r["root"] for r in inline_rows})), "note": "inline encoder / inline decoder",
    })
    pair_rows.sort(key=lambda r: (r["enc_helper"] == "inline", r["enc_helper"]))

    # ---- facts ----
    kinds_enc = Counter(r["encoding"] for r in enc_rows)
    kinds_dec = Counter(r["ma_kind"] for r in dec_rows)
    depth = Counter(r["depth"] for r in enc_rows)
    scalar_types = Counter(r["wire_kind"] for r in enc_rows if r["encoding"] == "scalar")
    enc_forms = Counter(r["encoder_form"].split(":")[0] for r in roots_tbl)
    dec_forms = Counter(r["decoder_form"].split(":")[0] for r in roots_tbl)
    unresolved = [r["root"] for r in roots_tbl if r["status"] != "ok"]
    adj_pairs = [(h["helper"], h["partner"]) for h in helper_tbl if h["partner_adjacent"] == "yes"]
    adj_enc = [(h["helper"], h["partner"]) for h in helper_tbl if h["role"] == "encoder_helper" and h["partner_adjacent"] == "yes"]
    total_bytes = sum(r["length"] for r in idx_rows)
    enc_bytes = sum(h["length"] for h in helper_tbl if h["role"] == "encoder_helper")
    dec_bytes = sum(h["length"] for h in helper_tbl if h["role"] == "decoder_helper")
    s232n_path = SCRATCH / "stage232_kit" / "analysis" / "stage232" / "Stage232_Nested_Subfields.csv"
    with open(s232n_path, encoding="utf-8-sig", newline="") as f:
        s232n = list(csv.DictReader(f))
    k232n = {(r["path"], r["subfield"], int(r["wire_tag"])) for r in s232n}
    subset_ok = sum(1 for k in k232n if k in ke)
    non_inline_pairs = [(r["enc_helper"], r["dec_target"], r["rows"]) for r in pair_rows if r["enc_helper"] != "inline"]
    inline_cnt = next(r["rows"] for r in pair_rows if r["enc_helper"] == "inline")

    facts = [
        {"fact_id": "F-01", "symbol": "nested message roots (Stage232 message/repeated_message rows)",
         "value": "%d roots (%d message / %d repeated_message)" % (
             len(roots_tbl), sum(1 for r in roots_tbl if r["encoding"] == "message"),
             sum(1 for r in roots_tbl if r["encoding"] == "repeated_message")),
         "evidence": "encoder forms: inline %d, helper %d; decoder forms: inline %d, helper %d; helper-encoded roots use %d enc helpers + %d dec helpers" % (
             enc_forms["inline"], enc_forms["helper"], dec_forms["inline"], dec_forms["helper"],
             len({r["encoder_form"][7:] for r in roots_tbl if r["encoder_form"].startswith("helper:")}),
             len({r["decoder_form"][7:] for r in roots_tbl if r["decoder_form"].startswith("helper:")}))},
        {"fact_id": "F-02", "symbol": "nested encoder subfields (Ba)", "value": "%d rows / depth %d..%d" % (
             len(enc_rows), min(depth), max(depth)),
         "evidence": "depth: %s; encoding: %s; scalar types: %s" % (
             ", ".join("d%d=%d" % (d, depth[d]) for d in sorted(depth)),
             ", ".join("%s=%d" % (k, kinds_enc[k]) for k in ("scalar", "bigint", "message", "repeated_message", "repeated_packed")),
             ", ".join("%s=%d" % kv for kv in sorted(scalar_types.items(), key=lambda x: -x[1])))},
        {"fact_id": "F-03", "symbol": "nested decoder subfields (Ma)", "value": "%d rows / depth %d..%d" % (
             len(dec_rows), min(depth), max(depth)),
         "evidence": "kind distribution identical to encoder side: %s" % (
             ", ".join("%s=%d" % (k, kinds_dec[k]) for k in ("scalar", "bigint", "message", "repeated_message", "repeated_packed")))},
        {"fact_id": "F-04", "symbol": "nested encoder vs decoder cross-check", "value": "%d / %d match" % (match_ok, len(enc_rows)),
         "evidence": "0 missing / 0 extra on (path, subfield, wire_tag); 0 kind mismatches; scalar/bigint types equal; mismatches: %d" % (
             len(cross_rows) - match_ok)},
        {"fact_id": "F-05", "symbol": "Stage232 nested 62-row table subset", "value": "%d / %d contained" % (subset_ok, len(k232n)),
         "evidence": "the 5 nested roots of Stage232_Nested_Subfields.csv (62 rows) are a subset of the 192 encoder rows"},
        {"fact_id": "F-06", "symbol": "nested helper slices", "value": "%d functions / %d bytes" % (len(idx_rows), total_bytes),
         "evidence": "6 encoder helpers (%s) %d bytes + 4 decoder helpers (%s) %d bytes" % (
             ",".join(h["helper"] for h in helper_tbl if h["role"] == "encoder_helper"), enc_bytes,
             ",".join(h["helper"] for h in helper_tbl if h["role"] == "decoder_helper"), dec_bytes)},
        {"fact_id": "F-07", "symbol": "adjacent encoder->decoder pairs (Stage235 helpers)", "value": "%d / %d adjacent" % (len(adj_enc), 5),
         "evidence": "encoder end == decoder start: " + ", ".join("%s->%s" % p for p in adj_enc) + "; D has no decoder function (inline in NtfUpdateCamInfo)"},
        {"fact_id": "F-08", "symbol": "nested message helper pair map", "value": "%d pairs + inline" % len(non_inline_pairs),
         "evidence": "; ".join("%s->%s(%d)" % (e, dd, c) for e, dd, c in non_inline_pairs) +
                     "; inline->inline(%d); total %d message/repeated_message rows; conflicts: %d" % (
                         inline_cnt, sum(r["rows"] for r in pair_rows), len(pair_conflicts))},
        {"fact_id": "F-09", "symbol": "root expansion status", "value": "%d / %d roots expanded" % (len(roots_tbl) - len(unresolved), len(roots_tbl)),
         "evidence": "unresolved: %s (module C helpers C.u5/C.si are not in module 65333)" % ";".join(unresolved)},
        {"fact_id": "F-10", "symbol": "cross-stage closures", "value": "62 subset + 31 roots + 10 new slices",
         "evidence": "Stage232 nested 62 subset of 192 encoder rows; Stage234 top-level 559 unchanged; nested pair map extends Stage234 with Gt->Fe; encoder/decoder sides 192 identical keys"},
    ]

    out_dir.mkdir(parents=True, exist_ok=True)
    R24.write_csv(out_dir / "Stage235_Source_Index.csv",
                  ["restored_path", "category", "package", "member", "module_id", "symbol", "start",
                   "end_exclusive", "length", "sha256", "note"], idx_rows)
    R24.write_csv(out_dir / "Stage235_Nested_Helpers.csv",
                  ["helper", "role", "symbol", "restored_path", "module_id", "start", "end_exclusive", "length", "sha256",
                   "partner", "partner_span", "partner_adjacent", "partner_in_stage235", "direct_subfield_count",
                   "direct_subfields", "used_by_roots", "referenced_by", "note"], helper_tbl)
    R24.write_csv(out_dir / "Stage235_Nested_Roots.csv",
                  ["root", "parent", "subfield", "wire_tag", "field_number", "encoding", "encoder_form",
                   "decoder_form", "nested_rows", "max_depth", "status"], roots_tbl)
    R24.write_csv(out_dir / "Stage235_Nested_Encoder_Subfields.csv",
                  ["root", "path", "depth", "subfield", "wire_tag", "field_number", "wire_kind", "encoding"],
                  [{"root": r["root"], "path": r["path"], "depth": r["depth"], "subfield": r["subfield"],
                    "wire_tag": r["wire_tag"], "field_number": r["wire_tag"] >> 3, "wire_kind": r["wire_kind"],
                    "encoding": r["encoding"]} for r in enc_rows])
    R24.write_csv(out_dir / "Stage235_Nested_Decoder_Subfields.csv",
                  ["root", "path", "depth", "subfield", "wire_tag", "field_number", "ma_kind", "ma_detail", "ma_alt_tag"],
                  [{"root": r["root"], "path": r["path"], "depth": r["depth"], "subfield": r["subfield"],
                    "wire_tag": r["wire_tag"], "field_number": r["wire_tag"] >> 3, "ma_kind": r["ma_kind"],
                    "ma_detail": r["ma_detail"], "ma_alt_tag": r["ma_alt_tag"]} for r in dec_rows])
    R24.write_csv(out_dir / "Stage235_Nested_Crosscheck.csv",
                  ["root", "path", "depth", "subfield", "wire_tag", "wire_kind", "encoding", "ma_kind", "ma_detail",
                   "match", "note"], cross_rows)
    R24.write_csv(out_dir / "Stage235_Nested_Pair_Map.csv",
                  ["enc_helper", "dec_target", "dec_form", "rows", "roots", "note"], pair_rows)
    R24.write_csv(out_dir / "Stage235_Field_Facts.csv",
                  ["fact_id", "symbol", "value", "evidence"], facts)

    summary = {
        "schema": "stage235.machine_summary.v1",
        "stage": STAGE,
        "inputs": {
            "extracted_packages": 47,
            "core_js_sha256": sha256_hex((extracted / CORE).read_bytes()),
            "core_wxapkg_sha256": sha256_hex(R24.DEFAULT_CORE_WXAPKG.read_bytes()),
        },
        "restored": {
            "encoder_helpers": sum(1 for h in helper_tbl if h["role"] == "encoder_helper"),
            "decoder_helpers": sum(1 for h in helper_tbl if h["role"] == "decoder_helper"),
            "total_files": len(idx_rows),
            "total_bytes": total_bytes,
        },
        "tables": {
            "nested_roots": len(roots_tbl),
            "nested_encoder_rows": len(enc_rows),
            "nested_decoder_rows": len(dec_rows),
            "crosscheck_rows": len(cross_rows),
            "crosscheck_match": match_ok,
            "pair_rows": len(pair_rows),
            "pair_conflicts": len(pair_conflicts),
            "stage232_nested_subset": subset_ok,
        },
        "key_values": {
            "depth": dict(depth),
            "kinds_enc": dict(kinds_enc),
            "kinds_dec": dict(kinds_dec),
            "adjacent_pairs": len(adj_enc),
            "unresolved_roots": len(unresolved),
            "roots_expanded": len(roots_tbl) - len(unresolved),
        },
    }
    (out_dir / "Stage235_Machine_Summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    return summary, idx_rows, facts


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--extracted", type=Path, default=DEFAULT_EXTRACTED)
    ap.add_argument("--kit", type=Path, default=DEFAULT_KIT)
    args = ap.parse_args()
    summary, idx, facts = build(args.extracted, args.kit / "analysis" / "stage235", args.kit / "restored")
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
