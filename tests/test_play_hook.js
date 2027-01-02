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

class NativeList {
  constructor() { this.items = []; }
  size() { return this.items.length; }
  la(index) { return this.items[index]; }
  Xa(value) { this.items.push(value); }
  clear() { this.items.length = 0; }
  dispose() {}
}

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
  function makeSyntheticHistory() {
    const fullDeck = [];
    const ranks = [3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 1, 2];
    for (const rank of ranks) for (let i = 0; i < 8; i++) fullDeck.push(rank);
    for (let i = 0; i < 2; i++) fullDeck.push(14, 15);
    const handValues = hand.cards.map((card) => card.Number());
    for (const value of handValues) {
      const index = fullDeck.indexOf(value);
      if (index < 0) return [];
      fullDeck.splice(index, 1);
    }
    const others = remaining.slice(1).reduce((sum, value) => sum + Math.max(0, Number(value) || 0), 0);
    const playedCount = 108 - hand.Size() - others;
    if (playedCount < 0 || playedCount > fullDeck.length) return [];
    const played = fullDeck.slice(0, playedCount);
    const records = [];
    for (let offset = 0, seat = 0; offset < played.length; offset += 25, seat++) {
      records.push({ Xi: seat % 4, Gh: new CardSet(played.slice(offset, offset + 25), 0, 0) });
    }
    return records;
  }
  const history = Array.isArray(options.history) && options.history.length
    ? options.history : makeSyntheticHistory();
  const nativeCalls = { jg: 0, mh: 0, ltc: 0 };
  const trustCalls = { w: 0, mIc: 0, fJ: 0 };

  class ProxyCard {
    constructor() {
      this.zw = history;
      this.ns = new CardSet([]);
    }
    xg(chair) {
      if (chair === 0) return hand;
      return new CardSet(new Array(Math.max(0, remaining[chair] || 0)).fill(3));
    }
    a4() { return lastGive ? cloneSet(lastGive) : null; }
    h6e() { return lastActor; }
    GB(chair) { return options.gb && options.gb[chair] !== undefined ? options.gb[chair] : -1; }
    mIc(first, output) {
      trustCalls.mIc++;
      if (options.changeTurnDuringMIc !== undefined) g.M.emit(2633, options.changeTurnDuringMIc, {});
      if (original.Size() > 0) output.cb(original);
    }
  }
  const proxy = new ProxyCard();
  const logic = {
    Bd: proxy,
    order(a) { return a; },
    w_() {
      trustCalls.w++;
      const output = new CardSet([]);
      proxy.mIc(!!options.isLead, output);
      this.lastOutput = output;
      this.fJ(output);
      return output;
    },
    fJ(cards) { trustCalls.fJ++; this.lastFJ = cards; return 0; }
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
      Xb: {
        te: () => 4, spa: () => false,
        Dw: options.dw === undefined ? landlord : options.dw,
        ghd() { return this.Dw; }
      },
      qa: { Ja: () => logic }
    },
    OH: { get instance() { return proxy; } },
    pG: () => ({ Jh: 7 }),
    Wo: CardSet,
    Vx: NativeList,
    JG: function NativePatternGenerator() {
      this.Nuh = function (target, sourceHand, out) {
        nativeCalls.jg++;
        const selected = target && target.Size() > 0 ? responses : catalog;
        for (const item of selected) out.Xa(cloneSet(item));
        return 0;
      };
    },
    MH(arg, out) {
      nativeCalls.mh++;
      const targetSize = arg && arg.bxa && typeof arg.bxa.Size === 'function'
        ? Number(arg.bxa.Size()) : -1;
      const selected = Array.isArray(options.followMH) && targetSize === Number(options.followMHTargetSize)
        ? options.followMH : catalog;
      for (const item of selected) out.push(cloneSet(item));
      return out.length > 0;
    },
    Ltc(arg, out) { nativeCalls.ltc++; for (const item of responses) out.push(cloneSet(item)); },
    sA: isSubset,
    Jtc(candidate, target) {
      if (!target) return true;
      if (candidate.Sb() >= 15) return true;
      return candidate.Sb() === target.Sb() && candidate.Size() === target.Size() && candidate.bc() > target.bc();
    }
  };
  if (options.wkc !== undefined) {
    g.S.Gaa = { Wkc: options.wkc };
    g.tu = 0;
    g.Ff = { getInstance: () => ({ pd: () => (options.pd === undefined ? 13 : options.pd) }) };
  }
  if (options.dw !== undefined) g.S.Xb.Dw = options.dw;
  const eventListeners = Object.create(null);
  g.M = {
    on(eventId, callback, context) {
      const key = String(eventId);
      if (!eventListeners[key]) eventListeners[key] = [];
      eventListeners[key].push({ callback, context });
    },
    emit(eventId, ...args) {
      const handlers = (eventListeners[String(eventId)] || []).slice();
      for (const item of handlers) item.callback.apply(item.context, args);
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
  if (options.emitTurn !== false) g.M.emit(2633, options.turnChair === undefined ? 0 : options.turnChair, {});
  return { g, proxy, logic, hand, files, consoleLines, timers, nativeCalls, trustCalls, eventListeners, state: GameGlobal.__ddz_ai_enhance };
}

function runPlay(options) {
  const f = makeFixture(options);
  const result = f.logic.w_();
  const record = f.state.cocos.playDecisions[f.state.cocos.playDecisions.length - 1];
  return { ...f, result, record };
}

// Stage 3: a legal response that empties the whole hand takes priority.
{
  const finisher = new CardSet([5, 5], 3, 3);
  const f = runPlay({
    isLead: false,
    hand: [5, 5],
    lastGive: new CardSet([4, 4], 3, 2),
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
  const pair = new CardSet([5, 5], 3, 3);
  const protectedPlay = runPlay({
    isLead: false,
    hand: [5, 5, 6],
    lastGive: new CardSet([4, 4], 3, 2),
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
    lastGive: new CardSet([4, 4], 3, 2),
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
    lastGive: new CardSet([4, 4], 3, 2),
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
    catalog: [c1, c2, new CardSet([3, 3], 3, 1), new CardSet([4, 4], 3, 2)],
    original: c1,
    remaining: [9, 6, 6, 6]
  });
  assert.ok(f.record.searchNodes <= 120);
  assert.ok(f.record.ranked.length >= 0);
}

// Stage 8: when the native response enumerator fails, the original, native-validated mIc choice remains.
{
  const original = new CardSet([5, 5], 3, 3);
  const f = makeFixture({
    isLead: false,
    hand: [5, 5, 6],
    lastGive: new CardSet([4, 4], 3, 2),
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

// 2027-01-02 fix: the wxapkg 485 server flag Wkc=1 makes T2c stop the timer
// instead of calling w_(). In four-player DDZ (pd 13/105) the hook makes
// g.S.Gaa.Wkc read as 0 so the original client trust chain runs again;
// other play modes keep the real flag value.
{
  const f = makeFixture({ wkc: 1, pd: 13 });
  assert.strictEqual(f.g.S.Gaa.Wkc, 0, 'pd=13 four-player DDZ: Wkc must read 0');
  const f105 = makeFixture({ wkc: 1, pd: 105 });
  assert.strictEqual(f105.g.S.Gaa.Wkc, 0, 'pd=105 four-player DDZ: Wkc must read 0');
  const other = makeFixture({ wkc: 1, pd: 7 });
  assert.strictEqual(other.g.S.Gaa.Wkc, 1, 'other play modes keep the real Wkc value');
  const zero = makeFixture({ wkc: 0, pd: 13 });
  assert.strictEqual(zero.g.S.Gaa.Wkc, 0);
  const late = makeFixture({ wkc: 0, pd: 13 });
  late.g.S.Gaa.Wkc = 1;
  assert.strictEqual(late.g.S.Gaa.Wkc, 0, 'later server writes still read 0 in four-player DDZ');
  const lateOther = makeFixture({ wkc: 0, pd: 7 });
  lateOther.g.S.Gaa.Wkc = 1;
  assert.strictEqual(lateOther.g.S.Gaa.Wkc, 1, 'other play modes reflect later writes');
}

// 2027-01-02 bomb discipline on the Cocos hook path (device session 5 case):
// the landlord leads a small single; do not answer with a bomb when the enemy
// is far from out; keep the bomb when the landlord is nearly out.
{
  const bomb = new CardSet([6, 6, 6, 6], 15, 4);
  const single = new CardSet([8], 1, 6);
  const f = runPlay({
    isLead: false,
    hand: [6, 6, 6, 6, 8, 9, 10, 11],
    lastGive: new CardSet([5], 1, 3),
    lastActor: 2,
    landlord: 2,
    responses: [bomb, single],
    catalog: [bomb, single],
    original: bomb,
    remaining: [8, 9, 9, 9]
  });
  assert.strictEqual(f.record.urgent, false);
  assert.strictEqual(f.record.pressure, false);
  assert.strictEqual(f.record.selectedType, 1, 'must not bomb a small lead when the landlord is far from out');
  assert.strictEqual(f.result.Size(), 1);
  assert.strictEqual(f.result.la(0).Number(), 8);
  assert.strictEqual(f.record.changed, true);

  const saved = runPlay({
    isLead: false,
    hand: [6, 6, 6, 6, 8, 9, 10, 11],
    lastGive: new CardSet([5], 1, 3),
    lastActor: 2,
    landlord: 2,
    responses: [bomb],
    catalog: [bomb],
    original: bomb,
    remaining: [8, 9, 9, 9]
  });
  assert.strictEqual(saved.result.Size(), 0, 'only bomb available -> pass the round');
  assert.strictEqual(saved.record.reason, 'bomb_saved');
  assert.strictEqual(saved.record.action, 'pass');

  const urgentBomb = runPlay({
    isLead: false,
    hand: [6, 6, 6, 6, 8, 9, 10, 11],
    lastGive: new CardSet([5], 1, 3),
    lastActor: 2,
    landlord: 2,
    responses: [bomb],
    catalog: [bomb],
    original: bomb,
    remaining: [8, 9, 1, 9]
  });
  assert.strictEqual(urgentBomb.record.urgent, true);
  assert.strictEqual(urgentBomb.result.Size(), 4, 'urgent landlord (<=2 cards) keeps the bomb available');
  assert.strictEqual(urgentBomb.record.selectedType, 15);
}

// 2027-01-02: landlord seat from g.S.Xb.Dw (also valid when everybody passed
// the bidding and the table auto-assigned the landlord, kxa all zero).
{
  const pair = new CardSet([5, 5], 3, 3);
  const f = makeFixture({
    isLead: false,
    hand: [5, 5, 6],
    lastGive: new CardSet([4, 4], 3, 2),
    lastActor: 2,
    landlord: 2,
    dw: 2,
    responses: [pair],
    catalog: [pair],
    original: pair,
    remaining: [3, 4, 6, 5]
  });
  f.g.S.Jb.YQh = () => 0;
  f.logic.w_();
  const rec = f.state.cocos.playDecisions[f.state.cocos.playDecisions.length - 1];
  assert.strictEqual(rec.landlordSeat, 2, 'landlord seat must come from g.S.Xb.Dw when kxa is empty');
  assert.strictEqual(rec.reason, 'best_evaluated_candidate');
  assert.strictEqual(rec.action, 'play');

  // A stale/high bidding score is not authoritative: Dw=-1 must stay unknown.
  const unknown = makeFixture({
    isLead: false,
    hand: [5, 5, 6],
    lastGive: new CardSet([4, 4], 3, 2),
    lastActor: 1,
    landlord: 2,
    dw: -1,
    responses: [pair],
    catalog: [pair],
    original: pair,
    remaining: [3, 4, 6, 5]
  });
  unknown.g.S.Jb.YQh = () => 4;
  unknown.logic.w_();
  const recUnknown = unknown.state.cocos.playDecisions[unknown.state.cocos.playDecisions.length - 1];
  assert.strictEqual(recUnknown.landlordSeat, -1);
  assert.notStrictEqual(recUnknown.reason, 'protect_teammate', 'unknown landlord must not pass as teammate protection');
  assert.strictEqual(recUnknown.action, 'play');

  // Unknown landlord: never treat the smallest other seat as an enemy or sample
  // the mixed/unknown side assignment as an opponent.
  const urgentBomb = new CardSet([6, 6, 6, 6], 15, 4);
  const cheapSingle = new CardSet([8], 1, 6);
  const unclassifiedRole = runPlay({
    isLead: false,
    hand: [6, 6, 6, 6, 8],
    lastGive: new CardSet([5], 1, 3),
    lastActor: 2,
    landlord: -1,
    responses: [urgentBomb, cheapSingle],
    catalog: [urgentBomb, cheapSingle],
    original: urgentBomb,
    remaining: [5, 1, 6, 6]
  });
  assert.strictEqual(unclassifiedRole.record.landlordRoleKnown, false);
  assert.strictEqual(unclassifiedRole.record.enemyRemaining, -1);
  assert.strictEqual(unclassifiedRole.record.urgent, false);
  assert.strictEqual(unclassifiedRole.record.pressure, false);
  assert.strictEqual(unclassifiedRole.record.opponentSeatCount, 0);
  assert.strictEqual(unclassifiedRole.record.riskSamplingUsed, false);
  assert.strictEqual(unclassifiedRole.record.selectedType, 1, 'unknown role must not spend a bomb because a teammate may have one card left');
}

// Stage 12: Dw accessor works, but stale bidding scores never identify a landlord.
{
  const pair = new CardSet([5, 5], 3, 3);
  const viaGetter = makeFixture({
    isLead: false, hand: [5, 5, 6], lastGive: new CardSet([4, 4], 3, 2),
    lastActor: 2, landlord: 2, dw: -1, responses: [pair], catalog: [pair],
    original: pair, remaining: [3, 5, 6, 5]
  });
  delete viaGetter.g.S.Xb.Dw;
  viaGetter.g.S.Xb.ghd = () => 2;
  viaGetter.logic.w_();
  assert.strictEqual(viaGetter.state.cocos.playDecisions.slice(-1)[0].landlordSeat, 2);
}

// Stage 12: first-lead catalog reuse and bounded sampling prevent unbounded opening-turn work.
{
  const hand = [], catalog = [];
  for (let rank = 3; rank <= 13; rank++) {
    hand.push(rank, rank, rank);
    catalog.push(new CardSet([rank], 1, rank));
    catalog.push(new CardSet([rank, rank], 3, rank));
    catalog.push(new CardSet([rank, rank, rank], 5, rank));
  }
  const f = runPlay({ isLead: true, hand, landlord: 2, remaining: [33, 10, 10, 10], catalog, original: catalog[0] });
  assert.strictEqual(f.record.catalogReusedPlayCandidates, true);
  assert.strictEqual(f.record.catalogGenerationMs, 0);
  assert.strictEqual(f.nativeCalls.jg, 1, 'lead path must not run native JG.Nuh twice');
  assert.strictEqual(f.nativeCalls.mh, 2, 'lead path must not run native MH twice');
  assert.ok(f.record.riskCandidatesEvaluated <= 16);
  assert.ok(f.record.riskSamplingMs >= 0);
  assert.ok(f.record.searchDurationMs >= 0);
  assert.ok(f.record.hookDurationMs >= 0);
}

// Stage 14 defaults must match the shipped device configuration.
{
  assert.strictEqual(DEFAULT_CONFIG.playMonteCarloSamples, 12);
  assert.strictEqual(DEFAULT_CONFIG.playThreatCandidateLimit, 16);
  assert.strictEqual(DEFAULT_CONFIG.turnEventId, 2633);
  assert.strictEqual(DEFAULT_CONFIG.maxTurnEventAgeMs, 1500);
  assert.strictEqual(DEFAULT_CONFIG.logWriteDebounceMs, 120);
  assert.strictEqual(DEFAULT_CONFIG.statusWriteDebounceMs, 80);
  assert.strictEqual(DEFAULT_CONFIG.playTeammateThreatSamples, 64);
}

// Stage 15: a sampled threat from the next landlord overrides blind teammate protection.
{
  const bomb = new CardSet([4, 4, 4, 4], 15, 2);
  const teammateBomb = new CardSet([3, 3, 3, 3], 15, 1);
  const f = runPlay({
    isLead: false, hand: [4, 4, 4, 4, 9], lastGive: teammateBomb,
    lastActor: 2, landlord: 1, responses: [bomb], catalog: [bomb], original: bomb,
    remaining: [5, 20, 8, 24]
  });
  assert.strictEqual(f.record.landlordNextAfterSelf, true);
  assert.strictEqual(f.record.teammateLead, true);
  assert.strictEqual(f.record.teammateLeadThreatSampled, true);
  assert.ok(f.record.teammateLeadThreatRisk > 0);
  assert.strictEqual(f.record.teammateProtectionBypassed, true);
  assert.strictEqual(f.result.Size(), 4);
  assert.strictEqual(f.record.action, 'play');
}

{
  const status = makeFixture({ turnChair: 0 });
  let steps = 0;
  while (status.timers.length && steps < 40) {
    const fn = status.timers.shift(); fn(); steps++;
  }
  assert.ok(status.files[STATUS_PATH]);
  const snapshot = JSON.parse(status.files[STATUS_PATH]);
  assert.strictEqual(snapshot.cocos.turnListenerInstalled, true);
  assert.strictEqual(snapshot.cocos.turnListenerBusAttached, true);
  assert.strictEqual(Object.prototype.hasOwnProperty.call(snapshot.cocos, 'turnListenerBus'), false);
  assert.strictEqual(snapshot.cocos.diag.statusWriteFailures || 0, 0);
}

// Stage 16: target-aware native MH restores missing ordinary pair responses and
// the evaluator keeps a J bomb intact when a pair of 10s is sufficient.
{
  const pairTen = new CardSet([10, 10], 3, 8);
  const pairJack = new CardSet([11, 11], 3, 9);
  const f = runPlay({
    isLead: false,
    hand: [11, 11, 11, 11, 10, 10, 8, 8],
    lastGive: new CardSet([8, 8], 3, 6),
    lastActor: 3, landlord: 3,
    responses: [], catalog: [],
    followMH: [pairJack, pairTen], followMHTargetSize: 2,
    original: new CardSet([]),
    remaining: [8, 12, 12, 12]
  });
  assert.ok((f.record.candidateSourceCounts.native_MH_follow_target || 0) >= 2);
  assert.strictEqual(f.record.selectedType, 3);
  assert.strictEqual(f.record.selectedStrength, 8,
    'choose pair 10s rather than splitting the four J cards into pair J');
  assert.strictEqual(f.result.Size(), 2);
  assert.strictEqual(f.result.la(0).Number(), 10);
  assert.ok(f.record.bombSplitFilteredCandidates >= 1);

  // Third-game case: a pair of J that is not part of a four-of-a-kind must
  // be generated and played over the landlord's pair of 9s.
  const pairJOnly = runPlay({
    isLead: false,
    hand: [11, 11, 10, 8, 7, 6],
    lastGive: new CardSet([9, 9], 3, 7),
    lastActor: 3, landlord: 3,
    responses: [], catalog: [],
    followMH: [new CardSet([11, 11], 3, 9)], followMHTargetSize: 2,
    original: new CardSet([]),
    remaining: [6, 12, 12, 12]
  });
  assert.ok((pairJOnly.record.candidateSourceCounts.native_MH_follow_target || 0) >= 1);
  assert.strictEqual(pairJOnly.record.selectedStrength, 9);
  assert.strictEqual(pairJOnly.result.Size(), 2);
  assert.strictEqual(pairJOnly.result.la(0).Number(), 11);
}

// Stage 14: only a fresh current-turn event for local view-chair 0 may enter trustGive.
{
  const nonLocal = makeFixture({ isLead: false, turnChair: 2, hand: [5, 5, 6] });
  nonLocal.logic.w_();
  assert.strictEqual(nonLocal.trustCalls.w, 0, 'non-local turn must not call original trustGive');
  assert.strictEqual(nonLocal.trustCalls.mIc, 0, 'non-local turn must not invoke native mIc');
  assert.strictEqual(nonLocal.trustCalls.fJ, 0, 'non-local turn must not submit through fJ');
  assert.strictEqual(nonLocal.state.cocos.diag.turnGuardNonLocal, 1);
  assert.strictEqual(nonLocal.state.cocos.diag.lastTurnGuard.reason, 'not_local_turn');
}

{
  const unknown = makeFixture({ emitTurn: false });
  unknown.logic.w_();
  assert.strictEqual(unknown.trustCalls.w, 0, 'unknown turn must fail closed');
  assert.strictEqual(unknown.trustCalls.mIc, 0);
  assert.strictEqual(unknown.state.cocos.diag.turnGuardUnknown, 1);
}

{
  const stale = makeFixture({ turnChair: 0 });
  stale.state.cocos.diag.currentTurnAt = Date.now() - 5000;
  stale.logic.w_();
  assert.strictEqual(stale.trustCalls.w, 0, 'stale turn event must not authorize an old delayed callback');
  assert.strictEqual(stale.trustCalls.fJ, 0);
  assert.strictEqual(stale.state.cocos.diag.turnGuardStale, 1);
}

{
  const duplicate = makeFixture({ turnChair: 0 });
  duplicate.logic.w_();
  duplicate.logic.w_();
  assert.strictEqual(duplicate.trustCalls.w, 1, 'one turn sequence can submit at most once');
  assert.strictEqual(duplicate.trustCalls.mIc, 1);
  assert.strictEqual(duplicate.trustCalls.fJ, 1);
  assert.strictEqual(duplicate.state.cocos.diag.turnGuardDuplicate, 1);
  const decision = duplicate.state.cocos.playDecisions.slice(-1)[0];
  assert.strictEqual(decision.turnChair, 0);
  assert.strictEqual(decision.turnGuardAccepted, true);
}

// Last-moment race: the chair changes while native mIc is preparing the cards.
// The second fJ gate must still prevent an outbound request.
{
  const changed = makeFixture({ turnChair: 0, changeTurnDuringMIc: 3 });
  changed.logic.w_();
  assert.strictEqual(changed.trustCalls.w, 1);
  assert.strictEqual(changed.trustCalls.mIc, 1);
  assert.strictEqual(changed.trustCalls.fJ, 0, 'fJ must be suppressed if the turn changes before submission');
  assert.strictEqual(changed.state.cocos.diag.turnGuardLateSubmitSuppressed, 1);
  assert.strictEqual(changed.state.cocos.diag.lastTurnGuard.reason, 'turn_changed_before_fJ');
}

// Stage 14: live native xg() seat counts survive stale/over-counted play history.
{
  const history = [{ Xi: 1, Gh: new CardSet(new Array(59).fill(3), 0, 0) }];
  const landlordPressure = runPlay({
    isLead: false,
    hand: [5, 5, 6, 7, 8, 9, 10, 11, 12],
    lastGive: new CardSet([4], 1, 2),
    lastActor: 3,
    landlord: 3,
    dw: 3,
    responses: [new CardSet([8], 1, 6)],
    catalog: [new CardSet([8], 1, 6)],
    original: new CardSet([8], 1, 6),
    remaining: [9, 9, 24, 1],
    history
  });
  assert.strictEqual(landlordPressure.record.remainingValid, true,
    'all four native xg counts remain authoritative when history totals drift');
  assert.strictEqual(landlordPressure.record.remainingReason, 'native_xg_counts_authoritative_history_mismatch');
  assert.strictEqual(landlordPressure.record.landlordRoleKnown, true);
  assert.strictEqual(landlordPressure.record.enemyRemaining, 1);
  assert.strictEqual(landlordPressure.record.urgent, true);
  assert.strictEqual(landlordPressure.record.unseenValid, false,
    'invalid play history must still disable hidden-card sampling');
  assert.strictEqual(landlordPressure.record.riskSamplingUsed, false);
}

// An empty xg() hand is authoritative; a stale positive GB() must not resurrect it.
{
  const f = runPlay({
    isLead: false,
    hand: [5, 5, 6],
    lastGive: new CardSet([4], 1, 2),
    lastActor: 2,
    landlord: 3,
    dw: 3,
    responses: [new CardSet([5], 1, 3)],
    catalog: [new CardSet([5], 1, 3)],
    original: new CardSet([5], 1, 3),
    remaining: [3, 9, 0, 13],
    gb: [3, 9, 25, 13]
  });
  assert.strictEqual(f.record.remainingBySeat[2], 0,
    'xg()=0 must not be overwritten by a stale positive GB()');
}

// Stage 10: apply the exact eRule4P CardType whitelist before scoring and output.
{
  const invalidTripleSingle = new CardSet([3, 3, 3, 4], 7, 1);
  const validSingle = new CardSet([5], 1, 3);
  const f = runPlay({
    isLead: true,
    hand: [3, 3, 3, 4, 5],
    catalog: [invalidTripleSingle, validSingle],
    original: invalidTripleSingle,
    remaining: [5, 5, 5, 5]
  });
  assert.strictEqual(f.record.selectedType, 1, 'must never select 3+single in eRule4P');
  assert.strictEqual(f.record.selectedRuleAllowed, true);
  assert.strictEqual(f.result.Size(), 1);
  assert.strictEqual(f.result.la(0).Number(), 5);
  assert.ok((f.record.ruleRejectedCandidates || 0) > 0);

  const twoJokerBomb = new CardSet([14, 15], 25, 15);
  const validSingleResponse = new CardSet([5], 1, 3);
  const g = runPlay({
    isLead: false,
    hand: [4, 4, 5, 14, 15],
    lastGive: new CardSet([3], 1, 1),
    lastActor: 2,
    landlord: 2,
    responses: [twoJokerBomb, validSingleResponse],
    catalog: [twoJokerBomb, validSingleResponse],
    original: twoJokerBomb,
    remaining: [5, 5, 5, 5]
  });
  assert.strictEqual(g.record.selectedType, 1, 'two-joker bomb must be excluded while legal same-type responses remain');
  assert.strictEqual(g.record.selectedRuleAllowed, true);
  assert.ok((g.record.ruleRejectedCandidates || 0) > 0);

  const invalidBombWing = new CardSet([6, 6, 6, 6, 7, 8], 13, 4);
  const pass = runPlay({
    isLead: false,
    hand: [6, 6, 6, 6, 7, 8],
    lastGive: new CardSet([5, 5], 3, 2),
    lastActor: 2,
    landlord: 2,
    responses: [invalidBombWing],
    catalog: [invalidBombWing],
    original: invalidBombWing,
    remaining: [6, 5, 5, 5]
  });
  assert.strictEqual(pass.result.Size(), 0, 'unregistered bomb-with-wings output must be cleared rather than animated');
  assert.strictEqual(pass.record.reason, 'no_legal_4p_response_pass');
  assert.strictEqual(pass.record.action, 'pass');
}

// Four jokers are separately registered by eRule4P; retain this special type.
{
  const fourJoker = new CardSet([14, 14, 15, 15], 28, 15);
  const E = require('../src/play_evaluator');
  assert.strictEqual(E.isFourPlayerCandidateAllowed(E.describeCandidate([14, 14, 15, 15], 28, 15)), true);
}


// Stage 17: the smallest sufficient four-card bomb wins a bomb-on-bomb response.
{
  const weakFour = new CardSet([9, 9, 9, 9], 15, 7);
  const strongFour = new CardSet([2, 2, 2, 2], 15, 13);
  const longBomb = new CardSet([8, 8, 8, 8, 8, 8], 26, 6);
  const f = runPlay({
    isLead: false,
    hand: [9, 9, 9, 9, 2, 2, 2, 2, 8, 8, 8, 8, 8, 8],
    lastGive: new CardSet([3, 3, 3, 3], 15, 1),
    lastActor: 1, landlord: 1,
    responses: [longBomb, strongFour, weakFour],
    catalog: [longBomb, strongFour, weakFour],
    original: strongFour,
    remaining: [14, 20, 8, 24]
  });
  assert.strictEqual(f.record.selectedSize, 4);
  assert.strictEqual(f.record.selectedStrength, 7);
  assert.strictEqual(f.result.Size(), 4);
  assert.strictEqual(f.result.la(0).Number(), 9);
  assert.strictEqual(f.record.bombResponseMode, 'weakest_sufficient_bomb');
}

console.log('Cocos trusted-play hook tests passed');
