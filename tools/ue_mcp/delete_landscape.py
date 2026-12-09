"""Delete the landscape of the current level (main actor, World Partition pieces and regions), then save.
Load the whole World Partition map first so every piece is found."""
import collections, json, ue
from ue import must
acts = must(ue.call("Scene", "find_actors", {"name": "", "tag": "", "collision_channels": []}), "actors", show=0)
kinds = collections.Counter()
targets = []
for a in acts:
    n = a["refPath"].split(".")[-1]
    if n.startswith(("LandscapeStreamingProxy", "LandscapeRegion", "Landscape_", "LandscapeProxy")):
        targets.append(a)
        kinds[n.split("_")[0]] += 1
print("found:", dict(kinds))
# pieces first, main actor last
targets.sort(key=lambda a: a["refPath"].split(".")[-1].startswith("Landscape_"))
failed = []
for a in targets:
    text, err = ue.call("Scene", "remove_from_scene", {"actor": a})
    if err or "false" in text.lower():
        failed.append((a["refPath"].split(".")[-1], text[:200]))
print("deleted:", len(targets) - len(failed), " failed:", len(failed))
for f in failed[:5]:
    print("  ", f)
must(ue.call("Asset", "save_assets", {"asset_paths": []}), "save")
left = [a for a in must(ue.call("Scene", "find_actors", {"name": "", "tag": "", "collision_channels": []}), "after", show=0)
        if "Landscape" in a["refPath"].split(".")[-1] and "Gizmo" not in a["refPath"]]
print("landscape actors left:", len(left), [a["refPath"].split(".")[-1][:40] for a in left[:5]])
