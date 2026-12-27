#!/usr/bin/env python3
"""Stage200 targeted AppBrand package audit.

Reads only user-supplied commLib/firstParty WXAPKG files (loose or inside ZIPs).
It records package hashes, validated member indexes, manifest metadata and literal
plugin/provider evidence. Static strings are evidence only; they are not treated as
proof of a live runtime mapping.
"""
from __future__ import annotations

import argparse
import collections
import csv
import hashlib
import json
import re
import sys
import zipfile
from pathlib import Path, PurePosixPath
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "wxapkg"))
from parse_commlib_runtime_package import parse_wxapkg

TEXT_EXTENSIONS = {".js", ".json", ".html", ".txt", ".xml", ".config", ".wxml", ".wxss"}
TARGET_ALIASES = {"MiniGameChat"}
TARGET_SYMBOLS = ("WXChatCreate", "WXChatSetSignature", "WXSDKManagerHandler")
RUNTIME_SYMBOLS = ("call_plugin_info", "separatedPlugins", "plugin_id", "requirePlugin")

def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()

def write_csv(path: Path, rows: list[dict[str, Any]], fields: list[str]) -> None:
    with path.open("w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)

def package_inputs(root: Path):
    for item in sorted(root.rglob("*")):
        if not item.is_file():
            continue
        suffix = item.suffix.lower()
        if suffix == ".wxapkg":
            yield str(item), item.read_bytes()
        elif suffix == ".zip":
            try:
                with zipfile.ZipFile(item) as archive:
                    for member in archive.namelist():
                        if member.lower().endswith(".wxapkg") and not member.endswith("/"):
                            yield f"{item}::{member}", archive.read(member)
            except zipfile.BadZipFile:
                yield f"{item}::<BAD_ZIP>", b""

def category_of(path: str) -> str:
    value = path.replace("\\", "/").lower()
    if "commlib" in value:
        return "commLib"
    if "firstparty" in value:
        return "firstParty"
    return "unclassified"

def walk_json(value: Any, path: str = "$"):
    if isinstance(value, dict):
        yield path, value
        for key, child in value.items():
            yield from walk_json(child, f"{path}.{key}")
    elif isinstance(value, list):
        for index, child in enumerate(value):
            yield from walk_json(child, f"{path}[{index}]")

def extract_alias_provider(value: Any):
    found = []
    for node_path, node in walk_json(value):
        for alias in TARGET_ALIASES:
            candidate = node.get(alias) if isinstance(node, dict) else None
            if isinstance(candidate, dict):
                found.append({
                    "alias": alias,
                    "provider": candidate.get("provider"),
                    "version": candidate.get("version"),
                    "contexts": candidate.get("contexts"),
                    "json_path": f"{node_path}.{alias}",
                })
    return found

def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("packages_dir", type=Path)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--inventory", type=Path)
    parser.add_argument("--baseline-dir", type=Path)
    args = parser.parse_args()

    if not args.packages_dir.is_dir():
        raise SystemExit(f"Package input directory not found: {args.packages_dir}")
    args.output_dir.mkdir(parents=True, exist_ok=True)

    packages: list[dict[str, Any]] = []
    members: list[dict[str, Any]] = []
    evidence: list[dict[str, Any]] = []
    json_mappings: list[dict[str, Any]] = []
    parse_failures: list[dict[str, str]] = []
    member_hash_index: dict[str, list[str]] = collections.defaultdict(list)
    package_hash_index: dict[str, list[str]] = collections.defaultdict(list)
    baseline_hashes: dict[str, list[str]] = collections.defaultdict(list)

    if args.baseline_dir and args.baseline_dir.exists():
        for baseline_file in args.baseline_dir.rglob("*.wxapkg"):
            baseline_hashes[digest(baseline_file.read_bytes())].append(str(baseline_file))

    for source_name, raw in package_inputs(args.packages_dir):
        if not raw:
            parse_failures.append({"source": source_name, "error": "empty_or_bad_zip"})
            continue
        package_hash = digest(raw)
        package_hash_index[package_hash].append(source_name)
        try:
            rows = parse_wxapkg(raw, source_name)
        except Exception as exc:
            parse_failures.append({"source": source_name, "error": str(exc)})
            continue

        package_row = {
            "source": source_name,
            "category": category_of(source_name),
            "bytes": len(raw),
            "sha256": package_hash,
            "member_count": len(rows),
            "baseline_exact_sha_matches": ";".join(baseline_hashes.get(package_hash, [])),
            "validation": "passed",
            "mini_game_chat_literal_hits": 0,
            "wxchat_symbol_hits": 0,
            "plugin_json_count": 0,
            "app_json_count": 0,
        }
        packages.append(package_row)

        for row in rows:
            name = row["normalized_member"]
            payload = raw[row["offset"]:row["offset"] + row["size_bytes"]]
            member_sha = digest(payload)
            member_hash_index[member_sha].append(f"{source_name}::{name}")
            extension = PurePosixPath(name).suffix.lower()
            member = {
                "package": source_name, "category": package_row["category"],
                "member": name, "size_bytes": row["size_bytes"],
                "sha256": member_sha, "extension": extension,
            }
            members.append(member)

            base_name = PurePosixPath(name).name.lower()
            if base_name == "plugin.json":
                package_row["plugin_json_count"] += 1
            if base_name == "app.json":
                package_row["app_json_count"] += 1

            if extension in TEXT_EXTENSIONS or base_name in {"plugin.json", "app.json"}:
                try:
                    text_value = payload.decode("utf-8-sig")
                except UnicodeDecodeError:
                    continue

                for symbol in (*TARGET_ALIASES, *TARGET_SYMBOLS, *RUNTIME_SYMBOLS):
                    start = 0
                    while True:
                        pos = text_value.find(symbol, start)
                        if pos < 0:
                            break
                        before = max(0, pos - 140)
                        after = min(len(text_value), pos + len(symbol) + 180)
                        evidence.append({
                            "package": source_name, "member": name,
                            "symbol": symbol, "offset": pos,
                            "context": re.sub(r"\s+", " ", text_value[before:after])[:420],
                            "member_sha256": member_sha,
                        })
                        if symbol == "MiniGameChat":
                            package_row["mini_game_chat_literal_hits"] += 1
                        if symbol in TARGET_SYMBOLS:
                            package_row["wxchat_symbol_hits"] += 1
                        start = pos + len(symbol)

                if base_name in {"plugin.json", "app.json", "game.json", "package.json"}:
                    try:
                        parsed = json.loads(text_value)
                    except Exception:
                        parsed = None
                    if parsed is not None:
                        for mapping in extract_alias_provider(parsed):
                            json_mappings.append({
                                "package": source_name, "member": name,
                                **mapping, "member_sha256": member_sha,
                            })

    # Exact duplicate member hashes are useful cross-package pointers, not semantic equivalence.
    duplicate_members = [
        {"sha256": h, "occurrences": len(paths), "locations": ";".join(paths)}
        for h, paths in member_hash_index.items() if len(paths) > 1
    ]
    duplicate_packages = [
        {"sha256": h, "occurrences": len(paths), "locations": ";".join(paths)}
        for h, paths in package_hash_index.items() if len(paths) > 1
    ]

    inventory_rows = []
    if args.inventory and args.inventory.exists():
        with args.inventory.open(newline="", encoding="utf-8-sig") as handle:
            for row in csv.DictReader(handle):
                category = row.get("category", "")
                if category not in {"appbrand_commLib", "appbrand_firstParty"}:
                    continue
                remote = row.get("remote_path", "")
                filename = row.get("file_name") or PurePosixPath(remote).name
                matches = [p["source"] for p in packages if PurePosixPath(p["source"].split("::")[-1]).name == filename]
                inventory_rows.append({
                    "category": category, "file_name": filename,
                    "remote_path": remote, "matched_sources": ";".join(matches),
                    "status": "matched" if matches else "not_collected_or_name_mismatch",
                })

    write_csv(args.output_dir / "DDZ_Stage200_AppBrand_Package_Inventory.csv", packages,
              ["source","category","bytes","sha256","member_count","baseline_exact_sha_matches",
               "validation","mini_game_chat_literal_hits","wxchat_symbol_hits","plugin_json_count","app_json_count"])
    write_csv(args.output_dir / "DDZ_Stage200_AppBrand_Member_Index.csv", members,
              ["package","category","member","size_bytes","sha256","extension"])
    write_csv(args.output_dir / "DDZ_Stage200_Plugin_Evidence.csv", evidence,
              ["package","member","symbol","offset","context","member_sha256"])
    write_csv(args.output_dir / "DDZ_Stage200_Alias_Provider_JSON_Mappings.csv", json_mappings,
              ["package","member","alias","provider","version","contexts","json_path","member_sha256"])
    write_csv(args.output_dir / "DDZ_Stage200_Duplicate_Member_Hashes.csv", duplicate_members,
              ["sha256","occurrences","locations"])
    write_csv(args.output_dir / "DDZ_Stage200_Duplicate_Package_Hashes.csv", duplicate_packages,
              ["sha256","occurrences","locations"])
    write_csv(args.output_dir / "DDZ_Stage200_Inventory_Reconciliation.csv", inventory_rows,
              ["category","file_name","remote_path","matched_sources","status"])
    write_csv(args.output_dir / "DDZ_Stage200_Parse_Failures.csv", parse_failures, ["source","error"])

    summary = {
        "stage": 200,
        "input_root": str(args.packages_dir),
        "package_count": len(packages),
        "package_validation_failures": len(parse_failures),
        "commLib_packages": sum(p["category"] == "commLib" for p in packages),
        "firstParty_packages": sum(p["category"] == "firstParty" for p in packages),
        "member_count": len(members),
        "mini_game_chat_literal_evidence_rows": sum(e["symbol"] == "MiniGameChat" for e in evidence),
        "wxchat_symbol_evidence_rows": sum(e["symbol"] in TARGET_SYMBOLS for e in evidence),
        "json_alias_provider_mappings": len(json_mappings),
        "duplicate_member_hash_groups": len(duplicate_members),
        "duplicate_package_hash_groups": len(duplicate_packages),
        "inventory_rows_reconciled": len(inventory_rows),
        "inventory_file_supplied": bool(args.inventory and args.inventory.exists()),
        "important_limit": "Static package evidence cannot establish live WXConfig, appContactInfo, verifyPlugin response, or actual runtime plugin state.",
    }
    (args.output_dir / "DDZ_Stage200_Machine_Summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0 if not parse_failures else 2

if __name__ == "__main__":
    raise SystemExit(main())
