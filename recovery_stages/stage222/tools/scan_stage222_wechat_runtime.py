#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Stage222 WeChat runtime evidence scanner (read-only, static).

Reads the pulled WeChat base.apk (zip) and produces a machine-readable
evidence JSON describing the JS execution stack that a runtime observer
would have to attach to:

- dex classes: com.eclipsesource.mmv8.V8 (native V8 bridge), the appbrand
  script-injection service class, and related classes with string refs
- ELF dynamic symbols of libmmv8.so / libmmj2v8.so / libwxa-runtime-binding.so
  / libweapp_core.so / libjs_inspector.so
- optional LSPosed modules_config.db scope query for com.tencent.mm

Pure standard library; no external tools required. Never writes to the APK.
"""
from __future__ import annotations

import argparse
import datetime as _dt
import hashlib
import json
import re
import sqlite3
import struct
import sys
import zipfile
from pathlib import Path

SCHEMA = "stage222.runtime_evidence.v1"

TARGET_CLASSES = [
    "Lcom/eclipsesource/mmv8/V8;",
    "Lcom/eclipsesource/mmv8/V8Function;",
    "Lcom/eclipsesource/mmv8/ExecuteDetails;",
    "Lcom/tencent/luggage/sdk/jsapi/component/service/f;",
    "Lnh1/w;",
    "Lcom/tencent/mm/plugin/appbrand/page/nb;",
    "Lqf1/o;",
    "Lqf1/p;",
]

KEY_V8_NATIVE_METHODS = [
    "_createContext",
    "_executeScript",
    "_executeFileScript",
    "_executeFunction",
    "_executeVoidScript",
    "_executeScriptResult",
    "_batchExecuteScripts",
    "_getGlobalObject",
]

XREF_PATTERN = re.compile(
    r"evaluateScriptFile|injectAppScript|injectWxaScript|appbrand/pkg/general/|nativeStartInspector|nativeStopInspector"
)

LIBS_OF_INTEREST = [
    "libmmv8.so",
    "libmmj2v8.so",
    "libwxa-runtime-binding.so",
    "libweapp_core.so",
    "libjs_inspector.so",
]


def sha256_hex(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def md5_hex(b: bytes) -> str:
    return hashlib.md5(b).hexdigest()


def uleb128(buf: bytes, off: int):
    result = 0
    shift = 0
    while True:
        b = buf[off]
        off += 1
        result |= (b & 0x7F) << shift
        if b < 0x80:
            break
        shift += 7
    return result, off


class Dex:
    def __init__(self, name: str, buf: bytes):
        self.name = name
        self.buf = buf
        self.string_ids_size, self.string_ids_off = struct.unpack_from("<II", buf, 0x38)
        self.type_ids_size, self.type_ids_off = struct.unpack_from("<II", buf, 0x40)
        self.method_ids_size, self.method_ids_off = struct.unpack_from("<II", buf, 0x58)
        self.class_defs_size, self.class_defs_off = struct.unpack_from("<II", buf, 0x60)
        self._cache = {}

    def string(self, idx: int) -> str:
        s = self._cache.get(idx)
        if s is not None:
            return s
        off = struct.unpack_from("<I", self.buf, self.string_ids_off + idx * 4)[0]
        _, off = uleb128(self.buf, off)
        end = self.buf.find(b"\x00", off)
        s = self.buf[off:end].decode("utf-8", "replace")
        self._cache[idx] = s
        return s

    def type_name(self, tid: int) -> str:
        idx = struct.unpack_from("<I", self.buf, self.type_ids_off + tid * 4)[0]
        return self.string(idx)

    def method_info(self, mid: int):
        cls_idx, _proto, name_idx = struct.unpack_from("<HHI", self.buf, self.method_ids_off + mid * 8)
        return self.type_name(cls_idx), self.string(name_idx)

    def iter_classes(self):
        for i in range(self.class_defs_size):
            off = self.class_defs_off + i * 32
            class_idx = struct.unpack_from("<I", self.buf, off)[0]
            cdo = struct.unpack_from("<I", self.buf, off + 24)[0]
            yield self.type_name(class_idx), cdo

    def iter_methods(self, cdo: int):
        b = self.buf
        if cdo == 0:
            return
        off = cdo
        sf, off = uleb128(b, off)
        if_, off = uleb128(b, off)
        dm, off = uleb128(b, off)
        vm, off = uleb128(b, off)
        for _ in range(sf + if_):
            _, off = uleb128(b, off)
            _, off = uleb128(b, off)
        for count in (dm, vm):
            midx = 0
            for _ in range(count):
                diff, off = uleb128(b, off)
                acc, off = uleb128(b, off)
                code, off = uleb128(b, off)
                midx += diff
                yield midx, acc, code

    def find_string_indices(self, pat: re.Pattern) -> set:
        out = set()
        for i in range(self.string_ids_size):
            if pat.search(self.string(i)):
                out.add(i)
        return out

    def code_string_refs(self, code_off: int, target_idxs: set) -> set:
        b = self.buf
        if code_off == 0:
            return set()
        insns_size = struct.unpack_from("<I", b, code_off + 12)[0]
        insns_off = code_off + 16
        hits = set()
        i = 0
        while i < insns_size:
            unit = struct.unpack_from("<H", b, insns_off + i * 2)[0]
            op = unit & 0xFF
            if op == 0x1A:
                idx = struct.unpack_from("<H", b, insns_off + (i + 1) * 2)[0]
                if idx in target_idxs:
                    hits.add(idx)
                i += 2
            elif op == 0x1B:
                idx = struct.unpack_from("<I", b, insns_off + (i + 1) * 2)[0]
                if idx in target_idxs:
                    hits.add(idx)
                i += 3
            elif op == 0x00 and unit in (0x0100, 0x0200, 0x0300):
                if unit == 0x0100:
                    size = struct.unpack_from("<H", b, insns_off + (i + 1) * 2)[0]
                    i += 4 + size * 2
                elif unit == 0x0200:
                    size = struct.unpack_from("<H", b, insns_off + (i + 1) * 2)[0]
                    i += 2 + size * 4
                else:
                    width = struct.unpack_from("<H", b, insns_off + (i + 1) * 2)[0]
                    size = struct.unpack_from("<I", b, insns_off + (i + 2) * 2)[0]
                    i += 4 + (size * width + 1) // 2
            else:
                i += 1
        return hits


def elf_dynsym(buf: bytes):
    """Return (all_dynsym_names, defined_names) for a 64-bit LE ELF."""
    if buf[:4] != b"\x7fELF" or buf[4] != 2 or buf[5] != 1:
        return [], []
    e_shoff = struct.unpack_from("<Q", buf, 0x28)[0]
    e_shentsize = struct.unpack_from("<H", buf, 0x3A)[0]
    e_shnum = struct.unpack_from("<H", buf, 0x3C)[0]
    sections = []
    for i in range(e_shnum):
        off = e_shoff + i * e_shentsize
        sh_type = struct.unpack_from("<I", buf, off + 4)[0]
        sh_offset = struct.unpack_from("<Q", buf, off + 24)[0]
        sh_size = struct.unpack_from("<Q", buf, off + 32)[0]
        sh_link = struct.unpack_from("<I", buf, off + 40)[0]
        sh_entsize = struct.unpack_from("<Q", buf, off + 56)[0]
        sections.append((sh_type, sh_offset, sh_size, sh_link, sh_entsize))
    all_names, defined = [], []
    for sh_type, sh_offset, sh_size, sh_link, sh_entsize in sections:
        if sh_type != 11 or sh_link >= len(sections):  # SHT_DYNSYM
            continue
        _, str_off, str_size, _, _ = sections[sh_link]
        strtab = buf[str_off:str_off + str_size]
        entsize = sh_entsize or 24
        n = sh_size // entsize
        for i in range(n):
            eo = sh_offset + i * entsize
            st_name = struct.unpack_from("<I", buf, eo)[0]
            st_shndx = struct.unpack_from("<H", buf, eo + 6)[0]
            if st_name == 0 or st_name >= len(strtab):
                continue
            end = strtab.find(b"\x00", st_name)
            name = strtab[st_name:end].decode("utf-8", "replace")
            all_names.append(name)
            if st_shndx != 0:
                defined.append(name)
    return all_names, defined


def summarize_lib(name: str, buf: bytes) -> dict:
    all_names, defined = elf_dynsym(buf)
    rec = {
        "bytes": len(buf),
        "sha256": sha256_hex(buf),
        "dynsym_total": len(all_names),
        "exported_defined_total": len(defined),
    }
    if name == "libmmv8.so":
        v8 = [s for s in defined if s.startswith("_ZN2v8")]
        rec["v8_symbol_count"] = len(v8)
        rec["v8_symbols_sample"] = v8[:25]
        keys = {
            "v8::Function::Call": "_ZN2v88Function4Call",
            "v8::Script::Run": "_ZN2v86Script3Run",
            "v8::ScriptCompiler::Compile": "_ZN2v814ScriptCompiler7Compile",
            "v8::ScriptCompiler::CompileUnboundScript": "_ZN2v814ScriptCompiler20CompileUnboundScript",
            "v8::Context": "_ZN2v87Context",
            "v8::Isolate": "_ZN2v87Isolate",
            "v8::Object::Set": "_ZN2v86Object3Set",
            "v8::String::NewFromUtf8": "_ZN2v86String11NewFromUtf8",
        }
        rec["key_symbols"] = {}
        for label, sub in keys.items():
            ms = [s for s in defined if sub in s]
            rec["key_symbols"][label] = {"count": len(ms), "samples": ms[:6]}
    elif name == "libmmj2v8.so":
        jni = [s for s in defined if s.startswith("Java_")]
        rec["jni_export_count"] = len(jni)
        rec["jni_exports"] = jni
        rec["mmv8_jni_class_prefix"] = "Java_com_eclipsesource_mmv8_V8_"
        rec["key_jni"] = {}
        for key in ("executeScript", "executeFileScript", "executeFunction",
                    "executeVoidScript", "executeScriptResult", "batchExecuteScripts",
                    "createContext", "getGlobalObject"):
            ms = [s for s in jni if s.startswith("Java_com_eclipsesource_mmv8_V8_") and ("_1" + key) in s]
            rec["key_jni"][key] = {"count": len(ms), "samples": ms[:8]}
    elif name == "libwxa-runtime-binding.so":
        jni = [s for s in defined if s.startswith("Java_")]
        rec["jni_export_count"] = len(jni)
        rec["key_jni"] = {}
        for key in ("nativeCreateRuntime", "nativeSubscribeHandler", "nativeStartInspector",
                    "nativeStopInspector", "AppBrandCommonBindingJni_nativeCreate"):
            ms = [s for s in jni if key in s]
            rec["key_jni"][key] = {"count": len(ms), "samples": ms[:6]}
        rec["jni_exports_sample"] = jni[:20]
    elif name == "libjs_inspector.so":
        dev = [s for s in all_names if "DevToolsService" in s or "js_inspector" in s]
        rec["inspector_symbol_count"] = len(dev)
        rec["inspector_symbols_sample"] = dev[:25]
    else:
        jni = [s for s in defined if s.startswith("Java_")]
        rec["jni_export_count"] = len(jni)
        rec["jni_exports_sample"] = jni[:20]
        rec["js_related_exports"] = [s for s in jni if re.search(r"Script|Inspector|JsBridge|V8", s)][:20]
    return rec


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--apk", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--lsposed-db-dir", type=Path, default=None,
                    help="directory holding pulled modules_config.db (+wal/shm) copies")
    ap.add_argument("--app-pkg", default="com.tencent.mm")
    args = ap.parse_args()

    apk_bytes = args.apk.read_bytes()
    z = zipfile.ZipFile(args.apk)
    names = z.namelist()
    dex_names = sorted((n for n in names if re.fullmatch(r"classes\d*\.dex", n)),
                       key=lambda s: int(re.sub(r"\D", "", s) or 1))
    dexes = {n: Dex(n, z.read(n)) for n in dex_names}

    # target classes
    target_classes = {}
    xref_hits = {}
    for cn in TARGET_CLASSES:
        rec = {"found": False}
        for dn, d in dexes.items():
            for cname, cdo in d.iter_classes():
                if cname != cn:
                    continue
                methods = list(d.iter_methods(cdo))
                mrecs = []
                native = []
                for midx, acc, code in methods:
                    _cls, mname = d.method_info(midx)
                    mrecs.append({"name": mname, "access": hex(acc), "code_off": code})
                    if acc & 0x100:
                        native.append(mname)
                rec = {
                    "found": True,
                    "dex": dn,
                    "method_count": len(mrecs),
                    "native_method_count": len(native),
                    "native_methods": native,
                    "methods_sample": [m["name"] for m in mrecs[:40]],
                    "code_methods": [m for m in mrecs if m["code_off"] != 0][:40],
                }
                break
            if rec["found"]:
                break
        target_classes[cn] = rec

    v8rec = target_classes.get("Lcom/eclipsesource/mmv8/V8;", {})
    native_set = set(v8rec.get("native_methods") or [])
    v8rec["key_native_methods_present"] = {k: (k in native_set) for k in KEY_V8_NATIVE_METHODS}

    # string xref: which methods reference script-injection / pkg path strings
    for dn, d in dexes.items():
        tgt = d.find_string_indices(XREF_PATTERN)
        if not tgt:
            continue
        for cname, cdo in d.iter_classes():
            for midx, acc, code in d.iter_methods(cdo):
                if code == 0:
                    continue
                hits = d.code_string_refs(code, tgt)
                if hits:
                    _cls, mname = d.method_info(midx)
                    key = (dn, cname, mname)
                    xref_hits[key] = sorted(d.string(h) for h in hits)

    # libs
    libs = {}
    lib_entries = {n.split("/")[-1]: n for n in names if n.startswith("lib/arm64-v8a/")}
    for ln in LIBS_OF_INTEREST:
        if ln in lib_entries:
            libs[ln] = summarize_lib(ln, z.read(lib_entries[ln]))
        else:
            libs[ln] = {"found": False}

    # lsposed scope (optional)
    lsposed = {"queried": False}
    if args.lsposed_db_dir:
        db = args.lsposed_db_dir / "modules_config.db"
        if db.exists():
            con = sqlite3.connect(str(db))
            try:
                cur = con.cursor()
                mods = cur.execute("select count(*) from modules").fetchone()[0]
                rows = cur.execute(
                    "select s.module_pkg_name, s.enabled from scope sc "
                    "left join modules_state s on s.module_pkg_name = sc.module_pkg_name "
                    "where sc.app_pkg_name = ?", (args.app_pkg,)).fetchall()
                lsposed = {
                    "queried": True,
                    "modules_registered": mods,
                    "scope_app": args.app_pkg,
                    "scope_modules": [{"module": r[0], "enabled": r[1]} for r in rows],
                }
            finally:
                con.close()

    out = {
        "schema": SCHEMA,
        "stage": 222,
        "generated_by": "tools/scan_stage222_wechat_runtime.py",
        "generated_at_utc": _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "apk": {
            "file": args.apk.name,
            "bytes": len(apk_bytes),
            "md5": md5_hex(apk_bytes),
            "sha256": sha256_hex(apk_bytes),
            "zip_entries": len(names),
        },
        "dex_summary": {
            "count": len(dex_names),
            "total_bytes": sum(z.getinfo(n).file_size for n in dex_names),
            "files": dex_names,
        },
        "target_classes": target_classes,
        "appbrand_script_injection_xref": [
            {"dex": k[0], "class": k[1], "method": k[2], "strings": v}
            for k, v in sorted(xref_hits.items())
        ],
        "libs": libs,
        "lsposed": lsposed,
        "limitations": [
            "Static symbol/class evidence only; no live process inspection was performed.",
            "Presence of a hookable API does not prove an injection path is stable or undetectable by WeChat.",
            "WeChat version binding (8.0.81 / 3240) comes from the device dumpsys output recorded in the Stage222 report, not from this APK scan.",
        ],
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print("wrote", args.out, "dex:", len(dex_names), "libs:", sum(1 for v in libs.values() if v.get("bytes")))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
