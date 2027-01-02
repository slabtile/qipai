'use strict';
const assert = require('assert');
const fs = require('fs');
const vm = require('vm');
const path = require('path');
const prelude = fs.readFileSync(path.join(__dirname, '../src/ai_prelude.js'), 'utf8');
const { DEFAULT_CONFIG } = require('../src/bid_evaluator.js');

const CONFIG_PATH = '/virtual/DDZ_AI_Enhance_Config.json';
const LOG_PATH = '/virtual/DDZ_AI_Enhance_Log.json';
const STATUS_PATH = '/virtual/DDZ_AI_Enhance_Status.json';

const LEVELS = {
  CARD_LEVEL_3: 1, CARD_LEVEL_4: 2, CARD_LEVEL_5: 3, CARD_LEVEL_6: 4,
  CARD_LEVEL_9: 7, CARD_LEVEL_10: 8, CARD_LEVEL_Q: 10, CARD_LEVEL_K: 11,
  CARD_LEVEL_A: 12, CARD_LEVEL_2: 13, CARD_LEVEL_SMALLJOKER: 14,
  CARD_LEVEL_BIGJOKER: 15, LEVEL_NUMBER: 16
};

function buildRuntime(opts = {}) {
  const cache = Object.create(null);
  const rt = function(id) {
    const key = Number(id);
    if (cache[key]) return cache[key].exports;
    const factory = rt.m[key];
    if (typeof factory !== 'function') throw new Error('missing module ' + id);
    if (key === 58597 && rt.__evalFailsRemaining > 0) {
      rt.__evalFailsRemaining--;
      throw new Error('module eval deferred');
    }
    if (key === 58597) rt.__factory58597Calls++;
    const module = { exports: {} };
    cache[key] = module;
    factory(module, module.exports, rt);
    return module.exports;
  };
  rt.m = Object.create(null);
  rt.c = cache;
  rt.d = function(exports, getters) {
    for (const [key, getter] of Object.entries(getters)) {
      Object.defineProperty(exports, key, { enumerable: true, configurable: true, get: getter });
    }
  };
  rt.C = function() {};
  rt.__evalFailsRemaining = Number(opts.evalFailsFirst || 0);
  rt.__factory58597Calls = 0;

  const trust = opts.trust === undefined ? 1 : opts.trust;
  const playMode = opts.playMode === undefined ? 53 : opts.playMode;
  const playingMethod = opts.playingMethod === undefined ? 7 : opts.playingMethod;
  const currentMaxOrder = opts.currentMaxOrder === undefined ? 3 : opts.currentMaxOrder;
  const counts = opts.counts || weakHand();
  const handSizeRef = () => counts.reduce((a, b) => a + b, 0);

  class OrderService {
    ReqOrder(order) {
      const args = Array.prototype.slice.call(arguments);
      this.lastOrder = order;
      this.lastArgs = args;
      this.lastThis = this;
      if (Number(order) === 99) throw new Error('orig_reqorder_boom');
      return 'ret:' + order + ':' + args.length;
    }
  }
  class NoReqOrderService { Test() { return 1; } }

  const shape = opts.exportsShape || 'normal';
  rt.__add58597 = function() {
    if (rt.m[58597]) return;
    if (shape === 'noW') {
      rt.m[58597] = function(module, exports) { exports.other = 1; };
    } else if (shape === 'wGetterThrows') {
      rt.m[58597] = function(module, exports) {
        Object.defineProperty(exports, 'w', { enumerable: true, get() { throw new Error('w_getter_boom'); } });
      };
    } else if (shape === 'noReqOrder') {
      rt.m[58597] = function(module, exports, req) { req.d(exports, { w: () => NoReqOrderService }); };
    } else {
      rt.m[58597] = function(module, exports, req) { req.d(exports, { w: () => OrderService }); };
    }
  };
  if (opts.with58597 !== false) rt.__add58597();

  rt.m[12432] = (m, e, req) => req.d(e, Object.fromEntries(Object.entries(LEVELS).map(([k, v]) => [k, () => v])));
  rt.m[26701] = (m, e, req) => req.d(e, { CCardTypeFactory: () => ({ GetInstancePtr: () => ({ GetPlayingMethod: () => playingMethod }) }) });
  rt.m[27744] = (m, e, req) => req.d(e, { E: () => ({ getInstance: () => ({ GetPlayerDataByViewChair: () => ({ Trust: trust }) }) }) });
  rt.m[79572] = (m, e, req) => req.d(e, {
    O: () => ({ getInstance: () => ({ GetHandCards: () => ({
      Size: () => handSizeRef(),
      GetLevelTuple: (arr) => { for (let i = 0; i < counts.length; i++) arr[i] = counts[i]; }
    }) }) })
  });
  rt.m[65512] = (m, e, req) => req.d(e, { k: () => ({ getInstance: () => ({ GetPlayerMaxOrderScore: () => currentMaxOrder }) }) });
  rt.m[44288] = (m, e, req) => req.d(e, { F: () => ({ ClientTrust: 1 }) });
  rt.m[74918] = (m, e, req) => req.d(e, { F: () => ({ GetPlayModeBySceneID: () => playMode, Is4PMode: (v) => v === 53 || v === 105 }) });
  rt.m[10236] = (m, e, req) => req.d(e, { n: () => ({ SceneID: 12345 }) });

  if (opts.preEvaluated) rt(58597);
  return rt;
}

