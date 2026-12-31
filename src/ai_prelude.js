(function(){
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
  onePointThreshold: 18.5,
  twoPointThreshold: 20.8,
  threePointThreshold: 23.2,
  logDecisions: true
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
  result.reason = 'below_bid_threshold';

  let desired = 3;
  if (score >= Number(cfg.onePointThreshold)) desired = 4;
  if (score >= Number(cfg.twoPointThreshold)) desired = 5;
  if (score >= Number(cfg.threePointThreshold)) desired = 6;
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

/* Appended after bid_evaluator.js inside the AI prelude IIFE. */
(function installDDZAIEnhance() {
  var G = (typeof GameGlobal !== 'undefined' && GameGlobal)
    ? GameGlobal : ((typeof global !== 'undefined') ? global : this);
  if (G.__ddz_ai_enhance && G.__ddz_ai_enhance.installed) return;

  var state = G.__ddz_ai_enhance || { installed: false, hooked: false, factoryWrapped: false, error: null };
  G.__ddz_ai_enhance = state;
  var config = Object.assign({}, DEFAULT_CONFIG);
  var fs = null;
  var basePath = null;
  var configPath = null;
  var logPath = null;
  var runtimeRef = null;

  function getWx() {
    try { return (typeof wx !== 'undefined' && wx) ? wx : G.wx; } catch (_) { return null; }
  }
  function initStorage() {
    try {
      var w = getWx();
      if (!w || !w.env || !w.env.USER_DATA_PATH || !w.getFileSystemManager) return;
      basePath = w.env.USER_DATA_PATH;
      fs = w.getFileSystemManager();
      configPath = basePath + '/DDZ_AI_Enhance_Config.json';
      logPath = basePath + '/DDZ_AI_Enhance_Log.json';
      try {
        var loaded = JSON.parse(fs.readFileSync(configPath, 'utf8'));
        if (loaded && typeof loaded === 'object') config = Object.assign({}, config, loaded);
      } catch (_) {
        try { fs.writeFileSync(configPath, JSON.stringify(config, null, 2), 'utf8'); } catch (_) {}
      }
    } catch (e) { state.storageError = String(e); }
  }
  function appendLog(record) {
    if (!fs || !logPath || !config.logDecisions) return;
    try {
      var old = null;
      try { old = JSON.parse(fs.readFileSync(logPath, 'utf8')); } catch (_) {}
      var records = old && Array.isArray(old.records) ? old.records : [];
      records.push(record);
      if (records.length > 200) records = records.slice(records.length - 200);
      fs.writeFileSync(logPath, JSON.stringify({ schema: 'ddz.ai_enhance_log.v1', records: records }, null, 2), 'utf8');
    } catch (_) {}
  }
  function moduleOf(rt, id) {
    try { return rt(Number(id)); } catch (_) { return null; }
  }
  function getRuntime() {
    try {
      if (G.__stage222_p3 && G.__stage222_p3.rt && G.__stage222_p3.rt.m) return G.__stage222_p3.rt;
    } catch (_) {}
    var req = null;
    try { if (typeof require === 'function') req = require; } catch (_) {}
    if (!req) { try { if (G && typeof G.require === 'function') req = G.require; } catch (_) {} }
    if (!req) return null;
    try {
      var rt = req('src/Unity/runtime.js');
      if (rt && rt.m) return rt;
    } catch (_) {}
    try {
      var rt2 = req('../runtime.js');
      if (rt2 && rt2.m) return rt2;
    } catch (_) {}
    return null;
  }
  function makeLevels(base) {
    var normal = [];
    var first = Number(base.CARD_LEVEL_3);
    var last = Number(base.CARD_LEVEL_2);
    if (!Number.isFinite(first) || !Number.isFinite(last) || last < first || last - first > 20) {
      throw new Error('invalid normal card level range');
    }
    for (var level = first; level <= last; level++) normal.push(level);
    return {
      normal: normal,
      smallJoker: Number(base.CARD_LEVEL_SMALLJOKER),
      bigJoker: Number(base.CARD_LEVEL_BIGJOKER),
      two: Number(base.CARD_LEVEL_2),
      ace: Number(base.CARD_LEVEL_A),
      king: Number(base.CARD_LEVEL_K),
      queen: Number(base.CARD_LEVEL_Q)
    };
  }
  function evaluateCurrentHand(rt) {
    var record = { at: new Date().toISOString(), order: 3, reason: 'context_unavailable' };
    try {
      if (!config.enabled) { record.reason = 'disabled'; return record; }
      var playerModule = moduleOf(rt, 27744);
      var cardModule = moduleOf(rt, 79572);
      var baseModule = moduleOf(rt, 12432);
      var algorithmModule = moduleOf(rt, 26701);
      var roundModule = moduleOf(rt, 65512);
      var trustModule = moduleOf(rt, 44288);
      var modeModule = moduleOf(rt, 74918);
      var sceneModule = moduleOf(rt, 10236);
      if (!playerModule || !cardModule || !baseModule || !algorithmModule || !roundModule || !trustModule || !modeModule || !sceneModule) {
        record.reason = 'required_module_missing'; return record;
      }
      var playMode = Number(modeModule.F.GetPlayModeBySceneID(sceneModule.n.SceneID));
      var playingMethod = Number(algorithmModule.CCardTypeFactory.GetInstancePtr().GetPlayingMethod());
      record.playMode = playMode;
      record.playingMethod = playingMethod;
      if (!modeModule.F.Is4PMode(playMode) || playingMethod !== Number(config.targetPlayingMethod)) {
        record.reason = 'not_four_player_mode'; return record;
      }
      var player = playerModule.E.getInstance().GetPlayerDataByViewChair(0);
      var trust = Number(player && player.Trust);
      var clientTrust = Number(trustModule.F.ClientTrust);
      record.trust = trust;
      if (!Number.isFinite(trust) || !Number.isFinite(clientTrust) || (trust & clientTrust) !== clientTrust) {
        record.reason = 'not_client_trust'; return record;
      }
      var hand = cardModule.O.getInstance().GetHandCards(0);
      var handSize = Number(hand.Size());
      record.handSize = handSize;
      var base = baseModule;
      var levelCount = Number(base.LEVEL_NUMBER);
      if (!Number.isFinite(levelCount) || levelCount < 16 || levelCount > 64) {
        record.reason = 'invalid_level_count'; return record;
      }
      var counts = new Array(levelCount).fill(0);
      hand.GetLevelTuple(counts);
      var countSum = 0;
      for (var ci = 0; ci < counts.length; ci++) countSum += Number(counts[ci]) || 0;
      if (countSum !== handSize) { record.reason = 'level_tuple_mismatch'; return record; }
      var levels = makeLevels(base);
      if (levels.normal.length !== 13 || !Number.isFinite(levels.smallJoker) || !Number.isFinite(levels.bigJoker)) {
        record.reason = 'invalid_rank_constants'; return record;
      }
      var currentMaxOrder = Number(roundModule.k.getInstance().GetPlayerMaxOrderScore());
      var decision = evaluateFourPlayerBid({
        counts: counts,
        levels: levels,
        handSize: handSize,
        currentMaxOrder: currentMaxOrder,
        playingMethod: playingMethod
      }, config);
      record.order = decision.order;
      record.score = decision.score;
      record.desiredOrder = decision.desiredOrder;
      record.currentMaxOrder = decision.currentMaxOrder;
      record.bombCount = decision.bombCount;
      record.longBombCount = decision.longBombCount;
      record.fourJokerBomb = decision.fourJokerBomb;
      record.reason = decision.reason;
      return record;
    } catch (e) {
      record.reason = 'evaluation_error';
      record.error = String(e).slice(0, 180);
      return record;
    }
  }
  function hookReqOrderClass(cls, rt) {
    try {
      if (typeof cls !== 'function' || !cls.prototype) return false;
      var proto = cls.prototype;
      var original = proto.ReqOrder;
      if (typeof original !== 'function' || original.__ddz_ai_enhance_wrapped) return false;
      var wrapped = function(order) {
        var args = Array.prototype.slice.call(arguments);
        var requested = Number(args[0]);
        if (requested === 3) {
          var decision = evaluateCurrentHand(rt);
          appendLog(decision);
          if (decision.order > 3) args[0] = decision.order;
        }
        return original.apply(this, args);
      };
      try { wrapped.__ddz_ai_enhance_wrapped = true; } catch (_) {}
      try { proto.ReqOrder = wrapped; }
      catch (e) {
        try { Object.defineProperty(proto, 'ReqOrder', { value: wrapped, writable: true, configurable: true }); }
        catch (_) { return false; }
      }
      state.hooked = true;
      state.hookClass = String(cls.name || '');
      appendLog({ at: new Date().toISOString(), reason: 'hook_installed', hookClass: state.hookClass, moduleId: 58597 });
      return true;
    } catch (_) { return false; }
  }
  function installFactory(rt) {
    try {
      if (!rt || !rt.m) return false;
      var originalFactory = rt.m[58597];
      if (typeof originalFactory !== 'function') return false;
      if (originalFactory.__ddz_ai_enhance_factory_wrapped) {
        state.factoryWrapped = true;
        return true;
      }
      var wrappedFactory = function(module, exports, req) {
        var ret = originalFactory.apply(this, arguments);
        try { if (exports && exports.w) hookReqOrderClass(exports.w, rt); } catch (_) {}
        return ret;
      };
      try { wrappedFactory.__ddz_ai_enhance_factory_wrapped = true; } catch (_) {}
      rt.m[58597] = wrappedFactory;
      state.factoryWrapped = true;
      // If the service module was already evaluated, attach to its cached export.
      try {
        if (typeof rt === 'function') {
          var exp = rt(58597);
          if (exp && exp.w) hookReqOrderClass(exp.w, rt);
        }
      } catch (_) {}
      return true;
    } catch (_) { return false; }
  }
  function installRuntime(rt) {
    if (!rt || !rt.m) return false;
    runtimeRef = rt;
    state.runtimeFound = true;
    installFactory(rt);
    try {
      if (typeof rt.C === 'function' && !rt.C.__ddz_ai_enhance_wrapped) {
        var originalC = rt.C;
        var wrappedC = function() {
          var ret = originalC.apply(this, arguments);
          try { installFactory(rt); } catch (_) {}
          return ret;
        };
        wrappedC.__ddz_ai_enhance_wrapped = true;
        rt.C = wrappedC;
      }
    } catch (_) {}
    return state.hooked || state.factoryWrapped;
  }
  function pollRuntime(remaining) {
    if (state.hooked || remaining <= 0) return;
    try {
      var rt = getRuntime();
      if (rt) installRuntime(rt);
      if (!state.hooked) setTimeout(function() { pollRuntime(remaining - 1); }, 100);
    } catch (e) {
      state.error = String(e).slice(0, 180);
      setTimeout(function() { pollRuntime(remaining - 1); }, 100);
    }
  }

  initStorage();
  state.installed = true;
  state.config = config;
  pollRuntime(300);
})();

})();
