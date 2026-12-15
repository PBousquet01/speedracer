"""Art pass: imports the generated meshes (art/meshes/*.obj, from tools/art/make_art_meshes.py) into
/Game/Game/Art/Meshes, builds their materials, and assigns a material to every slot.

M_Prop            simple master for props: BaseColor, Metallic, Roughness, Glow (emissive = BaseColor x Glow).
                  Instances MI_Ring_Gold, MI_Spring_Base / Coil / Cap, MI_BoostPad_Body, MI_Rock, MI_Tree_*.
M_BoostPadArrows  the pad's top panel: cyan chevrons scrolling forward (Time -> panner), always glowing, so a pad
                  reads as "go faster, this way" and is easy to aim at from far away.
Re-runnable: meshes are re-imported over the old ones (the Blueprints that use them keep their references only if
the asset path stays the same, which it does).
"""
import json, os
import ue
import matkit as K
from ue import must

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
MESH_DIR, MAT_DIR = "/Game/Game/Art/Meshes", "/Game/Game/Art/Materials"
SMT = "editor_toolset.toolsets.static_mesh.StaticMeshTools"

# colours are linear 0-1. (scalars, vectors) per instance of M_Prop
PROP_INSTANCES = {
    "MI_Ring_Gold": ({"Metallic": 1.0, "Roughness": 0.22, "Glow": 0.35}, {"BaseColor": (1.0, 0.68, 0.12)}),
    "MI_Spring_Base": ({"Metallic": 0.0, "Roughness": 0.45, "Glow": 0.0}, {"BaseColor": (1.0, 0.72, 0.05)}),
    "MI_Spring_Coil": ({"Metallic": 1.0, "Roughness": 0.3, "Glow": 0.0}, {"BaseColor": (0.75, 0.77, 0.8)}),
    "MI_Spring_Cap": ({"Metallic": 0.0, "Roughness": 0.35, "Glow": 0.8}, {"BaseColor": (0.9, 0.06, 0.04)}),
    "MI_BoostPad_Body": ({"Metallic": 0.6, "Roughness": 0.4, "Glow": 0.0}, {"BaseColor": (0.04, 0.06, 0.12)}),
    "MI_Rock": ({"Metallic": 0.0, "Roughness": 0.9, "Glow": 0.0}, {"BaseColor": (0.42, 0.42, 0.44)}),
    "MI_Tree_Trunk": ({"Metallic": 0.0, "Roughness": 0.9, "Glow": 0.0}, {"BaseColor": (0.25, 0.15, 0.08)}),
    "MI_Tree_Pine": ({"Metallic": 0.0, "Roughness": 0.85, "Glow": 0.0}, {"BaseColor": (0.07, 0.22, 0.10)}),
    "MI_Tree_Round": ({"Metallic": 0.0, "Roughness": 0.85, "Glow": 0.0}, {"BaseColor": (0.20, 0.42, 0.10)}),
}
# mesh -> {slot: material}
MESHES = {
    "SM_Ring": {"Gold": "MI_Ring_Gold"},
    "SM_Spring": {"Base": "MI_Spring_Base", "Coil": "MI_Spring_Coil", "Cap": "MI_Spring_Cap"},
    "SM_BoostPad": {"Body": "MI_BoostPad_Body", "Arrows": "M_BoostPadArrows"},
    "SM_Rock_A": {"Rock": "MI_Rock"}, "SM_Rock_B": {"Rock": "MI_Rock"}, "SM_Rock_C": {"Rock": "MI_Rock"},
    "SM_Pine": {"Trunk": "MI_Tree_Trunk", "Leaves": "MI_Tree_Pine"},
    "SM_RoundTree": {"Trunk": "MI_Tree_Trunk", "Leaves": "MI_Tree_Round"},
}


def build_prop_material():
    g = K.Graph(MAT_DIR, "M_Prop")
    base = g.vector("BaseColor", (0.5, 0.5, 0.5), "Prop|Colour")
    g.out(base, "MP_BaseColor")
    g.out(g.op("Multiply", base, g.scalar("Glow", 0, "Prop|Glow")), "MP_EmissiveColor")
    g.out(g.scalar("Metallic", 0, "Prop|Surface"), "MP_Metallic")
    g.out(g.scalar("Roughness", 0.6, "Prop|Surface"), "MP_Roughness")
    return g.done()


def build_boost_arrows():
    """Chevrons: frac(U * count - |V - 0.5| * sharpness - Time * speed), rounded to stripes, scrolling along +U."""
    g = K.Graph(MAT_DIR, "M_BoostPadArrows")
    uv = g.node("TextureCoordinate")
    u = g.op("ComponentMask", uv, R=True, G=False, B=False, A=False)
    v = g.op("ComponentMask", uv, R=False, G=True, B=False, A=False)
    phase = g.op("Subtract", g.op("Multiply", u, g.scalar("ArrowCount", 3, "BoostPad|Arrows")),
                 g.op("Multiply", g.op("Abs", g.op("Subtract", v, g.const(0.5))), g.scalar("ArrowSharpness", 1.6, "BoostPad|Arrows")))
    phase = g.op("Subtract", phase, g.op("Multiply", g.node("Time"), g.scalar("ScrollSpeed", 1.5, "BoostPad|Arrows")))
    stripe = g.op("Round", g.op("Frac", phase))
    arrow, dark = g.vector("ArrowColor", (0.05, 0.85, 1.0), "BoostPad|Colour"), g.vector("PanelColor", (0.02, 0.05, 0.12), "BoostPad|Colour")
    g.out(g.op("LinearInterpolate", dark, arrow, stripe), "MP_BaseColor")
    g.out(g.op("Multiply", g.op("Multiply", arrow, stripe), g.scalar("ArrowGlow", 4, "BoostPad|Arrows")), "MP_EmissiveColor")
    return g.done()


def import_mesh(name):
    path = f"{MESH_DIR}/{name}"
    if K.asset_exists(path):
        must(ue.call("Asset", "delete", {"path": path}), "delete old " + name, show=0)
    src = os.path.join(ROOT, "art", "meshes", name + ".obj")
    return must(ue.call(SMT, "import_file", {"folder_path": MESH_DIR, "asset_name": name, "source_file": src,
                "import_materials": False, "combine_meshes": True}), name, show=0)[0]


def assign(mesh, slots):
    real = must(ue.call(SMT, "get_material_slots", {"mesh": mesh}), "slots", show=0)
    for slot in real:
        mat = slots.get(slot.removesuffix("Mat"))        # the OBJ importer names slots "<usemtl>Mat"
        if mat is None:
            print("  no material for slot", slot, "of", mesh["refPath"]); continue
        must(ue.call(SMT, "set_material", {"mesh": mesh, "slot_name": slot,
             "material": ue.ref(f"{MAT_DIR}/{mat}.{mat}")}), f"{slot}", show=0)
    must(ue.call("Asset", "save_assets", {"asset_paths": [mesh["refPath"].split(".")[0]]}), "save", show=0)


if __name__ == "__main__":
    import sys
    only = sys.argv[1:]                      # e.g. `python build_meshes.py SM_Rock_A SM_Pine`: re-import just those
    if only:
        for name in only:
            assign(import_mesh(name), MESHES[name])
            print("imported", name)
        sys.exit(0)
    prop = build_prop_material()
    build_boost_arrows()
    for name, (s, v) in PROP_INSTANCES.items():
        K.instance(MAT_DIR, name, prop, s, v)
    for name, slots in MESHES.items():
        assign(import_mesh(name), slots)
        print("imported", name)
