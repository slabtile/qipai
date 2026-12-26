'use strict';

// Source-aligned reference port of FinderFour from
// mini_game/src/Unity/ModuleCardAlgorithm/game.js (around lines 15874, 17787-17920).
// It models observable Finder behavior on RecoveredCardSet; it is not a native
// C++/WASM replacement. See FINDER_FOUR.md for source-derived branch notes.

const { RecoveredCardSet } = require('./card_model_reference');

const FinderFourFlag = Object.freeze({
  FOUR: 1,
  PLUS_TWO_SINGLE: 2,
  PLUS_TWO_TUPLE: 4,
  PLUS_THREE_SINGLE: 8,
  ALL: -1,
});

const CARD_TYPE = Object.freeze({
  FOUR_PLUS_THREE_SINGLE: 12,
  FOUR_PLUS_TWO_SINGLE: 13,
  FOUR_PLUS_TWO_TUPLE: 14,
  FOUR: 15,
});

const DEFAULT_JOKER_LEVELS = [14, 15];
const DEFAULT_MAX_SELECT_LEVEL = 14; // CARD_LEVEL_SMALLJOKER (r.L$) in ModuleCardAlgorithmBase

function levelCounts(set) {
  return set.getLevelTuple().counts;
}

function countJokers(set) {
  // CCardHelp::HaveKingBoom compares the original card Number() to the two
  // joker constants (mI / TY), not the effective Level().
  return set.cards.reduce((n, card) => n + ([14, 15].includes(card.numberValue()) ? 1 : 0), 0);
}

// CCardHelp::HaveKingBoom. The 4P and Guandan modes need four joker cards;
// other modes require the ordinary two-joker pair.
function haveKingBoom(hand, playingMethod = 0) {
  const count = countJokers(hand);
  if (playingMethod === 7 || playingMethod === 13) {
    return hand.size() >= 4 && count >= 4;
  }
  return hand.size() >= 2 && count >= 2;
}

function collectRank(hand, rank, count) {
  const result = new RecoveredCardSet();
  const first = hand.cards.find(card => card.level() === Number(rank));
  if (!first) return result;
  hand.getCards(first.numberValue(), count, result);
  return result;
}

function cloneAllAs(hand, cardType, maxLevel) {
  const result = new RecoveredCardSet();
  result.setCards(hand);
  result.setCardTypeAndMaxLevel(cardType, maxLevel);
  result.sortByLevel();
  return result;
}

// Count the sets emitted by CCardHelp::FindBooms for the active playing
// method. FinderFour's 8-card branch only checks whether this result has two
// entries, so this helper models the emitted-set count rather than card strength.
// Method ids and dispatch branches are read from ModuleCardAlgorithm/game.js.
function countFindBoomSets(hand, playingMethod = 0) {
  const counts = levelCounts(hand);
  const ranks = Array.from({ length: 16 }, (_, index) => index + 1);
  const groupCount = predicate => ranks.reduce((n, level) => n + (predicate(counts[level] ?? 0, level) ? 1 : 0), 0);
  const small = counts[14] ?? 0;
  const big = counts[15] ?? 0;

  // 7: four-player; 13: Guandan. Both emit rank groups of size >=4,
  // then one four-joker bomb only when each joker rank appears at least twice.
  if (playingMethod === 7 || playingMethod === 13) {
    return groupCount(count => count >= 4) + (small > 1 && big > 1 ? 1 : 0);
  }

  // 3: 2v2 emits each rank group of size >=4 and one joker bomb only when
  // the combined joker count is exactly 2, 3, or 4.
  if (playingMethod === 3) {
    const jokerTotal = small + big;
    return groupCount(count => count >= 4) + ([2, 3, 4].includes(jokerTotal) ? 1 : 0);
  }

  // 10 / 22: despair modes count every rank group of at least three;
  // a two-joker bomb is formed from one of each joker when that rank has <3.
  if (playingMethod === 10 || playingMethod === 22) {
    return groupCount(count => count >= 3)
      + (small > 0 && small < 3 && big > 0 && big < 3 ? 1 : 0);
  }

  // 9 / 12: bomb-card modes first emit one combined bomb-card set, then
  // remove those cards and search the remaining hand using base rules.
  if (playingMethod === 9 || playingMethod === 12) {
    const remaining = new Array(counts.length).fill(0);
    let hasBombCards = false;
    for (const card of hand.cards) {
      if (card.isBombCard) hasBombCards = true;
      else remaining[card.level()] = (remaining[card.level()] ?? 0) + 1;
    }
    const nonBombRanks = Array.from({ length: 16 }, (_, index) => index + 1);
    let total = hasBombCards ? 1 : 0;
    total += nonBombRanks.reduce((n, level) => n + (remaining[level] === 4 ? 1 : 0), 0);
    total += (remaining[14] > 0 && remaining[14] !== 4
      && remaining[15] > 0 && remaining[15] !== 4) ? 1 : 0;
    return total;
  }

  // 24: five-player modes emit rank bombs >=4 and joker subsets of sizes
  // 2 through min(total jokers, 6), i.e. one entry for each such size.
  if (playingMethod === 24) {
    const jokerTotal = small + big;
    return groupCount(count => count >= 4) + Math.max(0, Math.min(jokerTotal, 6) - 1);
  }

  // Default FindBoomsBase: each exact four-of-a-kind is one bomb; otherwise
  // one card from each joker rank is combined into a two-joker bomb.
  let total = groupCount(count => count === 4);
  if (small > 0 && small !== 4 && big > 0 && big !== 4) total += 1;
  return total;
}

