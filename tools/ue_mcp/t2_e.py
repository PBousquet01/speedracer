import json, ue
from ue import must, ref
r = must(ue.call("Scene", "add_to_scene_from_asset", {"asset_path": "/Engine/BasicShapes/Cube", "name": "TestRamp_20deg",
         "xform": {"location": {"x": 0, "y": -4000, "z": 700}, "rotation": {"pitch": 20, "yaw": 0, "roll": 0},
                   "scale": {"x": 30, "y": 8, "z": 1}}}), "ramp", show=400)
must(ue.call("Actor", "set_label", {"actor": r, "label": "TestRamp_20deg"}), "label")
must(ue.call("Scene", "set_actor_folder", {"actor": r, "folder_path": "Test"}), "folder")
must(ue.call("Asset", "save_assets", {"asset_paths": []}), "save")
print(must(ue.call("Actor", "get_actor_bounds", {"actor": r}), "bounds"))
