'use strict';
const assert = require('assert');
const {evaluateFourPlayerBid, DEFAULT_CONFIG} = require('../src/bid_evaluator');
const levels = {normal:Array.from({length:13},(_,i)=>i+1),smallJoker:14,bigJoker:15,two:13,ace:12,king:11,queen:10};
const weak = Array(16).fill(0);
for (let i=1;i<=8;i++) weak[i]=3;
weak[9]=1;
assert.strictEqual(evaluateFourPlayerBid({counts:weak,levels,handSize:25,currentMaxOrder:3,playingMethod:7}).order,3);
const strong=Array(16).fill(0);
strong[13]=4; strong[12]=3; strong[11]=4; strong[10]=2;
strong[14]=2; strong[15]=2; strong[9]=2; strong[8]=2; strong[7]=2; strong[6]=2;
const decision=evaluateFourPlayerBid({counts:strong,levels,handSize:25,currentMaxOrder:3,playingMethod:7});
assert.strictEqual(decision.order,6);
assert.strictEqual(decision.fourJokerBomb,true);
assert.strictEqual(decision.bombCount,2);
assert.strictEqual(evaluateFourPlayerBid({counts:strong,levels,handSize:25,currentMaxOrder:5,playingMethod:7}).order,6);
assert.strictEqual(evaluateFourPlayerBid({counts:strong,levels,handSize:25,currentMaxOrder:6,playingMethod:7}).order,3);
assert.strictEqual(evaluateFourPlayerBid({counts:strong,levels,handSize:25,currentMaxOrder:3,playingMethod:6}).order,3);
assert.strictEqual(evaluateFourPlayerBid({counts:strong,levels,handSize:12,currentMaxOrder:3,playingMethod:7}).reason,'invalid_hand');

function shiftCounts(pyCounts) {
  const result = Array(16).fill(0);
  for (let i=0;i<15;i++) result[i+1]=pyCounts[i];
  return result;
}
const onePoint=shiftCounts([2,2,1,0,1,2,2,2,3,2,2,1,4,0,1]);
assert.strictEqual(evaluateFourPlayerBid({counts:onePoint,levels,handSize:25,currentMaxOrder:3,playingMethod:7}).order,4);
const twoPoint=shiftCounts([0,1,2,3,2,1,4,3,1,1,1,0,5,1,0]);
assert.strictEqual(evaluateFourPlayerBid({counts:twoPoint,levels,handSize:25,currentMaxOrder:3,playingMethod:7}).order,5);
const threePoint=shiftCounts([1,0,1,1,2,2,2,1,2,1,3,4,5,0,0]);
assert.strictEqual(evaluateFourPlayerBid({counts:threePoint,levels,handSize:25,currentMaxOrder:3,playingMethod:7}).order,6);

assert.strictEqual(DEFAULT_CONFIG.targetPlayingMethod,7);
console.log('Bid evaluator tests passed');