function weakHand() {
  const counts = Array(16).fill(0);
  for (let i = 1; i <= 8; i++) counts[i] = 3;
  counts[9] = 1;
  return counts;
}

function strongHand() {
  // Qualifies under the 2027-01-02 bomb rule: five four-of-a-kind bombs.
  const counts = Array(16).fill(0);
  counts[13] = 4; counts[12] = 4; counts[11] = 4; counts[10] = 4; counts[9] = 4;
  counts[8] = 1; counts[7] = 1; counts[6] = 1; counts[5] = 1; counts[4] = 1;
  return counts;
}

function makeEnv(opts = {}) {
  const files = Object.assign(Object.create(null), opts.files || {});
  const timers = [];
  const consoleLines = [];
  const fakeFs = {
    readFileSync(p) { if (!(p in files)) throw new Error('ENOENT ' + p); return files[p]; },
    writeFileSync(p, data) { files[p] = String(data); }
  };
  const wxObj = { env: { USER_DATA_PATH: '/virtual' }, getFileSystemManager: () => fakeFs };
  const GameGlobal = {};
  const context = {
    GameGlobal,
    setTimeout: (fn, ms) => { timers.push(fn); return timers.length; },
    clearTimeout: () => {},
    Date, JSON, Object, Array, Number, String, Math, isFinite,
    console: { log: (...a) => consoleLines.push(a.join(' ')) }
  };
  if (opts.wx !== false) context.wx = wxObj;

  let runtime = null;
  function attachRuntime(rt) {
    runtime = rt;
    context.require = (name) => (name === 'src/Unity/runtime.js' || name === '../runtime.js') ? runtime : null;
  }
  if (opts.runtime !== null) attachRuntime(buildRuntime(opts));

  function runPrelude() {
    vm.runInNewContext(prelude, context, { filename: 'ai_prelude.js' });
  }
  function runTimerSteps(maxSteps) {
    let n = 0;
    while (timers.length && n < maxSteps) {
      const fn = timers.shift();
      fn();
      n++;
    }
    return n;
  }
  function runTimers() { return runTimerSteps(20000); }

  return {
    context, files, timers, consoleLines, GameGlobal,
    getRuntime: () => runtime,
    attachRuntime,
    attachWx: () => { context.wx = wxObj; },
    runPrelude, runTimers, runTimerSteps,
    state: () => GameGlobal.__ddz_ai_enhance,
    readJson: (p) => JSON.parse(files[p]),
    records: () => {
      // Play/bid records are written through a short debounce to keep the
      // synchronous trust-give path free of full JSON read/serialize/write I/O.
      runTimerSteps(10);
      if (!(LOG_PATH in files)) return [];
      const parsed = JSON.parse(files[LOG_PATH]);
      return Array.isArray(parsed.records) ? parsed.records : [];
    }
  };
}

function readyEnv(opts = {}) {
  const env = makeEnv(opts);
  env.runPrelude();
  env.runTimers();
  return env;
}

function assertBaseState(state) {
  assert.strictEqual(state.version, 'v3');
  assert.strictEqual(state.preludeStarted, true);
  assert.strictEqual(state.installed, true);
}

function consoleHas(env, needle) {
  return env.consoleLines.some((line) => line.includes('[DDZAI][JS]') && line.includes(needle));
}

