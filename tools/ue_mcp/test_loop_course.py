"""Task C10 check (L_OpenWorld): the corkscrew loop on the finish stretch can be ridden all the way round.

Starts Play, puts the runner on the loop's entry lane LEAD_M before its boost pad, facing down the course at a running
speed, no stick (on steep ground the stick does nothing anyway: AC_SurfaceAlignment.IsOnSteepSurface, task C10); samples its height above the entry and its sideways offset from the entry lane. Checks:
  1. it climbs past the top of the loop (≥ 90 % of the loop's height) while staying on the band (walking, not falling);
  2. when it is back down, it is on the exit lane (about LOOP_SHIFT_CM to the left), still moving fast.
Run from tools/ue_mcp: python test_loop_course.py      (L_OpenWorld open)
"""
import json, math, os, time
import ue
import levelkit as L
from ue import must
from test_race import props, pie_actor, location, check, T, PERF

HERE = os.path.dirname(os.path.abspath(__file__))
LOOP_S_M, LOOP_LANE_M, LOOP_RADIUS_CM, LOOP_SHIFT_CM, PAD_BEFORE_M = 3140, -8, 1000, 1600, 15   # as in build_course.py
LEAD_M = 10
START_SPEED = 3000.0          # cm/s towards the pad, a normal running speed; the pad does the rest


def main():
    results = []
    pts = json.load(open(os.path.join(HERE, "..", "..", "art", "heightmaps", "course.json")))["points"]
    p = pts[LOOP_S_M // 10]
    h = math.radians(p["heading_deg"])
    left = (-math.sin(h), math.cos(h))
    ex, ey = p["x"] + left[0] * LOOP_LANE_M * 100, p["y"] + left[1] * LOOP_LANE_M * 100      # loop entry point
    back = (PAD_BEFORE_M + LEAD_M) * 100
    if json.loads(ue.call("Editor", "IsPIERunning", {})[0])["returnValue"]:
        ue.call("Editor", "StopPIE", {})
    ue.call("Editor", "StartPIE", {"options": {"WarmupSeconds": 0.5}})
    try:
        time.sleep(4.5)
        char = pie_actor("/Script/Engine.Character")
        cmc = must(ue.call("Actor", "get_components", {"actor": char, "component_type": ue.ref("/Script/Engine.CharacterMovementComponent")}), "cmc", show=0)[0]
        sx, sy = ex - math.cos(h) * back, ey - math.sin(h) * back
        ground = L.ground_z(ex, ey)                                      # the loop's entry height
        start = {"x": sx, "y": sy, "z": L.ground_z(sx, sy) + 100}
        rot = {"pitch": 0, "yaw": p["heading_deg"], "roll": 0}
        ue.call("Actor", "set_actor_transform", {"actor": char, "xform": {"location": start, "rotation": rot}})
        time.sleep(1.5)                                                # World Partition streams the loop in
        ue.call("Actor", "set_actor_transform", {"actor": char, "xform": {"location": start, "rotation": rot}})
        time.sleep(0.3)
        ue.call("Obj", "set_properties", {"instance": cmc, "values": json.dumps(
            {"Velocity": {"x": math.cos(h) * START_SPEED, "y": math.sin(h) * START_SPEED, "z": 0}})})
        samples, t0 = [], time.time()
        while time.time() - t0 < 6:
            l = location(char)
            m = props(cmc, ["MovementMode", "Velocity"])
            side = (l["x"] - ex) * left[0] + (l["y"] - ey) * left[1]
            samples.append((time.time() - t0, l["z"] - ground, side, m["MovementMode"], math.sqrt(sum(v * v for v in m["Velocity"].values()))))
        top = max(samples, key=lambda s: s[1])
        print("  t     height  side   mode            speed")
        for s in samples[::3]:
            print(f"  {s[0]:4.1f}  {s[1] / 100:6.1f} {s[2] / 100:6.1f}  {s[3]:<15} {s[4]:5.0f}")
        on_band = all(s[3] == "MOVE_Walking" for s in samples if s[1] > 300 and s[0] <= top[0])
        results.append(check("climbs over the top of the loop, held to the band", top[1] > 0.9 * 2 * LOOP_RADIUS_CM and on_band,
                             f"(highest {top[1] / 100:.1f} m of {2 * LOOP_RADIUS_CM / 100:.0f} m, walking all the way up: {on_band})"))
        # read at the moment it is back down (with no stick the runner then brakes to a stop, as anyone letting go)
        end = next((s for s in samples if s[0] > top[0] and s[1] < 100), samples[-1])
        results.append(check("comes out on the exit lane, on the ground, still fast",
                             abs(end[2] - LOOP_SHIFT_CM) < 500 and end[1] < 300 and end[4] > 2000,
                             f"(side {end[2] / 100:.1f} m (exit lane {LOOP_SHIFT_CM / 100:.0f} m), height {end[1] / 100:.1f} m, speed {end[4]:.0f} cm/s)"))
    finally:
        ue.call("Editor", "StopPIE", {})
    print(f"\n{sum(results)}/{len(results)} checks passed")


if __name__ == "__main__":
    throttle = json.loads(json.loads(ue.call(T, "GetSectionPropertyValues", {**PERF, "propertyNames": ["bThrottleCPUWhenNotForeground"]})[0])["returnValue"])["bThrottleCPUWhenNotForeground"]
    ue.call(T, "SetSectionProperties", {**PERF, "propertiesJson": json.dumps({"bThrottleCPUWhenNotForeground": False})})
    try:
        main()
    finally:
        ue.call(T, "SetSectionProperties", {**PERF, "propertiesJson": json.dumps({"bThrottleCPUWhenNotForeground": throttle})})
