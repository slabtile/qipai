'use strict';
const assert = require('assert');
const fs = require('fs');
const vm = require('vm');
const path = require('path');
const prelude = fs.readFileSync(path.join(__dirname, '../src/ai_prelude.js'), 'utf8');

function makeContext({counts, trust = 1, playMode = 53, playingMethod = 7, currentMaxOrder = 3}) {
  const cache = Object.create(null);
  const runtime = function(id) {
    if (cache[id]) return cache[id].exports;
    const factory = runtime.m[id];
    if (typeof factory !== 'function') throw new Error('missing module ' + id);
    const module = {exports:{}};
    cache[id] = module;
    factory(module, module.exports, runtime);
    return module.exports;
  };
  runtime.m = Object.create(null);
  runtime.c = cache;
  runtime.d = function(exports, getters) {
    for (const [key, getter] of Object.entries(getters)) {
      Object.defineProperty(exports, key, {enumerable:true, configurable:true, get:getter});
    }
  };
  runtime.C = function() {};

  class OrderService {
    ReqOrder(order) { this.lastOrder = Number(order); return this.lastOrder; }
  }
  runtime.m[58597] = function(module, exports, req) {
    req.d(exports, {w:()=>OrderService});
  };

  const levels = {
    CARD_LEVEL_3:1, CARD_LEVEL_4:2, CARD_LEVEL_5:3, CARD_LEVEL_6:4,
    CARD_LEVEL_9:7, CARD_LEVEL_10:8, CARD_LEVEL_Q:10, CARD_LEVEL_K:11,
    CARD_LEVEL_A:12, CARD_LEVEL_2:13, CARD_LEVEL_SMALLJOKER:14,
    CARD_LEVEL_BIGJOKER:15, LEVEL_NUMBER:16
  };
  runtime.m[12432] = (m,e,req)=>req.d(e,Object.fromEntries(Object.entries(levels).map(([k,v])=>[k,()=>v])));
  runtime.m[26701] = (m,e,req)=>req.d(e,{CCardTypeFactory:()=>({GetInstancePtr:()=>({GetPlayingMethod:()=>playingMethod})})});
  runtime.m[27744] = (m,e,req)=>req.d(e,{E:()=>({getInstance:()=>({GetPlayerDataByViewChair:()=>({Trust:trust})})})});
  runtime.m[79572] = (m,e,req)=>req.d(e,{O:()=>({getInstance:()=>({GetHandCards:()=>({Size:()=>counts.reduce((a,b)=>a+b,0),GetLevelTuple:(arr)=>{for(let i=0;i<counts.length;i++)arr[i]=counts[i];}})})})});
  runtime.m[65512] = (m,e,req)=>req.d(e,{k:()=>({getInstance:()=>({GetPlayerMaxOrderScore:()=>currentMaxOrder})})});
  runtime.m[44288] = (m,e,req)=>req.d(e,{F:()=>({ClientTrust:1})});
  runtime.m[74918] = (m,e,req)=>req.d(e,{F:()=>({GetPlayModeBySceneID:()=>playMode,Is4PMode:(v)=>v===53||v===105})});
  runtime.m[10236] = (m,e,req)=>req.d(e,{n:()=>({SceneID:12345})});

  const files = Object.create(null);
  const fakeFs = {
    readFileSync(p) { if (!(p in files)) throw new Error('ENOENT'); return files[p]; },
    writeFileSync(p, data) { files[p] = String(data); }
  };
  const wx = {env:{USER_DATA_PATH:'/virtual'},getFileSystemManager:()=>fakeFs};
  const GameGlobal = {};
  const context = {
    GameGlobal, wx, require:(name)=>name==='src/Unity/runtime.js'?runtime:null,
    setTimeout, clearTimeout, Date, JSON, Object, Array, Number, String, Math,
    isFinite, console
  };
  vm.runInNewContext(prelude, context, {filename:'ai_prelude.js'});
  // The module factory is wrapped and the cached class has its ReqOrder patched.
  const serviceClass = runtime(58597).w;
  return {service:new serviceClass(), files, state:GameGlobal.__ddz_ai_enhance};
}

function hand(overrides = {}) {
  const c = Array(16).fill(0);
  for (let i=1;i<=13;i++) c[i]=1;
  Object.assign(c, overrides);
  return c;
}

// A weak 25-card hand must retain the original pass.
{
  const counts = Array(16).fill(0);
  for (let i=1;i<=8;i++) counts[i]=3;
  counts[9]=1;
  counts[10]=0;
  const ctx=makeContext({counts});
  assert.strictEqual(ctx.service.ReqOrder(3),3);
  assert.strictEqual(ctx.service.lastOrder,3);
}

// Two-deck four-player strong hand: two 4-card bombs and four jokers => 3-point bid.
{
  const counts=Array(16).fill(0);
  counts[13]=4; counts[12]=3; counts[11]=4; counts[10]=2;
  counts[14]=2; counts[15]=2; counts[9]=2; counts[8]=2; counts[7]=2; counts[6]=2;
  const ctx=makeContext({counts});
  assert.strictEqual(ctx.service.ReqOrder(3),6);
  assert.strictEqual(ctx.service.lastOrder,6);
}

// If another player has already bid two points, only a qualifying three-point raise is allowed.
{
  const counts=Array(16).fill(0);
  counts[13]=4; counts[12]=3; counts[11]=4; counts[10]=2;
  counts[14]=2; counts[15]=2; counts[9]=2; counts[8]=2; counts[7]=2; counts[6]=2;
  const ctx=makeContext({counts,currentMaxOrder:5});
  assert.strictEqual(ctx.service.ReqOrder(3),6);
}

// No changes for manual play (Trust.Normal), server trust, or non-four-player mode.
{
  const counts=Array(16).fill(0);
  counts[13]=4; counts[12]=3; counts[11]=4; counts[10]=2;
  counts[14]=2; counts[15]=2; counts[9]=2; counts[8]=2; counts[7]=2; counts[6]=2;
  assert.strictEqual(makeContext({counts,trust:0}).service.ReqOrder(3),3);
  assert.strictEqual(makeContext({counts,trust:16}).service.ReqOrder(3),3);
  assert.strictEqual(makeContext({counts,playMode:0,playingMethod:0}).service.ReqOrder(3),3);
}

console.log('Stage AI hook tests passed');
