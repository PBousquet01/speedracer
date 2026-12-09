"""Delete every structure and gameplay object placed by the old build_zones.py / build_gameplay.py in L_OpenWorld.
Keeps the landscape, sky, lights, player start and engine actors. Load the whole map first (World Partition)."""
import collections, json, ue
from ue import must
OLD_PREFIXES = ("StartGate", "Valley_", "Plain_", "Canyon_", "Mountain_", "Hills_", "Route_", "Start_Ring", "Course_")
OLD_CLASSES = ("BP_Ring_C", "BP_Spring_C", "BP_BoostPad_C")
acts = must(ue.call("Scene", "find_actors", {"name": "", "tag": "", "collision_channels": []}), "actors", show=0)
gone = collections.Counter()
for a in acts:
    name = a["refPath"].split(".")[-1]
    label = json.loads(ue.call("Actor", "get_label", {"actor": a})[0])["returnValue"]
    if label.startswith(OLD_PREFIXES) or any(name.startswith(c) for c in OLD_CLASSES):
        if not json.loads(ue.call("Scene", "remove_from_scene", {"actor": a})[0]).get("returnValue", False):
            print("could not delete", label)
            continue
        gone[label.split("_")[0]] += 1
print("deleted:", dict(gone), "total", sum(gone.values()))
must(ue.call("Asset", "save_assets", {"asset_paths": []}), "save")
