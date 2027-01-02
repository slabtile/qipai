'use strict';
const assert = require('assert');
const E = require('../src/play_evaluator');
const S = require('../src/play_search');

let seed = 0x73dd2401;
function random(limit) {
  seed ^= seed << 13; seed >>>= 0;
  seed ^= seed >>> 17; seed >>>= 0;
  seed ^= seed << 5; seed >>>= 0;
  return limit > 0 ? seed % limit : 0;
}
function shuffle(values) {
  const a = values.slice();
  for (let i = a.length - 1; i > 0; i--) {
    const j = random(i + 1);
    const x = a[i]; a[i] = a[j]; a[j] = x;
  }
  return a;
}
function numberForLevel(level) {
  if (level >= 1 && level <= 11) return level + 2;
  if (level === 12) return 1;
  if (level === 13) return 2;
  return level;
}
function makeCandidate(counts) {
  const numbers = [];
  for (let level = 1; level <= 15; level++) {
    for (let n = 0; n < counts[level]; n++) numbers.push(numberForLevel(level));
  }
  return E.describeCandidate(numbers, numbers.length === 1 ? 1 : numbers.length === 2 ? 2 : numbers.length === 3 ? 3 : 15, 0);
}

let cases = 0;
for (let iteration = 0; iteration < 500; iteration++) {
  const deck = [];
  for (const rank of [1, 2]) for (let copy = 0; copy < 8; copy++) deck.push(rank);
  for (let rank = 3; rank <= 13; rank++) for (let copy = 0; copy < 8; copy++) deck.push(rank);
  for (const rank of [14, 15]) for (let copy = 0; copy < 2; copy++) deck.push(rank);
  const dealt = shuffle(deck).slice(0, 25);
  const hand = E.countsFromNumbers(dealt);
  const candidates = [];
  for (let rank = 1; rank <= 15; rank++) {
    const count = hand[rank];
    if (!count) continue;
    const pick = 1 + random(Math.min(count, 4));
    const c = E.emptyCounts();
    c[rank] = pick;
    candidates.push(makeCandidate(c));
    if (candidates.length >= 12) break;
  }
  if (!candidates.length) continue;
  const decision = E.choosePlay({
    handCounts: hand,
    candidates,
    context: { lead: true, selfSeat: 0, landlordSeat: random(4), urgent: random(2) === 1 }
  });
  assert.ok(decision.index === -1 || (decision.index >= 0 && decision.index < candidates.length));
  if (decision.index >= 0) {
    const remaining = E.subtractCounts(hand, candidates[decision.index].counts);
    assert.ok(remaining, 'selected play must be a subset of the current hand');
    assert.ok(E.total(remaining) < E.total(hand), 'selected play must consume cards');
  }
  const shape = E.scoreHandShape(hand);
  assert.ok(Number.isFinite(shape.score));
  const search = S.rankCandidates({
    handCounts: hand,
    candidates,
    catalog: candidates,
    context: { lead: true }
  }, { depth: 1, width: 3, nodes: 24, firstMoves: 3 });
  assert.ok(search.nodes <= 24);
  assert.ok(search.scores.every(Number.isFinite));
  cases++;
}
assert.strictEqual(cases, 500);
console.log('Play strategy stress tests passed (' + cases + ' deterministic hands)');
