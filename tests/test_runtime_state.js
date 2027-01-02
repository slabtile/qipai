'use strict';
const assert = require('assert');
const R = require('../src/runtime_state');

{
  const hand = [3, 3, 4, 14, 15];
  const result = R.buildUnseenCounts(hand, []);
  assert.strictEqual(result.valid, true);
  assert.strictEqual(result.seenCards, 5);
  assert.strictEqual(result.unseenTotal, 103);
  assert.strictEqual(result.counts[1], 6);
  assert.strictEqual(result.counts[14], 1);
}
{
  const overdraw = R.buildUnseenCounts(new Array(9).fill(3), []);
  assert.strictEqual(overdraw.valid, false);
  assert.strictEqual(overdraw.reason, 'deck_count_exceeded');
}
{
  const invalid = R.buildUnseenCounts([99], []);
  assert.strictEqual(invalid.valid, false);
  assert.strictEqual(invalid.reason, 'invalid_card_number');
}
{
  const result = R.reconcileRemainingBySeat([
    { value: 20, source: 'xg' }, { value: 33, source: 'xg' },
    { value: 15, source: 'xg' }, { value: 0, source: 'xg' }
  ], 40);
  assert.strictEqual(result.valid, true);
  assert.deepStrictEqual(result.counts, [20, 33, 15, 0]);
}
{
  const result = R.reconcileRemainingBySeat([
    { value: 20, source: 'xg' }, { value: NaN, source: 'unknown' },
    { value: 15, source: 'xg' }, { value: 0, source: 'xg' }
  ], 40);
  assert.strictEqual(result.valid, true);
  assert.strictEqual(result.inferredSeat, 1);
  assert.deepStrictEqual(result.counts, [20, 33, 15, 0]);
}
{
  const result = R.reconcileRemainingBySeat([
    { value: 25, source: 'xg' }, { value: 0, source: 'gb' },
    { value: 20, source: 'xg' }, { value: 10, source: 'xg' }
  ], 40);
  assert.strictEqual(result.valid, true);
  assert.strictEqual(result.inferredSeat, 1);
  assert.deepStrictEqual(result.counts, [25, 13, 20, 10]);
}
{
  const result = R.reconcileRemainingBySeat([
    { value: 25, source: 'xg' }, { value: NaN, source: 'unknown' },
    { value: NaN, source: 'unknown' }, { value: 10, source: 'xg' }
  ], 40);
  assert.strictEqual(result.valid, false);
  assert.strictEqual(result.reason, 'multiple_seats_unknown');
}
{
  const result = R.reconcileRemainingBySeat([
    { value: 25, source: 'xg' }, { value: 0, source: 'xg' },
    { value: 20, source: 'xg' }, { value: 10, source: 'xg' }
  ], 40);
  assert.strictEqual(result.valid, false, 'do not treat an xg zero as an unknown/assumed hand');
}
console.log('Runtime state validation tests passed');
