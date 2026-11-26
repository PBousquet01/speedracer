import ue, dsl
from ue import must, ref
MP = "/Game/Game/Movement/AC_MomentumMovement.AC_MomentumMovement"
PDA_MOVE = "/Game/Game/Movement/PDA_MovementProfile.PDA_MovementProfile_C"
must(ue.call("BP", "remove_function_graph", {"blueprint": ref(MP), "graph_name": "SetMovementProfile"}), "remove")
g = must(ue.call("BP", "add_function_graph", {"blueprint": ref(MP), "graph_name": "SwitchMovementProfile"}), "fn")
must(ue.call("BP", "add_object_function_param", {"graph": g, "param_name": "NewProfile", "object_class": ref(PDA_MOVE), "input_param": True}), "param")
must(ue.call("BP", "compile_blueprint", {"blueprint": ref(MP)}), "compile")
dsl.write(MP + ":SwitchMovementProfile", r'''
(fn SwitchMovementProfile (NewProfile)
  (Variables|Movement|SetMovementProfile NewProfile)
  (CallFunction|ApplyMovementProfile))
''')
nodes = must(ue.call("BP", "find_nodes", {"graph": ref(MP + ":SwitchMovementProfile"), "title": ""}), "n", show=0)
must(ue.call("BP", "arrange_nodes", {"nodes": nodes}), "arrange", show=0)
must(ue.call("BP", "compile_blueprint", {"blueprint": ref(MP), "warnings_as_errors": True}), "compile")
G = ref("/Game/Game/Abilities/BP_Ability_SpinBall.BP_Ability_SpinBall:EventGraph")
for f in ["GetVelocity", "CallFunction|End", "Movement|IsMovingonGround"]:
    print(f, "=>", ue.call("BP", "find_node_types", {"graph": G, "type_id_filter": f, "context_pins": []})[0][:400])
