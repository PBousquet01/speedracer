"""Art pass: imports the generated textures and builds the materials of L_OpenWorld (/Game/Game/Art).

Run order: tools/art/make_art_textures.py (draws the PNGs) -> this script -> apply_art.py (puts them in the level).
Re-runnable: existing assets are kept and rebuilt in place, so the level's references stay valid.

M_Landscape  landscape auto-material, no hand painting: grass everywhere, dirt on the racing line (T_CourseMask.R),
             rock on steep slopes (from the surface normal), drier grass high up (world height). All tiling sizes,
             thresholds and tints are parameters (group Landscape|...), so a new look = a material instance.
M_CourseSurface  master material of every course piece (ramps, slabs, arches, towers): cut-stone slabs projected in
             world space (so scaled boxes never look stretched) x BaseColor, optional forward-pointing chevrons
             (launch ramps: shows where the jump goes) and optional glow. One MI_Course_* instance per kind of piece.
"""
import os
import ue
import matkit as K

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
TEX_DIR = "/Game/Game/Art/Textures"
MAT_DIR = "/Game/Game/Art/Materials"
MAP_SIZE_CM = 1009 * 200.0
WORLD_ALIGNED = "/Engine/Functions/Engine_MaterialFunctions01/Texturing/WorldAlignedTexture.WorldAlignedTexture"          # T_CourseMask covers 1009 px x 2 m (see make_art_textures.py)


def import_textures():
    for name, linear in (("T_Grass_D", False), ("T_Rock_D", False), ("T_Dirt_D", False), ("T_Stone_D", False),
                         ("T_CourseMask", True)):
        K.import_texture(TEX_DIR, name, os.path.join(ROOT, "art", "textures", name + ".png"), linear)


def tex_path(name):
    return f"{TEX_DIR}/{name}.{name}"


def build_landscape():
    g = K.Graph(MAT_DIR, "M_Landscape")
    wp = g.node("WorldPosition")
    xy, z = (wp, "XY"), (wp, "Z")

    # grass: two tiling sizes averaged, so the repeat is not visible from the air
    grass_tile = g.scalar("GrassTileCm", 700, "Landscape|Tiling")
    grass_a = g.texture("GrassTexture", tex_path("T_Grass_D"), g.op("Divide", xy, grass_tile), "Landscape|Textures")
    grass_b = g.texture("GrassTextureFar", tex_path("T_Grass_D"),
                        g.op("Divide", xy, g.op("Multiply", grass_tile, g.const(6.3))), "Landscape|Textures")
    grass = g.op("LinearInterpolate", grass_a, grass_b, g.const(0.5))

    # course mask: R = racing line, G = large-scale variation
    mask = g.texture("CourseMask", tex_path("T_CourseMask"),
                     g.op("Add", g.op("Divide", xy, g.const(MAP_SIZE_CM)), g.const(0.5)), "Landscape|Textures", mask=True)
    tint = g.op("LinearInterpolate", g.vector("GrassTintA", (0.85, 1.0, 0.8), "Landscape|Colour"),
                g.vector("GrassTintB", (1.1, 1.04, 0.88), "Landscape|Colour"), (mask, "G"))
    grass = g.op("Multiply", grass, tint)

    # drier, lighter grass high up (summit and big crests)
    high = g.op("Saturate", g.op("Divide", g.op("Subtract", z, g.scalar("HighGrassStartCm", 7000, "Landscape|Height")),
                                 g.scalar("HighGrassBlendCm", 5000, "Landscape|Height")))
    grass = g.op("LinearInterpolate", grass, g.op("Multiply", grass, g.vector("HighGrassTint", (1.15, 1.08, 0.85), "Landscape|Colour")), high)

    # dirt on the racing line
    dirt = g.texture("DirtTexture", tex_path("T_Dirt_D"), g.op("Divide", xy, g.scalar("DirtTileCm", 500, "Landscape|Tiling")), "Landscape|Textures")
    ground = g.op("LinearInterpolate", grass, dirt, (mask, "R"))

    # rock on steep slopes; its bands follow the world height (UV = horizontal distance, height)
    rock_tile = g.scalar("RockTileCm", 1600, "Landscape|Tiling")
    wx = g.op("ComponentMask", wp, R=True, G=False, B=False, A=False)
    wy = g.op("ComponentMask", wp, R=False, G=True, B=False, A=False)
    rock_uv = g.op("Divide", g.op("AppendVector", g.op("Add", wx, wy), z), rock_tile)
    rock = g.texture("RockTexture", tex_path("T_Rock_D"), rock_uv, "Landscape|Textures")
    nz = g.op("ComponentMask", g.node("VertexNormalWS"), R=False, G=False, B=True, A=False)
    steep = g.op("Saturate", g.op("Multiply", g.op("Subtract", g.scalar("RockSlopeStartNormalZ", 0.84, "Landscape|Slope"), nz),
                                  g.scalar("RockSlopeSharpness", 9, "Landscape|Slope")))
    steep = g.op("Multiply", steep, g.op("OneMinus", (mask, "R")))      # the racing line stays dirt, even on walls
    g.out(g.op("LinearInterpolate", ground, rock, steep), "MP_BaseColor")
    g.out(g.scalar("Roughness", 0.9, "Landscape|Surface"), "MP_Roughness")
    g.out(g.scalar("Specular", 0.3, "Landscape|Surface"), "MP_Specular")
    return g.done()


