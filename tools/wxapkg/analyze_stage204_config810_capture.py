#!/usr/bin/env python3
"""Extract the ItemID 32014156 record from a captured config-810 JSON."""
from __future__ import annotations
import argparse, json
from pathlib import Path

TARGET_ID = 32014156
FIELDS = ("ItemID", "DecorationItemID")


def contains_id(value, wanted: int) -> bool:
    if isinstance(value, (int, float)):
        return int(value) == wanted
    if isinstance(value, str):
        return any(part.strip().isdigit() and int(part.strip()) == wanted
                   for part in value.split(","))
    if isinstance(value, list):
        return any(contains_id(v, wanted) for v in value)
    return False


def walk(node, path="$"):
    if isinstance(node, dict):
        for key in FIELDS:
            if key in node and contains_id(node[key], TARGET_ID):
                yield {"json_path": path, "matched_field": key,
                       "matched_value": node[key], "record": node}
        for key, value in node.items():
            if isinstance(value, (dict, list)):
                yield from walk(value, f"{path}.{key}")
    elif isinstance(node, list):
        for i, value in enumerate(node):
            if isinstance(value, (dict, list)):
                yield from walk(value, f"{path}[{i}]")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("capture_json", type=Path)
    ap.add_argument("--output", type=Path, default=Path("DDZ_Stage204_Item_32014156.json"))
    args = ap.parse_args()
    data = json.loads(args.capture_json.read_text(encoding="utf-8-sig"))
    hits = list(walk(data))
    dedup = {}
    for hit in hits:
        dedup[(hit["json_path"], hit["matched_field"], str(hit["matched_value"]))] = hit
    hits = list(dedup.values())
    records = []
    for hit in hits:
        r = hit["record"]
        records.append({
            "json_path": hit["json_path"],
            "matched_field": hit["matched_field"],
            "matched_value": hit["matched_value"],
            "ItemID": r.get("ItemID"),
            "DecorationItemID": r.get("DecorationItemID"),
            "Name": r.get("Name") or r.get("name"),
            "PackageFileName": r.get("PackageFileName"),
            "DownloadUrl": r.get("DownloadUrl"),
            "EffectFiles": r.get("EffectFiles"),
            "PreviewVoice": r.get("PreviewVoice"),
            "record": r,
        })
    result = {
        "source_file": str(args.capture_json),
        "target_item_id": TARGET_ID,
        "match_count": len(records),
        "matches": records,
        "status": "matched" if records else "not_found",
        "note": "Multiple records are retained if the dynamic config has multiple groups/versions; do not merge them without ShowVersion and version-range checks."
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: result[k] for k in ("target_item_id", "match_count", "status")}, ensure_ascii=False))
    for r in records:
        print(json.dumps({k:r.get(k) for k in ("json_path","ItemID","DecorationItemID","Name","PackageFileName","DownloadUrl","EffectFiles","PreviewVoice")},ensure_ascii=False))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
