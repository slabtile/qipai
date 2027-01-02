/* Runtime state validation for four-player, two-deck DDZ. */
var DDZAIRuntimeState = (function (root, factory) {
  var evaluator = (typeof DDZAIPlayEvaluator !== 'undefined')
    ? DDZAIPlayEvaluator
    : (typeof require === 'function' ? require('./play_evaluator.js') : null);
  var api = factory(evaluator);
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  if (root) root.DDZAIRuntimeState = api;
  return api;
})(typeof globalThis !== 'undefined' ? globalThis : (typeof this !== 'undefined' ? this : null), function (E) {
  'use strict';

  var DECK_SIZE = 108;
  var MAX_CARDS_PER_SEAT = 33;

  function deckCounts() {
    var out = E.emptyCounts();
    for (var i = 1; i <= 13; i++) out[i] = 8;
    out[14] = 2;
    out[15] = 2;
    return out;
  }

  function buildUnseenCounts(handNumbers, historyNumberLists) {
    var unseen = deckCounts();
    var seenCards = 0;
    var invalid = null;

    function subtractList(numbers, source) {
      if (!Array.isArray(numbers)) {
        invalid = invalid || { reason: 'invalid_card_list', source: source };
        return;
      }
      for (var i = 0; i < numbers.length; i++) {
        var level = E.numberToLevel(numbers[i]);
        if (!(level >= 1 && level <= 15)) {
          invalid = invalid || { reason: 'invalid_card_number', source: source, index: i };
          continue;
        }
        if (unseen[level] <= 0) {
          invalid = invalid || { reason: 'deck_count_exceeded', source: source, level: level };
          continue;
        }
        unseen[level]--;
        seenCards++;
      }
    }

    subtractList(handNumbers, 'hand');
    if (!Array.isArray(historyNumberLists)) {
      invalid = invalid || { reason: 'invalid_history' };
    } else {
      for (var h = 0; h < historyNumberLists.length; h++) {
        subtractList(historyNumberLists[h], 'history_' + h);
      }
    }

    if (invalid) {
      return {
        valid: false,
        reason: invalid.reason,
        detail: invalid,
        counts: null,
        seenCards: seenCards,
        unseenTotal: -1
      };
    }
    return {
      valid: true,
      reason: 'ok',
      detail: null,
      counts: unseen,
      seenCards: seenCards,
      unseenTotal: E.total(unseen)
    };
  }

  function reconcileRemainingBySeat(rawEntries, playedCount, options) {
    var cfg = options || {};
    var deckSize = Math.floor(Number(cfg.deckSize) || DECK_SIZE);
    var maxPerSeat = Math.floor(Number(cfg.maxPerSeat) || MAX_CARDS_PER_SEAT);
    var played = Number(playedCount);
    if (!Array.isArray(rawEntries) || rawEntries.length !== 4) {
      return { valid: false, reason: 'invalid_seat_entries', counts: [-1, -1, -1, -1], inferredSeat: -1, targetTotal: -1 };
    }
    if (!Number.isInteger(played) || played < 0 || played > deckSize) {
      return { valid: false, reason: 'invalid_played_count', counts: [-1, -1, -1, -1], inferredSeat: -1, targetTotal: -1 };
    }

    var target = deckSize - played;
    var counts = [-1, -1, -1, -1];
    var sources = [];
    var unknown = [];
    var suspectZero = [];
    var sum = 0;
    for (var i = 0; i < 4; i++) {
      var item = rawEntries[i];
      var value = item && typeof item === 'object' ? Number(item.value) : Number(item);
      var source = item && typeof item === 'object' ? String(item.source || 'unknown') : 'unknown';
      sources.push(source);
      if (Number.isInteger(value) && value >= 0 && value <= maxPerSeat) {
        counts[i] = value;
        sum += value;
        if (value === 0 && source === 'gb') suspectZero.push(i);
      } else {
        unknown.push(i);
      }
    }

    if (sum === target && unknown.length === 0) {
      return { valid: true, reason: 'deck_total_match', counts: counts, inferredSeat: -1, targetTotal: target, playedCount: played, sources: sources };
    }
    if (sum > target) {
      return { valid: false, reason: 'remaining_exceeds_deck_total', counts: counts, inferredSeat: -1, targetTotal: target, observedTotal: sum, playedCount: played, sources: sources };
    }

    // GB() can return 0 before a seat's hand object is initialized. Treat exactly
    // one such zero as unknown only when the 108-card conservation check fails.
    var unresolved = unknown.slice();
    if (target > sum && suspectZero.length === 1 && unresolved.indexOf(suspectZero[0]) < 0) {
      unresolved.push(suspectZero[0]);
      sum -= counts[suspectZero[0]];
      counts[suspectZero[0]] = -1;
    }
    if (unresolved.length === 1) {
      var missingSeat = unresolved[0];
      var residual = target - sum;
      if (Number.isInteger(residual) && residual >= 0 && residual <= maxPerSeat) {
        counts[missingSeat] = residual;
        return {
          valid: true,
          reason: 'single_seat_residual_inferred',
          counts: counts,
          inferredSeat: missingSeat,
          targetTotal: target,
          observedTotal: sum,
          playedCount: played,
          sources: sources
        };
      }
    }

    return {
      valid: false,
      reason: unresolved.length > 1 ? 'multiple_seats_unknown' : 'deck_total_mismatch',
      counts: counts,
      inferredSeat: -1,
      targetTotal: target,
      observedTotal: sum,
      playedCount: played,
      sources: sources
    };
  }

  return {
    deckCounts: deckCounts,
    buildUnseenCounts: buildUnseenCounts,
    reconcileRemainingBySeat: reconcileRemainingBySeat,
    DECK_SIZE: DECK_SIZE,
    MAX_CARDS_PER_SEAT: MAX_CARDS_PER_SEAT
  };
});
