"""1D speed check of the course with the game's tuning (stick held, running or rolling).

Same rules as AC_MomentumMovement: gravity along the slope x SlopeGravityMultiplier downhill / UphillSlopeMultiplier
uphill; above MaxRunSpeed the extra speed fades at OverspeedDecay; below it the stick accelerates at Acceleration.
Run: python simulate_course.py [running|rolling]
"""
import math, sys
import numpy as np
import course

G = 980 * 1.75 / 100          # m/s^2 (GravityScale 1.75)
PROFILES = {
    "running": dict(down=2.5, up=0.8, decay=3.0, accel=12.0, max_run=15.0),
    "rolling": dict(down=3.0, up=1.0, decay=3.0, accel=3.0, max_run=15.0),
}


def simulate(mode="running", v0=15.0):
    p = PROFILES[mode]
    u, v, s, hd, curv = course.centreline()
    h = course.height_profile(s, s[-1])
    slope = np.gradient(h, s)                       # dh/ds
    speeds = np.zeros_like(s)
    vel = v0
    for i in range(len(s)):
        ang = math.atan(slope[i])
        downhill = slope[i] < 0
        a = -G * math.sin(ang) * (p["down"] if downhill else p["up"])
        a += p["accel"] if vel < p["max_run"] else -p["decay"]
        ds = s[1] - s[0]
        vel = math.sqrt(max(vel * vel + 2 * a * ds, 0.0))
        vel = min(vel, 60.0)                         # TopSpeed 6000 cm/s
        speeds[i] = vel
    return s, h, speeds


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "running"
    s, h, v = simulate(mode)
    print(f"course length {s[-1]:.0f} m, drop {h[0]:.0f} -> {h[-1]:.0f} m, mode {mode}")
    after_drop = s > 250
    print(f"min speed after the drop-in: {v[after_drop].min() * 100:.0f} cm/s at s={s[after_drop][v[after_drop].argmin()]:.0f} m")
    print(f"max speed: {v.max() * 100:.0f} cm/s")
    for f in np.linspace(0, 1, 41):
        i = min(int(f * (len(s) - 1)), len(s) - 1)
        print(f"  s={s[i]:6.0f} m  h={h[i]:6.1f} m  slope={math.degrees(math.atan(np.gradient(h, s)[i])):6.1f} deg  speed={v[i] * 100:5.0f} cm/s")



