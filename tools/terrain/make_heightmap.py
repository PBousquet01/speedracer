"""Generate the 'Green Highlands' heightmap for L_OpenWorld.

Output (repo folder art/heightmaps/):
  H_Highlands.png          16-bit grayscale, 2017 x 2017 (1 px = 1 m with landscape scale 100)
  H_Highlands_preview.png  coloured preview with zone labels
  zones.json               zone centres in Unreal world coordinates (cm), for placing gameplay objects

Height encoding (Unreal, Z scale 100): value = 32768 + metres * 128  ->  range -256 m .. +256 m.
Run: python make_heightmap.py
"""
import json, math, os
import numpy as np
from PIL import Image, ImageDraw

N = 2017                        # Unreal-recommended landscape size (vertices)
OUT = os.path.join(os.path.dirname(__file__), "..", "..", "art", "heightmaps")
os.makedirs(OUT, exist_ok=True)

u, v = np.meshgrid(np.linspace(0, 1, N), np.linspace(0, 1, N))   # u = X (east), v = Y
M = N - 1                                                         # metres across the map


def smoothstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


def blur(a, radius, passes=3):
    """Separable box blur, repeated: close to a gaussian, keeps slopes smooth for CharacterMovement."""
    k = np.ones(2 * radius + 1) / (2 * radius + 1)
    for _ in range(passes):
        a = np.apply_along_axis(lambda r: np.convolve(r, k, mode="same"), 1, a)
        a = np.apply_along_axis(lambda c: np.convolve(c, k, mode="same"), 0, a)
    return a


def dist_to_segment(px, py, ax, ay, bx, by):
    """Distance (in metres) to segment AB and the position t (0..1) along it."""
    abx, aby = bx - ax, by - ay
    t = np.clip(((px - ax) * abx + (py - ay) * aby) / (abx * abx + aby * aby), 0, 1)
    dx, dy = px - (ax + t * abx), py - (ay + t * aby)
    return np.sqrt(dx * dx + dy * dy) * M, t


h = np.zeros((N, N))

# 1. gentle base undulation (Â±3 m)
h += 3 * np.sin(u * 9.0) * np.cos(v * 7.0)

# 2. start plateau (north-west), flat top at 120 m
d = np.sqrt((u - 0.18) ** 2 + (v - 0.18) ** 2) * M
h = np.maximum(h, 120 * (1 - smoothstep(110, 220, d)))

# 3. downhill valley: a 60 m wide road falling from 110 m to 5 m over ~1.2 km
d, t = dist_to_segment(u, v, 0.24, 0.24, 0.72, 0.62)
road = 5 + 105 * (1 - t) ** 1.4
h = np.where(d < 30, np.maximum(h, road), np.maximum(h, road * (1 - smoothstep(30, 90, d))))

# 4. landmark mountain (north-east), peak 180 m
d = np.sqrt((u - 0.78) ** 2 + (v - 0.18) ** 2) * M
h = np.maximum(h, 180 * (1 - smoothstep(0, 330, d)) ** 1.6)

# 5. canyon (east, north-south): U-shaped half-pipe, 25 m deep, 80 m wide
in_canyon = smoothstep(0.30, 0.36, v) * (1 - smoothstep(0.88, 0.94, v))
dx = np.abs(u - 0.90) * M
profile = np.where(dx < 40, -25 * (1 - (dx / 40) ** 2), 0)
h = h + profile * in_canyon

# 6. rolling hills (south-west)
hills = smoothstep(0.02, 0.10, u) * (1 - smoothstep(0.40, 0.48, u)) * smoothstep(0.55, 0.62, v) * (1 - smoothstep(0.92, 0.97, v))
h += hills * 8 * (np.sin(u * M / 60) * np.sin(v * M / 75) + 1)

# 7. speed plain (south-centre): flatten to 0 m
plain = smoothstep(0.46, 0.50, u) * (1 - smoothstep(0.80, 0.84, u)) * smoothstep(0.72, 0.76, v) * (1 - smoothstep(0.94, 0.97, v))
h = h * (1 - plain)

# 8. raised border to close the map
edge = np.minimum(np.minimum(u, 1 - u), np.minimum(v, 1 - v)) * M
h += 40 * (1 - smoothstep(0, 60, edge))

h = blur(h, 4)

# ---- export 16-bit heightmap
val = np.clip(32768 + h * 128, 0, 65535).astype(np.uint16)
Image.fromarray(val).save(os.path.join(OUT, "H_Highlands.png"))

# ---- zones in Unreal world coordinates (landscape centred on origin, 100 cm per pixel)
def world(uu, vv):
    return {"x": round((uu - 0.5) * M * 100), "y": round((vv - 0.5) * M * 100)}
zones = {
    "StartPlateau": world(0.18, 0.18), "ValleyTop": world(0.24, 0.24), "ValleyBottom": world(0.72, 0.62),
    "Mountain": world(0.78, 0.18), "CanyonNorth": world(0.90, 0.36), "CanyonSouth": world(0.90, 0.88),
    "Hills": world(0.25, 0.78), "SpeedPlain": world(0.65, 0.85),
}
json.dump(zones, open(os.path.join(OUT, "zones.json"), "w"), indent=2)

# ---- coloured preview
lo, hi = h.min(), h.max()
g = ((h - lo) / (hi - lo) * 255).astype(np.uint8)
rgb = np.stack([g * 0.55 + 40, g * 0.75 + 60, g * 0.45 + 30], axis=-1).clip(0, 255).astype(np.uint8)
img = Image.fromarray(rgb).resize((1008, 1008))
dr = ImageDraw.Draw(img)
for name, (uu, vv) in {"Start plateau": (0.18, 0.18), "Downhill valley": (0.48, 0.43), "Mountain": (0.78, 0.18),
                       "Canyon": (0.90, 0.62), "Hills": (0.25, 0.78), "Speed plain": (0.65, 0.85)}.items():
    x, y = uu * 1008, vv * 1008
    dr.ellipse([x - 5, y - 5, x + 5, y + 5], fill=(255, 60, 60))
    dr.text((x + 8, y - 6), name, fill=(255, 255, 255))
img.save(os.path.join(OUT, "H_Highlands_preview.png"))
print(f"height range {lo:.1f} m .. {hi:.1f} m; files in {os.path.abspath(OUT)}")

