#!/usr/bin/env python3
"""Create a test-only ddz ZIP with the config-810 capture hook patched in.

Only general/_1252569603_481.wxapkg :: src/GameBase/game.js is modified.
The input archive is never overwritten. All WXAPKGs are validated before and
after. Non-target packages and all non-target members are byte-preserved.
"""
from __future__ import annotations
import argparse
import hashlib
import importlib.util
import json
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

TARGET_PACKAGE = "general/_1252569603_481.wxapkg"
TARGET_MEMBER = "src/GameBase/game.js"

def load_parser(path: Path):
    spec = importlib.util.spec_from_file_location("wxapkg_parser", path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load parser: {path}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod

def split_package(data: bytes, parser):
    entries, info = parser.parse_wxapkg(data)
    members = {}
    for rel, offset, size in entries:
        members[rel.as_posix()] = data[offset:offset + size]
    return members, info

def pack_package(original: bytes, members: dict[str, bytes], parser) -> bytes:
    parsed, _ = parser.parse_wxapkg(original)
    # Preserve raw index names. The parser normalizes away leading "/" on
    # virtual-root member paths; dropping it changes the original index length.
    raw_entries = []
    cursor = 18
    count = int.from_bytes(original[14:18], "big")
    for _ in range(count):
        name_len = int.from_bytes(original[cursor:cursor + 4], "big")
        cursor += 4
        raw_name = original[cursor:cursor + name_len]
        cursor += name_len
        cursor += 8  # original absolute offset and size
        normalized = raw_name.decode("utf-8", "strict").replace("\\", "/").lstrip("/")
        raw_entries.append((normalized, raw_name))
    names = [p.as_posix() for p, _, _ in parsed]
    if set(names) != set(members) or len(names) != len(members):
        raise ValueError("replacement member set does not exactly match original")
    if {n for n, _ in raw_entries} != set(names):
        raise ValueError("raw index paths do not correspond to parsed paths")
    raw_name_bytes = dict(raw_entries)
    index_len = 4 + sum(4 + len(raw_name_bytes[n]) + 8 for n in names)
    data_len = sum(len(members[n]) for n in names)
    next_offset = 14 + index_len
    index = bytearray(len(names).to_bytes(4, "big"))
    payload = bytearray()
    for name in names:
        raw_name = raw_name_bytes[name]
        body = members[name]
        index += len(raw_name).to_bytes(4, "big") + raw_name
        index += next_offset.to_bytes(4, "big") + len(body).to_bytes(4, "big")
        payload += body
        next_offset += len(body)
    if len(index) != index_len or len(payload) != data_len:
        raise AssertionError("WXAPKG size calculation mismatch")
    header = bytearray(original[:14])
    header[0] = 0xBE
    header[5:9] = index_len.to_bytes(4, "big")
    header[9:13] = data_len.to_bytes(4, "big")
    header[13] = 0xED
    rebuilt = bytes(header) + bytes(index) + bytes(payload)
    parser.parse_wxapkg(rebuilt)
    return rebuilt

def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()

def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--input-zip", required=True, type=Path)
    ap.add_argument("--output-zip", required=True, type=Path)
    ap.add_argument("--patcher", required=True, type=Path)
    ap.add_argument("--parser", required=True, type=Path)
    args = ap.parse_args()
    source, output = args.input_zip.resolve(), args.output_zip.resolve()
    if source == output:
        raise SystemExit("refusing to overwrite original ddz.zip")
    if not source.is_file() or not args.patcher.is_file() or not args.parser.is_file():
        raise SystemExit("input ZIP, patcher or parser not found")
    parser = load_parser(args.parser)
    with zipfile.ZipFile(source, "r") as zin:
        bad = zin.testzip()
        if bad:
            raise SystemExit(f"outer ZIP CRC failure: {bad}")
        zip_names = zin.namelist()
        if zip_names.count(TARGET_PACKAGE) != 1:
            raise SystemExit(f"expected one target package; found {zip_names.count(TARGET_PACKAGE)}")
        originals, member_maps = {}, {}
        for name in zip_names:
            if name.lower().endswith(".wxapkg"):
                raw = zin.read(name)
                originals[name] = raw
                member_maps[name], _ = split_package(raw, parser)
        if TARGET_MEMBER not in member_maps[TARGET_PACKAGE]:
            raise SystemExit(f"target member missing: {TARGET_MEMBER}")
        if len(member_maps[TARGET_PACKAGE]) != 1:
            raise SystemExit("target package has unexpected member count; refusing automatic patch")
        original_js = member_maps[TARGET_PACKAGE][TARGET_MEMBER]
        with tempfile.TemporaryDirectory(prefix="ddz_stage205_") as tmp:
            tmp = Path(tmp)
            src, patched_path = tmp / "game.js", tmp / "patched.js"
            src.write_bytes(original_js)
            proc = subprocess.run([sys.executable, str(args.patcher), "--source", str(src),
                                   "--output", str(patched_path)], capture_output=True, text=True)
            if proc.returncode:
                raise SystemExit("capture patch failed:\n" + proc.stdout + proc.stderr)
            patched_js = patched_path.read_bytes()
        if patched_js == original_js:
            raise SystemExit("patcher output is byte-identical to original")
        member_maps[TARGET_PACKAGE][TARGET_MEMBER] = patched_js
        rebuilt = {}
        for name, raw in originals.items():
            rebuilt[name] = pack_package(raw, member_maps[name], parser) if name == TARGET_PACKAGE else raw
        for name, raw in originals.items():
            if name != TARGET_PACKAGE and rebuilt[name] != raw:
                raise SystemExit(f"unexpected changed WXAPKG: {name}")
        checked_members, checked_info = split_package(rebuilt[TARGET_PACKAGE], parser)
        if checked_members[TARGET_MEMBER] != patched_js:
            raise SystemExit("repacked GameBase JS mismatch")
        output.parent.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(output, "w") as zout:
            zout.comment = zin.comment
            for info in zin.infolist():
                body = zin.read(info.filename)
                if info.filename in rebuilt:
                    body = rebuilt[info.filename]
                zout.writestr(info, body)
    with zipfile.ZipFile(output) as check:
        if check.testzip():
            raise SystemExit("output ZIP CRC failed")
        if check.namelist() != zip_names:
            raise SystemExit("outer ZIP member sequence changed")
        for name in rebuilt:
            if check.read(name) != rebuilt[name]:
                raise SystemExit(f"outer ZIP content mismatch: {name}")
    result = {
        "status": "verified_test_package",
        "source_zip_sha256": sha(source.read_bytes()),
        "output_zip_sha256": sha(output.read_bytes()),
        "packages_validated": len(originals),
        "packages_modified": [TARGET_PACKAGE],
        "target_member": TARGET_MEMBER,
        "target_original_bytes": len(original_js),
        "target_patched_bytes": len(patched_js),
        "target_original_sha256": sha(original_js),
        "target_patched_sha256": sha(patched_js),
        "target_wxapkg_bytes_after": len(rebuilt[TARGET_PACKAGE]),
        "target_wxapkg_member_count": checked_info["member_count"],
        "all_non_target_wxapkgs_byte_identical": True,
        "outer_zip_crc": "passed",
        "source_overwritten": False,
        "runtime_capture_executed": False,
        "notice": "Test-only instrumented package; it has not been executed in WeChat."
    }
    report_path = output.with_suffix(output.suffix + ".verification.json")
    report_path.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
