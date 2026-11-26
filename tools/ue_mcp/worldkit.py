"""Helpers to build simple trigger actors: a Box/Sphere trigger whose BeginOverlap calls HandleOverlap(OtherActor)."""
import json, ue, dsl
from ue import must, ref


def node_info(n):
    return must(ue.call("BP", "get_node_infos", {"nodes": [n]}), "info", show=0)[0]


def pin(info, name, out):
    return next(p["pin_id"] for p in info["output_pins" if out else "input_pins"] if p["name"] == name)


def create_actor_bp(folder, name):
    must(ue.call("Asset", "create_folder", {"path": folder}), "folder", show=0)
    if json.loads(ue.call("Asset", "exists", {"path": f"{folder}/{name}"})[0])["returnValue"]:
        return ref(f"{folder}/{name}.{name}")
    return must(ue.call("BP", "create", {"folder_path": folder, "asset_name": name, "asset_type": ref("/Script/Engine.Actor")}), name)


def add_component(bp, cls, name, props=None):
    c = must(ue.call("Actor", "add_component", {"owner": bp, "component_type": ref(cls), "name": name}), "comp " + name, show=0)
    if props:
        must(ue.call("Obj", "set_properties", {"instance": c, "values": json.dumps(props)}), "props " + name, show=0)
    return c


def add_float(bp, name, value, category):
    must(ue.call("BP", "add_variable", {"blueprint": bp, "name": name, "type_name": "float"}), "var " + name, show=0)
    must(ue.call("BP", "set_variable_category", {"blueprint": bp, "variable_name": name, "category": category}), "cat", show=0)
    must(ue.call("BP", "set_variable_instance_editable", {"blueprint": bp, "variable_name": name, "instance_editable": True}), "edit", show=0)


def wire_overlap(bp_path, trigger_comp, handle_dsl):
    """Create HandleOverlap(OtherActor) from DSL and call it from the trigger's OnComponentBeginOverlap."""
    bp = ref(bp_path)
    g = must(ue.call("BP", "add_function_graph", {"blueprint": bp, "graph_name": "HandleOverlap"}), "fn", show=0)
    must(ue.call("BP", "add_object_function_param", {"graph": g, "param_name": "OtherActor",
         "object_class": ref("/Script/Engine.Actor"), "input_param": True}), "param", show=0)
    must(ue.call("BP", "compile_blueprint", {"blueprint": bp}), "compile", show=0)
    dsl.write(bp_path + ":HandleOverlap", handle_dsl)
    EG = ref(bp_path + ":EventGraph")
    dsl.clear(bp_path + ":EventGraph", keep_entry=False)   # drop the default ghost events
    ev = must(ue.call("BP", "add_component_bound_event", {"component": trigger_comp, "event_name": "OnComponentBeginOverlap", "graph": EG}), "bound event", show=0)
    call = must(ue.call("BP", "create_node", {"graph": EG, "type_id": "CallFunction|HandleOverlap", "pos": {"X": 400, "Y": 0}}), "call node", show=0)
    ev_i = node_info(ev["node"] if "node" in ev else ev)
    call_i = node_info(call["node"] if "node" in call else call)
    must(ue.call("BP", "connect_pins", {"output_pin": pin(ev_i, "then", True), "input_pin": pin(call_i, "execute", False)}), "exec", show=0)
    must(ue.call("BP", "connect_pins", {"output_pin": pin(ev_i, "OtherActor", True), "input_pin": pin(call_i, "OtherActor", False)}), "actor", show=0)
    for gname in ("HandleOverlap", "EventGraph"):
        nodes = must(ue.call("BP", "find_nodes", {"graph": ref(bp_path + ":" + gname), "title": ""}), "n", show=0)
        must(ue.call("BP", "arrange_nodes", {"nodes": nodes}), "arrange", show=0)
    must(ue.call("BP", "compile_blueprint", {"blueprint": bp, "warnings_as_errors": True}), "compile " + bp_path.split(".")[-1])
