'use strict';

/*
 * Conservative landlord-bid evaluator for the original four-player mode.
 * The caller supplies rank buckets from the game's own CNewCardSet.GetLevelTuple,
 * so this module does not reinterpret card IDs or duplicate the game's rank map.
 */
const DEFAULT_CONFIG = Object.freeze({
  enabled: true,
  targetPlayingMethod: 7,
  minHandSize: 20,
  maxHandSize: 30,
  // User policy (2027-01-02): trusted bidding never exceeds one point (order 4).
  // If someone else already bid higher, the evaluator returns 3 (pass).
  maxBidOrder: 4,
  // User policy (2027-01-02): call one point only with overwhelming bomb power:
  // at least 5 bombs, or 4 bombs where at least one is a multi-card bomb
  // (5/6/7/8 cards of a kind). The four-joker bomb counts as one bomb.
  bombBidMinBombs: 5,
  bombBidLongBombMinBombs: 4,
  logDecisions: true,
  // Outgoing-play strategy controls. Search and sampling are bounded and can be disabled independently.
  playAiEnabled: true,
  playThreatSampling: true,
  playMonteCarloSamples: 12,
  playThreatCandidateLimit: 16,
  // Stage 15: focused estimate before protecting a teammate lead.
  playTeammateThreatSamples: 64,
  playSearchEnabled: true,
  playSearchDepth: 2,
  playSearchWidth: 8,
  playSearchNodeBudget: 120,
  playSearchFirstMoves: 10,
  // Stage 9: include the native JG.Nuh enumeration plus original hints.
  playCandidateLimit: 512,
  // Stage 14: current-turn event guard and debounced persistence defaults.
  turnEventId: 2633,
  maxTurnEventAgeMs: 1500,
  logWriteDebounceMs: 120,
  statusWriteDebounceMs: 80,
  // wxapkg 485: the server flag setEnableClientTrustAI (g.S.Gaa.Wkc=1) makes T2c skip
  // w_() and stop the timer, so the client trust give never runs and plays are
  // server-side. When true, Wkc reads as 0 in four-player DDZ (pd 13/105) so the
  // original client trust chain T2c -> w_() -> mIc -> fJ works again.
  forceClientTrustGive: true
});

function finiteCount(counts, level) {
  const n = Number(counts && counts[level]);
  return Number.isFinite(n) && n > 0 ? Math.floor(n) : 0;
}

