"""Open world zone test: valley kicker 1 launches the runner (start 3 m before it at 4000 cm/s); the half-pipe sends it back."""
import json, math, time, ue
import levelkit as L
from ue import must, ref
W = 201600.0
def world(u, v): return (u - 0.5) * W, (v - 0.5) * W
def vec(d): return {"x": d[0], "y": d[1], "z": d[2]}
def props(o, n): return json.loads(json.loads(ue.call("Obj", "get_properties", {"instance": o, "properties": n})[0])["returnValue"])

if json.loads(ue.call("Editor", "IsPIERunning", {})[0])["returnValue"]:
    ue.call("Editor", "StopPIE", {})
ue.call("Editor", "StartPIE", {"options": {"WarmupSeconds": 1.0}})
time.sleep(1.5)
char = [a for a in must(ue.call("Scene", "find_actors", {"name": "", "tag": "", "collision_channels": [],
        "actor_type": ref("/Script/Engine.Character")}), "char", show=0) if "UEDPIE" in a["refPath"]][0]
cmc = must(ue.call("Actor", "get_components", {"actor": char, "component_type": ref("/Script/Engine.CharacterMovementComponent")}), "cmc", show=0)[0]
def loc(): return json.loads(ue.call("Actor", "get_actor_transform", {"actor": char})[0])["returnValue"]["location"]

def run(name, start, vel, samples=12, dt=0.15):
    must(ue.call("Actor", "set_actor_transform", {"actor": char, "xform": {"location": vec(start)}}), "place", show=0)
    time.sleep(1.0)                                   # let World Partition stream the terrain in
    ue.call("Obj", "set_properties", {"instance": cmc, "values": json.dumps({"Velocity": vec(vel)})})
    print(name)
    for _ in range(samples):
        time.sleep(dt)
        l = loc(); m = props(cmc, ["MovementMode"])["MovementMode"]
        print(f"   x={l['x']:8.0f} y={l['y']:8.0f} z={l['z']:7.0f}  above ground={l['z'] - L.ground_z(l['x'], l['y']):6.0f}  {m}")

ax, ay = world(0.24, 0.24); bx, by = world(0.72, 0.62)
yaw = math.atan2(by - ay, bx - ax)
kx, ky = ax + (bx - ax) * 0.30, ay + (by - ay) * 0.30
sx, sy = kx - 300 * math.cos(yaw), ky - 300 * math.sin(yaw)
run("Valley kicker 1 (4000 cm/s)", (sx, sy, L.ground_z(sx, sy) + 110), (4000 * math.cos(yaw), 4000 * math.sin(yaw), 0))
run("Half-pipe (2500 cm/s towards side A)", (15000, 64000, L.ground_z(15000, 64000) + 110), (2500, 0, 0))
ue.call("Editor", "StopPIE", {})



