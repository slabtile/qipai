#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Stage222 runtime capture validator, normalizer and dedup exporter.

Stage222 captures are produced later by a runtime observer; this tool does
NOT produce or claim any real runtime data. It validates capture JSON files,
checks Stage221-analyzer compatibility, computes canonical payload hashes and
exports a deduplicated dataset.

Usage:
  python stage222_capture_validator.py --input a.json b.json \
      --out-export export.json --out-report report.json
"""
from __future__ import annotations

import argparse
import datetime as _dt
import hashlib
import json
import re
import sys
from pathlib import Path

SCHEMA_VERSION = "stage222.capture.v1"
CAPTURE_TYPE = "AsyncLoadEventHook.SetLoadDefs"
OBSERVER_TECHNIQUES = (
    "lsposed_java_v8_prelude_wrapper",
    "frida_v8_native_hook",
    "devtools_inspector",
    "unknown",
)
DATA_ORIGINS = ("wechat_runtime", "synthetic_fixture")

CORE_REQUIRED = [
    "stage",
    "capture_type",
    "captured_at",
    "async_load_mode",
    "event_id_begin",
    "event_id_end",
    "dependent_on_events_parameter",
    "async_load_definition_count",
    "async_load_definitions",
    "generated_split_map_count",
    "generated_split_map",
]

STAGE222_REQUIRED = [
    "schema_version",
    "capture_id",
    "invocation_index",
    "capture_source",
    "data_origin",
    "observer",
]

PAYLOAD_FIELDS = [
    "async_load_mode",
    "event_id_begin",
    "event_id_end",
    "dependent_on_events_parameter",
    "async_load_definitions",
    "generated_split_map",
]


def _is_int(v) -> bool:
    return isinstance(v, int) and not isinstance(v, bool)


def _is_id_or_none(v) -> bool:
    return v is None or _is_int(v) or isinstance(v, str)


def _canonical(obj) -> str:
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def canonical_payload(rec: dict) -> dict:
    """Stage220-compatible core payload used for payload hashing."""
    return {k: rec.get(k) for k in PAYLOAD_FIELDS}


def compute_payload_sha256(rec: dict) -> str:
    return hashlib.sha256(_canonical(canonical_payload(rec)).encode("utf-8")).hexdigest()


def _binding(rec: dict) -> dict:
    proc = rec.get("process") or {}
    return {
        "appid": proc.get("appid"),
        "wxapkg_version": proc.get("wxapkg_version"),
        "module_js_sha256": proc.get("module_js_sha256"),
    }


def compute_dedup_key(rec: dict) -> str:
    material = {
        "binding": _binding(rec),
        "payload_sha256": compute_payload_sha256(rec),
    }
    return hashlib.sha256(_canonical(material).encode("utf-8")).hexdigest()


def is_stage221_compatible(rec: dict) -> bool:
    """Mirror of the Stage221 analyzer guard (analyze_stage220_async_load_capture.py)."""
    return rec.get("stage") == 220 or rec.get("capture_type") == CAPTURE_TYPE


def validate_record(rec: dict) -> list:
    """Return a list of error strings (empty means valid)."""
    errors = []
    if not isinstance(rec, dict):
        return ["record is not a JSON object"]
    for k in CORE_REQUIRED:
        if k not in rec:
            errors.append("missing required field: %s" % k)
    if rec.get("stage") not in (220, 222):
        errors.append("stage must be 220 or 222, got %r" % (rec.get("stage"),))
    if rec.get("capture_type") != CAPTURE_TYPE:
        errors.append("capture_type must be %r" % CAPTURE_TYPE)
    if not isinstance(rec.get("captured_at"), str) or not rec.get("captured_at"):
        errors.append("captured_at must be a non-empty string")
    if not isinstance(rec.get("async_load_mode"), bool):
        errors.append("async_load_mode must be boolean")
    for k in ("event_id_begin", "event_id_end"):
        if k in rec and not _is_id_or_none(rec.get(k)):
            errors.append("%s must be integer/string/null" % k)
    b, e = rec.get("event_id_begin"), rec.get("event_id_end")
    if _is_int(b) and _is_int(e) and b > e:
        errors.append("event_id_begin > event_id_end")
    dep = rec.get("dependent_on_events_parameter")
    if not isinstance(dep, list):
        errors.append("dependent_on_events_parameter must be array")
    else:
        for i, x in enumerate(dep):
            if not (x is None or isinstance(x, (int, str, bool))):
                errors.append("dependent_on_events_parameter[%d] must be scalar" % i)
    defs = rec.get("async_load_definitions")
    if not isinstance(defs, list):
        errors.append("async_load_definitions must be array")
    else:
        if rec.get("async_load_definition_count") != len(defs):
            errors.append("async_load_definition_count (%r) != len(async_load_definitions) (%d)"
                          % (rec.get("async_load_definition_count"), len(defs)))
        for i, d in enumerate(defs):
            if not isinstance(d, dict):
                errors.append("async_load_definitions[%d] must be object" % i)
                continue
            for k in ("index", "kind", "dependent_on_events"):
                if k not in d:
                    errors.append("async_load_definitions[%d] missing %s" % (i, k))
            if "index" in d and not _is_int(d["index"]):
                errors.append("async_load_definitions[%d].index must be int" % i)
            if "dependent_on_events" in d and not isinstance(d["dependent_on_events"], list):
                errors.append("async_load_definitions[%d].dependent_on_events must be array" % i)
    splits = rec.get("generated_split_map")
    if not isinstance(splits, list):
        errors.append("generated_split_map must be array")
    else:
        if rec.get("generated_split_map_count") != len(splits):
            errors.append("generated_split_map_count (%r) != len(generated_split_map) (%d)"
                          % (rec.get("generated_split_map_count"), len(splits)))
        seen_src = set()
        for i, s in enumerate(splits):
            if not isinstance(s, dict):
                errors.append("generated_split_map[%d] must be object" % i)
                continue
            for k in ("source_event_id", "generated_event_id", "resource_count", "resources"):
                if k not in s:
                    errors.append("generated_split_map[%d] missing %s" % (i, k))
            src = s.get("source_event_id")
            if isinstance(src, (int, str)):
                key = str(src)
                if key in seen_src:
                    errors.append("generated_split_map has duplicate source_event_id %r" % (src,))
                seen_src.add(key)
            if "resource_count" in s and not _is_int(s["resource_count"]):
                errors.append("generated_split_map[%d].resource_count must be int" % i)

    if rec.get("stage") == 222:
        for k in STAGE222_REQUIRED:
            if k not in rec:
                errors.append("stage222 record missing extension field: %s" % k)
        if rec.get("schema_version") not in (None, SCHEMA_VERSION):
            errors.append("schema_version must be %r" % SCHEMA_VERSION)
        if "invocation_index" in rec and not (_is_int(rec["invocation_index"]) and rec["invocation_index"] >= 1):
            errors.append("invocation_index must be integer >= 1")
        if rec.get("data_origin") not in (None,) + DATA_ORIGINS:
            errors.append("data_origin must be one of %s" % (DATA_ORIGINS,))
        obs = rec.get("observer")
        if isinstance(obs, dict):
            if obs.get("technique") not in OBSERVER_TECHNIQUES:
                errors.append("observer.technique must be one of %s" % (OBSERVER_TECHNIQUES,))
            if not isinstance(obs.get("technique_verified"), bool):
                errors.append("observer.technique_verified must be boolean")
            if obs.get("wrapper_calls_original") is not True:
                errors.append("observer.wrapper_calls_original must be true (passthrough required)")
            if obs.get("modifies_arguments") is not False:
                errors.append("observer.modifies_arguments must be false (lossless requirement)")
            if obs.get("modifies_return_value") is not False:
                errors.append("observer.modifies_return_value must be false (lossless requirement)")
        elif "observer" in rec:
            errors.append("observer must be object")
        if rec.get("synthetic") is True and rec.get("data_origin") != "synthetic_fixture":
            errors.append("synthetic=true requires data_origin=synthetic_fixture")
        if rec.get("data_origin") == "wechat_runtime" and rec.get("synthetic") is True:
            errors.append("data_origin=wechat_runtime conflicts with synthetic=true")
    if "payload_sha256" in rec and rec["payload_sha256"] != compute_payload_sha256(rec):
        errors.append("payload_sha256 mismatch (record was altered after stamping)")
    if "dedup_key" in rec and rec["dedup_key"] != compute_dedup_key(rec):
        errors.append("dedup_key mismatch (record was altered after stamping)")
    return errors


def warnings_for(rec: dict) -> list:
    warns = []
    splits = rec.get("generated_split_map") or []
    for i, s in enumerate(splits):
        if isinstance(s, dict) and isinstance(s.get("resources"), list) and _is_int(s.get("resource_count")):
            if s["resource_count"] != len(s["resources"]):
                warns.append("generated_split_map[%d].resource_count != len(resources)" % i)
    if rec.get("truncated") is True:
        warns.append("record flagged truncated=true; payload is not lossless")
    if not is_stage221_compatible(rec):
        warns.append("record is not Stage221-analyzer compatible")
    return warns


def normalize_record(rec: dict) -> dict:
    """Return a copy with counts recomputed and hashes stamped (no semantics changed)."""
    out = json.loads(json.dumps(rec, ensure_ascii=False))
    if isinstance(out.get("async_load_definitions"), list):
        out["async_load_definition_count"] = len(out["async_load_definitions"])
    if isinstance(out.get("generated_split_map"), list):
        out["generated_split_map_count"] = len(out["generated_split_map"])
    if out.get("stage") == 222:
        out.setdefault("schema_version", SCHEMA_VERSION)
    out["payload_sha256"] = compute_payload_sha256(out)
    out["dedup_key"] = compute_dedup_key(out)
    return out


def dedup_records(records: list) -> dict:
    """Deduplicate valid records by dedup_key while keeping every invocation."""
    unique = []
    by_key = {}
    duplicates = []
    invocation_payloads = {}
    for idx, rec in enumerate(records):
        key = rec.get("dedup_key") or compute_dedup_key(rec)
        payload = rec.get("payload_sha256") or compute_payload_sha256(rec)
        inv = rec.get("invocation_index")
        if inv is not None:
            prev = invocation_payloads.get(inv)
            if prev is not None and prev != key:
                duplicates.append({
                    "kind": "invocation_index_reused_with_different_payload",
                    "invocation_index": inv,
                    "capture_id": rec.get("capture_id"),
                    "existing_dedup_key": prev,
                    "new_dedup_key": key,
                })
            invocation_payloads.setdefault(inv, key)
        if key in by_key:
            entry = by_key[key]
            entry["seen_count"] += 1
            if inv is not None:
                entry["invocation_indices"].append(inv)
            duplicates.append({
                "kind": "duplicate_payload",
                "capture_id": rec.get("capture_id"),
                "invocation_index": inv,
                "duplicate_of": entry["first_capture_id"],
                "dedup_key": key,
                "payload_sha256": payload,
            })
            continue
        entry = {
            "dedup_key": key,
            "payload_sha256": payload,
            "first_capture_id": rec.get("capture_id"),
            "seen_count": 1,
            "invocation_indices": [inv] if inv is not None else [],
            "data_origin": rec.get("data_origin"),
            "capture": rec,
        }
        by_key[key] = entry
        unique.append(entry)
    origin_summary = {}
    for rec in records:
        o = rec.get("data_origin") or "unspecified"
        origin_summary[o] = origin_summary.get(o, 0) + 1
    real_count = sum(1 for r in records if r.get("data_origin") == "wechat_runtime" and r.get("synthetic") is not True)
    return {
        "schema": "stage222.dedup_export.v1",
        "stage": 222,
        "generated_at_utc": _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "records_total": len(records),
        "unique_payload_count": len(unique),
        "duplicate_record_count": len([d for d in duplicates if d["kind"] == "duplicate_payload"]),
        "unique_captures": unique,
        "duplicates": duplicates,
        "data_origin_summary": origin_summary,
        "contains_real_runtime_data": real_count > 0,
        "real_runtime_record_count": real_count,
    }


def load_records(path: Path) -> list:
    obj = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(obj, list):
        return obj
    if isinstance(obj, dict) and isinstance(obj.get("captures"), list):
        return obj["captures"]
    if isinstance(obj, dict) and isinstance(obj.get("unique_captures"), list):
        return [e["capture"] for e in obj["unique_captures"] if isinstance(e, dict) and "capture" in e]
    return [obj]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--input", type=Path, nargs="+", required=True)
    ap.add_argument("--out-export", type=Path, default=None)
    ap.add_argument("--out-report", type=Path, default=None)
    args = ap.parse_args()

    records = []
    for p in args.input:
        records.extend(load_records(p))

    report_records = []
    valid_records = []
    for i, rec in enumerate(records):
        errs = validate_record(rec)
        warns = warnings_for(rec) if not errs else []
        compat = is_stage221_compatible(rec) if isinstance(rec, dict) else False
        report_records.append({
            "input_index": i,
            "capture_id": rec.get("capture_id") if isinstance(rec, dict) else None,
            "invocation_index": rec.get("invocation_index") if isinstance(rec, dict) else None,
            "stage221_compatible": compat,
            "errors": errs,
            "warnings": warns,
        })
        if not errs:
            valid_records.append(rec)

    export = dedup_records(valid_records)
    report = {
        "schema": "stage222.capture_validation_report.v1",
        "stage": 222,
        "generated_at_utc": _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "inputs": [str(p) for p in args.input],
        "records_total": len(records),
        "valid_records": len(valid_records),
        "invalid_records": len(records) - len(valid_records),
        "stage221_compatible_records": sum(1 for r in report_records if r["stage221_compatible"]),
        "records": report_records,
    }
    if args.out_report:
        args.out_report.parent.mkdir(parents=True, exist_ok=True)
        args.out_report.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    if args.out_export:
        args.out_export.parent.mkdir(parents=True, exist_ok=True)
        args.out_export.write_text(json.dumps(export, ensure_ascii=False, indent=2), encoding="utf-8")
    ok = report["invalid_records"] == 0 and report["stage221_compatible_records"] == len(records)
    print("records=%d valid=%d invalid=%d stage221_compatible=%d unique_payloads=%d duplicates=%d real_runtime=%d" % (
        report["records_total"], report["valid_records"], report["invalid_records"],
        report["stage221_compatible_records"], export["unique_payload_count"],
        export["duplicate_record_count"], export["real_runtime_record_count"]))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
