/* Bounded same-hand decomposition search over native-validated candidate patterns. */
var DDZAIPlaySearch = (function (root, factory) {
  var evaluator = (typeof DDZAIPlayEvaluator !== 'undefined')
    ? DDZAIPlayEvaluator
    : (typeof require === 'function' ? require('./play_evaluator.js') : null);
  var api = factory(evaluator);
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  if (root) root.DDZAIPlaySearch = api;
  return api;
})(typeof globalThis !== 'undefined' ? globalThis : (typeof this !== 'undefined' ? this : null), function (E) {
  'use strict';

  function key(counts) { return (counts || []).slice(1, 16).join(','); }

  function fits(remaining, move) {
    if (!move || !move.counts || !move.size) return false;
    for (var i = 1; i <= 15; i++) if ((move.counts[i] || 0) > (remaining[i] || 0)) return false;
    return true;
  }

  function applyMove(remaining, move) {
    return E.subtractCounts(remaining, move.counts);
  }

  function lookahead(initialCounts, catalog, options, budgetState) {
    var cfg = options || {};
    var depthLimit = Math.max(0, Math.min(4, Math.floor(Number(cfg.depth) || 2)));
    var width = Math.max(2, Math.min(24, Math.floor(Number(cfg.width) || 10)));
    var nodesLimit = Math.max(1, Math.min(1000, Math.floor(Number(cfg.nodes) || 160)));
    var beam = [{ counts: E.normalizeCounts(initialCounts), accumulated: 0, path: 0 }];
    var best = E.scoreHandShape(initialCounts).score + 12;
    var visited = Object.create(null);
    var nodes = 0;
    for (var depth = 0; depth < depthLimit && beam.length && nodes < nodesLimit; depth++) {
      var expanded = [];
      for (var b = 0; b < beam.length && nodes < nodesLimit; b++) {
        var state = beam[b];
        var stateKey = key(state.counts) + '|' + depth;
        if (visited[stateKey]) continue;
        visited[stateKey] = true;
        var moves = [];
        for (var m = 0; m < catalog.length; m++) if (fits(state.counts, catalog[m])) moves.push(catalog[m]);
        moves.sort(function (a, b) { return b.size - a.size || (a.strength || 0) - (b.strength || 0); });
        if (moves.length > 32) moves.length = 32;
        for (var j = 0; j < moves.length && nodes < nodesLimit; j++) {
          var next = applyMove(state.counts, moves[j]);
          if (!next) continue;
          nodes++;
          var empty = E.total(next) === 0;
          var nextCost = state.accumulated + 1.0 + Math.max(0, Number(moves[j].isBomb ? 0.8 : 0));
          var shape = E.scoreHandShape(next).score;
          var estimate = empty ? nextCost : nextCost + shape * 0.24;
          if (estimate < best) best = estimate;
          if (!empty) expanded.push({ counts: next, accumulated: nextCost, path: state.path + 1, estimate: estimate });
        }
      }
      expanded.sort(function (a, b) { return a.estimate - b.estimate; });
      beam = expanded.slice(0, width);
    }
    return { score: Math.round(best * 1000) / 1000, nodes: nodes, depth: depthLimit };
  }

  function rankCandidates(input, options) {
    var cfg = options || {};
    var hand = E.normalizeCounts(input && input.handCounts);
    var candidates = input && Array.isArray(input.candidates) ? input.candidates : [];
    var catalog = input && Array.isArray(input.catalog) ? input.catalog : candidates;
    var scores = new Array(candidates.length).fill(0);
    var maxFirst = Math.max(1, Math.min(16, Math.floor(Number(cfg.firstMoves) || 10)));
    var nodeBudget = Math.max(1, Math.min(1200, Math.floor(Number(cfg.nodes) || 160)));
    var width = Math.max(2, Math.min(24, Math.floor(Number(cfg.width) || 10)));
    var depth = Math.max(0, Math.min(4, Math.floor(Number(cfg.depth) || 2)));
    var searchWeight = Number.isFinite(Number(cfg.weight)) ? Math.max(0, Math.min(1.5, Number(cfg.weight))) : 0.44;
    var base = candidates.map(function (candidate, index) {
      var quick = E.scoreCandidate(hand, candidate, input && input.context).score;
      return { index: index, candidate: candidate, quick: quick };
    }).filter(function (x) { return Number.isFinite(x.quick); }).sort(function (a, b) { return a.quick - b.quick; });
    var budgetState = { nodes: 0 };
    var bestByIndex = Object.create(null);
    var searched = [];
    for (var i = 0; i < base.length && i < maxFirst && budgetState.nodes < nodeBudget; i++) {
      var item = base[i];
      var remaining = E.subtractCounts(hand, item.candidate.counts);
      if (!remaining || E.total(remaining) === 0) { scores[item.index] = -10000; continue; }
      var result = lookahead(remaining, catalog, { depth: depth, width: width, nodes: nodeBudget - budgetState.nodes }, budgetState);
      budgetState.nodes += result.nodes;
      var searchScore = result.score * searchWeight;
      bestByIndex[item.index] = searchScore;
      searched.push({ index: item.index, score: searchScore });
    }
    var minSearch = searched.length ? Math.min.apply(Math, searched.map(function (x) { return x.score; })) : 0;
    var maxSearch = searched.length ? Math.max.apply(Math, searched.map(function (x) { return x.score; })) : 0;
    var unsearchedPenalty = searched.length ? Math.max(0.25, (maxSearch - minSearch) + 0.25) : 0;
    for (var si = 0; si < scores.length; si++) {
      scores[si] = bestByIndex[si] !== undefined
        ? Math.round((bestByIndex[si] - minSearch) * 1000) / 1000
        : unsearchedPenalty;
    }
    return {
      scores: scores,
      nodes: budgetState.nodes,
      nodeBudget: nodeBudget,
      width: width,
      depth: depth,
      weight: searchWeight,
      ranked: base.slice(0, maxFirst).map(function (x) {
        return { index: x.index, quick: x.quick, search: scores[x.index] || 0, total: x.quick + (scores[x.index] || 0) };
      })
    };
  }

  return { rankCandidates: rankCandidates, lookahead: lookahead };
});
