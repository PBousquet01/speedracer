"""Plan the high routes: a bounce-pad shortcut above the course that skips two hills and drops onto a big descent.

Each route is ONE straight line (seen from above), from a spring beside a jump's boost pad to a point of a hill's
far descent. Along that line, everything is planned with the flight model of plan_crest_jumps.py (G, air control):
  1. Spring 1 on the valley floor, SIDE_M to the left of the racing line, tilted towards the route.
     BP_Spring sets the velocity exactly (LaunchSpeed along its up axis), so the flight is the same for everyone.
  2. Landing slab ~SLAB_HEIGHT_CM up, with spring 2 at its far end: you land on the slab and run into spring 2.
  3. Spring 2 throws you onto the sky bridge: a line of floating slabs, gently descending, high above the course.
  4. At the end of the bridge a BP_LaunchRamp trigger (as on the hill jumps) sets the take-off exactly, and you drop
     onto the far descent of the second hill. Exact, so the landing doesn't depend on the speed kept on the bridge.
A route is valid when every landing works with the stick held (air control pushes you further) or released, when no
flight hits the side of a slab or the terrain, and when the bridge never comes close to the ground or to the flight
of a hill jump (art/heightmaps/jumps.json).

Writes art/heightmaps/high_routes.json (read by build_course.py and test_perfect_run.py) and prints a report.
Run from tools/ue_mcp: python plan_high_routes.py   (~1 min)
"""
import json, math, os
import numpy as np
import levelkit as L
import plan_crest_jumps as P

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "..", "art", "heightmaps", "high_routes.json")
JUMPS = json.load(open(os.path.join(HERE, "..", "..", "art", "heightmaps", "jumps.json")))["jumps"]

# (name, number of the jump whose boost pad the route starts beside, hill whose descent it lands on).
# The route's direction is searched: towards a point of that descent (AIM_STEP_M apart).
ROUTES = (("A", 1, 2), ("B", 7, 8))
AIM_STEP_M = 30
SIDE_M = 14                     # spring 1 this far LEFT of the racing line: centre = ground jump, left = high route
PAD_BEFORE_RAMP_M = 15          # same as build_course.py: the jump's boost pad is 15 m before its ramp
SLAB_HEIGHT_CM = 1500           # landing slab of spring 2, above spring 1
SLAB_LENGTH_CM = 2400
SPRING2_BACK_CM = 300           # spring 2 sits this far before the slab's far end
BRIDGE_HEIGHTS_CM = range(2000, 4501, 500)   # bridge start, above spring 1
BRIDGE_GAPS_CM = (4000, 7000)   # from spring 2 to the start of the bridge
BRIDGE_SLOPES_DEG = (2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0)
END_SPEEDS = range(4500, 7501, 500)          # cm/s, exact take-off at the bridge's end (BP_LaunchRamp)
END_ANGLES = range(-6, 13, 3)                # degrees above the horizontal
MIN_UNDER_BRIDGE_CM = 1000      # ground at least 10 m under the bridge: never a wall for a runner on the course
MIN_JUMP_GAP_CM = 600           # a hill jump's flight passes at least 6 m from the bridge
MAX_LAND_OFFLINE_M = 15         # the final landing is on the course floor (it is 36 m wide)
SPEEDS = range(3000, 7501, 250)
PROFILE_STEP_CM = 50
TIME_WEIGHT = 10.0               # score per second of flight: a high route must be FAST, not only soft
ANGLES = range(10, 71, 2)


def line(name, jump_n, aim_s):
    """Spring 1 position and the route's direction: from beside the jump's boost pad towards the aim point."""
    j = JUMPS[jump_n - 1]
    s1 = j["s0"] - PAD_BEFORE_RAMP_M
    x, y = P.at(s1)
    nx, ny = P.at(s1 + 1)
    h = math.atan2(ny - y, nx - x)
    x, y = x - math.sin(h) * SIDE_M * 100, y + math.cos(h) * SIDE_M * 100   # to the left
    ax, ay = P.at(aim_s)
    return s1, x, y, math.atan2(ay - y, ax - x)