class RecoveredFinderFour {
  constructor({
    finderName = 17,
    flags = FinderFourFlag.ALL,
    forceableTypes = null,
    playingMethod = 0,
    cardRuleType = 0,
    maxSelectLevel = DEFAULT_MAX_SELECT_LEVEL,
  } = {}) {
    this.finderName = Number(finderName);
    this.m_nCardTypeFlag = Number(flags);
    this.forceableTypes = forceableTypes;
    this.playingMethod = Number(playingMethod);
    this.cardRuleType = Number(cardRuleType);
    this.maxSelectLevel = Number(maxSelectLevel);
  }

  getFinderName() { return this.finderName; }
  setCardTypeFlag(flags) { this.m_nCardTypeFlag = Number(flags); }
  checkForceable(cardType) {
    if (this.forceableTypes === 'all') return true;
    if (Array.isArray(this.forceableTypes)) return this.forceableTypes.includes(Number(cardType));
    return false;
  }

  // FinderFour::SmartFindCardTypeWithDirect.
  smartFindCardTypeWithDirect(hand, anchor, _direction = 0, output = []) {
    if (!hand || hand.size() < 4 || !anchor) return false;
    const counts = levelCounts(hand);
    const anchorLevel = anchor.level();
    if (counts[anchorLevel] !== 4) return false;

    // The native direct path does not validate GetCards()'s returned size here;
    // it emits the set once the level-tuple bucket itself equals four.
    const candidate = collectRank(hand, anchorLevel, 4);
    candidate.setCardTypeAndMaxLevel(CARD_TYPE.FOUR, anchorLevel);

    const distinct = counts.reduce((n, count) => n + (count > 0 ? 1 : 0), 0);
    if (distinct > 1) {
      const kingBoom = haveKingBoom(hand, this.playingMethod);
      // Keep the original nested condition / dangling-else behavior:
      // no king boom in a 6-card hand enables 4+2 singles;
      // no king boom in a 7-card hand enables 4+3 singles.
      if (hand.size() !== 6 || kingBoom) {
        if (hand.size() !== 7 || kingBoom) {
          if (hand.size() === 8 && this.cardRuleType === 0
            && (this.m_nCardTypeFlag & FinderFourFlag.PLUS_TWO_TUPLE)) {
            if (countFindBoomSets(hand, this.playingMethod) === 2) {
              candidate.setCards(hand);
              candidate.setCardTypeAndMaxLevel(CARD_TYPE.FOUR_PLUS_TWO_TUPLE, hand.get(0).level());
            } else if (distinct === 3) {
              const hasOtherPair = counts.some((count, rank) => rank !== anchorLevel
                && rank >= 1 && rank < 14 && count === 2);
              if (hasOtherPair) {
                candidate.setCards(hand);
                candidate.setCardTypeAndMaxLevel(CARD_TYPE.FOUR_PLUS_TWO_TUPLE, anchorLevel);
              }
            }
          }
        } else if (this.m_nCardTypeFlag & FinderFourFlag.PLUS_THREE_SINGLE) {
          candidate.setCards(hand);
          candidate.setCardTypeAndMaxLevel(CARD_TYPE.FOUR_PLUS_THREE_SINGLE, anchorLevel);
        }
      } else if (this.m_nCardTypeFlag & FinderFourFlag.PLUS_TWO_SINGLE) {
        candidate.setCards(hand);
        candidate.setCardTypeAndMaxLevel(CARD_TYPE.FOUR_PLUS_TWO_SINGLE, anchorLevel);
      }
    }

    candidate.sortByLevel();
    output.push(candidate);
    return true;
  }

