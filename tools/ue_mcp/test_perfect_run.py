"""The perfect run: plays L_OpenWorld from the summit to the finish with the best technique and reports how it feels.

- Technique (debug_auto_roll hook): stick held, roll while descending, stand up while climbing.
- Steering: an autopilot picks a target: the course point ahead (look-ahead grows with speed), or, from PAD_APPROACH_M
  before a boost pad, the pad itself (pads are small; the pad then turns the runner along its own axis). After a jump
  pad it follows the pad's axis (= the ramp's) until the landing. The runner's velocity turns slowly (almost no ground
  friction), so the autopilot steers the VELOCITY: it faces past the target by STEER_GAIN x the heading error.
  It only turns the runner (look_at): moving it would snap it back to where it was one poll ago (that is what lost
  the runner at 335 m in an earlier version: snapped back into a ramp, it fell through the world).
- High routes (art/heightmaps/high_routes.json): the autopilot takes them, as a skilled player would. It aims at
  spring 1 instead of the jump's boost pad, then holds the route's axis until the drop has landed. If it passes
  spring 1 without touching it, it gives the route up (as a player would) and rides the ground jump. With --ground it
  ignores them and rides the ground path, so the two runs can be compared (time from each route's spring 1 to the
  bottom of the descent it lands on).
- Report: finish time, speed every 100 m, boost pads hit or missed, every jump (take-off, flight, landing point vs
  the hill's descent from jumps.json, speed kept on landing), every sudden speed
  loss (> 12 % in under 0.6 s) with its location, every hazard hit, rings collected, worst distance from the racing line.
The hook and the editor's background-CPU setting are always restored, even if the run fails.

Run from tools/ue_mcp:  python test_perfect_run.py [timeout_seconds] [--ground]   (editor open on L_OpenWorld)
"""
import json, math, os, subprocess, sys, time
import ue
from ue import must, ref

HERE = os.path.dirname(os.path.abspath(__file__))
ARGS = [a for a in sys.argv[1:] if not a.startswith("--")]
TIMEOUT = float(ARGS[0]) if ARGS else 120
GROUND_ONLY = "--ground" in sys.argv
DATA = json.load(open(os.path.join(HERE, "..", "..", "art", "heightmaps", "course.json")))
PTS, LENGTH = DATA["points"], DATA["length_m"]
JUMPS = json.load(open(os.path.join(HERE, "..", "..", "art", "heightmaps", "jumps.json")))["jumps"]
ROUTES = json.load(open(os.path.join(HERE, "..", "..", "art", "heightmaps", "high_routes.json")))["routes"]
PAD_APPROACH_M = 120         # start following a pad's axis this far before it
AXIS_LOOKAHEAD_S = 0.6       # after a jump pad: target this far ahead (seconds of travel, at least 25 m) on its axis
STEER_GAIN, STEER_MAX_DEG = 2.0, 60.0
PAD_HIT_CM = 120             # runner centre passed closer than this to the pad centre = pad hit
SPRING_HIT_CM = 150          # same for a high route's spring 1 (scale 2: 2.4 m trigger)
SPRING_PASSED_CM = 300       # this far past spring 1 along the route's axis without a hit = spring missed
SPRING_NEAR_M = 40           # ... checked only within this course distance of the spring
T = "ConfigSettingsToolset.ConfigSettingsToolset"
PERF = {"containerName": "Editor", "categoryName": "General", "sectionName": "EditorPerformanceSettings"}


def run_script(name, arg):
    subprocess.run([sys.executable, os.path.join(HERE, name), arg], cwd=HERE, check=True, capture_output=True)


def props(o, n):
    return json.loads(json.loads(ue.call("Obj", "get_properties", {"instance": o, "properties": n})[0])["returnValue"])


