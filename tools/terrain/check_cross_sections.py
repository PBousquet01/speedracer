"""Print the terrain cross-section at regular points of the course (metres above the course floor)."""
import json, math, os
import numpy as np
from PIL import Image
D = os.path.join(os.path.dirname(__file__), "..", "..", "art", "heightmaps")
H = (np.asarray(Image.open(os.path.join(D, "H_Course.png")), dtype=float) - 32768) / 128
c = json.load(open(os.path.join(D, "course.json")))
OFFS = (-45, -30, -18, 0, 18, 30, 45)
print("offsets (m, left -> right):", OFFS)
for p in c["points"][20::30]:
    px, py = p["x"] / 100 + 1008, p["y"] / 100 + 1008
    hd = math.radians(p["heading_deg"])
    prof = [H[int(round(py + o * math.cos(hd))), int(round(px - o * math.sin(hd)))] - p["z"] / 100 for o in OFFS]
    print(f"s={p['s_m']:6.0f}  floor={p['z'] / 100:6.1f} m  ", [round(x, 1) for x in prof])
