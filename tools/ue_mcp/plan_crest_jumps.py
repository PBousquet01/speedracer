"""Plan one launch-ramp jump over every hill of the course (tools/terrain/course.py), so the runner clears the hill
and lands on its FAR DESCENT, keeping its speed.

Each jump = a curved ramp in the valley before the hill + a BP_LaunchRamp trigger at its lip that sets the
take-off exactly (LaunchSpeed along the ramp's yaw, tilted up by LaunchAngleDeg). Because the take-off is fixed,
the flight is predictable and can be planned here, on the real terrain (heightmap), along the straight flight line.

Hills are planned in course order; a ramp never starts on the previous jump's landing.
Search per hill: ramp start s0 (in the valley / foot of the climb), aim point on the descent (sets the yaw),
launch angle and launch speed. A jump is valid when:
  - the flight stays >= MIN_CLEARANCE_CM above the terrain until it passes the hill top,
  - it lands between the hill top and the bottom of the descent, whether the stick is held in the air (air control
    pushes the runner further) or released,
  - the landing point is < MAX_OFFLINE_M from the racing line,
  - the boost pad PAD_BEFORE_RAMP_CM before the ramp lies on near-flat ground (<= MAX_PAD_PITCH_DEG): BP_BoostPad
    keeps the vertical speed, so a pad on a steep climb throws the runner into the air and it flies over the ramp
    and its launch trigger (jump 5 used to do that: 320 m flights instead of 190 m),
  - it lands early enough to leave the next hill a ramp start whose pad is on near-flat ground (+ LANDING_RUNOUT_M).
Among valid jumps the best is the softest landing (flight angle closest to the descent's slope), launched at a
speed close to what a good player already has there, with a moderate apex.

Writes art/heightmaps/jumps.json (read by build_course.py) and prints a report.
Run from tools/ue_mcp: python plan_crest_jumps.py
"""
import json, math, os, sys
import numpy as np
import levelkit as L

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "terrain"))
import course as C

OUT = os.path.join(HERE, "..", "..", "art", "heightmaps", "jumps.json")
PTS = json.load(open(os.path.join(HERE, "..", "..", "art", "heightmaps", "course.json")))["points"]
S = np.array([p["s_m"] for p in PTS])
X, Y, Z = (np.array([p[k] for p in PTS], dtype=float) for k in ("x", "y", "z"))
LENGTH = S[-1]

G = 1715.0                     # cm/s^2, game gravity (980 x GravityScale 1.75)
AIR_ACCEL_STICK = 440.0        # cm/s^2: horizontal speed gained in the air while the stick is held (air control),
                               # measured in Play (test_perfect_run.py + debug_surface_log.py)
RAMP_LENGTH_CM = 2000          # curved ramp before the trigger (visual + ridable part)
MIN_CLEARANCE_CM = 400
MAX_OFFLINE_M = 8.0
MAX_APEX_CM = 4000             # higher than that feels like a cannon (the big hills climb 26-32 m, so they need ~35 m)
SPEEDS = range(4500, 7501, 250)              # cm/s, up to TopSpeed
ANGLES = range(8, 36, 1)                     # degrees
PREFERRED_SPEED = 6000.0       # what the boost pad before each ramp guarantees
LANDING_RUNOUT_M = 60         # ground after a landing before the next ramp may start (time to settle and aim at the pad)
CAPSULE_CM = 100               # runner centre above its feet: the flight "lands" when the feet touch the ground
PAD_BEFORE_RAMP_CM = 1500      # the jump's boost pad lies this far before the ramp start, on its axis (build_course.py)
MAX_PAD_PITCH_DEG = 5.0        # steepest ground under that pad (degrees, up or down)


def at(s_m):
    """(x, y) of the racing line at distance s (cm)."""
    return float(np.interp(s_m, S, X)), float(np.interp(s_m, S, Y))


def nearest(x, y):
    """Course distance (m) of the nearest racing-line point and the distance to it (m)."""
    d2 = (X - x) ** 2 + (Y - y) ** 2
    i = int(np.argmin(d2))
    return float(S[i]), math.sqrt(d2[i]) / 100


