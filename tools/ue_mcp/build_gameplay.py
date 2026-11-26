"""Task 11: boost pads, springs and ring trails in L_OpenWorld (outliner folder Gameplay/<Zone>).

Not idempotent: delete the outliner folder `Gameplay` before running it again.
"""
import json, math, ue
import levelkit as L
from ue import must

W = 201600.0
def world(u, v): return (u - 0.5) * W, (v - 0.5) * W
SPRING, BOOST, RING = "/Game/Game/World/BP_Spring", "/Game/Game/World/BP_BoostPad", "/Game/Game/World/BP_Ring"
count = {"rings": 0, "boost": 0, "springs": 0}


def yaw_to(ax, ay, bx, by): return math.degrees(math.atan2(by - ay, bx - ax))


def boost(name, folder, x, y, yaw, speed=3500):
    a = L.place(BOOST, name, folder, (x, y, L.ground_z(x, y) + 5), (0, yaw, 0), material=None)
    if speed != 3500:
        ue.call("Obj", "set_properties", {"instance": a, "values": json.dumps({"BoostSpeed": speed})})
    count["boost"] += 1


def spring(name, folder, x, y, tilt_towards=None, tilt=0.0, speed=2500):
    yaw = 0.0
    if tilt_towards:
        yaw = yaw_to(x, y, *tilt_towards)
    # pitch tilts the spring's up axis forward (towards the target) by `tilt` degrees
    a = L.place(SPRING, name, folder, (x, y, L.ground_z(x, y) + 5), (-tilt, yaw, 0), material=None)
    ue.call("Obj", "set_properties", {"instance": a, "values": json.dumps({"LaunchSpeed": speed})})
    count["springs"] += 1


def ring_line(prefix, folder, a, b, spacing=2000, height=120):
    n = max(1, int(math.hypot(b[0] - a[0], b[1] - a[1]) // spacing))
    for i in range(n + 1):
        x, y = a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n
        L.place(RING, f"{prefix}_{i:03d}", folder, (x, y, L.ground_z(x, y) + height), material=None)
        count["rings"] += 1


def ring_arc(prefix, folder, x, y, yaw, length=2400, peak=500, n=6, base=None):
    """Arc of rings following a jump: starts at (x, y) and goes `length` along yaw."""
    base = L.ground_z(x, y) if base is None else base
    for i in range(n):
        t = (i + 0.5) / n
        px, py = x + length * t * math.cos(math.radians(yaw)), y + length * t * math.sin(math.radians(yaw))
        L.place(RING, f"{prefix}_{i}", folder, (px, py, base + 150 + peak * 4 * t * (1 - t)), material=None)
        count["rings"] += 1


# ---------------- Valley: boost at the start, rings down the road, ring arcs over each kicker
ax, ay = world(0.24, 0.24); bx, by = world(0.72, 0.62)
road = yaw_to(ax, ay, bx, by)
def on_road(t): return ax + (bx - ax) * t, ay + (by - ay) * t
boost("Valley_Boost_Start", "Gameplay/Valley", *on_road(0.05), road)
ring_line("Valley_Ring", "Gameplay/Valley", on_road(0.08), on_road(0.97), spacing=2500)
for i, t in enumerate((0.30, 0.55, 0.80), 1):
    kx, ky = on_road(t)
    ex, ey = kx + 2000 * math.cos(math.radians(road)), ky + 2000 * math.sin(math.radians(road))
    ring_arc(f"Valley_AirRing_{i}", "Gameplay/Valley", ex, ey, road, length=2400, peak=400, base=L.ground_z(ex, ey) + 350)

# ---------------- Valley bottom -> speed plain -> canyon south entrance
vb = on_road(1.0)
plain_in = (20000, 56000)
boost("Plain_Boost_In", "Gameplay/SpeedPlain", *vb, yaw_to(*vb, *plain_in))
ring_line("Route_ValleyToPlain", "Gameplay/Routes", vb, plain_in, spacing=2500)
ring_arc("Plain_JumpRing", "Gameplay/SpeedPlain", 35000, 74000, 0, length=2000, peak=600, n=5, base=500)
cs = world(0.90, 0.90)
boost("Plain_Boost_ToCanyon", "Gameplay/SpeedPlain", 45000, 80000, yaw_to(45000, 80000, *cs))
ring_line("Route_PlainToCanyon", "Gameplay/Routes", (47000, 80500), cs, spacing=2500)

# ---------------- Canyon: boost pads on the floor heading north, rings along the bottom
cn = world(0.90, 0.36)
for i, v in enumerate((0.85, 0.65, 0.45), 1):
    boost(f"Canyon_Boost_{i}", "Gameplay/Canyon", *world(0.90, v), -90, speed=4000)
ring_line("Canyon_Ring", "Gameplay/Canyon", world(0.90, 0.88), world(0.90, 0.38), spacing=2500)

# ---------------- Canyon north -> mountain: rings, then springs up the floating steps
mx, my = world(0.78, 0.18)
first_step = (mx + 15000 * math.cos(math.radians(210)), my + 15000 * math.sin(math.radians(210)))
ring_line("Route_CanyonToMountain", "Gameplay/Routes", (cn[0], cn[1] - 3000), first_step, spacing=2500)
steps = [(mx + r * math.cos(math.radians(a)), my + r * math.sin(math.radians(a))) for a, r in ((210, 15000), (240, 11000), (270, 7000))]
prev = None
for i, (sx, sy) in enumerate(steps, 1):
    # spring 10 m before the step (on the way in), tilted 8 deg towards it (lands near the middle of the 15 m step)
    from_x, from_y = (prev if prev else (sx - 1000, sy + 1000))
    d = math.hypot(sx - from_x, sy - from_y)
    px, py = sx - (sx - from_x) / d * 1000, sy - (sy - from_y) / d * 1000
    spring(f"Mountain_Spring_{i}", "Gameplay/Mountain", px, py, tilt_towards=(sx, sy), tilt=8, speed=3000)
    L.place(RING, f"Mountain_StepRing_{i}", "Gameplay/Mountain", (sx, sy, L.ground_z(sx, sy) + 1200 + 150), material=None)
    count["rings"] += 1
    prev = (sx, sy)

# ---------------- Start plateau: a ring circle around the spawn so the counter moves at once
spx, spy = world(0.18, 0.18)
for i in range(8):
    a = math.radians(i * 45)
    x, y = spx + 1500 * math.cos(a), spy + 1500 * math.sin(a)
    L.place(RING, f"Start_Ring_{i}", "Gameplay/StartPlateau", (x, y, L.ground_z(x, y) + 120), material=None)
    count["rings"] += 1

must(ue.call("Asset", "save_assets", {"asset_paths": []}), "save")
print(count)