def flight(x0, y0, yaw, d0, z0, speed, angle, air, surface, max_t=8.0):
    """Flight along the route from distance d0 (cm), centre at z0. surface(d) = height to land on (cm).
    Returns (landing distance, impact angle vs that surface (deg), apex z, list of (d, z) points) or None."""
    vh, vz = speed * math.cos(math.radians(angle)), speed * math.sin(math.radians(angle))
    t, pts = 0.0, []
    while t < max_t:
        t += 0.02
        d = d0 + vh * t + 0.5 * air * t * t
        z = z0 + vz * t - 0.5 * P.G * t * t
        pts.append((d, z))
        sink = surface(d) - (z - P.CAPSULE_CM)            # how far the feet are inside the surface
        if sink > abs(vz - P.G * t) * 0.02 + 10:
            return None                                    # hit its side or underside: a crash, not a landing
        if sink >= 0 and vz - P.G * t < 0:
            s_slope = math.degrees(math.atan2(surface(d + 100) - surface(d), 100))
            f_slope = math.degrees(math.atan2(vz - P.G * t, vh + air * t))
            return d, abs(f_slope - s_slope), max(p[1] for p in pts), pts
    return None


def both_ways(*args, **kw):
    """Same flight with the stick released and held (air control)."""
    return flight(*args, air=0.0, **kw), flight(*args, air=P.AIR_ACCEL_STICK, **kw)


def jump_paths():
    """Flight points (x, y, z) of every hill jump, stick held and released."""
    out = []
    for j in JUMPS:
        h, a = math.radians(j["yaw_deg"]), math.radians(j["launch_deg"])
        lx, ly, lz = j["lip"]
        for air in (0.0, P.AIR_ACCEL_STICK):
            for k in range(1, int(j["flight_s"] / 0.05)):
                t = 0.05 * k
                d = j["speed"] * math.cos(a) * t + 0.5 * air * t * t
                out.append((lx + math.cos(h) * d, ly + math.sin(h) * d, lz + P.CAPSULE_CM + j["speed"] * math.sin(a) * t - 0.5 * P.G * t * t))
    return np.array(out)


def spring2_onto(x0, y0, yaw, r1, b_d0, bridge, ground):
    """Softest spring-2 launch that lands on the first 30 m of the bridge, stick held or released:
    (score, launch dict, flight points) or None."""
    surf = lambda d: bridge(d) if d >= b_d0 else ground(d)
    best = None
    for sp in SPEEDS:
        for an in ANGLES:
            lo, hi = both_ways(x0, y0, yaw, r1["s2_d"], r1["slab_z"] + P.CAPSULE_CM, sp, an, surface=surf)
            if lo and hi and b_d0 + 300 <= lo[0] and hi[0] <= b_d0 + 3000:
                score = hi[1] + (hi[2] - bridge(b_d0)) / 300 + TIME_WEIGHT * len(hi[3]) * 0.02
                if best is None or score < best[0]:
                    best = (score, dict(speed=sp, angle=an, land=[round(lo[0]), round(hi[0])], impact=round(hi[1], 1)), hi[3])
    return best


def drop_onto(x0, y0, yaw, b_d1, b_z1, ground, xy, top, bottom):
    """Softest exact take-off at the bridge's end that lands on the descent [top + 10, bottom - 10], near the line,
    stick held or released: (worst impact, launch dict, flight points) or None."""
    best = None
    for v in END_SPEEDS:
        for an in END_ANGLES:
            lo, hi = both_ways(x0, y0, yaw, b_d1, b_z1 + P.CAPSULE_CM, v, an, surface=ground)
            if not (lo and hi):
                continue
            (s_lo, off_lo), (s_hi, off_hi) = P.nearest(*xy(lo[0])), P.nearest(*xy(hi[0]))
            if top + 10 <= s_lo and s_hi <= bottom - 10 and max(off_lo, off_hi) <= MAX_LAND_OFFLINE_M:
                worst = max(lo[1], hi[1])
                if best is None or worst < best[0]:
                    best = (worst, dict(speed=v, angle=an, land_s=[round(s_lo), round(s_hi)],
                                        offline_m=round(max(off_lo, off_hi), 1), impact=round(worst, 1)), hi[3])
    return best


