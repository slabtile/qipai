/* Four-player DDZ play strategy primitives. All card legality remains in the native Cocos engine. */
var DDZAIPlayEvaluator = (function (root, factory) {
  var api = factory();
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  if (root) root.DDZAIPlayEvaluator = api;
  return api;
})(typeof globalThis !== 'undefined' ? globalThis : (typeof this !== 'undefined' ? this : null), function () {
  'use strict';

  function emptyCounts() { return new Array(16).fill(0); }

  function numberToLevel(n) {
    n = Number(n);
    if (n === 3) return 1;
    if (n === 4) return 2;
    if (n >= 5 && n <= 13) return n - 2;
    if (n === 1) return 12;
    if (n === 2) return 13;
    if (n === 14 || n === 15) return n;
    return 0;
  }

  function total(counts) {
    var n = 0;
    for (var i = 1; i <= 15; i++) n += Math.max(0, Math.floor(Number(counts && counts[i]) || 0));
    return n;
  }

  function countsFromNumbers(numbers) {
    var out = emptyCounts();
    if (!Array.isArray(numbers)) return out;
    for (var i = 0; i < numbers.length; i++) {
      var level = numberToLevel(numbers[i]);
      if (level > 0 && level <= 15) out[level]++;
    }
    return out;
  }

  function normalizeCounts(counts) {
    var out = emptyCounts();
    for (var i = 1; i <= 15; i++) {
      var n = Number(counts && counts[i]);
      out[i] = Number.isFinite(n) && n > 0 ? Math.floor(n) : 0;
    }
    return out;
  }

  function subtractCounts(hand, play) {
    var a = normalizeCounts(hand);
    var b = normalizeCounts(play);
    for (var i = 1; i <= 15; i++) {
      if (b[i] > a[i]) return null;
      a[i] -= b[i];
    }
    return a;
  }

  function countRuns(counts, minCount, minLength) {
    var value = 0;
    var run = 0;
    // The 2 and jokers are excluded from ordinary straights / pair runs.
    for (var i = 1; i <= 12; i++) {
      if (counts[i] >= minCount) run++;
      else {
        if (run >= minLength) value += run - minLength + 1;
        run = 0;
      }
    }
    if (run >= minLength) value += run - minLength + 1;
    return value;
  }

  function fourJokerBomb(counts) {
    return Number(counts[14]) >= 2 && Number(counts[15]) >= 2;
  }

  // Exact native eRule4P registry mapping (wxapkg 485 / Stage190-191).
  // Algorithm IDs 1,4,6,8,9,10,12,15,21,27,32 map to CardTypes:
  // 1,2,3,4,5,6,8,10,15,26,28 respectively.
  // 3+single (7), 2-joker (25), 3-joker (27), and bomb-with-wings are not
  // registered. Four jokers (28) is registered and remains legal.
  var FOUR_PLAYER_ALLOWED_CARD_TYPES = Object.freeze({
    1: true, 2: true, 3: true, 4: true, 5: true, 6: true,
    8: true, 10: true, 15: true, 26: true, 28: true
  });

  function countRanks(counts, from, to, value) {
    var found = 0;
    for (var i = from; i <= to; i++) if (Number(counts[i]) === value) found++;
    return found;
  }

  function isSingleRankRun(counts, multiplicity, minLength) {
    var first = -1, last = -1, totalRanks = 0;
    for (var i = 1; i <= 12; i++) {
      var n = Number(counts[i]) || 0;
      if (n > 0) {
        if (n !== multiplicity) return false;
        if (first < 0) first = i;
        last = i;
        totalRanks++;
      }
    }
    for (var j = 13; j <= 15; j++) if ((Number(counts[j]) || 0) !== 0) return false;
    return first >= 0 && last - first + 1 === totalRanks && totalRanks >= minLength;
  }

  function isFourPlayerAirplaneWithPairs(counts, size) {
    if (size < 10 || size % 5 !== 0) return false;
    var bodyLength = size / 5;
    if (bodyLength < 2 || bodyLength > 12) return false;
    for (var start = 1; start <= 13 - bodyLength; start++) {
      var valid = true;
      for (var r = 1; r <= 12; r++) {
        var n = Number(counts[r]) || 0;
        var inBody = r >= start && r < start + bodyLength;
        if (inBody ? n !== 3 : (n !== 0 && n !== 2)) { valid = false; break; }
      }
      if (!valid) continue;
      for (var j = 13; j <= 15; j++) if ((Number(counts[j]) || 0) !== 0) valid = false;
      if (!valid) continue;
      if (countRanks(counts, 1, 12, 2) === bodyLength) return true;
    }
    return false;
  }

  function isFourPlayerCandidateAllowed(candidate) {
    if (!candidate || !candidate.counts) return false;
    var type = Number(candidate.type);
    var counts = normalizeCounts(candidate.counts);
    var size = total(counts);
    if (!FOUR_PLAYER_ALLOWED_CARD_TYPES[type] || size <= 0) return false;
    if (candidate.size !== undefined && Number(candidate.size) !== size) return false;
    switch (type) {
      case 1: return size === 1;
      case 2: return size >= 5 && isSingleRankRun(counts, 1, 5);
      case 3: return size === 2 && countRanks(counts, 1, 15, 2) === 1;
      case 4: return size >= 6 && size % 2 === 0 && isSingleRankRun(counts, 2, 3);
      case 5: return size === 3 && countRanks(counts, 1, 15, 3) === 1;
      case 6: return size >= 6 && size % 3 === 0 && isSingleRankRun(counts, 3, 2);
      case 8:
        return size === 5
          && countRanks(counts, 1, 15, 3) === 1
          && countRanks(counts, 1, 15, 2) === 1;
      case 10: return isFourPlayerAirplaneWithPairs(counts, size);
      case 15: return size === 4 && countRanks(counts, 1, 13, 4) === 1;
      case 26: return size >= 5 && countRanks(counts, 1, 13, size) === 1;
      case 28: return size === 4 && counts[14] === 2 && counts[15] === 2;
      default: return false;
    }
  }

  function scoreHandShape(rawCounts) {
    var counts = normalizeCounts(rawCounts);
    var cards = total(counts);
    if (!cards) return { score: 0, estimatedTurns: 0, singles: 0, pairs: 0, triples: 0, bombs: 0, longBombs: 0 };
    var singles = 0, pairs = 0, triples = 0, bombs = 0, longBombs = 0;
    var turns = 0;
    for (var i = 1; i <= 15; i++) {
      var n = counts[i];
      if (!n) continue;
      if (n >= 4) {
        bombs++;
        if (n >= 5) longBombs++;
        turns++;
      } else if (n === 3) { triples++; turns++; }
      else if (n === 2) { pairs++; turns++; }
      else { singles++; turns++; }
    }
    var fourJokers = fourJokerBomb(counts);
    if (fourJokers) {
      // The two joker pairs form one special bomb instead of two pairs.
      turns -= 1;
      pairs = Math.max(0, pairs - 2);
      bombs++;
    }
    var straightPotential = countRuns(counts, 1, 5);
    var pairPotential = countRuns(counts, 2, 3);
    var triplePotential = countRuns(counts, 3, 2);
    var savings = straightPotential * 0.72 + pairPotential * 0.86 + triplePotential * 0.62;
    var estimatedTurns = Math.max(0, turns - savings);
    var fragility = singles * 0.42 + pairs * 0.12 + (counts[1] > 0 ? 0.1 : 0);
    var score = estimatedTurns * 10 + fragility + bombs * 0.16 + longBombs * 0.12;
    return {
      score: Math.round(score * 1000) / 1000,
      estimatedTurns: Math.round(estimatedTurns * 1000) / 1000,
      singles: singles, pairs: pairs, triples: triples, bombs: bombs, longBombs: longBombs,
      fourJokerBomb: fourJokers,
      straightPotential: straightPotential,
      pairPotential: pairPotential,
      triplePotential: triplePotential,
      cards: cards
    };
  }

  function describeCandidate(numbers, type, strength) {
    var counts = countsFromNumbers(numbers);
    var size = total(counts);
    var rank = Number(strength);
    if (!Number.isFinite(rank) || rank <= 0) {
      rank = 0;
      for (var i = 1; i <= 15; i++) if (counts[i]) rank = Math.max(rank, i);
    }
    var maxSameRank = 0;
    for (var j = 1; j <= 15; j++) maxSameRank = Math.max(maxSameRank, counts[j]);
    var fourJokers = fourJokerBomb(counts);
    return {
      counts: counts,
      size: size,
      type: Number(type) || 0,
      strength: rank,
      maxSameRank: maxSameRank,
      fourJokerBomb: fourJokers,
      isBomb: maxSameRank >= 4 || fourJokers || Number(type) === 15 || Number(type) === 26 || Number(type) === 28,
      cards: Array.isArray(numbers) ? numbers.slice() : []
    };
  }

  function bombSplitLossCount(beforeCounts, afterCounts) {
    var before = normalizeCounts(beforeCounts);
    var after = normalizeCounts(afterCounts);
    var losses = 0;
    for (var i = 1; i <= 15; i++) {
      var intactBefore = Math.floor(before[i] / 4);
      var intactAfter = Math.floor(after[i] / 4);
      if (intactBefore > intactAfter) losses += intactBefore - intactAfter;
    }
    // A four-joker bomb consists of two small and two big jokers.
    var hadFourJokerBomb = before[14] >= 2 && before[15] >= 2;
    var keepsFourJokerBomb = after[14] >= 2 && after[15] >= 2;
    if (hadFourJokerBomb && !keepsFourJokerBomb) losses++;
    return losses;
  }

  function splitPenalty(before, after, includeBombLosses) {
    var penalty = 0;
    for (var i = 1; i <= 15; i++) {
      var a = before[i], b = after[i];
      if (a < 4) {
        if (a === 3 && b > 0 && b < 3) penalty += 0.75;
        else if (a === 2 && b === 1) penalty += 0.48;
      }
    }
    // Structural bomb loss is intentionally more expensive than small tempo gains.
    if (includeBombLosses !== false) penalty += bombSplitLossCount(before, after) * 18;
    var beforePotential = countRuns(before, 1, 5) * 0.72
      + countRuns(before, 2, 3) * 0.86 + countRuns(before, 3, 2) * 0.62;
    var afterPotential = countRuns(after, 1, 5) * 0.72
      + countRuns(after, 2, 3) * 0.86 + countRuns(after, 3, 2) * 0.62;
    penalty += Math.max(0, beforePotential - afterPotential) * 0.55;
    return penalty;
  }

  function scoreCandidate(handCounts, candidate, context) {
    var ctx = context || {};
    var before = normalizeCounts(handCounts);
    var used = normalizeCounts(candidate && candidate.counts);
    var after = subtractCounts(before, used);
    var handSize = total(before);
    var size = total(used);
    if (!after || size <= 0 || size > handSize) {
      return { score: Infinity, reason: 'invalid_candidate', remaining: null, splitPenalty: 0, resourcePenalty: 0, riskPenalty: 0 };
    }
    if (size === handSize) {
      return { score: -10000, reason: 'immediate_finish', remaining: after, splitPenalty: 0, resourcePenalty: 0, riskPenalty: 0 };
    }
    var shape = scoreHandShape(after);
    var candidateIsBomb = !!(candidate && candidate.isBomb);
    var split = splitPenalty(before, after, !candidateIsBomb);
    var bombSplitLosses = candidateIsBomb ? 0 : bombSplitLossCount(before, after);
    var urgent = !!ctx.urgent;
    var pressure = !!ctx.pressure || urgent;
    var resource = 0;
    for (var i = 11; i <= 15; i++) {
      // 2027-01-02: raise high-card / joker cost — the device log showed a big
      // joker chosen over a 2 to beat a single (waste); a 2 or small card must win.
      var weight = i === 15 ? 2.2 : (i === 14 ? 1.7 : (i === 13 ? 0.85 : (i === 12 ? 0.45 : 0.32)));
      resource += used[i] * weight;
    }
    if (candidate && candidate.isBomb) {
      // Device test 2027-01-02: a 4-card bomb was picked over a single because
      // the absolute post-play hand score favors big plays. Raise bomb cost so
      // a bomb only pays off when the enemy is nearly out (pressure/urgent).
      resource += candidate.fourJokerBomb ? 16 : (size >= 5 ? 12 : 9.5);
    }
    var urgencyScale = urgent ? 0.28 : (pressure ? 0.6 : 1);
    resource *= urgencyScale;
    var risk = Math.max(0, Math.min(1, Number(ctx.risk) || 0));
    var riskWeight = urgent ? 2.4 : (pressure ? 1.4 : (ctx.follow ? 1.25 : 0.55));
    var sizeReward = Math.min(size, 12) * (ctx.follow ? 0.12 : 0.18);
    var score = shape.score + split + resource + risk * riskWeight - sizeReward;
    return {
      score: Math.round(score * 1000) / 1000,
      reason: 'evaluated',
      remaining: after,
      shape: shape,
      splitPenalty: Math.round(split * 1000) / 1000,
      bombSplitLosses: bombSplitLosses,
      resourcePenalty: Math.round(resource * 1000) / 1000,
      riskPenalty: Math.round(risk * riskWeight * 1000) / 1000,
      risk: risk,
      sizeReward: sizeReward
    };
  }

  function sameSide(a, b, landlordSeat) {
    if (!Number.isInteger(a) || !Number.isInteger(b) || !Number.isInteger(landlordSeat)) return null;
    // Unknown landlord (-1 / out of range): never assume "same side" — that used
    // to make every opponent look like a teammate and pass the whole game.
    if (landlordSeat < 0 || landlordSeat > 3) return null;
    if (a === landlordSeat || b === landlordSeat) return a === b;
    return true;
  }

  function shouldProtectTeammate(context) {
    var ctx = context || {};
    if (!ctx.follow || !Number.isInteger(ctx.lastActor) || ctx.lastActor === ctx.selfSeat) return false;
    return sameSide(ctx.selfSeat, ctx.lastActor, ctx.landlordSeat) === true;
  }

  function hasConsecutivePattern(counts, multiplicity, length, minimumHigh) {
    if (length < 1 || length > 12) return false;
    for (var start = 1; start <= 13 - length; start++) {
      var high = start + length - 1;
      if (high <= minimumHigh) continue;
      var valid = true;
      for (var rank = start; rank <= high; rank++) {
        if ((Number(counts[rank]) || 0) < multiplicity) { valid = false; break; }
      }
      if (valid) return true;
    }
    return false;
  }

  function hasBombBeating(candidate, enemyCounts) {
    if (!candidate || candidate.fourJokerBomb) return false;
    if (Number(enemyCounts[14]) >= 2 && Number(enemyCounts[15]) >= 2) return true;
    for (var rank = 1; rank <= 13; rank++) {
      var size = Number(enemyCounts[rank]) || 0;
      if (size < 4) continue;
      if (size > Number(candidate.size)
          || (size === Number(candidate.size) && rank > (Number(candidate.strength) || 0))) return true;
    }
    return false;
  }

  // Model all registered eRule4P patterns. Unsupported complex types must not
  // silently receive zero sampled threat.
  function sampleCanBeat(candidate, enemyCounts) {
    var c = candidate;
    if (!c || !c.size) return false;
    enemyCounts = normalizeCounts(enemyCounts);
    var rank = Number(c.strength) || 0;
    if (c.fourJokerBomb || Number(c.type) === 28) return false;
    if (c.isBomb || Number(c.type) === 15 || Number(c.type) === 26) return hasBombBeating(c, enemyCounts);
    if (hasBombBeating(c, enemyCounts)) return true;

    switch (Number(c.type)) {
      case 1:
        for (var single = rank + 1; single <= 15; single++) if (enemyCounts[single] >= 1) return true;
        return false;
      case 2:
        return c.size >= 5 && hasConsecutivePattern(enemyCounts, 1, c.size, rank);
      case 3:
        for (var pair = rank + 1; pair <= 15; pair++) if (enemyCounts[pair] >= 2) return true;
        return false;
      case 4:
        return c.size >= 6 && c.size % 2 === 0 && hasConsecutivePattern(enemyCounts, 2, c.size / 2, rank);
      case 5:
        for (var triple = rank + 1; triple <= 15; triple++) if (enemyCounts[triple] >= 3) return true;
        return false;
      case 6:
        return c.size >= 6 && c.size % 3 === 0 && hasConsecutivePattern(enemyCounts, 3, c.size / 3, rank);
      case 8:
        for (var body = rank + 1; body <= 13; body++) {
          if (enemyCounts[body] < 3) continue;
          for (var wing = 1; wing <= 15; wing++) {
            if (wing !== body && enemyCounts[wing] >= 2) return true;
          }
        }
        return false;
      case 10:
        if (c.size < 10 || c.size % 5 !== 0) return false;
        var bodyLength = c.size / 5;
        for (var bodyStart = 1; bodyStart <= 13 - bodyLength; bodyStart++) {
          var bodyHigh = bodyStart + bodyLength - 1;
          if (bodyHigh <= rank) continue;
          var bodyValid = true;
          for (var bodyRank = bodyStart; bodyRank <= bodyHigh; bodyRank++) {
            if (enemyCounts[bodyRank] < 3) { bodyValid = false; break; }
          }
          if (!bodyValid) continue;
          var pairRanks = 0;
          for (var wingRank = 1; wingRank <= 13; wingRank++) {
            if (wingRank < bodyStart || wingRank > bodyHigh) {
              if (enemyCounts[wingRank] >= 2) pairRanks++;
            }
          }
          if (pairRanks >= bodyLength) return true;
        }
        return false;
      default:
        return false;
    }
  }

  function estimateSampledThreat(candidate, unseenCounts, opponentSizes, sampleCount, seed) {
    var deck = normalizeCounts(unseenCounts);
    var sizes = Array.isArray(opponentSizes) ? opponentSizes.map(function (v) {
      var n = Math.floor(Number(v));
      return Number.isFinite(n) && n > 0 ? Math.min(n, 25) : 0;
    }).filter(function (v) { return v > 0; }) : [];
    var samples = Math.max(0, Math.min(128, Math.floor(Number(sampleCount) || 0)));
    if (!samples || !sizes.length || !candidate || !candidate.size) return { risk: 0, samples: 0, beatSamples: 0 };
    var deckTotal = total(deck);
    var need = sizes.reduce(function (a, b) { return a + b; }, 0);
    if (deckTotal < need) return { risk: 0, samples: 0, beatSamples: 0, reason: 'unknown_pool_too_small' };
    var state = (Number(seed) >>> 0) || 0x9e3779b9;
    function random(limit) {
      state ^= state << 13; state >>>= 0;
      state ^= state >>> 17; state >>>= 0;
      state ^= state << 5; state >>>= 0;
      return limit > 0 ? state % limit : 0;
    }
    var beatSamples = 0;
    for (var s = 0; s < samples; s++) {
      var pool = deck.slice();
      var beaten = false;
      for (var p = 0; p < sizes.length; p++) {
        var enemy = emptyCounts();
        for (var k = 0; k < sizes[p]; k++) {
          var roll = random(total(pool));
          var picked = 0;
          for (var rank = 1; rank <= 15; rank++) {
            roll -= pool[rank];
            if (roll < 0) { picked = rank; break; }
          }
          if (!picked) break;
          pool[picked]--;
          enemy[picked]++;
        }
        if (sampleCanBeat(candidate, enemy)) { beaten = true; break; }
      }
      if (beaten) beatSamples++;
    }
    return { risk: beatSamples / samples, samples: samples, beatSamples: beatSamples, reason: 'sampled' };
  }

  function chooseWeakestBombResponses(items) {
    var bombs = items.filter(function (item) { return !!(item.candidate && item.candidate.isBomb); });
    if (!bombs.length) return items;
    var minSize = Infinity;
    for (var i = 0; i < bombs.length; i++) minSize = Math.min(minSize, Number(bombs[i].candidate.size) || total(bombs[i].candidate.counts));
    bombs = bombs.filter(function (item) {
      return (Number(item.candidate.size) || total(item.candidate.counts)) === minSize;
    });
    var minStrength = Infinity;
    for (var j = 0; j < bombs.length; j++) minStrength = Math.min(minStrength, Number(bombs[j].candidate.strength) || 0);
    return bombs.filter(function (item) { return (Number(item.candidate.strength) || 0) === minStrength; });
  }

  function choosePlay(input, config) {
    var cfg = config || {};
    var hand = normalizeCounts(input && input.handCounts);
    var handSize = total(hand);
    var candidates = input && Array.isArray(input.candidates) ? input.candidates : [];
    var ctx = input && input.context ? input.context : {};
    if (!handSize || !candidates.length) return { index: -1, pass: false, reason: 'no_candidates', ranked: [] };
    var valid = [];
    for (var i = 0; i < candidates.length; i++) {
      var c = candidates[i];
      if (!c || !c.counts || total(c.counts) <= 0 || !subtractCounts(hand, c.counts)) continue;
      if (Number(ctx.playingMethod) === 7 && !isFourPlayerCandidateAllowed(c)) continue;
      valid.push({ index: i, candidate: c });
    }
    if (!valid.length) return { index: -1, pass: false, reason: 'no_valid_candidates', ranked: [] };
    var finishers = valid.filter(function (x) { return total(x.candidate.counts) === handSize; });
    if (finishers.length) {
      finishers.sort(function (a, b) { return Number(b.candidate.size) - Number(a.candidate.size); });
      return { index: finishers[0].index, pass: false, reason: 'immediate_finish', ranked: [], urgent: !!ctx.urgent };
    }

    var teammateProtection = shouldProtectTeammate(ctx);
    var teammateWinning = Number(ctx.teammateRemaining) >= 0 && Number(ctx.teammateRemaining) <= 2;
    var threatRisk = Math.max(0, Math.min(1, Number(ctx.teammateLeadThreatRisk) || 0));
    var threatThreshold = Number.isFinite(Number(ctx.teammateLeadThreatThreshold))
      ? Math.max(0, Math.min(1, Number(ctx.teammateLeadThreatThreshold))) : 0.5;
    var landlordCanTakeTeammateLead = teammateProtection
      && ctx.landlordNextAfterSelf === true && threatRisk >= threatThreshold;
    if (teammateProtection && !landlordCanTakeTeammateLead
        && !ctx.urgent && (!ctx.pressure || teammateWinning)) {
      return { index: -1, pass: true, reason: 'protect_teammate', ranked: [], urgent: false };
    }

    var preserveBombs = !ctx.urgent && !ctx.pressure && ctx.preserveBombs !== false;
    var allowed = valid.slice();
    var bombSplitFiltered = 0;
    if (preserveBombs) {
      // Filter by intersection: later policy stages must only narrow this list.
      allowed = allowed.filter(function (item) {
        var after = subtractCounts(hand, item.candidate.counts);
        var splits = !item.candidate.isBomb && after && bombSplitLossCount(hand, after) > 0;
        if (splits) bombSplitFiltered++;
        return !!after && !splits;
      });
      if (!allowed.length && bombSplitFiltered > 0) {
        return { index: -1, pass: true, reason: 'bomb_split_saved', ranked: [], urgent: false,
          bombSplitFilteredCandidates: bombSplitFiltered };
      }
    }

    var defensiveTeammateBomb = false;
    if (landlordCanTakeTeammateLead && !ctx.urgent && !ctx.pressure) {
      var safeNonBomb = allowed.filter(function (item) { return !item.candidate.isBomb; });
      if (safeNonBomb.length) {
        allowed = safeNonBomb;
      } else {
        allowed = allowed.filter(function (item) { return !!item.candidate.isBomb; });
        defensiveTeammateBomb = allowed.length > 0;
        if (!allowed.length) {
          return { index: -1, pass: true, reason: bombSplitFiltered ? 'bomb_split_saved' : 'protect_teammate',
            ranked: [], urgent: false, bombSplitFilteredCandidates: bombSplitFiltered };
        }
      }
    } else if (!ctx.urgent && !ctx.pressure && !ctx.lastGiveIsBomb) {
      var ordinaryResponses = allowed.filter(function (item) { return !item.candidate.isBomb; });
      if (ordinaryResponses.length) {
        allowed = ordinaryResponses;
      } else {
        return { index: -1, pass: true, reason: bombSplitFiltered ? 'bomb_split_saved' : 'bomb_saved',
          ranked: [], urgent: false, bombSplitFilteredCandidates: bombSplitFiltered };
      }
    }

    if (ctx.lastGiveIsBomb || defensiveTeammateBomb) allowed = chooseWeakestBombResponses(allowed);

    var ranked = [];
    for (var j = 0; j < allowed.length; j++) {
      var item = allowed[j];
      var risk = input && input.risks ? Number(input.risks[item.index]) || 0 : 0;
      var scored = scoreCandidate(hand, item.candidate, Object.assign({}, ctx, { risk: risk }));
      var look = input && input.searchScores ? Number(input.searchScores[item.index]) || 0 : 0;
      ranked.push({ index: item.index, score: scored.score + look, quickScore: scored.score, lookaheadScore: look, risk: risk, size: item.candidate.size });
    }
    ranked.sort(function (a, b) {
      if (a.score !== b.score) return a.score - b.score;
      if (a.size !== b.size) return b.size - a.size;
      return a.index - b.index;
    });
    return {
      index: ranked[0].index, pass: false,
      reason: defensiveTeammateBomb ? 'defensive_teammate_bomb_block' : 'best_evaluated_candidate',
      defensiveBombOverride: defensiveTeammateBomb,
      bombResponseMode: ctx.lastGiveIsBomb ? 'weakest_sufficient_bomb'
        : (defensiveTeammateBomb ? 'defensive_teammate_bomb' : 'none'),
      ranked: ranked, urgent: !!ctx.urgent,
      bombSplitFilteredCandidates: bombSplitFiltered
    };
  }
  return {
    numberToLevel: numberToLevel,
    emptyCounts: emptyCounts,
    total: total,
    countsFromNumbers: countsFromNumbers,
    normalizeCounts: normalizeCounts,
    subtractCounts: subtractCounts,
    FOUR_PLAYER_ALLOWED_CARD_TYPES: FOUR_PLAYER_ALLOWED_CARD_TYPES,
    isFourPlayerCandidateAllowed: isFourPlayerCandidateAllowed,
    scoreHandShape: scoreHandShape,
    describeCandidate: describeCandidate,
    scoreCandidate: scoreCandidate,
    bombSplitLossCount: bombSplitLossCount,
    estimateSampledThreat: estimateSampledThreat,
    shouldProtectTeammate: shouldProtectTeammate,
    choosePlay: choosePlay
  };
});