// 1. Weak 25-card hand keeps the original pass (3) and logs originalOrder/finalOrder.
{
  const env = readyEnv({ counts: weakHand() });
  const state = env.state();
  assertBaseState(state);
  assert.strictEqual(state.storageReady, true);
  assert.strictEqual(state.runtimeFound, true);
  assert.strictEqual(state.factoryWrapped, true);
  assert.strictEqual(state.serviceClassFound, true);
  assert.strictEqual(state.hooked, true);
  assert.strictEqual(state.lastStage, 'req_order_hook_installed');
  const rt = env.getRuntime();
  const svc = new (rt(58597).w)();
  assert.strictEqual(svc.ReqOrder(3), 'ret:3:1');
  assert.strictEqual(svc.lastOrder, 3);
  const records = env.records();
  const decision = records[records.length - 1];
  assert.strictEqual(decision.originalOrder, 3);
  assert.strictEqual(decision.finalOrder, 3);
  assert.strictEqual(decision.reason, 'below_bid_threshold');
  assert.ok(consoleHas(env, 'req_order_decided originalOrder=3 finalOrder=3'));
  const status = env.readJson(STATUS_PATH);
  assert.strictEqual(status.schema, 'ddz.ai_enhance_status.v2');
  assert.strictEqual(status.hooked, true);
}

// 2. Strong hand raises 3 -> 4 (capped at one point) and the original method still runs with preserved this/args/return.
{
  const env = readyEnv({ counts: strongHand() });
  const rt = env.getRuntime();
  const Service = rt(58597).w;
  const svc = new Service();
  assert.strictEqual(svc.ReqOrder(3, 'extra'), 'ret:4:2');
  assert.strictEqual(svc.lastThis, svc);
  assert.strictEqual(svc.lastArgs.length, 2);
  assert.strictEqual(svc.lastArgs[0], 4);
  assert.strictEqual(svc.lastArgs[1], 'extra');
  const records = env.records();
  const decision = records[records.length - 1];
  assert.strictEqual(decision.originalOrder, 3);
  assert.strictEqual(decision.finalOrder, 4);
  assert.strictEqual(decision.reason, 'strong_hand');
  assert.strictEqual(decision.handSize, 25);
  assert.strictEqual(decision.trust, 1);
  assert.strictEqual(decision.playMode, 53);
  assert.strictEqual(decision.playingMethod, 7);
}

// 3. Current max order 5: the capped one-point bid (4) is not above it -> pass.
{
  const env = readyEnv({ counts: strongHand(), currentMaxOrder: 5 });
  const svc = new (env.getRuntime()(58597).w)();
  assert.strictEqual(svc.ReqOrder(3), 'ret:3:1');
}

// 4. ReqOrder(4/5/6) passes through untouched and is not evaluated.
{
  const env = readyEnv({ counts: strongHand() });
  const svc = new (env.getRuntime()(58597).w)();
  const before = env.records().length;
  assert.strictEqual(svc.ReqOrder(4), 'ret:4:1');
  assert.strictEqual(svc.ReqOrder(5, 'x'), 'ret:5:2');
  assert.strictEqual(svc.ReqOrder(6), 'ret:6:1');
  assert.strictEqual(svc.lastOrder, 6);
  assert.strictEqual(env.records().length, before);
}

// 5. Original return value and exceptions are preserved for pass-through values.
{
  const env = readyEnv({ counts: strongHand() });
  const svc = new (env.getRuntime()(58597).w)();
  assert.throws(() => svc.ReqOrder(99), /orig_reqorder_boom/);
  assert.strictEqual(svc.ReqOrder(4), 'ret:4:1');
}

// 6. Manual trust (Normal), server trust, and non-four-player modes pass through.
{
  assert.strictEqual(new (readyEnv({ counts: strongHand(), trust: 0 }).getRuntime()(58597).w)().ReqOrder(3), 'ret:3:1');
  assert.strictEqual(new (readyEnv({ counts: strongHand(), trust: 16 }).getRuntime()(58597).w)().ReqOrder(3), 'ret:3:1');
  assert.strictEqual(new (readyEnv({ counts: strongHand(), playMode: 0, playingMethod: 0 }).getRuntime()(58597).w)().ReqOrder(3), 'ret:3:1');
  assert.strictEqual(new (readyEnv({ counts: strongHand(), playMode: 105 }).getRuntime()(58597).w)().ReqOrder(3), 'ret:4:1');
}

