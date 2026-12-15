"""Art pass: draws the original textures of L_OpenWorld (no third-party images: everything is generated here).

Writes art/textures/*.png, imported by tools/ue_mcp/build_materials.py into /Game/Game/Art/Textures:
  T_Grass_D, T_Rock_D, T_Dirt_D   tileable 1024 x 1024 colour maps (the landscape tiles them in world space)
  T_Stone_D                       tileable light-grey cut-stone slabs, tinted by M_CourseSurface (course pieces)
  T_CourseMask                    one pixel = 2 m over the whole map. R = racing-line dirt strip (1 on the line,
                                  0 beyond FLOOR edge), G = large-scale variation noise (breaks up repeating tiles)
Deterministic (fixed seeds): re-running gives the same images. Change a colour below, re-run, re-import.
"""
import json, os
import numpy as np
from PIL import Image

ROOT = os.path.join(os.path.dirname(__file__), "..", "..")
OUT = os.path.join(ROOT, "art", "textures")
SIZE = 1024
MAP_PX = 2017                        # heightmap size: 1 px = 1 m, landscape centred on the origin
MASK_PX, MASK_M_PER_PX = 1009, 2.0   # course mask covers the same 2016 m
LINE_CORE_M, LINE_EDGE_M = 8.0, 14.0 # dirt strip: full dirt up to 8 m from the line, fades out by 14 m

GRASS = [(0.13, 0.27, 0.07), (0.22, 0.38, 0.10), (0.38, 0.45, 0.16)]   # dark, mid, sunny-yellow green
ROCK = [(0.30, 0.32, 0.36), (0.48, 0.49, 0.52), (0.62, 0.58, 0.52)]    # blue-grey, grey, warm band
DIRT = [(0.42, 0.30, 0.19), (0.60, 0.46, 0.30), (0.74, 0.62, 0.45)]    # brown, sand, pale pebble


def tile_noise(rng, size, scale_px, octaves=4):
    """Tileable fractal noise in [0, 1]: random phases filtered in frequency space (periodic by construction)."""
    out = np.zeros((size, size))
    for o in range(octaves):
        f = np.fft.fftfreq(size)[:, None] ** 2 + np.fft.fftfreq(size)[None, :] ** 2
        cut = 1.0 / (scale_px / 2 ** o)
        spec = np.exp(-f / (cut * cut)) * np.exp(2j * np.pi * rng.random((size, size)))
        layer = np.real(np.fft.ifft2(spec))
        out += (layer - layer.mean()) / (layer.std() + 1e-9) * 0.5 ** o
    return np.clip(out / 3 + 0.5, 0, 1)


def palette(t, cols):
    """Blend three colours along t in [0, 1] (0 = first, 0.5 = second, 1 = third)."""
    c = np.array(cols)
    t = np.clip(t, 0, 1)[..., None]
    lo = c[0] + (c[1] - c[0]) * np.clip(t * 2, 0, 1)
    return lo + (c[2] - c[1]) * np.clip(t * 2 - 1, 0, 1)


def save(name, rgb):
    Image.fromarray((np.clip(rgb, 0, 1) * 255).astype(np.uint8)).save(os.path.join(OUT, name + ".png"))
    print("wrote", name)


def grass():
    rng = np.random.default_rng(1)
    clumps = tile_noise(rng, SIZE, 256)
    blades = tile_noise(rng, SIZE, 6, octaves=2)
    return palette(clumps * 0.75 + blades * 0.35 - 0.05, GRASS)


def rock():
    rng = np.random.default_rng(2)
    y = np.arange(SIZE)[:, None] * np.ones((1, SIZE))
    warp = tile_noise(rng, SIZE, 200) * 60
    strata = 0.5 + 0.5 * np.sin(2 * np.pi * 6 * (y + warp) / SIZE)              # 6 layered bands per tile
    grain = tile_noise(rng, SIZE, 10, octaves=3)
    cracks = (tile_noise(rng, SIZE, 40) > 0.72) * 0.25
    return palette(strata * 0.6 + grain * 0.4 - cracks, ROCK)


def dirt():
    rng = np.random.default_rng(3)
    base = tile_noise(rng, SIZE, 120) * 0.6 + tile_noise(rng, SIZE, 8, octaves=2) * 0.4
    pebbles = tile_noise(rng, SIZE, 3, octaves=1) > 0.82
    col = palette(base * 0.8, DIRT)
    col[pebbles] = np.array(DIRT[2]) * 1.05
    return col


def stone():
    """4 x 4 slabs per tile, each a slightly different shade, thin dark joints, fine grain. Near-white on purpose:
    M_CourseSurface multiplies it by the piece's colour."""
    rng = np.random.default_rng(6)
    cell = SIZE // 4
    shade = rng.uniform(0.86, 1.0, (4, 4))
    i = np.arange(SIZE)
    base = shade[(i // cell)[:, None], (i // cell)[None, :]]
    joint = ((i % cell < 6) | (i % cell > cell - 6))
    joints = joint[:, None] | joint[None, :]
    grain = tile_noise(rng, SIZE, 14, octaves=3)
    v = base * (0.9 + 0.12 * grain)
    v[joints] *= 0.75
    return np.dstack([v, v, v * 0.97])


def course_mask():
    pts = json.load(open(os.path.join(ROOT, "art", "heightmaps", "course.json")))["points"]
    # world (cm) of each mask pixel centre
    c = (np.arange(MASK_PX) - (MASK_PX - 1) / 2) * MASK_M_PER_PX * 100
    X, Y = np.meshgrid(c, c)
    best = np.full(X.shape, 1e12)
    xy = np.array([(p["x"], p["y"]) for p in pts])
    for a, b in zip(xy[:-1], xy[1:]):                                         # distance to each 10 m segment
        d = b - a
        t = np.clip(((X - a[0]) * d[0] + (Y - a[1]) * d[1]) / (d @ d), 0, 1)
        best = np.minimum(best, (X - a[0] - t * d[0]) ** 2 + (Y - a[1] - t * d[1]) ** 2)
    dist_m = np.sqrt(best) / 100
    rng = np.random.default_rng(4)
    wobble = (tile_noise(rng, MASK_PX - 1, 12)[np.arange(MASK_PX) % (MASK_PX - 1)][:, np.arange(MASK_PX) % (MASK_PX - 1)] - 0.5) * 4
    line = np.clip((LINE_EDGE_M - (dist_m + wobble)) / (LINE_EDGE_M - LINE_CORE_M), 0, 1)
    macro = tile_noise(np.random.default_rng(5), MASK_PX - 1, 90)
    macro = np.pad(macro, ((0, 1), (0, 1)), mode="wrap")
    return np.dstack([line, macro, np.zeros_like(line)])


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    save("T_Grass_D", grass())
    save("T_Rock_D", rock())
    save("T_Dirt_D", dirt())
    save("T_Stone_D", stone())
    save("T_CourseMask", course_mask())
