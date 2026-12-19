"""Task B9 check (L_OpenWorld): thorny bugs are defeated by rolling into them or landing on them, otherwise they hit.

Starts Play with the debug_auto_roll hook (switched on and off by this script), waits for GO, then:
  1. runner dropped onto bug 4 from 2.5 m: the bug is gone and the runner bounces up, without being hit;
  2. runner put standing against bug 5: the runner is hit (AC_HitReceiver) and the bug is still there;
  3. runner rolling down the steep first descent (the hook rolls while descending): AC_AttackState says attacking;
  4. moved, still rolling, right in front of bug 1: the bug is gone and the runner bounces up.
Bugs 4 and 1 are slowed to a crawl first (their Patrol takes 1000 s): the checks are about the contact rules, and a
bug patrolling at 5 m/s would walk out from under a runner placed by a script with ~0.3 s of delay.
Run from tools/ue_mcp: python test_enemies.py      (L_OpenWorld open)
"""
import json, math, os, subprocess, sys, time
import ue
from ue import must, ref
from test_race import props, location, check, pie_actor, T, PERF

HERE = os.path.dirname(os.path.abspath(__file__))
BUG = "/Game/Game/World/BP_Enemy_Thornbug.BP_Enemy_Thornbug_C"
BUG_1_M, RUN_UP_M = 120, 50   # test 3 starts this far up the course from bug 1 (120 m, on the steep first descent)


def editor_location(label):
    found = must(ue.call("Scene", "find_actors", {"name": label, "tag": "", "collision_channels": []}), label, show=0)
    exact = [a for a in found if json.loads(ue.call("Actor", "get_label", {"actor": a})[0])["returnValue"] == label]
    return location(exact[0])


def pie_bug_near(spot):
    """The Play-world bug closest to an editor position (None if it was destroyed or isn't streamed in)."""
    bugs = [a for a in must(ue.call("Scene", "find_actors", {"name": "", "tag": "", "collision_channels": [],
            "actor_type": ref(BUG)}), "bugs", show=0) or [] if "UEDPIE" in a["refPath"]]
    near = [b for b in bugs if math.dist((location(b)["x"], location(b)["y"]), (spot["x"], spot["y"])) < 1500]
    return near[0] if near else None


def slow_down(bug):
    """Nearly stop a Play-world bug's patrol (8 m in 1000 s). Re-runs its construction script: fine for a bug."""
    patrol = [c for c in must(ue.call("Actor", "get_components", {"actor": bug}), "comps", show=0) if "Patrol" in c["refPath"]][0]
    ue.call("Obj", "set_properties", {"instance": patrol, "values": json.dumps({"Duration": 1000.0})})
    time.sleep(0.2)


def teleport(char, at, yaw=None):
    xform = {"location": at}
    if yaw is not None:
        xform["rotation"] = {"pitch": 0, "yaw": yaw, "roll": 0}
    ue.call("Actor", "set_actor_transform", {"actor": char, "xform": xform})


def main():
    results = []
    spots = {n: editor_location(f"Course_Enemy_Thornbug_{n}") for n in (1, 4, 5)}
    course = json.load(open(os.path.join(HERE, "..", "..", "art", "heightmaps", "course.json")))["points"]
    up = course[(BUG_1_M - RUN_UP_M) // 10]
    if json.loads(ue.call("Editor", "IsPIERunning", {})[0])["returnValue"]:
        ue.call("Editor", "StopPIE", {})
    ue.call("Editor", "StartPIE", {"options": {"WarmupSeconds": 0.5}})
    try:
        time.sleep(4.5)                                          # countdown
        char = pie_actor("/Script/Engine.Character")
        comps = must(ue.call("Actor", "get_components", {"actor": char}), "comps", show=0)
        cmc = [c for c in comps if "CharMoveComp" in c["refPath"] or "CharacterMovement" in c["refPath"]][0]
        receiver = [c for c in comps if "HitReceiver" in c["refPath"]][0]
        attack = [c for c in comps if "AttackState" in c["refPath"]][0]

        # 1. stomp
        teleport(char, {**spots[4], "z": spots[4]["z"] + 2000})
        time.sleep(1.0)                                          # World Partition streams the bug in
        bug = pie_bug_near(spots[4])
        slow_down(bug)
        b = location(bug)
        teleport(char, {**b, "z": b["z"] + 250})
        time.sleep(0.35)
        vz = props(cmc, ["Velocity"])["Velocity"]["z"]
        hit = props(receiver, ["bIsInvulnerable"])["bIsInvulnerable"]
        results.append(check("landing on a bug defeats it and bounces the runner", pie_bug_near(spots[4]) is None and vz > 300 and not hit,
                             f"(bug gone {pie_bug_near(spots[4]) is None}, vertical {vz:.0f} cm/s, hit {hit})"))

        # 2. standing touch
        teleport(char, {**spots[5], "z": spots[5]["z"] + 2000})
        time.sleep(1.0)
        bug = pie_bug_near(spots[5])
        b = location(bug)
        teleport(char, {**b, "z": b["z"] + 100})
        time.sleep(0.3)
        hit = props(receiver, ["bIsInvulnerable"])["bIsInvulnerable"]
        results.append(check("touching a bug standing up is a hit, the bug stays", hit and pie_bug_near(spots[5]) is not None))

        # 3. rolling down to bug 1
        teleport(char, {"x": up["x"], "y": up["y"], "z": up["z"] + 150}, up["heading_deg"])
        deadline = time.time() + 5
        while not props(attack, ["bIsAttacking"])["bIsAttacking"] and time.time() < deadline:
            time.sleep(0.1)
        rolling = props(attack, ["bIsAttacking"])["bIsAttacking"]
        results.append(check("rolling (spin ball) sets AC_AttackState", rolling))

        # 4. roll into bug 1: put the rolling runner 2 m up the course from the bug, same velocity
        bug = pie_bug_near(spots[1])
        slow_down(bug)
        b, h = location(bug), math.radians(up["heading_deg"])
        teleport(char, {"x": b["x"] - math.cos(h) * 200, "y": b["y"] - math.sin(h) * 200, "z": b["z"] + 60})
        time.sleep(0.3)
        vz = props(cmc, ["Velocity"])["Velocity"]["z"]
        results.append(check("rolling into a bug defeats it and bounces the runner", pie_bug_near(spots[1]) is None and vz > 300,
                             f"(bug gone {pie_bug_near(spots[1]) is None}, vertical {vz:.0f} cm/s)"))
    finally:
        ue.call("Editor", "StopPIE", {})
    print(f"\n{sum(results)}/{len(results)} checks passed")


def run_hook(state):
    subprocess.run([sys.executable, os.path.join(HERE, "debug_auto_roll.py"), state], cwd=HERE, check=True, capture_output=True)


if __name__ == "__main__":
    throttle = json.loads(json.loads(ue.call(T, "GetSectionPropertyValues", {**PERF, "propertyNames": ["bThrottleCPUWhenNotForeground"]})[0])["returnValue"])["bThrottleCPUWhenNotForeground"]
    ue.call(T, "SetSectionProperties", {**PERF, "propertiesJson": json.dumps({"bThrottleCPUWhenNotForeground": False})})
    run_hook("on")
    try:
        main()
    finally:
        run_hook("off")
        ue.call(T, "SetSectionProperties", {**PERF, "propertiesJson": json.dumps({"bThrottleCPUWhenNotForeground": throttle})})