def build_course_surface():
    g = K.Graph(MAT_DIR, "M_CourseSurface")
    # stone slabs, projected along the world axes (WorldAlignedTexture), tinted by BaseColor
    wat = g.node("MaterialFunctionCall", MaterialFunction=WORLD_ALIGNED)
    g.link(g.node("TextureObjectParameter", ParameterName="StoneTexture", Group="Course|Textures", Texture=tex_path("T_Stone_D")), wat, "TextureObject")
    g.link(g.op("Multiply", g.node("Constant3Vector", Constant={"R": 1, "G": 1, "B": 1, "A": 1}),
                g.scalar("StoneTileCm", 800, "Course|Tiling")), wat, "TextureSize")
    base = g.vector("BaseColor", (0.8, 0.74, 0.62), "Course|Colour")
    colour = g.op("Multiply", (wat, "XYZ Texture"), base)

    # chevrons along the piece's length, pointing forward: frac(along * count + |across - 0.5| * sharpness).
    # On the engine cube's top face, texture V runs along the box's X (the ramp's length) and U across it.
    uv = g.node("TextureCoordinate")
    v = g.op("ComponentMask", uv, R=True, G=False, B=False, A=False)      # across
    u = g.op("ComponentMask", uv, R=False, G=True, B=False, A=False)      # along
    phase = g.op("Add", g.op("Multiply", u, g.scalar("ChevronCount", 2, "Course|Chevrons")),
                 g.op("Multiply", g.op("Abs", g.op("Subtract", v, g.const(0.5))), g.scalar("ChevronSharpness", 1.2, "Course|Chevrons")))
    chevron = g.op("Multiply", g.op("Round", g.op("Frac", phase)), g.scalar("ChevronAmount", 0, "Course|Chevrons"))
    chev_col = g.vector("ChevronColor", (1.0, 0.45, 0.05), "Course|Chevrons")
    g.out(g.op("LinearInterpolate", colour, chev_col, chevron), "MP_BaseColor")

    # glow: the whole piece (beacons) and / or the chevrons (aiming at a launch ramp from far away)
    glow = g.op("Add", g.op("Multiply", base, g.scalar("GlowStrength", 0, "Course|Glow")),
                g.op("Multiply", g.op("Multiply", chev_col, chevron), g.scalar("ChevronGlow", 0, "Course|Glow")))
    g.out(glow, "MP_EmissiveColor")
    g.out(g.scalar("Roughness", 0.7, "Course|Surface"), "MP_Roughness")
    return g.done()


# One instance per kind of course piece (colours in linear 0-1). Used by levelkit.py.
COURSE_INSTANCES = {
    "MI_Course_Stone": ({}, {"BaseColor": (0.80, 0.74, 0.62)}),                         # slabs, bridges, supports
    "MI_Course_Trim": ({"StoneTileCm": 1200}, {"BaseColor": (0.10, 0.36, 0.40)}),                          # gate pillars and beams, towers
    "MI_Course_LaunchRamp": ({"ChevronAmount": 1, "ChevronGlow": 0.1, "ChevronCount": 1, "ChevronSharpness": 1.0},
                             {"BaseColor": (0.16, 0.19, 0.25), "ChevronColor": (1.0, 0.28, 0.02)}),   # slate + orange
    "MI_Course_Beacon": ({"GlowStrength": 6, "StoneTileCm": 300}, {"BaseColor": (1.0, 0.55, 0.15)}),   # tower tops
}


def build_course_instances(parent):
    for name, (scalars, vectors) in COURSE_INSTANCES.items():
        K.instance(MAT_DIR, name, parent, scalars, vectors)


if __name__ == "__main__":
    import_textures()
    print("M_Landscape:", build_landscape()["refPath"])
    build_course_instances(build_course_surface())
    print("course materials:", ", ".join(COURSE_INSTANCES))
