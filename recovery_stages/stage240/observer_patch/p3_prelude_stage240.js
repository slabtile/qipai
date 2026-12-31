(function(){
  try {
    var G = (typeof GameGlobal !== 'undefined' && GameGlobal) ? GameGlobal : ((typeof global !== 'undefined') ? global : this);
    if (G.__stage222_p3) {
      return JSON.stringify({ok:true, already:true, info:G.__stage222_p3.info||null});
    }
    var info = {installed:false, rt:false, cWrapped:false, dWrapped:false, m144wrapped:false, err:null};
    var state = {installedAt: Date.now(), count: 0, wrapped: false, clsName: '', rt: null, info: info, protocolCount: 0, protocolHooked: 0};
    try { G.__stage222_p3 = state; } catch(_) {}
    var PID = __S222_PID__;
    var wxObj = (typeof wx !== 'undefined') ? wx : (G ? G.wx : null);
    var BASE = null;
    try { BASE = (wxObj && wxObj.env) ? wxObj.env.USER_DATA_PATH : null; } catch(e) { info.err = 'env:' + String(e); }
    var fs = null;
    try { fs = wxObj.getFileSystemManager(); } catch(e) { info.err = 'fs:' + String(e); }
    var CAP_PATH = BASE ? (BASE + '/DDZ_Stage222_AsyncLoadEventHook_Capture.json') : null;
    var STATUS_PATH = BASE ? (BASE + '/DDZ_Stage222_P3_Status.json') : null;
    var PROTOCOL_PATH = BASE ? (BASE + '/DDZ_Stage240_OtherInfo_Protocol_Capture.json') : null;
    var statusEvents = [];
    function status(ev, extra) {
      try {
        if (!fs || !STATUS_PATH) { return; }
        var rec = {t: isoLocal(Date.now()), ev: ev};
        if (extra) { for (var k in extra) { if (Object.prototype.hasOwnProperty.call(extra, k)) { rec[k] = extra[k]; } } }
        statusEvents.push(rec);
        if (statusEvents.length > 300) { statusEvents.shift(); }
        var out = {schema: 'stage222.p3_status.v1', pid: (typeof PID === 'number' ? PID : null), installedAt: state.installedAt,
          lastUpdate: isoLocal(Date.now()), info: info, wrapped: state.wrapped, clsName: state.clsName, captureCount: state.count, events: statusEvents};
        fs.writeFileSync(STATUS_PATH, JSON.stringify(out, null, 2), 'utf8');
      } catch(_) {}
    }

    var PROCESS = {
      pid: (typeof PID === 'number' ? PID : null),
      wechat_version: '8.0.81',
      wechat_version_code: 3240,
      android_sdk: 33,
      abi: 'arm64-v8a',
      appid: 'wxd0e404d795ea6f80',
      wxapkg_version: 482,
      module_package: '_-1565087784_482.wxapkg',
      module_member: '/src/Unity/ModuleInGameBase/game.js',
      module_js_sha256: '1696afbb50b118690cdbcf81cb8d00575e5b13cccbb32f995e1826d058783758'
    };

    function isoLocal(ms) {
      var d = new Date(ms);
      var off = -d.getTimezoneOffset();
      var pad = function(n, w) { n = String(Math.abs(n)); while (n.length < (w || 2)) { n = '0' + n; } return n; };
      var sign = off >= 0 ? '+' : '-';
      return d.getFullYear() + '-' + pad(d.getMonth() + 1) + '-' + pad(d.getDate()) + 'T'
        + pad(d.getHours()) + ':' + pad(d.getMinutes()) + ':' + pad(d.getSeconds()) + '.'
        + pad(d.getMilliseconds(), 3) + sign + pad(Math.floor(Math.abs(off) / 60)) + ':' + pad(Math.abs(off) % 60);
    }
    function plain(v) {
      if (v == null) { return v; }
      var t = typeof v;
      if (t === 'string' || t === 'number' || t === 'boolean') { return v; }
      if (t === 'bigint') { return String(v); }
      if (Array.isArray(v)) { var a = []; for (var i = 0; i < v.length; i++) { a.push(plain(v[i])); } return a; }
      return String(v);
    }
    function errObj(e) {
      var o = {name: 'Error', message: ''};
      try { o.name = (e && e.name != null) ? String(e.name) : ((e && e.constructor && e.constructor.name) || 'Error'); } catch(_) {}
      try { o.message = (e && e.message !== undefined) ? String(e.message) : String(e); } catch(_) {}
      return o;
    }
    function stackHead(e) {
      try { var s = (e && e.stack) ? String(e.stack) : ''; return s.slice(0, 300); } catch(_) { return ''; }
    }
    function observerMeta() {
      return {
        technique: 'lsposed_java_v8_prelude_wrapper',
        technique_verified: false,
        injected_before_game_script: true,
        hook_style: 'js_monkey_patch_wrapper_passthrough',
        module_id: 144,
        method_name: 'SetLoadDefs',
        wrapper_calls_original: true,
        modifies_arguments: false,
        modifies_return_value: false
      };
    }
    function readCaptures() {
      if (!fs || !CAP_PATH) { return []; }
      try {
        var ex = fs.readFileSync(CAP_PATH, 'utf8');
        var o = JSON.parse(ex);
        if (Array.isArray(o)) { return o; }
        if (o && Array.isArray(o.captures)) { return o.captures; }
      } catch(_) {}
      return [];
    }
    function appendRecord(rec) {
      if (!fs || !CAP_PATH) { throw new Error('capture path unavailable'); }
      var list = readCaptures();
      list.push(rec);
      var out = {schema: 'stage222.runtime_capture_file.v1', stage: 222, captures: list};
      fs.writeFileSync(CAP_PATH, JSON.stringify(out, null, 2), 'utf8');
      status('capture_written', {idx: rec.invocation_index, capture_status: rec.capture_status});
    }
    function writeError(stage, e, idx) {
      try {
        var now = Date.now();
        var rec = {
          stage: 222,
          schema_version: 'stage222.capture.v1',
          capture_type: 'AsyncLoadEventHook.SetLoadDefs',
          capture_id: 'stage222-runtime-err-' + now.toString(36) + '-' + idx,
          invocation_index: idx || 1,
          captured_at: isoLocal(now),
          capture_source: 'stage222_runtime_observer',
          data_origin: 'wechat_runtime',
          capture_status: 'error',
          capture_error: {stage: stage, name: errObj(e).name, message: errObj(e).message, stack_head: stackHead(e)},
          original_threw: false,
          original_error: null,
          truncated: false,
          truncation_notes: [],
          process: PROCESS,
          observer: observerMeta(),
          timing: {wall_time_ms: now, elapsed_since_wrapper_install_ms: now - state.installedAt},
          async_load_mode: false,
          event_id_begin: null,
          event_id_end: null,
          dependent_on_events_parameter: [],
          async_load_definition_count: 0,
          async_load_definitions: [],
          generated_split_map_count: 0,
          generated_split_map: [],
          notes: 'capture_error only; no SetLoadDefs payload captured'
        };
        appendRecord(rec);
      } catch(_) {}
    }
    function kindOf(V, x) {
      try { if (V && V.isViewDef && V.isViewDef(x)) { return 'view'; } } catch(_) {}
      try { if (V && V.isPrefabDef && V.isPrefabDef(x)) { return 'prefab'; } } catch(_) {}
      try { if (V && V.isTaskDef && V.isTaskDef(x)) { return 'task'; } } catch(_) {}
      return 'unknown';
    }
    function resInfo(V, x) {
      var kind = kindOf(V, x);
      var name = '', path = '', task = '', desc = '';
      try {
        if (kind === 'view') {
          name = (x && x.viewCtor && x.viewCtor.name) ? String(x.viewCtor.name) : '';
          path = (x && x.viewCtor && x.viewCtor.PrefabPath) ? String(x.viewCtor.PrefabPath) : '';
        } else if (kind === 'prefab') {
          path = (x && x.prefabPath != null) ? String(x.prefabPath) : '';
        } else if (kind === 'task') {
          task = (x && x.taskName != null) ? String(x.taskName) : '';
        }
      } catch(_) {}
      try {
        if (V && V.GetDescription) {
          var dd = V.GetDescription(x);
          desc = (dd == null) ? '' : String(dd);
        }
      } catch(_) {}
      return {kind: kind, name: name, path: path, task_name: task, description: desc};
    }
    function buildRecord(mgr, args, ret, threw, errInfo, tStart) {
      var d = (args && args.length > 0) ? args[0] : undefined;
      var g = (args && args.length > 2) ? args[2] : undefined;
      var S = (args && args.length > 3) ? args[3] : undefined;
      var T = (args && args.length > 4) ? args[4] : undefined;
      state.count = state.count + 1;
      var idx = state.count;
      var V = null;
      try { if (state.rt) { V = state.rt(60205).V; } } catch(_) {}
      var defs = [];
      try {
        if (Array.isArray(d)) {
          for (var i = 0; i < d.length; i++) {
            var x = d[i];
            var ri = resInfo(V, x);
            var deps = [];
            try { if (x && Array.isArray(x.dependentOnEvents)) { deps = x.dependentOnEvents.map(plain); } } catch(_) {}
            defs.push({index: i, kind: ri.kind, name: ri.name, path: ri.path, task_name: ri.task_name, description: ri.description, dependent_on_events: deps});
          }
        }
      } catch(_) {}
      var splits = [];
      try {
        var map = (mgr && mgr.m_eventHook) ? mgr.m_eventHook.m_map : null;
        if (map && typeof map.forEach === 'function') {
          map.forEach(function(v, k) {
            var resources = [];
            try {
              var rl = (v && v.ResList) ? v.ResList : [];
              for (var j = 0; j < rl.length; j++) { resources.push(resInfo(V, rl[j])); }
            } catch(_) {}
            splits.push({source_event_id: plain(k), generated_event_id: plain(v ? v.EvtID : null), resource_count: resources.length, resources: resources});
          });
        }
      } catch(_) {}
      var depParam = [];
      try {
        if (Array.isArray(T)) { depParam = T.map(plain); }
        else if (T != null) { depParam = [plain(T)]; }
      } catch(_) {}
      var evBegin = null, evEnd = null;
      try {
        var hk = mgr ? mgr.m_eventHook : null;
        if (hk) { evBegin = plain(hk.m_evtBegin); evEnd = plain(hk.m_evtEnd); }
      } catch(_) {}
      if (evBegin === null || evBegin === undefined) { try { evBegin = plain(g); } catch(_) {} }
      if (evEnd === null || evEnd === undefined) { try { evEnd = plain(S); } catch(_) {} }
      var now = Date.now();
      return {
        stage: 222,
        schema_version: 'stage222.capture.v1',
        capture_type: 'AsyncLoadEventHook.SetLoadDefs',
        capture_id: 'stage222-runtime-' + now.toString(36) + '-' + idx,
        invocation_index: idx,
        captured_at: isoLocal(now),
        capture_source: 'stage222_runtime_observer',
        data_origin: 'wechat_runtime',
        capture_status: threw ? 'error' : 'ok',
        capture_error: null,
        original_threw: !!threw,
        original_error: threw ? errInfo : null,
        truncated: false,
        truncation_notes: [],
        process: PROCESS,
        observer: observerMeta(),
        timing: {wall_time_ms: now, elapsed_since_wrapper_install_ms: tStart - state.installedAt},
        async_load_mode: !!(mgr && mgr.m_isAsyncLoadMode),
        event_id_begin: evBegin,
        event_id_end: evEnd,
        dependent_on_events_parameter: depParam,
        async_load_definition_count: defs.length,
        async_load_definitions: defs,
        generated_split_map_count: splits.length,
        generated_split_map: splits,
        notes: 'Captured via lsposed_java_v8_prelude_wrapper passthrough after original SetLoadDefs invocation.',
        source_note: 'Captured after InGameAsyncLoadUIManager.SetLoadDefs invocation; original method executed unchanged.'
      };
    }
    function hookClass(cls) {
      try {
        if (typeof cls !== 'function' || !cls.prototype) { return false; }
        var proto = cls.prototype;
        var orig = proto.SetLoadDefs;
        if (typeof orig !== 'function') { return false; }
        if (orig.__stage222_wrapped) { state.wrapped = true; status('hook_ok', {cls: String(cls.name || ''), already: true}); return true; }
        var wrapper = function() {
          var tStart = Date.now();
          var args = arguments;
          var ret;
          var threw = false;
          var errInfo = null;
          try {
            ret = orig.apply(this, args);
          } catch (e) {
            threw = true;
            errInfo = errObj(e);
            throw e;
          } finally {
            try {
              var rec = buildRecord(this, args, ret, threw, errInfo, tStart);
              appendRecord(rec);
            } catch (ce) {
              try { writeError('after_original', ce, state.count); } catch(_) {}
            }
          }
          return ret;
        };
        try { wrapper.__stage222_wrapped = true; } catch(_) {}
        try {
          proto.SetLoadDefs = wrapper;
        } catch (e) {
          try { Object.defineProperty(proto, 'SetLoadDefs', {value: wrapper, writable: true, configurable: true}); }
          catch (e2) { return false; }
        }
        state.wrapped = true;
        try { state.clsName = String(cls.name || ''); } catch(_) {}
        status('hook_ok', {cls: state.clsName, already: false});
        return true;
      } catch(_) { return false; }
    }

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

    function wrapModule144(rt) {
      try {
        if (!rt || !rt.m) { return false; }
        var f = rt.m[144];
        if (typeof f !== 'function') { return false; }
        if (f.__stage222_wrapped) { return true; }
        var wf = function() {
          var exp = f.apply(this, arguments);
          try {
            var ex = (arguments && arguments.length > 1 && arguments[1]) ? arguments[1] : exp;
            var cls = null;
            try { if (ex && ex.h) { cls = ex.h; } } catch(_) {}
            status('m144_factory', {hasExp: !!exp, hasEx: !!ex, hasH: !!cls, cls: cls ? String(cls.name || '') : ''});
            if (cls) { hookClass(cls); }
          } catch(_) {}
          return exp;
        };
        try { wf.__stage222_wrapped = true; } catch(_) {}
        rt.m[144] = wf;
        status('m144_wrapped', {});
        return true;
      } catch(_) { return false; }
    }
    var req = null;
    try { if (typeof require === 'function') { req = require; } } catch(_) {}
    if (!req) { try { if (G && typeof G.require === 'function') { req = G.require; } } catch(_) {} }
    var rt = null;
    try { if (req) { rt = req('src/Unity/runtime.js'); } } catch(e) { info.rtErr = String(e); }
    if (!rt) { try { if (req) { rt = req('../runtime.js'); } } catch(_) {} }
    if (rt) {
      info.rt = true;
      state.rt = rt;
      info.rtC = typeof rt.C;
      info.rtD = typeof rt.d;
      info.m144before = !!(rt.m && rt.m[144]);
      try {
        info.rtMCount0 = Object.keys(rt.m || {}).length;
        info.rtKeys = Object.keys(rt).slice(0, 20);
        info.reqKeys = Object.keys(req || {}).slice(0, 30);
        info.reqHead = String(req).slice(0, 200);
        info.launcherType = (typeof launcher !== 'undefined') ? typeof launcher : 'undefined';
        if (typeof launcher !== 'undefined' && launcher) { info.launcherKeys = Object.keys(launcher).slice(0, 30); }
        info.defineType = (typeof define !== 'undefined') ? typeof define : 'undefined';
      } catch(e0) { info.diagErr = String(e0); }
      try {
        if (typeof rt.C === 'function' && !rt.C.__stage222_wrapped) {
          var origC = rt.C;
          var wc = function() {
            try { status('rtC_enter', {}); } catch(_) {}
            var r = origC.apply(this, arguments);
            try {
              status('rtC', {has144: !!(rt.m && rt.m[144])});
              wrapModule144(rt);
            } catch(_) {}
            return r;
          };
          try { wc.__stage222_wrapped = true; } catch(_) {}
          rt.C = wc;
          info.cWrapped = true;
        }
      } catch(e) { info.cErr = String(e); }
      try {
        if (typeof rt.d === 'function' && !rt.d.__stage222_wrapped) {
          var origD = rt.d;
          var wd = function(exports, getters) {
            try {
              if (getters && typeof getters === 'object') {
                for (var k in getters) {
                  if (Object.prototype.hasOwnProperty.call(getters, k) && typeof getters[k] === 'function' && !getters[k].__stage222_gw) {
                    var ng = (function(origG) {
                      return function() {
                        var val = origG();
                        try {
                          if (typeof val === 'function' && val.prototype) {
                            if (typeof val.prototype.SetLoadDefs === 'function') {
                              status('getter_hit', {cls: String(val.name || '')});
                              hookClass(val);
                            }
                            hookProtocolClass(val);
                          }
                        } catch(_) {}
                        return val;
                      };
                    })(getters[k]);
                    try { ng.__stage222_gw = true; } catch(_) {}
                    try { getters[k] = ng; } catch(_) {}
                  }
                }
              }
            } catch(_) {}
            return origD.apply(this, arguments);
          };
          try { wd.__stage222_wrapped = true; } catch(_) {}
          rt.d = wd;
          info.dWrapped = true;
        }
      } catch(e) { info.dErr = String(e); }
      try { if (wrapModule144(rt)) { info.m144wrapped = true; } } catch(_) {}
    }
    try {
      var gDefine = null;
      try { if (typeof define === 'function') { gDefine = define; } } catch(_) {}
      if (!gDefine) { try { if (G && typeof G.define === 'function') { gDefine = G.define; } } catch(_) {} }
      info.defineType2 = gDefine ? 'function' : 'undefined';
      if (gDefine && !gDefine.__stage222_wrapped) {
        var hookRealRuntime = function(rr, tag) {
          if (!rr) { return; }
          try { status(tag + '_rt', {same: (rr === state.rt), mCount: Object.keys(rr.m || {}).length, hasC: typeof rr.C, hasD: typeof rr.d, has144: !!(rr.m && rr.m[144])}); } catch(_) {}
          try { state.rt = rr; } catch(_) {}
          try {
            if (typeof rr.C === 'function' && !rr.C.__stage222_wrapped) {
              var rc0 = rr.C;
              var rcw = function() {
                try { status(tag + '_rtC_enter', {}); } catch(_) {}
                var rrRet = rc0.apply(this, arguments);
                try {
                  status(tag + '_rtC', {has144: !!(rr.m && rr.m[144]), mCount: Object.keys(rr.m || {}).length});
                  wrapModule144(rr);
                } catch(_) {}
                return rrRet;
              };
              try { rcw.__stage222_wrapped = true; } catch(_) {}
              rr.C = rcw;
              status(tag + '_C_wrapped', {});
            }
          } catch(e1) { status(tag + '_C_err', {msg: String(e1)}); }
          try {
            if (typeof rr.d === 'function' && !rr.d.__stage222_wrapped) {
              var rd0 = rr.d;
              var rdw = function(exports, getters) {
                try {
                  if (getters && typeof getters === 'object') {
                    for (var k in getters) {
                      if (Object.prototype.hasOwnProperty.call(getters, k) && typeof getters[k] === 'function' && !getters[k].__stage222_gw) {
                        var ng = (function(origG) {
                          return function() {
                            var val = origG();
                            try {
                              if (typeof val === 'function' && val.prototype) {
                                if (typeof val.prototype.SetLoadDefs === 'function') {
                                  status(tag + '_getter_hit', {cls: String(val.name || '')});
                                  hookClass(val);
                                }
                                hookProtocolClass(val);
                              }
                            } catch(_) {}
                            return val;
                          };
                        })(getters[k]);
                        try { ng.__stage222_gw = true; } catch(_) {}
                        try { getters[k] = ng; } catch(_) {}
                      }
                    }
                  }
                } catch(_) {}
                return rd0.apply(this, arguments);
              };
              try { rdw.__stage222_wrapped = true; } catch(_) {}
              rr.d = rdw;
              status(tag + '_D_wrapped', {});
            }
          } catch(e2) { status(tag + '_D_err', {msg: String(e2)}); }
          try { wrapModule144(rr); } catch(_) {}
        };
        var wdef = function() {
          try {
            var did = (arguments.length > 0) ? arguments[0] : null;
            status('define_call', {id: String(did)});
            var dfac = (arguments.length > 1) ? arguments[1] : null;
            if (typeof did === 'string' && did.indexOf('ModuleInGameBase') !== -1 && typeof dfac === 'function' && !dfac.__stage222_wrapped) {
              var wfac = function(rq, mod, ex) {
                try {
                  status('migb_define_factory', {rqType: typeof rq, rqSame: (rq === req), hasMod: !!mod, hasEx: !!ex});
                  var realRt = null;
                  try { realRt = rq('../runtime.js'); } catch(ea) { status('migb_rq_err', {msg: String(ea)}); }
                  if (realRt) { hookRealRuntime(realRt, 'real'); }
                } catch(eb) { status('migb_define_err', {msg: String(eb)}); }
                return dfac.apply(this, arguments);
              };
              try { wfac.__stage222_wrapped = true; } catch(_) {}
              try { arguments[1] = wfac; } catch(ec) { status('define_setarg_err', {msg: String(ec)}); }
            }
          } catch(ed) { status('define_wrap_err', {msg: String(ed)}); }
          return gDefine.apply(this, arguments);
        };
        try { wdef.__stage222_wrapped = true; } catch(_) {}
        var defAssigned = false;
        try { define = wdef; defAssigned = true; } catch(e3) {}
        if (!defAssigned) { try { G.define = wdef; defAssigned = true; } catch(e4) {} }
        info.defineWrapped = defAssigned;
        status('define_wrapped', {ok: defAssigned});
      }
    } catch(e5) { info.defErr = String(e5); }
    try {
      if (typeof launcher !== 'undefined' && launcher) {
        if (typeof launcher.registerBuildinModule === 'function' && !launcher.registerBuildinModule.__stage222_wrapped) {
          var origReg = launcher.registerBuildinModule;
          var wreg = function(name, cb) {
            try {
              status('reg_buildin', {name: String(name), cbType: typeof cb});
              if (typeof cb === 'function' && !cb.__stage222_wrapped) {
                var origCb = cb;
                var wcb = function() {
                  try { status('buildin_cb_enter', {name: String(name)}); } catch(_) {}
                  try {
                    return origCb.apply(this, arguments);
                  } finally {
                    try { status('buildin_cb_exit', {name: String(name), mCount: Object.keys((state.rt && state.rt.m) || {}).length, has144: !!(state.rt && state.rt.m && state.rt.m[144])}); } catch(_) {}
                  }
                };
                try { wcb.__stage222_wrapped = true; } catch(_) {}
                return origReg.call(this, name, wcb);
              }
            } catch(_) {}
            return origReg.apply(this, arguments);
          };
          try { wreg.__stage222_wrapped = true; } catch(_) {}
          try { launcher.registerBuildinModule = wreg; info.launcherRegWrapped = true; } catch(_) {}
        }
        if (typeof launcher.require === 'function' && !launcher.require.__stage222_wrapped) {
          var origLReq = launcher.require;
          var wlreq = function(name) {
            try { status('launcher_require', {name: String(name)}); } catch(_) {}
            var rr = origLReq.apply(this, arguments);
            try { status('launcher_require_ret', {name: String(name), rType: typeof rr, has: !!rr}); } catch(_) {}
            return rr;
          };
          try { wlreq.__stage222_wrapped = true; } catch(_) {}
          try { launcher.require = wlreq; info.launcherReqWrapped = true; } catch(_) {}
        }
        if (typeof launcher.switchToUnity === 'function' && !launcher.switchToUnity.__stage222_wrapped) {
          var origS2U = launcher.switchToUnity;
          var ws2u = function() {
            try { status('switch_to_unity', {}); } catch(_) {}
            return origS2U.apply(this, arguments);
          };
          try { ws2u.__stage222_wrapped = true; } catch(_) {}
          try { launcher.switchToUnity = ws2u; info.switchUnityWrapped = true; } catch(_) {}
        }
        if (typeof launcher.switchToCocos === 'function' && !launcher.switchToCocos.__stage222_wrapped) {
          var origS2C = launcher.switchToCocos;
          var ws2c = function() {
            try { status('switch_to_cocos', {}); } catch(_) {}
            return origS2C.apply(this, arguments);
          };
          try { ws2c.__stage222_wrapped = true; } catch(_) {}
          try { launcher.switchToCocos = ws2c; info.switchCocosWrapped = true; } catch(_) {}
        }
        try {
          if (typeof window !== 'undefined' && window.PuertsWebGL) { info.puertsInited = window.PuertsWebGL.inited; }
        } catch(_) {}
      }
    } catch(e6) { info.launcherErr = String(e6); }
    info.installed = !!(rt && (info.cWrapped || info.dWrapped || info.m144wrapped || info.m144before || info.defineWrapped));
    state.info = info;
    status('install', {installed: info.installed});
    return JSON.stringify(info);
  } catch (e) {
    return 'ERR:' + String(e);
  }
})();
