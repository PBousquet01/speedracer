"""Coast test on the flat runway: start at V, no input, sample speed."""
import json, math, sys, time, ue
from ue import must, ref
V = float(sys.argv[1]) if len(sys.argv) > 1 else 2600.0
def vec(d): return {"x": d[0], "y": d[1], "z": d[2]}
if json.loads(ue.call("Editor", "IsPIERunning", {})[0])["returnValue"]:
    ue.call("Editor", "StopPIE", {})
ue.call("Editor", "StartPIE", {"options": {"WarmupSeconds": 1.0}})
time.sleep(1.5)
char = [a for a in must(ue.call("Scene", "find_actors", {"name": "", "tag": "", "collision_channels": [],
        "actor_type": ref("/Script/Engine.Character")}), "char", show=0) if "UEDPIE" in a["refPath"]][0]
cmc = must(ue.call("Actor", "get_components", {"actor": char, "component_type": ref("/Script/Engine.CharacterMovementComponent")}), "cmc", show=0)[0]
print(ue.call("Obj", "get_properties", {"instance": cmc, "properties": ["MaxWalkSpeed", "BrakingFriction", "bUseSeparateBrakingFriction", "BrakingDecelerationWalking", "GroundFriction"]})[0])
must(ue.call("Actor", "set_actor_transform", {"actor": char, "xform": {"location": vec((-3800, 4000, 100))}}), "place", show=0)
time.sleep(0.4)
must(ue.call("Obj", "set_properties", {"instance": cmc, "values": json.dumps({"Velocity": vec((V, 0, 0))})}), "speed", show=0)
t0 = time.time()
for _ in range(8):
    p = json.loads(json.loads(ue.call("Obj", "get_properties", {"instance": cmc, "properties": ["Velocity"]})[0])["returnValue"])
    v = p["Velocity"]; print(f"t={time.time()-t0:4.2f} speed={math.sqrt(sum(float(x)**2 for x in v.values())):6.0f}")
ue.call("Editor", "StopPIE", {})
