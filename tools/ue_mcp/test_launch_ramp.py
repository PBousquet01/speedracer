"""BP_LaunchRamp test (L_OpenWorld): puts a temporary launch trigger 60 m from the player start, teleports the runner
into it in Play and checks the launch velocity (speed = LaunchSpeed, climb angle = LaunchAngleDeg, aim = actor yaw).
The temporary actor is always deleted afterwards.

Run from tools/ue_mcp:  python test_launch_ramp.py [speed] [angle_deg] [yaw_deg]
"""
import json, math, sys, time
import ue
import levelkit as L
from ue import must, ref

args = [float(a) for a in sys.argv[1:4]]
SPEED, ANGLE, YAW = args + [5000.0, 30.0, 45.0][len(args):]


def find(cls):
    return must(ue.call("Scene", "find_actors", {"name": "", "tag": "", "collision_channels": [], "actor_type": ref(cls)}), cls, show=0)


ps = json.loads(ue.call("Actor", "get_actor_transform", {"actor": find("/Script/Engine.PlayerStart")[0]})[0])["returnValue"]["location"]
x, y = ps["x"] + 6000, ps["y"]
z = L.ground_z(x, y)
ramp = L.place("/Game/Game/World/BP_LaunchRamp", "Test_LaunchRamp", "Test", (x, y, z), (0, YAW, 0), material=None)
ue.call("Obj", "set_properties", {"instance": ramp, "values": json.dumps({"LaunchSpeed": SPEED, "LaunchAngleDeg": ANGLE})})
try:
    ue.call("Editor", "StartPIE", {"options": {"WarmupSeconds": 1.0}})
    time.sleep(1.0)
    char = [a for a in find("/Script/Engine.Character") if "UEDPIE" in a["refPath"]][0]
    cmc = must(ue.call("Actor", "get_components", {"actor": char, "component_type": ref("/Script/Engine.CharacterMovementComponent")}), "cmc", show=0)[0]
    ue.call("Actor", "set_actor_transform", {"actor": char, "xform": {"location": {"x": x, "y": y, "z": z + 150},
            "rotation": {"pitch": 0, "yaw": 0, "roll": 0}}})
    time.sleep(0.05)
    v = {k.lower(): c for k, c in json.loads(json.loads(ue.call("Obj", "get_properties", {"instance": cmc, "properties": ["Velocity"]})[0])["returnValue"])["Velocity"].items()}
    vx, vy, vz = (float(v[k]) for k in ("x", "y", "z"))
    h = math.hypot(vx, vy)
    print(f"velocity ({vx:.0f}, {vy:.0f}, {vz:.0f}): speed {math.sqrt(h * h + vz * vz):.0f} (want {SPEED:.0f}), "
          f"climb {math.degrees(math.atan2(vz, h)):.1f} deg (want {ANGLE:.0f}, a little less: gravity already acted), "
          f"aim yaw {math.degrees(math.atan2(vy, vx)):.1f} (want {YAW:.0f})")
finally:
    ue.call("Editor", "StopPIE", {})
    ue.call("Scene", "remove_from_scene", {"actor": ramp})
