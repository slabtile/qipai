'use strict';
const assert = require('assert');
const {evaluateFourPlayerBid, DEFAULT_CONFIG} = require('../src/bid_evaluator');
const levels = {normal:Array.from({length:13},(_,i)=>i+1),smallJoker:14,bigJoker:15,two:13,ace:12,king:11,queen:10};

function makeCounts(entries) {
  const c = Array(16).fill(0);
  for (const key of Object.keys(entries)) c[Number(key)] = entries[key];
  return c;
}
function total(c) { return c.reduce((a, b) => a + b, 0); }
function padSingles(c, need) {
  // add filler cards on low ranks without creating new bombs/triples
  for (let lv = 1; lv <= 9 && need > 0; lv++) {
    while (need > 0 && c[lv] < 3) { c[lv]++; need--; }
  }
  assert.strictEqual(need, 0, 'padSingles must fill exactly');
  return c;
}
function bid(counts, extra = {}) {
  return evaluateFourPlayerBid(Object.assign({counts, levels, handSize: total(counts), currentMaxOrder: 3, playingMethod: 7}, extra));
}

// Weak hand: no bombs -> pass.
const weak = Array(16).fill(0);
for (let i=1;i<=8;i++) weak[i]=3;
weak[9]=1;
assert.strictEqual(bid(weak).order, 3);
assert.strictEqual(bid(weak).reason, 'below_bid_threshold');

// ---- Policy 2027-01-02: one-point bid requires overwhelming bomb power ----

// (a) Five bombs (all four-of-a-kind) -> bid one point.
const fiveBombs = makeCounts({13:4,12:4,11:4,10:4,9:4,8:1,7:1,6:1,5:1,4:1});
let d = bid(fiveBombs);
assert.strictEqual(total(fiveBombs), 25);
assert.strictEqual(d.totalBombCount, 5);
assert.strictEqual(d.longBombCount, 0);
assert.strictEqual(d.desiredOrder, 4);
assert.strictEqual(d.order, 4);
assert.strictEqual(d.reason, 'strong_hand');

// (b) Four bombs with at least one multi-card bomb (5/6/7/8-of-a-kind) -> bid one point.
for (const longCount of [5, 6, 7, 8]) {
  const c = makeCounts({13:longCount, 12:4, 11:4, 10:4});
  padSingles(c, 25 - total(c));
  assert.strictEqual(total(c), 25);
  const r = bid(c);
  assert.strictEqual(r.totalBombCount, 4, 'longCount=' + longCount);
  assert.strictEqual(r.longBombCount, 1, 'longCount=' + longCount);
  assert.strictEqual(r.order, 4, '4 bombs incl a ' + longCount + '-card bomb must bid');
}

// (c) Four plain bombs (no long bomb) -> pass.
const fourPlainBombs = (() => { const c = makeCounts({13:4,12:4,11:4,10:4}); padSingles(c, 25 - total(c)); return c; })();
d = bid(fourPlainBombs);
assert.strictEqual(d.totalBombCount, 4);
assert.strictEqual(d.longBombCount, 0);
assert.strictEqual(d.order, 3);

// (d) Three bombs, even with a long bomb -> pass (needs at least four).
const threeBombsLong = (() => { const c = makeCounts({13:5,12:4,11:4}); padSingles(c, 25 - total(c)); return c; })();
d = bid(threeBombsLong);
assert.strictEqual(d.totalBombCount, 3);
assert.strictEqual(d.longBombCount, 1);
assert.strictEqual(d.order, 3);

// (e) The four-joker bomb counts as one bomb.
// E1: four-joker + 3 plain rank bombs = 4 bombs, no long bomb -> pass.
const jokerPlus3Plain = (() => { const c = makeCounts({14:2,15:2,13:4,12:4,11:4}); padSingles(c, 25 - total(c)); return c; })();
d = bid(jokerPlus3Plain);
assert.strictEqual(d.fourJokerBomb, true);
assert.strictEqual(d.totalBombCount, 4);
assert.strictEqual(d.longBombCount, 0);
assert.strictEqual(d.order, 3);
// E2: four-joker + 3 rank bombs incl. one long bomb -> bid.
const jokerPlus3WithLong = (() => { const c = makeCounts({14:2,15:2,13:5,12:4,11:4}); padSingles(c, 25 - total(c)); return c; })();
d = bid(jokerPlus3WithLong);
assert.strictEqual(d.totalBombCount, 4);
assert.strictEqual(d.longBombCount, 1);
assert.strictEqual(d.order, 4);
// E3: four-joker + 4 plain rank bombs = 5 bombs -> bid.
const jokerPlus4Plain = (() => { const c = makeCounts({14:2,15:2,13:4,12:4,11:4,10:4}); padSingles(c, 25 - total(c)); return c; })();
d = bid(jokerPlus4Plain);
assert.strictEqual(d.totalBombCount, 5);
assert.strictEqual(d.order, 4);

// (f) Bids never exceed one point and never raise over an existing bid.
assert.strictEqual(bid(fiveBombs, {currentMaxOrder: 4}).order, 3);
assert.strictEqual(bid(fiveBombs, {currentMaxOrder: 4}).reason, 'desired_bid_not_above_current');
assert.strictEqual(bid(fiveBombs, {currentMaxOrder: 5}).order, 3);
assert.strictEqual(bid(fiveBombs, {currentMaxOrder: 6}).order, 3);
assert.strictEqual(bid(fiveBombs, {currentMaxOrder: 6}).reason, 'no_higher_bid_available');
assert.strictEqual(bid(fiveBombs, {playingMethod: 6}).order, 3);
assert.strictEqual(bid(fiveBombs, {handSize: 12}).reason, 'invalid_hand');
assert.strictEqual(evaluateFourPlayerBid({counts: fiveBombs, levels, handSize: 25, currentMaxOrder: 3, playingMethod: 7}, {enabled: false}).reason, 'disabled');

// Config sanity.
assert.strictEqual(DEFAULT_CONFIG.targetPlayingMethod, 7);
assert.strictEqual(DEFAULT_CONFIG.maxBidOrder, 4);
assert.strictEqual(DEFAULT_CONFIG.bombBidMinBombs, 5);
assert.strictEqual(DEFAULT_CONFIG.bombBidLongBombMinBombs, 4);
console.log('Bid evaluator tests passed');
