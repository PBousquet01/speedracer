import json, ue
from ue import must, ref
RC = ref("/Game/Game/Core/BP_RunnerCharacter.BP_RunnerCharacter")
P = "/Game/Game/Core/BP_RunnerCharacter.BP_RunnerCharacter:EventGraph"
def info(name):
    return must(ue.call("BP", "get_node_infos", {"nodes": [ref(P + "." + name)]}), "info", show=0)[0]
def pin(i, name, out):
    return next(p["pin_id"] for p in i["output_pins" if out else "input_pins"] if p["name"] == name)
def link(a, b):
    must(ue.call("BP", "connect_pins", {"output_pin": a, "input_pin": b}), "link", show=200)
ev, g1, act, g2, end = (info(n) for n in ["K2Node_EnhancedInputAction_2", "K2Node_VariableGet_2", "K2Node_CallFunction_8", "K2Node_VariableGet_3", "K2Node_CallFunction_9"])
link(pin(ev, "Started", True), pin(act, "execute", False))
link(pin(g1, "SpinBallAbility", True), pin(act, "self", False))
link(pin(ev, "Completed", True), pin(end, "execute", False))
link(pin(g2, "SpinBallAbility", True), pin(end, "self", False))
for ghost in ["K2Node_Event_1", "K2Node_Event_2"]:          # unused default ActorBeginOverlap / Tick
    ue.call("BP", "delete_node", {"node": ref(P + "." + ghost)})
nodes = must(ue.call("BP", "find_nodes", {"graph": ref(P), "title": ""}), "n", show=0)
must(ue.call("BP", "arrange_nodes", {"nodes": nodes}), "arrange", show=0)
must(ue.call("BP", "compile_blueprint", {"blueprint": RC, "warnings_as_errors": True}), "compile")
must(ue.call("Asset", "save_assets", {"asset_paths": []}), "save")
