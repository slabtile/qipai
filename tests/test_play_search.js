'use strict';
const assert = require('assert');
const E = require('../src/play_evaluator');
const S = require('../src/play_search');

function c(numbers, type, strength) { return E.describeCandidate(numbers, type, strength); }
function counts(numbers) { return E.countsFromNumbers(numbers); }

{
  const hand = counts([3, 3, 4, 4, 5, 6, 7, 8, 9]);
  const candidates = [
    c([3], 1, 1),
    c([5], 1, 3),
    c([6, 7, 8, 9, 5], 5, 7),
    c([3, 3], 2, 1),
    c([4, 4], 2, 2)
  ];
  const catalog = candidates.concat([
    c([6, 7, 8, 9, 5], 5, 7),
    c([3, 3], 2, 1),
    c([4, 4], 2, 2),
    c([6], 1, 4),
    c([7], 1, 5),
    c([8], 1, 6),
    c([9], 1, 7)
  ]);
  const result = S.rankCandidates({
    handCounts: hand,
    candidates,
    catalog,
    context: { lead: true }
  }, { depth: 2, width: 6, nodes: 90, firstMoves: 5 });
  assert.strictEqual(result.scores.length, candidates.length);
  assert.ok(result.nodes <= 90, 'search must obey its node budget');
  assert.ok(result.scores.every(Number.isFinite));
  assert.ok(result.ranked.length > 0);
}

{
  const hand = counts([3, 3, 4, 4, 5]);
  const catalog = [c([3], 1, 1), c([4], 1, 2), c([5], 1, 3), c([3, 3], 2, 1), c([4, 4], 2, 2)];
  const opts = { depth: 2, width: 4, nodes: 45, firstMoves: 5 };
  const a = S.rankCandidates({ handCounts: hand, candidates: catalog, catalog }, opts);
  const b = S.rankCandidates({ handCounts: hand, candidates: catalog, catalog }, opts);
  assert.deepStrictEqual(a.scores, b.scores, 'bounded lookahead should be deterministic');
  assert.ok(a.nodes <= opts.nodes);
}


// Stage 17: bounded search prices breaking an intact bomb and exposes its weight.
{
  const hand = counts([3, 3, 3, 3, 4, 5, 6, 7]);
  const split = c([3], 1, 1);
  const safe = c([4], 1, 2);
  const catalog = [split, safe, c([3, 3, 3, 3], 15, 1), c([4, 5, 6, 7, 8], 2, 6)];
  const result = S.rankCandidates({
    handCounts: hand, candidates: [split, safe], catalog, context: { lead: true }
  }, { depth: 2, width: 6, nodes: 90, firstMoves: 2 });
  assert.ok(result.nodes <= 90);
  assert.strictEqual(result.weight, 0.44);
  assert.ok(result.scores.every(Number.isFinite));
}

console.log('Play search tests passed');
