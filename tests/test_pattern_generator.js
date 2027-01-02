'use strict';
const assert = require('assert');
const P = require('../src/pattern_generator');

class CardSet {
  constructor(numbers, type, strength) {
    if (numbers instanceof CardSet) {
      type = type === undefined ? numbers.type : type;
      strength = strength === undefined ? numbers.strength : strength;
      numbers = numbers.cards.map((card) => card.Number());
    }
    this.cards = (numbers || []).map((n) => ({ Number: () => n }));
    this.type = Number(type) || 0;
    this.strength = Number(strength) || 0;
  }
  Size() { return this.cards.length; }
  la(i) { return this.cards[i]; }
  Sb() { return this.type; }
  bc() { return this.strength; }
}
class NativeList {
  constructor() { this.items = []; }
  size() { return this.items.length; }
  la(i) { return this.items[i]; }
  Xa(value) { this.items.push(value); }
  clear() { this.items.length = 0; }
  dispose() {}
}
const hand = new CardSet([3, 3, 4, 4, 5, 6]);
const lead = new CardSet([3, 3], 2, 1);
const response = new CardSet([4, 4], 2, 2);
const original = new CardSet([3], 1, 1);
let lastTargetSize = -1;
let nuhCalls = 0;
const g = {
  Wo: CardSet,
  Vx: NativeList,
  JG: function () {
    this.Nuh = (target, source, out) => {
      nuhCalls++;
      lastTargetSize = target.Size();
      const moves = target.Size() > 0 ? [response] : [lead, original];
      moves.forEach((move) => out.Xa(new CardSet(move)));
      return 0;
    };
  },
  MH(arg, out) { out.push(new CardSet(lead)); return true; },
  Ltc(arg, out) { out.push(new CardSet(response)); },
  S: { Xb: { spa: () => false } }
};
const proxy = { ns: new CardSet([]) };
{
  const result = P.collect(g, proxy, hand, true, null, original, 32);
  assert.ok(result.candidates.length >= 2);
  assert.strictEqual(result.metrics.sourceCounts.native_JG_Nuh, 2);
  assert.strictEqual(result.candidates[0].source, 'native_mIc');
  assert.ok(result.candidates.some((x) => x.sources.includes('native_JG_Nuh')));
  assert.ok(result.metrics.duplicateCount >= 1, 'same card subset from multiple sources must be deduplicated');
  assert.strictEqual(lastTargetSize, 0, 'lead enumeration uses an empty target set');
}
{
  const result = P.collect(g, proxy, hand, false, new CardSet([3, 3], 2, 1), null, 32);
  assert.strictEqual(lastTargetSize, 2, 'follow enumeration uses the actual target play');
  assert.ok(result.candidates.some((x) => x.sources.includes('native_Ltc')));
  assert.ok(result.candidates.some((x) => x.sources.includes('native_JG_Nuh')));
}
{
  const result = P.collect(g, proxy, hand, true, null, null, 32);
  assert.ok(result.candidates.length <= 32);
}
assert.ok(nuhCalls >= 3);
console.log('Native pattern generator tests passed');
