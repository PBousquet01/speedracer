"""python find.py <graph refPath> <filter> [<filter> ...]  -> node type ids matching each filter"""
import sys, ue
from ue import ref
G = ref(sys.argv[1])
for f in sys.argv[2:]:
    t, e = ue.call("BP", "find_node_types", {"graph": G, "type_id_filter": f, "context_pins": []})
    print(f, "=>", t[:700])
