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
  assert.ok(splitBomb.splitPenalty >= 18);
  assert.strictEqual(splitBomb.bombSplitLosses, 1);
  assert.ok(splitBomb.score > keepBomb.score, 'the evaluator should preserve a four-card bomb when possible');
}

// Stage 16: never split a J bomb to beat an ordinary pair when a safe pair exists.
{
  const hand = counts([11, 11, 11, 11, 10, 10, 8, 8]);
  const pairTen = candidate([10, 10], 3, 8);
  const pairJack = candidate([11, 11], 3, 9);
  const response = E.choosePlay({
    handCounts: hand,
    candidates: [pairJack, pairTen],
    context: {
      follow: true, playingMethod: 7, lastGiveIsBomb: false,
      lastActor: 3, selfSeat: 0, landlordSeat: 3,
      urgent: false, pressure: false
    }
  });
  assert.strictEqual(response.pass, false);
  assert.strictEqual(response.index, 1, 'use the ordinary pair of 10s and retain the four-J bomb');
  assert.ok(response.bombSplitFilteredCandidates >= 1);

  const onlyJackPair = E.choosePlay({
    handCounts: hand,
    candidates: [pairJack],
    context: {
      follow: true, playingMethod: 7, lastGiveIsBomb: false,
      lastActor: 3, selfSeat: 0, landlordSeat: 3,
      urgent: false, pressure: false
    }
  });
  assert.strictEqual(onlyJackPair.pass, true);
  assert.strictEqual(onlyJackPair.reason, 'bomb_split_saved');

  const urgentJackPair = E.choosePlay({
    handCounts: hand,
    candidates: [pairJack],
    context: {
      follow: true, playingMethod: 7, lastGiveIsBomb: false,
      lastActor: 3, selfSeat: 0, landlordSeat: 3,
      urgent: true, pressure: true
    }
  });
  assert.strictEqual(urgentJackPair.pass, false,
    'urgency may override bomb preservation when an enemy is about to go out');
}

// Stage 16: a pair of J is a valid response to a pair of 9 when it is not a bomb split.
{
  const hand = counts([11, 11, 10, 8, 7, 6]);
  const pairJack = candidate([11, 11], 3, 9);
  const result = E.choosePlay({
    handCounts: hand,
    candidates: [pairJack],
    context: {
      follow: true, playingMethod: 7, lastGiveIsBomb: false,
      lastActor: 3, selfSeat: 0, landlordSeat: 3,
      urgent: false, pressure: false
    }
  });
  assert.strictEqual(result.pass, false);
  assert.strictEqual(result.index, 0);
}

{
  const hand = counts([3, 3]);
  const result = E.choosePlay({
    handCounts: hand,
    candidates: [candidate([3, 3], 2, 1)],
    context: { lead: true, selfSeat: 0 }
  });
  assert.strictEqual(result.index, 0);
  assert.strictEqual(result.reason, 'immediate_finish');
}

{
  const hand = counts([3, 3, 4, 4]);
  const response = candidate([4, 4], 2, 2);
  const protectedResult = E.choosePlay({
    handCounts: hand,
    candidates: [response],
    context: { follow: true, lastActor: 1, selfSeat: 0, landlordSeat: 2, urgent: false }
  });
  assert.strictEqual(protectedResult.pass, true);
  assert.strictEqual(protectedResult.reason, 'protect_teammate');

  const urgentResult = E.choosePlay({
    handCounts: hand,
    candidates: [candidate([4, 4], 2, 2)],
    context: { follow: true, lastActor: 1, selfSeat: 0, landlordSeat: 2, urgent: true }
  });
  assert.strictEqual(urgentResult.pass, false, 'a short landlord hand should trigger an emergency block');
}