// 7. Decision context error still forwards original 3 and runs the original method.
{
  const env = readyEnv({ counts: strongHand() });
  const rt = env.getRuntime();
  const svc = new (rt(58597).w)();
  delete rt.c[65512];
  rt.m[65512] = function() { throw new Error('context_boom'); };
  assert.strictEqual(svc.ReqOrder(3), 'ret:3:1');
  const records = env.records();
  const record = records[records.length - 1];
  assert.strictEqual(record.originalOrder, 3);
  assert.strictEqual(record.finalOrder, 3);
  assert.strictEqual(record.reason, 'required_module_missing');
  assert.deepStrictEqual(record.missingModules, [65512]);
}

// 8. Runtime missing at first, then arrives late -> retry locates it and hooks.
{
  const env = makeEnv({ runtime: null });
  env.runPrelude();
  env.runTimerSteps(3);
  assert.strictEqual(env.state().runtimeFound, false);
  assert.strictEqual(env.state().lastStage, 'storage_ready');
  assert.ok(consoleHas(env, 'runtime_not_found attempt=1'));
  env.attachRuntime(buildRuntime({ counts: strongHand() }));
  env.runTimers();
  const state = env.state();
  assert.strictEqual(state.runtimeFound, true);
  assert.strictEqual(state.hooked, true);
  const svc = new (env.getRuntime()(58597).w)();
  assert.strictEqual(svc.ReqOrder(3), 'ret:4:1');
}

// 9. Runtime never appears -> explicit runtime_not_found stage.
{
  const env = makeEnv({ runtime: null });
  env.runPrelude();
  env.runTimers();
  const state = env.state();
  assert.strictEqual(state.runtimeFound, false);
  assert.strictEqual(state.lastStage, 'runtime_not_found');
  assert.ok(consoleHas(env, 'runtime_not_found'));
}

// 10. Module 58597 missing at first, appears later -> wrapped and hooked via poll.
{
  const env = makeEnv({ counts: strongHand(), with58597: false });
  env.runPrelude();
  env.runTimerSteps(10);
  let state = env.state();
  assert.strictEqual(state.runtimeFound, true);
  assert.strictEqual(state.factoryWrapped, false);
  assert.strictEqual(state.hooked, false);
  assert.strictEqual(state.lastStage, 'module_58597_missing');
  const rt = env.getRuntime();
  rt.__add58597();
  env.runTimers();
  state = env.state();
  assert.strictEqual(state.factoryWrapped, true);
  assert.strictEqual(state.serviceClassFound, true);
  assert.strictEqual(state.hooked, true);
  assert.strictEqual(state.lastStage, 'req_order_hook_installed');
  assert.strictEqual(new (rt(58597).w)().ReqOrder(3), 'ret:4:1');
}

// 11. Module 58597 already evaluated before prelude -> cached export path hooks.
{
  const env = readyEnv({ counts: strongHand(), preEvaluated: true });
  const rt = env.getRuntime();
  const state = env.state();
  assert.strictEqual(state.factoryWrapped, true);
  assert.strictEqual(state.serviceClassFound, true);
  assert.strictEqual(state.hooked, true);
  assert.strictEqual(rt.__factory58597Calls, 1, 'cached module must not be re-created');
  assert.strictEqual(new (rt(58597).w)().ReqOrder(3), 'ret:4:1');
}

// 12. First module evaluation throws -> deferred, later poll retries and hooks.
{
  const env = readyEnv({ counts: strongHand(), evalFailsFirst: 1 });
  const state = env.state();
  assert.strictEqual(state.factoryWrapped, true);
  assert.strictEqual(state.hooked, true);
  assert.strictEqual(state.lastStage, 'req_order_hook_installed');
  assert.strictEqual(env.getRuntime().__factory58597Calls, 1);
  assert.strictEqual(new (env.getRuntime()(58597).w)().ReqOrder(3), 'ret:4:1');
}