function evaluateFourPlayerBid(input, config = {}) {
  const cfg = Object.assign({}, DEFAULT_CONFIG, config || {});
  const counts = input && input.counts;
  const levels = input && input.levels;
  const handSize = Number(input && input.handSize);
  const currentMaxOrder = Number(input && input.currentMaxOrder);
  const mode = Number(input && input.playingMethod);

  const result = {
    order: 3,
    score: 0,
    desiredOrder: 3,
    reason: 'not_eligible',
    handSize: Number.isFinite(handSize) ? handSize : -1,
    playingMethod: Number.isFinite(mode) ? mode : -1,
    currentMaxOrder: Number.isFinite(currentMaxOrder) ? currentMaxOrder : -1,
    bombCount: 0,
    longBombCount: 0,
    fourJokerBomb: false
  };

  if (!cfg.enabled) { result.reason = 'disabled'; return result; }
  if (mode !== Number(cfg.targetPlayingMethod)) { result.reason = 'wrong_playing_method'; return result; }
  if (!Array.isArray(counts) || !levels || !Number.isFinite(handSize)
      || handSize < Number(cfg.minHandSize) || handSize > Number(cfg.maxHandSize)) {
    result.reason = 'invalid_hand'; return result;
  }
  if (!Number.isFinite(currentMaxOrder) || currentMaxOrder < 3 || currentMaxOrder >= 6) {
    result.reason = 'no_higher_bid_available'; return result;
  }

  const small = finiteCount(counts, levels.smallJoker);
  const big = finiteCount(counts, levels.bigJoker);
  const twos = finiteCount(counts, levels.two);
  const aces = finiteCount(counts, levels.ace);
  const kings = finiteCount(counts, levels.king);
  const queens = finiteCount(counts, levels.queen);

  let bombs = 0;
  let longBombs = 0;
  let pairs = 0;
  let triples = 0;
  let weakSingles = 0;
  let score = 0;

  const jokerLevels = new Set([Number(levels.smallJoker), Number(levels.bigJoker)]);
  const rankLevels = Array.isArray(levels.normal) ? levels.normal : [];
  for (const rawLevel of rankLevels) {
    const level = Number(rawLevel);
    if (!Number.isInteger(level) || jokerLevels.has(level)) continue;
    const c = finiteCount(counts, level);
    if (c >= 4) {
      bombs++;
      if (c >= 5) longBombs++;
      score += 3.2 + (c >= 5 ? 1.6 + 0.25 * (c - 5) : 0);
    } else if (c === 3) {
      triples++;
      score += 1.0;
    } else if (c === 2) {
      pairs++;
      score += 0.45;
    } else if (c === 1) {
      weakSingles++;
      score -= 0.3;
    }
  }

  // High-card control weights reflect the two-deck four-player rules.
  score += big * 2.5 + small * 1.8 + twos * 1.25 + aces * 0.8 + kings * 0.5 + queens * 0.25;

  // Four-player mode has two copies of each joker: two small + two big form
  // the special four-joker bomb (CardType 28 in the recovered helper).
  const fourJokerBomb = small >= 2 && big >= 2;
  if (fourJokerBomb) score += 6.0;

  // Four 2s are an especially strong control group in this mode.
  if (twos >= 4) score += 1.8;

  // Reward compact runs in the remaining non-bomb ranks. This is deliberately
  // modest: full candidate decomposition remains the game's native algorithm.
  const sortedRanks = rankLevels.map(Number).filter(Number.isInteger).sort((a, b) => a - b);
  let run = 0;
  for (let i = 0; i < sortedRanks.length; i++) {
    if (finiteCount(counts, sortedRanks[i]) >= 1) run++;
    else run = 0;
    if (run === 5) { score += 0.45; run = 0; }
  }

  // Normalize small hand-size differences to the 25-card four-player deal.
  score *= 25 / handSize;
  result.score = Math.round(score * 100) / 100;
  result.bombCount = bombs;
  result.longBombCount = longBombs;
  result.fourJokerBomb = fourJokerBomb;
  const totalBombs = bombs + (fourJokerBomb ? 1 : 0);
  result.totalBombCount = totalBombs;
  result.reason = 'below_bid_threshold';

  // 2027-01-02 policy: the one-point bid is gated by bomb power only (score is
  // kept for records). Five bombs qualify; four bombs qualify only when at
  // least one of them is a multi-card bomb (5/6/7/8 cards of a kind).
  const minBombs = Number(cfg.bombBidMinBombs);
  const minBombsWithLong = Number(cfg.bombBidLongBombMinBombs);
  const bombPower = (Number.isFinite(minBombs) && totalBombs >= minBombs)
    || (Number.isFinite(minBombsWithLong) && totalBombs >= minBombsWithLong && longBombs >= 1);
  let desired = bombPower ? 4 : 3;
  const maxBidOrder = Number(cfg.maxBidOrder);
  if (Number.isFinite(maxBidOrder) && maxBidOrder >= 3 && desired > maxBidOrder) {
    desired = maxBidOrder;
  }
  result.desiredOrder = desired;

  if (desired > currentMaxOrder) {
    result.order = desired;
    result.reason = 'strong_hand';
  } else if (desired > 3) {
    result.reason = 'desired_bid_not_above_current';
  }
  return result;
}

if (typeof module !== 'undefined' && module.exports) {
  module.exports = { DEFAULT_CONFIG, evaluateFourPlayerBid };
}
