"""Downhill feel test (needs `debug_hold_forward.py on`, then `off`): stick held, speed over time
on the valley road (downhill) vs the speed plain (flat)."""
import json, math, time, ue
import levelkit as L
from ue import must, ref
W = 201600.0
def world(u, v): return (u - 0.5) * W, (v - 0.5) * W
def vec(d): return {"x": d[0], "y": d[1], "z": d[2]}
def props(o, n): return json.loads(json.loads(ue.call("Obj", "get_properties", {"instance": o, "properties": n})[0])["returnValue"])
def speed(v): return math.sqrt(sum(float(x) ** 2 for x in v.values()))

if json.loads(ue.call("Editor", "IsPIERunning", {})[0])["returnValue"]:
    ue.call("Editor", "StopPIE", {})
ue.call("Editor", "StartPIE", {"options": {"WarmupSeconds": 1.0}})
time.sleep(1.5)
char = [a for a in must(ue.call("Scene", "find_actors", {"name": "", "tag": "", "collision_channels": [],
        "actor_type": ref("/Script/Engine.Character")}), "char", show=0) if "UEDPIE" in a["refPath"]][0]
cmc = must(ue.call("Actor", "get_components", {"actor": char, "component_type": ref("/Script/Engine.CharacterMovementComponent")}), "cmc", show=0)[0]

def run(name, x, y, yaw_deg, seconds=6):
    for _ in range(20):                     # wait until the ground is streamed in and we stand on it
        ue.call("Actor", "set_actor_transform", {"actor": char, "xform": {"location": vec((x, y, L.ground_z(x, y) + 110)),
                "rotation": {"pitch": 0, "yaw": yaw_deg, "roll": 0}}})
        ue.call("Obj", "set_properties", {"instance": cmc, "values": json.dumps({"Velocity": vec((0, 0, 0))})})
        time.sleep(0.5)
        if props(cmc, ["MovementMode"])["MovementMode"] == "MOVE_Walking":
            break
    t0, out = time.time(), []
    while time.time() - t0 < seconds:
        time.sleep(0.5)
        out.append(f"{time.time() - t0:3.1f}s:{speed(props(cmc, ['Velocity'])['Velocity']):5.0f}")
    print(f"{name:22}", "  ".join(out))

ax, ay = world(0.24, 0.24); bx, by = world(0.72, 0.62)
road = math.degrees(math.atan2(by - ay, bx - ax))
run("downhill (valley road)", ax + (bx - ax) * 0.06, ay + (by - ay) * 0.06, road)
run("flat (speed plain)", 12000, 64000, 180)
ue.call("Editor", "StopPIE", {})

