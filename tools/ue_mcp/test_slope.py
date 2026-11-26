"""Slope test: same starting speed (1000 cm/s), no input, measure speed after 0.5 s
on flat ground, downhill and uphill on TestRamp_20deg."""
import json, math, time, ue
from ue import must, ref

S, C = math.sin(math.radians(20)), math.cos(math.radians(20))
CASES = {
    "flat":     ((0, 0, 120),        (1000, 0, 0)),
    "downhill": ((800, -4000, 1160),  (-1000 * C, 0, -1000 * S)),
    "uphill":   ((-800, -4000, 580),  (1000 * C, 0, 1000 * S)),
}

def vec(d): return {"x": d[0], "y": d[1], "z": d[2]}

if json.loads(ue.call("Editor", "IsPIERunning", {})[0])["returnValue"]:
    ue.call("Editor", "StopPIE", {})
print(ue.call("Editor", "StartPIE", {"options": {"WarmupSeconds": 1.0}})[0][:120])
time.sleep(1.5)
char = [a for a in must(ue.call("Scene", "find_actors", {"name": "", "tag": "", "collision_channels": [],
        "actor_type": ref("/Script/Engine.Character")}), "char", show=0) if "UEDPIE" in a["refPath"]][0]
cmc = must(ue.call("Actor", "get_components", {"actor": char, "component_type": ref("/Script/Engine.CharacterMovementComponent")}), "cmc", show=0)[0]

for name, (loc, vel) in CASES.items():
    must(ue.call("Actor", "set_actor_transform", {"actor": char, "xform": {"location": vec(loc)}}), "place " + name, show=0)
    time.sleep(0.4)  # settle on the ground
    must(ue.call("Obj", "set_properties", {"instance": cmc, "values": json.dumps({"Velocity": vec(vel)})}), "set velocity", show=0)
    time.sleep(0.5)
    v = json.loads(json.loads(ue.call("Obj", "get_properties", {"instance": cmc, "properties": ["Velocity", "MovementMode"]})[0])["returnValue"])
    vv = v["Velocity"]
    speed = math.sqrt(vv["X"]**2 + vv["Y"]**2 + vv["Z"]**2) if "X" in vv else math.sqrt(vv["x"]**2 + vv["y"]**2 + vv["z"]**2)
    print(f"{name:9} speed after 0.5s: {speed:7.1f} cm/s   mode={v.get('MovementMode')}")
ue.call("Editor", "StopPIE", {})
