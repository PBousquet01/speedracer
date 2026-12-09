"""Compare player strategies on the course with a given tuning: does skill pay off?

  always_run   : stick held, never rolls
  always_roll  : rolls the whole way
  skilled      : rolls on the way down, stands up (runs) on the way up
Run: python simulate_strategies.py
"""
import math
import numpy as np
import course

G = 980 * 1.75 / 100      # m/s^2
TOP = 75.0                # m/s (TopSpeed)

# Tuning under test (m/s^2 for decay / accel, multipliers on gravity along the slope)
RUN = dict(down=2.5, up=0.6, decay=3.0, accel=12.0, max_run=15.0, friction=0.0)    # DA_MovementProfile_Default
ROLL = dict(down=2.0, up=2.0, decay=1.0, accel=0.0, max_run=15.0, friction=0.0)    # DA_MovementProfile_Rolling


def run(strategy):
    u, v, s, hd, curv = course.centreline()
    h = course.height_profile(s, s[-1])
    slope = np.gradient(h, s)
    vel, out = 15.0, []
    for i in range(len(s)):
        down = slope[i] < 0
        p = RUN if strategy == "always_run" else ROLL if strategy == "always_roll" else (ROLL if down else RUN)
        a = -G * math.sin(math.atan(slope[i])) * (p["down"] if down else p["up"])
        if vel < p["max_run"]:
            a += p["accel"]
        else:
            a -= p["decay"]
        vel = min(math.sqrt(max(vel * vel + 2 * a * (s[1] - s[0]), 1.0)), TOP)
        out.append(vel)
    return s, np.array(out)


if __name__ == "__main__":
    for strat in ("always_run", "always_roll", "skilled"):
        s, v = run(strat)
        m = s > 250
        t = np.sum(np.diff(s) / v[1:])
        print(f"{strat:12} time {t:5.1f} s   min {v[m].min() * 100:5.0f}   median {np.median(v[m]) * 100:5.0f}   "
              f"end {v[-1] * 100:5.0f} cm/s   at top speed {100 * np.mean(v[m] > TOP - 0.5):3.0f} %")

