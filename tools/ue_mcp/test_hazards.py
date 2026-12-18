"""Tasks B7 + B8 check (L_OpenWorld): hazards hit the runner, a hit costs speed, then a short grace period.

Starts Play, waits for GO, then without touching the keyboard:
  1. runner put just before spike strip 1, moving 30 m/s into it: it loses about half its speed and is hopped up;
  2. dropped back onto the same strip at once (still invulnerable): the second hit is ignored (no new hop);
  3. after InvulnerableSeconds the grace period is over;
  4. boulder 1 moves by itself (InterpToMovement), and touching it is a hit too.
Run from tools/ue_mcp: python test_hazards.py      (L_OpenWorld open, no debug hook needed)
"""
import json, math, time
import ue
from ue import must, ref
from test_race import props, pie_actor, location, check, T, PERF

ENTRY_SPEED = 3000.0          # cm/s, horizontal
RUN_UP_CM = 400               # the runner starts this far before the strip's centre


def place(char, cmc, at, heading_deg, speed=None):
    """Teleport the runner (feet just above the ground) and, if `speed`, give it a horizontal velocity along heading.
    Setting a property through the editor tools re-runs the runner's construction script, which recreates its
    components and drops their running timers: only set the speed before the hit whose grace period is checked."""
    h = math.radians(heading_deg)
    ue.call("Actor", "set_actor_transform", {"actor": char, "xform": {"location": at,
            "rotation": {"pitch": 0, "yaw": heading_deg, "roll": 0}}})
    if speed is not None:
        ue.call("Obj", "set_properties", {"instance": cmc, "values": json.dumps(
            {"Velocity": {"X": math.cos(h) * speed, "Y": math.sin(h) * speed, "Z": 0}})})


def horizontal_speed(cmc):
    v = props(cmc, ["Velocity"])["Velocity"]
    return math.hypot(v["x"], v["y"]), v["z"]


def editor_pose(label):
    a = must(ue.call("Scene", "find_actors", {"name": label, "tag": "", "collision_channels": []}), label, show=0)[0]
    return json.loads(ue.call("Actor", "get_actor_transform", {"actor": a})[0])["returnValue"]


def main():
    results = []
    spikes, boulder = editor_pose("Course_Hazard_Spikes_1"), editor_pose("Course_Hazard_Boulder_1")
    yaw = spikes["rotation"]["yaw"]
    h = math.radians(yaw)
    sl = spikes["location"]
    before = {"x": sl["x"] - math.cos(h) * RUN_UP_CM, "y": sl["y"] - math.sin(h) * RUN_UP_CM, "z": sl["z"] + 160}
    if json.loads(ue.call("Editor", "IsPIERunning", {})[0])["returnValue"]:
        ue.call("Editor", "StopPIE", {})
    ue.call("Editor", "StartPIE", {"options": {"WarmupSeconds": 0.5}})
    try:
        time.sleep(4.5)                                   # countdown: the runner is frozen until GO
        char = pie_actor("/Script/Engine.Character")
        comps = must(ue.call("Actor", "get_components", {"actor": char}), "comps", show=0)
        cmc = [c for c in comps if "CharMoveComp" in c["refPath"] or "CharacterMovement" in c["refPath"]][0]
        receiver = [c for c in comps if "HitReceiver" in c["refPath"]][0]

        place(char, cmc, before, yaw, ENTRY_SPEED)
        time.sleep(0.25)
        speed, vz = horizontal_speed(cmc)
        hit = props(receiver, ["bIsInvulnerable"])["bIsInvulnerable"]
        results.append(check("spikes: hit costs about half the speed, small hop", hit and speed < 0.7 * ENTRY_SPEED and vz > 150,
                             f"(invulnerable {hit}, {ENTRY_SPEED:.0f} -> {speed:.0f} cm/s, vertical {vz:.0f} cm/s)"))

        speed_before, _ = horizontal_speed(cmc)
        place(char, cmc, {**sl, "z": sl["z"] + 160}, yaw)   # out of the strip and dropped straight back onto it
        time.sleep(0.25)
        speed, vz = horizontal_speed(cmc)
        results.append(check("second hit during the grace period is ignored (no new hop)", vz < 100,
                             f"(vertical {vz:.0f} cm/s, horizontal {speed_before:.0f} -> {speed:.0f} cm/s)"))

        time.sleep(1.0)
        hit = props(receiver, ["bIsInvulnerable"])["bIsInvulnerable"]
        results.append(check("grace period over after InvulnerableSeconds", not hit))

        bl = boulder["location"]
        ue.call("Actor", "set_actor_transform", {"actor": char, "xform": {"location": {**bl, "z": bl["z"] + 2000}}})
        time.sleep(1.0)                                   # World Partition streams the boulder in
        rock = [a for a in must(ue.call("Scene", "find_actors", {"name": "", "tag": "", "collision_channels": [],
                "actor_type": ref("/Game/Game/World/BP_Hazard_Boulder.BP_Hazard_Boulder_C")}), "rocks", show=0) if "UEDPIE" in a["refPath"]]
        rock = min(rock, key=lambda a: sum((location(a)[k] - bl[k]) ** 2 for k in "xy"))
        p0 = location(rock)
        time.sleep(0.5)
        p1 = location(rock)
        moved = math.dist((p0["x"], p0["y"]), (p1["x"], p1["y"]))
        results.append(check("boulder rolls across the lane by itself", moved > 100, f"({moved:.0f} cm in 0.5 s)"))
        ue.call("Actor", "set_actor_transform", {"actor": char, "xform": {"location": location(rock)}})
        time.sleep(0.2)
        hit = props(receiver, ["bIsInvulnerable"])["bIsInvulnerable"]
        results.append(check("touching the boulder is a hit", hit))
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
