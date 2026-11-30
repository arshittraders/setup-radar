"""Episode plan: python3 snake/plan.py SEED EPISODE -> JSON (10 rounds; seeds, twist on/off, durations)."""
import sys, json, random
seed, ep = int(sys.argv[1]), int(sys.argv[2]); R = random.Random(seed)
rounds = []
for i in range(10):
    tw = (i == 9) or R.random() < 0.35
    rounds.append({'i': i, 'seed': seed * 10 + i, 'twist': tw, 'dur': round(R.uniform(36, 42), 1)})
print(json.dumps({'seed': seed, 'episode': ep, 'rounds': rounds}))
