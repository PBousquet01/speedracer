"""Art pass: puts the art materials on the level's landscape (L_OpenWorld). Run after build_materials.py.

The landscape's streaming proxies inherit the material from the Landscape actor, so one property is enough.
"""
import json
import ue
from ue import must

LANDSCAPE_MATERIAL = "/Game/Game/Art/Materials/M_Landscape.M_Landscape"

for a in must(ue.call("Scene", "find_actors", {"name": "", "tag": "", "collision_channels": []}), "actors", show=0):
    if a["refPath"].split(".")[-1].startswith("Landscape_"):
        must(ue.call("Obj", "set_properties", {"instance": a, "values": json.dumps({"LandscapeMaterial": LANDSCAPE_MATERIAL})}), "landscape material", show=0)
must(ue.call("Asset", "save_assets", {"asset_paths": []}), "save", show=0)
print("landscape material applied")
