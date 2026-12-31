#!/usr/bin/env python3
from pathlib import Path
import hashlib,json
ROOT=Path(__file__).resolve().parents[3]
OUT=ROOT/"recovery_stages/stage240/observer_patch"
def main():
    js=OUT/"p3_prelude_stage240.js"
    java=OUT/"src/ddz/stage222/observer/P3Prelude.java"
    manifest=json.loads((OUT/"Stage240_Observer_Patch_Manifest.json").read_text(encoding="utf-8"))
    src=js.read_text(encoding="utf-8")
    for token in ["OnGameSvrMsg","OnRoomNotify","OnGameStart","OtherInfoNum","value_keys","raw_payload_recorded:false","PROTOCOL_PATH"]:
        assert token in src, "missing observer contract token: "+token
    assert src.count("hookProtocolClass(val)") == 2
    assert "value: value" not in src and "Value: item.Value" not in src
    assert "PlayerID" not in src and "RoomID" not in src
    assert "DDZ_Stage240_OtherInfo_Protocol_Capture.json" in src
    j=java.read_text(encoding="utf-8")
    assert "class P3Prelude" in j and "OnGameSvrMsg" in j and "value_keys" in j
    assert manifest["pass_through"] is True and manifest["device_validation"]=="pending"
    for rel,meta in manifest["files"].items():
        p=ROOT/rel
        assert p.exists() and p.stat().st_size==meta["bytes"]
        assert hashlib.sha256(p.read_bytes()).hexdigest()==meta["sha256"]
    print(json.dumps({"status":"ok","hooks":manifest["hooks"],"privacy":"no payload values or raw bytes","device_validation":"pending"},indent=2))
if __name__=="__main__":main()