def hill_shape(c):
    """Course distances of the valley before the hill, its top, and the bottom of its far descent (local minima)."""
    sc = c * LENGTH
    i = int(np.argmax(np.where(np.abs(S - sc) < 120, Z, -1e12)))
    k, j = i, i
    while k > 0 and Z[k - 1] < Z[k]:
        k -= 1
    while j + 1 < len(Z) and Z[j + 1] < Z[j] and S[j + 1] - S[i] < 200:
        j += 1
    return S[k], S[i], S[j]


def pad_pitch_deg(s0, yaw):
    """Slope (degrees, + = uphill) under the boost pad of a ramp starting at s0 along yaw (radians), measured
    like build_course.place_pad does (1 m before and after the pad, along its axis)."""
    x0, y0 = at(s0)
    px, py = x0 - math.cos(yaw) * PAD_BEFORE_RAMP_CM, y0 - math.sin(yaw) * PAD_BEFORE_RAMP_CM
    fx, fy = math.cos(yaw) * 100, math.sin(yaw) * 100
    return math.degrees(math.atan2(L.ground_z(px + fx, py + fy) - L.ground_z(px - fx, py - fy), 200))


def latest_flat_ramp_start(c):
    """Last course distance (m) where the hill at fraction c can start its ramp with the pad on near-flat ground,
    estimated along the racing line (plan_hill then checks the real pad, along the ramp's own axis)."""
    valley, top, _ = hill_shape(c)
    starts = [s for s in np.arange(valley - 40, top - 35, 5.0)
              if abs(math.degrees(math.atan2(np.interp(s - PAD_BEFORE_RAMP_CM / 100 + 1, S, Z)
                                             - np.interp(s - PAD_BEFORE_RAMP_CM / 100 - 1, S, Z), 200))) <= MAX_PAD_PITCH_DEG]
    return float(max(starts)) if starts else top


def ramp_lip(s0, aim_s, angle):
    """Ramp start on the course at s0, aimed at the course point aim_s. Returns lip (x, y, z), yaw and the ramp
    rise that makes the curved ramp end at the launch angle (so it looks like what it does)."""
    x0, y0 = at(s0)
    ax, ay = at(aim_s)
    yaw = math.atan2(ay - y0, ax - x0)
    gz = lambda d: L.ground_z(x0 + math.cos(yaw) * d, y0 + math.sin(yaw) * d)
    start_slope = math.atan2(gz(100) - gz(0), 100)
    end_h = gz(0) - 20 + RAMP_LENGTH_CM * math.tan((math.radians(angle) + start_slope) / 2)   # inverse of levelkit.ramp
    lx, ly = x0 + math.cos(yaw) * RAMP_LENGTH_CM, y0 + math.sin(yaw) * RAMP_LENGTH_CM
    return (lx, ly, end_h), yaw, end_h - gz(RAMP_LENGTH_CM)


def fly(lip, yaw, angle, speed, top_s, air_accel):
    """Straight-line flight over the terrain (air_accel: horizontal acceleration from the stick, cm/s^2).
    Returns (landing x, y, flight min clearance before the top (cm), apex above lip (cm), impact angle vs the ground
    (deg), flight time), or None if it never lands within 10 s."""
    vh, vz = speed * math.cos(math.radians(angle)), speed * math.sin(math.radians(angle))
    lx, ly, lz = lip
    cz0 = lz + CAPSULE_CM
    t, min_clear, apex = 0.0, 1e9, 0.0
    while t < 10:
        t += 0.02
        d = vh * t + 0.5 * air_accel * t * t
        x, y = lx + math.cos(yaw) * d, ly + math.sin(yaw) * d
        z = cz0 + vz * t - 0.5 * G * t * t
        g = L.ground_z(x, y)
        apex = max(apex, z - cz0)
        if z - CAPSULE_CM <= g:
            # ground slope along the flight at the landing point, and the flight's own descent angle
            g_slope = math.degrees(math.atan2(L.ground_z(x + math.cos(yaw) * 100, y + math.sin(yaw) * 100) - g, 100))
            f_slope = math.degrees(math.atan2(vz - G * t, vh + air_accel * t))
            return x, y, min_clear, apex, abs(f_slope - g_slope), t
        if d > 1500 and nearest(x, y)[0] < top_s + 10:
            min_clear = min(min_clear, z - CAPSULE_CM - g)
    return None


