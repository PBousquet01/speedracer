"""Small helpers shared by build_race.py (race structure, part 4): create Blueprints / variables / dispatchers
idempotently, and bind an Event Dispatcher to a custom event (the DSL has no syntax for delegate wires)."""
import json
import ue
from ue import must, ref


def exists(path):
    return json.loads(ue.call("Asset", "exists", {"path": path})[0])["returnValue"]


def create_bp(folder, name, parent_class):
    """Create a Blueprint (or return the existing one). parent_class: '/Script/Engine.GameStateBase' or a BP class path."""
    must(ue.call("Asset", "create_folder", {"path": folder}), "folder", show=0)
    if exists(f"{folder}/{name}"):
        return ref(f"{folder}/{name}.{name}")
    return must(ue.call("BP", "create", {"folder_path": folder, "asset_name": name, "asset_type": ref(parent_class)}), name, show=0)


def component(bp, bp_path, cls, name, props=None):
    """Add a component to a Blueprint unless it already has one with that name; (re)apply `props` either way."""
    template = ref(f"{bp_path}_C:{name}_GEN_VARIABLE")
    _, missing = ue.call("Obj", "get_properties", {"instance": template, "properties": ["bAutoActivate"]})
    comp = template
    if missing:
        comp = must(ue.call("Actor", "add_component", {"owner": bp, "component_type": ref(cls), "name": name}), "comp " + name, show=0)
    if props:
        must(ue.call("Obj", "set_properties", {"instance": comp, "values": json.dumps(props)}), "props " + name, show=0)
    return comp


def variables(bp):
    text, err = ue.call("BP", "list_variables", {"blueprint": bp})
    return text if not err else ""


def add_var(bp, name, type_name, category, editable=False):
    """Primitive member variable (bool, int, float, text…), in a category, private unless `editable`."""
    if f'"{name}"' not in variables(bp):
        must(ue.call("BP", "add_variable", {"blueprint": bp, "name": name, "type_name": type_name}), "var " + name, show=0)
    _finish_var(bp, name, category, editable)


def add_obj_var(bp, name, cls, category, editable=False):
    if f'"{name}"' not in variables(bp):
        must(ue.call("BP", "add_object_variable", {"blueprint": bp, "name": name, "object_class": ref(cls)}), "var " + name, show=0)
    _finish_var(bp, name, category, editable)


def add_struct_var(bp, name, struct, category):
    if f'"{name}"' not in variables(bp):
        must(ue.call("BP", "add_struct_variable", {"blueprint": bp, "name": name, "struct_type": ref(struct)}), "var " + name, show=0)
    _finish_var(bp, name, category, False)


def _finish_var(bp, name, category, editable):
    must(ue.call("BP", "set_variable_category", {"blueprint": bp, "variable_name": name, "category": category}), "cat " + name, show=0)
    must(ue.call("BP", "set_variable_instance_editable", {"blueprint": bp, "variable_name": name, "instance_editable": editable}), "edit " + name, show=0)


def graphs(bp):
    return ue.call("BP", "list_graphs", {"blueprint": bp})[0]


def add_function(bp, bp_path, name, inputs=(), outputs=()):
    """Function graph with typed params. Each param: (name, 'float'|'int'|…) or (name, '/Script/…Class', 'object').
    Skipped if the function exists (removing a function graph through the tools leaves renamed ghosts behind):
    to change a signature, delete the Blueprint and re-run the build script."""
    if f':{name}"' in graphs(bp):
        return ref(f"{bp_path}:{name}")
    g = must(ue.call("BP", "add_function_graph", {"blueprint": bp, "graph_name": name}), "fn " + name, show=0)
    for params, is_input in ((inputs, True), (outputs, False)):
        for p in params:
            _add_param(g, p, is_input)
    return g


def add_dispatcher(bp, bp_path, name, params=()):
    if f':{name}"' in graphs(bp):
        return ref(f"{bp_path}:{name}")
    g = must(ue.call("BP", "add_event_dispatcher", {"blueprint": bp, "name": name}), "dispatcher " + name, show=0)
    for p in params:
        _add_param(g, p, True)
    return g


def _add_param(g, p, is_input):
    if len(p) == 3:
        must(ue.call("BP", "add_object_function_param", {"graph": g, "param_name": p[0], "object_class": ref(p[1]),
                                                          "input_param": is_input}), "param " + p[0], show=0)
    else:
        must(ue.call("BP", "add_function_param", {"graph": g, "param_name": p[0], "param_type": p[1],
                                                   "input_param": is_input}), "param " + p[0], show=0)


