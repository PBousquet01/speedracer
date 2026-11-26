"""Count actors per label in the current level (load the whole World Partition map first!).
Prints every label that exists more than once."""
import collections, json, ue
from ue import must
acts = must(ue.call("Scene", "find_actors", {"name": "", "tag": "", "collision_channels": []}), "actors", show=0)
labels = collections.Counter()
for a in acts:
    labels[json.loads(ue.call("Actor", "get_label", {"actor": a})[0])["returnValue"]] += 1
dupes = {k: v for k, v in labels.items() if v > 1}
print("actors:", len(acts), " labels:", len(labels), " duplicated labels:", len(dupes))
for k, v in sorted(dupes.items()):
    print(f"  {k} x{v}")
