/* Appended after bid_evaluator.js inside the AI prelude IIFE. */
(function installDDZAIEnhance() {
  var G = (typeof GameGlobal !== 'undefined' && GameGlobal)
    ? GameGlobal : ((typeof global !== 'undefined' && global) ? global : null);
  if (!G) {
    try { G = (typeof globalThis !== 'undefined') ? globalThis : null; } catch (_) { G = null; }
  }
  if (!G) return;

  function errText(e) {
    try { return String(e).slice(0, 180); } catch (_) { return 'unknown_error'; }
  }
  function safeStringify(v) {
    try { return JSON.stringify(v); } catch (_) { return ''; }
  }
  function safeConsole(msg) {
    try {
      if (typeof console !== 'undefined' && console && typeof console.log === 'function') {
        console.log('[DDZAI][JS] ' + msg);
      }
    } catch (_) {}
  }

  var existing = null;
  try { existing = G.__ddz_ai_enhance || null; } catch (_) {}
  if (existing && existing.version === 'v3' && existing.preludeStarted) {
    safeConsole('prelude_already_started');
    return;
  }

  var state = (existing && typeof existing === 'object') ? existing : {};
  state.version = 'v3';
  state.preludeStarted = true;
  state.storageReady = false;
  state.storageError = null;
  state.configCorrupt = false;
  state.runtimeFound = false;
  state.factoryWrapped = false;
  state.serviceClassFound = false;
  state.hooked = false;
  state.lastStage = 'prelude_started';
  state.lastError = null;
  state.installed = true;
  if (!Array.isArray(state.stageHistory)) state.stageHistory = [];
  try { G.__ddz_ai_enhance = state; } catch (_) {}

  var config = Object.assign({}, DEFAULT_CONFIG);
  var fs = null;
  var basePath = null;
  var configPath = null;
  var logPath = null;
  var statusPath = null;
  var runtimeRef = null;
  var pendingRecords = [];
  var logRecordsCache = null;
  var logFlushTicker = null;
  var statusFlushTicker = null;
  var logDirty = false;
  var storageAttempts = 0;
  // The first V8 batch can precede game wx/FS initialization; retry at low frequency.
  var STORAGE_MAX_ATTEMPTS = 360;
  var RUNTIME_POLL_MAX = 300;
  var MODULE_POLL_MAX = 300;
  var MODULE_ID = 58597;
  var selfWrappedClasses = [];

  // wxapkg 485 Cocos probe: the in-game 4p DDZ + trust logic moved to the
  // Cocos namespace (GameGlobal.txHappy). The probe records order/trust
  // sends; the order hook raises a trusted pass (order(false)) to a scored bid.
  var COCOS_LEVELS = {
    normal: [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13],
    smallJoker: 14,
    bigJoker: 15,
    two: 13,
    ace: 12,
    king: 11,
    queen: 10
  };
  var cocos = {
    gFound: false,
    wphWrapped: false,
    ihgWrapped: false,
    ctWrapped: false,
    jaWrapped: false,
    orderWrapped: false,
    orderWrapCount: 0,
    wphCalls: [],
    ihgCalls: [],
    ctCalls: [],
    orderDecisions: [],
    playHooked: false,
    mIcWrapped: false,
    wWrapped: false,
    playDecisions: [],
    playLastError: null,
    turnListenerInstalled: false,
    turnListenerBus: null,
    turnListener: null,
    diag: { wCalls: 0, wContextSet: 0, wSkip: 0, mIcCalls: 0, mIcCtx: 0, mIcNoCtx: 0, mIcMismatch: 0, mIcBadOut: 0, wLast: null,
            turnEvents: 0, currentTurnChair: -1, currentTurnAt: 0, currentTurnSeq: 0,
            turnGuardAccepted: 0, turnGuardRejected: 0, turnGuardNonLocal: 0, turnGuardUnknown: 0,
            turnGuardStale: 0, turnGuardDuplicate: 0, lastTurnGuard: null,
            brCalls: 0, fJCalls: 0, rSaCalls: 0, rbeCalls: 0, brLast: null, env: null, envJson: null },
    lastState: null,
    lastError: null,
    dirty: 0
  };
  state.cocos = cocos;
  var cocosGRef = null;
  var cocosTicker = null;
  var cocosRounds = 0;
  var cocosPlayContext = null;
  var lastAcceptedTurnSeq = 0;
  var COCOS_MAX_ROUNDS = 7200;

  // Engine card Number() -> CNewCard level (1..13 ranks, 14 small, 15 big).
  function cocosNumberToLevel(n) {
    switch (n) {
      case 3: return 1;
      case 4: return 2;
      case 5: return 3;
      case 6: return 4;
      case 7: return 5;
      case 8: return 6;
      case 9: return 7;
      case 10: return 8;
      case 11: return 9;
      case 12: return 10;
      case 13: return 11;
      case 1: return 12;
      case 2: return 13;
      case 14: return 14;
      case 15: return 15;
      default: return 0;
    }
  }

  function cocosG() {
    // First-batch injection may execute in a worker with a different global root.
    var roots = [];
    try { if (typeof GameGlobal !== 'undefined' && GameGlobal) roots.push(GameGlobal); } catch (_) {}
    try { if (G) roots.push(G); } catch (_) {}
    try { if (typeof global !== 'undefined' && global) roots.push(global); } catch (_) {}
    try { if (typeof window !== 'undefined' && window) roots.push(window); } catch (_) {}
    try { if (G && G.window) roots.push(G.window); } catch (_) {}
    try { if (G && G.GameGlobal) roots.push(G.GameGlobal); } catch (_) {}
    for (var i = 0; i < roots.length; i++) {
      try { if (roots[i] && roots[i].txHappy && roots[i].txHappy.S) return roots[i].txHappy; } catch (_) {}
    }
    return null;
  }

  function cocosSnapshot(g, note) {
    var snap = { at: new Date().toISOString(), note: note || '' };
    try {
      var jb = g.S.Jb;
      if (jb) {
        try { if (typeof jb.Uh === 'function') snap.trustType = jb.Uh().dD; } catch (_) {}
        try { if (typeof jb.YQh === 'function') snap.maxOrder = jb.YQh(); } catch (_) {}
      }
      var ja = (g.S.qa && typeof g.S.qa.Ja === 'function') ? g.S.qa.Ja() : null;
      if (ja && typeof ja.Ui === 'function') {
        try { snap.playingMethod = ja.Ui(); } catch (_) {}
      }
      var xb = g.S.Xb;
      if (xb && typeof xb.zx === 'function') {
        try {
          var z0 = xb.zx(0);
          if (z0) {
            snap.gi = z0.Gi;
            snap.cJ = z0.cJ;
            snap.jk = (z0.jk === undefined ? 'undef' : z0.jk);
          }
        } catch (_) {}
      }
      var hand = null;
      try { if (xb && typeof xb.xg === 'function') hand = xb.xg(0); } catch (_) {}
      if (!hand || typeof hand.Size !== 'function') {
        try { if (g.OH && g.OH.instance && typeof g.OH.instance.xg === 'function') hand = g.OH.instance.xg(0); } catch (_) {}
      }
      if (!hand || typeof hand.Size !== 'function') {
        try {
          if (ja && typeof ja.Ch === 'function' && typeof ja.ud === 'function') hand = ja.Ch().xg(0);
        } catch (_) {}
      }
      if (hand && typeof hand.Size === 'function') {
        var sz = 0;
        try { sz = Number(hand.Size()); } catch (_) {}
        snap.handSize = sz;
        var cards = [];
        for (var i = 0; i < sz && i < 30; i++) {
          try {
            var c = (typeof hand.la === 'function') ? hand.la(i) : (hand.Of ? hand.Of[i] : null);
            if (c && typeof c.Number === 'function') cards.push(Number(c.Number()));
          } catch (_) {}
        }
        snap.cards = cards;
      }
    } catch (e) { snap.error = errText(e); }
    return snap;
  }

  function cocosInstallTurnListener(g) {
    try {
      var bus = g && g.M;
      if (!bus || typeof bus.on !== 'function') {
        cocos.diag.turnListenerUnavailable = (cocos.diag.turnListenerUnavailable || 0) + 1;
        return false;
      }
      if (cocos.turnListenerInstalled && cocos.turnListenerBus === bus) return true;
      var listener = function(chair) {
        var now = Date.now();
        var seat = Number(chair);
        cocos.diag.turnEvents++;
        cocos.diag.currentTurnChair = Number.isInteger(seat) && seat >= 0 && seat < 4 ? seat : -1;
        cocos.diag.currentTurnAt = now;
        cocos.diag.currentTurnSeq = (Number(cocos.diag.currentTurnSeq) || 0) + 1;
        cocos.diag.lastTurnEvent = { chair: cocos.diag.currentTurnChair, at: now, seq: cocos.diag.currentTurnSeq };
        cocos.dirty++;
        scheduleStatusWrite();
      };
      var turnEventId = Math.max(1, Math.floor(Number(config.turnEventId) || 2633));
      bus.on(turnEventId, listener, cocos);
      cocos.diag.turnEventId = turnEventId;
      cocos.turnListenerBus = bus;
      cocos.turnListener = listener;
      cocos.turnListenerInstalled = true;
      cocos.diag.turnListenerInstalled = true;
      cocos.dirty++;
      return true;
    } catch (e) {
      cocos.diag.turnListenerError = errText(e);
      return false;
    }
  }

  function cocosTurnGate() {
    var now = Date.now();
    var chair = Number(cocos.diag.currentTurnChair);
    var at = Number(cocos.diag.currentTurnAt) || 0;
    var seq = Number(cocos.diag.currentTurnSeq) || 0;
    var age = at ? now - at : -1;
    var reason = 'accepted';
    if (!cocos.turnListenerInstalled || !Number.isInteger(chair) || chair < 0 || chair > 3 || seq <= 0) reason = 'turn_unknown';
    else if (chair !== 0) reason = 'not_local_turn';
    else if (age < 0 || age > Math.max(500, Math.min(10000, Number(config.maxTurnEventAgeMs) || 1500))) reason = 'turn_stale';
    else if (lastAcceptedTurnSeq === seq) reason = 'duplicate_turn';
    return { ok: reason === 'accepted', reason: reason, chair: Number.isInteger(chair) ? chair : -1,
      seq: seq, at: at, ageMs: age };
  }

  function cocosTurnStillCurrent(seq) {
    var seqNow = Number(seq) || 0;
    var chair = Number(cocos.diag.currentTurnChair);
    var age = Date.now() - (Number(cocos.diag.currentTurnAt) || 0);
    var maxAge = Math.max(500, Math.min(10000, Number(config.maxTurnEventAgeMs) || 1500));
    return seqNow > 0 && seqNow === Number(cocos.diag.currentTurnSeq) && chair === 0 && age >= 0 && age <= maxAge;
  }

  function cocosRecordTurnRejection(g, gate) {
    var diag = cocos.diag;
    diag.turnGuardRejected++;
    if (gate.reason === 'not_local_turn') diag.turnGuardNonLocal++;
    else if (gate.reason === 'turn_unknown') diag.turnGuardUnknown++;
    else if (gate.reason === 'turn_stale') diag.turnGuardStale++;
    else if (gate.reason === 'duplicate_turn') diag.turnGuardDuplicate++;
    diag.lastTurnGuard = { accepted: false, reason: gate.reason, chair: gate.chair, seq: gate.seq, ageMs: gate.ageMs };
    appendLog({ at: new Date().toISOString(), phase: 'cocos_turn_guard', action: 'suppress', changed: false,
      reason: gate.reason, trust: cocosReadTrustType(g), playingMethod: cocosReadPlayingMethod(g),
      players: 4, turnChair: gate.chair, turnSeq: gate.seq, turnAgeMs: gate.ageMs,
      originalTrustGiveCalled: false, nativeMIcCalled: false, nativeFJCalled: false });
    cocos.dirty++;
    scheduleStatusWrite();
    safeConsole('cocos_turn_guard_suppressed reason=' + gate.reason + ' chair=' + gate.chair + ' seq=' + gate.seq);
  }

  function cocosWrap(g) {
    try {
      cocosInstallTurnListener(g);
      var fh = g.S && g.S.Fh;
      if (fh && typeof fh.WPh === 'function' && !fh.WPh.__ddz_wrapped) {
        var origWph = fh.WPh;
        var wph = function(a) {
          try {
            var snap = cocosSnapshot(g, 'WPh');
            snap.arg = (typeof a === 'boolean') ? ('bool:' + a) : (typeof a + ':' + String(a));
            if (cocos.wphCalls.length < 40) cocos.wphCalls.push(snap);
            cocos.lastState = snap;
            cocos.dirty++;
          } catch (_) {}
          return origWph.apply(this, arguments);
        };
        try { wph.__ddz_wrapped = true; } catch (_) {}
        try {
          fh.WPh = wph;
          cocos.wphWrapped = true;
          cocos.dirty++;
          setStage('cocos_wph_wrapped', {});
        } catch (_) {}
      }
      if (fh && typeof fh.Ihg === 'function' && !fh.Ihg.__ddz_wrapped) {
        var origIhg = fh.Ihg;
        var ihg = function(a) {
          try {
            if (cocos.ihgCalls.length < 20) {
              cocos.ihgCalls.push({ at: new Date().toISOString(), arg: String(a) });
            }
            cocos.dirty++;
          } catch (_) {}
          return origIhg.apply(this, arguments);
        };
        try { ihg.__ddz_wrapped = true; } catch (_) {}
        try { fh.Ihg = ihg; cocos.ihgWrapped = true; cocos.dirty++; } catch (_) {}
      }
      var jb = g.S && g.S.Jb;
      if (jb && typeof jb.CT === 'function' && !jb.CT.__ddz_wrapped) {
        var origCt = jb.CT;
        var ct = function(a, b) {
          try {
            if (cocos.ctCalls.length < 30) {
              cocos.ctCalls.push({ at: new Date().toISOString(), chair: Number(a), trust: Number(b) });
            }
            cocos.dirty++;
          } catch (_) {}
          return origCt.apply(this, arguments);
        };
        try { ct.__ddz_wrapped = true; } catch (_) {}
        try { jb.CT = ct; cocos.ctWrapped = true; cocos.dirty++; } catch (_) {}
      }
      if (fh && typeof fh.HKj === 'function' && !fh.HKj.__ddz_wrapped) {
        var origHkj = fh.HKj;
        var hkj = function(a) {
          try {
            cocos.diag.hkjCalls = (cocos.diag.hkjCalls || 0) + 1;
            if (!cocos.diag.hkjStack) {
              var st = '';
              try { st = String((new Error()).stack || '').slice(0, 700); } catch (_) {}
              cocos.diag.hkjStack = st;
              var argInfo = '';
              try {
                argInfo = (a && typeof a === 'object')
                  ? JSON.stringify({ type: a.type, $Tc: a.$Tc, xi: a.xi }).slice(0, 120)
                  : String(a);
              } catch (_) {}
              cocos.diag.hkjFirst = { arg: argInfo };
            }
            cocos.dirty++;
          } catch (_) {}
          return origHkj.apply(this, arguments);
        };
        try { hkj.__ddz_wrapped = true; } catch (_) {}
        try { fh.HKj = hkj; cocos.dirty++; } catch (_) {}
      }
      cocosPatchWkc(g);
      cocosWrapLogic(g);
    } catch (e) { cocos.lastError = errText(e); }
  }

  function cocosReadPlayMode(g) {
    try { return Number(g.Ff.getInstance().pd(g.tu)); } catch (_) { return -1; }
  }

  // wxapkg 485: server flag setEnableClientTrustAI lands in g.S.Gaa.Wkc=1. T2c.yn
  // then does `Wkc || lG() || v_c() ? q.stop() : w_()`: the timer stops, the client
  // trust give never runs and plays are executed server-side (no clientside HKj).
  // For four-player DDZ (pd 13/105) make Wkc read as 0 so T2c takes w_() again
  // and the wrapped client trust chain (w_ -> mIc -> cocosDecidePlay -> fJ) works.
  function cocosPatchWkc(g) {
    try {
      if (config.forceClientTrustGive === false) return;
      var gaa = g.S && g.S.Gaa;
      if (!gaa || gaa.__ddz_wkc_patched) return;
      var realValue = gaa.Wkc;
      Object.defineProperty(gaa, 'Wkc', {
        configurable: true,
        enumerable: true,
        get: function() {
          try {
            var pd = cocosReadPlayMode(g);
            if (pd === 13 || pd === 105) {
              cocos.diag.wkcForceHits = (cocos.diag.wkcForceHits || 0) + 1;
              if (cocos.diag.wkcForceHits === 1 || cocos.diag.wkcForceHits % 100 === 0) cocos.dirty++;
              return 0;
            }
          } catch (_) {}
          return realValue;
        },
        set: function(v) {
          realValue = v;
          try { cocos.diag.wkcWrites = (cocos.diag.wkcWrites || 0) + 1; } catch (_) {}
        }
      });
      gaa.__ddz_wkc_patched = true;
      cocos.diag.wkcPatched = true;
      cocos.diag.wkcReal = realValue;
      cocos.dirty++;
    } catch (e) {
      cocos.diag.wkcPatchError = errText(e);
    }
  }

  function cocosReadTrustType(g) {
    try { return Number(g.S.Jb.Uh().dD); } catch (_) { return -1; }
  }

  function cocosReadPlayingMethod(g) {
    try { return Number(g.pG().Jh); } catch (_) { return -1; }
  }

  function cocosDecide(g) {
    var record = { at: new Date().toISOString(), phase: 'cocos_order', order: 3, reason: 'context_unavailable' };
    try {
      if (!config.enabled) { record.reason = 'disabled'; return record; }
      var trustType = cocosReadTrustType(g);
      record.trust = trustType;
      if (trustType !== 1 && trustType !== 9) { record.reason = 'not_client_trust'; return record; }
      var jh = cocosReadPlayingMethod(g);
      record.playingMethod = jh;
      if (jh !== Number(config.targetPlayingMethod)) { record.reason = 'wrong_playing_method'; return record; }
      var players = -1;
      try { players = Number(g.S.Xb.te()); } catch (_) {}
      record.players = players;
      if (players !== 4) { record.reason = 'not_four_player_mode'; return record; }
      var hand = null;
      try { if (g.S.Xb && typeof g.S.Xb.xg === 'function') hand = g.S.Xb.xg(0); } catch (_) {}
      if (!hand || typeof hand.Size !== 'function') {
        try { if (g.OH && g.OH.instance && typeof g.OH.instance.xg === 'function') hand = g.OH.instance.xg(0); } catch (_) {}
      }
      if (!hand || typeof hand.Size !== 'function') {
        try {
          var jaLogic = (g.S.qa && typeof g.S.qa.Ja === 'function') ? g.S.qa.Ja() : null;
          if (jaLogic && typeof jaLogic.Ch === 'function' && typeof jaLogic.ud === 'function') hand = jaLogic.Ch().xg(0);
        } catch (_) {}
      }
      if (!hand || typeof hand.Size !== 'function') { record.reason = 'hand_unavailable'; return record; }
      var handSize = Number(hand.Size());
      record.handSize = handSize;
      if (!Number.isFinite(handSize) || handSize < Number(config.minHandSize) || handSize > Number(config.maxHandSize)) {
        record.reason = 'invalid_hand'; return record;
      }
      var counts = new Array(16).fill(0);
      for (var i = 0; i < handSize; i++) {
        var card = null;
        try { card = (typeof hand.la === 'function') ? hand.la(i) : (hand.Of ? hand.Of[i] : null); } catch (_) {}
        if (!card || typeof card.Number !== 'function') continue;
        var level = cocosNumberToLevel(Number(card.Number()));
        if (level >= 1 && level <= 15) counts[level]++;
      }
      var currentMaxOrder = 3;
      try {
        var yq = Number(g.S.Jb.YQh());
        if (Number.isFinite(yq) && yq > 3) currentMaxOrder = yq;
      } catch (_) {}
      record.currentMaxOrder = currentMaxOrder;
      var decision = evaluateFourPlayerBid({
        counts: counts,
        levels: COCOS_LEVELS,
        handSize: handSize,
        currentMaxOrder: currentMaxOrder,
        playingMethod: jh
      }, config);
      record.order = decision.order;
      record.score = decision.score;
      record.desiredOrder = decision.desiredOrder;
      record.bombCount = decision.bombCount;
      record.longBombCount = decision.longBombCount;
      record.fourJokerBomb = decision.fourJokerBomb;
      record.totalBombCount = decision.totalBombCount;
      record.reason = decision.reason;
      return record;
    } catch (e) {
      record.reason = 'evaluation_error';
      record.error = errText(e);
      return record;
    }
  }

  function cocosSafeSetNumbers(set) {
    var numbers = [];
    try {
      if (!set || typeof set.Size !== 'function') return numbers;
      var size = Math.max(0, Math.min(36, Number(set.Size()) || 0));
      for (var i = 0; i < size; i++) {
        var card = null;
        try { card = typeof set.la === 'function' ? set.la(i) : (set.Of ? set.Of[i] : null); } catch (_) {}
        if (!card) continue;
        var number = 0;
        try { number = typeof card.Number === 'function' ? Number(card.Number()) : Number(card.number); } catch (_) {}
        if (Number.isFinite(number) && number > 0) numbers.push(number);
      }
    } catch (_) {}
    return numbers;
  }

  function cocosCandidateInfo(g, set, alreadyOwned) {
    var numbers = cocosSafeSetNumbers(set);
    if (!numbers.length || !DDZAIPlayEvaluator) return null;
    var type = 0, strength = 0;
    try { if (set && typeof set.Sb === 'function') type = Number(set.Sb()); } catch (_) {}
    try { if (set && typeof set.bc === 'function') strength = Number(set.bc()); } catch (_) {}
    var info = DDZAIPlayEvaluator.describeCandidate(numbers, type, strength);
    // PatternGenerator already returns owned copies; only clone mutable mIc output.
    info.native = null;
    if (alreadyOwned) {
      info.native = set;
    } else {
      try {
        var copy = (g && typeof g.Wo === 'function') ? new g.Wo(set) : null;
        if (copy && copy !== set && typeof copy.Size === 'function' && Number(copy.Size()) === numbers.length) info.native = copy;
      } catch (_) {}
    }
    return info;
  }

  function cocosReadLandlordSeat(g) {
    // wxapkg 485: Dw is set by H5b/HandlerOrderResult; ghd() is its getter.
    // kxa/YQh are bidding scores only and must never identify the landlord.
    try {
      var xb = g.S && g.S.Xb;
      if (!xb) return -1;
      var dw = NaN;
      try { if (xb.Dw !== undefined && xb.Dw !== null) dw = Number(xb.Dw); } catch (_) {}
      if ((!Number.isInteger(dw) || dw < 0 || dw > 3) && typeof xb.ghd === 'function') {
        try { dw = Number(xb.ghd()); } catch (_) {}
      }
      return Number.isInteger(dw) && dw >= 0 && dw < 4 ? dw : -1;
    } catch (_) { return -1; }
  }

  function cocosReadRemainingBySeat(proxy) {
    var entries = [];
    var allNativeXgValid = true;
    for (var i = 0; i < 4; i++) {
      var value = NaN;
      var source = 'unknown';
      try {
        if (proxy && typeof proxy.xg === 'function') {
          var set = proxy.xg(i);
          if (set && typeof set.Size === 'function') {
            value = Number(set.Size());
            if (Number.isInteger(value) && value >= 0 && value <= 33) source = 'xg';
          }
        }
      } catch (_) {}
      // A native xg() size of zero is an exact empty hand, not a missing value.
      // Only use GB() when xg is unavailable/invalid; GB can lag behind an empty hand.
      if (source !== 'xg') {
        allNativeXgValid = false;
        var gb = NaN;
        try { if (proxy && typeof proxy.GB === 'function') gb = Number(proxy.GB(i)); } catch (_) {}
        if (Number.isInteger(gb) && gb >= 0 && gb <= 33) {
          value = gb;
          source = 'gb';
        }
      }
      entries.push({ value: value, source: source });
    }
    var played = cocosHistoryCount(proxy);
    var reconciled = DDZAIRuntimeState.reconcileRemainingBySeat(entries, played, {
      deckSize: 108,
      maxPerSeat: 33
    });
    if (!reconciled.valid && allNativeXgValid) {
      var observed = entries.reduce(function(sum, item) { return sum + Number(item.value || 0); }, 0);
      // All four xg() values are live native hand counts. A mismatch can only
      // invalidate history-based unseen-card inference, not these seat sizes.
      return {
        valid: true,
        reason: 'native_xg_counts_authoritative_history_mismatch',
        historyReason: reconciled.reason,
        counts: entries.map(function(item) { return Number(item.value); }),
        inferredSeat: -1,
        targetTotal: reconciled.targetTotal,
        observedTotal: observed,
        playedCount: played,
        sources: entries.map(function(item) { return item.source; })
      };
    }
    return reconciled;
  }

  function cocosHistoryCount(proxy) {
    try {
      var hist = (proxy && Array.isArray(proxy.zw)) ? proxy.zw : [];
      var played = 0;
      for (var h = 0; h < hist.length; h++) {
        var hs = hist[h] && hist[h].Gh;
        if (hs && typeof hs.Size === 'function') played += Number(hs.Size()) || 0;
      }
      return played;
    } catch (_) { return -1; }
  }

  function cocosBuildUnseenCounts(proxy, handNumbers) {
    var historyNumbers = [];
    try {
      var history = proxy && Array.isArray(proxy.zw) ? proxy.zw : [];
      for (var h = 0; h < history.length; h++) {
        var record = history[h];
        var set = record && record.Gh;
        if (!set || typeof set.Size !== 'function') {
          return { valid: false, reason: 'history_set_unavailable', counts: null, unseenTotal: -1 };
        }
        var numbers = cocosSafeSetNumbers(set);
        if (numbers.length !== Number(set.Size())) {
          return { valid: false, reason: 'history_card_decode_mismatch', counts: null, unseenTotal: -1 };
        }
        historyNumbers.push(numbers);
      }
    } catch (e) {
      return { valid: false, reason: 'history_read_error:' + errText(e), counts: null, unseenTotal: -1 };
    }
    return DDZAIRuntimeState.buildUnseenCounts(handNumbers, historyNumbers);
  }

  function cocosNativePlayCandidates(g, proxy, hand, isLead, lastGive, original) {
    try {
      if (typeof DDZAIPatternGenerator === 'undefined' || !DDZAIPatternGenerator) {
        return { candidates: [], metrics: { errors: ['pattern_generator_unavailable'], sourceCounts: {} } };
      }
      return DDZAIPatternGenerator.collect(
        g, proxy, hand, !!isLead, lastGive, original,
        Number(config.playCandidateLimit) || 512
      );
    } catch (e) {
      cocos.playLastError = 'candidate_generation:' + errText(e);
      return { candidates: [], metrics: { errors: [errText(e)], sourceCounts: {} } };
    }
  }

  function cocosNativeCatalog(g, proxy, hand) {
    try {
      if (typeof DDZAIPatternGenerator === 'undefined' || !DDZAIPatternGenerator) {
        return { candidates: [], metrics: { errors: ['pattern_generator_unavailable'], sourceCounts: {} } };
      }
      return DDZAIPatternGenerator.collect(
        g, proxy, hand, true, null, null,
        Number(config.playCandidateLimit) || 512
      );
    } catch (e) {
      cocos.playLastError = 'catalog_generation:' + errText(e);
      return { candidates: [], metrics: { errors: [errText(e)], sourceCounts: {} } };
    }
  }

  function cocosNativeRejectReason(g, candidate, hand, isLead, lastGive, knownInfo) {
    try {
      if (!candidate || !hand || typeof g.sA !== 'function') return 'native_subset_checker_unavailable';
      var info = knownInfo || cocosCandidateInfo(g, candidate);
      if (!info) return 'candidate_decode_failed';
      if (!DDZAIPlayEvaluator.isFourPlayerCandidateAllowed(info)) return 'unregistered_card_type';
      if (!g.sA(candidate, hand)) return 'candidate_not_in_hand';
      if (!isLead && lastGive && typeof g.Jtc === 'function'
          && !g.Jtc(candidate, lastGive, hand)) return 'native_response_rejected';
      return '';
    } catch (nativeCheckError) {
      return 'native_check_error:' + errText(nativeCheckError).slice(0, 96);
    }
  }

  function cocosIsNativeLegal(g, candidate, hand, isLead, lastGive, knownInfo) {
    return cocosNativeRejectReason(g, candidate, hand, isLead, lastGive, knownInfo) === '';
  }

  function cocosDecidePlay(g, proxy, isLead, output) {
    var record = {
      at: new Date().toISOString(),
      phase: 'cocos_play',
      changed: false,
      reason: 'context_unavailable',
      turnChair: cocosPlayContext ? Number(cocosPlayContext.turnChair) : -1,
      turnSeq: cocosPlayContext ? Number(cocosPlayContext.turnSeq) : 0,
      turnAgeMs: cocosPlayContext ? Date.now() - Number(cocosPlayContext.turnAt || Date.now()) : -1,
      turnGuardAccepted: !!(cocosPlayContext && cocosPlayContext.turnGuardAccepted)
    };
    try {
      if (!config.enabled || config.playAiEnabled === false) { record.reason = 'disabled'; return record; }
      var trust = cocosReadTrustType(g);
      record.trust = trust;
      if (trust !== 1 && trust !== 9) { record.reason = 'not_client_trust'; return record; }
      var method = cocosReadPlayingMethod(g);
      record.playingMethod = method;
      if (method !== 7) { record.reason = 'wrong_playing_method'; return record; }
      var players = -1;
      try { players = Number(g.S.Xb.te()); } catch (_) {}
      record.players = players;
      if (players !== 4) { record.reason = 'not_four_player_mode'; return record; }
      var hand = null;
      try { hand = proxy && typeof proxy.xg === 'function' ? proxy.xg(0) : null; } catch (_) {}
      if (!hand || typeof hand.Size !== 'function' || typeof hand.la !== 'function') {
        record.reason = 'hand_unavailable'; return record;
      }
      var handSize = Number(hand.Size());
      record.handSize = handSize;
      if (!Number.isFinite(handSize) || handSize < 1 || handSize > 33) {
        record.reason = 'invalid_hand'; return record;
      }
      var handNumbers = cocosSafeSetNumbers(hand);
      if (handNumbers.length !== handSize) { record.reason = 'hand_decode_mismatch'; return record; }
      var handCounts = DDZAIPlayEvaluator.countsFromNumbers(handNumbers);
      var lastGive = null;
      var lastActor = -1;
      if (!isLead) {
        try { lastGive = typeof proxy.a4 === 'function' ? proxy.a4() : null; } catch (_) {}
        try { lastActor = typeof proxy.h6e === 'function' ? Number(proxy.h6e()) : -1; } catch (_) {}
        if (!lastGive || typeof lastGive.Size !== 'function' || Number(lastGive.Size()) <= 0) {
          record.reason = 'last_play_unavailable'; return record;
        }
      }
      var landlordSeat = cocosReadLandlordSeat(g);
      var historyCount = cocosHistoryCount(proxy);
      var remainingInfo = cocosReadRemainingBySeat(proxy);
      var remainingBySeat = remainingInfo.counts;
      var remainingValid = !!remainingInfo.valid;
      var landlordRemaining = remainingValid && landlordSeat >= 0 ? remainingBySeat[landlordSeat] : -1;
      // Never derive pressure or teammate state from guessed 25-card baselines.
      // The landlord may hold up to 33 cards after the bottom cards are assigned.
      // Threat/urgency can only be attributed to an opposing side when the
      // landlord seat is known. With landlordSeat=-1, the other seats may include
      // teammates; never infer an enemy from their minimum remaining-card count.
      var roleKnown = remainingValid && landlordSeat >= 0 && landlordSeat < 4;
      var enemyRemaining = -1;
      if (roleKnown) {
        for (var es = 1; es < 4; es++) {
          if (landlordSeat > 0 && es !== landlordSeat) continue;
          var er = remainingBySeat[es];
          if (er >= 0 && (enemyRemaining < 0 || er < enemyRemaining)) enemyRemaining = er;
        }
      }
      var urgent = roleKnown && enemyRemaining >= 0 && enemyRemaining <= 2;
      var pressure = roleKnown && enemyRemaining >= 0 && enemyRemaining <= 5;
      record.landlordRoleKnown = roleKnown;
      record.remainingValid = remainingValid;
      record.remainingReason = remainingInfo.reason;
      record.remainingInferredSeat = remainingInfo.inferredSeat;
      record.remainingTargetTotal = remainingInfo.targetTotal;
      var lastGiveSize = 0;
      var lastGiveType = 0;
      var lastGiveStrength = 0;
      var lastGiveIsBomb = false;
      if (lastGive) {
        try { lastGiveSize = Number(lastGive.Size()) || 0; } catch (_) {}
        try { lastGiveType = Number(lastGive.Sb()) || 0; } catch (_) {}
        try { lastGiveStrength = Number(lastGive.bc()) || 0; } catch (_) {}
        try {
          var lgNumbers = cocosSafeSetNumbers(lastGive);
          if (lgNumbers.length) {
            lastGiveIsBomb = DDZAIPlayEvaluator.describeCandidate(lgNumbers, lastGiveType, 0).isBomb;
          }
        } catch (_) {}
      }
      record.isLead = !!isLead;
      record.turnChair = cocosPlayContext ? Number(cocosPlayContext.turnChair) : -1;
      record.turnSeq = cocosPlayContext ? Number(cocosPlayContext.turnSeq) : 0;
      record.turnAgeMs = cocosPlayContext ? Date.now() - Number(cocosPlayContext.turnAt || Date.now()) : -1;
      record.turnGuardAccepted = !!(cocosPlayContext && cocosPlayContext.turnGuardAccepted);
      record.lastActor = lastActor;
      record.landlordSeat = landlordSeat;
      record.landlordRemaining = landlordRemaining;
      record.enemyRemaining = enemyRemaining;
      record.pressure = pressure;
      record.urgent = urgent;
      record.lastGiveSize = lastGiveSize;
      record.lastGiveType = lastGiveType;
      record.lastGiveStrength = lastGiveStrength;
      record.lastGiveIsBomb = lastGiveIsBomb;
      record.remainingBySeat = remainingBySeat.slice();
      record.historyCount = historyCount;
      var follow = !isLead;
      var candidateGeneration = cocosNativePlayCandidates(g, proxy, hand, !!isLead, lastGive, output);
      var candidatesRaw = candidateGeneration && Array.isArray(candidateGeneration.candidates)
        ? candidateGeneration.candidates : [];
      var generationMetrics = candidateGeneration && candidateGeneration.metrics ? candidateGeneration.metrics : {};
      record.rawCandidateCount = candidatesRaw.length;
      record.candidateSourceCounts = generationMetrics.sourceCounts || {};
      record.candidateDuplicateCount = Number(generationMetrics.duplicateCount) || 0;
      record.candidateTruncatedCount = Number(generationMetrics.truncatedCount) || 0;
      record.candidateGenerationMs = Number(generationMetrics.elapsedMs) || 0;
      record.candidateGenerationErrors = Array.isArray(generationMetrics.errors) ? generationMetrics.errors.slice(0, 8) : [];
      var candidates = [];
      var seenCandidateSigs = Object.create(null);
      var ruleRejectedTypes = Object.create(null);
      var nativeRejectedCount = 0;
      var nativeRejectedReasons = Object.create(null);
      var nativeRejectedSamples = [];
      function noteRuleRejected(info) {
        record.ruleRejectedCandidates = (Number(record.ruleRejectedCandidates) || 0) + 1;
        var rejectedType = info ? String(Number(info.type) || 0) : 'unknown';
        ruleRejectedTypes[rejectedType] = (ruleRejectedTypes[rejectedType] || 0) + 1;
      }
      function noteNativeRejected(reason, info, rawEntry) {
        nativeRejectedCount++;
        nativeRejectedReasons[reason] = (nativeRejectedReasons[reason] || 0) + 1;
        if (nativeRejectedSamples.length >= 16) return;
        var rawSize = 0;
        try {
          var rawSet = rawEntry && rawEntry.set ? rawEntry.set : rawEntry;
          rawSize = rawSet && typeof rawSet.Size === 'function' ? Number(rawSet.Size()) || 0 : 0;
        } catch (_) {}
        nativeRejectedSamples.push({
          reason: reason,
          size: info ? info.size : rawSize,
          type: info ? info.type : 0,
          strength: info ? info.strength : 0,
          signature: info ? info.counts.join(',') : '',
          sources: rawEntry && Array.isArray(rawEntry.sources)
            ? rawEntry.sources.slice(0, 4)
            : (rawEntry && rawEntry.source ? [String(rawEntry.source)] : [])
        });
      }
      for (var i = 0; i < candidatesRaw.length; i++) {
        var rawEntry = candidatesRaw[i];
        var nativeCandidate = rawEntry && rawEntry.set ? rawEntry.set : rawEntry;
        var info = cocosCandidateInfo(g, nativeCandidate, true);
        if (!info) { noteNativeRejected('candidate_decode_failed', null, rawEntry); continue; }
        if (!DDZAIPlayEvaluator.isFourPlayerCandidateAllowed(info)) {
          noteRuleRejected(info);
          continue;
        }
        var nativeRejectReason = cocosNativeRejectReason(g, nativeCandidate, hand, !!isLead, lastGive, info);
        if (nativeRejectReason) {
          noteNativeRejected(nativeRejectReason, info, rawEntry);
          continue;
        }
        var candidateSig = info.size + '|' + info.counts.join(',');
        var sources = rawEntry && Array.isArray(rawEntry.sources) ? rawEntry.sources.slice()
          : [rawEntry && rawEntry.source ? String(rawEntry.source) : 'native_unknown'];
        if (seenCandidateSigs[candidateSig]) {
          var previous = seenCandidateSigs[candidateSig];
          for (var ps = 0; ps < sources.length; ps++) {
            if (previous.sources.indexOf(sources[ps]) < 0) previous.sources.push(sources[ps]);
          }
          continue;
        }
        info.sources = sources;
        seenCandidateSigs[candidateSig] = info;
        candidates.push(info);
      }
      record.ruleRejectedTypes = ruleRejectedTypes;
      record.nativeRejectedCandidates = nativeRejectedCount;
      record.nativeRejectedReasons = nativeRejectedReasons;
      record.nativeRejectedSamples = nativeRejectedSamples;
      // Keep the original mIc result only if it passes the 4P registry, hand
      // subset validation and native response comparator.
      var original = cocosCandidateInfo(g, output);
      var originalRuleAllowed = !!(original && DDZAIPlayEvaluator.isFourPlayerCandidateAllowed(original));
      record.originalRuleAllowed = originalRuleAllowed;
      if (original && originalRuleAllowed
          && cocosIsNativeLegal(g, output, hand, !!isLead, lastGive, original)) {
        var originalSig = original.size + '|' + original.counts.join(',');
        if (seenCandidateSigs[originalSig]) {
          if (seenCandidateSigs[originalSig].sources.indexOf('native_mIc') < 0) {
            seenCandidateSigs[originalSig].sources.push('native_mIc');
          }
        } else if (candidates.length < 512) {
          original.sources = ['native_mIc'];
          seenCandidateSigs[originalSig] = original;
          candidates.push(original);
        }
      }
      if (original) {
        record.originalSize = original.size;
        record.originalType = original.type;
        record.originalStrength = original.strength;
        record.originalSignature = original.counts.join(',');
      }
      record.generatedCandidates = candidates.slice(0, 128).map(function (item) {
        return {
          size: item.size,
          type: item.type,
          strength: item.strength,
          signature: item.counts.join(','),
          sources: Array.isArray(item.sources) ? item.sources.slice(0, 8) : []
        };
      });
      record.generatedCandidateLogTruncated = Math.max(0, candidates.length - 128);
      if (!candidates.length) {
        // Do not leave an unregistered or natively rejected mIc selection in
        // the output buffer: the game UI may animate it before final rejection.
        if (output && typeof output.Clear === 'function') {
          output.Clear();
          record.changed = !!(original && original.size > 0);
        }
        record.selectedSize = 0;
        record.action = follow ? 'pass' : 'no_legal_lead_candidate';
        record.reason = follow ? 'no_legal_4p_response_pass' : 'no_legal_4p_lead_candidate';
        return record;
      }

      var catalog = [];
      record.catalogRuleRejectedCount = 0;
      if (isLead) {
        // Lead collection already ran JG.Nuh + MH; reuse it instead of repeating native enumeration.
        catalog = candidates.slice();
        record.catalogReusedPlayCandidates = true;
        record.catalogSourceCounts = { reusedPlayCandidates: catalog.length };
        record.catalogGenerationMs = 0;
      } else if (config.playSearchEnabled !== false) {
        var catalogResult = cocosNativeCatalog(g, proxy, hand);
        var catalogRaw = catalogResult && Array.isArray(catalogResult.candidates) ? catalogResult.candidates : [];
        record.catalogSourceCounts = catalogResult && catalogResult.metrics ? catalogResult.metrics.sourceCounts || {} : {};
        record.catalogGenerationMs = catalogResult && catalogResult.metrics ? Number(catalogResult.metrics.elapsedMs) || 0 : 0;
        var catalogSigs = Object.create(null);
        for (var ci = 0; ci < catalogRaw.length && ci < 512; ci++) {
          var catalogEntry = catalogRaw[ci];
          var catalogSet = catalogEntry && catalogEntry.set ? catalogEntry.set : catalogEntry;
          var catalogInfo = cocosCandidateInfo(g, catalogSet, true);
          if (!catalogInfo || !DDZAIPlayEvaluator.isFourPlayerCandidateAllowed(catalogInfo)) {
            record.catalogRuleRejectedCount++;
            continue;
          }
          if (DDZAIPlayEvaluator.subtractCounts(handCounts, catalogInfo.counts)) {
            var catalogSig = catalogInfo.size + '|' + catalogInfo.counts.join(',');
            if (!catalogSigs[catalogSig]) {
              catalogSigs[catalogSig] = true;
              catalog.push(catalogInfo);
            }
          }
        }
      } else {
        record.catalogSourceCounts = {};
        record.catalogGenerationMs = 0;
      }
      if (!catalog.length) catalog = candidates.slice();

      var unseenInfo = cocosBuildUnseenCounts(proxy, handNumbers);
      record.unseenValid = !!(unseenInfo && unseenInfo.valid);
      record.unseenReason = unseenInfo ? unseenInfo.reason : 'unavailable';
      record.unseenTotal = record.unseenValid ? Number(unseenInfo.unseenTotal) : -1;
      var unseen = record.unseenValid ? unseenInfo.counts : null;
      var teammateLead = remainingValid && follow && landlordSeat >= 0 && landlordSeat !== 0
        && lastActor >= 0 && lastActor !== 0 && lastActor !== landlordSeat;
      // ProxyRound advances chair in seat order. Local chair 0 is followed by chair 1.
      var landlordNextAfterSelf = roleKnown && landlordSeat === 1;
      var teammateLeadThreatRisk = 0;
      var teammateLeadThreatSamples = 0;
      var teammateLeadThreatSampled = false;
      var teammateLeadThreatReason = 'not_applicable';
      var opponentSizes = [];
      if (roleKnown) {
        for (var os = 1; os < 4; os++) {
          // Three farmers are one side: a farmer samples only the landlord;
          // the landlord samples all three farmers.
          if (landlordSeat > 0 && os !== landlordSeat) continue;
          if (remainingBySeat[os] > 0) opponentSizes.push(remainingBySeat[os]);
        }
      }
      record.opponentSeatCount = opponentSizes.length;
      // Sample whether the next landlord can beat the teammate's lead.
      // Invalid history or unsupported patterns fail closed to teammate protection.
      if (teammateLead && landlordNextAfterSelf && unseen && landlordRemaining > 0 && lastGive) {
        try {
          var teammateLeadInfo = cocosCandidateInfo(g, lastGive, true);
          var teammateLeadSampleable = teammateLeadInfo && (
            teammateLeadInfo.size === 1 || teammateLeadInfo.size === 2
            || teammateLeadInfo.size === 3 || teammateLeadInfo.isBomb
          );
          if (!teammateLeadSampleable) {
            teammateLeadThreatReason = 'pattern_not_supported_by_sampler';
          } else {
            teammateLeadThreatSamples = Math.max(
              1, Math.min(96, Math.max(sampleCount || 12,
                Math.floor(Number(config.playTeammateThreatSamples) || 64)))
            );
            var teammateSeed = handNumbers.reduce(function (sum, value) {
              return (sum * 33 + Number(value)) >>> 0;
            }, 2401);
            teammateSeed = (teammateSeed + landlordSeat * 104729
              + lastGiveStrength * 65537 + Math.max(0, historyCount) * 8191) >>> 0;
            var teammateThreat = DDZAIPlayEvaluator.estimateSampledThreat(
              teammateLeadInfo, unseen, [landlordRemaining], teammateLeadThreatSamples, teammateSeed
            );
            teammateLeadThreatRisk = Number(teammateThreat && teammateThreat.risk) || 0;
            teammateLeadThreatSampled = !!(teammateThreat && teammateThreat.samples > 0);
            teammateLeadThreatReason = teammateThreat && teammateThreat.reason
              ? teammateThreat.reason : (teammateLeadThreatSampled ? 'sampled' : 'sample_unavailable');
          }
        } catch (teammateThreatError) {
          teammateLeadThreatReason = 'sample_error:' + errText(teammateThreatError);
        }
      } else if (teammateLead && landlordNextAfterSelf && !unseen) {
        teammateLeadThreatReason = 'unseen_cards_invalid';
      } else if (teammateLead && !landlordNextAfterSelf) {
        teammateLeadThreatReason = 'landlord_not_next';
      }
      record.landlordNextAfterSelf = !!landlordNextAfterSelf;
      record.teammateLeadThreatRisk = teammateLeadThreatRisk;
      record.teammateLeadThreatSamples = teammateLeadThreatSamples;
      record.teammateLeadThreatSampled = teammateLeadThreatSampled;
      record.teammateLeadThreatReason = teammateLeadThreatReason;
      var risks = new Array(candidates.length).fill(0);
      var sampleCount = Math.max(0, Math.min(64, Number(config.playMonteCarloSamples) || 12));
      var riskLimit = Math.max(1, Math.min(64, Math.floor(Number(config.playThreatCandidateLimit) || 16)));
      record.riskSamplingUsed = false;
      record.riskCandidatesEvaluated = 0;
      record.riskCandidateLimit = riskLimit;
      record.riskSampleCount = sampleCount;
      var riskStartedAt = Date.now();
      if (unseen && roleKnown && opponentSizes.length && config.playThreatSampling !== false) {
        var riskPriority = [];
        var enemyCardTotal = opponentSizes.reduce(function (sum, value) { return sum + value; }, 0);
        var unseenTotal = unseen.reduce(function (sum, value) { return sum + (Number(value) || 0); }, 0);
        var seedBase = handNumbers.reduce(function (sum, v) { return (sum * 33 + Number(v)) >>> 0; }, 2401);
        for (var ri = 0; ri < candidates.length; ri++) {
          var candidate = candidates[ri];
          var prior = 0;
          if (candidate && candidate.size <= 3 && !candidate.isBomb && unseenTotal > 0) {
            var rank = Math.max(0, Math.min(15, Math.floor(Number(candidate.strength) || 0)));
            var higher = 0;
            for (var hr = rank + 1; hr <= 15; hr++) higher += Number(unseen[hr]) || 0;
            var p = Math.max(0, Math.min(0.98, higher / unseenTotal));
            var need = Math.max(1, Math.min(3, Number(candidate.size) || 1));
            var chance = 1 - Math.pow(1 - Math.pow(p, need), Math.max(1, enemyCardTotal));
            prior = Math.max(0, Math.min(0.75, chance * (need === 1 ? 0.55 : 0.28)));
          } else {
            prior = candidate && candidate.isBomb ? 0.04 : 0.02;
          }
          risks[ri] = prior;
          var quick = DDZAIPlayEvaluator.scoreCandidate(handCounts, candidate, {
            follow: follow, lead: !!isLead, playingMethod: method,
            urgent: urgent, pressure: pressure, lastGiveIsBomb: lastGiveIsBomb
          });
          riskPriority.push({ index: ri, score: quick && Number.isFinite(quick.score) ? quick.score : Infinity });
        }
        riskPriority.sort(function (a, b) { return a.score - b.score || a.index - b.index; });
        var riskCount = Math.min(riskLimit, riskPriority.length);
        for (var rs = 0; rs < riskCount; rs++) {
          var riskIndex = riskPriority[rs].index;
          var seed = seedBase + riskIndex * 7919 + Number(candidates[riskIndex].type || 0);
          risks[riskIndex] = DDZAIPlayEvaluator.estimateSampledThreat(
            candidates[riskIndex], unseen, opponentSizes, sampleCount, seed
          ).risk;
          record.riskCandidatesEvaluated++;
        }
        record.riskSamplingUsed = record.riskCandidatesEvaluated > 0;
      }
      record.riskSamplingMs = Date.now() - riskStartedAt;
      // Keep protecting a near-empty teammate unless the next landlord can take
      // over the trick based on the focused threat sample.
      var teammateRemaining = -1;
      if (remainingValid && landlordSeat > 0) {
        for (var ts = 1; ts < 4; ts++) {
          if (ts === landlordSeat) continue;
          var tr = remainingBySeat[ts];
          if (tr >= 0 && (teammateRemaining < 0 || tr < teammateRemaining)) teammateRemaining = tr;
        }
      }
      record.teammateRemaining = teammateRemaining;
      var context = {
        follow: follow,
        lead: !!isLead,
        playingMethod: method,
        selfSeat: 0,
        lastActor: lastActor,
        landlordSeat: remainingValid ? landlordSeat : -1,
        urgent: urgent,
        pressure: pressure,
        landlordRemaining: landlordRemaining,
        enemyRemaining: enemyRemaining,
        teammateRemaining: teammateRemaining,
        landlordNextAfterSelf: landlordNextAfterSelf,
        teammateLeadThreatRisk: teammateLeadThreatRisk,
        lastGiveIsBomb: lastGiveIsBomb,
        lastGiveSize: lastGiveSize,
        lastGiveType: lastGiveType,
        remainingBySeat: remainingBySeat,
        remainingValid: remainingValid,
        unseenValid: record.unseenValid
      };
      var searchOptions = {
        depth: Number(config.playSearchDepth) || 2,
        width: Number(config.playSearchWidth) || 8,
        nodes: Number(config.playSearchNodeBudget) || 120,
        firstMoves: Number(config.playSearchFirstMoves) || 10,
        weight: Number(config.playSearchWeight) || 0.44
      };
      var search = { scores: new Array(candidates.length).fill(0), nodes: 0, depth: 0 };
      var searchStartedAt = Date.now();
      try {
        if (config.playSearchEnabled !== false && typeof DDZAIPlaySearch !== 'undefined') {
          search = DDZAIPlaySearch.rankCandidates({
            handCounts: handCounts, candidates: candidates, catalog: catalog, context: context
          }, searchOptions);
        }
      } catch (searchError) {
        record.searchError = errText(searchError);
      }
      record.searchDurationMs = Date.now() - searchStartedAt;
      var decision = DDZAIPlayEvaluator.choosePlay({
        handCounts: handCounts,
        candidates: candidates,
        risks: risks,
        searchScores: search.scores,
        context: context
      }, config);
      record.reason = decision.reason;
      record.bombSplitFilteredCandidates = Number(decision.bombSplitFilteredCandidates) || 0;
      record.isLead = !!isLead;
      record.lastActor = lastActor;
      record.landlordSeat = landlordSeat;
      record.landlordRemaining = landlordRemaining;
      record.teammateLead = teammateLead;
      record.teammateProtectionBypassed = !!(teammateLead && landlordNextAfterSelf && teammateLeadThreatRisk >= 0.5);
      record.urgent = urgent;
      record.candidateCount = candidates.length;
      record.catalogCount = catalog.length;
      record.searchNodes = search.nodes || 0;
      record.searchDepth = search.depth || 0;
      record.searchWeight = Number(search.weight) || 0.44;
      record.bombResponseMode = decision.bombResponseMode || 'none';
      record.defensiveBombOverride = !!decision.defensiveBombOverride;
      record.selectedIndex = decision.index;
      record.ranked = decision.ranked ? decision.ranked.slice(0, 8) : [];
      if (decision.pass) {
        output.Clear();
        record.changed = true;
        record.selectedSize = 0;
        record.action = 'pass';
      } else if (decision.index >= 0 && decision.index < candidates.length) {
        var chosen = candidates[decision.index];
        if (!chosen || !chosen.native || !DDZAIPlayEvaluator.isFourPlayerCandidateAllowed(chosen)
            || !cocosIsNativeLegal(g, chosen.native, hand, !!isLead, lastGive, chosen)) {
          record.reason = 'selected_candidate_revalidation_failed';
          return record;
        }
        var originalSignature = original ? original.counts.join(',') : '';
        var chosenSignature = chosen.counts.join(',');
        record.changed = originalSignature !== chosenSignature || (original && original.size !== chosen.size);
        output.Clear();
        output.cb(chosen.native);
        record.selectedSize = chosen.size;
        record.selectedType = chosen.type;
        record.selectedRuleAllowed = DDZAIPlayEvaluator.isFourPlayerCandidateAllowed(chosen);
        record.selectedStrength = chosen.strength;
        record.selectedSignature = chosenSignature;
        record.action = 'play';
      } else {
        record.reason = 'no_selection';
        return record;
      }
      return record;
    } catch (e) {
      record.reason = 'play_evaluation_error';
      record.error = errText(e);
      return record;
    }
  }

  function cocosWrapCounter(ja, name, counter) {
    try {
      if (!ja || typeof ja[name] !== 'function' || ja[name].__ddz_counted) return;
      var orig = ja[name];
      var wrapped = function() {
        try {
          cocos.diag[counter] = (cocos.diag[counter] || 0) + 1;
          if (name === 'Br') {
            var a = arguments.length > 0 ? arguments[0] : null;
            cocos.diag.brLast = (a && typeof a.Size === 'function') ? ('set:' + a.Size()) : String(a);
          }
          if (name === 'rSa' && !cocos.diag.rSaStack) {
            try { cocos.diag.rSaStack = String((new Error()).stack || '').slice(0, 700); } catch (_) {}
          }
        } catch (_) {}
        return orig.apply(this, arguments);
      };
      try { wrapped.__ddz_counted = true; } catch (_) {}
      ja[name] = wrapped;
    } catch (_) {}
  }

  function cocosWrapPlayProxy(g, ja) {
    try {
      var proxy = null;
      try { proxy = g.OH && g.OH.instance ? g.OH.instance : (ja && typeof ja.Ch === 'function' ? ja.Ch() : null); } catch (_) {}
      if (!proxy) return;
      var proto = null;
      try { proto = Object.getPrototypeOf(proxy); } catch (_) {}
      var target = proto && typeof proto.mIc === 'function' ? proto : proxy;
      if (!target || typeof target.mIc !== 'function') return;
      if (!target.mIc.__ddz_play_wrapped) {
        var originalMIc = target.mIc;
        var wrappedMIc = function(first, output) {
          var nativeStartedAt = Date.now();
          var result;
          try { result = originalMIc.apply(this, arguments); }
          catch (nativeError) {
            cocos.playLastError = 'native_mIc_error:' + errText(nativeError);
            cocos.diag.mIcErrors = (cocos.diag.mIcErrors || 0) + 1;
            cocos.diag.lastMIcAt = Date.now();
            cocos.dirty++;
            scheduleStatusWrite();
            throw nativeError;
          }
          var context = cocosPlayContext;
          var contextMatch = !!(context && (context.proxy === this
            || (context.ja && context.ja.Bd === this)
            || (context.g && context.g.OH && context.g.OH.instance === this)));
          if (!contextMatch && context && context.proxy && this) {
            try { contextMatch = Object.getPrototypeOf(context.proxy) === Object.getPrototypeOf(this); } catch (_) {}
          }
          try {
            cocos.diag.mIcCalls++;
            cocos.diag.lastMIcAt = Date.now();
            cocos.diag.lastMIcNativeMs = cocos.diag.lastMIcAt - nativeStartedAt;
            cocos.diag.lastContextMatch = contextMatch;
          } catch (_) {}
          var turnStillCurrent = !!(context && context.turnGuardAccepted && cocosTurnStillCurrent(context.turnSeq));
          if (contextMatch && turnStillCurrent && output && typeof output.Clear === 'function') {
            try { cocos.diag.mIcCtx++; } catch (_) {}
            var decisionStartedAt = Date.now();
            var decision = cocosDecidePlay(context.g, this, !!first, output);
            decision.hookDurationMs = Date.now() - decisionStartedAt;
            decision.nativeMIcMs = cocos.diag.lastMIcNativeMs;
            try {
              if (cocos.playDecisions.length >= 40) cocos.playDecisions.shift();
              cocos.playDecisions.push(decision);
              cocos.lastState = decision;
              cocos.diag.lastDecision = {
                at: decision.at, action: decision.action || null, reason: decision.reason || null,
                hookDurationMs: decision.hookDurationMs, candidateCount: decision.candidateCount || 0
              };
              cocos.dirty++;
              appendLog(decision);
              scheduleStatusWrite();
              if (decision.changed) safeConsole('cocos_play_changed action=' + decision.action + ' reason=' + decision.reason
                + ' cards=' + decision.selectedSize + ' candidates=' + decision.candidateCount
                + ' ms=' + decision.hookDurationMs);
            } catch (_) {}
          } else {
            try {
              if (!context) cocos.diag.mIcNoCtx++;
              else if (!contextMatch) cocos.diag.mIcMismatch++;
              else if (!turnStillCurrent) cocos.diag.mIcTurnChanged = (cocos.diag.mIcTurnChanged || 0) + 1;
              else cocos.diag.mIcBadOut++;
              cocos.diag.lastMIcContext = context ? {
                proxyMatch: contextMatch, hasLogic: !!context.ja,
                hasOutput: !!output, outputClear: !!(output && typeof output.Clear === 'function')
              } : null;
              if (cocos.diag.mIcCalls <= 3 || cocos.diag.mIcCalls % 10 === 0) {
                cocos.dirty++;
                scheduleStatusWrite();
              }
            } catch (_) {}
          }
          return result;
        };
        wrappedMIc.__ddz_play_wrapped = true;
        target.mIc = wrappedMIc;
        cocos.mIcWrapped = true;
        cocos.dirty++;
      }
      if (ja && typeof ja.w_ === 'function' && !ja.w_.__ddz_play_wrapped) {
        var originalTrustGive = ja.w_;
        var wrappedTrustGive = function() {
          var previous = cocosPlayContext;
          var trust = cocosReadTrustType(g);
          var method = cocosReadPlayingMethod(g);
          var players = -1;
          try { players = Number(g.S.Xb.te()); } catch (_) {}
          var startedAt = Date.now();
          try { cocos.diag.wCalls++; cocos.diag.wLast = { at: startedAt, trust: trust, method: method, players: players }; } catch (_) {}
          if ((trust === 1 || trust === 9) && method === 7 && players === 4) {
            var turnGate = cocosTurnGate();
            cocos.diag.lastTurnGuard = { accepted: !!turnGate.ok, reason: turnGate.reason, chair: turnGate.chair, seq: turnGate.seq, ageMs: turnGate.ageMs };
            if (!turnGate.ok) {
              cocosRecordTurnRejection(g, turnGate);
              // Never invoke originalTrustGive: it continues through mIc -> fJ -> HKj.
              cocosPlayContext = previous;
              cocos.diag.lastWDurationMs = Date.now() - startedAt;
              scheduleStatusWrite();
              return undefined;
            }
            lastAcceptedTurnSeq = turnGate.seq;
            var activeProxy = this && this.Bd ? this.Bd : proxy;
            cocosPlayContext = {
              g: g, ja: this, proxy: activeProxy, at: startedAt,
              turnChair: turnGate.chair, turnSeq: turnGate.seq, turnAt: turnGate.at,
              turnGuardAccepted: true
            };
            cocos.playHooked = true;
            cocos.wWrapped = true;
            cocos.diag.wContextSet++;
            cocos.diag.turnGuardAccepted++;
            cocos.diag.lastTurnGuard.accepted = true;
          } else {
            cocos.diag.wSkip++;
          }
          try { return originalTrustGive.apply(this, arguments); }
          finally {
            cocosPlayContext = previous;
            try {
              cocos.diag.lastWDurationMs = Date.now() - startedAt;
              cocos.dirty++;
              scheduleStatusWrite();
            } catch (_) {}
          }
        };
        wrappedTrustGive.__ddz_play_wrapped = true;
        ja.w_ = wrappedTrustGive;
        cocos.wWrapped = true;
        cocos.playHooked = !!cocos.mIcWrapped;
        cocos.dirty++;
        setStage('cocos_play_hooked', { playHooked: !!cocos.playHooked, mIcWrapped: !!cocos.mIcWrapped });
      }
      if (ja && typeof ja.fJ === 'function' && !ja.fJ.__ddz_turn_guard_wrapped) {
        var originalReqGive = ja.fJ;
        var guardedReqGive = function() {
          var context = cocosPlayContext;
          if (context && context.turnGuardAccepted && !cocosTurnStillCurrent(context.turnSeq)) {
            cocos.diag.turnGuardLateSubmitSuppressed = (cocos.diag.turnGuardLateSubmitSuppressed || 0) + 1;
            cocos.diag.lastTurnGuard = {
              accepted: false, reason: 'turn_changed_before_fJ',
              chair: Number(cocos.diag.currentTurnChair), seq: Number(cocos.diag.currentTurnSeq),
              contextSeq: Number(context.turnSeq),
              ageMs: Date.now() - Number(cocos.diag.currentTurnAt || 0)
            };
            appendLog({
              at: new Date().toISOString(), phase: 'cocos_turn_guard',
              action: 'suppress_native_submit', changed: false, reason: 'turn_changed_before_fJ',
              turnChair: Number(cocos.diag.currentTurnChair), turnSeq: Number(cocos.diag.currentTurnSeq),
              contextTurnSeq: Number(context.turnSeq), originalTrustGiveCalled: true,
              nativeMIcCalled: true, nativeFJCalled: false
            });
            cocos.dirty++;
            scheduleStatusWrite();
            return undefined;
          }
          return originalReqGive.apply(this, arguments);
        };
        try { guardedReqGive.__ddz_turn_guard_wrapped = true; } catch (_) {}
        try { ja.fJ = guardedReqGive; cocos.fJTurnGuardWrapped = ja.fJ === guardedReqGive; }
        catch (e) { cocos.playLastError = 'fJ_turn_guard_assign_failed:' + errText(e); }
      }
      cocosWrapCounter(ja, 'Br', 'brCalls');
      cocosWrapCounter(ja, 'fJ', 'fJCalls');
      cocosWrapCounter(ja, 'rSa', 'rSaCalls');
      cocosWrapCounter(ja, 'rbe', 'rbeCalls');
      try {
        var wj = ja && ja.WJ;
        if (wj) {
          for (var wjKey in wj) {
            if (!Object.prototype.hasOwnProperty.call(wj, wjKey)) continue;
            var handler = wj[wjKey];
            if (!handler || typeof handler !== 'object') continue;
            cocosWrapCounter(handler, 'Br', 'hBrCalls');
            cocosWrapCounter(handler, 'fJ', 'hfJCalls');
          }
        }
      } catch (_) {}
    } catch (e) {
      cocos.playLastError = 'play_hook_error:' + errText(e);
    }
  }

    function cocosWrapLogicObject(g, ja) {
    try {
      if (!ja || typeof ja.order !== 'function') return;
      if (ja.order.__ddz_order_wrapped) { cocosWrapPlayProxy(g, ja); return; }
      var origOrder = ja.order;
      var wrapped = function(a) {
        var use = a;
        if (a === false || a === 0) {
          var decision = null;
          try { decision = cocosDecide(g); } catch (e) { decision = { order: 3, reason: 'evaluation_error', error: errText(e) }; }
          try {
            var wanted = decision ? Number(decision.order) : NaN;
            if (Number.isFinite(wanted) && wanted > 3) use = wanted;
          } catch (_) {}
          try {
            var rec = {};
            if (decision) {
              for (var k in decision) {
                if (Object.prototype.hasOwnProperty.call(decision, k)) rec[k] = decision[k];
              }
            }
            rec.at = new Date().toISOString();
            rec.originalArg = (a === false) ? 'false' : String(a);
            rec.finalOrder = (use === a) ? 3 : use;
            rec.changed = (use !== a);
            if (cocos.orderDecisions.length < 40) cocos.orderDecisions.push(rec);
            cocos.lastState = rec;
            appendLog(rec);
            cocos.dirty++;
            writeStatus();
            if (rec.changed) safeConsole('cocos_order_changed false->' + use + ' score=' + rec.score + ' reason=' + rec.reason);
          } catch (_) {}
        }
        if (use !== a) return origOrder.call(this, use);
        return origOrder.apply(this, arguments);
      };
      try { wrapped.__ddz_order_wrapped = true; } catch (_) {}
      try {
        ja.order = wrapped;
        cocos.orderWrapped = true;
        cocos.orderWrapCount = (cocos.orderWrapCount || 0) + 1;
        cocos.dirty++;
        setStage('cocos_order_wrapped', {});
      } catch (e) { cocos.lastError = 'order_wrap_assign_failed:' + errText(e); }
      cocosWrapPlayProxy(g, ja);
    } catch (e) { cocos.lastError = 'order_wrap_error:' + errText(e); }
  }

  function cocosWrapLogic(g) {
    try {
      var qa = g.S && g.S.qa;
      if (!qa || typeof qa.Ja !== 'function') return;
      if (!qa.Ja.__ddz_ja_wrapped) {
        var origJa = qa.Ja;
        var wja = function() {
          var j = origJa.apply(this, arguments);
          try { cocosWrapLogicObject(g, j); } catch (_) {}
          return j;
        };
        try { wja.__ddz_ja_wrapped = true; } catch (_) {}
        try { qa.Ja = wja; cocos.jaWrapped = true; } catch (e) { cocos.lastError = 'ja_wrap_assign_failed:' + errText(e); }
      }
      try { cocosWrapLogicObject(g, qa.Ja()); } catch (_) {}
    } catch (e) { cocos.lastError = 'logic_wrap_error:' + errText(e); }
  }

  function cocosTick() {
    cocosTicker = null;
    cocosRounds++;
    try {
      cocos.diag.probeCalls = (cocos.diag.probeCalls || 0) + 1;
      cocos.diag.lastProbeAt = Date.now();
      if (!cocosGRef) cocosGRef = cocosG();
      if (cocosGRef) {
        if (!cocos.gFound) {
          cocos.gFound = true;
          cocos.dirty++;
          setStage('cocos_g_found', {});
        }
        cocosWrap(cocosGRef);
        try {
          var envNow = null;
          var envTrust = cocosReadTrustType(cocosGRef);
          var envUi = -1;
          try { envUi = Number(cocosGRef.S.qa.Ja().Ui()); } catch (_) {}
          var envWkc = null;
          try { envWkc = cocosGRef.S.Gaa ? cocosGRef.S.Gaa.Wkc : null; } catch (_) {}
          var envPd = -1;
          try { envPd = Number(cocosGRef.Ff.getInstance().pd(cocosGRef.tu)); } catch (_) {}
          var envGi = -1;
          var envJk = null;
          try {
            var envZ0 = cocosGRef.S.Xb.zx(0);
            envGi = envZ0 ? envZ0.Gi : -1;
            envJk = (envZ0 && envZ0.jk === undefined) ? 'undef' : String(envZ0 && envZ0.jk);
          } catch (_) {}
          envNow = { dD: envTrust, ui: envUi, wkc: envWkc, pd: envPd, gi: envGi, jk: envJk };
          var envStr = JSON.stringify(envNow);
          if (envStr !== cocos.diag.envJson) {
            cocos.diag.envJson = envStr;
            cocos.diag.env = envNow;
            cocos.dirty++;
          }
        } catch (_) {}
        if (!cocos.gFound && cocos.diag.probeCalls % 10 === 0) cocos.dirty++;
        if (cocos.dirty > 0) {
          cocos.dirty = 0;
          scheduleStatusWrite();
        }
      } else if (cocos.diag.probeCalls % 10 === 0) {
        cocos.dirty++;
        scheduleStatusWrite();
      }
    } catch (e) { cocos.lastError = errText(e); }
    if (cocosRounds < COCOS_MAX_ROUNDS && typeof setTimeout === 'function') {
      try { cocosTicker = setTimeout(cocosTick, cocos.gFound ? 500 : 100); } catch (_) {}
    }
  }

  function startCocosProbe() {
    if (cocosTicker || typeof setTimeout !== 'function') return;
    // Patch the server-trust flag before the first post-bidding client-trust tick.
    try { cocosTicker = setTimeout(cocosTick, 50); } catch (_) {}
  }

  function compactCocosDecision(record) {
    if (!record || typeof record !== 'object') return null;
    var keys = ['at','phase','action','reason','changed','turnChair','turnSeq','turnAgeMs','turnGuardAccepted','isLead','lastActor',
      'landlordSeat','landlordRemaining','landlordRoleKnown','landlordNextAfterSelf','remainingValid','handSize',
      'lastGiveSize','lastGiveType','lastGiveStrength','lastGiveIsBomb','candidateCount','catalogCount',
      'selectedSize','selectedType','selectedStrength','selectedRuleAllowed','originalRuleAllowed','urgent','pressure',
      'teammateLead','teammateLeadThreatRisk','teammateLeadThreatSamples','teammateLeadThreatSampled',
      'teammateLeadThreatReason','teammateProtectionBypassed','riskSamplingUsed','riskCandidatesEvaluated',
      'nativeRejectedCandidates','nativeRejectedReasons','bombSplitFilteredCandidates','bombResponseMode','defensiveBombOverride','searchWeight','candidateSourceCounts',
      'hookDurationMs','nativeMIcMs','searchDurationMs','riskSamplingMs','selectedSignature'];
    var out = {};
    for (var i = 0; i < keys.length; i++) if (record[keys[i]] !== undefined) out[keys[i]] = record[keys[i]];
    return out;
  }

  function compactCocosStatus(source) {
    if (!source || typeof source !== 'object') return source || null;
    var out = {};
    for (var key in source) {
      if (!Object.prototype.hasOwnProperty.call(source, key)) continue;
      if (key === 'playDecisions' || key === 'orderDecisions' || key === 'wphCalls'
          || key === 'ihgCalls' || key === 'ctCalls' || key === 'lastState'
          // The event bus owns listener context, which points back to cocos.
          // Keeping the bus in Status creates a JSON serialization cycle.
          || key === 'turnListenerBus' || key === 'turnListener') continue;
      out[key] = source[key];
    }
    out.turnListenerBusAttached = !!source.turnListenerBus;
    out.playDecisions = (source.playDecisions || []).slice(-12).map(compactCocosDecision).filter(Boolean);
    out.orderDecisions = (source.orderDecisions || []).slice(-8).map(compactCocosDecision).filter(Boolean);
    out.wphCalls = (source.wphCalls || []).slice(-4);
    out.ihgCalls = (source.ihgCalls || []).slice(-6);
    out.ctCalls = (source.ctCalls || []).slice(-8);
    out.lastState = compactCocosDecision(source.lastState);
    return out;
  }

  function scheduleStatusWrite() {
    if (!fs || !statusPath || statusFlushTicker) return;
    if (typeof setTimeout !== 'function') { writeStatus(); return; }
    var delay = Math.max(20, Math.min(1000, Number(config.statusWriteDebounceMs) || 80));
    try { statusFlushTicker = setTimeout(function() { statusFlushTicker = null; writeStatus(); }, delay); }
    catch (_) { writeStatus(); }
  }

  function writeStatus() {
    if (!fs || !statusPath) return;
    try {
      var out = {
        schema: 'ddz.ai_enhance_status.v2',
        at: new Date().toISOString(),
        version: state.version,
        preludeStarted: !!state.preludeStarted,
        storageReady: !!state.storageReady,
        storageError: state.storageError || null,
        configCorrupt: !!state.configCorrupt,
        runtimeFound: !!state.runtimeFound,
        factoryWrapped: !!state.factoryWrapped,
        serviceClassFound: !!state.serviceClassFound,
        hooked: !!state.hooked,
        lastStage: state.lastStage || null,
        stageHistory: Array.isArray(state.stageHistory) ? state.stageHistory.slice(0, 40) : [],
        lastError: state.lastError || null,
        rtModuleCount: typeof state.rtModuleCount === 'number' ? state.rtModuleCount : null,
        serviceClassName: state.serviceClassName || null,
        reqOrderModuleId: typeof state.reqOrderModuleId === 'number' ? state.reqOrderModuleId : null,
        moduleCount: typeof state.moduleCount === 'number' ? state.moduleCount : null,
        scanRounds: typeof state.scanRounds === 'number' ? state.scanRounds : null,
        discovered: state.discovered || null,
        cocos: compactCocosStatus(state.cocos)
      };
      fs.writeFileSync(statusPath, JSON.stringify(out, null, 2), 'utf8');
    } catch (statusErr) {
      try {
        cocos.diag.statusWriteFailures = (Number(cocos.diag.statusWriteFailures) || 0) + 1;
        cocos.diag.lastStatusWriteError = errText(statusErr);
      } catch (_) {}
    }
  }

  function setStage(stage, extra) {
    state.lastStage = stage;
    try {
      state.stageHistory.push(stage);
      if (state.stageHistory.length > 40) {
        state.stageHistory = state.stageHistory.slice(state.stageHistory.length - 40);
      }
    } catch (_) {}
    if (extra) {
      for (var k in extra) {
        if (Object.prototype.hasOwnProperty.call(extra, k)) state[k] = extra[k];
      }
    }
    safeConsole(stage + (extra ? ' ' + safeStringify(extra) : ''));
    writeStatus();
  }

  function getWx() {
    var roots = [];
    try { if (typeof wx !== 'undefined' && wx) roots.push(wx); } catch (_) {}
    try { if (G && G.wx) roots.push(G.wx); } catch (_) {}
    try { if (G && G.GameGlobal && G.GameGlobal.wx) roots.push(G.GameGlobal.wx); } catch (_) {}
    try { if (G && G.window && G.window.wx) roots.push(G.window.wx); } catch (_) {}
    try { if (typeof GameGlobal !== 'undefined' && GameGlobal && GameGlobal.wx) roots.push(GameGlobal.wx); } catch (_) {}
    for (var i = 0; i < roots.length; i++) {
      try { if (roots[i] && roots[i].env && roots[i].env.USER_DATA_PATH && typeof roots[i].getFileSystemManager === 'function') return roots[i]; } catch (_) {}
    }
    return null;
  }

  function initStorage() {
    storageAttempts++;
    try {
      var w = getWx();
      if (!w || !w.env || !w.env.USER_DATA_PATH || typeof w.getFileSystemManager !== 'function') {
        state.storageError = 'wx_fs_not_ready';
        return false;
      }
      var manager = w.getFileSystemManager();
      if (!manager || typeof manager.readFileSync !== 'function' || typeof manager.writeFileSync !== 'function') {
        state.storageError = 'fs_manager_invalid';
        return false;
      }
      basePath = w.env.USER_DATA_PATH;
      fs = manager;
      configPath = basePath + '/DDZ_AI_Enhance_Config.json';
      logPath = basePath + '/DDZ_AI_Enhance_Log.json';
      statusPath = basePath + '/DDZ_AI_Enhance_Status.json';
      if (logRecordsCache === null) {
        logRecordsCache = [];
        try {
          var cachedLog = JSON.parse(fs.readFileSync(logPath, 'utf8'));
          if (cachedLog && Array.isArray(cachedLog.records)) logRecordsCache = cachedLog.records.slice(-200);
        } catch (_) {}
      }
      var raw = null;
      var missing = false;
      try { raw = fs.readFileSync(configPath, 'utf8'); } catch (readErr) { missing = true; }
      if (missing) {
        try { fs.writeFileSync(configPath, JSON.stringify(config, null, 2), 'utf8'); }
        catch (writeErr) { state.storageError = 'write_config_failed:' + errText(writeErr); return false; }
      } else {
        var parsed = null;
        var parsedOk = false;
        try {
          parsed = JSON.parse(raw);
          parsedOk = !!(parsed && typeof parsed === 'object');
        } catch (parseErr) {
          state.configError = errText(parseErr);
        }
        if (parsedOk) {
          config = Object.assign({}, DEFAULT_CONFIG, parsed);
        } else {
          state.configCorrupt = true;
          config = Object.assign({}, DEFAULT_CONFIG);
          safeConsole('config_corrupt_fallback_default ' + (state.configError || 'not_an_object'));
        }
      }
      state.storageReady = true;
      state.storageError = null;
      state.storageAttempts = storageAttempts;
      state.storageReadyAt = new Date().toISOString();
      setStage('storage_ready', {});
      flushPendingRecords();
      return true;
    } catch (e) {
      state.storageError = 'storage_init_error:' + errText(e);
      return false;
    }
  }

  function scheduleStorageRetry() {
    if (state.storageReady) return;
    if (storageAttempts >= STORAGE_MAX_ATTEMPTS) {
      if (state.lastStage !== 'storage_unavailable') setStage('storage_unavailable', {});
      return;
    }
    if (typeof setTimeout !== 'function') return;
    var delay = storageAttempts < 5 ? 200 : (storageAttempts < 20 ? 500 : 2000);
    try {
      setTimeout(function() {
        if (initStorage()) return;
        scheduleStorageRetry();
      }, delay);
    } catch (_) {}
  }

  function appendLog(record) {
    try {
      if (config && config.logDecisions === false) return;
      if (!state.storageReady || !fs || !logPath) {
        if (pendingRecords.length < 50) pendingRecords.push(record);
        return;
      }
      writeRecord(record);
    } catch (_) {}
  }

  function scheduleLogFlush() {
    if (logFlushTicker || !logDirty || !fs || !logPath) return;
    if (typeof setTimeout !== 'function') { flushLogRecords(); return; }
    var delay = Math.max(50, Math.min(2000, Number(config.logWriteDebounceMs) || 120));
    try { logFlushTicker = setTimeout(function() { logFlushTicker = null; flushLogRecords(); }, delay); }
    catch (_) { flushLogRecords(); }
  }

  function flushLogRecords() {
    if (!logDirty || !fs || !logPath || !Array.isArray(logRecordsCache)) return;
    try {
      fs.writeFileSync(logPath, JSON.stringify({ schema: 'ddz.ai_enhance_log.v2', records: logRecordsCache }, null, 2), 'utf8');
      logDirty = false;
    } catch (writeErr) { state.lastError = 'log_write_error:' + errText(writeErr); logDirty = true; }
  }

  function writeRecord(record) {
    try {
      if (!Array.isArray(logRecordsCache)) logRecordsCache = [];
      logRecordsCache.push(record);
      if (logRecordsCache.length > 200) logRecordsCache = logRecordsCache.slice(logRecordsCache.length - 200);
      logDirty = true;
      scheduleLogFlush();
    } catch (writeErr) { state.lastError = 'log_cache_error:' + errText(writeErr); }
  }

  function flushPendingRecords() {
    if (!state.storageReady) return;
    while (pendingRecords.length > 0) {
      var rec = pendingRecords.shift();
      writeRecord(rec);
    }
  }

  function isValidRuntime(rt) {
    try {
      if (!rt) return false;
      var t = typeof rt;
      if (t !== 'function' && t !== 'object') return false;
      return !!rt.m && typeof rt.m === 'object';
    } catch (_) { return false; }
  }

  function getRuntime() {
    try {
      if (G.__stage222_p3 && G.__stage222_p3.rt && isValidRuntime(G.__stage222_p3.rt)) return G.__stage222_p3.rt;
    } catch (_) {}
    var req = null;
    try { if (typeof require === 'function') req = require; } catch (_) {}
    if (!req) { try { if (G && typeof G.require === 'function') req = G.require; } catch (_) {} }
    if (!req) return null;
    try { var rt = req('src/Unity/runtime.js'); if (isValidRuntime(rt)) return rt; } catch (_) {}
    try { var rt2 = req('../runtime.js'); if (isValidRuntime(rt2)) return rt2; } catch (_) {}
    return null;
  }

  function moduleOf(rt, id) {
    try { return rt(Number(id)); } catch (_) { return null; }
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
      var missing = [];
      var playerModule = moduleOf(rt, 27744); if (!playerModule) missing.push(27744);
      var cardModule = moduleOf(rt, 79572); if (!cardModule) missing.push(79572);
      var baseModule = moduleOf(rt, 12432); if (!baseModule) missing.push(12432);
      var algorithmModule = moduleOf(rt, 26701); if (!algorithmModule) missing.push(26701);
      var roundModule = moduleOf(rt, 65512); if (!roundModule) missing.push(65512);
      var trustModule = moduleOf(rt, 44288); if (!trustModule) missing.push(44288);
      var modeModule = moduleOf(rt, 74918); if (!modeModule) missing.push(74918);
      var sceneModule = moduleOf(rt, 10236); if (!sceneModule) missing.push(10236);
      if (missing.length > 0) {
        record.reason = 'required_module_missing';
        record.missingModules = missing;
        return record;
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
      record.totalBombCount = decision.totalBombCount;
      record.reason = decision.reason;
      return record;
    } catch (e) {
      record.reason = 'evaluation_error';
      record.error = errText(e);
      return record;
    }
  }

  function hookReqOrderClass(cls, rt) {
    try {
      if (typeof cls !== 'function' || !cls.prototype) return false;
      var proto = cls.prototype;
      var original = null;
      try { original = proto.ReqOrder; } catch (_) {}
      if (typeof original !== 'function') {
        if (!state.reqOrderMethodMissing) {
          state.reqOrderMethodMissing = true;
          var keys = [];
          try { keys = Object.getOwnPropertyNames(proto).slice(0, 24); } catch (_) {}
          setStage('req_order_method_missing', { protoKeys: keys });
        }
        return false;
      }
      if (original.__ddz_ai_enhance_wrapped) {
        state.hooked = true;
        var known = false;
        for (var wi = 0; wi < selfWrappedClasses.length; wi++) {
          if (selfWrappedClasses[wi] === cls) known = true;
        }
        if (!known && !state.alreadyInstalledLogged) {
          state.alreadyInstalledLogged = true;
          setStage('req_order_hook_already_installed', {});
        }
        return true;
      }
      var wrapped = function() {
        var args = Array.prototype.slice.call(arguments);
        var originalOrder = args.length > 0 ? args[0] : undefined;
        var finalOrder = originalOrder;
        if (originalOrder === 3) {
          var decision = null;
          try {
            decision = evaluateCurrentHand(rt);
          } catch (evalErr) {
            decision = { order: 3, reason: 'evaluation_error', error: errText(evalErr) };
          }
          try {
            var wanted = decision ? Number(decision.order) : NaN;
            if (Number.isFinite(wanted) && wanted > 3) {
              args[0] = wanted;
              finalOrder = wanted;
            }
          } catch (_) {}
          try {
            var record = {};
            if (decision) {
              for (var k in decision) {
                if (Object.prototype.hasOwnProperty.call(decision, k)) record[k] = decision[k];
              }
            }
            record.at = new Date().toISOString();
            record.originalOrder = originalOrder;
            record.finalOrder = finalOrder;
            record.reason = (decision && decision.reason) ? decision.reason : 'no_decision';
            appendLog(record);
            safeConsole('req_order_decided originalOrder=' + originalOrder + ' finalOrder=' + finalOrder
              + ' reason=' + record.reason
              + (record.score !== undefined ? ' score=' + record.score : ''));
          } catch (_) {}
        }
        return original.apply(this, args);
      };
      try { wrapped.__ddz_ai_enhance_wrapped = true; } catch (_) {}
      var assigned = false;
      try { proto.ReqOrder = wrapped; assigned = proto.ReqOrder === wrapped; } catch (_) { assigned = false; }
      if (!assigned) {
        try {
          Object.defineProperty(proto, 'ReqOrder', { value: wrapped, writable: true, configurable: true });
          assigned = proto.ReqOrder === wrapped;
        } catch (_) { assigned = false; }
      }
      if (!assigned) {
        state.lastError = 'req_order_assign_failed';
        return false;
      }
      selfWrappedClasses.push(cls);
      state.hooked = true;
      state.hookClass = '';
      try { state.hookClass = String(cls.name || ''); } catch (_) {}
      setStage('req_order_hook_installed', { hookClassName: state.hookClass });
      appendLog({ at: new Date().toISOString(), reason: 'hook_installed', hookClassName: state.hookClass, moduleId: MODULE_ID });
      return true;
    } catch (e) {
      state.lastError = 'hook_req_order_error:' + errText(e);
      return false;
    }
  }

  function tryHookFromExports(exp, rt) {
    if (!exp) return false;
    var cls = null;
    try { cls = exp.w; } catch (getterErr) {
      state.lastError = 'exports_w_getter_error:' + errText(getterErr);
      return false;
    }
    if (typeof cls !== 'function') {
      if (!state.exportsWMissing) {
        state.exportsWMissing = true;
        try { state.exportsKeys = Object.keys(exp).slice(0, 12); } catch (_) {}
        setStage('exports_w_missing', {});
      }
      return false;
    }
    state.serviceClassFound = true;
    var clsName = '';
    try { clsName = String(cls.name || ''); } catch (_) {}
    if (state.serviceClassName !== clsName) {
      state.serviceClassName = clsName;
      setStage('service_class_found', { serviceClassName: clsName });
    }
    return hookReqOrderClass(cls, rt);
  }

  function installFactory(rt) {
    try {
      if (!rt || !rt.m) return false;
      var originalFactory = null;
      try { originalFactory = rt.m[MODULE_ID]; } catch (_) {}
      if (typeof originalFactory !== 'function') {
        if (!state.moduleMissing) {
          state.moduleMissing = true;
          var mCount = 0;
          try { mCount = Object.keys(rt.m).length; } catch (_) {}
          setStage('module_58597_missing', { rtModuleCount: mCount });
        }
        return false;
      }
      if (!originalFactory.__ddz_ai_enhance_factory_wrapped) {
        var wrappedFactory = function(module, exports, req) {
          var ret = originalFactory.apply(this, arguments);
          try {
            var exp = (arguments.length > 1 && arguments[1]) ? arguments[1] : (module && module.exports);
            tryHookFromExports(exp, rt);
          } catch (e) {
            state.lastError = 'factory_wrap_error:' + errText(e);
          }
          return ret;
        };
        try { wrappedFactory.__ddz_ai_enhance_factory_wrapped = true; } catch (_) {}
        try {
          rt.m[MODULE_ID] = wrappedFactory;
        } catch (assignErr) {
          state.lastError = 'factory_assign_failed:' + errText(assignErr);
          return false;
        }
        state.factoryWrapped = true;
        if (!state.factoryWrappedLogged) {
          state.factoryWrappedLogged = true;
          setStage('factory_wrapped', {});
        }
      } else {
        state.factoryWrapped = true;
      }
      if (typeof rt === 'function') {
        try {
          var exp = rt(MODULE_ID);
          if (exp) tryHookFromExports(exp, rt);
        } catch (evalErr) {
          if (!state.moduleEvalDeferredLogged) {
            state.moduleEvalDeferredLogged = true;
            safeConsole('module_58597_eval_deferred ' + errText(evalErr));
          }
        }
      }
      return true;
    } catch (e) {
      state.lastError = 'install_factory_error:' + errText(e);
      return false;
    }
  }

  var modulePollStarted = false;
  var scanTicker = null;
  var lastScanModuleCount = -1;
  var scanRounds = 0;
  var SCAN_MAX_ROUNDS = 1800;
  var SCAN_MARKERS = [
    ['reqOrderService', ['ReqOrder', 'SendGameSOMsg']],
    ['maxOrderScore', ['GetPlayerMaxOrderScore']],
    ['clientTrust', ['ClientTrust']],
    ['is4PMode', ['Is4PMode']],
    ['playerData', ['GetPlayerDataByViewChair']],
    ['handCards', ['GetHandCards']],
    ['levelConst3', ['CARD_LEVEL_3']],
    ['levelNumber', ['LEVEL_NUMBER']],
    ['cardTypeFactory', ['CCardTypeFactory']],
    ['playModeByScene', ['GetPlayModeBySceneID']],
    ['smallJoker', ['CARD_LEVEL_SMALLJOKER']],
    ['getPlayingMethod', ['GetPlayingMethod']]
  ];

  function scanRuntimeModules(rt) {
    try {
      if (!rt || !rt.m) return;
      var keys;
      try { keys = Object.keys(rt.m || {}); } catch (_) { return; }
      var mCount = keys.length;
      if (mCount === lastScanModuleCount) return;
      lastScanModuleCount = mCount;
      scanRounds++;
      var found = {};
      for (var i = 0; i < keys.length; i++) {
        var id = keys[i];
        var f = null;
        try { f = rt.m[id]; } catch (_) { continue; }
        if (typeof f !== 'function') continue;
        var src = '';
        try { src = String(f); } catch (_) { continue; }
        for (var k = 0; k < SCAN_MARKERS.length; k++) {
          var marker = SCAN_MARKERS[k];
          var name = marker[0];
          if (found[name] && found[name].length >= 8) continue;
          var needles = marker[1];
          var all = true;
          for (var n = 0; n < needles.length; n++) {
            if (src.indexOf(needles[n]) < 0) { all = false; break; }
          }
          if (all) {
            if (!found[name]) found[name] = [];
            if (found[name].length < 8) found[name].push(Number(id));
          }
        }
      }
      state.discovered = found;
      state.moduleCount = mCount;
      state.scanRounds = scanRounds;
      if (found.reqOrderService && found.reqOrderService.length > 0 && !state.hooked) {
        for (var s = 0; s < found.reqOrderService.length; s++) {
          var sid = found.reqOrderService[s];
          try {
            var exp = rt(sid);
            var cls = exp && exp.w;
            if (typeof cls === 'function' && cls.prototype && typeof cls.prototype.ReqOrder === 'function') {
              state.reqOrderModuleId = sid;
              setStage('module_discovered', { reqOrderModuleId: sid, moduleCount: mCount });
              tryHookFromExports(exp, rt);
              break;
            }
          } catch (_) {}
        }
      }
      if (scanRounds <= 3 || scanRounds % 20 === 0) {
        safeConsole('module_scan round=' + scanRounds + ' m=' + mCount + ' ' + safeStringify(found));
      }
      writeStatus();
    } catch (e) {
      state.lastError = 'module_scan_error:' + errText(e);
    }
  }

  function startModuleScanner() {
    if (scanTicker || typeof setTimeout !== 'function') return;
    function tick() {
      scanTicker = null;
      if (runtimeRef) scanRuntimeModules(runtimeRef);
      if (state.hooked) return;
      if (scanRounds >= SCAN_MAX_ROUNDS) return;
      try { scanTicker = setTimeout(tick, 1000); } catch (_) {}
    }
    try { scanTicker = setTimeout(tick, 1000); } catch (_) {}
  }

  function startModulePoll() {
    if (modulePollStarted) return;
    modulePollStarted = true;
    if (typeof setTimeout !== 'function') return;
    var attempts = 0;
    function tick() {
      attempts++;
      if (state.hooked) return;
      try { if (runtimeRef) installFactory(runtimeRef); } catch (e) { state.lastError = 'module_poll_error:' + errText(e); }
      if (state.hooked) return;
      if (attempts >= MODULE_POLL_MAX) {
        if (!state.modulePollGaveUp) {
          state.modulePollGaveUp = true;
          setStage('module_poll_gave_up', { attempts: attempts });
        }
        return;
      }
      try { setTimeout(tick, 200); } catch (_) {}
    }
    try { setTimeout(tick, 200); } catch (_) {}
  }

  function installRuntime(rt) {
    if (!isValidRuntime(rt)) return false;
    runtimeRef = rt;
    if (!state.runtimeFound) {
      state.runtimeFound = true;
      var mCount = 0;
      var rtKeys = [];
      try {
        mCount = Object.keys(rt.m || {}).length;
        rtKeys = Object.keys(rt).slice(0, 16);
      } catch (_) {}
      state.rtModuleCount = mCount;
      setStage('runtime_found', { rtModuleCount: mCount, rtKeys: rtKeys });
    }
    installFactory(rt);
    startModuleScanner();
    if (state.hooked) return true;
    startModulePoll();
    return state.factoryWrapped;
  }

  function pollRuntime(remaining) {
    if (state.hooked) return;
    try {
      if (runtimeRef) {
        installFactory(runtimeRef);
        if (state.hooked) return;
      } else {
        var rt = getRuntime();
        if (rt) {
          installRuntime(rt);
          if (state.hooked) return;
        }
      }
    } catch (e) {
      state.lastError = 'poll_runtime_error:' + errText(e);
    }
    if (remaining <= 0) {
      if (!state.runtimeFound && !state.runtimeNotFoundLogged) {
        state.runtimeNotFoundLogged = true;
        setStage('runtime_not_found', {});
      }
      return;
    }
    if (!state.runtimeFound && (remaining === RUNTIME_POLL_MAX || remaining % 50 === 0)) {
      safeConsole('runtime_not_found attempt=' + (RUNTIME_POLL_MAX - remaining + 1));
    }
    if (typeof setTimeout === 'function') {
      try { setTimeout(function() { pollRuntime(remaining - 1); }, 100); } catch (_) {}
    }
  }

  setStage('prelude_started', {});
  initStorage();
  if (!state.storageReady) scheduleStorageRetry();
  startCocosProbe();
  pollRuntime(RUNTIME_POLL_MAX);
})();
