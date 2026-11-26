"""Open world spawn test: right pawn, on the ground, no component warnings; screenshot of the viewport."""
import base64, json, os, sys, time, ue
from ue import must, ref
if json.loads(ue.call("Editor", "IsPIERunning", {})[0])["returnValue"]:
    ue.call("Editor", "StopPIE", {})
ue.call("Editor", "StartPIE", {"options": {"WarmupSeconds": 2.0}})
time.sleep(2.0)
chars = [a for a in must(ue.call("Scene", "find_actors", {"name": "", "tag": "", "collision_channels": [],
         "actor_type": ref("/Script/Engine.Character")}), "char", show=0) if "UEDPIE" in a["refPath"]]
print("pawns:", [c["refPath"].split(".")[-1] for c in chars])
char = chars[0]
cmc = must(ue.call("Actor", "get_components", {"actor": char, "component_type": ref("/Script/Engine.CharacterMovementComponent")}), "cmc", show=0)[0]
print("location:", json.loads(ue.call("Actor", "get_actor_transform", {"actor": char})[0])["returnValue"]["location"])
print("movement:", ue.call("Obj", "get_properties", {"instance": cmc, "properties": ["MovementMode", "MaxWalkSpeed"]})[0])
logs = json.loads(ue.call("Logs", "GetLogEntries", {"category": "", "pattern": "AC_|BP_Runner|BP_Ability|Accessed None", "maxEntries": 20})[0])["returnValue"]
print("component warnings:", [l for l in logs if "PrintString" in l or "Accessed None" in l][-5:])
out = sys.argv[1] if len(sys.argv) > 1 else None
shot = ue.call("Editor", "CaptureViewport", {})[0]
if out:
    try:
        data = json.loads(shot)["returnValue"]
        b64 = data.get("image") or data.get("data") or data.get("base64") if isinstance(data, dict) else data
        open(out, "wb").write(base64.b64decode(b64))
        print("screenshot:", out)
    except Exception as e:
        print("screenshot raw:", shot[:300], e)
ue.call("Editor", "StopPIE", {})
