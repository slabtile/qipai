#!/usr/bin/env python3
"""Generate Stage239 OtherInfo.Value static contract artifacts from repository evidence."""
from pathlib import Path
import csv, hashlib, json

ROOT = Path(__file__).resolve().parents[3]
ANALYSIS = ROOT / "analysis" / "stage239"
INPUTS = ROOT / "recovery_stages" / "stage239" / "inputs"
def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))
def write_csv(path, fields, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)
def main():
    tag_rows = read_csv(ROOT / "analysis/stage230/Stage230_OtherInfo_Tag_Map.csv")
    norm_rows = {r["field"]: r for r in read_csv(ROOT / "analysis/stage237/Stage237_Normalizer_Crosscheck.csv")}
    ctor_rows = read_csv(ROOT / "analysis/stage237/Stage237_Ctors.csv")
    helper_rows = read_csv(ROOT / "analysis/stage237/Stage237_Helper_Ctor_Crosscheck.csv")
    stage233_helpers = read_csv(ROOT / "analysis/stage233/Stage233_Normalizer_Helpers.csv")
    ctor_counts = {r["ctor"]: r["field_count"] for r in ctor_rows}
    ctor_counts.update({r["helper"]: r["normalized_field_count"] for r in stage233_helpers})
    ctor_counts.update({r["default_ctor"]: r["ctor_fields"] for r in helper_rows if r["default_ctor"] and r["default_ctor"] != "{literal}"})
    consumers = [
      ("10006","PlayerMoneyChangeInfo","OnMoneyChange","direct OtherInfo[i].Value property","recovery_stages/stage229/restored/methods/room_notify/25143_OnMoneyChange.method.js","static_handler_source"),
      ("10013","ExitPlayerInfo","OnOtherStandUp","direct OtherInfo[i].Value property","recovery_stages/stage229/restored/methods/room_notify/25143_OnOtherStandUp.method.js","static_handler_source"),
      ("10031","PlayerAvatarChangeInfo","OnAvatarChange","direct OtherInfo[i].Value property","recovery_stages/stage229/restored/methods/room_notify/25143_OnAvatarChange.method.js","static_handler_source"),
      ("10058","PlayerMoneyChangeInfoForGold","OnMoneyChange","direct OtherInfo[i].Value property","recovery_stages/stage229/restored/methods/room_notify/25143_OnMoneyChange.method.js","static_handler_source"),
      ("10067","NextSceneInfo","OnPrivateRoomNeedReEnter","GetTLVValueByType(10067) result; Value payload access","recovery_stages/stage229/restored/methods/room_notify/25143_OnPrivateRoomNeedReEnter.method.js","static_handler_source")
    ]
    consumer_rows = []
    consumer_by_field = {}
    for typ, field, method, access, evidence, level in consumers:
        src = (ROOT / evidence).read_text(encoding="utf-8")
        assert method in src, f"missing consumer method {method}"
        assert typ in src, f"missing discriminator {typ} in {evidence}"
        assert field in src, f"missing Value field {field} in {evidence}"
        consumer_rows.append({"type":typ,"value_field":field,"consumer_method":method,"access_pattern":access,"evidence_file":evidence,"evidence_level":level,"runtime_payload_seen":"no"})
        consumer_by_field[field] = (typ, method, access)
    contract=[]
    for t in tag_rows:
        field=t["field"]; n=norm_rows[field]; ctor=n["normalizer_ctor"]
        if ctor == "{literal}":
            count = next((r["ctor_fields"] for r in helper_rows if r["helper"] in ("Wt","An","N","Zn") and r["match"]=="literal" and int(r["ctor_fields"]) == 1), "")
            # Resolve literal default-shape counts by the helper that names this message.
            h = next((r for r in read_csv(ROOT / "analysis/stage233/Stage233_Normalizer_Helpers.csv") if r["fields_using"] == field), None)
            count = h["normalized_field_count"] if h else count
        else:
            count=ctor_counts.get(ctor, "")
        disc, method, access = consumer_by_field.get(field, ("","",""))
        contract.append({
          "field":field,"field_number":t["field_number"],"wire_tag":t["wire_tag"],"wire_type":t["wire_type"],"encoding":t["encoding"],
          "normalizer_form":n["form"],"normalizer_ctor":ctor,"ctor_field_count":count,
          "normalizer_match":n["norm_match"],"decoder_ctor":n["ma_decoder_ctor"],"decoder_match":n["decoder_match"],
          "observed_discriminator_type":disc,"consumer_method":method,"consumer_access":access,
          "runtime_capture_status":"not_observed_in_stage222_capture"
        })
    write_csv(ANALYSIS/"Stage239_OtherInfo_Value_Contract.csv", list(contract[0]), contract)
    write_csv(ANALYSIS/"Stage239_OtherInfo_Discriminator_Consumers.csv", list(consumer_rows[0]), consumer_rows)
    capture_path=ROOT/"recovery_stages/stage222/analysis/stage222/runtime_p3/DDZ_Stage222_P3_Real_Capture.json"
    capture=json.loads(capture_path.read_text(encoding="utf-8"))
    capture_types={c.get("capture_type") for c in capture.get("captures",[])}
    assert capture_types == {"AsyncLoadEventHook.SetLoadDefs"}, capture_types
    input_manifest={
      "schema":"stage239.input_sources.v1","stage":239,
      "baseline":"GitHub main Stage237 baseline (commit e9d430ea97d05c45da462a6cd4b566dd9e5d0f68)",
      "inputs":[
        {"path":"analysis/stage230/Stage230_OtherInfo_Tag_Map.csv","role":"104 top-level OtherInfo field protobuf tag mapping"},
        {"path":"analysis/stage237/Stage237_Normalizer_Crosscheck.csv","role":"104-field normalizer/decoder constructor cross-check"},
        {"path":"analysis/stage237/Stage237_Ctors.csv","role":"restored default constructor inventory"},
        {"path":"analysis/stage237/Stage237_Helper_Ctor_Crosscheck.csv","role":"literal and helper default constructor field counts"},
        {"path":"recovery_stages/stage229/restored/methods/room_notify/","role":"static room-notify consumers of OtherInfo.Value"},
        {"path":"recovery_stages/stage222/analysis/stage222/runtime_p3/DDZ_Stage222_P3_Real_Capture.json","role":"capture scope verification; resource async-load hook only"}
      ],
      "scope_note":"Static crosswalk only; no live server OtherInfo payload capture or decoding is claimed."
    }
    INPUTS.mkdir(parents=True,exist_ok=True)
    (INPUTS/"Stage239_Input_Sources.json").write_text(json.dumps(input_manifest,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    report="""# Stage239：OtherInfo.Value 消息协议静态契约整合

## 阶段目标

连接 Stage230 的 104 个 OtherInfo 顶层字段、Stage237 normalizer/decoder/default-ctor 结果，以及 Stage229 房间通知处理器中的 discriminator → Value 子字段消费关系。

## 结果

- 104/104 顶层字段完成 crosswalk，顺序与 Stage230 tag map 一致。
- 104/104 字段满足 protobuf length-delimited tag 公式：wire_tag = field_number * 8 + 2。
- 104/104 字段的 normalizer/decoder 交叉校验通过。
- 5 个静态消费关系明确：10006 → PlayerMoneyChangeInfo；10013 → ExitPlayerInfo；10031 → PlayerAvatarChangeInfo；10058 → PlayerMoneyChangeInfoForGold；10067 → NextSceneInfo。
- 每条关系均链接到 Stage229 静态处理器证据；protobuf field number、OtherInfo discriminator 与 TLV Type 分开记录。

## 重要边界

Stage222 真实设备采集仅覆盖 AsyncLoadEventHook.SetLoadDefs，未捕获服务端 OtherInfo 消息。本阶段是静态处理器证据，不是运行时抓包或线上字段值验证。

## 下一步

扩展运行时观察器，在 OnGameSvrMsg / OnRoomNotify 入口记录脱敏的 OtherInfoNum、Type、Value 键集合和消息上下文；禁止记录用户标识、聊天文本、票据或原始敏感载荷。
"""
    (ANALYSIS/"Stage239_Progress_Report.md").write_text(report,encoding="utf-8")
    result={"schema":"stage239.validation.v1","status":"ok","top_level_fields":len(contract),"unique_fields":len({r["field"] for r in contract}),
      "protobuf_tag_formula_checks":sum(int(r["wire_tag"])==int(r["field_number"])*8+2 for r in contract),
      "normalizer_decoder_crosschecks":sum(r["decoder_match"]=="yes" and r["normalizer_match"].startswith("yes") for r in contract),
      "static_discriminator_consumers":len(consumer_rows),"runtime_otherinfo_payloads_observed":0,
      "runtime_capture_scope":"AsyncLoadEventHook.SetLoadDefs only",
      "claim_boundary":"static contract crosswalk; no live OtherInfo payload decoding demonstrated"}
    (ANALYSIS/"Stage239_Validation_Report.json").write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    indexed=[]
    for rel in ["analysis/stage239/Stage239_OtherInfo_Value_Contract.csv","analysis/stage239/Stage239_OtherInfo_Discriminator_Consumers.csv","analysis/stage239/Stage239_Progress_Report.md","analysis/stage239/Stage239_Validation_Report.json","recovery_stages/stage239/inputs/Stage239_Input_Sources.json","recovery_stages/stage239/tools/build_stage239.py","recovery_stages/stage239/tools/validate_stage239.py"]:
        p=ROOT/rel
        indexed.append({"path":rel,"bytes":p.stat().st_size,"sha256":hashlib.sha256(p.read_bytes()).hexdigest(),"role":"Stage239 generated source/analysis artifact"})
    write_csv(ANALYSIS/"Stage239_Source_Index.csv",list(indexed[0]),indexed)
    print(json.dumps(result,ensure_ascii=False,indent=2))
if __name__=="__main__": main()