{
  const hand = counts([4, 4, 4, 4, 9]);
  const response = candidate([4, 4, 4, 4], 15, 2);
  const context = {
    follow: true, lastActor: 2, selfSeat: 0, landlordSeat: 1,
    teammateRemaining: 8, lastGiveIsBomb: true, urgent: false, pressure: false,
    landlordNextAfterSelf: true
  };
  const safePass = E.choosePlay({
    handCounts: hand, candidates: [response],
    context: Object.assign({}, context, { teammateLeadThreatRisk: 0 })
  });
  assert.strictEqual(safePass.pass, true);
  const defensiveBlock = E.choosePlay({
    handCounts: hand, candidates: [response],
    context: Object.assign({}, context, { teammateLeadThreatRisk: 0.125 })
  });
  assert.strictEqual(defensiveBlock.pass, false);
  assert.strictEqual(defensiveBlock.index, 0);
  const landlordNotNext = E.choosePlay({
    handCounts: hand, candidates: [response],
    context: Object.assign({}, context, { landlordNextAfterSelf: false, teammateLeadThreatRisk: 1 })
  });
  assert.strictEqual(landlordNotNext.pass, true);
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
  const fourBomb = candidate([3, 3, 3, 3], 15, 1);
  const knownHigherBomb = E.emptyCounts();
  knownHigherBomb[2] = 4;
  const landlordThreat = E.estimateSampledThreat(fourBomb, knownHigherBomb, [4], 64, 6789);
  assert.strictEqual(landlordThreat.risk, 1);
}

// eRule4P is a restricted native registry, not the generic three-player DDZ type set.
{
  const allowed = [
    candidate([3], 1, 1),
    candidate([3, 4, 5, 6, 7], 2, 5),
    candidate([3, 3], 3, 1),
    candidate([3, 3, 4, 4, 5, 5], 4, 3),
    candidate([3, 3, 3], 5, 1),
    candidate([3, 3, 3, 4, 4, 4], 6, 2),
    candidate([3, 3, 3, 4, 4], 8, 1),
    candidate([3, 3, 3, 4, 4, 4, 5, 5, 6, 6], 10, 3),
    candidate([3, 3, 3, 3], 15, 1),
    candidate([3, 3, 3, 3, 3, 3], 26, 1),
    candidate([14, 14, 15, 15], 28, 15)
  ];
  for (const c of allowed) assert.strictEqual(E.isFourPlayerCandidateAllowed(c), true, 'registered eRule4P type ' + c.type);

  const forbidden = [
    candidate([3, 3, 3, 4], 7, 1),
    candidate([3, 3, 3, 4, 4, 4, 5, 5], 9, 1),
    candidate([3, 3, 3, 4, 4], 11, 1),
    candidate([3, 3, 3, 3, 4, 5], 13, 1),
    candidate([3, 3, 3, 3, 4, 4, 5, 5], 14, 1),
    candidate([14, 15], 25, 15),
    candidate([14, 14, 15], 27, 15),
    candidate([3, 3, 3, 3, 4], 26, 1)
  ];
  for (const c of forbidden) assert.strictEqual(E.isFourPlayerCandidateAllowed(c), false, 'unregistered/invalid eRule4P type ' + c.type);
  const restricted = E.choosePlay({
    handCounts: counts([3, 3, 3, 4]),
    candidates: [forbidden[0]],
    context: { lead: true, playingMethod: 7 }
  });
  assert.strictEqual(restricted.reason, 'no_valid_candidates', 'evaluator must reject forbidden 4P patterns defensively');
}

