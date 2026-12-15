"""Art pass: puts the art assets in the game. Run after build_materials.py and build_meshes.py.

1. The landscape of L_OpenWorld gets M_Landscape (its streaming proxies inherit it from the Landscape actor).
2. The world objects get their art meshes on their `Visual` component (look only: NoCollision, the Trigger does
   the work; triggers, launch values and gameplay are not touched):
     BP_Ring      SM_Ring (gold, 90 cm) + a RotatingMovement component `Spin` (slow turn, reads as a pickup)
     BP_Spring    SM_Spring (base, coil, red cap; 70 cm tall, sits on the actor's origin)
     BP_BoostPad  SM_BoostPad (200 x 150 cm, scrolling arrows on its top panel)
   Actors already placed in the level keep the values they were saved with: rebuild the course afterwards
   (clear_old_dressing.py + build_course.py) so every ring, spring and pad is spawned with the new look.
"""
import json
import ue
import worldkit as wk
from ue import must

LANDSCAPE_MATERIAL = "/Game/Game/Art/Materials/M_Landscape.M_Landscape"
MESH = "/Game/Game/Art/Meshes/{0}.{0}"
RING_SPIN = {"pitch": 0.0, "yaw": 120.0, "roll": 0.0}           # deg/s around the vertical axis
VISUALS = {   # Blueprint -> new Visual settings (location in cm, relative to the actor)
    "BP_Ring": {"StaticMesh": MESH.format("SM_Ring"), "RelativeScale3D": {"x": 0.9, "y": 0.9, "z": 0.9},
                "RelativeRotation": {"pitch": 0, "yaw": 0, "roll": 0}, "RelativeLocation": {"x": 0, "y": 0, "z": 0}},
    "BP_Spring": {"StaticMesh": MESH.format("SM_Spring"), "RelativeScale3D": {"x": 1, "y": 1, "z": 1},
                  "RelativeLocation": {"x": 0, "y": 0, "z": 0}},
    "BP_BoostPad": {"StaticMesh": MESH.format("SM_BoostPad"), "RelativeScale3D": {"x": 1, "y": 1, "z": 1},
                    "RelativeLocation": {"x": 0, "y": 0, "z": 0}},
}


def apply_landscape():
    for a in must(ue.call("Scene", "find_actors", {"name": "", "tag": "", "collision_channels": []}), "actors", show=0):
        if a["refPath"].split(".")[-1].startswith("Landscape_"):
            must(ue.call("Obj", "set_properties", {"instance": a, "values": json.dumps({"LandscapeMaterial": LANDSCAPE_MATERIAL})}), "landscape", show=0)


def apply_visuals():
    for bp_name, values in VISUALS.items():
        path = f"/Game/Game/World/{bp_name}"
        visual = ue.ref(f"{path}.{bp_name}_C:Visual_GEN_VARIABLE")
        values = dict(values, OverrideMaterials=[], BodyInstance={"CollisionProfileName": "NoCollision"})
        must(ue.call("Obj", "set_properties", {"instance": visual, "values": json.dumps(values)}), bp_name, show=0)
        bp = ue.ref(f"{path}.{bp_name}")
        if bp_name == "BP_Ring":
            spin = ue.ref(f"{path}.{bp_name}_C:Spin_GEN_VARIABLE")
            if ue.call("Obj", "get_properties", {"instance": spin, "properties": ["RotationRate"]})[1]:   # not there yet
                wk.add_component(bp, "/Script/Engine.RotatingMovementComponent", "Spin")
            must(ue.call("Obj", "set_properties", {"instance": spin, "values": json.dumps({"RotationRate": RING_SPIN})}), "spin", show=0)
        must(ue.call("BP", "compile_blueprint", {"blueprint": bp}), bp_name + " compile", show=0)
        must(ue.call("Asset", "save_assets", {"asset_paths": [path]}), "save", show=0)


if __name__ == "__main__":
    apply_landscape()
    apply_visuals()
    must(ue.call("Asset", "save_assets", {"asset_paths": []}), "save", show=0)
    print("art applied")
