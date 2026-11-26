"""Loop test: start at the bottom of TestLoop with speed V, no input, sample the trajectory."""
import json, math, sys, time, ue
from ue import must, ref
V = float(sys.argv[1]) if len(sys.argv) > 1 else 2600.0
CX, Y = 1000.0, 4000.0

def vec(d): return {"x": d[0], "y": d[1], "z": d[2]}
def props(obj, names):
    return json.loads(json.loads(ue.call("Obj", "get_properties", {"instance": obj, "properties": names})[0])["returnValue"])

if json.loads(ue.call("Editor", "IsPIERunning", {})[0])["returnValue"]:
    ue.call("Editor", "StopPIE", {})
ue.call("Editor", "StartPIE", {"options": {"WarmupSeconds": 1.0}})
time.sleep(1.5)
char = [a for a in must(ue.call("Scene", "find_actors", {"name": "", "tag": "", "collision_channels": [],
        "actor_type": ref("/Script/Engine.Character")}), "char", show=0) if "UEDPIE" in a["refPath"]][0]
cmc = must(ue.call("Actor", "get_components", {"actor": char, "component_type": ref("/Script/Engine.CharacterMovementComponent")}), "cmc", show=0)[0]
must(ue.call("Actor", "set_actor_transform", {"actor": char, "xform": {"location": vec((CX, Y, 100))}}), "place", show=0)
time.sleep(0.4)
must(ue.call("Obj", "set_properties", {"instance": cmc, "values": json.dumps({"Velocity": vec((V, 0, 0))})}), "speed", show=0)
t0 = time.time()
maxz = 0
for _ in range(30):

    tr = json.loads(ue.call("Actor", "get_actor_transform", {"actor": char})[0])["returnValue"]
    p = props(cmc, ["Velocity", "MovementMode"]) if _ % 3 == 0 else p
    v = p["Velocity"]; sp = math.sqrt(sum(float(x) ** 2 for x in v.values()))
    l, r = tr["location"], tr["rotation"]
    maxz = max(maxz, l["z"])
    print(f"t={time.time()-t0:4.1f}  x={l['x']:7.0f} z={l['z']:6.0f}  pitch={r['pitch']:6.1f} roll={r['roll']:6.1f}  speed={sp:6.0f}  {p['MovementMode']}")
print("max height:", round(maxz))
ue.call("Editor", "StopPIE", {})


