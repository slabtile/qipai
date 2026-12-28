#!/usr/bin/env python3
"""Safely unpack WXAPKG members from a ZIP archive and validate package indexes.

The parser follows the observed WXAPKG layout:
  0xBE magic; big-endian index_length at 5; data_length at 9;
  0xED marker at 13; file count at 14; entries from 18.
The index_length includes the 4-byte file count, hence index_end == 14 + index_length.
"""
from __future__ import annotations
import argparse, csv, json, struct, zipfile
from pathlib import Path, PurePosixPath


def safe_member_path(raw: str) -> PurePosixPath:
    normalized = raw.replace('\\', '/')
    # WXAPKG commonly stores virtual-root paths such as /src/Unity/game.js.
    # Strip that virtual leading slash, but reject traversal and drive prefixes.
    normalized = normalized.lstrip('/')
    p = PurePosixPath(normalized)
    if not normalized or p.is_absolute() or (p.parts and ':' in p.parts[0]) or any(part in ('', '.', '..') for part in p.parts):
        raise ValueError(f'unsafe WXAPKG member path: {raw!r}')
    if not p.parts:
        raise ValueError(f'empty WXAPKG member path: {raw!r}')
    return p


def parse_wxapkg(data: bytes):
    if len(data) < 18 or data[0] != 0xBE or data[13] != 0xED:
        raise ValueError('invalid WXAPKG magic/header')
    index_len = struct.unpack_from('>I', data, 5)[0]
    data_len = struct.unpack_from('>I', data, 9)[0]
    count = struct.unpack_from('>I', data, 14)[0]
    if not 0 < count < 1_000_000:
        raise ValueError(f'implausible WXAPKG member count: {count}')
    cursor = 18
    entries = []
    seen = set()
    for _ in range(count):
        if cursor + 4 > len(data):
            raise ValueError('truncated WXAPKG path length')
        name_len = struct.unpack_from('>I', data, cursor)[0]
        cursor += 4
        if name_len <= 0 or cursor + name_len + 8 > len(data):
            raise ValueError('invalid WXAPKG path length / truncated entry')
        name = data[cursor:cursor + name_len].decode('utf-8', 'strict')
        cursor += name_len
        offset, size = struct.unpack_from('>II', data, cursor)
        cursor += 8
        member = safe_member_path(name)
        key = member.as_posix()
        if key in seen:
            raise ValueError(f'duplicate WXAPKG path: {key}')
        seen.add(key)
        if offset < 14 + index_len or offset + size > len(data):
            raise ValueError(f'WXAPKG member out of range: {key} [{offset}, {offset+size})')
        entries.append((member, offset, size))
    expected_index_end = 14 + index_len
    if cursor != expected_index_end:
        raise ValueError(f'index length mismatch: parsed end={cursor}, expected={expected_index_end}')
    if sum(size for _, _, size in entries) != data_len:
        raise ValueError('data_length does not equal sum of member sizes')
    ordered = sorted(entries, key=lambda x: x[1])
    for left, right in zip(ordered, ordered[1:]):
        if left[1] + left[2] > right[1]:
            raise ValueError(f'overlapping WXAPKG member ranges: {left[0]} / {right[0]}')
    return entries, {'member_count': count, 'index_length': index_len,
                     'data_length': data_len, 'index_end': cursor}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--input-zip', type=Path, required=True,
                    help='ZIP containing .wxapkg packages, e.g. ddz.zip')
    ap.add_argument('--output-dir', type=Path, required=True)
    ap.add_argument('--summary-csv', type=Path, default=None)
    args = ap.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    rows = []
    total_members = 0
    with zipfile.ZipFile(args.input_zip) as archive:
        bad = archive.testzip()
        if bad:
            raise SystemExit(f'outer ZIP CRC failure: {bad}')
        package_names = [n for n in archive.namelist() if n.lower().endswith('.wxapkg')]
        if not package_names:
            raise SystemExit('no .wxapkg members found in input ZIP')
        for package_name in sorted(package_names):
            data = archive.read(package_name)
            entries, info = parse_wxapkg(data)
            package_dir = args.output_dir / Path(package_name).stem
            for rel, offset, size in entries:
                target = package_dir.joinpath(*rel.parts)
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(data[offset:offset + size])
            total_members += len(entries)
            rows.append({
                'package_path': package_name, 'package_bytes': len(data),
                'member_count': info['member_count'], 'index_length': info['index_length'],
                'data_length': info['data_length'], 'index_end': info['index_end'],
                'status': 'ok'
            })
    if args.summary_csv:
        args.summary_csv.parent.mkdir(parents=True, exist_ok=True)
        with args.summary_csv.open('w', newline='', encoding='utf-8-sig') as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0]))
            writer.writeheader(); writer.writerows(rows)
    summary = {'input_zip': str(args.input_zip), 'packages_validated': len(rows),
               'members_extracted': total_members, 'status': 'ok',
               'output_dir': str(args.output_dir)}
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
