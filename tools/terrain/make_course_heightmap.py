"""Generate the flow-course terrain of L_OpenWorld from course.py.

Output (art/heightmaps/):
  H_Course.png           16-bit heightmap, 2017 x 2017 (1 px = 1 m, landscape scale 100, centred on the origin)
  H_Course_preview.png   coloured preview with the racing line
  course.json            the centreline every 10 m in Unreal world cm (x, y, z of the floor, heading in degrees)
Height encoding: value = 32768 + metres * 128.
Run: python make_course_heightmap.py
"""
import json, math, os
import numpy as np
from PIL import Image, ImageDraw
import course

N = 2017
OUT = os.path.join(os.path.dirname(__file__), "..", "..", "art", "heightmaps")
R = 140                                    # metres of influence around the course

u, v, s, hd, curv = course.centreline(step_m=2.0)
hc = course.height_profile(s, s[-1])
px, py = u * (N - 1), v * (N - 1)

# ---------------- background terrain: rolling hills, a mountain around the start, raised border
gu, gv = np.meshgrid(np.arange(N), np.arange(N))
base = 22 + 10 * np.sin(gu / 140.0) * np.cos(gv / 170.0) + 6 * np.sin((gu + gv) / 90.0)
d_start = np.hypot(gu - px[0], gv - py[0])
base = np.maximum(base, 150 * np.exp(-(d_start / 260.0) ** 2))
edge = np.minimum(np.minimum(gu, N - 1 - gu), np.minimum(gv, N - 1 - gv))
base += 60 * (1 - np.clip(edge / 80.0, 0, 1)) ** 2

# ---------------- distance to the course (and which point of it), stamped sample by sample
best_d = np.full((N, N), np.inf)
best_i = np.zeros((N, N), dtype=np.int32)
best_lat = np.zeros((N, N))
# smooth "embankment" height: inverse-distance weighted average of the wall tops of every nearby course point.
# Using only the nearest point made 20 m steps where two parts of the course pass close to each other.
w_sum = np.zeros((N, N))
h_sum = np.zeros((N, N))
for i in range(len(s)):
    x0, y0 = int(px[i]), int(py[i])
    xa, xb, ya, yb = max(0, x0 - R), min(N, x0 + R + 1), max(0, y0 - R), min(N, y0 + R + 1)
    dx = gu[ya:yb, xa:xb] - px[i]
    dy = gv[ya:yb, xa:xb] - py[i]
    d = np.hypot(dx, dy)
    win = best_d[ya:yb, xa:xb]
    closer = d < win
    win[closer] = d[closer]
    best_i[ya:yb, xa:xb][closer] = i
    # signed lateral offset: + on the left of the travel direction
    lat = -dx * math.sin(hd[i]) + dy * math.cos(hd[i])
    best_lat[ya:yb, xa:xb][closer] = lat[closer]
    w = 1.0 / np.maximum(d, course.WALL_END) ** 4
    w_sum[ya:yb, xa:xb] += w
    h_sum[ya:yb, xa:xb] += w * (hc[i] + course.WALL_HEIGHT)

near = np.isfinite(best_d)
lat = best_lat
a = np.where(near, best_d, R)          # true distance to the course (correct past its ends too)
floor_h = hc[best_i]
# banking: raise the outer side of turns (outer = opposite to the curvature sign)
bank = np.clip(-curv[best_i] * course.BANK_PER_CURV, -course.BANK_MAX, course.BANK_MAX)
course_h = floor_h + bank * np.clip(lat / course.FLOOR_HALF, -1, 1) * 0.5
wall = np.clip((a - course.FLOOR_HALF) / (course.WALL_END - course.FLOOR_HALF), 0, 1)
course_h = course_h + course.WALL_HEIGHT * wall ** 2
# beyond the walls, blend into the background terrain
t = np.clip((a - course.WALL_END) / (R - course.WALL_END), 0, 1)
t = t * t * (3 - 2 * t)
embank = np.where(w_sum > 0, h_sum / np.maximum(w_sum, 1e-30), base)
outside = np.where(a > course.WALL_END, embank * (1 - t) + base * t, course_h)
h = np.where(near, outside, base)


def blur(arr, radius, passes=2):
    """Box blur that repeats the edge values (padding with zeros made a cliff along the map border)."""
    k = np.ones(2 * radius + 1) / (2 * radius + 1)
    for _ in range(passes):
        arr = np.apply_along_axis(lambda r: np.convolve(np.pad(r, radius, mode="edge"), k, mode="valid"), 1, arr)
        arr = np.apply_along_axis(lambda c: np.convolve(np.pad(c, radius, mode="edge"), k, mode="valid"), 0, arr)
    return arr


h = blur(h, 2)
val = np.clip(32768 + h * 128, 0, 65535).astype(np.uint16)
Image.fromarray(val).save(os.path.join(OUT, "H_Course.png"))

# ---------------- course data for the level scripts (world cm), every 10 m
pts = []
for i in range(0, len(s), 5):
    pts.append({"s_m": round(float(s[i]), 1),
                "x": round((u[i] - 0.5) * (N - 1) * 100), "y": round((v[i] - 0.5) * (N - 1) * 100),
                "z": round(float(hc[i]) * 100), "heading_deg": round(math.degrees(hd[i]) % 360, 1)})
json.dump({"length_m": round(float(s[-1])), "points": pts}, open(os.path.join(OUT, "course.json"), "w"), indent=1)

# ---------------- preview
lo, hi = h.min(), h.max()
g = (h - lo) / (hi - lo)
rgb = np.stack([60 + 120 * g, 120 + 110 * g, 50 + 60 * g], -1).clip(0, 255).astype(np.uint8)
img = Image.fromarray(rgb).resize((1008, 1008))
dr = ImageDraw.Draw(img)
dr.line(list(zip(px / 2, py / 2)), fill=(255, 220, 60), width=2)
dr.ellipse([px[0] / 2 - 6, py[0] / 2 - 6, px[0] / 2 + 6, py[0] / 2 + 6], fill=(60, 200, 255))
dr.text((px[0] / 2 + 8, py[0] / 2 - 6), "START", fill=(255, 255, 255))
dr.ellipse([px[-1] / 2 - 6, py[-1] / 2 - 6, px[-1] / 2 + 6, py[-1] / 2 + 6], fill=(255, 80, 80))
dr.text((px[-1] / 2 + 8, py[-1] / 2 - 6), "FINISH", fill=(255, 255, 255))
img.save(os.path.join(OUT, "H_Course_preview.png"))
print(f"course {s[-1]:.0f} m, terrain {lo:.1f} .. {hi:.1f} m -> {os.path.abspath(OUT)}")

