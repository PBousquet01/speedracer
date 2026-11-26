"""Open world gameplay test: start rings, canyon boost pad, mountain spring -> floating step."""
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
rc = [c for c in must(ue.call("Actor", "get_components", {"actor": char}), "comps", show=0) if "RingCollector" in c["refPath"]][0]
def loc(): return json.loads(ue.call("Actor", "get_actor_transform", {"actor": char})[0])["returnValue"]["location"]
def place(p, v=(0, 0, 0)):
    """Teleport, then keep re-placing until World Partition has streamed the ground in and the runner stands on it."""
    for _ in range(20):
        must(ue.call("Actor", "set_actor_transform", {"actor": char, "xform": {"location": vec(p)}}), "place", show=0)
        ue.call("Obj", "set_properties", {"instance": cmc, "values": json.dumps({"Velocity": vec((0, 0, 0))})})
        time.sleep(0.5)
        l = loc()
        if props(cmc, ["MovementMode"])["MovementMode"] == "MOVE_Walking" and abs(l["z"] - L.ground_z(l["x"], l["y"]) - 92) < 40:
            break
    ue.call("Obj", "set_properties", {"instance": cmc, "values": json.dumps({"Velocity": vec(v)})})

print("A) start ring circle: run through one ring")
sx, sy = world(0.18, 0.18)
place((sx + 1200, sy, L.ground_z(sx + 1200, sy) + 100), (1500, 0, 0))
time.sleep(0.6)
print("   rings:", props(rc, ["RingCount"])["RingCount"])

print("B) canyon boost pad 1 (enter at 1500 cm/s heading north, 2 m before it)")
bx, by = world(0.90, 0.85)
place((bx, by + 200, L.ground_z(bx, by + 200) + 100), (0, -1500, 0))
top = 0
for _ in range(6):
    time.sleep(0.15); top = max(top, speed(props(cmc, ["Velocity"])["Velocity"]))
print("   top speed:", round(top))

print("C) mountain spring 1 -> step 1")
mx, my = world(0.78, 0.18)
stx, sty = mx + 15000 * math.cos(math.radians(210)), my + 15000 * math.sin(math.radians(210))
fx, fy = stx - 1000, sty + 1000                       # same rule as build_gameplay.py for the first spring
d = math.hypot(stx - fx, sty - fy)
spx, spy = stx - (stx - fx) / d * 1000, sty - (sty - fy) / d * 1000
place((spx - 1500, spy, L.ground_z(spx - 1500, spy) + 120))      # wait for the terrain, 15 m away from the spring
must(ue.call("Actor", "set_actor_transform", {"actor": char, "xform": {"location": vec((spx, spy, L.ground_z(spx, spy) + 250))}}), "onto spring", show=0)
step_top = L.ground_z(stx, sty) + 1200
for _ in range(14):
    time.sleep(0.2)
    l = loc()
    print(f"   dist to step centre={math.hypot(l['x'] - stx, l['y'] - sty):6.0f}  height over step top={l['z'] - step_top:6.0f}  {props(cmc, ['MovementMode'])['MovementMode']}")
ue.call("Editor", "StopPIE", {})