// 13. Missing / broken exports are reported with distinct stages, never as hooked.
{
  const noW = readyEnv({ counts: strongHand(), exportsShape: 'noW' });
  assert.strictEqual(noW.state().lastStage, 'module_poll_gave_up');
  assert.ok(noW.state().stageHistory.includes('exports_w_missing'));
  assert.strictEqual(noW.state().serviceClassFound, false);
  assert.strictEqual(noW.state().hooked, false);
  assert.ok(consoleHas(noW, 'exports_w_missing'));

  const noReq = readyEnv({ counts: strongHand(), exportsShape: 'noReqOrder' });
  assert.strictEqual(noReq.state().lastStage, 'module_poll_gave_up');
  assert.ok(noReq.state().stageHistory.includes('req_order_method_missing'));
  assert.strictEqual(noReq.state().serviceClassFound, true);
  assert.strictEqual(noReq.state().hooked, false);
  assert.deepStrictEqual(noReq.state().protoKeys.includes('Test'), true);

  const broken = readyEnv({ counts: strongHand(), exportsShape: 'wGetterThrows' });
  assert.strictEqual(broken.state().hooked, false);
  assert.strictEqual(broken.state().serviceClassFound, false);
  assert.ok(!broken.state().stageHistory.includes('service_class_found'));
  assert.ok(String(broken.state().lastError || '').includes('exports_w_getter_error'));
}

// 14. Repeated prelude execution does not double-wrap ReqOrder.
{
  const env = readyEnv({ counts: strongHand() });
  const proto = env.getRuntime()(58597).w.prototype;
  const first = proto.ReqOrder;
  env.runPrelude();
  env.runTimers();
  assert.strictEqual(proto.ReqOrder, first);
  const svc = new (env.getRuntime()(58597).w)();
  svc.ReqOrder(3);
  const decisions = env.records().filter((r) => r.originalOrder === 3);
  assert.strictEqual(decisions.length, 1);
  assert.strictEqual(decisions[0].finalOrder, 4);
}

// 15. Filesystem unavailable: no crash, hook still works, no file logs.
{
  const env = makeEnv({ counts: strongHand(), wx: false });
  env.runPrelude();
  env.runTimers();
  const state = env.state();
  assert.strictEqual(state.storageReady, false);
  assert.ok(String(state.storageError || '').length > 0);
  assert.strictEqual(state.hooked, true);
  assert.strictEqual(state.lastStage, 'storage_unavailable');
  assert.ok(!(LOG_PATH in env.files));
  assert.strictEqual(new (env.getRuntime()(58597).w)().ReqOrder(3), 'ret:4:1');
}

// 16. Filesystem becomes ready late -> retry initializes storage and flushes logs.
{
  const env = makeEnv({ counts: strongHand(), wx: false });
  env.runPrelude();
  env.runTimerSteps(2);
  assert.strictEqual(env.state().storageReady, false);
  env.attachWx();
  env.runTimers();
  const state = env.state();
  assert.strictEqual(state.storageReady, true);
  assert.ok(CONFIG_PATH in env.files);
  assert.ok(STATUS_PATH in env.files);
  const svc = new (env.getRuntime()(58597).w)();
  svc.ReqOrder(3);
  assert.ok(env.records().some((r) => r.reason === 'strong_hand' && r.finalOrder === 4));
}

// 17. Corrupt config falls back to defaults and records the reason.
{
  const env = readyEnv({ counts: strongHand(), files: { [CONFIG_PATH]: '{broken json' } });
  const state = env.state();
  assert.strictEqual(state.configCorrupt, true);
  assert.ok(String(state.configError || '').length > 0);
  assert.strictEqual(state.hooked, true);
  assert.strictEqual(new (env.getRuntime()(58597).w)().ReqOrder(3), 'ret:4:1');
}

// 18. Valid config is honored (enabled=false disables bidding).
{
  const env = readyEnv({
    counts: strongHand(),
    files: { [CONFIG_PATH]: JSON.stringify(Object.assign({}, DEFAULT_CONFIG, { enabled: false })) }
  });
  const state = env.state();
  assert.strictEqual(state.hooked, true);
  assert.strictEqual(new (env.getRuntime()(58597).w)().ReqOrder(3), 'ret:3:1');
  const records = env.records();
  const record = records[records.length - 1];
  assert.strictEqual(record.reason, 'disabled');
}

