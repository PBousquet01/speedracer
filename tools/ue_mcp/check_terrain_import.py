"""Check the imported landscape against course.json: trace down at course points and compare heights.
Needs the terrain loaded in the editor (World Partition: load the whole map)."""
import json, os, sys, ue
from ue import must
SCALE = float(sys.argv[1]) if len(sys.argv) > 1 else 1.0   # e.g. 0.5 if the landscape was created at half size
D = os.path.join(os.path.dirname(__file__), "..", "..", "art", "heightmaps")
c = json.load(open(os.path.join(D, "course.json")))
print("level:", must(ue.call("Scene", "get_current_level", {}), "level", show=0))
acts = must(ue.call("Scene", "find_actors", {"name": "", "tag": "", "collision_channels": []}), "a", show=0)
print("landscape pieces loaded:", sum(1 for a in acts if "Landscape" in a["refPath"]))
diffs, missing = [], 0
for p in c["points"][::15]:
    r = json.loads(ue.call("Scene", "trace_world", {"start": {"x": p["x"] * SCALE, "y": p["y"] * SCALE, "z": 30000},
                                                    "end": {"x": p["x"] * SCALE, "y": p["y"] * SCALE, "z": -10000}})[0]).get("returnValue")
    if r is None:
        missing += 1
        continue
    ground = 30000 - r
    diffs.append(ground - p["z"])
    print(f"s={p['s_m']:6.0f} m  expected floor {p['z'] / 100:6.1f} m   terrain {ground / 100:6.1f} m   diff {(ground - p['z']) / 100:+5.2f} m")
print(f"points checked: {len(diffs)}, no ground found: {missing}")
if diffs:
    print(f"max |diff| = {max(abs(d) for d in diffs) / 100:.2f} m")

