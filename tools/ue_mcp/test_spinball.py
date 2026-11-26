"""Spin ball test (needs `debug_spinball_hook.py on` first, then `off` afterwards): runner on the runway at 2500 cm/s, ability auto-activates at 1.5 s."""
import json, math, time, ue
from ue import must, ref
def vec(d): return {"x": d[0], "y": d[1], "z": d[2]}
def props(o, names): return json.loads(json.loads(ue.call("Obj", "get_properties", {"instance": o, "properties": names})[0])["returnValue"])
if json.loads(ue.call("Editor", "IsPIERunning", {})[0])["returnValue"]:
    ue.call("Editor", "StopPIE", {})
ue.call("Editor", "StartPIE", {"options": {"WarmupSeconds": 0.5}})
time.sleep(0.3)
char = [a for a in must(ue.call("Scene", "find_actors", {"name": "", "tag": "", "collision_channels": [],
        "actor_type": ref("/Script/Engine.Character")}), "char", show=0) if "UEDPIE" in a["refPath"]][0]
cmc = must(ue.call("Actor", "get_components", {"actor": char, "component_type": ref("/Script/Engine.CharacterMovementComponent")}), "cmc", show=0)[0]
ball = [c for c in must(ue.call("Actor", "get_components", {"actor": char}), "comps", show=0) if "SpinBallVisual" in c["refPath"]][0]
mesh = [c for c in must(ue.call("Actor", "get_components", {"actor": char, "component_type": ref("/Script/Engine.SkeletalMeshComponent")}), "mesh", show=0)][0]
must(ue.call("Actor", "set_actor_transform", {"actor": char, "xform": {"location": vec((-3800, 4000, 100))}}), "place", show=0)
time.sleep(0.2)
ue.call("Obj", "set_properties", {"instance": cmc, "values": json.dumps({"Velocity": vec((2500, 0, 0))})})
t0 = time.time()
for _ in range(24):
    time.sleep(0.2)
    p = props(cmc, ["Velocity", "GroundFriction", "BrakingFriction"])
    sp = math.sqrt(sum(float(x) ** 2 for x in p["Velocity"].values()))
    print(f"t={time.time()-t0:4.1f} speed={sp:6.0f} groundFriction={p['GroundFriction']:<4} braking={p['BrakingFriction']:<4} "
          f"crouched={props(char, ['bIsCrouched'])['bIsCrouched']} ball={props(ball, ['bVisible'])['bVisible']} mesh={props(mesh, ['bVisible'])['bVisible']}")
ue.call("Editor", "StopPIE", {})
print(ue.call("Logs", "GetLogEntries", {"category": "", "pattern": "SpinBall|AbilitySystem|Accessed None|BP_Runner", "maxEntries": 6})[0][-900:])



