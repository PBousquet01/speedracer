"""AC_RingCollector (capability component) + BP_Ring."""
import json, ue, dsl, worldkit as wk
from ue import must, ref

# ---------------- AC_RingCollector: counts rings, announces changes
P = "/Game/Game/World/AC_RingCollector.AC_RingCollector"
C = must(ue.call("BP", "create", {"folder_path": "/Game/Game/World", "asset_name": "AC_RingCollector",
         "asset_type": ref("/Script/Engine.ActorComponent")}), "AC_RingCollector")
must(ue.call("BP", "add_variable", {"blueprint": C, "name": "RingCount", "type_name": "int"}), "var")
must(ue.call("BP", "set_variable_category", {"blueprint": C, "variable_name": "RingCount", "category": "Rings"}), "cat")
d = must(ue.call("BP", "add_event_dispatcher", {"blueprint": C, "name": "OnRingCountChanged"}), "dispatcher", show=300)
must(ue.call("BP", "add_function_param", {"graph": d, "param_name": "NewRingCount", "param_type": "int", "input_param": True}), "dispatcher param")
g = must(ue.call("BP", "add_function_graph", {"blueprint": C, "graph_name": "AddRings"}), "fn")
must(ue.call("BP", "add_function_param", {"graph": g, "param_name": "Amount", "param_type": "int", "input_param": True}), "param")
must(ue.call("BP", "compile_blueprint", {"blueprint": C}), "compile")
for f in ["OnRingCountChanged", "Variables|Rings"]:
    print(f, "=>", ue.call("BP", "find_node_types", {"graph": ref(P + ":AddRings"), "type_id_filter": f, "context_pins": []})[0][:400])
dsl.clear(P + ":EventGraph", keep_entry=False)   # no BeginPlay/Tick needed