def along(x, y):
    """Distance along the course (projection on the nearest segment) and distance off the racing line (m)."""
    i = min(range(len(PTS)), key=lambda k: (PTS[k]["x"] - x) ** 2 + (PTS[k]["y"] - y) ** 2)
    best = None
    for a, b in ((max(i - 1, 0), i), (i, min(i + 1, len(PTS) - 1))):
        A, B = PTS[a], PTS[b]
        dx, dy = B["x"] - A["x"], B["y"] - A["y"]
        L2 = dx * dx + dy * dy or 1.0
        t = max(0.0, min(1.0, ((x - A["x"]) * dx + (y - A["y"]) * dy) / L2))
        px, py = A["x"] + dx * t, A["y"] + dy * t
        d = math.hypot(px - x, py - y)
        if best is None or d < best[1]:
            best = (A["s_m"] + (B["s_m"] - A["s_m"]) * t, d / 100)
    return best


def point_at(s):
    s = min(max(s, 0), PTS[-1]["s_m"])
    i = min(int(s // 10), len(PTS) - 2)
    A, B = PTS[i], PTS[i + 1]
    t = (s - A["s_m"]) / max(B["s_m"] - A["s_m"], 1e-6)
    return A["x"] + (B["x"] - A["x"]) * t, A["y"] + (B["y"] - A["y"]) * t


def find_pads():
    """Boost pads of the level (editor world) on the ground path: label, x, y, yaw, course distance, and for a jump
    pad the landing s (the autopilot follows the ramp's axis until then)."""
    pads = []
    for a in must(ue.call("Scene", "find_actors", {"name": "", "tag": "", "collision_channels": [],
                  "actor_type": ref("/Game/Game/World/BP_BoostPad.BP_BoostPad_C")}), "pads", show=0):
        if "UEDPIE" in a["refPath"]:
            continue
        label = json.loads(ue.call("Actor", "get_label", {"actor": a})[0])["returnValue"]
        if "HighRoute" in label:
            continue                     # on a high route's bridge: the route's axis already runs over it
        if "Loop" in label:
            continue                     # the corkscrew's pad: the autopilot steers by yaw, meaningless upside down
                                         # (test_loop_course.py covers the loop)
        tr = json.loads(ue.call("Actor", "get_actor_transform", {"actor": a})[0])["returnValue"]
        x, y = tr["location"]["x"], tr["location"]["y"]
        n = int(label.split("_")[1][4:]) if label.startswith("Course_Jump") else None
        pads.append(dict(label=label, x=x, y=y, yaw=tr["rotation"]["yaw"], s=along(x, y)[0],
                         hold_until=JUMPS[n - 1]["land_s"] if n else None))
    return sorted(pads, key=lambda p: p["s"])


def with_routes(ground_pads, routes):
    """Autopilot targets when taking these high routes: each route's spring 1 replaces the boost pads of the jumps
    the route flies over, and the route's axis is held until its drop has landed."""
    pads = list(ground_pads)
    for r in routes:
        end = r["drop"]["land_s"][1]
        pads = [p for p in pads if not r["entry_s"] - 5 <= p["s"] <= end]
        pads.append(dict(label=f"HighRoute{r['name']}_Spring1", x=r["origin"][0], y=r["origin"][1], yaw=r["yaw_deg"],
                         s=float(r["entry_s"]), hold_until=end, route=r))
    return sorted(pads, key=lambda p: p["s"])


def missed_spring(pads, s, prev, cur, airborne):
    """The high route whose spring 1 the runner (at course distance s) just passed without touching it (prev, cur:
    (x, y) of the last two polls), or None. Missed = still on the ground past the spring, having passed it wide (a
    touch at the trigger's edge counts: the spring throws the runner into the air). Closest pass is measured on the segment between polls (the runner moves
    metres per poll); only checked near the spring, where its axis matters."""
    for p in pads:
        if "route" not in p or not p["s"] - SPRING_NEAR_M <= s <= p["s"] + SPRING_NEAR_M:
            continue
        h = math.radians(p["yaw"])
        p.setdefault("closest", 1e9)
        p["closest"] = min(p["closest"], seg_dist(*prev, *cur, p["x"], p["y"]))
        past = (cur[0] - p["x"]) * math.cos(h) + (cur[1] - p["y"]) * math.sin(h)
        if past > SPRING_PASSED_CM and p["closest"] > SPRING_HIT_CM and not airborne:
            return p["route"]
    return None


def time_at(samples, s):
    """Run time (s) when the runner first reached course distance s, or None."""
    return next((x[0] for x in samples if x[1] >= s), None)


def steer_target(s, x, y, speed, pads):
    """Where the autopilot aims: the next pad when close to it, ahead on the ramp's axis after a jump pad (until the
    landing), else the course point ahead."""
    for p in pads:
        h = math.radians(p["yaw"])
        ax, ay = math.cos(h), math.sin(h)
        along_axis = (x - p["x"]) * ax + (y - p["y"]) * ay              # cm, < 0 before the pad
        if p["s"] - PAD_APPROACH_M <= s and along_axis < 0 and s <= p["s"] + 5:
            return p["x"], p["y"]
        if p["hold_until"] and p["s"] - 5 <= s <= p["hold_until"]:
            ahead = along_axis + max(2500.0, speed * AXIS_LOOKAHEAD_S)
            return p["x"] + ax * ahead, p["y"] + ay * ahead
    look = max(15.0, speed / 100 * 0.45)                         # metres ahead: ~0.45 s of travel
    return point_at(s + look)


def facing_yaw(x, y, target, vel):
    """Yaw to face so the velocity turns towards the target (faces past it by STEER_GAIN x the error)."""
    want = math.degrees(math.atan2(target[1] - y, target[0] - x))
    if math.hypot(vel[0], vel[1]) < 300:
        return want
    have = math.degrees(math.atan2(vel[1], vel[0]))
    err = (want - have + 180) % 360 - 180
    return have + max(-STEER_MAX_DEG, min(STEER_MAX_DEG, STEER_GAIN * err))


def main(ground_pads):
    """One Play run. Returns the samples, the rings / race clock text, and the high routes given up (spring 1 missed)."""
    samples, routes = [], [] if GROUND_ONLY else list(ROUTES)
    pads, given_up = with_routes(ground_pads, routes), []
    if json.loads(ue.call("Editor", "IsPIERunning", {})[0])["returnValue"]:
        ue.call("Editor", "StopPIE", {})
    ue.call("Editor", "StartPIE", {"options": {"WarmupSeconds": 0.5}})
    time.sleep(0.5)
    char = [a for a in must(ue.call("Scene", "find_actors", {"name": "", "tag": "", "collision_channels": [],
            "actor_type": ref("/Script/Engine.Character")}), "char", show=0) if "UEDPIE" in a["refPath"]][0]
    cmc = must(ue.call("Actor", "get_components", {"actor": char, "component_type": ref("/Script/Engine.CharacterMovementComponent")}), "cmc", show=0)[0]
    comps = must(ue.call("Actor", "get_components", {"actor": char}), "comps", show=0)
    rc = [c for c in comps if "RingCollector" in c["refPath"]][0]
    hr = [c for c in comps if "HitReceiver" in c["refPath"]][0]
    race = [a for a in must(ue.call("Scene", "find_actors", {"name": "", "tag": "", "collision_channels": [],
            "actor_type": ref("/Game/Game/Core/BP_RaceGameState.BP_RaceGameState_C")}), "race", show=0) if "UEDPIE" in a["refPath"]][0]
    while not props(race, ["bIsRaceRunning"])["bIsRaceRunning"]:      # the runner is frozen during the countdown
        time.sleep(0.05)
    t0 = time.time()
    try:
        while time.time() - t0 < TIMEOUT:
            text, err = ue.call("Actor", "get_actor_transform", {"actor": char})
            if err or not text.strip().startswith("{"):
                print(f"!! runner lost at t={time.time() - t0:.1f} s, last position {samples[-1][1] if samples else 0:.0f} m "
                      f"(last height {samples[-1][5] / 100 if samples else 0:.0f} m): {text[:150]}")
                break
            tr = json.loads(text)["returnValue"]
            l = tr["location"]
            p = props(cmc, ["Velocity", "MovementMode"])
            v = p["Velocity"]
            speed = math.sqrt(sum(float(c) ** 2 for c in v.values()))
            s, off = along(l["x"], l["y"])
            hit = props(hr, ["bIsInvulnerable"])["bIsInvulnerable"]
            samples.append((time.time() - t0, s, speed, off, p["MovementMode"] == "MOVE_Falling", l["z"], l["x"], l["y"], hit))
            if s >= LENGTH - 15:
                break
            missed = missed_spring(pads, s, samples[-2][6:8], (l["x"], l["y"]), samples[-1][4]) if len(samples) > 1 else None
            if missed:                   # missed spring 1: ride the ground jump instead of holding the route's axis
                routes.remove(missed)
                given_up.append((missed["name"], next(p for p in pads if p.get("route") is missed)["closest"] / 100))
                pads = with_routes(ground_pads, routes)
            yaw = math.radians(facing_yaw(l["x"], l["y"], steer_target(s, l["x"], l["y"], speed, pads),
                                          [float(v.get(k, v.get(k.upper(), 0))) for k in ("x", "y")]))
            ue.call("Actor", "look_at", {"actor": char, "target": {"x": l["x"] + math.cos(yaw) * 10000,
                                                                   "y": l["y"] + math.sin(yaw) * 10000, "z": l["z"]}})
        try:
            rings = props(rc, ["RingCount"])["RingCount"]
            time.sleep(0.3)
            clock = props(race, ["bIsRaceFinished", "FinalTimeSeconds"])
            rings = f"{rings}; race clock: " + (f"{clock['FinalTimeSeconds']:.2f} s (stopped by the finish line)"
                                                if clock["bIsRaceFinished"] else "not stopped (finish line missed)")
        except Exception:
            rings = "?"
    finally:
        ue.call("Editor", "StopPIE", {})
    return samples, rings, given_up


def seg_dist(ax, ay, bx, by, px, py):
    dx, dy = bx - ax, by - ay
    t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / ((dx * dx + dy * dy) or 1.0)))
    return math.hypot(ax + dx * t - px, ay + dy * t - py)