// 2027-01-02 bomb discipline + role/threat context (user rules):
// never answer a small lead with a bomb unless the enemy is nearly out,
// the target itself is a bomb, or the move finishes the hand.
{
  const hand = counts([6, 6, 6, 6, 8, 9, 10, 11]);
  const bomb = candidate([6, 6, 6, 6], 15, 4);
  const single = candidate([8], 1, 6);
  assert.strictEqual(bomb.isBomb, true);

  const onlyBomb = E.choosePlay({
    handCounts: hand,
    candidates: [bomb],
    context: { follow: true, lastActor: 2, selfSeat: 0, landlordSeat: 2, urgent: false, pressure: false, lastGiveIsBomb: false }
  });
  assert.strictEqual(onlyBomb.pass, true, 'only bomb available and no pressure -> pass the round');
  assert.strictEqual(onlyBomb.reason, 'bomb_saved');

  const mixed = E.choosePlay({
    handCounts: hand,
    candidates: [bomb, single],
    context: { follow: true, lastActor: 2, selfSeat: 0, landlordSeat: 2, urgent: false, pressure: false, lastGiveIsBomb: false }
  });
  assert.strictEqual(mixed.pass, false);
  assert.strictEqual(mixed.index, 1, 'the normal response is chosen, the bomb is filtered out');

  const urgentBomb = E.choosePlay({
    handCounts: hand,
    candidates: [bomb, single],
    context: { follow: true, lastActor: 2, selfSeat: 0, landlordSeat: 2, urgent: true, pressure: true }
  });
  assert.strictEqual(urgentBomb.pass, false, 'urgent (enemy <= 2) keeps the bomb available');
  const urgentBombOnly = E.choosePlay({
    handCounts: hand,
    candidates: [bomb],
    context: { follow: true, lastActor: 2, selfSeat: 0, landlordSeat: 2, urgent: true, pressure: true }
  });
  assert.strictEqual(urgentBombOnly.pass, false, 'urgent: a bomb-only hand may still intercept');
  assert.strictEqual(urgentBombOnly.index, 0);

  const pressureBomb = E.choosePlay({
    handCounts: hand,
    candidates: [bomb],
    context: { follow: true, lastActor: 2, selfSeat: 0, landlordSeat: 2, urgent: false, pressure: true }
  });
  assert.strictEqual(pressureBomb.pass, false, 'pressure zone (enemy <= 5) allows the bomb');

  const bombVsBomb = E.choosePlay({
    handCounts: hand,
    candidates: [bomb],
    context: { follow: true, lastActor: 2, selfSeat: 0, landlordSeat: 2, urgent: false, pressure: false, lastGiveIsBomb: true }
  });
  assert.strictEqual(bombVsBomb.pass, false, 'answering an enemy bomb may use a bomb');

  const bombScore = E.scoreCandidate(hand, bomb, { follow: true });
  const singleScore = E.scoreCandidate(hand, single, { follow: true });
  assert.ok(bombScore.resourcePenalty >= 9, 'bomb resource penalty must dominate');
  assert.ok(bombScore.score > singleScore.score, 'a bomb response must cost more than a single response');
}

// 2027-01-02: an unknown landlord (-1) must never make every other seat look
// like a teammate (device session 6 passed 13 times in a row because of this).
{
  assert.strictEqual(
    E.shouldProtectTeammate({ follow: true, lastActor: 1, selfSeat: 0, landlordSeat: -1 }),
    false,
    'unknown landlord -> no teammate protection'
  );
  const hand = counts([5, 5, 6]);
  const pair = candidate([5, 5], 2, 3);
  const r = E.choosePlay({
    handCounts: hand,
    candidates: [pair],
    context: { follow: true, lastActor: 1, selfSeat: 0, landlordSeat: -1, urgent: false, pressure: false }
  });
  assert.strictEqual(r.pass, false, 'unknown landlord -> respond instead of passing');
  assert.strictEqual(r.index, 0);
}

// 2027-01-02: do not waste a big joker when a 2 beats the same single
// (device session 7 decision 13 picked the joker over a 2).
{
  const hand = counts([10, 10, 11, 11, 12, 2, 14, 15, 3, 4, 5]);
  const c2 = candidate([2], 1, 13);
  const cj = candidate([15], 1, 15);
  const r = E.choosePlay({
    handCounts: hand,
    candidates: [cj, c2],
    risks: [0.0417, 0.458],
    context: { follow: true, lastActor: 2, selfSeat: 0, landlordSeat: 2, urgent: false, pressure: true }
  });
  assert.strictEqual(r.pass, false);
  assert.strictEqual(r.index, 1, 'prefer the 2 over the big joker when both beat the same single');
}

// 2027-01-02: when the enemy is nearly out (pressure), do not auto-pass for
// the teammate — pick the cheapest block instead (device session 8 d7).
{
  const hand = counts([6, 6, 8, 9]);
  const pair = candidate([6, 6], 2, 3);
  const r = E.choosePlay({
    handCounts: hand,
    candidates: [pair],
    context: { follow: true, lastActor: 1, selfSeat: 0, landlordSeat: 2, urgent: false, pressure: true }
  });
  assert.notStrictEqual(r.reason, 'protect_teammate');
  assert.strictEqual(r.pass, false);
  assert.strictEqual(r.index, 0);
}

