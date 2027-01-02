'use strict';
const assert = require('assert');
const E = require('../src/play_evaluator');

function counts(numbers) { return E.countsFromNumbers(numbers); }
function candidate(numbers, type, strength) { return E.describeCandidate(numbers, type, strength); }

{
  const c = counts([3, 3, 4, 4, 1, 2, 14, 15]);
  assert.strictEqual(E.total(c), 8);
  assert.strictEqual(c[1], 2);
  assert.strictEqual(c[2], 2);
  assert.strictEqual(c[12], 1);
  assert.strictEqual(c[13], 1);
  assert.strictEqual(c[14], 1);
  assert.strictEqual(c[15], 1);
}

{
  const hand = counts([3, 3, 4, 4, 5]);
  const splitPair = candidate([3], 1, 1);
  const shedLoose = candidate([5], 1, 3);
  const a = E.scoreCandidate(hand, splitPair, {});
  const b = E.scoreCandidate(hand, shedLoose, {});
  assert.ok(a.score > b.score, 'breaking a pair should cost more than shedding a loose single');
}

{
  const hand = counts([3, 3, 3, 3, 4]);
  const splitBomb = E.scoreCandidate(hand, candidate([3], 1, 1), {});
  const keepBomb = E.scoreCandidate(hand, candidate([4], 1, 2), {});
  assert.ok(splitBomb.splitPenalty >= 2.4);
  assert.ok(splitBomb.score > keepBomb.score, 'the evaluator should preserve a four-card bomb when possible');
}

{
  const hand = counts([3, 3, 4, 4]);
  const result = E.choosePlay({
    handCounts: hand,
    candidates: [candidate([3, 3], 2, 1), candidate([4], 1, 2)],
    context: { lead: true, selfSeat: 0 }
  });
  assert.strictEqual(result.index, 0);
  assert.strictEqual(result.reason, 'immediate_finish');
}

{
  const hand = counts([3, 3, 4]);
  const response = candidate([4, 4], 2, 2);
  const protectedResult = E.choosePlay({
    handCounts: hand,
    candidates: [response],
    context: { follow: true, lastActor: 1, selfSeat: 0, landlordSeat: 2, urgent: false }
  });
  assert.strictEqual(protectedResult.pass, true);
  assert.strictEqual(protectedResult.reason, 'protect_teammate');

  const urgentResult = E.choosePlay({
    handCounts: counts([3, 3, 4, 4]),
    candidates: [candidate([4, 4], 2, 2)],
    context: { follow: true, lastActor: 1, selfSeat: 0, landlordSeat: 2, urgent: true }
  });
  assert.strictEqual(urgentResult.pass, false, 'a short landlord hand should trigger an emergency block');
}

{
  const deck = E.emptyCounts();
  for (let i = 1; i <= 13; i++) deck[i] = 8;
  deck[14] = 2; deck[15] = 2;
  const probe = candidate([3], 1, 1);
  const a = E.estimateSampledThreat(probe, deck, [5, 5, 5], 40, 12345);
  const b = E.estimateSampledThreat(probe, deck, [5, 5, 5], 40, 12345);
  assert.strictEqual(a.risk, b.risk, 'sampling must be deterministic for reproducible calibration');
  assert.strictEqual(a.samples, 40);
  assert.ok(a.risk >= 0 && a.risk <= 1);
}

console.log('Play evaluator tests passed');