def report(samples, rings, pads, given_up):
    finished = samples[-1][1] >= LENGTH - 15
    total = samples[-1][0]
    print(f"\n=== PERFECT RUN: {'finished' if finished else 'NOT finished'} in {total:.1f} s, "
          f"reached {samples[-1][1]:.0f} / {LENGTH} m, rings {rings}")
    speeds = [x[2] for x in samples if x[1] > 50]
    print(f"speed (after the first 50 m): average {sum(speeds) / len(speeds):.0f}, min {min(speeds):.0f}, max {max(speeds):.0f} cm/s; "
          f"worst distance from the line {max(x[3] for x in samples):.1f} m")
    print("\nspeed every 100 m (cm/s):")
    line = []
    for seg in range(0, int(samples[-1][1]) + 1, 100):
        vs = [x[2] for x in samples if seg <= x[1] < seg + 100]
        if vs:
            line.append(f"{seg:>5}m {sum(vs) / len(vs):5.0f}")
    for k in range(0, len(line), 6):
        print("   " + " | ".join(line[k:k + 6]))
    print("\nboost pads (closest pass of the runner's centre):")
    for p in pads:
        if p["s"] > samples[-1][1]:
            continue
        d = min(seg_dist(a[6], a[7], b[6], b[7], p["x"], p["y"]) for a, b in zip(samples, samples[1:]))
        print(f"   {p['label']:<24} at {p['s']:5.0f} m: {'HIT ' if d < PAD_HIT_CM else 'MISSED'} ({d / 100:.1f} m)")
    print("\njumps (airborne for more than 15 m):")
    i = 0
    while i < len(samples):
        if samples[i][4]:
            j = i
            while j + 1 < len(samples) and samples[j + 1][4]:
                j += 1
            dist = samples[j][1] - samples[i][1]
            if dist > 15 and j + 1 < len(samples):
                before = samples[max(i - 1, 0)][2]
                peak = max(x[2] for x in samples[i:j + 1])
                after = samples[j + 1][2]
                land = samples[j + 1][1]
                hill = next((J for J in JUMPS if J["s0"] - 10 <= samples[i][1] <= J["hill_top_s"]), None)
                route = None if GROUND_ONLY else next((r for r in ROUTES if r["entry_s"] - 5 <= samples[i][1] <= r["drop"]["land_s"][1]
                                                       and all(name != r["name"] for name, _ in given_up)), None)
                where = f" (high route {route['name']})" if route else "" if hill is None else (" ON the descent" if hill["hill_top_s"] < land < hill["descent_bottom_s"]
                                                 else f" NOT on the descent ({hill['hill_top_s']}-{hill['descent_bottom_s']} m)")
                print(f"   at {samples[i][1]:5.0f} m: take-off {before:5.0f}, flight {dist:4.0f} m, lands {land:5.0f} m{where}, "
                      f"landing {after:5.0f} cm/s ({100 * after / max(peak, 1):3.0f} % of the speed in the air)")
            i = j + 1
        else:
            i += 1
    print(f"\nhigh routes ({'IGNORED: ground path' if GROUND_ONLY else 'taken'}), time from spring 1 to the bottom of the descent:")
    for name, dist in given_up:
        print(f"   route {name}: GIVEN UP, spring 1 missed by {dist:.1f} m (rode the ground jump instead)")
    for r in ROUTES:
        if any(name == r["name"] for name, _ in given_up):
            continue
        a, b = time_at(samples, r["entry_s"]), time_at(samples, r["descent_bottom_s"])
        if a is None or b is None:
            continue
        flown = [x for x in samples if a <= x[0] <= b]
        print(f"   route {r['name']} ({r['entry_s']} -> {r['descent_bottom_s']} m): {b - a:5.2f} s, highest point "
              f"{max(x[5] for x in flown) / 100:.0f} m (bridge {r['bridge']['z0'] / 100:.0f} -> {r['bridge']['z1'] / 100:.0f} m), "
              f"speed at the bottom {flown[-1][2]:.0f} cm/s")
    print("\nhazard hits (AC_HitReceiver grace period starting):")
    hits = [b for a, b in zip(samples, samples[1:]) if b[8] and not a[8]]
    for h in hits:
        print(f"   at {h[1]:5.0f} m, {h[3]:4.1f} m off the line, speed after {h[2]:5.0f} cm/s")
    if not hits:
        print("   none")

    print("\nsudden speed losses (> 12 % in under 0.6 s, on the ground):")
    found = 0
    for a in range(len(samples)):
        for b in range(a + 1, len(samples)):
            if samples[b][0] - samples[a][0] > 0.6:
                break
            if not samples[b][4] and not samples[a][4] and samples[b][2] < 0.88 * samples[a][2] and samples[a][2] > 1500:
                print(f"   {samples[a][1]:5.0f} m -> {samples[b][1]:5.0f} m: {samples[a][2]:5.0f} -> {samples[b][2]:5.0f} cm/s")
                found += 1
                break
    if not found:
        print("   none")


if __name__ == "__main__":
    throttle = json.loads(json.loads(ue.call(T, "GetSectionPropertyValues", {**PERF, "propertyNames": ["bThrottleCPUWhenNotForeground"]})[0])["returnValue"])["bThrottleCPUWhenNotForeground"]
    ue.call(T, "SetSectionProperties", {**PERF, "propertiesJson": json.dumps({"bThrottleCPUWhenNotForeground": False})})
    run_script("debug_auto_roll.py", "on")
    try:
        ground_pads = find_pads()
        samples, rings, given_up = main(ground_pads)
    finally:
        run_script("debug_auto_roll.py", "off")
        ue.call(T, "SetSectionProperties", {**PERF, "propertiesJson": json.dumps({"bThrottleCPUWhenNotForeground": throttle})})
    springs = with_routes([], [] if GROUND_ONLY else ROUTES)
    report(samples, rings, sorted(ground_pads + springs, key=lambda p: p["s"]), given_up)

