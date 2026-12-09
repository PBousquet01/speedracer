"""Compare the terrain in the editor with the old and the new heightmap on a 5x5 grid of points."""
import json, os
import numpy as np
from PIL import Image
import ue
D = os.path.join(os.path.dirname(__file__), "..", "..", "art", "heightmaps")
old = (np.asarray(Image.open(os.path.join(D, "H_Highlands.png")), dtype=float) - 32768) / 128
new = (np.asarray(Image.open(os.path.join(D, "H_Course.png")), dtype=float) - 32768) / 128
acts = json.loads(ue.call("Scene", "find_actors", {"name": "", "tag": "", "collision_channels": []})[0])["returnValue"]
for a in acts:
    n = a["refPath"].split(".")[-1]
    if n.startswith("Landscape_"):
        print("landscape actor:", json.loads(ue.call("Actor", "get_actor_transform", {"actor": a})[0])["returnValue"])
rows = []
for fu in (0.1, 0.3, 0.5, 0.7, 0.9):
    for fv in (0.1, 0.3, 0.5, 0.7, 0.9):
        x, y = (fu - 0.5) * 201600, (fv - 0.5) * 201600
        r = json.loads(ue.call("Scene", "trace_world", {"start": {"x": x, "y": y, "z": 60000}, "end": {"x": x, "y": y, "z": -60000}})[0]).get("returnValue")
        t = None if r is None else (60000 - r) / 100
        c, rr = int(fu * 2016), int(fv * 2016)
        rows.append((t, old[rr, c], new[rr, c]))
        print(f"u={fu} v={fv}  terrain={t if t is None else round(t, 1)}  old map={old[rr, c]:6.1f}  new map={new[rr, c]:6.1f}")
ok = [(t, o, n) for t, o, n in rows if t is not None]
t, o, n = map(np.array, zip(*ok))
for name, ref in (("old", o), ("new", n)):
    A = np.vstack([ref, np.ones_like(ref)]).T
    (a, b), res, *_ = np.linalg.lstsq(A, t, rcond=None)
    print(f"fit terrain = {a:.3f} * {name} + {b:.1f}   (rms error {np.sqrt(np.mean((A @ [a, b] - t) ** 2)):.1f} m)")
