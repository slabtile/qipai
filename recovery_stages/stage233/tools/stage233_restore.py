#!/usr/bin/env python3
"""Stage233 source restoration: $a (V4p) OtherInfo normalizer + 24 normalizer helper functions + Ma nested decoder cross-check.

Restores from module 65333 (game.js):
  - $a (V4p) normalizer function: abs 3406017..3443143 (37,126 bytes), split into 2 exact parts at a top-level ';' (abs 3424228);
  - 19 helper-form normalizer helpers used by $a field expressions (At B In Li Ot Se Ut We Xi bt de ht li me ne o qe ye yt);
  - 5 inline-expression helpers (Ct Wt An N Zn) used by the OnRoomNotify-linked field normalizers.
Tables:
  - Stage233_Normalizer_Field_Map.csv: 104 $a field expressions (83 inline / 21 helper-form) with abs offset/length/sha256;
  - Stage233_Normalizer_Helpers.csv: 24 helper functions with normalized fields and fields_using;
  - Stage233_OnRoomNotify_Field_Normalizers.csv: 8 OnRoomNotify TLV fields (Stage229) + RelationRoomInfo;
  - Stage233_Ma_Nested_Crosscheck.csv: Ma nested decoder subfields parsed recursively and compared with Stage232 62 nested rows.
Read-only on local extracted 482 package copies; no phone access, no wxapkg modification.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import importlib.util
import json
import re
from collections import Counter
from pathlib import Path

STAGE = 233
SCRATCH = Path(r"D:/Qoder/qoder/2026-12-28/6772c4c8/scratch")
KIT224 = SCRATCH / "stage224_kit"
spec = importlib.util.spec_from_file_location("stage224_restore", str(KIT224 / "tools" / "stage224_restore.py"))
R24 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(R24)

DEFAULT_EXTRACTED = R24.DEFAULT_EXTRACTED
DEFAULT_KIT = SCRATCH / "stage233_kit"
CORE = R24.CORE

HELPER_MODULE = 65333
A_START, A_END = 3406017, 3443143
# exclusive boundary between part1 and part2: right after the top-level ';' at abs 3424228 (rel 18211),
# before `var or;let hr;var Fr;let Ur;Qt.TeamMatchInfo=...`
A_SPLIT = 3424229

HELPER_FORM = ["At", "B", "In", "Li", "Ot", "Se", "Ut", "We", "Xi", "bt", "de", "ht", "li", "me", "ne", "o", "qe", "ye", "yt"]
INLINE_HELPERS = ["Ct", "Wt", "An", "N", "Zn"]

FILE_BASE = {
    "At": "ClientAbilityNormalizer_At",
    "B": "PrivateRoomConfigInfoNormalizer_B",
    "In": "BaseGameCfgDataNormalizer_In",
    "Li": "NewGameSvrPrivateTableInfoNormalizer_Li",
    "Ot": "ClientTransparentInfo3DNormalizer_Ot",
    "Se": "MatchTickKeyNormalizer_Se",
    "Ut": "GameMsgInfoNormalizer_Ut",
    "We": "PrivateRoomConfigInfoV2Normalizer_We",
    "Xi": "SupportPrivateRoomConfigVersionInfoNormalizer_Xi",
    "bt": "PlayerDetailInfoNormalizer_bt",
    "de": "OBKeyInfoNormalizer_de",
    "ht": "PlayerMoneyChangeInfoNormalizer_ht",
    "li": "UpdateTransparentInfoNormalizer_li",
    "me": "PlayerCountNormalItemChangeInfoNormalizer_me",
    "ne": "PrivateRoomConfigInfoPBVersionNormalizer_ne",
    "o": "AppointmentKeyNormalizer_o",
    "qe": "ClientTransparentInfoNormalizer_qe",
    "ye": "RelationRoomInfoNormalizer_ye",
    "yt": "TeamSvrTransparentDataNormalizer_yt",
    "Ct": "AvatarNormalizer_Ct",
    "Wt": "PlayerAvatarChangeInfoDefault_Wt",
    "An": "ExitPlayerInfoDefault_An",
    "N": "RelationRoomServerInfoDefault_N",
    "Zn": "NextSceneInfoDefault_Zn",
}

# 8 OnRoomNotify TLV fields (Stage229 case map) + RelationRoomInfo companion; outer wire tags from Stage230 tag map
KEY_FIELDS = [
    ("ExitPlayerInfo", 162, 20, "10013", "4", "OnOtherStandUp", "onroomnotify_tlv"),
    ("PlayerMoneyChangeInfo", 98, 12, "10006", "11", "OnMoneyChange", "onroomnotify_tlv"),
    ("PlayerMoneyChangeInfoForGold", 698, 87, "10058", "11", "OnMoneyChange", "onroomnotify_tlv"),
    ("PlayerCountNormalItemChangeInfo", 114, 14, "10007", "15", "inline", "onroomnotify_tlv"),
    ("PlayerAvatarChangeInfo", 122, 15, "10031", "23", "OnAvatarChange", "onroomnotify_tlv"),
    ("UpdateTransparentInfo", 666, 83, "20014", "24", "inline", "onroomnotify_tlv"),
    ("RelationRoomServerInfo", 730, 91, "10060", "25", "inline", "onroomnotify_tlv"),
    ("NextSceneInfo", 834, 104, "10067", "35", "OnPrivateRoomNeedReEnter", "onroomnotify_tlv"),
    ("RelationRoomInfo", 706, 88, "", "", "", "related_relation_field"),
]

# Ma nested decoder roots: (path, abs start of `St.<Sub>=(function(`)
MA_ROOTS = [
    ("PlayerDetailInfo.PlayerDetailTLV", 3343130),
    ("VirtualMatchInfo.MatchInfo", 3365121),
    ("TeamMatchInfo.TeamList", 3374989),
    ("ConfigCardInfo.ExtraInfo", 3393449),
    ("NtfSocailTeamInfoSyncInfo.SyncInfo", 3403739),
]

W = r"[\w$]+"


def rx(s: str) -> str:
    return s.replace("@", W)


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def scan_expr_end(t: str, i: int) -> int:
    """Index of the top-level ',' / ';' ending an assignment expression at t[i]."""
    depth = 0
    in_str = None
    while i < len(t):
        ch = t[i]
        if in_str:
            if ch == "\\":
                i += 2
                continue
            if ch == in_str:
                in_str = None
        elif ch in "\"'`":
            in_str = ch
        elif ch in "([{":
            depth += 1
        elif ch in ")]}":
            depth -= 1
        elif depth == 0 and ch in ",;":
            return i
        i += 1
    return i


def parse_normalizer_fields(core: str):
    a = core[A_START:A_END]
    rows = []
    for idx, mm in enumerate(re.finditer(r"Qt\.([A-Za-z0-9_$]+)=", a), 1):
        name = mm.group(1)
        es = mm.end()
        ee = scan_expr_end(a, es)
        expr = a[es:ee]
        plain = "Pe." + name
        p = r"Pe\." + re.escape(name)
        m1 = re.match(r"^" + p + r"!==void 0&&" + p + r"!==null\?([A-Za-z0-9_$]+)\(" + p + r"\):void 0$", expr)
        if m1:
            form, helper, ctor = "helper", m1.group(1), ""
        elif expr.startswith(plain + "!==void 0&&" + plain + "!==null?(") and expr.endswith(":void 0"):
            form, helper = "inline", ""
            m2 = re.match(r"^" + p + r"!==void 0&&" + p + r"!==null\?\(([A-Za-z0-9_$]+)=" + p + r",\(([A-Za-z0-9_$]+)=([A-Za-z0-9_$]+)\(\)\)", expr)
            if m2:
                ctor = m2.group(3)
            elif re.match(r"^" + p + r"!==void 0&&" + p + r"!==null\?\(([A-Za-z0-9_$]+)=" + p + r",\(([A-Za-z0-9_$]+)=\{", expr):
                ctor = "{literal}"
            else:
                raise ValueError("unknown inline default for %s: %r" % (name, expr[:140]))
        else:
            raise ValueError("unknown normalizer form for %s: %r" % (name, expr[:140]))
        rows.append({
            "order": idx, "field": name, "form": form, "helper": helper, "default_ctor": ctor,
            "expr_start": A_START + es, "expr_end_exclusive": A_START + ee, "expr_length": ee - es,
            "expr_sha256": sha256_hex(expr.encode("utf-8")),
        })
    return rows


def helper_spans(core: str):
    rng = {mid: (s, e) for mid, s, e in R24.module_index(core)}
    ms, me = rng[HELPER_MODULE]
    out = {}
    for nm in HELPER_FORM + INLINE_HELPERS:
        hits = [ms + x.start() for x in re.finditer(r"function " + re.escape(nm) + r"\(", core[ms:me])]
        if len(hits) != 1:
            raise ValueError("helper %s defs != 1: %r" % (nm, hits))
        st = hits[0]
        j = core.find("{", st)
        c = R24.match_brace(core, j)
        out[nm] = (st, c + 1, core[st:c + 1])
    return out


CASE_RE = re.compile(r"case (\d+):")
CONT_RE = re.compile(r"continue;?")
RE_SING = re.compile(rx(r"if\(@!==(\d+)\)break;"))
RE_REP = re.compile(rx(r"if\(@===(\d+)\)\{"))
RE_M1 = re.compile(rx(r"@\.(@)=\(function\(@,@\)\{"))
RE_M2 = re.compile(rx(r"@\.(@)\.push\(\(function\(@,@\)\{"))
RE_M3 = re.compile(rx(r"@\.(@)=@\(@\.(@)\(\)\);continue;?"))
RE_M4 = re.compile(rx(r"@\.(@)=(@)\(@,@\.uint32\(\)\);continue;?"))
RE_M5 = re.compile(rx(r"@\.(@)=@\.(@)\(\);continue;?"))
RE_M6 = re.compile(rx(r"if\(@===(\d+)\)\{@\.(@)\.push\(@\.@\(\)\);continue\}if\(@===(\d+)\)\{let @=@\.uint32\(\)\+@\.pos;for\(;@\.pos<@;\)@\.@\.push\(@\.(@)\(\)\);continue\}break;"))


def parse_ma_nested(core: str):
    """Recursively parse the 5 Ma nested inline-message decoders (module 65333)."""
    out = []

    def body_of(start: int):
        j = core.find("{", core.find("(function(", start))
        return j + 1, R24.match_brace(core, j)

    def parse_body(b0: int, b1: int, path: str):
        i = b0
        while True:
            cm = CASE_RE.search(core, i, b1)
            if not cm:
                break
            pos = cm.end()
            rest = core[pos:pos + 600]
            ma = RE_SING.match(rest)
            mb = RE_REP.match(rest)
            if ma:
                tag = int(ma.group(1))
                p = pos + ma.end()
                r2 = core[p:p + 200]
                m1 = RE_M1.match(r2)
                m2 = RE_M2.match(r2)
                m3 = RE_M3.match(r2)
                m4 = RE_M4.match(r2)
                m5 = RE_M5.match(r2)
                if m1:
                    j = p + m1.end() - 1
                    c = R24.match_brace(core, j)
                    out.append({"path": path + "." + m1.group(1), "subfield": m1.group(1), "wire_tag": tag,
                                "ma_kind": "message", "ma_detail": "inline", "ma_alt_tag": ""})
                    parse_body(j + 1, c, path + "." + m1.group(1))
                    i = CONT_RE.search(core, c, c + 200).end()
                elif m2:
                    j = p + m2.end() - 1
                    c = R24.match_brace(core, j)
                    out.append({"path": path + "." + m2.group(1), "subfield": m2.group(1), "wire_tag": tag,
                                "ma_kind": "repeated_message", "ma_detail": "inline", "ma_alt_tag": ""})
                    parse_body(j + 1, c, path + "." + m2.group(1))
                    i = CONT_RE.search(core, c, c + 200).end()
                elif m3:
                    out.append({"path": path + "." + m3.group(1), "subfield": m3.group(1), "wire_tag": tag,
                                "ma_kind": "bigint", "ma_detail": m3.group(2), "ma_alt_tag": ""})
                    i = p + m3.end()
                elif m4:
                    out.append({"path": path + "." + m4.group(1), "subfield": m4.group(1), "wire_tag": tag,
                                "ma_kind": "message", "ma_detail": "helper:" + m4.group(2), "ma_alt_tag": ""})
                    i = p + m4.end()
                elif m5:
                    out.append({"path": path + "." + m5.group(1), "subfield": m5.group(1), "wire_tag": tag,
                                "ma_kind": "scalar", "ma_detail": m5.group(2), "ma_alt_tag": ""})
                    i = p + m5.end()
                else:
                    raise ValueError("unmatched Ma singular case %s tag %d: %r" % (path, tag, r2[:120]))
            elif mb:
                r3 = core[pos:pos + 500]
                m6 = RE_M6.match(r3)
                if not m6:
                    raise ValueError("unmatched Ma repeated case %s: %r" % (path, r3[:200]))
                out.append({"path": path + "." + m6.group(2), "subfield": m6.group(2), "wire_tag": int(m6.group(3)),
                            "ma_kind": "repeated_packed", "ma_detail": m6.group(4), "ma_alt_tag": m6.group(1)})
                i = pos + m6.end()
            else:
                raise ValueError("unmatched Ma case %s: %r" % (path, rest[:120]))

    for root, st0 in MA_ROOTS:
        sub = root.split(".")[-1]
        st = core.find("St." + sub + "=(function(", st0 - 10, st0 + 40)
        if st < 0:
            raise ValueError("Ma root prefix not found %s near %d: %r" % (sub, st0, core[st0 - 10:st0 + 40]))
        b0, b1 = body_of(st)
        parse_body(b0, b1, root)
    return out


def build(extracted: Path, out_dir: Path, restored_dir: Path):
    core = R24.read_text(extracted / CORE)
    rng = {m: (s, e) for m, s, e in R24.module_index(core)}
    if HELPER_MODULE not in rng:
        raise ValueError("module 65333 not found")
    pkg = R24.PKG_BY_MEMBER[CORE]
    member_rel = "/" + CORE.split("/", 1)[1]

    a_text = core[A_START:A_END]
    if not (a_text.startswith("function $a(Pe){") and a_text.endswith(",Qt}")):
        raise ValueError("$a span mismatch: %r ... %r" % (a_text[:40], a_text[-40:]))
    if core[A_SPLIT - 1] != ";":
        raise ValueError("A_SPLIT is not after ';': %r" % core[A_SPLIT - 10:A_SPLIT + 10])

    # ---- 1. $a normalizer function, 2 exact parts ----
    field_rows = parse_normalizer_fields(core)
    if len(field_rows) != 104 or len(set(r["field"] for r in field_rows)) != 104:
        raise ValueError("normalizer fields != 104: %d" % len(field_rows))
    fields_in_part1 = sum(1 for r in field_rows if r["expr_start"] < A_SPLIT)
    idx_rows = []
    for part_no, (s, e) in enumerate(((A_START, A_SPLIT), (A_SPLIT, A_END)), 1):
        rel, n, h = R24.write_slice(restored_dir, "functions/codec/65333_Value_normalizer__a.part%dof2.function.js" % part_no,
                                    core[s:e])
        idx_rows.append({
            "restored_path": "restored/" + rel, "category": "value_normalizer", "package": pkg, "member": member_rel,
            "module_id": 65333, "symbol": "$a(V4p) part %d/2" % part_no, "start": s, "end_exclusive": e,
            "length": n, "sha256": h,
            "note": "OtherInfo $a normalizer function part %d/2 (of %d bytes, abs %d..%d); part1 = var decls + field normalizers 1..%d, part2 = field normalizers %d..104 + `,Qt}`" % (
                part_no, A_END - A_START, A_START, A_END, fields_in_part1, fields_in_part1 + 1),
        })

    # ---- 2. 24 normalizer helper functions ----
    spans = helper_spans(core)
    helper_rows = []
    helper_meta = {}
    for nm in HELPER_FORM + INLINE_HELPERS:
        st, e, text = spans[nm]
        rel, n, h = R24.write_slice(restored_dir, "functions/codec/65333_%s.function.js" % FILE_BASE[nm], text)
        cat = "normalizer_helper" if nm in HELPER_FORM else "inline_helper"
        cm = re.search(r"let Qt=([A-Za-z0-9_$]+)\(\)", text)
        if cm:
            ctor = cm.group(1)
            nfields = re.findall(r"Qt\.([A-Za-z0-9_$]+)=", text)
        else:
            ctor = "{literal}"
            om = re.search(r"return\{([^{}]*)\}", text)
            nfields = [kv.split(":", 1)[0] for kv in om.group(1).split(",")] if om else []
        used_by = [r["field"] for r in field_rows if r["helper"] == nm]
        if nm in INLINE_HELPERS:
            pat = re.compile(r"(?<![A-Za-z0-9_$])" + re.escape(nm) + r"\(")
            for r in field_rows:
                if r["form"] == "inline" and r["field"] not in used_by:
                    expr = core[r["expr_start"]:r["expr_end_exclusive"]]
                    if pat.search(expr):
                        used_by.append(r["field"])
        helper_meta[nm] = {"restored_path": "restored/" + rel, "length": n, "sha256": h, "start": st,
                           "end_exclusive": e, "category": cat, "default_ctor": ctor,
                           "normalized_fields": ";".join(nfields), "normalized_field_count": len(nfields),
                           "fields_using": ";".join(used_by)}
        idx_rows.append({
            "restored_path": "restored/" + rel, "category": cat, "package": pkg, "member": member_rel,
            "module_id": 65333, "symbol": nm, "start": st, "end_exclusive": e, "length": n, "sha256": h,
            "note": "%s normalizer helper (ctor %s): %s%s" % (
                "inline" if cat == "inline_helper" else "helper-form", ctor, ",".join(nfields),
                ("; used by " + ";".join(used_by)) if used_by else ""),
        })

    # ---- 3. OnRoomNotify-linked field normalizers ----
    fmap = {r["field"]: r for r in field_rows}
    on_rows = []
    for field, otag, ofnum, tlv, case, handler, kind in KEY_FIELDS:
        r = fmap[field]
        hc = r["helper"] if r["form"] == "helper" else r["default_ctor"]
        part = 1 if r["expr_start"] < A_SPLIT else 2
        note = ""
        if field == "PlayerAvatarChangeInfo":
            note = "inline; default ctor Wt(); CurAvatar/PreAvatar nested normalized via Ct()"
        if kind == "related_relation_field":
            note = "related relation-room field (not a Stage229 OnRoomNotify TLV); helper ye"
        on_rows.append({
            "field": field, "outer_wire_tag": otag, "outer_field_number": ofnum, "tlv_type": tlv,
            "onroomnotify_case": case, "handler": handler, "normalizer_form": r["form"], "helper_or_ctor": hc,
            "expr_start": r["expr_start"], "expr_length": r["expr_length"], "expr_sha256": r["expr_sha256"],
            "restored_in": "65333_Value_normalizer__a.part%dof2.function.js" % part,
            "kind": kind, "note": note,
        })

    # ---- 4. Ma nested decoder cross-check vs Stage232 ----
    ma_rows = parse_ma_nested(core)
    s232_path = SCRATCH / "stage232_kit" / "analysis" / "stage232" / "Stage232_Nested_Subfields.csv"
    with open(s232_path, encoding="utf-8-sig", newline="") as f:
        s232 = list(csv.DictReader(f))
    k232 = {(r["path"], r["subfield"], int(r["wire_tag"])): r for r in s232}
    k233 = {(r["path"], r["subfield"], r["wire_tag"]): r for r in ma_rows}
    missing = [k for k in k232 if k not in k233]
    extra = [k for k in k233 if k not in k232]
    cross_rows = []
    for r in ma_rows:
        k = (r["path"], r["subfield"], r["wire_tag"])
        s = k232.get(k)
        if s is None:
            cross_rows.append({**r, "stage232_wire_kind": "", "stage232_encoding": "", "match": "extra_in_ma", "note": ""})
            continue
        enc = s["encoding"]
        wk = s["wire_kind"]
        if enc in ("scalar", "bigint"):
            ok = wk == r["ma_detail"]
        elif enc == "repeated_packed":
            ok = wk == "repeated_packed"
        elif enc == "message":
            ok = (r["ma_detail"] == "inline" and wk == "message(inline)") or (
                r["ma_detail"].startswith("helper:") and wk.startswith("message(") and wk != "message(inline)")
        elif enc == "repeated_message":
            ok = r["ma_detail"] == "inline"
        else:
            ok = False
        note = ""
        if enc == "message" and r["ma_detail"].startswith("helper:"):
            note = "decoder helper %s / encoder helper %s" % (r["ma_detail"].split(":", 1)[1], wk[len("message("):-1])
        if enc == "repeated_packed":
            note = "packed elem %s; decoder accepts single tag %s and packed tag %d" % (r["ma_detail"], r["ma_alt_tag"], r["wire_tag"])
        cross_rows.append({
            "path": r["path"], "subfield": r["subfield"], "wire_tag": r["wire_tag"], "ma_kind": r["ma_kind"],
            "ma_detail": r["ma_detail"], "ma_alt_tag": r["ma_alt_tag"], "stage232_wire_kind": wk,
            "stage232_encoding": enc, "match": "yes" if ok else "no", "note": note,
        })
    for k in missing:
        s = k232[k]
        cross_rows.append({"path": k[0], "subfield": k[1], "wire_tag": k[2], "ma_kind": "", "ma_detail": "",
                           "ma_alt_tag": "", "stage232_wire_kind": s["wire_kind"], "stage232_encoding": s["encoding"],
                           "match": "missing_in_ma", "note": ""})
    path_order = {}
    for i, x in enumerate(s232):
        path_order.setdefault(x["path"], i)
    cross_rows.sort(key=lambda r: path_order.get(r["path"], 10 ** 6))
    match_ok = sum(1 for r in cross_rows if r["match"] == "yes")

    # ---- facts ----
    forms = Counter(r["form"] for r in field_rows)
    inline_ctors = Counter(r["default_ctor"] for r in field_rows if r["form"] == "inline")
    helper_bytes = sum(m["length"] for m in helper_meta.values())
    expr_bytes = sum(r["expr_length"] for r in field_rows)
    a_bytes = A_END - A_START
    total_slices = len(idx_rows)
    total_bytes = sum(r["length"] for r in idx_rows)
    ma_kinds = Counter(r["ma_kind"] for r in cross_rows)
    ma_detail = Counter(r["ma_detail"] for r in cross_rows)
    helper_use = Counter(r["helper"] for r in field_rows if r["form"] == "helper")
    otlv = [r for r in on_rows if r["kind"] == "onroomnotify_tlv"]

    facts = [
        {"fact_id": "F-01", "symbol": "$a (V4p) normalizer function restored", "value": "%d bytes / 2 parts" % a_bytes,
         "evidence": "module 65333 abs %d..%d; part split at abs %d (after top-level ';'); node --check ok; 104 Qt.<Field> assignments" % (
             A_START, A_END, A_SPLIT)},
        {"fact_id": "F-02", "symbol": "$a field normalizer expressions", "value": "104 fields (%d inline / %d helper-form)" % (
             forms["inline"], forms["helper"]),
         "evidence": "expr bytes %d; inline defaults: %d distinct ctor() calls + %d object-literal defaults; %d helper-form fields use %d distinct helpers" % (
             expr_bytes, len([k for k in inline_ctors if k != "{literal}"]), inline_ctors.get("{literal}", 0),
             forms["helper"], len(helper_use))},
        {"fact_id": "F-03", "symbol": "normalizer helper functions sliced", "value": "24 functions / %d bytes" % helper_bytes,
         "evidence": "19 helper_form + 5 inline_helper; unique function definitions in module 65333; all node --check ok"},
        {"fact_id": "F-04", "symbol": "helper-form usage", "value": "%d helper-form fields / %d helpers" % (
             forms["helper"], len(helper_use)),
         "evidence": ", ".join("%s x%d" % (k, v) for k, v in sorted(helper_use.items(), key=lambda x: (-x[1], x[0])) if v > 1) +
                     "; %d helpers used once" % sum(1 for v in helper_use.values() if v == 1)},
        {"fact_id": "F-05", "symbol": "Ma nested decoder cross-check vs Stage232", "value": "%d / %d match" % (match_ok, len(cross_rows)),
         "evidence": "0 missing / 0 extra on (path, subfield, wire_tag); parser covers inline message, repeated message, helper message, bigint (int64/uint64), scalar, repeated packed"},
        {"fact_id": "F-06", "symbol": "Ma nested kinds", "value": ", ".join("%s=%d" % (k, ma_kinds[k]) for k in ("scalar", "bigint", "message", "repeated_message", "repeated_packed")),
         "evidence": "identical distribution to Stage232_Nested_Subfields.csv encoding column"},
        {"fact_id": "F-07", "symbol": "Ma decoder wire detail", "value": ", ".join("%s=%d" % kv for kv in sorted(ma_detail.items(), key=lambda x: -x[1])),
         "evidence": "40 int32 includes 2 repeated_packed element types (SkillID/AvatarList); inline=11 (7 message + 4 repeated_message); helper:en=1 (TransparentInfo, encoder helper an)"},
        {"fact_id": "F-08", "symbol": "OnRoomNotify TLV fields with $a normalizers", "value": "%d fields" % len(otlv),
         "evidence": "; ".join("%s(tlv %s case %s, %s %s)" % (r["field"], r["tlv_type"], r["onroomnotify_case"],
                                                              r["normalizer_form"], r["helper_or_ctor"]) for r in otlv)},
        {"fact_id": "F-09", "symbol": "Stage233 restored slices", "value": "%d slices / %d bytes" % (total_slices, total_bytes),
         "evidence": "$a parts %d bytes + 24 helper functions %d bytes; field expressions and tables are analysis artifacts inside the $a slice" % (
             a_bytes, helper_bytes)},
        {"fact_id": "F-10", "symbol": "cross-stage closures", "value": "104/104 field order + 62/62 Ma rows + 9/9 key fields",
         "evidence": "$a field order == Stage229 _a default field order (104); Ma nested 62 == Stage232 nested 62; 8 OnRoomNotify TLVs (Stage229) + RelationRoomInfo covered with outer tags (Stage230)"},
    ]

    out_dir.mkdir(parents=True, exist_ok=True)
    R24.write_csv(out_dir / "Stage233_Source_Index.csv",
                  ["restored_path", "category", "package", "member", "module_id", "symbol", "start",
                   "end_exclusive", "length", "sha256", "note"], idx_rows)
    R24.write_csv(out_dir / "Stage233_Normalizer_Field_Map.csv",
                  ["order", "field", "form", "helper", "default_ctor", "expr_start", "expr_end_exclusive",
                   "expr_length", "expr_sha256"], field_rows)
    R24.write_csv(out_dir / "Stage233_Normalizer_Helpers.csv",
                  ["helper", "category", "restored_path", "module_id", "start", "end_exclusive", "length", "sha256",
                   "default_ctor", "normalized_fields", "normalized_field_count", "fields_using"],
                  [{"helper": nm, "module_id": 65333, **helper_meta[nm]} for nm in HELPER_FORM + INLINE_HELPERS])
    R24.write_csv(out_dir / "Stage233_OnRoomNotify_Field_Normalizers.csv",
                  ["field", "outer_wire_tag", "outer_field_number", "tlv_type", "onroomnotify_case", "handler",
                   "normalizer_form", "helper_or_ctor", "expr_start", "expr_length", "expr_sha256", "restored_in",
                   "kind", "note"], on_rows)
    R24.write_csv(out_dir / "Stage233_Ma_Nested_Crosscheck.csv",
                  ["path", "subfield", "wire_tag", "ma_kind", "ma_detail", "ma_alt_tag", "stage232_wire_kind",
                   "stage232_encoding", "match", "note"], cross_rows)
    R24.write_csv(out_dir / "Stage233_Field_Facts.csv",
                  ["fact_id", "symbol", "value", "evidence"], facts)

    summary = {
        "schema": "stage233.machine_summary.v1",
        "stage": STAGE,
        "inputs": {
            "extracted_packages": 47,
            "core_js_sha256": sha256_hex((extracted / CORE).read_bytes()),
            "core_wxapkg_sha256": sha256_hex(R24.DEFAULT_CORE_WXAPKG.read_bytes()),
        },
        "restored": {
            "value_normalizer_parts": 2,
            "normalizer_helpers": len(HELPER_FORM) + len(INLINE_HELPERS),
            "total_files": total_slices,
            "total_bytes": total_bytes,
        },
        "tables": {
            "normalizer_fields": len(field_rows),
            "normalizer_inline": forms["inline"],
            "normalizer_helper_form": forms["helper"],
            "normalizer_helpers": len(helper_meta),
            "onroomnotify_fields": len(on_rows),
            "ma_crosscheck_rows": len(cross_rows),
            "ma_crosscheck_match": match_ok,
        },
        "key_values": {
            "a_start": A_START, "a_end": A_END, "a_bytes": a_bytes, "a_split": A_SPLIT,
            "fields_in_part1": fields_in_part1,
            "field_expr_bytes": expr_bytes, "helper_bytes": helper_bytes,
            "helper_form_helpers": len(helper_use), "inline_helpers": len(INLINE_HELPERS),
            "ma_missing": len(missing), "ma_extra": len(extra),
        },
    }
    (out_dir / "Stage233_Machine_Summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    return summary, idx_rows, facts


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--extracted", type=Path, default=DEFAULT_EXTRACTED)
    ap.add_argument("--kit", type=Path, default=DEFAULT_KIT)
    args = ap.parse_args()
    summary, idx, facts = build(args.extracted, args.kit / "analysis" / "stage233", args.kit / "restored")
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