// ---- wxapkg 485 Cocos (GameGlobal.txHappy) path -------------------------------
// Mirrors the real device shapes recorded on 2027-01-02: the 4p DDZ order flow is
// le.order(a) -> S.Fh.WPh(a) where trust/bidding decides the value, and the
// trusted pass goes through order(false). Card Number() uses the engine map:
// 1=A, 2=2, 3..13=3..K, 14=small joker, 15=big joker.
const COCOS_STRONG_CARDS = [14, 11, 11, 11, 10, 10, 10, 10, 10, 9, 9, 9, 9, 8, 8, 8, 8, 7, 5, 5, 4, 4, 4, 4, 4]; // device manual hand: 4 bombs incl 2 long bombs, score 19.4
const COCOS_WEAK_CARDS = [15, 2, 2, 1, 13, 13, 13, 13, 10, 10, 10, 9, 9, 8, 8, 8, 8, 8, 8, 7, 5, 5, 5, 4, 3]; // device trust hand: 3 bombs + 2 small + 1 big joker, score 17.75
// 2027-01-02 bomb rule hands in device Number() form:
const COCOS_BOMB_HAND = [2, 2, 2, 2, 1, 1, 1, 1, 13, 13, 13, 13, 12, 12, 12, 12, 11, 11, 11, 11, 10, 10, 10, 9, 9]; // five four-of-a-kind bombs
const COCOS_LONG_BOMB_HAND = [2, 2, 2, 2, 2, 1, 1, 1, 1, 13, 13, 13, 13, 12, 12, 12, 12, 11, 11, 11, 10, 10, 9, 9, 8]; // 4 bombs incl one 5-card bomb
const COCOS_PLAIN_FOUR_BOMBS = [3, 3, 3, 3, 4, 4, 4, 4, 5, 5, 5, 5, 6, 6, 6, 6, 7, 7, 7, 8, 8, 9, 9, 10, 10]; // 4 plain bombs -> no bid

function makeCocosG(opts = {}) {
  const st = {
    trustType: opts.trustType === undefined ? 1 : opts.trustType,
    maxOrder: opts.maxOrder === undefined ? 3 : opts.maxOrder,
    playingMethod: opts.playingMethod === undefined ? 7 : opts.playingMethod,
    players: opts.players === undefined ? 4 : opts.players,
    cards: opts.cards || COCOS_WEAK_CARDS
  };
  const sent = [];
  const ihgSent = [];
  const ctSent = [];
  const g = { S: {} };
  g.S.Fh = {
    WPh(a) { sent.push(a); return 0; },
    Ihg(a) { ihgSent.push(a); return 0; }
  };
  g.S.Jb = {
    Uh() { return { dD: st.trustType }; },
    YQh() { return st.maxOrder; },
    CT(a, b) { ctSent.push([a, b]); }
  };
  g.pG = () => ({ Jh: st.playingMethod });
  const logic = {
    order(a) { g.S.Fh.WPh(a); return 0; }
  };
  g.S.qa = { Ja: () => logic };
  const hand = {
    Size: () => st.cards.length,
    la: (i) => ({ Number: () => st.cards[i] })
  };
  g.S.Xb = { te: () => st.players };
  if (opts.handOn === 'oh') {
    // Device shape: the card proxy holds the hand; S.Xb has no xg().
    g.OH = { instance: { xg: () => hand } };
  } else {
    g.S.Xb.xg = () => hand;
  }
  return { g, st, sent, ihgSent, ctSent, logic, hand };
}

function cocosReadyEnv(opts = {}) {
  const env = makeEnv(opts);
  const c = makeCocosG(opts.cocos || {});
  env.GameGlobal.txHappy = c.g;
  env.runPrelude();
  env.runTimers();
  return Object.assign(env, { cocos: c });
}

// 19. Cocos probe: txHappy found, all hooks wrapped (WPh/Ihg/CT and logic.order).
{
  const env = cocosReadyEnv({ counts: weakHand() });
  const state = env.state();
  assert.strictEqual(state.cocos.gFound, true);
  assert.strictEqual(state.cocos.wphWrapped, true);
  assert.strictEqual(state.cocos.ihgWrapped, true);
  assert.strictEqual(state.cocos.ctWrapped, true);
  assert.strictEqual(state.cocos.orderWrapped, true);
  assert.ok(state.stageHistory.includes('cocos_g_found'));
  assert.ok(state.stageHistory.includes('cocos_order_wrapped'));
  // WPh wrapper records the call snapshot.
  env.cocos.logic.order(false);
  assert.strictEqual(env.cocos.sent.length, 1);
  assert.strictEqual(env.cocos.sent[0], false);
  assert.ok(state.cocos.wphCalls.length >= 1);
  assert.strictEqual(state.cocos.wphCalls[state.cocos.wphCalls.length - 1].arg, 'bool:false');
}

