"""AC_AbilitySystem: owns ability instances, initializes them, ticks them."""
import ue, dsl
from ue import must, ref
BASE = "/Game/Game/Abilities/BP_AbilityBase.BP_AbilityBase_C"
A = must(ue.call("BP", "create", {"folder_path": "/Game/Game/Abilities", "asset_name": "AC_AbilitySystem",
         "asset_type": ref("/Script/Engine.ActorComponent")}), "AC_AbilitySystem")
P = "/Game/Game/Abilities/AC_AbilitySystem.AC_AbilitySystem"
must(ue.call("BP", "add_object_variable", {"blueprint": A, "name": "Abilities", "object_class": ref(BASE), "container_type": "ARRAY"}), "var")
must(ue.call("BP", "set_variable_category", {"blueprint": A, "variable_name": "Abilities", "category": "Ability"}), "cat")
g = must(ue.call("BP", "add_function_graph", {"blueprint": A, "graph_name": "GrantAbility"}), "fn")
must(ue.call("BP", "add_object_function_param", {"graph": g, "param_name": "Ability", "object_class": ref(BASE), "input_param": True}), "param")
must(ue.call("BP", "compile_blueprint", {"blueprint": A}), "compile members")
print(ue.call("BP", "find_node_types", {"graph": ref(P + ":EventGraph"), "type_id_filter": "Abilities", "context_pins": []})[0][:600])
print(ue.call("BP", "find_node_types", {"graph": ref(P + ":EventGraph"), "type_id_filter": "Array|Add", "context_pins": []})[0][:600])
print(ue.call("BP", "find_node_types", {"graph": ref(P + ":EventGraph"), "type_id_filter": "AbilityBase|", "context_pins": []})[0][:900])
