"""Small helpers to write a Material graph from a script (used by build_materials.py).

    g = Graph("/Game/Game/Art/Materials", "M_Example")    # (re)creates an empty material
    t = g.scalar("TileCm", 400, group="Tiling")            # parameter nodes: scalar / vector / texture
    m = g.op("Multiply", a, b)                              # any expression class, inputs by pin order
    g.out(m, "MP_BaseColor"); g.done()                      # connect to the material output, compile, save
Every node is laid out automatically at the end (layout_expressions), so scripts only describe the wiring.
"""
import json
import ue
from ue import must

MT = "editor_toolset.toolsets.material.MaterialTools"
TEX = "editor_toolset.toolsets.texture.TextureTools"
MIT = "editor_toolset.toolsets.material_instance.MaterialInstanceTools"
# default input pin names, in order, of the expression classes we use
PINS = {"Multiply": ("A", "B"), "Add": ("A", "B"), "Subtract": ("A", "B"), "Divide": ("A", "B"),
        "LinearInterpolate": ("A", "B", "Alpha"), "Saturate": ("None",), "ComponentMask": ("None",),
        "OneMinus": ("None",), "Frac": ("None",), "Abs": ("None",), "Round": ("None",), "AppendVector": ("A", "B"), "Power": ("Base", "Exp")}


def asset_exists(path):
    return json.loads(ue.call("Asset", "exists", {"path": path})[0]).get("returnValue", False)


def import_texture(folder, name, png, linear=False):
    """Import a PNG as a Texture2D, replacing an older import. linear=True for masks (no sRGB, mask compression).
    The materials that sample it must be rebuilt afterwards (build_materials.py does both in that order)."""
    if asset_exists(f"{folder}/{name}"):
        must(ue.call("Asset", "delete", {"path": f"{folder}/{name}"}), "delete old " + name, show=0)
    tex = must(ue.call(TEX, "import_file", {"folder_path": folder, "asset_name": name, "source_file": png}), name, show=0)[0]
    if linear:
        must(ue.call("Obj", "set_properties", {"instance": tex, "values": json.dumps(
            {"SRGB": False, "CompressionSettings": "TC_Masks"})}), name + " linear", show=0)
    return tex


class Graph:
    def __init__(self, folder, name):
        path = f"{folder}/{name}"
        if asset_exists(path):          # keep the asset (levels reference it), only clear its graph
            self.mat = ue.ref(f"{path}.{name}")
            for e in must(ue.call(MT, "get_expressions", {"material_or_function": self.mat}), "nodes", show=0):
                ue.call(MT, "delete_expression", {"material_or_function": self.mat, "expression": e})
        else:
            self.mat = must(ue.call(MT, "create_material", {"folder_path": folder, "asset_name": name}), name, show=0)
        self.name = name

    def node(self, cls, **props):
        e = must(ue.call(MT, "add_expression", {"material_or_function": self.mat,
                 "expression_class": ue.ref(f"/Script/Engine.MaterialExpression{cls}")}), cls, show=0)
        if props:
            must(ue.call("Obj", "set_properties", {"instance": e, "values": json.dumps(props)}), cls + " props", show=0)
        return e

    def link(self, src, dst, pin, out=""):
        if isinstance(src, tuple):                      # (node, "G") picks a named output pin
            src, out = src
        must(ue.call(MT, "connect_expressions", {"from_expression": src, "from_output_name": out,
             "to_expression": dst, "to_input_name": pin}), f"link {pin}", show=0)

    def op(self, cls, *inputs, **props):
        e = self.node(cls, **props)
        for pin, src in zip(PINS[cls], inputs):
            if src is not None:
                self.link(src, e, pin)
        return e

    def const(self, value):
        return self.node("Constant", R=float(value))

    def scalar(self, name, value, group):
        return self.node("ScalarParameter", ParameterName=name, DefaultValue=float(value), Group=group)

    def vector(self, name, rgb, group):
        r, g, b = rgb
        return self.node("VectorParameter", ParameterName=name, Group=group,
                         DefaultValue={"R": r, "G": g, "B": b, "A": 1.0})

    def texture(self, name, tex_path, uv, group, mask=False):
        e = self.node("TextureSampleParameter2D", ParameterName=name, Group=group, Texture=tex_path,
                      SamplerType="SAMPLERTYPE_Masks" if mask else "SAMPLERTYPE_Color")
        self.link(uv, e, "UVs")
        return e

    def out(self, src, prop):
        out = ""
        if isinstance(src, tuple):
            src, out = src
        must(ue.call(MT, "connect_to_output", {"expression": src, "output_name": out, "material_property": prop}), prop, show=0)

    def done(self):
        ue.call(MT, "layout_expressions", {"material_or_function": self.mat})
        must(ue.call(MT, "recompile", {"material_or_function": self.mat}), self.name + " compile", show=0)
        must(ue.call("Asset", "save_assets", {"asset_paths": [self.mat["refPath"].split(".")[0]]}), "save", show=0)
        return self.mat


def instance(folder, name, parent, scalars=None, vectors=None):
    """Create (or re-create) a material instance with the given parameter values."""
    path = f"{folder}/{name}"
    if asset_exists(path):              # keep the asset (meshes reference it), only update its values
        mi = ue.ref(f"{path}.{name}")
        must(ue.call(MIT, "set_parent", {"instance": mi, "parent": parent}), name + " parent", show=0)
    else:
        mi = must(ue.call(MIT, "create", {"folder_path": folder, "asset_name": name, "parent": parent}), name, show=0)
    for k, v in (scalars or {}).items():
        must(ue.call(MIT, "set_scalar_parameter", {"instance": mi, "name": k, "value": float(v)}), f"{name}.{k}", show=0)
    for k, (r, g, b) in (vectors or {}).items():
        must(ue.call(MIT, "set_vector_parameter", {"instance": mi, "name": k, "value": {"r": r, "g": g, "b": b, "a": 1.0}}), f"{name}.{k}", show=0)
    must(ue.call("Asset", "save_assets", {"asset_paths": [path]}), "save", show=0)
    return mi
