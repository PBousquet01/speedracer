"""Art pass: imports the generated textures and builds the materials of L_OpenWorld (/Game/Game/Art).

Run order: tools/art/make_art_textures.py (draws the PNGs) -> this script -> apply_art.py (puts them in the level).
Re-runnable: existing assets are kept and rebuilt in place, so the level's references stay valid.

M_Landscape  landscape auto-material, no hand painting: grass everywhere, dirt on the racing line (T_CourseMask.R),
             rock on steep slopes (from the surface normal), drier grass high up (world height). All tiling sizes,
             thresholds and tints are parameters (group Landscape|...), so a new look = a material instance.
"""
import os
import ue
import matkit as K

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
TEX_DIR = "/Game/Game/Art/Textures"
MAT_DIR = "/Game/Game/Art/Materials"
MAP_SIZE_CM = 1009 * 200.0          # T_CourseMask covers 1009 px x 2 m (see make_art_textures.py)


def import_textures():
    for name, linear in (("T_Grass_D", False), ("T_Rock_D", False), ("T_Dirt_D", False), ("T_CourseMask", True)):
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


if __name__ == "__main__":
    import_textures()
    print("M_Landscape:", build_landscape()["refPath"])
