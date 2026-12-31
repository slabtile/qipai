#!/usr/bin/env python3
from pathlib import Path
import hashlib, json
ROOT=Path(__file__).resolve().parents[3]
BASE=ROOT/"recovery_stages/stage222/analysis/stage222/runtime_p3/observer_module_src"
OUT=ROOT/"recovery_stages/stage240/observer_patch"
js=(BASE/"p3_prelude.js").read_text(encoding="utf-8")
old="var state = {installedAt: Date.now(), count: 0, wrapped: false, clsName: '', rt: null, info: info};"
new="var state = {installedAt: Date.now(), count: 0, wrapped: false, clsName: '', rt: null, info: info, protocolCount: 0, protocolHooked: 0};"
assert js.count(old)==1
js=js.replace(old,new,1)
anchor="    var STATUS_PATH = BASE ? (BASE + '/DDZ_Stage222_P3_Status.json') : null;\n"
assert js.count(anchor)==1
js=js.replace(anchor,anchor+"    var PROTOCOL_PATH = BASE ? (BASE + '/DDZ_Stage240_OtherInfo_Protocol_Capture.json') : null;\n",1)
code = r"""
    function safeScalar(v) {
      var t = typeof v;
      if (t === 'number' && isFinite(v)) { return v; }
      if (t === 'string') { return v.slice(0, 40); }
      if (t === 'boolean') { return v; }
      return null;
    }
    function safeValueKeys(v) {
      try {
        if (!v || typeof v !== 'object') { return []; }
        if (Array.isArray(v)) { return ['<array>']; }
        try { if (typeof ArrayBuffer !== 'undefined' && ArrayBuffer.isView && ArrayBuffer.isView(v)) { return ['<typed-array>']; } } catch(_) {}
        var keys = Object.keys(v).sort(), out = [];
        for (var i = 0; i < keys.length && i < 32; i++) { out.push(String(keys[i]).slice(0, 80)); }
        return out;
      } catch(_) { return []; }
    }
    function appendProtocolRecord(rec) {
      if (!fs || !PROTOCOL_PATH) { return; }
      try {
        var list = [];
        try { var old = JSON.parse(fs.readFileSync(PROTOCOL_PATH, 'utf8')); if (old && Array.isArray(old.records)) { list = old.records; } } catch(_) {}
        list.push(rec);
        if (list.length > 100) { list = list.slice(list.length - 100); }
        fs.writeFileSync(PROTOCOL_PATH, JSON.stringify({
          schema: 'stage240.otherinfo_capture_file.v1', stage: 240,
          privacy: 'keys_and_numeric_types_only_no_payload_values', records: list
        }, null, 2), 'utf8');
      } catch(_) {}
    }
    function captureProtocol(methodName, args) {
      try {
        var now = Date.now();
        if (methodName === 'OnRoomNotify') {
          var bytes = (args && args.length > 1) ? args[1] : null, byteLen = null;
          try { if (bytes && typeof bytes.byteLength === 'number') { byteLen = bytes.byteLength; } else if (bytes && typeof bytes.length === 'number') { byteLen = bytes.length; } } catch(_) {}
          appendProtocolRecord({
            schema_version: 'stage240.otherinfo_record.v1', captured_at: isoLocal(now),
            data_origin: 'wechat_runtime', entry_point: 'OnRoomNotify',
            result_code: (args && args.length > 0) ? safeScalar(args[0]) : null,
            encoded_payload_byte_length: byteLen, raw_payload_recorded: false
          });
          return;
        }
        var msg = (args && args.length > 1) ? args[1] : null;
        if (!msg || typeof msg !== 'object') { return; }
        var other = msg.OtherInfo, hasNum = typeof msg.OtherInfoNum !== 'undefined';
        if (!Array.isArray(other) && !hasNum) { return; }
        var list = Array.isArray(other) ? other : [], items = [], lim = Math.min(list.length, 64);
        for (var i = 0; i < lim; i++) {
          var item = list[i] || {}, value = item.Value, keys = safeValueKeys(value);
          items.push({index:i, type:safeScalar(item.Type), value_keys:keys,
            value_key_count:keys.length, value_keys_truncated:!!(value && typeof value === 'object' && !Array.isArray(value) && keys.length === 32)});
        }
        appendProtocolRecord({
          schema_version: 'stage240.otherinfo_record.v1', captured_at: isoLocal(now),
          data_origin: 'wechat_runtime', entry_point: methodName,
          event_id: methodName === 'OnGameSvrMsg' ? safeScalar(args[0]) : safeScalar(msg.EventID),
          other_info_num: safeScalar(msg.OtherInfoNum), other_info_array_length: list.length,
          items_truncated: list.length > lim, items:items, raw_payload_recorded:false
        });
      } catch(_) {}
    }
    function hookProtocolClass(cls) {
      try {
        if (typeof cls !== 'function' || !cls.prototype) { return false; }
        var proto = cls.prototype, names = ['OnGameSvrMsg','OnRoomNotify','OnGameStart'], hooked = [];
        for (var i = 0; i < names.length; i++) {
          var name = names[i], orig = proto[name];
          if (typeof orig !== 'function' || orig.__stage240_protocol_wrapped) { continue; }
          var wrapper = (function(methodName, original) {
            var w = function() {
              try { captureProtocol(methodName, arguments); } catch(_) {}
              return original.apply(this, arguments);
            };
            try { w.__stage240_protocol_wrapped = true; } catch(_) {}
            return w;
          })(name, orig);
          try { proto[name] = wrapper; }
          catch(e) { try { Object.defineProperty(proto,name,{value:wrapper,writable:true,configurable:true}); } catch(e2) { continue; } }
          hooked.push(name); state.protocolHooked++;
        }
        if (hooked.length) { status('protocol_hook_ok',{cls:String(cls.name||''),methods:hooked}); return true; }
      } catch(_) {}
      return false;
    }
"""
anchor="    function wrapModule144(rt) {"
assert js.count(anchor)==1
js=js.replace(anchor,code+"\n"+anchor,1)
old1="""                          if (typeof val === 'function' && val.prototype && typeof val.prototype.SetLoadDefs === 'function') {
                            status('getter_hit', {cls: String(val.name || '')});
                            hookClass(val);
                          }"""
