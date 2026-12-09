"""Course run test (needs `debug_hold_forward.py on`, then `off`): spawn on the summit, hold the stick for N seconds
while an autopilot turns the runner towards the course point 40 m ahead every few tenths of a second.
Logs distance along the course, distance off the racing line, speed and rings."""
import json, math, sys, time, ue
from ue import must, ref
SECONDS = float(sys.argv[1]) if len(sys.argv) > 1 else 12
DATA = json.load(open(r"..\..\art\heightmaps\course.json"))
PTS = DATA["points"]
def props(o, n): return json.loads(json.loads(ue.call("Obj", "get_properties", {"instance": o, "properties": n})[0])["returnValue"])
def nearest_s(x, y):
    best = min(PTS, key=lambda p: (p["x"] - x) ** 2 + (p["y"] - y) ** 2)
    return best["s_m"], math.hypot(best["x"] - x, best["y"] - y) / 100

if json.loads(ue.call("Editor", "IsPIERunning", {})[0])["returnValue"]:
    ue.call("Editor", "StopPIE", {})
ue.call("Editor", "StartPIE", {"options": {"WarmupSeconds": 0.5}})
time.sleep(0.5)
char = [a for a in must(ue.call("Scene", "find_actors", {"name": "", "tag": "", "collision_channels": [],
        "actor_type": ref("/Script/Engine.Character")}), "char", show=0) if "UEDPIE" in a["refPath"]][0]
cmc = must(ue.call("Actor", "get_components", {"actor": char, "component_type": ref("/Script/Engine.CharacterMovementComponent")}), "cmc", show=0)[0]
rc = [c for c in must(ue.call("Actor", "get_components", {"actor": char}), "comps", show=0) if "RingCollector" in c["refPath"]][0]
t0 = time.time()
while time.time() - t0 < SECONDS:
    time.sleep(0.25)
    l = json.loads(ue.call("Actor", "get_actor_transform", {"actor": char})[0])["returnValue"]["location"]
    p = props(cmc, ["Velocity", "MovementMode"])
    sp = math.sqrt(sum(float(v) ** 2 for v in p["Velocity"].values()))
    s, off = nearest_s(l["x"], l["y"])
    tgt = min(PTS, key=lambda q: abs(q["s_m"] - (s + 40)))           # autopilot: face the course 40 m ahead
    yaw = math.degrees(math.atan2(tgt["y"] - l["y"], tgt["x"] - l["x"]))
    rot = json.loads(ue.call("Actor", "get_actor_transform", {"actor": char})[0])["returnValue"]["rotation"]
    ue.call("Actor", "set_actor_transform", {"actor": char, "xform": {"location": l, "rotation": {"pitch": rot["pitch"], "yaw": yaw, "roll": rot["roll"]}}})
    print(f"t={time.time() - t0:4.1f}s  along={s:6.0f} m  off-line={off:5.1f} m  speed={sp:5.0f}  rings={props(rc, ['RingCount'])['RingCount']:3}  {p['MovementMode']}")
ue.call("Editor", "StopPIE", {})

