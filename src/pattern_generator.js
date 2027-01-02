/* Candidate collector based on wxapkg 485 native helpers.
 * JG.Nuh is the same native enumeration path used inside Otc.mIc; legality is
 * still checked by cocosIsNativeLegal before a candidate can be selected. */
var DDZAIPatternGenerator = (function (root, factory) {
  var api = factory();
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  if (root) root.DDZAIPatternGenerator = api;
  return api;
})(typeof globalThis !== 'undefined' ? globalThis : (typeof this !== 'undefined' ? this : null), function () {
  'use strict';

  function safeNumbers(set) {
    var out = [];
    try {
      if (!set || typeof set.Size !== 'function' || typeof set.la !== 'function') return out;
      var size = Number(set.Size());
      if (!Number.isInteger(size) || size < 1 || size > 40) return out;
      for (var i = 0; i < size; i++) {
        var card = set.la(i);
        if (!card || typeof card.Number !== 'function') return [];
        var n = Number(card.Number());
        if (!Number.isFinite(n) || n <= 0) return [];
        out.push(n);
      }
    } catch (_) { return []; }
    return out;
  }

  function copyNative(g, set) {
    try {
      if (!g || typeof g.Wo !== 'function' || !set) return null;
      var copy = new g.Wo(set);
      if (!copy || typeof copy.Size !== 'function' || Number(copy.Size()) !== Number(set.Size())) return null;
      return copy;
    } catch (_) { return null; }
  }

  function readCollection(collection) {
    var out = [];
    try {
      if (Array.isArray(collection)) return collection.slice();
      if (!collection) return out;
      if (typeof collection.size === 'function' && typeof collection.la === 'function') {
        var count = Math.max(0, Math.min(2048, Number(collection.size()) || 0));
        for (var i = 0; i < count; i++) out.push(collection.la(i));
        return out;
      }
      if (typeof collection.toArray === 'function') return collection.toArray();
    } catch (_) {}
    return out;
  }

  function collect(g, proxy, hand, isLead, lastGive, original, maxCandidates) {
    var started = Date.now();
    var limit = Math.max(32, Math.min(1024, Math.floor(Number(maxCandidates) || 512)));
    var candidates = [];
    var signatures = Object.create(null);
    var metrics = {
      sourceCounts: Object.create(null),
      uniqueBySource: Object.create(null),
      duplicateCount: 0,
      truncatedCount: 0,
      errors: [],
      nuhPrefixCount: -1,
      elapsedMs: 0
    };

    function add(source, values) {
      values = Array.isArray(values) ? values : readCollection(values);
      metrics.sourceCounts[source] = values.length;
      metrics.uniqueBySource[source] = 0;
      for (var i = 0; i < values.length; i++) {
        var nativeSet = values[i];
        var numbers = safeNumbers(nativeSet);
        if (!numbers.length) continue;
        var copy = copyNative(g, nativeSet);
        if (!copy) {
          metrics.errors.push(source + ':copy_failed');
          continue;
        }
        numbers.sort(function (a, b) { return a - b; });
        var signature = numbers.join(',');
        var existing = signatures[signature];
        if (existing) {
          if (existing.sources.indexOf(source) < 0) existing.sources.push(source);
          metrics.duplicateCount++;
          continue;
        }
        if (candidates.length >= limit) {
          metrics.truncatedCount++;
          continue;
        }
        var entry = { set: copy, source: source, sources: [source], signature: signature };
        signatures[signature] = entry;
        candidates.push(entry);
        metrics.uniqueBySource[source]++;
      }
    }

    if (!g || typeof g.Wo !== 'function' || !hand) {
      metrics.errors.push('native_engine_unavailable');
      metrics.elapsedMs = Date.now() - started;
      return { candidates: candidates, metrics: metrics };
    }

    // Preserve the exact mIc result as the highest-priority fallback candidate.
    if (original && typeof original.Size === 'function' && Number(original.Size()) > 0) {
      add('native_mIc', [original]);
    }

    // The recovered Otc.mIc calls new JG().Nuh(lastGive, hand, Vx) when it needs
    // a broader search. Reuse that native enumerator instead of guessing card IDs
    // or reimplementing game-specific plane/wings/bomb comparison rules.
    try {
      if (typeof g.JG === 'function' && typeof g.Vx === 'function') {
        var target = isLead ? new g.Wo() : (lastGive ? new g.Wo(lastGive) : new g.Wo());
        var sourceHand = new g.Wo(hand);
        var buffer = new g.Vx(false, g.Wo);
        var generator = new g.JG();
        metrics.nuhPrefixCount = Number(generator.Nuh(target, sourceHand, buffer));
        add('native_JG_Nuh', readCollection(buffer));
        try { if (typeof buffer.dispose === 'function') buffer.dispose(); } catch (_) {}
        try { if (typeof generator.dispose === 'function') generator.dispose(); } catch (_) {}
      } else {
        metrics.errors.push('native_JG_Nuh_unavailable');
      }
    } catch (e) {
      metrics.errors.push('native_JG_Nuh:' + String(e).slice(0, 120));
    }

    var handCopy = null;
    try { handCopy = new g.Wo(hand); } catch (_) {}
    if (isLead) {
      try {
        if (typeof g.MH === 'function') {
          var leadHints = [];
          g.MH({ bxa: handCopy || hand, wG: hand, nYb: false }, leadHints);
          add('native_MH_lead', leadHints);
        }
      } catch (e) { metrics.errors.push('native_MH_lead:' + String(e).slice(0, 120)); }
      try {
        if (typeof g.MH === 'function') {
          var expandedLead = [];
          g.MH({ bxa: new g.Wo(hand), wG: hand, nYb: true }, expandedLead);
          add('native_MH_lead_full', expandedLead);
        }
      } catch (e) { metrics.errors.push('native_MH_lead_full:' + String(e).slice(0, 120)); }
    } else {
      try {
        if (typeof g.Ltc === 'function' && lastGive) {
          var responses = [];
          var context = g.S && g.S.Xb;
          var spa = context && typeof context.spa === 'function' ? !!context.spa() : false;
          var beneath = proxy && proxy.ns && typeof proxy.ns.Size === 'function' ? proxy.ns : new g.Wo();
          g.Ltc({ mSa: handCopy || new g.Wo(hand), sae: lastGive, spa: spa, bcc: beneath }, responses);
          add('native_Ltc', responses);
        }
      } catch (e) { metrics.errors.push('native_Ltc:' + String(e).slice(0, 120)); }
      try {
        if (typeof g.MH === 'function' && lastGive) {
          // wxapkg 485 Otc.ldb(a,b,e) passes the current target as bxa and
          // the local hand as wG. Passing the whole hand as bxa can omit legal
          // same-shape follow responses (including higher pairs).
          var expandedFollowTarget = [];
          g.MH({ bxa: new g.Wo(lastGive), wG: hand, nYb: true }, expandedFollowTarget);
          add('native_MH_follow_target', expandedFollowTarget);
        }
      } catch (e) { metrics.errors.push('native_MH_follow_target:' + String(e).slice(0, 120)); }
    }

    metrics.elapsedMs = Date.now() - started;
    return { candidates: candidates, metrics: metrics };
  }

  return { collect: collect, safeNumbers: safeNumbers };
});
