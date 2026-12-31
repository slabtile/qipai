#!/usr/bin/env node
const fs = require('fs');
const vm = require('vm');
const path = require('path');
const root = path.resolve(__dirname, '../../..');
const preludePath = path.join(root, 'recovery_stages/stage240/observer_patch/p3_prelude_stage240.js');
const source = fs.readFileSync(preludePath, 'utf8').replace('__S222_PID__', '1234');
const memory = Object.create(null);
const fakeFs = {
  readFileSync(p) { if (!(p in memory)) throw new Error('ENOENT'); return memory[p]; },
  writeFileSync(p, value) { memory[p] = String(value); }
};
const runtime = {
  m: {144: function DummyModule() {}},
  C: function() {},
  d: function(exports, getters) {
    for (const [key, getter] of Object.entries(getters)) {
      Object.defineProperty(exports, key, {enumerable: true, configurable: true, get: getter});
    }
  }
};
global.GameGlobal = {};
global.wx = {env:{USER_DATA_PATH:'/virtual'},getFileSystemManager:()=>fakeFs};
global.require = () => runtime;
vm.runInThisContext(source, {filename:'p3_prelude_stage240.js'});
class Dispatcher {
  OnGameSvrMsg() { return 'dispatch-ok'; }
}
class RoomHandler {
  OnRoomNotify() { return 'room-ok'; }
  OnGameStart() { return 'start-ok'; }
}
const dispatcherExports = {};
runtime.d(dispatcherExports, {c:()=>Dispatcher});
const D = dispatcherExports.c;
const result = new D().OnGameSvrMsg(109076, {
  EventID:5, PlayerID:777, OtherInfoNum:1,
  OtherInfo:[{Type:10006,Value:{Money:123456,PlayerUin:777}}]
}, 0);
if (result !== 'dispatch-ok') throw new Error('dispatcher return changed');
const roomExports = {};
runtime.d(roomExports, {A:()=>RoomHandler});
const R = roomExports.A;
const handler = new R();
if (handler.OnRoomNotify(0, new Uint8Array([9,8,7])) !== 'room-ok') throw new Error('room return changed');
if (handler.OnGameStart(0, {EventID:5,OtherInfoNum:1,OtherInfo:[{Type:10013,Value:{nStandUpReason:4,PlayerUin:777}}]}) !== 'start-ok') throw new Error('game start return changed');
const outPath = '/virtual/DDZ_Stage240_OtherInfo_Protocol_Capture.json';
if (!(outPath in memory)) throw new Error('capture file not written');
const capture = JSON.parse(memory[outPath]);
if (capture.records.length !== 3) throw new Error('expected 3 records, got '+capture.records.length);
const serialized = JSON.stringify(capture);
for (const secret of ['123456','777','nStandUpReason:4','PlayerID','raw bytes']) {
  if (serialized.includes(secret)) throw new Error('sensitive/raw content leaked: '+secret);
}
if (!serialized.includes('PlayerUin') || !serialized.includes('10006') || !serialized.includes('10013')) {
  throw new Error('expected Type IDs and Value key names missing');
}
const roomRecord = capture.records.find(r=>r.entry_point==='OnRoomNotify');
const gameRecord = capture.records.find(r=>r.entry_point==='OnGameStart');
if (!roomRecord || roomRecord.encoded_payload_byte_length !== 3) throw new Error('room notify byte length mismatch');
if (!gameRecord || gameRecord.items[0].value_keys.indexOf('nStandUpReason') < 0) throw new Error('Value key summary missing');
console.log(JSON.stringify({status:'ok',records:capture.records.length,raw_values_excluded:true,pass_through:true},null,2));
