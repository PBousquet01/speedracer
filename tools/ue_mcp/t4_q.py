"""Spin ball test. Temporarily unlinks IA_Spin Completed -> End, presses Shift in PIE, samples state, relinks."""
import json, math, time, ue
from ue import must, ref
RC = ref("/Game/Game/Core/BP_RunnerCharacter.BP_RunnerCharacter")
G = "/Game/Game/Core/BP_RunnerCharacter.BP_RunnerCharacter:EventGraph"
SL = "SlateInspectorToolset.SlateInspectorToolset"
def info(name): return must(ue.call("BP", "get_node_infos", {"nodes": [ref(G + "." + name)]}), "info", show=0)[0]
def pin(i, name, out): return next(p["pin_id"] for p in i["output_pins" if out else "input_pins"] if p["name"] == name)
ev, end = info("K2Node_EnhancedInputAction_2"), info("K2Node_CallFunction_9")
completed, end_exec = pin(ev, "Completed", True), pin(end, "execute", False)
def vec(d): return {"x": d[0], "y": d[1], "z": d[2]}
def props(o, names): return json.loads(json.loads(ue.call("Obj", "get_properties", {"instance": o, "properties": names})[0])["returnValue"])

must(ue.call("BP", "break_pins", {"output_pin": completed, "input_pin": end_exec}), "TEMP unlink release", show=0)
must(ue.call("BP", "compile_blueprint", {"blueprint": RC}), "compile", show=0)
try:
    if json.loads(ue.call("Editor", "IsPIERunning", {})[0])["returnValue"]:
        ue.call("Editor", "StopPIE", {})
    ue.call("Editor", "StartPIE", {"options": {"WarmupSeconds": 1.0}})
    time.sleep(1.5)
    char = [a for a in must(ue.call("Scene", "find_actors", {"name": "", "tag": "", "collision_channels": [],
            "actor_type": ref("/Script/Engine.Character")}), "char", show=0) if "UEDPIE" in a["refPath"]][0]
    cmc = must(ue.call("Actor", "get_components", {"actor": char, "component_type": ref("/Script/Engine.CharacterMovementComponent")}), "cmc", show=0)[0]
    must(ue.call("Actor", "set_actor_transform", {"actor": char, "xform": {"location": vec((-3800, 4000, 100))}}), "place", show=0)
    time.sleep(0.4)
    ue.call("Obj", "set_properties", {"instance": cmc, "values": json.dumps({"Velocity": vec((2000, 0, 0))})})
    print("press:", ue.call(SL, "PressKey", {"key": "LeftShift"})[0][:200])
    for _ in range(10):
        p = props(cmc, ["Velocity", "GroundFriction", "BrakingFriction"])
        c = props(char, ["bIsCrouched"])
        sp = math.sqrt(sum(float(x) ** 2 for x in p["Velocity"].values()))
        print(f"speed={sp:6.0f} groundFriction={p['GroundFriction']} brakingFriction={p['BrakingFriction']} crouched={c['bIsCrouched']}")
        time.sleep(0.3)
    print(ue.call("Logs", "GetLogEntries", {"category": "", "pattern": "SpinBall|AbilitySystem|Accessed None|Error", "maxEntries": 10})[0][:1200])
finally:
    ue.call("Editor", "StopPIE", {})
    must(ue.call("BP", "connect_pins", {"output_pin": completed, "input_pin": end_exec}), "relink release", show=0)
    must(ue.call("BP", "compile_blueprint", {"blueprint": RC, "warnings_as_errors": True}), "compile", show=0)
    must(ue.call("Asset", "save_assets", {"asset_paths": []}), "save", show=0)
