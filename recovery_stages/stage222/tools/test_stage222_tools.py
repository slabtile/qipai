#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Self-tests for the Stage222 kit (pure static / synthetic, no device access).

Verifies:
- fixture captures pass / fail validation as designed
- Stage221 analyzer compatibility guard mirror
- canonical payload hash stability and tamper detection
- dedup export behaviour
- CLI exit codes of stage222_capture_validator.py
- invariants of the generated static / runtime evidence JSON files
- schema file consistency with validator constants

Usage:
  python test_stage222_tools.py [--out results.json]
"""
from __future__ import annotations

import argparse
import copy
import datetime as _dt
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

KIT = Path(__file__).resolve().parent.parent
TOOLS = KIT / "tools"
ANALYSIS = KIT / "analysis" / "stage222"
FIXTURES = KIT / "fixtures"

RESULTS = []


def load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, str(path))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


V = load_module("stage222_capture_validator", TOOLS / "stage222_capture_validator.py")


def _load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def _run_cli(args):
    cmd = [sys.executable, str(TOOLS / "stage222_capture_validator.py")] + [str(a) for a in args]
    p = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    return p.returncode, p.stdout.strip()


def test(name):
    def deco(fn):
        try:
            fn()
            RESULTS.append({"name": name, "passed": True})
        except AssertionError as e:
            RESULTS.append({"name": name, "passed": False, "error": str(e)})
        except Exception as e:  # noqa: BLE001
            RESULTS.append({"name": name, "passed": False, "error": "%s: %s" % (type(e).__name__, e)})
        return fn
    return deco


R1 = _load(FIXTURES / "Stage222_Synthetic_Capture.json")
R2 = _load(FIXTURES / "Stage222_Synthetic_Capture_Duplicate.json")
R3 = _load(FIXTURES / "Stage222_Synthetic_Capture_SecondCall.json")
RINV = _load(FIXTURES / "Stage222_Invalid_Capture.json")


@test("fixtures_are_synthetic_and_unverified")
def _():
    for r in (R1, R2, R3, RINV):
        assert r.get("data_origin") == "synthetic_fixture", r.get("capture_id")
        assert r.get("synthetic") is True, r.get("capture_id")
        assert r["observer"]["technique_verified"] is False, r.get("capture_id")


@test("valid_fixtures_pass_validation")
def _():
    for r in (R1, R2, R3):
        errs = V.validate_record(r)
        assert errs == [], "%s: %s" % (r.get("capture_id"), errs)


@test("invalid_fixture_fails_with_expected_reasons")
def _():
    errs = V.validate_record(RINV)
    joined = " | ".join(errs)
    assert "dependent_on_events_parameter must be array" in joined, joined
    assert "modifies_arguments must be false" in joined, joined
    assert "payload_sha256 mismatch" in joined, joined
    assert "dedup_key mismatch" in joined, joined


@test("stage221_compat_mirror")
def _():
    assert V.is_stage221_compatible(R1) is True
    legacy = copy.deepcopy(R1)
    legacy.pop("capture_type", None)
    legacy["stage"] = 221
    assert V.is_stage221_compatible(legacy) is False
    legacy["stage"] = 220
    assert V.is_stage221_compatible(legacy) is True
    no_type = copy.deepcopy(R1)
    no_type.pop("capture_type", None)
    no_type["stage"] = 222
    assert V.is_stage221_compatible(no_type) is False


@test("payload_hash_stable_and_tamper_detected")
def _():
    reordered = json.loads(json.dumps(R1, sort_keys=False))
    reordered = dict(reversed(list(reordered.items())))
    assert V.compute_payload_sha256(reordered) == R1["payload_sha256"]
    assert V.compute_dedup_key(reordered) == R1["dedup_key"]
    tampered = copy.deepcopy(R1)
    tampered["dependent_on_events_parameter"] = list(tampered["dependent_on_events_parameter"]) + [12345]
    errs = V.validate_record(tampered)
    assert any("payload_sha256 mismatch" in e for e in errs), errs
    assert any("dedup_key mismatch" in e for e in errs), errs


@test("normalize_recomputes_counts_and_stamps")
def _():
    rec = copy.deepcopy(R1)
    rec["async_load_definition_count"] = 99
    rec["generated_split_map_count"] = 99
    rec.pop("payload_sha256", None)
    rec.pop("dedup_key", None)
    out = V.normalize_record(rec)
    assert out["async_load_definition_count"] == len(out["async_load_definitions"])
    assert out["generated_split_map_count"] == len(out["generated_split_map"])
    assert V.validate_record(out) == []


@test("dedup_collapses_duplicate_keeps_invocations")
def _():
    ex = V.dedup_records([R1, R2, R3])
    assert ex["records_total"] == 3, ex["records_total"]
    assert ex["unique_payload_count"] == 2, ex["unique_payload_count"]
    assert ex["duplicate_record_count"] == 1, ex["duplicate_record_count"]
    assert ex["contains_real_runtime_data"] is False
    assert ex["real_runtime_record_count"] == 0
    first = ex["unique_captures"][0]
    assert first["first_capture_id"] == R1["capture_id"]
    assert first["seen_count"] == 2
    assert sorted(first["invocation_indices"]) == [1, 2]
    dup = [d for d in ex["duplicates"] if d["kind"] == "duplicate_payload"][0]
    assert dup["capture_id"] == R2["capture_id"]
    assert dup["duplicate_of"] == R1["capture_id"]


@test("dedup_flags_invocation_index_reuse")
def _():
    a = V.normalize_record(copy.deepcopy(R1))
    b = V.normalize_record(copy.deepcopy(R3))
    b["invocation_index"] = a["invocation_index"]
    ex = V.dedup_records([a, b])
    kinds = [d["kind"] for d in ex["duplicates"]]
    assert "invocation_index_reused_with_different_payload" in kinds, kinds


@test("real_runtime_flag_only_when_origin_is_wechat_runtime")
def _():
    real = copy.deepcopy(R1)
    real["data_origin"] = "wechat_runtime"
    real["synthetic"] = False
    assert V.validate_record(real) == []
    ex = V.dedup_records([real])
    assert ex["contains_real_runtime_data"] is True
    assert ex["real_runtime_record_count"] == 1
    bad = copy.deepcopy(real)
    bad["synthetic"] = True
    assert any("conflicts with synthetic=true" in e for e in V.validate_record(bad))


@test("cli_valid_trio_exit0")
def _():
    rc, out = _run_cli(["--input",
                        FIXTURES / "Stage222_Synthetic_Capture.json",
                        FIXTURES / "Stage222_Synthetic_Capture_Duplicate.json",
                        FIXTURES / "Stage222_Synthetic_Capture_SecondCall.json"])
    assert rc == 0, (rc, out)
    assert "records=3 valid=3 invalid=0" in out, out


@test("cli_invalid_exit1")
def _():
    rc, out = _run_cli(["--input", FIXTURES / "Stage222_Invalid_Capture.json"])
    assert rc == 1, (rc, out)
    assert "invalid=1" in out, out


@test("exported_fixture_outputs_match_design")
def _():
    ex = _load(FIXTURES / "output" / "Stage222_Synthetic_Dedup_Export.json")
    rep = _load(FIXTURES / "output" / "Stage222_Synthetic_Validation_Report.json")
    assert ex["records_total"] == 3 and ex["unique_payload_count"] == 2
    assert ex["contains_real_runtime_data"] is False
    assert rep["records_total"] == 3 and rep["invalid_records"] == 0
    assert rep["stage221_compatible_records"] == 3


@test("schema_file_matches_validator_constants")
def _():
    schema = _load(ANALYSIS / "Stage222_Capture_Schema.json")
    props = schema["properties"]
    assert schema["required"] == V.CORE_REQUIRED, schema["required"]
    for k in V.STAGE222_REQUIRED:
        assert k in props, k
    assert props["capture_type"]["const"] == V.CAPTURE_TYPE
    assert props["schema_version"]["const"] == V.SCHEMA_VERSION
    assert props["observer"]["properties"]["technique"]["enum"] == list(V.OBSERVER_TECHNIQUES)
    assert props["data_origin"]["enum"] == list(V.DATA_ORIGINS)
    for k in V.PAYLOAD_FIELDS:
        assert k in props, k


@test("static_evidence_invariants")
def _():
    ev = _load(ANALYSIS / "Stage222_Static_Evidence.json")
    assert ev["schema"] == "stage222.static_evidence.v1"
    assert ev["inputs"]["package_count"] == 47, ev["inputs"]["package_count"]
    found = [m for m in ev["modules"] if m.get("found")]
    assert len(found) == 8, len(found)
    assert all(m["checks_all_passed"] for m in found)
    m144 = [m for m in found if m["id"] == 144][0]
    assert m144["setloaddefs"]["signature"] == "SetLoadDefs(d,c,g,S,T)"
    assert ev["keyword_matrix"]["SetLoadDefs"]["total_occurrences"] == 1
    assert ev["call_site_analysis"]["SetLoadDefs_definition_count"] == 1
    assert ev["call_site_analysis"]["SetLoadDefs_call_site_count"] == 0
    for name in ("puer_register_buildin_csharp", "puerts_eval", "wx_loadSubpackage_call",
                 "hlddz4WebGL_global", "requirePlugin_unity", "wasmcode_ref"):
        assert ev["host_bridge"]["patterns"][name]["occurrences"] >= 1, name
    assert ev["wasm"]["wasm_magic_ok"] is True
    assert ev["wasm"]["unity_version_marker"] == "2022.3.61t4_57c8835406f7", ev["wasm"]["unity_version_marker"]


@test("runtime_evidence_invariants")
def _():
    ev = _load(ANALYSIS / "Stage222_Runtime_Evidence.json")
    assert ev["schema"] == "stage222.runtime_evidence.v1"
    assert ev["apk"]["md5"] == "9e6c27838de5ec996cf67f5843dcfc2f"
    v8 = ev["target_classes"]["Lcom/eclipsesource/mmv8/V8;"]
    assert v8["found"] is True and v8["dex"] == "classes7.dex"
    assert v8["method_count"] == 252 and v8["native_method_count"] == 137
    assert all(v8["key_native_methods_present"].values()), v8["key_native_methods_present"]
    assert ev["target_classes"]["Lcom/eclipsesource/mmv8/V8Function;"]["found"] is True
    assert ev["target_classes"]["Lcom/eclipsesource/mmv8/ExecuteDetails;"]["found"] is True
    assert len(ev["appbrand_script_injection_xref"]) >= 1
    libs = ev["libs"]
    assert libs["libmmv8.so"]["v8_symbol_count"] == 265
    ks = libs["libmmv8.so"]["key_symbols"]
    for label in ("v8::Function::Call", "v8::Script::Run", "v8::Context", "v8::Isolate"):
        assert ks[label]["count"] >= 1, label
    assert libs["libmmj2v8.so"]["jni_export_count"] == 147
    assert libs["libmmj2v8.so"]["key_jni"]["executeScript"]["count"] == 2
    kb = libs["libwxa-runtime-binding.so"]["key_jni"]
    assert kb["nativeStartInspector"]["count"] == 2
    assert kb["nativeStopInspector"]["count"] == 1
    assert kb["nativeCreateRuntime"]["count"] == 1
    assert libs["libjs_inspector.so"]["inspector_symbol_count"] >= 1
    assert libs["libweapp_core.so"]["jni_export_count"] == 95
    lsp = ev["lsposed"]
    assert lsp["queried"] is True
    mods = {m["module"]: m["enabled"] for m in lsp["scope_modules"]}
    assert mods.get("xiaojw.wxcode") == 1, mods
    assert mods.get("io.github.wauxv.v1") == 0, mods


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", type=Path, default=None)
    args = ap.parse_args()
    passed = sum(1 for r in RESULTS if r["passed"])
    failed = len(RESULTS) - passed
    for r in RESULTS:
        print(("PASS " if r["passed"] else "FAIL ") + r["name"] + ("" if r["passed"] else " :: " + r["error"]))
    print("tests=%d passed=%d failed=%d" % (len(RESULTS), passed, failed))
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps({
            "schema": "stage222.tool_selftest.v1",
            "stage": 222,
            "generated_at_utc": _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "tests_total": len(RESULTS),
            "tests_passed": passed,
            "tests_failed": failed,
            "results": RESULTS,
        }, ensure_ascii=False, indent=2), encoding="utf-8")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
