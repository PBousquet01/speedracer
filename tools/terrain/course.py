"""The flow course of L_OpenWorld, described as data: a centreline (map fractions) and a height profile.

Used by make_course_heightmap.py (terrain), simulate_course.py (speed check) and the level scripts (placing
objects along the course). Change the course here, nowhere else.

Coordinates: u = east, v = south, 0..1 over the 2016 m map. Heights in metres.
"""
import math
import numpy as np

MAP_M = 2016.0

# Centreline control points (u, v). Catmull-Rom spline through them.
# Start on the NW summit, snake down with wide banked turns, finish in the SE bowl.
CONTROL = [
    (0.14, 0.14), (0.30, 0.12), (0.46, 0.18), (0.52, 0.32),
    (0.42, 0.44), (0.30, 0.52), (0.30, 0.68), (0.44, 0.78),
    (0.62, 0.76), (0.76, 0.66), (0.84, 0.78),
]

# Cross-section (metres)
FLOOR_HALF = 18.0      # flat-ish running surface, half width
WALL_END = 32.0        # the U-shaped walls rise between FLOOR_HALF and WALL_END
WALL_HEIGHT = 9.0      # wall height at WALL_END (side walls you can ride)
BANK_PER_CURV = 900.0  # banking: outer side raised by curvature * this (m), capped below
BANK_MAX = 6.0


def _catmull(points, samples_per_seg=400):
    p = [points[0]] + points + [points[-1]]
    out = []
    for i in range(1, len(p) - 2):
        p0, p1, p2, p3 = (np.array(p[j]) for j in (i - 1, i, i + 1, i + 2))
        for t in np.linspace(0, 1, samples_per_seg, endpoint=False):
            t2, t3 = t * t, t * t * t
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3))
    out.append(np.array(points[-1]))
    return np.array(out)


def centreline(step_m=1.0):
    """Points along the course every `step_m` metres: arrays u, v, s (metres), heading (rad), curvature (1/m)."""
    raw = _catmull(CONTROL) * MAP_M
    seg = np.hypot(*np.diff(raw, axis=0).T)
    s_raw = np.concatenate([[0], np.cumsum(seg)])
    s = np.arange(0, s_raw[-1], step_m)
    x = np.interp(s, s_raw, raw[:, 0]); y = np.interp(s, s_raw, raw[:, 1])
    hd = np.unwrap(np.arctan2(np.gradient(y), np.gradient(x)))
    curv = np.gradient(hd) / step_m
    k = np.ones(31) / 31
    curv = np.convolve(curv, k, mode="same")
    return x / MAP_M, y / MAP_M, s, hd, curv


def _smooth_bump(s, centre, width, height):
    """Raised-cosine bump: smooth (no crease) both up and down."""
    t = np.clip((s - centre) / width, -1, 1)
    return height * 0.5 * (1 + np.cos(math.pi * t))


# Hills ("cliffs"): (centre as a fraction of the course length, half-width m, height m). Also read by the jump planner.
HILLS = ((0.12, 60, 12), (0.20, 80, 26), (0.28, 60, 14), (0.36, 70, 18), (0.44, 90, 32),
         (0.60, 60, 15), (0.68, 70, 20), (0.76, 100, 30), (0.86, 60, 14))


def height_profile(s, length):
    """Course floor height (m) along s. Built from smooth pieces only (no creases)."""
    f = s / length
    # overall descent 130 m -> 0 m: steep drop-in, then a gentle but steady fall
    base = 130 - 70 * (1 - np.exp(-np.clip(s - 40, 0, None) / 90)) - 60 * f
    base = np.where(s < 40, 130, base)
    h = base.copy()
    # "cliffs": smooth crests you run up and over at speed, about every 250 m (each one paid for by the descent
    # before it). Sizes vary so the rhythm isn't monotonous; the three big ones are the landmark climbs.
    for c, w, hgt in HILLS:
        h += _smooth_bump(s, c * length, w, hgt)
    # pump waves: small rollers on a steady descent
    pump = (f > 0.50) & (f < 0.56)
    h += np.where(pump, 2.5 * np.sin((s - 0.50 * length) * 2 * math.pi / 55), 0)
    # finish: flatten into the bowl
    h = np.where(f > 0.94, h[np.searchsorted(f, 0.94)] * (1 - (f - 0.94) / 0.06) ** 2, h)
    k = np.ones(25) / 25
    return np.convolve(np.pad(h, 12, mode="edge"), k, mode="valid")

