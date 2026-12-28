#!/usr/bin/env python3
"""Safely copy a staged recovery import pack into a local qipai git checkout.

The import pack contains recovery_stages/stageNNN trees and docs/*.md.
No repository files are deleted. Identical files are skipped. Conflicting
existing files are reported and cause a non-zero exit unless --overwrite is
explicitly supplied.
"""
from __future__ import annotations
import argparse, hashlib, shutil, sys
from pathlib import Path


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--import-root', type=Path, default=Path(__file__).resolve().parent,
                    help='Root directory of the extracted Stage206-221 import pack')
    ap.add_argument('--repo-root', type=Path, required=True,
                    help='Path to the cloned slabtile/qipai repository')
    ap.add_argument('--dry-run', action='store_true', help='List planned copies without writing')
    ap.add_argument('--overwrite', action='store_true',
                    help='Allow replacing different existing files (not recommended)')
    args = ap.parse_args()
    src_root = args.import_root.resolve()
    repo = args.repo_root.resolve()
    if not (repo / '.git').exists():
        print(f'ERROR: repo-root is not a git checkout: {repo}', file=sys.stderr)
        return 2
    roots = [src_root / 'recovery_stages', src_root / 'docs']
    if not all(p.exists() for p in roots):
        print('ERROR: import pack must contain recovery_stages/ and docs/', file=sys.stderr)
        return 2

    files = []
    for root in roots:
        for p in root.rglob('*'):
            if p.is_file():
                files.append(p)
    copied = skipped = conflicts = 0
    for src in sorted(files):
        rel = src.relative_to(src_root)
        dst = repo / rel
        if dst.exists():
            if dst.is_file() and sha256(dst) == sha256(src):
                skipped += 1
                continue
            conflicts += 1
            if not args.overwrite:
                print(f'CONFLICT (not overwritten): {rel.as_posix()}')
                continue
        if args.dry_run:
            print(f'COPY: {rel.as_posix()} ({src.stat().st_size} bytes)')
        else:
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
            if sha256(dst) != sha256(src):
                print(f'ERROR: post-copy hash mismatch: {rel.as_posix()}', file=sys.stderr)
                return 3
        copied += 1
    print(f'SUMMARY copied={copied} identical_skipped={skipped} conflicts={conflicts} dry_run={args.dry_run}')
    if conflicts and not args.overwrite:
        print('Resolve conflicts or rerun with --overwrite only after reviewing them.', file=sys.stderr)
        return 4
    return 0

if __name__ == '__main__':
    raise SystemExit(main())