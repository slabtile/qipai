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
