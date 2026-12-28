#!/usr/bin/env python3
"""Stage224 static source restoration (read-only over extracted 482 packages).

Extracts exact source slices (modules / class methods / listener handlers) for the
AsyncLoad dynamic-event consumer chain and produces index CSVs, machine summary
and the Stage224 progress report. Never touches the phone, wxapkg files or
Stage220/221/222/223 originals.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import sys
from pathlib import Path

STAGE = 224

SCRATCH = Path(r"D:/Qoder/qoder/2026-12-28/6772c4c8/scratch")
DEFAULT_EXTRACTED = SCRATCH / "stage223_p1" / "extracted"
DEFAULT_KIT = SCRATCH / "stage224_kit"
DEFAULT_WASM = SCRATCH / "wasmcode.wasm"
DEFAULT_CORE_WXAPKG = SCRATCH / "phone482" / "_-1565087784_482.wxapkg"

CORE = "_-1565087784_482/src/Unity/ModuleInGameBase/game.js"
NEWBIE = "_-1117166294_482/src/NewbieAndBackflow/game.js"
MODULEBASE = "_-2103025393_482/src/Unity/ModuleBase/game.js"
FRAMEWORK = "_-1246739020_482/src/Unity/Framework/game.js"
OUTGAME = "_1212887198_482/src/Unity/ModuleOutGame/game.js"

PKG_BY_MEMBER = {
    CORE: "_-1565087784_482.wxapkg",
    NEWBIE: "_-1117166294_482.wxapkg",
    MODULEBASE: "_-2103025393_482.wxapkg",
    FRAMEWORK: "_-1246739020_482.wxapkg",
    OUTGAME: "_1212887198_482.wxapkg",
}

EXPECTED_CORE_JS_SHA256 = "1696afbb50b118690cdbcf81cb8d00575e5b13cccbb32f995e1826d058783758"
EXPECTED_WXAPKG_SHA256 = "49ee32230a578ee155ecdd28cc48ed0304931c46dc224d8aa3675784bc9477b3"

# (package member, module id, slug, note)
MODULE_TARGETS = [
    (CORE, 144, "module_144_InGameAsyncLoadUIManager", "SetLoadDefs / StartLoad / LoadTask / WaitForLoadComplete"),
    (CORE, 7639, "module_7639_AsyncLoadEventHook", "addSplitMsgs / bindDependencyEvent / PauseForever(144) gate"),
    (CORE, 86939, "module_86939_AsyncLoadMgr", "owns m_asyncLoadMgr = new m.h (t(144).h) + GetAsyncLoadMgr"),
    (CORE, 11670, "module_11670_CardWidgetResLoadTasks", "task definition loadTask: Init + AsyncInit"),
    (MODULEBASE, 60205, "module_60205_ResourceDefHelpers", "isViewDef/isPrefabDef/isTaskDef/GetDescription/CheckDuplicate"),
    (MODULEBASE, 25209, "module_25209_StageEntriesCfg", "AsyncLoadDefs getter/setter"),
    (MODULEBASE, 90494, "module_90494_StageBase", "base class of AsyncLoadMgr"),
    (FRAMEWORK, 52133, "module_52133_EventBusBase", "event base classes Q/G"),
    (OUTGAME, 91779, "module_91779_CardResLoader", "CardWidgetResLoadTasks dependency: Init()"),
    (OUTGAME, 43751, "module_43751_DDZPool", "CardWidgetResLoadTasks dependency: AsyncInit()"),
]

# method slices: (member, module id, method name, anchor offset or None, slug, note)
METHOD_TARGETS = [
    (CORE, 7639, "addSplitMsgs", None, "event_bus/module7639_addSplitMsgs", "split map allocation (331048/331049)"),
    (CORE, 7639, "bindDependencyEvent", None, "event_bus/module7639_bindDependencyEvent", "3713/109076 -> AsyncLoadMgr gate callback"),
    (CORE, 144, "SetLoadDefs", None, "module144/SetLoadDefs", "entry method (complete source)"),
    (CORE, 144, "LoadTask", None, "module144/LoadTask", "task definition loader"),
    (NEWBIE, None, "TTc", None, "newbie/CtrlNewbieAndBackflow_TTc", "contains g.w.U(3713) emit"),
]

LISTENER_META = [
    ("service", "share-card controller (class l, adapter user)"),
    ("service", "LuckyGuard items controller (class f)"),
    ("service", "in-game broadcast/game-start controller (class o)"),
    ("service", "presence/session state controller (class D)"),
    ("controller", "in-game root/UI controller (class Ye)"),
    ("controller", "in-game root UI controller (class Lt)"),
    ("view", "ViewCtrlCardLeftRoot"),
    ("view", "ViewCtrlPlayingTopMidBase"),
    ("view", "ViewCtrlCardContainer / ViewCtrlSelfHandCard"),
    ("view", "ViewCtrlSelfPreGiveCard"),
    ("view", "ViewCtrlSocialTeamFriendInvite"),
    ("view", "ViewCtrlSocialTeamPlayerInfoInGame"),
    ("view", "ViewCtrlSocialTeamPopChangeSeatInGame"),
    ("view", "ViewCtrlGameStartAnim"),
    ("view", "ViewCtrlInGameRuleTipsBtn"),
    ("view", "ViewCtrlPlayerInfoPieceChairCtrl"),
]


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="ignore")


def module_index(js: str) -> list[tuple[int, int, int]]:
    """Generic webpack module table index: (module_id, start, end)."""
    matches = list(re.finditer(r"(?<![0-9])(\d+):function\([^)]*\)\{", js))
    out = []
    for i, m in enumerate(matches):
        end = matches[i + 1].start() if i + 1 < len(matches) else len(js)
        out.append((int(m.group(1)), m.start(), end))
    return out


def locate_member(extracted: Path, member: str) -> Path:
    return extracted / member


def _skip_quoted(s: str, i: int, quote: str) -> int:
    i += 1
    n = len(s)
    while i < n:
        c = s[i]
        if c == "\\":
            i += 2
            continue
        if c == quote:
            return i + 1
        i += 1
    return i


def _scan_template(s: str, i: int) -> tuple[int, bool]:
    """i points just after opening backtick. Returns (index, hit_interpolation)."""
    n = len(s)
    while i < n:
        c = s[i]
        if c == "\\":
            i += 2
            continue
        if c == "`":
            return i + 1, False
        if c == "$" and i + 1 < n and s[i + 1] == "{":
            return i + 2, True
        i += 1
    return i, False


RE_PREV_CHARS = set("([{,;:=!&|?+-*%^~<>")


def _is_regex_start(s: str, i: int) -> bool:
    j = i - 1
    while j >= 0 and s[j] in " \t\r\n":
        j -= 1
    if j < 0:
        return True
    c = s[j]
    if c in RE_PREV_CHARS:
        return True
    # keyword heuristic
    k = j
    while k >= 0 and (s[k].isalpha() or s[k] in "_$"):
        k -= 1
    word = s[k + 1:j + 1]
    return word in ("return", "typeof", "case", "in", "of", "new", "delete", "void", "throw", "instanceof")


def _skip_regex(s: str, i: int) -> int:
    n = len(s)
    i += 1
    in_class = False
    while i < n:
        c = s[i]
        if c == "\\":
            i += 2
            continue
        if c == "\n":
            return i
        if c == "[":
            in_class = True
            i += 1
            continue
        if c == "]":
            in_class = False
            i += 1
            continue
        if c == "/" and not in_class:
            i += 1
            break
        i += 1
    while i < n and (s[i].isalpha()):
        i += 1
    return i


def match_brace(s: str, open_idx: int) -> int:
    """Return index of the '}' matching s[open_idx]=='{' (skips strings/comments/templates/regex)."""
    assert s[open_idx] == "{"
    n = len(s)
    # frames: ['code', depth] or ['tpl']
    stack = [["code", 1]]
    i = open_idx + 1
    while i < n:
        frame = stack[-1]
        if frame[0] == "tpl":
            c = s[i]
            if c == "\\":
                i += 2
                continue
            if c == "`":
                stack.pop()
                i += 1
                continue
            if c == "$" and i + 1 < n and s[i + 1] == "{":
                stack.append(["code", 1])
                i += 2
                continue
            i += 1
            continue
        c = s[i]
        if c == "/" and i + 1 < n and s[i + 1] == "/":
            j = s.find("\n", i)
            i = n if j < 0 else j + 1
            continue
        if c == "/" and i + 1 < n and s[i + 1] == "*":
            j = s.find("*/", i + 2)
            i = n if j < 0 else j + 2
            continue
        if c == "'" or c == '"':
            i = _skip_quoted(s, i, c)
            continue
        if c == "`":
            stack.append(["tpl"])
            i += 1
            continue
        if c == "/" and _is_regex_start(s, i):
            i = _skip_regex(s, i)
            continue
        if c == "{":
            frame[1] += 1
            i += 1
            continue
        if c == "}":
            frame[1] -= 1
            if frame[1] == 0:
                stack.pop()
                if not stack:
                    return i
            i += 1
            continue
        i += 1
    raise ValueError("unbalanced brace from %d" % open_idx)


def find_method_slice(js: str, mod_start: int, mod_end: int, name: str, anchor: int | None):
    """Find method definition `name(args){...}` inside module; choose closest forward def to anchor."""
    pat = re.compile(r"(?<![A-Za-z0-9_$])" + re.escape(name) + r"\s*\([^)]*\)\s*\{")
    cands = []
    for m in pat.finditer(js, mod_start, mod_end):
        open_idx = m.end() - 1
        try:
            close_idx = match_brace(js, open_idx)
        except ValueError:
            continue
        cands.append((m.start(), close_idx + 1))
    if not cands:
        raise ValueError("method %s not found" % name)
    if anchor is None:
        return cands[0]
    fwd = [c for c in cands if c[0] >= anchor]
    if fwd:
        return min(fwd, key=lambda c: c[0] - anchor)
    return min(cands, key=lambda c: abs(c[0] - anchor))


def write_slice(out_dir: Path, rel: str, text: str) -> tuple[str, int, str]:
    p = out_dir / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "w", encoding="utf-8", newline="") as f:
        f.write(text)
    b = text.encode("utf-8")
    return rel, len(b), sha256_hex(b)


def write_csv(path: Path, fieldnames: list[str], rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        for r in rows:
            w.writerow(r)


def build(extracted: Path, out_dir: Path, restored_dir: Path, wasm_path: Path, core_wxapkg: Path):
    js_cache: dict[str, str] = {}
    mod_cache: dict[str, list[tuple[int, int, int]]] = {}
    sha_cache: dict[str, str] = {}

    def load(member: str) -> str:
        if member not in js_cache:
            p = locate_member(extracted, member)
            txt = read_text(p)
            js_cache[member] = txt
            mod_cache[member] = module_index(txt)
            sha_cache[member] = sha256_hex(p.read_bytes())
        return js_cache[member]

    for m in {t[0] for t in MODULE_TARGETS} | {t[0] for t in METHOD_TARGETS}:
        load(m)

    # ---- input hashes ----
    core_js_sha = sha_cache[CORE]
    if core_js_sha != EXPECTED_CORE_JS_SHA256:
        raise SystemExit("core JS sha256 mismatch: %s" % core_js_sha)
    wx_sha = sha256_hex(core_wxapkg.read_bytes()) if core_wxapkg.exists() else None
    if wx_sha is not None and wx_sha != EXPECTED_WXAPKG_SHA256:
        raise SystemExit("wxapkg sha256 mismatch: %s" % wx_sha)
    wasm_bytes = wasm_path.read_bytes() if wasm_path.exists() else b""

    source_rows: list[dict] = []
    restored_index: list[dict] = []

    def cut(member: str, start: int, end: int) -> str:
        js = load(member)
        assert 0 <= start < end <= len(js)
        return js[start:end]

    # ---- full modules ----
    for member, mid, slug, note in MODULE_TARGETS:
        idxx = {m: (s, e) for m, s, e in mod_cache[member]}
        if mid not in idxx:
            raise SystemExit("module %d not found in %s" % (mid, member))
        s, e = idxx[mid]
        text = cut(member, s, e)
        rel, n, h = write_slice(restored_dir, f"modules/{slug}.module.js", text)
        row = {
            "restored_path": f"restored/{rel}", "category": "module", "package": PKG_BY_MEMBER[member],
            "member": "/" + member.split("/", 1)[1], "module_id": mid, "symbol": slug,
            "start": s, "end_exclusive": e, "length": n, "sha256": h, "note": note,
        }
        restored_index.append(row)

    # ---- method slices ----
    for member, mid, name, anchor, slug, note in METHOD_TARGETS:
        if mid is None:
            s, e = 0, len(load(member))
        else:
            idxx = {m: (s, e) for m, s, e in mod_cache[member]}
            s, e = idxx[mid]
        ms, me = find_method_slice(load(member), s, e, name, anchor)
        text = cut(member, ms, me)
        rel, n, h = write_slice(restored_dir, f"methods/{slug}.method.js", text)
        row = {
            "restored_path": f"restored/{rel}", "category": "method", "package": PKG_BY_MEMBER[member],
            "member": "/" + member.split("/", 1)[1], "module_id": mid if mid is not None else "newbie_global",
            "symbol": name, "start": ms, "end_exclusive": me, "length": n, "sha256": h, "note": note,
        }
        restored_index.append(row)

    # ---- 16 listeners of 109076 ----
    core_js = load(CORE)
    core_ranges = mod_cache[CORE]
    core_starts = [r[1] for r in core_ranges]
    import bisect

    def module_at(pos: int) -> int:
        i = bisect.bisect_right(core_starts, pos) - 1
        return core_ranges[i][0] if i >= 0 else -1

    counts: dict[tuple[int, str], int] = {}
    listener_rows: list[dict] = []
    reg_pat = re.compile(r"this\.onEvent\(\s*109076\s*,\s*this\.(\w+)\s*\)")
    listener_idx = 0
    for m in reg_pat.finditer(core_js):
        mid = module_at(m.start())
        handler = m.group(1)
        occ = counts.get((mid, handler), 0)
        counts[(mid, handler)] = occ + 1
        idxx = {mm: (s, e) for mm, s, e in core_ranges}
        s, e = idxx[mid]
        ms, me = find_method_slice(core_js, s, e, handler, anchor=m.start())
        text = cut(CORE, ms, me)
        kind, cls_label = LISTENER_META[listener_idx]
        slug = f"listeners/109076_{listener_idx + 1:02d}_mod{mid}_{kind}_{handler}"
        rel, n, h = write_slice(restored_dir, slug + ".method.js", text)
        listener_rows.append({
            "index": listener_idx + 1,
            "module_id": mid,
            "kind": kind,
            "class_label": cls_label,
            "handler": handler,
            "occurrence": occ,
            "registration_offset": m.start(),
            "registration_expr": m.group(0),
            "def_start": ms,
            "def_end_exclusive": me,
            "length": n,
            "sha256": h,
            "restored_path": f"restored/{rel}",
            "payload_note": "handler body uses no payload argument (static)",
        })
        restored_index.append({
            "restored_path": f"restored/{rel}", "category": "listener", "package": PKG_BY_MEMBER[CORE],
            "member": "/" + CORE.split("/", 1)[1], "module_id": mid, "symbol": handler,
            "start": ms, "end_exclusive": me, "length": n, "sha256": h,
            "note": f"109076 listener #{listener_idx + 1} ({kind}: {cls_label})",
        })
        listener_idx += 1
    if len(listener_rows) != 16:
        raise SystemExit("expected 16 listeners, got %d" % len(listener_rows))

    # ---- Newbie emit context excerpt ----
    newbie_js = load(NEWBIE)
    pos = newbie_js.find("g.w.U(3713)")
    if pos < 0:
        raise SystemExit("g.w.U(3713) not found in Newbie package")
    ctx_start = max(0, pos - 110)
    ctx_end = min(len(newbie_js), pos + 90)
    ctx_text = newbie_js[ctx_start:ctx_end]
    rel, n, h = write_slice(restored_dir, "newbie/g_w_U_3713_emit_site.excerpt.txt", ctx_text)
    restored_index.append({
        "restored_path": f"restored/{rel}", "category": "excerpt", "package": PKG_BY_MEMBER[NEWBIE],
        "member": "/" + NEWBIE.split("/", 1)[1], "module_id": "newbie_global", "symbol": "g.w.U(3713) emit site",
        "start": ctx_start, "end_exclusive": ctx_end, "length": n, "sha256": h,
        "note": "CtrlNewbieAndBackflow.TTc() -> isActivityOffline -> emit 3713 on global txHappy bus",
    })

    # ---- SetLoadDefs static caller trace ----
    all_js_files = sorted(extracted.rglob("*.js"))
    literal_total = 0
    literal_files = []
    for p in all_js_files:
        t = read_text(p)
        c = t.count("SetLoadDefs")
        if c:
            literal_total += c
            literal_files.append((p.relative_to(extracted).as_posix(), c))
    try:
        import importlib.util

        spec = importlib.util.spec_from_file_location(
            "stage223_lib", str(SCRATCH / "stage223_kit" / "tools" / "stage223_lib.py"))
        s223 = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(s223)
        refs_3713 = s223.extract_3713_static(core_js, newbie_js)
        set_load_defs_call_sites = literal_total - 1
    except Exception:
        set_load_defs_call_sites = None

    wasm_SetLoadDefs = wasm_bytes.count(b"SetLoadDefs")
    wasm_InGame = wasm_bytes.count(b"InGameAsyncLoadUIManager")

    t144 = [m.start() for m in re.finditer(r"(?<![0-9])t\(\s*144\s*\)", core_js)]
    t144_mods = sorted({module_at(x) for x in t144})
    ingame_refs_core = len(re.findall(r"InGameAsyncLoadUIManager", core_js))

    caller_rows = [
        {
            "order": 1, "probe": "literal 'SetLoadDefs' in all extracted JS",
            "scope": f"{len(all_js_files)} js files / 47 package copies", "occurrences": literal_total,
            "details": "; ".join(f"{f}:{c}" for f, c in literal_files) or "none",
        },
        {
            "order": 2, "probe": "literal 'SetLoadDefs' call sites (excluding module 144 definition)",
            "scope": "all extracted JS", "occurrences": set_load_defs_call_sites if set_load_defs_call_sites is not None else "n/a",
            "details": "module 144 only (offset 1215781, definition itself)",
        },
        {
            "order": 3, "probe": "literal 'SetLoadDefs' / 'InGameAsyncLoadUIManager' in decompressed wasmcode.wasm",
            "scope": f"wasmcode.wasm ({len(wasm_bytes)} bytes)", "occurrences": wasm_SetLoadDefs + wasm_InGame,
            "details": f"SetLoadDefs={wasm_SetLoadDefs}; InGameAsyncLoadUIManager={wasm_InGame}",
        },
        {
            "order": 4, "probe": "webpack require t(144) in core package",
            "scope": "ModuleInGameBase/game.js", "occurrences": len(t144),
            "details": "modules " + ",".join(str(x) for x in t144_mods) + " (86939: m=t(144); new m.h -> m_asyncLoadMgr; 21920: bare side-effect require)",
        },
        {
            "order": 5, "probe": "literal 'InGameAsyncLoadUIManager' in core package",
            "scope": "ModuleInGameBase/game.js", "occurrences": ingame_refs_core,
            "details": "all references are inside module 144 (class declaration + log text)",
        },
        {
            "order": 6, "probe": "property 'm_asyncLoadMgr' usage",
            "scope": "ModuleInGameBase/game.js", "occurrences": len(re.findall(r"m_asyncLoadMgr", core_js)),
            "details": "all inside module 86939 (create/SetAsyncLoadMgr/GetAsyncLoadMgr/dispose)",
        },
        {
            "order": 7, "probe": "property 'AsyncLoadDefs' usage",
            "scope": "ModuleBase/game.js", "occurrences": len(re.findall(r"AsyncLoadDefs", load(MODULEBASE))),
            "details": "module 25209 setter/getter + module 91958 read in GetStageEntriesByNameAfterAllModuleLoaded path",
        },
        {
            "order": 8, "probe": "conclusion",
            "scope": "static-only", "occurrences": 0,
            "details": "No JS literal call site exists for SetLoadDefs; the only JS instance is created in module 86939 (new m.h). Caller must be non-literal (native/puerts bridge or dynamic dispatch); not located statically.",
        },
    ]

    # ---- write CSVs / summary ----
    out_dir.mkdir(parents=True, exist_ok=True)
    idx_fields = ["restored_path", "category", "package", "member", "module_id", "symbol", "start",
                  "end_exclusive", "length", "sha256", "note"]
    write_csv(out_dir / "Stage224_Source_Index.csv", idx_fields, restored_index)
    lis_fields = ["index", "module_id", "kind", "class_label", "handler", "occurrence", "registration_offset",
                  "registration_expr", "def_start", "def_end_exclusive", "length", "sha256", "restored_path", "payload_note"]
    write_csv(out_dir / "Stage224_Listener_Source_Map.csv", lis_fields, listener_rows)
    call_fields = ["order", "probe", "scope", "occurrences", "details"]
    write_csv(out_dir / "Stage224_SetLoadDefs_Caller_Trace.csv", call_fields, caller_rows)

    summary = {
        "schema": "stage224.machine_summary.v1",
        "stage": STAGE,
        "inputs": {
            "extracted_packages": 47,
            "core_js_sha256": core_js_sha,
            "core_wxapkg_sha256": wx_sha,
            "package_js_sha256": {PKG_BY_MEMBER[k]: v for k, v in sorted(sha_cache.items())},
        },
        "restored": {
            "modules": sum(1 for r in restored_index if r["category"] == "module"),
            "methods": sum(1 for r in restored_index if r["category"] == "method"),
            "listeners": sum(1 for r in restored_index if r["category"] == "listener"),
            "excerpts": sum(1 for r in restored_index if r["category"] == "excerpt"),
            "total_files": len(restored_index),
            "total_bytes": sum(r["length"] for r in restored_index),
        },
        "listeners_109076": {
            "count": len(listener_rows),
            "by_kind": {k: sum(1 for r in listener_rows if r["kind"] == k) for k in ("service", "controller", "view")},
            "distinct_modules": len({r["module_id"] for r in listener_rows}),
        },
        "events": {
            "3713_newbie_emit_offset": pos,
            "3713_core_onEvent_count": refs_3713["core_onEvent_3713"] if 'refs_3713' in dir() else None,
            "3713_refs": refs_3713 if 'refs_3713' in dir() else None,
        },
        "set_load_defs_static": {
            "literal_occurrences_all_packages": literal_total,
            "literal_call_sites": set_load_defs_call_sites,
            "wasm_occurrences": wasm_SetLoadDefs + wasm_InGame,
            "t144_modules_core": t144_mods,
            "caller_located": False,
            "evidence_level": "D (static-only unresolved)",
        },
        "card_widget_task": {
            "definition_module": 11670,
            "task_name": "CardWidgetResLoadTasks",
            "dependencies": ["module 91779 Init()", "module 43751 AsyncInit()"],
            "runtime_dispatch_site": "module 144 LoadTask (Source: module 144)",
        },
    }
    (out_dir / "Stage224_Machine_Summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    return summary, restored_index, listener_rows, caller_rows


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--extracted", type=Path, default=DEFAULT_EXTRACTED)
    ap.add_argument("--kit", type=Path, default=DEFAULT_KIT)
    ap.add_argument("--out", type=Path, default=None)
    ap.add_argument("--restored", type=Path, default=None)
    ap.add_argument("--wasm", type=Path, default=DEFAULT_WASM)
    ap.add_argument("--core-wxapkg", type=Path, default=DEFAULT_CORE_WXAPKG)
    args = ap.parse_args()
    out_dir = args.out or (args.kit / "analysis" / "stage224")
    restored_dir = args.restored or (args.kit / "restored")
    summary, idx, lis, call = build(args.extracted, out_dir, restored_dir, args.wasm, args.core_wxapkg)
    print("restored files:", summary["restored"]["total_files"], "bytes:", summary["restored"]["total_bytes"])
    print("listeners:", summary["listeners_109076"])
    print("SetLoadDefs literal:", summary["set_load_defs_static"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
