"""The perfect run: plays L_OpenWorld from the summit to the finish with the best technique and reports how it feels.

- Technique (debug_auto_roll hook): stick held, roll while descending, stand up while climbing.
- Steering: an autopilot picks a target: the course point ahead (look-ahead grows with speed), or, from PAD_APPROACH_M
  before a boost pad, the pad itself (pads are small; the pad then turns the runner along its own axis). After a jump
  pad it follows the pad's axis (= the ramp's) until the landing. The runner's velocity turns slowly (almost no ground
  friction), so the autopilot steers the VELOCITY: it faces past the target by STEER_GAIN x the heading error.
  It only turns the runner (look_at): moving it would snap it back to where it was one poll ago (that is what lost
  the runner at 335 m in an earlier version: snapped back into a ramp, it fell through the world).
- Report: finish time, speed every 100 m, boost pads hit or missed, every jump (take-off, flight, landing point vs
  the hill's descent from jumps.json, speed kept on landing), every sudden speed
  loss (> 12 % in under 0.6 s) with its location, rings collected, worst distance from the racing line.
The hook and the editor's background-CPU setting are always restored, even if the run fails.

Run from tools/ue_mcp:  python test_perfect_run.py [timeout_seconds]   (editor open on L_OpenWorld)
"""
import json, math, os, subprocess, sys, time
import ue
from ue import must, ref

HERE = os.path.dirname(os.path.abspath(__file__))
TIMEOUT = float(sys.argv[1]) if len(sys.argv) > 1 else 120
DATA = json.load(open(os.path.join(HERE, "..", "..", "art", "heightmaps", "course.json")))
PTS, LENGTH = DATA["points"], DATA["length_m"]
JUMPS = json.load(open(os.path.join(HERE, "..", "..", "art", "heightmaps", "jumps.json")))["jumps"]
PAD_APPROACH_M = 120         # start following a pad's axis this far before it
AXIS_LOOKAHEAD_S = 0.6       # after a jump pad: target this far ahead (seconds of travel, at least 25 m) on its axis
STEER_GAIN, STEER_MAX_DEG = 2.0, 60.0
PAD_HIT_CM = 120             # runner centre passed closer than this to the pad centre = pad hit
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
    """Boost pads of the level (editor world): label, x, y, yaw, course distance, and for a jump pad the landing s."""
    pads = []
    for a in must(ue.call("Scene", "find_actors", {"name": "", "tag": "", "collision_channels": [],
                  "actor_type": ref("/Game/Game/World/BP_BoostPad.BP_BoostPad_C")}), "pads", show=0):
        if "UEDPIE" in a["refPath"]:
            continue
        label = json.loads(ue.call("Actor", "get_label", {"actor": a})[0])["returnValue"]
        tr = json.loads(ue.call("Actor", "get_actor_transform", {"actor": a})[0])["returnValue"]
        x, y = tr["location"]["x"], tr["location"]["y"]
        n = int(label.split("_")[1][4:]) if label.startswith("Course_Jump") else None
        pads.append(dict(label=label, x=x, y=y, yaw=tr["rotation"]["yaw"], s=along(x, y)[0],
                         hold_until=JUMPS[n - 1]["land_s"] if n else None))
    return sorted(pads, key=lambda p: p["s"])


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


def main(pads):
    samples = []
    if json.loads(ue.call("Editor", "IsPIERunning", {})[0])["returnValue"]:
        ue.call("Editor", "StopPIE", {})
    ue.call("Editor", "StartPIE", {"options": {"WarmupSeconds": 0.5}})
    time.sleep(0.5)
    char = [a for a in must(ue.call("Scene", "find_actors", {"name": "", "tag": "", "collision_channels": [],
            "actor_type": ref("/Script/Engine.Character")}), "char", show=0) if "UEDPIE" in a["refPath"]][0]
    cmc = must(ue.call("Actor", "get_components", {"actor": char, "component_type": ref("/Script/Engine.CharacterMovementComponent")}), "cmc", show=0)[0]
    rc = [c for c in must(ue.call("Actor", "get_components", {"actor": char}), "comps", show=0) if "RingCollector" in c["refPath"]][0]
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
            samples.append((time.time() - t0, s, speed, off, p["MovementMode"] == "MOVE_Falling", l["z"], l["x"], l["y"]))
            if s >= LENGTH - 15:
                break
            yaw = math.radians(facing_yaw(l["x"], l["y"], steer_target(s, l["x"], l["y"], speed, pads),
                                          [float(v.get(k, v.get(k.upper(), 0))) for k in ("x", "y")]))
            ue.call("Actor", "look_at", {"actor": char, "target": {"x": l["x"] + math.cos(yaw) * 10000,
                                                                   "y": l["y"] + math.sin(yaw) * 10000, "z": l["z"]}})
        try:
            rings = props(rc, ["RingCount"])["RingCount"]
        except Exception:
            rings = "?"
    finally:
        ue.call("Editor", "StopPIE", {})
    return samples, rings


def seg_dist(ax, ay, bx, by, px, py):
    dx, dy = bx - ax, by - ay
    t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / ((dx * dx + dy * dy) or 1.0)))
    return math.hypot(ax + dx * t - px, ay + dy * t - py)


def report(samples, rings, pads):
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
                where = "" if hill is None else (" ON the descent" if hill["hill_top_s"] < land < hill["descent_bottom_s"]
                                                 else f" NOT on the descent ({hill['hill_top_s']}-{hill['descent_bottom_s']} m)")
                print(f"   at {samples[i][1]:5.0f} m: take-off {before:5.0f}, flight {dist:4.0f} m, lands {land:5.0f} m{where}, "
                      f"landing {after:5.0f} cm/s ({100 * after / max(peak, 1):3.0f} % of the speed in the air)")
            i = j + 1
        else:
            i += 1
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
        pads = find_pads()
        samples, rings = main(pads)
    finally:
        run_script("debug_auto_roll.py", "off")
        ue.call(T, "SetSectionProperties", {**PERF, "propertiesJson": json.dumps({"bThrottleCPUWhenNotForeground": throttle})})
    report(samples, rings, pads)

