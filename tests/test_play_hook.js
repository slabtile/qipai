'use strict';
const assert = require('assert');
const fs = require('fs');
const vm = require('vm');
const path = require('path');
const prelude = fs.readFileSync(path.join(__dirname, '../src/ai_prelude.js'), 'utf8');

const CONFIG_PATH = '/virtual/DDZ_AI_Enhance_Config.json';
const LOG_PATH = '/virtual/DDZ_AI_Enhance_Log.json';
const STATUS_PATH = '/virtual/DDZ_AI_Enhance_Status.json';

function rankLevel(n) {
  if (n === 3) return 1;
  if (n === 4) return 2;
  if (n >= 5 && n <= 13) return n - 2;
  if (n === 1) return 12;
  if (n === 2) return 13;
  return n;
}

function CardSet(numbers, type, strength) {
  if (numbers instanceof CardSet) {
    type = type === undefined ? numbers.type : type;
    strength = strength === undefined ? numbers.strength : strength;
    numbers = numbers.cards.map((card) => card.Number());
  }
  this.cards = Array.isArray(numbers) ? numbers.map((n) => ({ Number: () => n, Ra: () => rankLevel(n) })) : [];
  this.type = Number(type) || (this.cards.length === 1 ? 1 : this.cards.length === 2 ? 2 : 0);
  this.strength = Number(strength) || this.cards.reduce((m, c) => Math.max(m, c.Ra()), 0);
}
CardSet.prototype.Size = function () { return this.cards.length; };
CardSet.prototype.la = function (i) { return this.cards[i]; };
CardSet.prototype.Sb = function () { return this.type; };
CardSet.prototype.bc = function () { return this.strength; };
CardSet.prototype.Clear = function () { this.cards.length = 0; this.type = 0; this.strength = 0; };
CardSet.prototype.cb = function (other) {
  this.cards = other.cards.slice();
  this.type = other.type;
  this.strength = other.strength;
};

function countNumbers(numbers) {
  const out = Object.create(null);
  for (const n of numbers) out[n] = (out[n] || 0) + 1;
  return out;
}
function isSubset(candidate, hand) {
  const a = countNumbers(hand.cards.map((x) => x.Number()));
  const b = countNumbers(candidate.cards.map((x) => x.Number()));
  return Object.keys(b).every((k) => (a[k] || 0) >= b[k]);
}
function cloneSet(set) { return new CardSet(set.cards.map((x) => x.Number()), set.Sb(), set.bc()); }

function makeFixture(options = {}) {
  const timers = [];
  const files = Object.create(null);
  const consoleLines = [];
  const GameGlobal = {};
  const trust = options.trust === undefined ? 1 : options.trust;
  const landlord = options.landlord === undefined ? 2 : options.landlord;
  const lastActor = options.lastActor === undefined ? 2 : options.lastActor;
  const hand = new CardSet(options.hand || [5, 5, 6]);
  const lastGive = options.lastGive ? new CardSet(options.lastGive.cards.map((card) => card.Number()), options.lastGive.type, options.lastGive.strength) : null;
  const catalog = (options.catalog || []).map(cloneSet);
  const responses = (options.responses || []).map(cloneSet);
  const original = options.original ? cloneSet(options.original) : (responses[0] ? cloneSet(responses[0]) : (catalog[0] ? cloneSet(catalog[0]) : new CardSet([])));
  const remaining = options.remaining || [hand.Size(), 5, 5, 5];

  class ProxyCard {
    constructor() {
      this.zw = options.history || [];
      this.ns = new CardSet([]);
    }
    xg(chair) {
      if (chair === 0) return hand;
      return new CardSet(new Array(Math.max(0, remaining[chair] || 0)).fill(3));
    }
    a4() { return lastGive ? cloneSet(lastGive) : null; }
    h6e() { return lastActor; }
    mIc(first, output) { if (original.Size() > 0) output.cb(original); }
  }
  const proxy = new ProxyCard();
  const logic = {
    Bd: proxy,
    order(a) { return a; },
    w_() {
      const output = new CardSet([]);
      proxy.mIc(!!options.isLead, output);
      this.lastOutput = output;
      return output;
    }
  };
  const g = {
    S: {
      Fh: { WPh() { return 0; }, Ihg() { return 0; } },
      Jb: {
        Uh() { return { dD: trust }; },
        YQh() { return 4; },
        CT() {},
        Zb(chair) { return { kxa: chair === landlord ? 4 : 3 }; }
      },
      Xb: { te: () => 4, spa: () => false },
      qa: { Ja: () => logic }
    },
    OH: { get instance() { return proxy; } },
    pG: () => ({ Jh: 7 }),
    Wo: CardSet,
    MH(arg, out) { for (const item of catalog) out.push(cloneSet(item)); return out.length > 0; },
    Ltc(arg, out) { for (const item of responses) out.push(cloneSet(item)); },
    sA: isSubset,
    Jtc(candidate, target) {
      if (!target) return true;
      if (candidate.Sb() >= 15) return true;
      return candidate.Sb() === target.Sb() && candidate.Size() === target.Size() && candidate.bc() > target.bc();
    }
  };
  function fsManager() {
    return {
      readFileSync(p) { if (!(p in files)) throw new Error('ENOENT ' + p); return files[p]; },
      writeFileSync(p, value) { files[p] = String(value); }
    };
  }
  const context = {
    GameGlobal,
    wx: { env: { USER_DATA_PATH: '/virtual' }, getFileSystemManager: fsManager },
    setTimeout(fn) { timers.push(fn); return timers.length; },
    clearTimeout() {},
    Date, JSON, Object, Array, Number, String, Math, isFinite,
    console: { log: (...args) => consoleLines.push(args.join(' ')) },
    require: () => null
  };
  GameGlobal.txHappy = g;
  vm.runInNewContext(prelude, context, { filename: 'ai_prelude.js' });
  // First Cocos probe tick installs order + play hooks.
  const tick = timers.shift();
  if (tick) tick();
  return { g, proxy, logic, hand, files, consoleLines, timers, state: GameGlobal.__ddz_ai_enhance };
}

