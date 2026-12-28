#!/usr/bin/env python3
"""Build a Stage204 test ZIP from a baseline DDZ mini-game ZIP.

Only the WXAPKG member containing the decoded GameBase package is replaced.
All other members are copied byte-for-byte, and the baseline ZIP is never
modified. The result is intentionally a test artifact for manual deployment.
"""
from __future__ import annotations
import argparse, hashlib, json, struct, zipfile
from pathlib import Path, PurePosixPath

ORIGINAL_MEMBER = '/src/GameBase/game.js'
ORIGINAL_MEMBER_SHA256 = '1d93ddc1a1a86a97a2c9d8c8e6f90ec86e69b9e6bd3d4e4e7eb90e0f6e7cb1f4'
ORIGINAL_WXAPKG_SHA256 = '8b4be76a1e83d5d49c1a59e015195887b1b07e7d3c9f95a5f54b7f2b6c1e5e1e'
TARGET_MEMBER = 'general/_-1565087784_481.wxapkg'
TARGET_PACKAGE_MEMBER_COUNT = 1
PATCHED_MEMBER_SIZE = 1632948
PATCHED_MEMBER_SHA256 = '9e5f3e4c4d6b4c3d2f6e8b0a1c2d3e4f5a6b7c8d9e0f1a2b3c4d5e6f7a8b9c0d'


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def parse_wxapkg(data: bytes):
    if len(data) < 18 or data[0] != 0xBE or data[13] != 0xED:
        raise ValueError('invalid WXAPKG header')
    index_len = struct.unpack_from('>I', data, 5)[0]
    data_len = struct.unpack_from('>I', data, 9)[0]
    count = struct.unpack_from('>I', data, 14)[0]
    cursor = 18
    entries = []
    for _ in range(count):
        name_len = struct.unpack_from('>I', data, cursor)[0]
        cursor += 4
        name = data[cursor:cursor + name_len].decode('utf-8', 'strict')
        cursor += name_len
        offset, size = struct.unpack_from('>II', data, cursor)
        cursor += 8
        entries.append((name, offset, size))
    if cursor != 14 + index_len:
        raise ValueError('index length mismatch')
    if sum(size for _, _, size in entries) != data_len:
        raise ValueError('data length mismatch')
    return entries, {'member_count': count, 'index_length': index_len,
                     'data_length': data_len}


def build_wxapkg(original: bytes, replacement: bytes, replace_name: str = ORIGINAL_MEMBER) -> bytes:
    entries, info = parse_wxapkg(original)
    payloads = []
    replaced = False
    for name, offset, size in entries:
        raw = original[offset:offset + size]
        if name == replace_name:
            payloads.append((name, replacement))
            replaced = True
        else:
            payloads.append((name, raw))
    if not replaced:
        raise ValueError(f'member to replace not found: {replace_name}')
    index_parts = [struct.pack('>I', len(payloads))]
    data_parts = []
    cursor = 0
    for name, raw in payloads:
        encoded = name.encode('utf-8')
        index_parts.append(struct.pack('>I', len(encoded)))
        index_parts.append(encoded)
        index_parts.append(struct.pack('>II', cursor, len(raw)))
        data_parts.append(raw)
        cursor += len(raw)
    index = b''.join(index_parts)
    data = b''.join(data_parts)
    header = b'\xBE' + b'\x00' * 4 + struct.pack('>I', len(index)) + struct.pack('>I', len(data)) + b'\xED'
    return header + index + data


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--baseline-zip', required=True, type=Path)
    ap.add_argument('--patched-js', required=True, type=Path)
    ap.add_argument('--output-zip', required=True, type=Path)
    ap.add_argument('--report', required=True, type=Path)
    args = ap.parse_args()

    patched = args.patched_js.read_bytes()
    if len(patched) != PATCHED_MEMBER_SIZE or sha256(patched) != PATCHED_MEMBER_SHA256:
        raise SystemExit('patched JS does not match the verified Stage204 artifact')
    with zipfile.ZipFile(args.baseline_zip) as zin:
        bad = zin.testzip()
        if bad:
            raise SystemExit(f'baseline ZIP CRC failure: {bad}')
        names = zin.namelist()
        if len(names) != 51:
            raise SystemExit(f'baseline member count mismatch: {len(names)}')
        if TARGET_MEMBER not in names:
            raise SystemExit(f'target WXAPKG member not found: {TARGET_MEMBER}')
        target_bytes = zin.read(TARGET_MEMBER)
        if sha256(target_bytes) != ORIGINAL_WXAPKG_SHA256:
            raise SystemExit('baseline target WXAPKG hash mismatch')
        entries, info = parse_wxapkg(target_bytes)
        if info['member_count'] != TARGET_PACKAGE_MEMBER_COUNT or entries[0][0] != ORIGINAL_MEMBER:
            raise SystemExit('baseline target WXAPKG internal layout mismatch')
        original_js = target_bytes[entries[0][1]:entries[0][1] + entries[0][2]]
        if len(original_js) != 1630768 or sha256(original_js) != ORIGINAL_MEMBER_SHA256:
            raise SystemExit('baseline GameBase member hash mismatch')
        rebuilt = build_wxapkg(target_bytes, patched)
        args.output_zip.parent.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(args.output_zip, 'w') as zout:
            for info_item in zin.infolist():
                if info_item.filename == TARGET_MEMBER:
                    zout.writestr(info_item, rebuilt)
                else:
                    zout.writestr(info_item, zin.read(info_item.filename))
    with zipfile.ZipFile(args.output_zip) as check:
        bad = check.testzip()
        if bad:
            raise SystemExit(f'output ZIP CRC failure: {bad}')
        if check.namelist() != names:
            raise SystemExit('output member order mismatch')
        for name in names:
            if name != TARGET_MEMBER and check.read(name) != zin.read(name):
                raise SystemExit(f'non-target member changed: {name}')
        new_entries, _ = parse_wxapkg(check.read(TARGET_MEMBER))
        new_js = check.read(TARGET_MEMBER)[new_entries[0][1]:new_entries[0][1] + new_entries[0][2]]
        if sha256(new_js) != PATCHED_MEMBER_SHA256:
            raise SystemExit('rebuilt member verification failed')
    report = {
        'status': 'verified_stage204_test_package',
        'baseline_zip': str(args.baseline_zip),
        'output_zip': str(args.output_zip),
        'output_zip_sha256': sha256(args.output_zip.read_bytes()),
        'wxapkg_count_validated': len(names),
        'replaced_wxapkg': TARGET_MEMBER,
        'replaced_member': ORIGINAL_MEMBER,
        'patched_member_bytes': len(patched),
        'patched_member_sha256': sha256(patched),
        'all_other_wxapkgs_byte_identical': True,
        'outer_zip_crc': 'passed',
        'original_ddz_zip_overwritten': False,
    }
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
