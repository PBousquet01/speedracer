"""Level building helpers for L_OpenWorld: terrain height from the heightmap + parametric pieces made of boxes.

All lengths in cm, angles in degrees, yaw 0 = +X. Pieces are built in a local frame along +X then rotated by yaw.
"""
import json, math, os
import numpy as np
from PIL import Image
import ue
from ue import must

_HM = os.path.join(os.path.dirname(__file__), "..", "..", "art", "heightmaps", "H_Course.png")
_H = np.asarray(Image.open(_HM), dtype=np.float64)
N = _H.shape[0]
CUBE = "/Engine/BasicShapes/Cube"            # 100 cm, pivot at centre
CYL = "/Engine/BasicShapes/Cylinder"         # 100 cm, pivot at centre
SPHERE = "/Engine/BasicShapes/Sphere"        # 100 cm, pivot at centre
# Art materials (built by build_materials.py): every piece takes one of these as its `material` parameter.
_MI = "/Game/Game/Art/Materials/{0}.{0}"
MAT_STRUCT = _MI.format("MI_Course_Stone")      # slabs, bridges, supports
MAT_MARK = _MI.format("MI_Course_Trim")         # landmarks: gate pillars and beams, towers
MAT_RAMP = _MI.format("MI_Course_LaunchRamp")   # jump ramp surfaces: glowing chevrons point where you fly
MAT_BEACON = _MI.format("MI_Course_Beacon")     # glowing tower tops, seen from far away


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


def place(mesh, label, folder, loc, rot=(0, 0, 0), scale=(1, 1, 1), material=MAT_STRUCT, collide=True):
    """Spawn `mesh` (an asset or Blueprint) as a labelled actor in an outliner folder. Basic shapes get `material`;
    collide=False for decoration nobody should ever bump into."""
    a = must(ue.call("Scene", "add_to_scene_from_asset", {"asset_path": mesh, "name": label,
             "xform": {"location": dict(zip("xyz", loc)), "rotation": dict(zip(("pitch", "yaw", "roll"), rot)),
                       "scale": dict(zip("xyz", scale))}}), label, show=0)
    ue.call("Actor", "set_label", {"actor": a, "label": label})
    ue.call("Scene", "set_actor_folder", {"actor": a, "folder_path": folder})
    if material and mesh in (CUBE, CYL, SPHERE):
        comp = must(ue.call("Actor", "get_components", {"actor": a, "component_type": ue.ref("/Script/Engine.StaticMeshComponent")}), "c", show=0)[0]
        values = {"OverrideMaterials": [material]}
        if not collide:
            values["BodyInstance"] = {"CollisionProfileName": "NoCollision"}
        ue.call("Obj", "set_properties", {"instance": comp, "values": json.dumps(values)})
    return a


def box(label, folder, centre, size, pitch=0.0, yaw=0.0, roll=0.0, material=MAT_STRUCT):
    return place(CUBE, label, folder, centre, (pitch, yaw, roll), (size[0] / 100, size[1] / 100, size[2] / 100), material)


def ramp(label, folder, x, y, yaw, length=2000, rise=300, width=1200, thickness=60, segments=6, material=MAT_RAMP):
    """Curved kicker: starts tangent to the ground at (x, y) and bends up to its launch angle over `length`,
    ending `rise` above the ground. Curved (not a flat board) so the runner never meets a sudden angle change,
    which CharacterMovement would turn into a speed-killing bump."""
    def gz_at(d):
        px, py = _rot(d, 0, yaw)
        return ground_z(x + px, y + py)
    start_slope = math.atan2(gz_at(100) - gz_at(0), 100)                 # ground slope where the ramp starts
    end_h = gz_at(length) + rise                                          # height of the lip
    # pick the launch angle so a circular-ish bend from start_slope reaches end_h at `length`
    end_slope = 2 * math.atan2(end_h - gz_at(0), length) - start_slope
    pts = [(0.0, gz_at(0) - 20)]                                          # 20 cm under the terrain: no lip
    for i in range(1, segments + 1):
        a0 = start_slope + (end_slope - start_slope) * (i - 1) / segments
        a1 = start_slope + (end_slope - start_slope) * i / segments
        a = (a0 + a1) / 2
        d0, z0 = pts[-1]
        step = length / segments
        pts.append((d0 + step, z0 + step * math.tan(a)))
        seg = math.hypot(step, step * math.tan(a)) * 1.04                 # 4 % overlap hides seams
        nx, nz = -math.sin(a), math.cos(a)
        cd, cz = d0 + step / 2 - nx * thickness / 2, z0 + step * math.tan(a) / 2 - nz * thickness / 2
        cx, cy = _rot(cd, 0, yaw)
        box(f"{label}_{i}", folder, (x + cx, y + cy, cz), (seg, width, thickness), math.degrees(a), yaw, material=material)
    # support block under the lip (from lip - 3.5 m to lip - 0.5 m). Its flat top is kept 1 m below the ramp surface
    # at the block's REAR edge, the lowest point of the surface above it: on a steep ramp a top level with the lip
    # would stick out through the surface and stop the runner like a wall.
    lip_d, lip_z = pts[-1]
    sx, sy = _rot(lip_d - 200, 0, yaw)
    g = gz_at(lip_d - 200)
    top = np.interp(lip_d - 350, [p[0] for p in pts], [p[1] for p in pts]) - 100
    if top - g > 100:
        box(label + "_Support", folder, (x + sx, y + sy, (g + top) / 2 - 50), (300, width * 0.8, top - g + 100), 0, yaw)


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


