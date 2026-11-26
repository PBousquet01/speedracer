"""Inspect the template's input setup (player controller + character)."""
import json, ue
from ue import must, ref
PC = ref("/Game/ThirdPerson/Blueprints/BP_ThirdPersonPlayerController.BP_ThirdPersonPlayerController")
CH = ref("/Game/ThirdPerson/Blueprints/BP_ThirdPersonCharacter.BP_ThirdPersonCharacter")
for bp in (PC, CH):
    print("==", bp["refPath"].split(".")[-1])
    print(ue.call("BP", "list_variables", {"blueprint": bp})[0][:1500])
    for g in must(ue.call("BP", "list_graphs", {"blueprint": bp}), "graphs", show=0):
        nodes = must(ue.call("BP", "find_nodes", {"graph": g, "title": "", "entry_points_only": True}), "entries", show=0)
        infos = must(ue.call("BP", "get_node_infos", {"nodes": nodes}), "infos", show=0) if nodes else []
        print("  ", g["refPath"].split(":")[-1], [i.get("type_id") for i in infos])
print(ue.call("Obj", "get_properties", {"instance": PC, "properties": ["DefaultMappingContexts", "MobileExcludedMappingContexts"]})[0][:800])
print(ue.call("Obj", "list_properties", {"instance": PC})[0][:3000])
