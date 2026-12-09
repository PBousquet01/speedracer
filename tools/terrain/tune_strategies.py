"""Small grid search over roll/run tuning: we want skill to pay off without living at top speed.
Prints the best candidates: skilled clearly faster than always_roll, always_run slowest, little time at top speed."""
import itertools
import numpy as np
import simulate_strategies as S

results = []
for roll_up, roll_decay, run_down, roll_down in itertools.product((1.5, 2.0, 2.5, 3.0), (0.5, 1.0, 1.5), (1.5, 2.0, 2.5), (2.5, 3.0)):
    S.ROLL.update(up=roll_up, decay=roll_decay, down=roll_down)
    S.RUN.update(down=run_down, up=0.6, decay=3.0)
    times, tops, mins = {}, {}, {}
    for strat in ("always_run", "always_roll", "skilled"):
        s, v = S.run(strat)
        m = s > 250
        times[strat] = float(np.sum(np.diff(s) / v[1:]))
        tops[strat] = float(np.mean(v[m] > S.TOP - 0.5))
        mins[strat] = float(v[m].min())
    gain = times["always_roll"] / times["skilled"] - 1          # how much faster the skilled player is
    ok = times["always_run"] > times["always_roll"] > times["skilled"] and tops["skilled"] < 0.2
    results.append((ok, gain, roll_up, roll_decay, run_down, roll_down, times, tops, mins))

results.sort(key=lambda r: (r[0], r[1]), reverse=True)
for ok, gain, ru, rd, rnd, rld, t, tp, mn in results[:6]:
    print(f"ok={ok} skilled {gain * 100:4.1f}% faster than always_roll | roll up {ru} decay {rd} down {rld} | run down {rnd} | "
          f"times run {t['always_run']:.0f}s roll {t['always_roll']:.0f}s skilled {t['skilled']:.0f}s | "
          f"skilled top {tp['skilled'] * 100:.0f}% min {mn['skilled'] * 100:.0f} | run min {mn['always_run'] * 100:.0f}")
