#!/usr/bin/env python3
"""Validate a user-exported Stage240 privacy-minimized capture JSON file."""
from pathlib import Path
import argparse,json
ALLOWED_TOP={"schema","stage","privacy","records"}
ALLOWED_COMMON={"schema_version","captured_at","data_origin","entry_point","raw_payload_recorded"}
ALLOWED_ROOM=ALLOWED_COMMON|{"result_code","encoded_payload_byte_length"}
ALLOWED_MSG=ALLOWED_COMMON|{"event_id","other_info_num","other_info_array_length","items_truncated","items"}
ALLOWED_ITEM={"index","type","value_keys","value_key_count","value_keys_truncated"}
def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("capture",type=Path)
    a=ap.parse_args()
    obj=json.loads(a.capture.read_text(encoding="utf-8"))
    assert set(obj)==ALLOWED_TOP
    assert obj["schema"]=="stage240.otherinfo_capture_file.v1" and obj["stage"]==240
    assert obj["privacy"]=="keys_and_numeric_types_only_no_payload_values"
    records=obj["records"]
    assert isinstance(records,list) and len(records)<=100
    for r in records:
        assert r["schema_version"]=="stage240.otherinfo_record.v1"
        assert r["data_origin"]=="wechat_runtime" and r["raw_payload_recorded"] is False
        if r["entry_point"]=="OnRoomNotify":
            assert set(r)<=ALLOWED_ROOM
            assert isinstance(r.get("encoded_payload_byte_length"),(int,type(None)))
            continue
        assert r["entry_point"] in {"OnGameStart","OnGameSvrMsg"}
        assert set(r)<=ALLOWED_MSG
        items=r["items"]
        assert isinstance(items,list) and len(items)<=64
        for item in items:
            assert set(item)==ALLOWED_ITEM
            assert isinstance(item["value_keys"],list) and len(item["value_keys"])<=32
            assert all(isinstance(k,str) and len(k)<=80 for k in item["value_keys"])
            assert item["value_key_count"]==len(item["value_keys"])
            assert item["type"] is None or isinstance(item["type"],(str,int,float))
    print(json.dumps({"status":"ok","records":len(records),"privacy":"schema contains key names and scalar type IDs only"},indent=2))
if __name__=="__main__":main()