def plan_hill(c, earliest_s0, latest_land_s):
    """Best jump over the hill centred at fraction c of the course, with its ramp starting after earliest_s0 and
    its landing (stick held or released) before latest_land_s."""
    valley, top, bottom = hill_shape(c)
    best = None
    for s0 in np.arange(max(valley - 40, earliest_s0), top - 35, 5.0):   # ramp in the valley / at the foot of the climb
        for aim_s in np.arange(top + 20, bottom, 20.0):          # yaw: towards a point of the descent
            x0, y0 = at(s0)
            ax, ay = at(aim_s)
            if abs(pad_pitch_deg(s0, math.atan2(ay - y0, ax - x0))) > MAX_PAD_PITCH_DEG:
                continue                                         # the pad would throw the runner over the ramp
            for angle in ANGLES:
                lip, yaw, rise = ramp_lip(s0, aim_s, angle)
                if not 100 <= rise <= 600:
                    continue
                for speed in SPEEDS:
                    short = fly(lip, yaw, angle, speed, top, 0.0)            # stick released: shortest flight
                    if short is None:
                        continue
                    x, y, clear, apex, _, _ = short
                    if clear < MIN_CLEARANCE_CM or apex > MAX_APEX_CM:
                        continue
                    s_short, off_short = nearest(x, y)
                    if s_short >= bottom - 10:
                        break                                    # faster only flies further: skip the rest
                    if not top + 10 < s_short or off_short > MAX_OFFLINE_M:
                        continue
                    held = fly(lip, yaw, angle, speed, top, AIR_ACCEL_STICK)  # stick held: longest flight
                    if held is None:
                        continue
                    x, y, _, _, impact, t = held
                    s_land, off = nearest(x, y)
                    if s_land >= min(bottom - 10, latest_land_s) or off > MAX_OFFLINE_M:
                        continue
                    # a hard landing costs speed (only LandingSpeedRetention is kept): softness counts double
                    score = 2 * impact + abs(speed - PREFERRED_SPEED) / 250 + apex / 500 + off / 2
                    if best is None or score < best[0]:
                        best = (score, dict(hill_top_s=round(top), descent_bottom_s=round(bottom), s0=round(float(s0)),
                                            aim_s=round(float(aim_s)), ramp_length=RAMP_LENGTH_CM, rise=round(rise),
                                            launch_deg=angle, speed=speed, yaw_deg=round(math.degrees(yaw), 2),
                                            lip=[round(v) for v in lip], land_s=round(s_land), land_s_stick_released=round(s_short),
                                            land_offline_m=round(max(off, off_short), 1),
                                            min_clearance_m=round(float(clear) / 100, 1), apex_m=round(float(apex) / 100, 1),
                                            impact_deg=round(impact, 1), flight_s=round(t, 2)))
    return best[1] if best else None


if __name__ == "__main__":
    jumps, earliest = [], 0.0
    for n, (c, w, h) in enumerate(C.HILLS):
        nxt = latest_flat_ramp_start(C.HILLS[n + 1][0]) - LANDING_RUNOUT_M if n + 1 < len(C.HILLS) else LENGTH
        j = plan_hill(c, earliest, nxt)
        if j is None:
            print(f"hill at {c * LENGTH:5.0f} m: NO valid jump found")
            continue
        jumps.append(j)
        earliest = j["land_s"] + LANDING_RUNOUT_M
        print(f"hill top {j['hill_top_s']:5d} m (descent to {j['descent_bottom_s']:5d}): ramp at {j['s0']:5d} m, rise {j['rise'] / 100:.1f} m, "
              f"{j['launch_deg']:2d} deg at {j['speed']} cm/s -> lands {j['land_s_stick_released']:5d}-{j['land_s']:5d} m, {j['land_offline_m']:.1f} m off the line, "
              f"clearance {j['min_clearance_m']:.1f} m, apex {j['apex_m']:.1f} m, impact {j['impact_deg']:.1f} deg, {j['flight_s']:.1f} s")
    json.dump({"jumps": jumps}, open(OUT, "w"), indent=1)
    print("written", os.path.relpath(OUT, HERE))
