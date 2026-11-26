"""Track test: boost pad + rings, spring, quarter-pipe."""
import json, math, time, ue
from ue import must, ref
Y = -8000.0
def vec(d): return {"x": d[0], "y": d[1], "z": d[2]}
def props(o, names): return json.loads(json.loads(ue.call("Obj", "get_properties", {"instance": o, "properties": names})[0])["returnValue"])
def speed(v): return math.sqrt(sum(float(x) ** 2 for x in v.values()))

if json.loads(ue.call("Editor", "IsPIERunning", {})[0])["returnValue"]:
    ue.call("Editor", "StopPIE", {})
ue.call("Editor", "StartPIE", {"options": {"WarmupSeconds": 0.5}})
time.sleep(1.0)
char = [a for a in must(ue.call("Scene", "find_actors", {"name": "", "tag": "", "collision_channels": [],
        "actor_type": ref("/Script/Engine.Character")}), "char", show=0) if "UEDPIE" in a["refPath"]][0]
cmc = must(ue.call("Actor", "get_components", {"actor": char, "component_type": ref("/Script/Engine.CharacterMovementComponent")}), "cmc", show=0)[0]
rc = [c for c in must(ue.call("Actor", "get_components", {"actor": char}), "comps", show=0) if "RingCollector" in c["refPath"]][0]
def loc(): return json.loads(ue.call("Actor", "get_actor_transform", {"actor": char})[0])["returnValue"]["location"]
def place(p, v):
    must(ue.call("Actor", "set_actor_transform", {"actor": char, "xform": {"location": vec(p)}}), "place", show=0)
    time.sleep(0.3)
    ue.call("Obj", "set_properties", {"instance": cmc, "values": json.dumps({"Velocity": vec(v)})})

print("A) boost pad + ring row (enter at 1000 cm/s)")
place((-400, Y, 100), (1000, 0, 0))
top = 0
for _ in range(10):
    time.sleep(0.15)
    s = speed(props(cmc, ["Velocity"])["Velocity"]); top = max(top, s)
    print(f"   x={loc()['x']:6.0f} speed={s:5.0f} rings={props(rc, ['RingCount'])['RingCount']}")
print("   top speed:", round(top))

print("B) spring (drop onto it)")
place((5000, Y, 160), (0, 0, 0))
maxz = 0
for _ in range(8):
    time.sleep(0.15)
    l = loc(); maxz = max(maxz, l["z"])
    print(f"   z={l['z']:6.0f} vz={float(props(cmc, ['Velocity'])['Velocity'].get('Z', props(cmc, ['Velocity'])['Velocity'].get('z'))):6.0f} rings={props(rc, ['RingCount'])['RingCount']}")
print("   max height:", round(maxz))

print("C) quarter-pipe (enter at 3500 cm/s)")
place((7500, Y, 100), (3500, 0, 0))
for _ in range(10):
    time.sleep(0.15)
    l = loc()
    print(f"   x={l['x']:6.0f} z={l['z']:6.0f} speed={speed(props(cmc, ['Velocity'])['Velocity']):5.0f}")
ue.call("Editor", "StopPIE", {})
