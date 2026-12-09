"""The perfect run: plays L_OpenWorld from the summit to the finish with the best technique and reports how it feels.

- Technique (debug_auto_roll hook): stick held, roll while descending, stand up while climbing.
- Steering: an autopilot turns the runner towards the course point ahead (look-ahead grows with speed).
- Report: finish time, speed every 100 m, every jump (take-off, flight, speed kept on landing), every sudden speed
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


def main():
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
            samples.append((time.time() - t0, s, speed, off, p["MovementMode"] == "MOVE_Falling", l["z"]))
            if s >= LENGTH - 15:
                break
            look = max(15.0, speed / 100 * 0.45)                     # metres ahead: ~0.45 s of travel
            tx, ty = point_at(s + look)
            yaw = math.degrees(math.atan2(ty - l["y"], tx - l["x"]))
            ue.call("Actor", "set_actor_transform", {"actor": char, "xform": {"location": l,
                    "rotation": {"pitch": tr["rotation"]["pitch"], "yaw": yaw, "roll": tr["rotation"]["roll"]}}})
        try:
            rings = props(rc, ["RingCount"])["RingCount"]
        except Exception:
            rings = "?"
    finally:
        ue.call("Editor", "StopPIE", {})
    return samples, rings


def report(samples, rings):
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
                print(f"   at {samples[i][1]:5.0f} m: take-off {before:5.0f}, flight {dist:4.0f} m, landing {after:5.0f} cm/s "
                      f"({100 * after / max(peak, 1):3.0f} % of the speed in the air)")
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
        samples, rings = main()
    finally:
        run_script("debug_auto_roll.py", "off")
        ue.call(T, "SetSectionProperties", {**PERF, "propertiesJson": json.dumps({"bThrottleCPUWhenNotForeground": throttle})})
    report(samples, rings)

