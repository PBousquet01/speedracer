"""Debug toggle: python debug_hold_forward.py on|off — TEMP EventTick in BP_RunnerCharacter that holds the stick forward."""
import sys, ue, dsl
from ue import must, ref
RC = ref("/Game/Game/Core/BP_RunnerCharacter.BP_RunnerCharacter")
G = "/Game/Game/Core/BP_RunnerCharacter.BP_RunnerCharacter:EventGraph"
nodes = must(ue.call("BP", "find_nodes", {"graph": ref(G), "title": ""}), "nodes", show=0)
infos = must(ue.call("BP", "get_node_infos", {"nodes": nodes}), "infos", show=0)
for t in [i for i in infos if i.get("type_id") == "AddEvent|EventTick"]:
    for n in must(ue.call("BP", "get_connected_subgraph", {"node": t["node"]}), "sub", show=0):
        ue.call("BP", "delete_node", {"node": n.get("node", n)})
if sys.argv[1] == "on":
    dsl.write(G, r'''
(event EventTick (DeltaSeconds)
  (Pawn|Input|AddMovementInput :WorldDirection (Transformation|GetActorForwardVector :self self) :ScaleValue 1.0))
''', clear_first=False)
must(ue.call("BP", "compile_blueprint", {"blueprint": RC, "warnings_as_errors": True}), "compile")
must(ue.call("Asset", "save_assets", {"asset_paths": []}), "save", show=0)