// 20. Trusted pass (order(false)) with a qualifying hand is raised to a scored bid.
{
  const env = cocosReadyEnv({ counts: weakHand(), cocos: { cards: COCOS_STRONG_CARDS, trustType: 9 } });
  env.cocos.logic.order(false);
  assert.strictEqual(env.cocos.sent[env.cocos.sent.length - 1], 4, 'trust pass should become 1-point bid (4)');
  const decisions = env.state().cocos.orderDecisions;
  const last = decisions[decisions.length - 1];
  assert.strictEqual(last.changed, true);
  assert.strictEqual(last.score, 19.4);
  assert.strictEqual(last.reason, 'strong_hand');
  assert.strictEqual(last.originalArg, 'false');
  assert.strictEqual(last.finalOrder, 4);
  const records = env.records();
  assert.ok(records.some((r) => r.phase === 'cocos_order' && r.changed === true));
}

// 21. Trusted pass with a weak hand stays a pass.
{
  const env = cocosReadyEnv({ counts: weakHand(), cocos: { cards: COCOS_WEAK_CARDS, trustType: 1 } });
  env.cocos.logic.order(false);
  assert.strictEqual(env.cocos.sent[env.cocos.sent.length - 1], false, 'weak hand must keep false');
  const last = env.state().cocos.orderDecisions[env.state().cocos.orderDecisions.length - 1];
  assert.strictEqual(last.changed, false);
  assert.strictEqual(last.reason, 'below_bid_threshold');
}

// 22. order(0) numeric trusted pass is treated the same as false.
{
  const env = cocosReadyEnv({ counts: weakHand(), cocos: { cards: COCOS_STRONG_CARDS, trustType: 1 } });
  env.cocos.logic.order(0);
  assert.strictEqual(env.cocos.sent[env.cocos.sent.length - 1], 4);
}

// 23. Manual trust off (trustType 0) never modifies order(false).
{
  const env = cocosReadyEnv({ counts: weakHand(), cocos: { cards: COCOS_STRONG_CARDS, trustType: 0 } });
  env.cocos.logic.order(false);
  assert.strictEqual(env.cocos.sent[env.cocos.sent.length - 1], false);
  const last = env.state().cocos.orderDecisions[env.state().cocos.orderDecisions.length - 1];
  assert.strictEqual(last.reason, 'not_client_trust');
}

// 24. Server trust (trustType 4) is not enhanced.
{
  const env = cocosReadyEnv({ counts: weakHand(), cocos: { cards: COCOS_STRONG_CARDS, trustType: 4 } });
  env.cocos.logic.order(false);
  assert.strictEqual(env.cocos.sent[env.cocos.sent.length - 1], false);
}

// 25. Non-four-player / non-7 playing method are left alone.
{
  const env = cocosReadyEnv({ counts: weakHand(), cocos: { cards: COCOS_STRONG_CARDS, trustType: 1, playingMethod: 11 } });
  env.cocos.logic.order(false);
  assert.strictEqual(env.cocos.sent[env.cocos.sent.length - 1], false);
  const env2 = cocosReadyEnv({ counts: weakHand(), cocos: { cards: COCOS_STRONG_CARDS, trustType: 1, players: 2 } });
  env2.cocos.logic.order(false);
  assert.strictEqual(env2.cocos.sent[env2.cocos.sent.length - 1], false);
}

// 26. Manual order(3)/order(4..6) pass through untouched even with a strong trusted hand.
{
  const env = cocosReadyEnv({ counts: weakHand(), cocos: { cards: COCOS_STRONG_CARDS, trustType: 1 } });
  env.cocos.logic.order(3);
  env.cocos.logic.order(4);
  env.cocos.logic.order(5);
  env.cocos.logic.order(6);
  assert.deepStrictEqual(env.cocos.sent, [3, 4, 5, 6]);
  assert.strictEqual(env.state().cocos.orderDecisions.length, 0);
}

// 27. User policy: max bid is one point. Once anyone bids 1 point (4) or higher the
// trusted pass is kept, even for a qualifying bomb hand (give up when outbid).
{
  const env = cocosReadyEnv({ counts: weakHand(), cocos: { cards: COCOS_STRONG_CARDS, trustType: 1, maxOrder: 4 } });
  env.cocos.logic.order(false);
  assert.strictEqual(env.cocos.sent[env.cocos.sent.length - 1], false, 'desired 4 not above current max 4');
  const env2 = cocosReadyEnv({ counts: weakHand(), cocos: { cards: COCOS_BOMB_HAND, trustType: 1, maxOrder: 3 } });
  env2.cocos.logic.order(false);
  assert.strictEqual(env2.cocos.sent[env2.cocos.sent.length - 1], 4, 'five bombs bid exactly one point, never 2/3');
  const env3 = cocosReadyEnv({ counts: weakHand(), cocos: { cards: COCOS_BOMB_HAND, trustType: 1, maxOrder: 5 } });
  env3.cocos.logic.order(false);
  assert.strictEqual(env3.cocos.sent[env3.cocos.sent.length - 1], false, 'outbid at 2/3 points -> give up');
}

