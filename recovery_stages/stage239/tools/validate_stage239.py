#!/usr/bin/env python3
"""Validate generated Stage239 static OtherInfo.Value contract artifacts."""
from pathlib import Path
import csv,json
ROOT=Path(__file__).resolve().parents[3]
def rows(p):
    with p.open(encoding="utf-8-sig",newline="") as f:return list(csv.DictReader(f))
def main():
    tag=rows(ROOT/"analysis/stage230/Stage230_OtherInfo_Tag_Map.csv")
    norm={r["field"]:r for r in rows(ROOT/"analysis/stage237/Stage237_Normalizer_Crosscheck.csv")}
    out=rows(ROOT/"analysis/stage239/Stage239_OtherInfo_Value_Contract.csv")
    assert len(tag)==104 and len(out)==104
    assert len({r["field"] for r in out})==104
    for t,r in zip(tag,out):
        assert t["field"]==r["field"]
        assert int(r["wire_tag"])==int(r["field_number"])*8+2
        n=norm[r["field"]]
        assert r["decoder_match"]==n["decoder_match"]=="yes"
        assert r["normalizer_match"]==n["norm_match"]
    consumers=rows(ROOT/"analysis/stage239/Stage239_OtherInfo_Discriminator_Consumers.csv")
    assert [r["type"] for r in consumers]==["10006","10013","10031","10058","10067"]
    assert all(r["runtime_payload_seen"]=="no" for r in consumers)
    for r in consumers:
        src=(ROOT/r["evidence_file"]).read_text(encoding="utf-8")
        assert r["consumer_method"] in src and r["type"] in src and r["value_field"] in src
    capture=json.loads((ROOT/"recovery_stages/stage222/analysis/stage222/runtime_p3/DDZ_Stage222_P3_Real_Capture.json").read_text(encoding="utf-8"))
    assert {c.get("capture_type") for c in capture["captures"]}=={"AsyncLoadEventHook.SetLoadDefs"}
    result={"status":"ok","top_level_fields":len(out),"tag_formula_checks":len(out),"normalizer_decoder_crosschecks":len(out),
      "static_discriminator_consumers":len(consumers),"runtime_otherinfo_payloads_observed":0}
    print(json.dumps(result,ensure_ascii=False,indent=2))
if __name__=="__main__":main()
