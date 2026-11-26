import json, ue
from ue import must, ref
acts = must(ue.call("Scene", "find_actors", {"name": "", "tag": "", "collision_channels": []}), "actors", show=0)
for a in acts:
    n = a["refPath"].split(".")[-1]
    if any(k in n.lower() for k in ["ramp", "stair", "slope", "playerstart", "floor", "block", "cube"]):
        tr = ue.call("Actor", "get_actor_transform", {"actor": a})[0]
        b = ue.call("Actor", "get_actor_bounds", {"actor": a})[0]
        print(n, tr[:200], b[:200])
