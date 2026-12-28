#!/usr/bin/env python3
"""Build a test-only ddz ZIP with Stage204's config-810 capture hook patched in.

Only general/_1252569603_481.wxapkg :: src/GameBase/game.js is modified.
The input archive is never overwritten. Every WXAPKG is parsed before/after;
unchanged packages and non-target members must remain byte-identical.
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
from pathlib import Path, PurePosixPath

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
    # The shared parser normalizes away a leading virtual-root slash. Keep raw
    # name bytes separately so an unchanged round-trip can remain byte-exact.
    raw_entries = []
    cursor = 18
    count = int.from_bytes(original[14:18], "big")
    for _ in range(count):
        name_len = int.from_bytes(original[cursor:cursor + 4], "big")
        cursor += 4
        raw_name = original[cursor:cursor + name_len]
        cursor += name_len
        offset = int.from_bytes(original[cursor:cursor + 4], "big")
        size = int.from_bytes(original[cursor + 4:cursor + 8], "big")
        cursor += 8
        normalized = raw_name.decode("utf-8", "strict").replace("\\", "/").lstrip("/")
        raw_entries.append((normalized, raw_name))
    original_names = [p.as_posix() for p, _, _ in parsed]
    if set(original_names) != set(members) or len(original_names) != len(members):
        raise ValueError("replacement member set does not exactly match original package")
    if {n for n, _ in raw_entries} != set(original_names):
        raise ValueError("raw index paths do not correspond to parsed member paths")
    raw_name_bytes = dict(raw_entries)
    encoded_names = {name: raw_name_bytes[name] for name in original_names}
    index_length = 4 + sum(4 + len(encoded_names[n]) + 8 for n in original_names)
    data_length = sum(len(members[n]) for n in original_names)
    index_end = 14 + index_length
    cursor = index_end
    index = bytearray()
    index += len(original_names).to_bytes(4, "big")
    payload = bytearray()
    for name in original_names:
        nb = encoded_names[name]
        body = members[name]
        index += len(nb).to_bytes(4, "big") + nb
        index += cursor.to_bytes(4, "big") + len(body).to_bytes(4, "big")
        payload += body
        cursor += len(body)
    if len(index) != index_length or len(payload) != data_length:
        raise AssertionError("internal WXAPKG size calculation mismatch")
    # Preserve magic, package info bytes [1:5], and 0xED marker at byte 13.
    header = bytearray(original[:18])
    header[0] = 0xBE
    header[5:9] = index_length.to_bytes(4, "big")
    header[9:13] = data_length.to_bytes(4, "big")
    header[13] = 0xED
    rebuilt = bytes(header[:14]) + bytes(index) + bytes(payload)
    parser.parse_wxapkg(rebuilt)  # strict post-pack structure check
    return rebuilt


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--input-zip", type=Path, required=True,
                    help="Original ddz.zip containing WXAPKG modules")
    ap.add_argument("--output-zip", type=Path, required=True,
                    help="New test-only ZIP; must differ from input path")
    ap.add_argument("--patcher", type=Path, required=True,
                    help="Stage204 capture_stage204_game_decoration_h5.py")
    ap.add_argument("--parser", type=Path, required=True,
                    help="unpack_wxapkg_for_stage203.py")
    args = ap.parse_args()
    source = args.input_zip.resolve()
    target = args.output_zip.resolve()
    if source == target:
        raise SystemExit("refusing to overwrite original ddz.zip")
    if not source.is_file() or not args.patcher.is_file() or not args.parser.is_file():
        raise SystemExit("input ZIP, patcher or parser not found")
    parser = load_parser(args.parser)
    with zipfile.ZipFile(source, "r") as zin:
        bad = zin.testzip()
        if bad:
            raise SystemExit(f"outer ZIP CRC failure: {bad}")
        names = zin.namelist()
        if names.count(TARGET_PACKAGE) != 1:
            raise SystemExit(f"expected exactly one {TARGET_PACKAGE}; found {names.count(TARGET_PACKAGE)}")
        package_originals = {}
        package_members = {}
        for name in names:
            if not name.lower().endswith(".wxapkg"):
                continue
            raw = zin.read(name)
            members, info = split_package(raw, parser)
            package_originals[name] = raw
            package_members[name] = members
        if TARGET_MEMBER not in package_members[TARGET_PACKAGE]:
            raise SystemExit(f"target member missing: {TARGET_MEMBER}")
        if len(package_members[TARGET_PACKAGE]) != 1:
            raise SystemExit("target package has unexpected member count; refusing automatic patch")
        original_js = package_members[TARGET_PACKAGE][TARGET_MEMBER]
        with tempfile.TemporaryDirectory(prefix="ddz_stage205_") as td:
            td = Path(td)
            src = td / "GameBase" / "game.js"
            out = td / "patched" / "game.js"
            src.parent.mkdir(parents=True, exist_ok=True)
            src.write_bytes(original_js)
            proc = subprocess.run([
                sys.executable, str(args.patcher),
                "--source", str(src), "--output", str(out)
            ], check=False, capture_output=True, text=True)
            if proc.returncode != 0:
                raise SystemExit("Stage204 patcher failed:\n" + proc.stdout + proc.stderr)
            patched_js = out.read_bytes()
            if patched_js == original_js:
                raise SystemExit("patcher output is byte-identical to original source")
            package_members[TARGET_PACKAGE][TARGET_MEMBER] = patched_js
        rebuilt_packages = {}
        for name, raw in package_originals.items():
            if name == TARGET_PACKAGE:
                rebuilt = pack_package(raw, package_members[name], parser)
                rebuilt_packages[name] = rebuilt
            else:
                rebuilt_packages[name] = raw
        # Re-check target package member and all non-target packages byte equality.
        check_members, check_info = split_package(rebuilt_packages[TARGET_PACKAGE], parser)
        if check_members[TARGET_MEMBER] != patched_js:
            raise SystemExit("repacked target member differs from patched JS")
        for name, raw in package_originals.items():
            if name != TARGET_PACKAGE and rebuilt_packages[name] != raw:
                raise SystemExit(f"unexpected changed package: {name}")
        if len(rebuilt_packages) != len(package_originals):
            raise SystemExit("package count changed")
        args.output_zip.parent.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(target, "w") as zout:
            zout.comment = zin.comment
            for info in zin.infolist():
                data = zin.read(info.filename)
                if info.filename in rebuilt_packages:
                    data = rebuilt_packages[info.filename]
                # Preserve ZIP metadata and compression method for every entry.
                zout.writestr(info, data)
    with zipfile.ZipFile(target, "r") as zcheck:
        bad = zcheck.testzip()
        if bad:
            raise SystemExit(f"output ZIP CRC failure: {bad}")
        out_names = zcheck.namelist()
        if out_names != names:
            raise SystemExit("outer ZIP member names/order changed")
        for name in out_names:
            if name in rebuilt_packages and zcheck.read(name) != rebuilt_packages[name]:
                raise SystemExit(f"outer ZIP repack verification mismatch: {name}")
    result = {
        "status": "verified_test_package",
        "source_zip": str(source),
        "output_zip": str(target),
        "source_sha256": sha(source.read_bytes()),
        "output_sha256": sha(target.read_bytes()),
        "packages_validated": len(package_originals),
        "packages_modified": [TARGET_PACKAGE],
        "target_member": TARGET_MEMBER,
        "target_original_bytes": len(original_js),
        "target_patched_bytes": len(patched_js),
        "target_original_sha256": sha(original_js),
        "target_patched_sha256": sha(patched_js),
        "target_wxapkg_bytes_before": len(package_originals[TARGET_PACKAGE]),
        "target_wxapkg_bytes_after": len(rebuilt_packages[TARGET_PACKAGE]),
        "target_wxapkg_member_count": check_info["member_count"],
        "all_non_target_wxapkgs_byte_identical": True,
        "outer_zip_crc": "passed",
        "source_overwritten": False,
        "runtime_capture_executed": False,
        "notice": "This is a test-only instrumented WXAPKG archive. It has not been executed inside WeChat; it is not the original game delivery package."
    }
    report_path = target.with_suffix(target.suffix + ".verification.json")
    report_path.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
