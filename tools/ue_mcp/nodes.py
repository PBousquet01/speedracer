"""python nodes.py <graph refPath>  -> list nodes with titles and exec links"""
import sys, json, ue
from ue import must, ref
G = ref(sys.argv[1])
nodes = must(ue.call("BP", "find_nodes", {"graph": G, "title": ""}), "nodes", show=0)
infos = must(ue.call("BP", "get_node_infos", {"nodes": nodes}), "infos", show=0)
for n in infos:
    name = n["node"]["refPath"].split(".")[-1]
    links = []
    for p in n.get("output_pins", []):
        for c in p.get("connected_pins", []):
            links.append(f'{p["name"]}->{c["node"]["refPath"].split(".")[-1]}')
    print(f'{name:28} {n.get("type_id","")[:60]:60} {", ".join(links)}')
