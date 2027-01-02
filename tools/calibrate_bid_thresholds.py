#!/usr/bin/env python3
"""Reproducible random-hand frequency check for the v1 four-player heuristic.

Model: two standard decks (8 copies of each ordinary rank, 2 copies of each joker),
25-card pre-bid hand. Frequencies are trigger rates, not win probabilities.
"""
import argparse
import json
import random


def score(counts):
    value = 0.0
    for count in counts[:13]:
        if count >= 4:
            value += 3.2 + (1.6 + 0.25 * (count - 5) if count >= 5 else 0.0)
        elif count == 3:
            value += 1.0
        elif count == 2:
            value += 0.45
        elif count == 1:
            value -= 0.3
    small, big = counts[13], counts[14]
    twos, aces, kings, queens = counts[12], counts[11], counts[10], counts[9]
    value += big * 2.5 + small * 1.8 + twos * 1.25 + aces * 0.8 + kings * 0.5 + queens * 0.25
    if small >= 2 and big >= 2:
        value += 6.0
    if twos >= 4:
        value += 1.8
    run = 0
    for count in counts[:13]:
        run = run + 1 if count >= 1 else 0
        if run == 5:
            value += 0.45
            run = 0
    return value


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--samples', type=int, default=300000)
    ap.add_argument('--seed', type=int, default=2401)
    ap.add_argument('--hand-size', type=int, default=25)
    args = ap.parse_args()
    deck = [rank for rank in range(13) for _ in range(8)] + [13] * 2 + [14] * 2
    rng = random.Random(args.seed)
    thresholds = (18.5, 20.8, 23.2)
    hits = [0, 0, 0]
    bomb_hits = 0
    for _ in range(args.samples):
        hand = rng.sample(deck, args.hand_size)
        counts = [hand.count(rank) for rank in range(15)]
        value = score(counts) * (25.0 / args.hand_size)
        for i, threshold in enumerate(thresholds):
            if value >= threshold:
                hits[i] += 1
        bombs = sum(1 for c in counts[:13] if c >= 4)
        long_bombs = sum(1 for c in counts[:13] if c >= 5)
        four_joker = counts[13] >= 2 and counts[14] >= 2
        total_bombs = bombs + (1 if four_joker else 0)
        if total_bombs >= 5 or (total_bombs >= 4 and long_bombs >= 1):
            bomb_hits += 1
    result = {
        'model': 'two_decks_108_cards_25_card_prebid_hand',
        'samples': args.samples,
        'seed': args.seed,
        'thresholds': list(thresholds),
        'trigger_rates': [round(x / args.samples, 6) for x in hits],
        'bomb_rule': '5 bombs, or 4 bombs with at least one 5..8-card bomb; four-joker bomb counts as one bomb',
        'bomb_rule_trigger_rate': round(bomb_hits / args.samples, 6),
        'warning': 'trigger frequencies only; not win probabilities or real-match performance'
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