// 2027-01-02: in the pressure zone a teammate with <= 2 cards left (about to
// win) is still protected; a teammate who is far from out is not.
{
  const hand = counts([6, 6, 8, 9]);
  const pair = candidate([6, 6], 2, 3);
  const r = E.choosePlay({
    handCounts: hand,
    candidates: [pair],
    context: { follow: true, lastActor: 1, selfSeat: 0, landlordSeat: 2, urgent: false, pressure: true, teammateRemaining: 2 }
  });
  assert.strictEqual(r.pass, true);
  assert.strictEqual(r.reason, 'protect_teammate');
  const r2 = E.choosePlay({
    handCounts: hand,
    candidates: [pair],
    context: { follow: true, lastActor: 1, selfSeat: 0, landlordSeat: 2, urgent: false, pressure: true, teammateRemaining: 9 }
  });
  assert.notStrictEqual(r2.reason, 'protect_teammate');
  assert.strictEqual(r2.pass, false);
}


// Stage 17: the bomb-preservation filter must not be undone by later candidate policy.
{
  const hand = counts([10, 10, 10, 10, 8, 8, 9, 9, 9, 9, 7, 7, 7, 7]);
  const splitPair = candidate([10, 10], 3, 8);
  const safePair = candidate([8, 8], 3, 6);
  const weakBomb = candidate([9, 9, 9, 9], 15, 7);
  const strongBomb = candidate([10, 10, 10, 10], 15, 8);
  const teamThreat = {
    follow: true, playingMethod: 7, lastGiveIsBomb: false,
    lastActor: 1, selfSeat: 0, landlordSeat: 2,
    landlordNextAfterSelf: true, teammateLeadThreatRisk: 1,
    urgent: false, pressure: false, teammateRemaining: 8
  };
  const safe = E.choosePlay({ handCounts: hand, candidates: [splitPair, safePair, weakBomb, strongBomb], context: teamThreat });
  assert.strictEqual(safe.pass, false);
  assert.strictEqual(safe.index, 1, 'use a safe non-bomb pair, never a split pair');
  assert.ok(safe.bombSplitFilteredCandidates >= 1);

  const emergency = E.choosePlay({ handCounts: hand, candidates: [splitPair, strongBomb, weakBomb], context: teamThreat });
  assert.strictEqual(emergency.pass, false);
  assert.strictEqual(emergency.index, 2, 'use the weakest intact bomb to defend a high-threat teammate lead');
  assert.strictEqual(emergency.reason, 'defensive_teammate_bomb_block');
  assert.strictEqual(emergency.bombResponseMode, 'defensive_teammate_bomb');

  const noThreat = E.choosePlay({
    handCounts: hand, candidates: [splitPair, strongBomb, weakBomb],
    context: Object.assign({}, teamThreat, { teammateLeadThreatRisk: 0.25 })
  });
  assert.strictEqual(noThreat.pass, true);
  assert.strictEqual(noThreat.reason, 'protect_teammate');
}

// Stage 17: bomb-on-bomb responses spend the minimum sufficient bomb.
{
  const hand = counts([9, 9, 9, 9, 2, 2, 2, 2, 8, 8, 8, 8, 8, 8]);
  const weakFour = candidate([9, 9, 9, 9], 15, 7);
  const strongFour = candidate([2, 2, 2, 2], 15, 13);
  const longBomb = candidate([8, 8, 8, 8, 8, 8], 26, 6);
  const result = E.choosePlay({
    handCounts: hand, candidates: [longBomb, strongFour, weakFour],
    context: { follow: true, playingMethod: 7, lastGiveIsBomb: true, urgent: false, pressure: false }
  });
  assert.strictEqual(result.pass, false);
  assert.strictEqual(result.index, 2);
  assert.strictEqual(result.bombResponseMode, 'weakest_sufficient_bomb');
}

// Stage 17: sampled risk detects higher registered composite patterns.
{
  const straight = candidate([3, 4, 5, 6, 7], 2, 5);
  assert.strictEqual(E.estimateSampledThreat(straight, E.countsFromNumbers([4, 5, 6, 7, 8]), [5], 1, 17).risk, 1);
  const triplePair = candidate([3, 3, 3, 4, 4], 8, 1);
  assert.strictEqual(E.estimateSampledThreat(triplePair, E.countsFromNumbers([4, 4, 4, 5, 5]), [5], 1, 23).risk, 1);
  const airplane = candidate([3, 3, 3, 4, 4, 4, 5, 5, 6, 6], 10, 2);
  assert.strictEqual(E.estimateSampledThreat(airplane, E.countsFromNumbers([4, 4, 4, 5, 5, 5, 7, 7, 8, 8]), [10], 1, 29).risk, 1);
}

console.log('Play evaluator tests passed');
