"""Speed camera test: hold the runner at 4000 cm/s on the runway, read arm length and FOV."""
import json, time, ue
from ue import must, ref
def vec(d): return {"x": d[0], "y": d[1], "z": d[2]}
def props(o, names): return json.loads(json.loads(ue.call("Obj", "get_properties", {"instance": o, "properties": names})[0])["returnValue"])
if json.loads(ue.call("Editor", "IsPIERunning", {})[0])["returnValue"]:
    ue.call("Editor", "StopPIE", {})
ue.call("Editor", "StartPIE", {"options": {"WarmupSeconds": 0.5}})
time.sleep(1.0)
char = [a for a in must(ue.call("Scene", "find_actors", {"name": "", "tag": "", "collision_channels": [],
        "actor_type": ref("/Script/Engine.Character")}), "char", show=0) if "UEDPIE" in a["refPath"]][0]
cmc = must(ue.call("Actor", "get_components", {"actor": char, "component_type": ref("/Script/Engine.CharacterMovementComponent")}), "cmc", show=0)[0]
arm = must(ue.call("Actor", "get_components", {"actor": char, "component_type": ref("/Script/Engine.SpringArmComponent")}), "arm", show=0)[0]
cam = must(ue.call("Actor", "get_components", {"actor": char, "component_type": ref("/Script/Engine.CameraComponent")}), "cam", show=0)[0]
print("at rest:  arm", props(arm, ["TargetArmLength"])["TargetArmLength"], " fov", props(cam, ["FieldOfView"])["FieldOfView"])
must(ue.call("Actor", "set_actor_transform", {"actor": char, "xform": {"location": vec((-3800, 4000, 100))}}), "place", show=0)
time.sleep(0.2)
t0 = time.time()
while time.time() - t0 < 2.0:
    ue.call("Obj", "set_properties", {"instance": cmc, "values": json.dumps({"Velocity": vec((4000, 0, 0))})})
    v = props(cmc, ["Velocity"])["Velocity"]; l = json.loads(ue.call("Actor", "get_actor_transform", {"actor": char})[0])["returnValue"]["location"]
    print(f"  t={time.time()-t0:3.1f} vx={float(list(v.values())[0]):6.0f} x={l['x']:6.0f} z={l['z']:5.0f} arm={props(arm, ['TargetArmLength'])['TargetArmLength']:.0f}")
print("at 4000:  arm", round(props(arm, ["TargetArmLength"])["TargetArmLength"]), " fov", round(props(cam, ["FieldOfView"])["FieldOfView"], 1))
time.sleep(2.5)
print("stopped:  arm", round(props(arm, ["TargetArmLength"])["TargetArmLength"]), " fov", round(props(cam, ["FieldOfView"])["FieldOfView"], 1))
ue.call("Editor", "StopPIE", {})

