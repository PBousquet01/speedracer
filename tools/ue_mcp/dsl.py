"""Helpers: clear a graph (keeping entry/event nodes optionally) and write DSL."""
import ue
from ue import must, ref


def clear(graph_path, keep_entry=True):
    G = ref(graph_path)
    nodes = must(ue.call("BP", "find_nodes", {"graph": G, "title": ""}), "nodes", show=0) or []
    for n in nodes:
        if keep_entry and ("FunctionEntry" in n["refPath"] or "FunctionResult" in n["refPath"]):
            continue
        ue.call("BP", "delete_node", {"node": n})


def write(graph_path, code, clear_first=True):
    if clear_first:
        clear(graph_path)
    must(ue.call("BP", "write_graph_dsl", {"graph": ref(graph_path), "code": code}), "dsl " + graph_path.split(":")[-1], show=1500)
