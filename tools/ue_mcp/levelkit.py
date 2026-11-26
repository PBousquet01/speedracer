"""Level building helpers for L_OpenWorld: terrain height from the heightmap + parametric pieces made of boxes.

All lengths in cm, angles in degrees, yaw 0 = +X. Pieces are built in a local frame along +X then rotated by yaw.
"""
import json, math, os
import numpy as np
from PIL import Image
import ue
from ue import must

_HM = os.path.join(os.path.dirname(__file__), "..", "..", "art", "heightmaps", "H_Highlands.png")
_H = np.asarray(Image.open(_HM), dtype=np.float64)
N = _H.shape[0]
CUBE = "/Engine/BasicShapes/Cube"            # 100 cm, pivot at centre
CYL = "/Engine/BasicShapes/Cylinder"         # 100 cm, pivot at centre
MAT_STRUCT = "/Game/LevelPrototyping/Materials/MI_PrototypeGrid_Gray.MI_PrototypeGrid_Gray"
MAT_MARK = "/Game/LevelPrototyping/Materials/MI_PrototypeGrid_TopDark.MI_PrototypeGrid_TopDark"


def ground_z(x, y):
    """Terrain height (cm) at world x, y (bilinear on the heightmap; landscape centred, scale 100)."""
    c, r = x / 100 + (N - 1) / 2, y / 100 + (N - 1) / 2
    c0, r0 = int(np.clip(math.floor(c), 0, N - 2)), int(np.clip(math.floor(r), 0, N - 2))
    fc, fr = c - c0, r - r0
    v = (_H[r0, c0] * (1 - fc) * (1 - fr) + _H[r0, c0 + 1] * fc * (1 - fr)
         + _H[r0 + 1, c0] * (1 - fc) * fr + _H[r0 + 1, c0 + 1] * fc * fr)
    return (v - 32768) * 100 / 128


def _rot(lx, ly, yaw):
    a = math.radians(yaw)
    return lx * math.cos(a) - ly * math.sin(a), lx * math.sin(a) + ly * math.cos(a)


def place(mesh, label, folder, loc, rot=(0, 0, 0), scale=(1, 1, 1), material=MAT_STRUCT):
    a = must(ue.call("Scene", "add_to_scene_from_asset", {"asset_path": mesh, "name": label,
             "xform": {"location": dict(zip("xyz", loc)), "rotation": dict(zip(("pitch", "yaw", "roll"), rot)),
                       "scale": dict(zip("xyz", scale))}}), label, show=0)
    ue.call("Actor", "set_label", {"actor": a, "label": label})
    ue.call("Scene", "set_actor_folder", {"actor": a, "folder_path": folder})
    if material and mesh in (CUBE, CYL):
        comp = must(ue.call("Actor", "get_components", {"actor": a, "component_type": ue.ref("/Script/Engine.StaticMeshComponent")}), "c", show=0)[0]
        ue.call("Obj", "set_properties", {"instance": comp, "values": json.dumps({"OverrideMaterials": [material]})})
    return a


def box(label, folder, centre, size, pitch=0.0, yaw=0.0, roll=0.0, material=MAT_STRUCT):
    return place(CUBE, label, folder, centre, (pitch, yaw, roll), (size[0] / 100, size[1] / 100, size[2] / 100), material)


def ramp(label, folder, x, y, yaw, length=2000, rise=300, width=1200, thickness=60):
    """Kicker ramp starting on the ground at (x, y), rising `rise` over `length` along yaw. Follows the ground slope."""
    ex, ey = x + _rot(length, 0, yaw)[0], y + _rot(length, 0, yaw)[1]
    z0, z1 = ground_z(x, y) - 20, ground_z(ex, ey) + rise   # start 20 cm under the terrain: no lip to catch on
    pitch = math.degrees(math.atan2(z1 - z0, length))
    # top surface from (x,y,z0) to (ex,ey,z1); push the box centre down by half its thickness
    nx, nz = -math.sin(math.radians(pitch)), math.cos(math.radians(pitch))
    cx, cy, cz = (x + ex) / 2, (y + ey) / 2, (z0 + z1) / 2
    hx, hy = _rot(nx * thickness / 2, 0, yaw)
    seg = math.hypot(length, z1 - z0)
    box(label, folder, (cx - hx, cy - hy, cz - nz * thickness / 2), (seg, width, thickness), pitch, yaw)
    # support block under the high end so it doesn't float
    sx, sy = x + _rot(length - 150, 0, yaw)[0], y + _rot(length - 150, 0, yaw)[1]
    gz = ground_z(sx, sy)
    if z1 - gz > 100:
        box(label + "_Support", folder, (sx, sy, (gz + z1) / 2 - 50), (300, width, z1 - gz), 0, yaw)


def quarter_pipe(label, folder, x, y, yaw, radius=800, width=2000, segments=16, thickness=40, z=None):
    """Concave 90 deg curve starting flat at (x, y) and rising to vertical along yaw."""
    z = ground_z(x, y) if z is None else z
    seg = 2 * math.pi * (radius + thickness / 2) / (4 * segments) * 1.15
    for i in range(1, segments + 1):
        a = (math.pi / 2) * (i - 0.5) / segments
        lx = (radius + thickness / 2) * math.sin(a)
        lz = radius - (radius + thickness / 2) * math.cos(a)
        dx, dy = _rot(lx, 0, yaw)
        box(f"{label}_{i:02d}", folder, (x + dx, y + dy, z + lz), (seg, width, thickness), math.degrees(a), yaw)


def half_pipe(label, folder, x, y, yaw, flat=2000, radius=800, width=3000):
    """Two quarter-pipes facing each other across a flat floor of `flat` cm, axis of travel = yaw + 90."""
    z = ground_z(x, y)
    box(label + "_Floor", folder, (x, y, z - 20), (flat + 200, width, 40), 0, yaw)
    for side, s in (("A", 1), ("B", -1)):
        ox, oy = _rot(s * flat / 2, 0, yaw)
        quarter_pipe(f"{label}_{side}", folder, x + ox, y + oy, yaw if s > 0 else yaw + 180, radius, width, z=z)


def pillar(label, folder, x, y, height, diameter=600, material=MAT_MARK):
    z = ground_z(x, y)
    return place(CYL, label, folder, (x, y, z + height / 2 - 50), (0, 0, 0), (diameter / 100, diameter / 100, height / 100), material)


def arch(label, folder, x, y, yaw, span=3000, height=2500, thickness=500):
    """Gate landmark: two pillars and a beam, the road passes through along yaw."""
    for side, s in (("L", 1), ("R", -1)):
        ox, oy = _rot(0, s * span / 2, yaw)
        pillar(f"{label}_{side}", folder, x + ox, y + oy, height, thickness)
    z = max(ground_z(x + _rot(0, s * span / 2, yaw)[0], y + _rot(0, s * span / 2, yaw)[1]) for s in (1, -1))
    box(label + "_Beam", folder, (x, y, z + height), (thickness, span + thickness, thickness), 0, yaw, material=MAT_MARK)


def platform(label, folder, x, y, z, size=1200, thickness=100):
    box(label, folder, (x, y, z - thickness / 2), (size, size, thickness))