def plan_aim(name, jump_n, hill_n, aim_s, jumps_xyz):
    s1, x0, y0, yaw = line(name, jump_n, aim_s)
    _, top, bottom = P.hill_shape(P.C.HILLS[hill_n - 1][0])
    # terrain along the route, sampled once every PROFILE_STEP_CM (every flight here runs along this line)
    profile = [L.ground_z(x0 + math.cos(yaw) * d, y0 + math.sin(yaw) * d) for d in range(0, 100001, PROFILE_STEP_CM)]

    def ground(d):
        i = min(max(int(d // PROFILE_STEP_CM), 0), len(profile) - 2)
        f = d / PROFILE_STEP_CM - i
        return profile[i] * (1 - f) + profile[i + 1] * f
    xy = lambda d: (x0 + math.cos(yaw) * d, y0 + math.sin(yaw) * d)
    z1 = ground(0)

    # 1. spring 1 -> landing slab: land on the slab between its start and spring 2, both ways; softest landing
    best1 = None
    for slab_start in range(2500, 10001, 500):
        slab_z = z1 + SLAB_HEIGHT_CM
        s2_d = slab_start + SLAB_LENGTH_CM - SPRING2_BACK_CM
        surf = lambda d: slab_z if slab_start <= d <= slab_start + SLAB_LENGTH_CM else ground(d)
        for sp in SPEEDS:
            for an in ANGLES:
                lo, hi = both_ways(x0, y0, yaw, 0, z1 + P.CAPSULE_CM, sp, an, surface=surf)
                if lo and hi and slab_start + 200 <= lo[0] and hi[0] <= s2_d - 150:
                    score = hi[1] + (hi[2] - slab_z) / 300 + TIME_WEIGHT * len(hi[3]) * 0.02
                    if best1 is None or score < best1[0]:
                        best1 = (score, dict(slab_start=slab_start, slab_z=slab_z, s2_d=s2_d, speed=sp, angle=an,
                                             land=[round(lo[0]), round(hi[0])], impact=round(hi[1], 1)), hi[3])
    if best1 is None:
        return None
    r1 = best1[1]

    # 2+3. spring 2 -> bridge -> drop onto the descent
    best, spring2_cache, drop_cache = None, {}, {}
    for bh, gap_cm in [(h, g) for h in BRIDGE_HEIGHTS_CM for g in BRIDGE_GAPS_CM]:
        b_z0, b_d0 = z1 + bh, r1["s2_d"] + gap_cm
        for slope in BRIDGE_SLOPES_DEG:
            for b_d1 in range(b_d0 + 6000, b_d0 + 40001, 1000):
                b_z1 = b_z0 - (b_d1 - b_d0) * math.tan(math.radians(slope))
                bridge = lambda d: b_z0 - (d - b_d0) * math.tan(math.radians(slope))
                under = min(bridge(d) - ground(d) for d in range(b_d0, b_d1 + 1, 200))
                if under < MIN_UNDER_BRIDGE_CM:
                    continue
                # hill jumps: their flights stay MIN_JUMP_GAP_CM away from the bridge (below or beside it)
                gap = 1e9
                for d in range(b_d0, b_d1 + 1, 200):
                    bx, by = xy(d)
                    near = jumps_xyz[np.hypot(jumps_xyz[:, 0] - bx, jumps_xyz[:, 1] - by) < 700]
                    if len(near):
                        gap = min(gap, float(np.min(np.abs(bridge(d) - near[:, 2]))))
                if gap < MIN_JUMP_GAP_CM:
                    continue
                # spring 2 onto the bridge: land on its first 30 m, both ways (depends on height and slope only)
                if (bh, gap_cm, slope) not in spring2_cache:
                    spring2_cache[(bh, gap_cm, slope)] = spring2_onto(x0, y0, yaw, r1, b_d0, bridge, ground)
                s2 = spring2_cache[(bh, gap_cm, slope)]
                if s2 is None:
                    continue
                # the drop: a BP_LaunchRamp trigger at the bridge's end sets the take-off exactly (like the hill
                # jumps), so the landing doesn't depend on the speed you kept on the bridge. Softest valid launch.
                key = (b_d1, round(b_z1))
                if key not in drop_cache:
                    drop_cache[key] = drop_onto(x0, y0, yaw, b_d1, b_z1, ground, xy, top, bottom)
                drop = drop_cache[key]
                if drop is None:
                    continue
                score = s2[0] + 1.5 * drop[0] - (b_d1 - b_d0) / 10000
                if best is None or score < best[0]:
                    best = (score, s2[1],
                            dict(d0=b_d0, d1=b_d1, z0=round(b_z0), z1=round(b_z1), slope_deg=slope,
                                 min_height_m=round(under / 100, 1), jump_gap_m=round(gap / 100, 1) if gap < 1e8 else None),
                            drop[1], s2[2], drop[2])
    if best is None:
        return None
    _, r2, br, fall, arc2, arc3 = best
    return dict(score=round(best[0], 2), name=name, beside_jump=jump_n, lands_on_hill=hill_n, entry_s=round(s1), hill_top_s=round(top),
                descent_bottom_s=round(bottom), origin=[round(x0), round(y0), round(z1)], yaw_deg=round(math.degrees(yaw), 2),
                spring1=dict(d=0, speed=r1["speed"], angle=r1["angle"], land=r1["land"], impact=r1["impact"]),
                slab=dict(d0=r1["slab_start"], d1=r1["slab_start"] + SLAB_LENGTH_CM, z=round(r1["slab_z"])),
                spring2=dict(d=r1["s2_d"], **r2), bridge=br, drop=fall,
                # ring arcs: (d, z) points of the planned flights (stick held), thinned out by build_course.py
                arcs=[[[round(d), round(z)] for d, z in arc] for arc in
                      (best1[2], arc2, arc3)])


def plan(name, jump_n, hill_n, jumps_xyz):
    """Best route over all aim points of the descent (lowest score = softest landings, longest bridge)."""
    _, top, bottom = P.hill_shape(P.C.HILLS[hill_n - 1][0])
    plans = [plan_aim(name, jump_n, hill_n, aim, jumps_xyz) for aim in np.arange(top + 20, bottom - 10, AIM_STEP_M)]
    plans = [p for p in plans if p]
    return min(plans, key=lambda p: p["score"]) if plans else None


if __name__ == "__main__":
    jxyz = jump_paths()
    routes = []
    for spec in ROUTES:
        r = plan(*spec, jxyz)
        if r is None:
            print(f"route {spec[0]}: NO valid plan")
            continue
        routes.append(r)
        b, f = r["bridge"], r["drop"]
        print(f"route {r['name']}: spring 1 at {r['entry_s']} m (beside jump {r['beside_jump']}), yaw {r['yaw_deg']} deg\n"
              f"  spring 1: {r['spring1']['speed']} cm/s at {r['spring1']['angle']} deg -> slab ({r['slab']['z'] / 100:.0f} m) at "
              f"{r['spring1']['land'][0] / 100:.0f}-{r['spring1']['land'][1] / 100:.0f} m, impact {r['spring1']['impact']} deg\n"
              f"  spring 2 at {r['spring2']['d'] / 100:.0f} m: {r['spring2']['speed']} cm/s at {r['spring2']['angle']} deg -> bridge at "
              f"{r['spring2']['land'][0] / 100:.0f}-{r['spring2']['land'][1] / 100:.0f} m, impact {r['spring2']['impact']} deg\n"
              f"  bridge {b['d0'] / 100:.0f}-{b['d1'] / 100:.0f} m, {b['z0'] / 100:.0f} -> {b['z1'] / 100:.0f} m high ({b['slope_deg']} deg), "
              f">= {b['min_height_m']} m above the ground, jump flights {(str(b['jump_gap_m']) + ' m away') if b['jump_gap_m'] is not None else 'never within 7 m'}\n"
              f"  drop at the end: {f['speed']} cm/s at {f['angle']} deg -> lands {f['land_s'][0]}-{f['land_s'][1]} m "
              f"(descent {r['hill_top_s']}-{r['descent_bottom_s']}), <= {f['offline_m']} m off the line, impact <= {f['impact']} deg")
    json.dump({"routes": routes}, open(OUT, "w"), indent=1)
    print("written", os.path.relpath(OUT, HERE))
