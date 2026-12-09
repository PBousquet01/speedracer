"""Plan big jumps over medium crests: ramp at the bottom before the crest, aimed at the crest's far side.
For each crest and a few ramp sizes, report whether the flight clears the crest top and lands on its descent."""
import math, os, sys
import numpy as np
import levelkit as L
import plan_big_jump as P
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "terrain"))
import course as C
import simulate_strategies as S

LENGTH = P.PTS[-1]["s_m"]
s_sim, v_sim = S.run("skilled")
CRESTS = [(0.28, 60, 14), (0.60, 60, 15), (0.86, 60, 14)]

for c, w, hgt in CRESTS:
    sc = c * LENGTH
    print(f"=== crest at s={sc:.0f} m (height {hgt} m, half-width {w} m)")
    for back, length, rise in ((w + 15, 1500, 200), (w + 15, 1500, 300), (w + 25, 2000, 300), (w + 10, 1200, 200)):
        s0 = sc - back
        v = float(np.interp(s0, s_sim, v_sim)) * 100 * 0.8        # 80 % of the simulated skilled speed: game is a bit slower
        x0, y0, _ = P.at(s0)
        ax, ay, _ = P.at(sc + 0.5 * w)
        hd = math.atan2(ay - y0, ax - x0)
        gz = lambda d: L.ground_z(x0 + math.cos(hd) * d, y0 + math.sin(hd) * d)
        start_slope = math.atan2(gz(100) - gz(0), 100)
        launch = math.degrees(2 * math.atan2(gz(length) + rise - (gz(0) - 20), length) - start_slope)   # as levelkit.ramp
        lip, rows = P.plan(s0, length, rise, v, launch, aim_s=sc + 0.5 * w)
        t, d, above, s_land, off = rows[-1]
        min_clear = min(r[2] for r in rows[5:-3]) if len(rows) > 8 else 0
        on_descent = sc < s_land < sc + w
        print(f"  launch {launch:4.1f} deg, ramp at s={s0:5.0f} len {length / 100:.0f} m rise {rise / 100:.0f} m, arrive {v:5.0f} cm/s -> flight {d:4.0f} m, "
              f"lands s={s_land:5.0f} ({'on the descent' if on_descent else 'NOT on the descent'}), off-line {off:4.1f} m, "
              f"lowest clearance {min_clear / 100:5.1f} m")