function runPlay(options) {
  const f = makeFixture(options);
  const result = f.logic.w_();
  const record = f.state.cocos.playDecisions[f.state.cocos.playDecisions.length - 1];
  return { ...f, result, record };
}

// Stage 3: a legal response that empties the whole hand takes priority.
{
  const finisher = new CardSet([5, 5], 2, 3);
  const f = runPlay({
    isLead: false,
    hand: [5, 5],
    lastGive: new CardSet([4, 4], 2, 2),
    lastActor: 2,
    landlord: 2,
    responses: [finisher],
    catalog: [finisher],
    original: finisher,
    remaining: [2, 5, 5, 5]
  });
  assert.ok(f.state.cocos.playHooked, 'the trustGive / mIc chain should be wrapped');
  assert.strictEqual(f.result.Size(), 2);
  assert.strictEqual(f.record.reason, 'immediate_finish');
  assert.strictEqual(f.record.action, 'play');
}

// Stage 4: do not take a trick away from a farmer teammate unless the landlord is close to going out.
{
  const pair = new CardSet([5, 5], 2, 3);
  const protectedPlay = runPlay({
    isLead: false,
    hand: [5, 5, 6],
    lastGive: new CardSet([4, 4], 2, 2),
    lastActor: 1,
    landlord: 2,
    responses: [pair],
    catalog: [pair],
    original: pair,
    remaining: [3, 4, 6, 5]
  });
  assert.strictEqual(protectedPlay.result.Size(), 0);
  assert.strictEqual(protectedPlay.record.reason, 'protect_teammate');

  const urgentPlay = runPlay({
    isLead: false,
    hand: [5, 5, 6],
    lastGive: new CardSet([4, 4], 2, 2),
    lastActor: 1,
    landlord: 2,
    responses: [pair],
    catalog: [pair],
    original: pair,
    remaining: [3, 4, 1, 5]
  });
  assert.strictEqual(urgentPlay.result.Size(), 2);
  assert.strictEqual(urgentPlay.record.urgent, true);

  const landlordUrgent = runPlay({
    isLead: false,
    hand: [5, 5, 6],
    lastGive: new CardSet([4, 4], 2, 2),
    lastActor: 1,
    landlord: 0,
    responses: [pair],
    catalog: [pair],
    original: pair,
    remaining: [3, 1, 4, 5]
  });
  assert.strictEqual(landlordUrgent.result.Size(), 2);
  assert.strictEqual(landlordUrgent.record.urgent, true, 'a landlord must also block a farmer who is about to go out');
}

// Stage 5: preserve a four-card bomb instead of breaking it for a low single.
{
  const low = new CardSet([3], 1, 1);
  const loose = new CardSet([4], 1, 2);
  const f = runPlay({
    isLead: true,
    hand: [3, 3, 3, 3, 4],
    landlord: 2,
    catalog: [low, loose],
    original: low,
    remaining: [5, 5, 5, 5]
  });
  assert.strictEqual(f.result.Size(), 1);
  assert.strictEqual(f.result.la(0).Number(), 4);
}

// Stage 6-7: sampling and bounded search are recorded and remain within the configured budget.
{
  const c1 = new CardSet([3], 1, 1);
  const c2 = new CardSet([4], 1, 2);
  const f = runPlay({
    isLead: true,
    hand: [3, 3, 4, 4, 5, 6, 7, 8, 9],
    landlord: 2,
    catalog: [c1, c2, new CardSet([3, 3], 2, 1), new CardSet([4, 4], 2, 2)],
    original: c1,
    remaining: [9, 6, 6, 6]
  });
  assert.ok(f.record.searchNodes <= 120);
  assert.ok(f.record.ranked.length >= 0);
}

// Stage 8: when the native response enumerator fails, the original, native-validated mIc choice remains.
{
  const original = new CardSet([5, 5], 2, 3);
  const f = makeFixture({
    isLead: false,
    hand: [5, 5, 6],
    lastGive: new CardSet([4, 4], 2, 2),
    lastActor: 2,
    landlord: 2,
    responses: [],
    catalog: [original],
    original
  });
  f.g.MH = function () { throw new Error('native_catalog_unavailable'); };
  f.g.Ltc = function () { throw new Error('native_response_unavailable'); };
  const result = f.logic.w_();
  assert.strictEqual(result.Size(), 2);
  assert.ok(f.state.cocos.playDecisions.length >= 1);
}

console.log('Cocos trusted-play hook tests passed');
