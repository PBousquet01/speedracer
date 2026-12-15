"""Art pass: scenery of L_OpenWorld: pines, round trees and rocks (generated meshes, see build_meshes.py).

Rules (so scenery never gets in the way of the gameplay):
  - nothing closer than CLEAR_LINE_M to the racing line (the course floor is 18 m wide each side),
  - nothing closer than CLEAR_FLIGHT_M to a jump's flight (lip -> landing) or a high route (spring 1 -> bridge end),
  - trees only on gentle ground (< TREE_MAX_SLOPE_DEG), rocks on any slope (more on steep ground),
  - forests in patches (low-frequency noise), denser near the course (where the player sees them).
Deterministic (seed): the same layout every run. Idempotent: deletes its previous actors (labels Art_Tree_ /
Art_Rock_) before placing. Spawns in batches inside the editor (ProgrammaticToolset) to be fast.
"""
import json, math, os
import numpy as np
import ue
import levelkit as L
from ue import must

ROOT = os.path.join(os.path.dirname(__file__), "..", "..")
HM = os.path.join(ROOT, "art", "heightmaps")
SEED = 7
GRID_M, JITTER_M = 20.0, 8.0                  # one candidate spot every 20 m, moved up to 8 m
CLEAR_LINE_M, CLEAR_FLIGHT_M, EDGE_M = 32.0, 28.0, 80.0
MAX_DIST_M = 380.0                            # beyond this, nobody looks: no scenery
TREE_MAX_SLOPE_DEG = 22.0
TREE_SCALE = (1.1, 2.2)                       # pine 11-22 m, round tree 9-18 m: big enough to read at speed
PATCH_THRESHOLD = -0.1                        # forest patch noise above this = trees (lower = more forest)
PINE_ABOVE_CM = 7000                          # pines high up, round trees in the valleys (mixed in between)
MESH = "/Game/Game/Art/Meshes/{0}.{0}"
BATCH = 80


def seg_dist(px, py, a, b):
    """Distance (cm) from points (px, py) to the segment a-b."""
    d = np.subtract(b, a)
    t = np.clip(((px - a[0]) * d[0] + (py - a[1]) * d[1]) / max(d @ d, 1e-6), 0, 1)
    return np.hypot(px - a[0] - t * d[0], py - a[1] - t * d[1])