def tower(label, folder, x, y, height, diameter=900):
    """Landmark: a tall pillar with a glowing beacon ball on top, so the next big climb is visible from far away."""
    pillar(label, folder, x, y, height, diameter)
    top = ground_z(x, y) + height - 50
    b = diameter * 1.4
    place(SPHERE, label + "_Beacon", folder, (x, y, top + b * 0.35), (0, 0, 0), (b / 100, b / 100, b / 100), MAT_BEACON, collide=False)


def arch(label, folder, x, y, yaw, span=3000, height=2500, thickness=500):
    """Gate landmark: two pillars and a beam, the road passes through along yaw."""
    for side, s in (("L", 1), ("R", -1)):
        ox, oy = _rot(0, s * span / 2, yaw)
        pillar(f"{label}_{side}", folder, x + ox, y + oy, height, thickness)
    z = max(ground_z(x + _rot(0, s * span / 2, yaw)[0], y + _rot(0, s * span / 2, yaw)[1]) for s in (1, -1))
    box(label + "_Beam", folder, (x, y, z + height), (thickness, span + thickness, thickness), 0, yaw, material=MAT_MARK)


def platform(label, folder, x, y, z, size=1200, thickness=100):
    box(label, folder, (x, y, z - thickness / 2), (size, size, thickness))



def _rotator(x_axis, z_axis):
    """UE rotator (pitch, yaw, roll in degrees) whose forward axis is x_axis and up axis is z_axis (unit, orthogonal)."""
    y_axis = np.cross(z_axis, x_axis)
    pitch = math.degrees(math.asin(max(-1.0, min(1.0, x_axis[2]))))
    yaw = math.degrees(math.atan2(x_axis[1], x_axis[0]))
    roll = math.degrees(math.atan2(-y_axis[2], z_axis[2]))
    return pitch, yaw, roll


def corkscrew(label, folder, x, y, z, heading, radius=1000, width=800, shift=1600, segments=72, thickness=60,
              material=MAT_RAMP):
    """Loop that drifts sideways: a band on the inside of a cylinder whose axis is horizontal, following a helix that
    starts tangent to the ground at (x, y, z) heading `heading` and ends one turn later `shift` cm to the LEFT, at the
    same height and heading. A flat loop would block its own entrance; this one doesn't, and a runner on the ground
    between its entry and exit simply passes under it. A runner held to the surface (AC_SurfaceAlignment) follows a
    helix by itself on a cylinder, so entering along `heading` is all it takes.
    Returns the helix points (x, y, z, inward normal) every segment, for ring trails."""
    alpha = math.atan2(shift, 2 * math.pi * radius)          # the helix leaves the loop's forward axis by alpha
    h = math.radians(heading) - alpha
    F = np.array([math.cos(h), math.sin(h), 0.0])           # forward axis of the cylinder's cross-section
    S = np.array([-math.sin(h), math.cos(h), 0.0])          # cylinder axis (to the left)
    U = np.array([0.0, 0.0, 1.0])
    base = np.array([x, y, z])
    step = 2 * math.pi / segments
    seg_len = math.hypot(2 * math.pi * (radius + thickness / 2), shift) / segments * 1.04   # 4 % overlap hides seams
    points = []
    for i in range(segments + 1):
        t = i * step
        p = base + radius * math.sin(t) * F + radius * (1 - math.cos(t)) * U + shift * t / (2 * math.pi) * S
        n = -math.sin(t) * F + math.cos(t) * U                                     # into the loop (floor up at t = 0)
        points.append((*p, n))
        if i == segments:
            break
        tm = t + step / 2                                                          # segment centre
        pm = base + radius * math.sin(tm) * F + radius * (1 - math.cos(tm)) * U + shift * tm / (2 * math.pi) * S
        tangent = radius * math.cos(tm) * F + radius * math.sin(tm) * U + shift / (2 * math.pi) * S
        tangent /= np.linalg.norm(tangent)
        nm = -math.sin(tm) * F + math.cos(tm) * U
        centre = pm - nm * thickness / 2                                           # top face on the helix
        box(f"{label}_{i:02d}", folder, tuple(centre), (seg_len, width, thickness), *_rotator(tangent, nm), material=material)
    return points