// 31. 2027-01-02 bomb rule on the Cocos path: 5 bombs or 4 bombs with a long bomb bid;
// four plain bombs (no multi-card bomb) do not.
{
  const env = cocosReadyEnv({ counts: weakHand(), cocos: { cards: COCOS_BOMB_HAND, trustType: 1, maxOrder: 3 } });
  env.cocos.logic.order(false);
  const dec = env.state().cocos.orderDecisions[env.state().cocos.orderDecisions.length - 1];
  assert.strictEqual(env.cocos.sent[env.cocos.sent.length - 1], 4);
  assert.strictEqual(dec.totalBombCount, 5);
  assert.strictEqual(dec.longBombCount, 0);

  const envLong = cocosReadyEnv({ counts: weakHand(), cocos: { cards: COCOS_LONG_BOMB_HAND, trustType: 1, maxOrder: 3 } });
  envLong.cocos.logic.order(false);
  const decLong = envLong.state().cocos.orderDecisions[envLong.state().cocos.orderDecisions.length - 1];
  assert.strictEqual(envLong.cocos.sent[envLong.cocos.sent.length - 1], 4, '4 bombs incl a 5-card bomb bid');
  assert.strictEqual(decLong.totalBombCount, 4);
  assert.strictEqual(decLong.longBombCount, 1);
  assert.strictEqual(decLong.reason, 'strong_hand');

  const envPlain = cocosReadyEnv({ counts: weakHand(), cocos: { cards: COCOS_PLAIN_FOUR_BOMBS, trustType: 1, maxOrder: 3 } });
  envPlain.cocos.logic.order(false);
  const decPlain = envPlain.state().cocos.orderDecisions[envPlain.state().cocos.orderDecisions.length - 1];
  assert.strictEqual(envPlain.cocos.sent[envPlain.cocos.sent.length - 1], false, '4 plain bombs do not bid');
  assert.strictEqual(decPlain.totalBombCount, 4);
  assert.strictEqual(decPlain.longBombCount, 0);
  assert.strictEqual(decPlain.reason, 'below_bid_threshold');
}

// 28. Existing maxOrder 6 (someone bid 3 points) leaves the pass untouched.
{
  const env = cocosReadyEnv({ counts: weakHand(), cocos: { cards: COCOS_STRONG_CARDS, trustType: 1, maxOrder: 6 } });
  env.cocos.logic.order(false);
  assert.strictEqual(env.cocos.sent[env.cocos.sent.length - 1], false);
}

// 29. Device shape: hand lives on the card proxy (g.OH.instance.xg(0)), S.Xb has no xg().
{
  const env = cocosReadyEnv({ counts: weakHand(), cocos: { cards: COCOS_STRONG_CARDS, trustType: 1, handOn: 'oh' } });
  env.cocos.logic.order(false);
  assert.strictEqual(env.cocos.sent[env.cocos.sent.length - 1], 4, 'hand proxy fallback must still evaluate');
  const last = env.state().cocos.orderDecisions[env.state().cocos.orderDecisions.length - 1];
  assert.strictEqual(last.reason, 'strong_hand');
  assert.strictEqual(last.handSize, 25);
}

// 30. No hand anywhere -> hand_unavailable, pass preserved.
{
  const env = makeEnv({ counts: weakHand() });
  const c = makeCocosG({ cards: COCOS_STRONG_CARDS, trustType: 1 });
  delete c.g.S.Xb.xg;
  env.GameGlobal.txHappy = c.g;
  env.runPrelude();
  env.runTimers();
  c.logic.order(false);
  assert.strictEqual(c.sent[0], false);
  const last = env.state().cocos.orderDecisions[env.state().cocos.orderDecisions.length - 1];
  assert.strictEqual(last.reason, 'hand_unavailable');
}

console.log('Stage AI hook tests passed');
