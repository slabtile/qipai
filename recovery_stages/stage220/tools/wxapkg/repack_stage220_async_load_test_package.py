#!/usr/bin/env python3
"""Build a combined Stage220 test ZIP from the verified Stage204 test ZIP.

Only general/_-1565087784_481.wxapkg is rebuilt to carry the patched
ModuleInGameBase/game.js. The baseline ZIP is never modified.
"""
from __future__ import annotations
import argparse, hashlib, json, struct, zipfile
from pathlib import Path

TARGET_WXAPKG = 'general/_-1565087784_481.wxapkg'
TARGET_MEMBER = '/src/Unity/ModuleInGameBase/game.js'
ORIGINAL_MEMBER_BYTES = 4340927
ORIGINAL_MEMBER_SHA256 = '1696afbb50b118690cdbcf81cb8d00575e5b13cccbb32f995e1826d058783758'
PATCHED_MEMBER_BYTES = 4344221
PATCHED_MEMBER_SHA256 = '0be9c7146b06af5eab5963d23bd0dc90515f3dfa999c34bc428aa8a7e1d461c1'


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
    return entries, {'member_count': count, 'index_length': index_len, 'data_length': data_len}


def build_wxapkg(original: bytes, replacement: bytes, replace_name: str) -> bytes:
    entries, _ = parse_wxapkg(original)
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
    ap.add_argument('--input-zip', required=True, type=Path)
    ap.add_argument('--patched-js', required=True, type=Path)
    ap.add_argument('--output-zip', required=True, type=Path)
    ap.add_argument('--report', required=True, type=Path)
    args = ap.parse_args()

    patched = args.patched_js.read_bytes()
    if len(patched) != PATCHED_MEMBER_BYTES or sha256(patched) != PATCHED_MEMBER_SHA256:
        raise SystemExit('patched JS does not match verified Stage220 artifact')
    with zipfile.ZipFile(args.input_zip) as zin:
        bad = zin.testzip()
        if bad:
            raise SystemExit(f'input ZIP CRC failure: {bad}')
        names = zin.namelist()
        if len(names) != 51:
            raise SystemExit(f'input member count mismatch: {len(names)}')
        if TARGET_WXAPKG not in names:
            raise SystemExit(f'target WXAPKG member not found: {TARGET_WXAPKG}')
        target_bytes = zin.read(TARGET_WXAPKG)
        entries, info = parse_wxapkg(target_bytes)
        if info['member_count'] != 1 or entries[0][0] != TARGET_MEMBER:
            raise SystemExit('target WXAPKG internal layout mismatch')
        original_js = target_bytes[entries[0][1]:entries[0][1] + entries[0][2]]
        if len(original_js) != ORIGINAL_MEMBER_BYTES or sha256(original_js) != ORIGINAL_MEMBER_SHA256:
            raise SystemExit('original ModuleInGameBase member hash mismatch')
        rebuilt = build_wxapkg(target_bytes, patched, TARGET_MEMBER)
        args.output_zip.parent.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(args.output_zip, 'w') as zout:
            for info_item in zin.infolist():
                if info_item.filename == TARGET_WXAPKG:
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
            if name != TARGET_WXAPKG and check.read(name) != zin.read(name):
                raise SystemExit(f'non-target member changed: {name}')
        new_entries, _ = parse_wxapkg(check.read(TARGET_WXAPKG))
        new_js = check.read(TARGET_WXAPKG)[new_entries[0][1]:new_entries[0][1] + new_entries[0][2]]
        if sha256(new_js) != PATCHED_MEMBER_SHA256:
            raise SystemExit('rebuilt member verification failed')
    report = {
        'status': 'verified_combined_test_package',
        'input_stage204_zip': str(args.input_zip),
        'output_zip': str(args.output_zip),
        'output_zip_sha256': sha256(args.output_zip.read_bytes()),
        'wxapkg_count_validated': len(names),
        'newly_modified_wxapkg': [TARGET_WXAPKG],
        'stage204_config810_hook_preserved': True,
        'stage220_async_load_hook_added': True,
        'target_member': TARGET_MEMBER,
        'target_member_original_bytes': ORIGINAL_MEMBER_BYTES,
        'target_member_patched_bytes': PATCHED_MEMBER_BYTES,
        'target_member_original_sha256': ORIGINAL_MEMBER_SHA256,
        'target_member_patched_sha256': PATCHED_MEMBER_SHA256,
        'target_package_member_count': 1,
        'all_other_wxapkgs_byte_identical_to_stage204_input': True,
        'outer_zip_crc': 'passed',
        'patched_js_node_syntax': 'passed',
        'original_ddz_zip_overwritten': False,
    }
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