new1="""                          if (typeof val === 'function' && val.prototype) {
                            if (typeof val.prototype.SetLoadDefs === 'function') {
                              status('getter_hit', {cls: String(val.name || '')});
                              hookClass(val);
                            }
                            hookProtocolClass(val);
                          }"""
assert js.count(old1)==1
js=js.replace(old1,new1,1)
old2="""                              if (typeof val === 'function' && val.prototype && typeof val.prototype.SetLoadDefs === 'function') {
                                status(tag + '_getter_hit', {cls: String(val.name || '')});
                                hookClass(val);
                              }"""
new2="""                              if (typeof val === 'function' && val.prototype) {
                                if (typeof val.prototype.SetLoadDefs === 'function') {
                                  status(tag + '_getter_hit', {cls: String(val.name || '')});
                                  hookClass(val);
                                }
                                hookProtocolClass(val);
                              }"""
assert js.count(old2)==1
js=js.replace(old2,new2,1)
OUT.mkdir(parents=True,exist_ok=True)
jsout=OUT/"p3_prelude_stage240.js"
jsout.write_text(js,encoding="utf-8")
def esc(s): return s.replace("\\","\\\\").replace('"','\\"').replace("\t","\\t")
lines=js.splitlines()
parts=['            + "'+esc(line)+('\\n' if i<len(lines)-1 else '')+'"' for i,line in enumerate(lines)]
java=("package ddz.stage222.observer;\n\n"
      "/** Stage240 privacy-minimized OtherInfo observer patch. */\n"
      "final class P3Prelude {\n    private P3Prelude() {}\n\n"
      '    static final String JS = ""\n'+"\n".join(parts)+";\n}\n")
jout=OUT/"src/ddz/stage222/observer/P3Prelude.java"
jout.parent.mkdir(parents=True,exist_ok=True)
jout.write_text(java,encoding="utf-8")
instructions="""# Stage240 observer patch

This is a read-only, pass-through extension of the verified Stage222 P3 LSPosed/V8 prelude.

## Captured fields
- OtherInfoNum, OtherInfo array length, each Type, and each Value object's property names.
- OnRoomNotify result code and encoded payload byte length only.
- Parsed OtherInfo summaries are observed at OnGameStart and OnGameSvrMsg.

## Excluded
No Value property values, player/user IDs, room/table IDs, seat IDs, chat text, tickets, or raw message bytes are recorded.

## Bounds
100 retained records; 64 OtherInfo items per record; 32 key names per Value; 80 characters per key.

## Build
Copy the generated P3Prelude.java over the same package file in the existing Stage222 observer module source tree, rebuild, review the diff, and install only after confirming the target environment. Export DDZ_Stage240_OtherInfo_Protocol_Capture.json from the mini-program user data directory and validate it before making protocol claims.

This patch is not installed on the device. Stage222 files are not modified. Device validation remains pending.
"""
(OUT/"Stage240_Observer_Patch_Instructions.md").write_text(instructions,encoding="utf-8")
manifest={"schema":"stage240.observer_patch.v1","stage":240,"base":"Stage222 P3 prelude copied and extended; Stage222 source remains unchanged",
 "capture_file":"DDZ_Stage240_OtherInfo_Protocol_Capture.json",
 "hooks":["OnGameSvrMsg","OnRoomNotify","OnGameStart"],"pass_through":True,
 "privacy_fields":["OtherInfoNum","OtherInfo array length","Type","Value property names","OnRoomNotify result code","encoded payload byte length"],
 "excluded_fields":["Value property values","PlayerID","RoomID","TableID","SeatID","chat text","tickets","raw bytes"],
 "limits":{"records":100,"other_info_items_per_record":64,"value_keys_per_item":32,"key_name_chars":80},"device_validation":"pending","files":{}}
for p in [jsout,jout,OUT/"Stage240_Observer_Patch_Instructions.md"]:
 manifest["files"][str(p.relative_to(ROOT))]={"bytes":p.stat().st_size,"sha256":hashlib.sha256(p.read_bytes()).hexdigest()}
(OUT/"Stage240_Observer_Patch_Manifest.json").write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
print(json.dumps({"js_bytes":jsout.stat().st_size,"java_bytes":jout.stat().st_size,"hooks":manifest["hooks"]}))