  // FinderFour::SmartFindCardTypeWithSelect. The source uses the first
  // selected card's level and expands it to the complete same-rank group.
  smartFindCardTypeWithSelect(hand, selected, output = [], _reserved = 0) {
    if (!hand || !selected || hand.size() < 4 || selected.size() < 1) return false;
    const counts = levelCounts(hand);
    const selectedCounts = levelCounts(selected);
    const level = selected.get(0).level();
    const selectedDistinct = selectedCounts.reduce((n, count) => n + (count > 0 ? 1 : 0), 0);
    if ((counts[level] ?? 0) < 4 || selectedDistinct > 1 || level >= this.maxSelectLevel) return false;

    const candidate = collectRank(hand, level, counts[level]);
    if (candidate.size() < 4) return false;
    candidate.sortByLevel();
    candidate.setCardTypeAndMaxLevel(CARD_TYPE.FOUR, candidate.get(0).level());
    output.push(candidate);
    return true;
  }

  // The native FinderFour deliberately has no ForceDirect implementation.
  smartFindCardTypeForceDirect(_hand, _target, _anchor, _direction = 0, _output = []) {
    return false;
  }

  // FinderFour::SmartFindCardTypeForceSelect.
  smartFindCardTypeForceSelect(hand, selected, target, output = []) {
    if (!hand || !selected || !target || hand.size() < 2 || selected.size() < 1) return false;
    const counts = levelCounts(hand);
    const selectedCounts = levelCounts(selected);
    const level = selected.get(0).level();
    const selectedDistinct = selectedCounts.reduce((n, count) => n + (count > 0 ? 1 : 0), 0);
    if (selectedDistinct > 1 || level > this.maxSelectLevel || counts[level] !== 4) return false;
    if (target.cardTypeValue() === CARD_TYPE.FOUR && level < target.maxLevelValue()) return false;

    const candidate = collectRank(hand, level, 4);
    if (candidate.size() !== 4) return false;
    candidate.setCardTypeAndMaxLevel(CARD_TYPE.FOUR, level);
    candidate.sortByLevel();
    output.push(candidate);
    return true;
  }
}

class RecoveredFinderFourNormal extends RecoveredFinderFour {
  constructor(options = {}) {
    super({
      finderName: 18,
      flags: FinderFourFlag.PLUS_TWO_SINGLE | FinderFourFlag.PLUS_TWO_TUPLE,
      forceableTypes: 'all',
      ...options,
    });
  }
}

class RecoveredFinderFourRunFast extends RecoveredFinderFour {
  constructor(options = {}) {
    super({
      finderName: 19,
      flags: FinderFourFlag.FOUR | FinderFourFlag.PLUS_THREE_SINGLE,
      forceableTypes: [CARD_TYPE.FOUR, CARD_TYPE.FOUR_PLUS_THREE_SINGLE],
      ...options,
    });
  }
}

class RecoveredFinderFour4P extends RecoveredFinderFour {
  constructor(options = {}) {
    super({
      finderName: 20,
      flags: FinderFourFlag.FOUR,
      forceableTypes: [CARD_TYPE.FOUR],
      ...options,
    });
  }
}

module.exports = {
  FinderFourFlag,
  FinderFourCardType: CARD_TYPE,
  RecoveredFinderFour,
  RecoveredFinderFourNormal,
  RecoveredFinderFourRunFast,
  RecoveredFinderFour4P,
  haveKingBoom,
  countFindBoomSets,
  CARD_TYPE_FOUR_BOMB: CARD_TYPE.FOUR,
  CARD_TYPE_FOUR_PLUS_TWO_SINGLE: CARD_TYPE.FOUR_PLUS_TWO_SINGLE,
  CARD_TYPE_FOUR_PLUS_TWO_TUPLE: CARD_TYPE.FOUR_PLUS_TWO_TUPLE,
  CARD_TYPE_FOUR_PLUS_THREE_SINGLE: CARD_TYPE.FOUR_PLUS_THREE_SINGLE,
};