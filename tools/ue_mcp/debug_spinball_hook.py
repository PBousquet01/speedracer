"""Rewrite BP_RunnerCharacter BeginPlay. `python debug_spinball_hook.py on` (or `off`) adds a TEMP auto-activation of the spin ball after 1.5 s."""
import sys, ue, dsl
from ue import must, ref
RC = ref("/Game/Game/Core/BP_RunnerCharacter.BP_RunnerCharacter")
G = "/Game/Game/Core/BP_RunnerCharacter.BP_RunnerCharacter:EventGraph"
DEBUG = len(sys.argv) > 1 and sys.argv[1] == "on"
nodes = must(ue.call("BP", "find_nodes", {"graph": ref(G), "title": ""}), "nodes", show=0)
infos = must(ue.call("BP", "get_node_infos", {"nodes": nodes}), "infos", show=0)
bp = [i for i in infos if i.get("type_id") == "AddEvent|EventBeginPlay"]
if bp:
    for n in must(ue.call("BP", "get_connected_subgraph", {"node": bp[0]["node"]}), "sub", show=0):
        ue.call("BP", "delete_node", {"node": n["node"] if "node" in n else n})
extra = r'''
      (Utilities|FlowControl|Delay 1.5)
      (Class|BPAbilityBase|TryActivate :self spinBall)''' if DEBUG else ""
dsl.write(G, r'''
(event EventBeginPlay
  (bind created (Game|ConstructObjectfromClass :Class "/Game/Game/Abilities/BP_Ability_SpinBall.BP_Ability_SpinBall_C" :self self))
  (bind spinBall (Utilities|Casting|CastToBP_AbilityBase :Object created)
    (:then
      (Variables|Abilities|SetSpinBallAbility spinBall)
      (Class|ACAbilitySystem|GrantAbility :self (Variables|Default|GetAbilitySystem) :Ability spinBall)''' + extra + r''')
    (:CastFailed
      (Development|PrintString "BP_RunnerCharacter: could not create the spin ball ability"))))
''', clear_first=False)
nodes = must(ue.call("BP", "find_nodes", {"graph": ref(G), "title": ""}), "n", show=0)
must(ue.call("BP", "arrange_nodes", {"nodes": nodes}), "arrange", show=0)
must(ue.call("BP", "compile_blueprint", {"blueprint": RC, "warnings_as_errors": True}), "compile")
must(ue.call("Asset", "save_assets", {"asset_paths": []}), "save", show=0)