def node_info(n):
    return must(ue.call("BP", "get_node_infos", {"nodes": [n]}), "info", show=0)[0]


def find_node(graph_path, title):
    nodes = must(ue.call("BP", "find_nodes", {"graph": ref(graph_path), "title": title}), "find " + title, show=0) or []
    if not nodes:
        raise RuntimeError(f"no node titled {title!r} in {graph_path}")
    return nodes[0]


def pin_id(info, name, out):
    for p in info["output_pins" if out else "input_pins"]:
        if p["name"] == name:
            return p["pin_id"]
    raise RuntimeError(f"pin {name} not found; have {[p['name'] for p in info['output_pins' if out else 'input_pins']]}")


def wire_delegate(graph_path, bind_title, event_title):
    """Connect a custom event's delegate output (the red square) to the Event pin of a 'Bind Event to …' node."""
    b = node_info(find_node(graph_path, bind_title))
    e = node_info(find_node(graph_path, event_title))
    must(ue.call("BP", "connect_pins", {"output_pin": pin_id(e, "OutputDelegate", True),
                                        "input_pin": pin_id(b, "Event", False)}), f"delegate {event_title}", show=0)


def arrange(graph_path):
    nodes = must(ue.call("BP", "find_nodes", {"graph": ref(graph_path), "title": ""}), "n", show=0)
    if nodes:
        must(ue.call("BP", "arrange_nodes", {"nodes": nodes}), "arrange", show=0)


def compile_bp(bp, label):
    must(ue.call("BP", "compile_blueprint", {"blueprint": bp, "warnings_as_errors": True}), "compile " + label)


def write_dsl(graph_path, code):
    """dsl.write, but a graph whose Create Event nodes are not bound yet may fail to compile: that is expected here,
    bind_create_event() fixes it and the final compile_bp() checks everything."""
    import dsl
    dsl.clear(graph_path)
    text, err = ue.call("BP", "write_graph_dsl", {"graph": ref(graph_path), "code": code})
    if err and "failed to compile" not in text:
        print(f"[FAIL] dsl {graph_path}: {text[:1500]}")
        raise SystemExit(1)
    print(f"[ok] dsl {graph_path.split(':')[-1]}" + (" (compiles once its events are bound)" if err else ""))


def bind_create_event(graph_path, function_name, consumer_title, consumer_pin="Delegate"):
    """Point the graph's Create Event node at `function_name` and plug it into `consumer_pin` of the node titled
    `consumer_title` (e.g. 'Set Timer by Event', 'Bind Event to On Runner Crossed')."""
    node = find_node(graph_path, "Create Event")
    c = node_info(find_node(graph_path, consumer_title))
    e = node_info(node)
    must(ue.call("BP", "connect_pins", {"output_pin": pin_id(e, "OutputDelegate", True),
                                        "input_pin": pin_id(c, consumer_pin, False)}), f"delegate -> {consumer_title}", show=0)
    must(ue.call("BP", "set_create_event_function", {"node": node, "function_name": function_name}),
         f"Create Event -> {function_name}", show=0)


def bind_create_events(graph_path, pairs):
    """Several Create Event nodes in one graph: `pairs` = [(function_name, consumer_title), …] in the order they
    appear in the DSL (the DSL creates the Create Event nodes in that order, so their numbers follow it)."""
    import re
    nodes = must(ue.call("BP", "find_nodes", {"graph": ref(graph_path), "title": "Create Event"}), "find", show=0)
    nodes.sort(key=lambda n: int(re.search(r"_(\d+)$", n["refPath"]).group(1)))
    if len(nodes) != len(pairs):
        raise RuntimeError(f"{graph_path}: {len(nodes)} Create Event nodes for {len(pairs)} bindings")
    for node, (fn, consumer_title) in zip(nodes, pairs):
        c = node_info(find_node(graph_path, consumer_title))
        must(ue.call("BP", "connect_pins", {"output_pin": pin_id(node_info(node), "OutputDelegate", True),
                                            "input_pin": pin_id(c, "Delegate", False)}), f"delegate -> {consumer_title}", show=0)
        must(ue.call("BP", "set_create_event_function", {"node": node, "function_name": fn}), f"Create Event -> {fn}", show=0)