def blocked_segments():
    """Flight corridors: every jump (lip -> landing on the course) and every high route (spring 1 -> bridge end)."""
    pts = json.load(open(os.path.join(HM, "course.json")))["points"]
    def at(s):
        p = pts[min(int(s // 10), len(pts) - 1)]
        return (p["x"], p["y"])
    segs = [((j["lip"][0], j["lip"][1]), at(j["land_s"])) for j in json.load(open(os.path.join(HM, "jumps.json")))["jumps"]]
    for r in json.load(open(os.path.join(HM, "high_routes.json")))["routes"]:
        h = math.radians(r["yaw_deg"])
        ox, oy, _ = r["origin"]
        d1 = r["bridge"]["d1"] + 6000                                 # + the drop onto the descent
        segs.append(((ox, oy), (ox + math.cos(h) * d1, oy + math.sin(h) * d1)))
    return pts, segs


def slope_deg(x, y):
    dzx = L.ground_z(x + 200, y) - L.ground_z(x - 200, y)
    dzy = L.ground_z(x, y + 200) - L.ground_z(x, y - 200)
    return math.degrees(math.atan(math.hypot(dzx, dzy) / 400))


def plan():
    rng = np.random.default_rng(SEED)
    half = (L.N - 1) / 2 * 100 - EDGE_M * 100
    g = np.arange(-half, half, GRID_M * 100)
    X, Y = np.meshgrid(g, g)
    X = X + rng.uniform(-1, 1, X.shape) * JITTER_M * 100
    Y = Y + rng.uniform(-1, 1, Y.shape) * JITTER_M * 100
    pts, segs = blocked_segments()
    line = np.full(X.shape, 1e12)
    for a, b in zip(pts[:-1], pts[1:]):
        line = np.minimum(line, seg_dist(X, Y, (a["x"], a["y"]), (b["x"], b["y"])))
    flight = np.full(X.shape, 1e12)
    for a, b in segs:
        flight = np.minimum(flight, seg_dist(X, Y, a, b))
    # forest patches: smooth random field (sum of a few big sine waves, deterministic)
    patch = sum(np.sin(X / (rng.uniform(9000, 20000)) + rng.uniform(0, 6.3)) * np.cos(Y / (rng.uniform(9000, 20000)) + rng.uniform(0, 6.3))
                for _ in range(4))
    out = []
    for x, y, dl, df, pf in zip(X.ravel(), Y.ravel(), line.ravel(), flight.ravel(), patch.ravel()):
        if dl < CLEAR_LINE_M * 100 or df < CLEAR_FLIGHT_M * 100 or dl > MAX_DIST_M * 100:
            continue
        near = 1 - dl / (MAX_DIST_M * 100)                            # 1 at the course, 0 far away
        sl, z = slope_deg(x, y), L.ground_z(x, y)
        r = rng.random()
        if sl < TREE_MAX_SLOPE_DEG and pf > PATCH_THRESHOLD and r < 0.35 + 0.4 * near:
            pine = z > PINE_ABOVE_CM or rng.random() < 0.3
            s = rng.uniform(*TREE_SCALE)
            out.append(("Tree", "SM_Pine" if pine else "SM_RoundTree", x, y, z - 30, 0, rng.uniform(0, 360), 0, s, s, s * rng.uniform(0.9, 1.2)))
        elif r < 0.05 + 0.012 * sl:
            s = rng.uniform(0.6, 2.8)
            out.append(("Rock", f"SM_Rock_{'ABC'[rng.integers(3)]}", x, y, z - 40 * s, rng.uniform(-8, 8), rng.uniform(0, 360),
                        rng.uniform(-8, 8), s, s * rng.uniform(0.8, 1.2), s * rng.uniform(0.7, 1.1)))
    return out


SPAWN_SCRIPT = """
import json
SCENE = "editor_toolset.toolsets.scene.SceneTools."
def spawn(mesh, label, folder, loc, rot, scale):
    a = execute_tool(SCENE + "add_to_scene_from_asset", json.dumps({"asset_path": mesh, "name": label,
        "xform": {"location": loc, "rotation": rot, "scale": scale}}))["returnValue"]
    execute_tool("editor_toolset.toolsets.actor.ActorTools.set_label", json.dumps({"actor": a, "label": label}))
    execute_tool(SCENE + "set_actor_folder", json.dumps({"actor": a, "folder_path": folder}))
def run():
    for p in json.loads(ITEMS):
        spawn(*p)
    return {"spawned": len(json.loads(ITEMS))}
"""


def clear_previous():
    gone = 0
    for folder in ("Art/Scenery/Trees", "Art/Scenery/Rocks"):
        res = ue.call("Scene", "get_actors_in_folder", {"folder_path": folder})
        if res[1]:
            continue
        for a in json.loads(res[0]).get("returnValue", []):
            ue.call("Scene", "remove_from_scene", {"actor": a})
            gone += 1
    return gone


def spawn(items):
    rows = []
    for n, (kind, mesh, x, y, z, pitch, yaw, roll, sx, sy, sz) in enumerate(items):
        rows.append([MESH.format(mesh), f"Art_{kind}_{n:04d}", f"Art/Scenery/{kind}s",
                     {"x": x, "y": y, "z": z}, {"pitch": pitch, "yaw": yaw, "roll": roll}, {"x": sx, "y": sy, "z": sz}])
    for i in range(0, len(rows), BATCH):
        script = f"ITEMS = {json.dumps(json.dumps(rows[i:i + BATCH]))}\n" + SPAWN_SCRIPT
        must(ue.call("Prog", "execute_tool_script", {"script": script}), f"batch {i // BATCH}", show=0)
        print(f"  {min(i + BATCH, len(rows))} / {len(rows)}", flush=True)


if __name__ == "__main__":
    items = plan()
    print("planned:", sum(i[0] == "Tree" for i in items), "trees,", sum(i[0] == "Rock" for i in items), "rocks")
    print("removed previous:", clear_previous())
    spawn(items)
    must(ue.call("Asset", "save_assets", {"asset_paths": []}), "save", show=0)
