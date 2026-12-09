"""Task 14: dress the flow course of L_OpenWorld (outliner folder Course/<Part>).

Everything is placed from the course data (art/heightmaps/course.json, made by tools/terrain/make_course_heightmap.py),
so changing the course and re-running both scripts keeps objects on the racing line.
Not idempotent: run clear_old_dressing.py first (it removes everything labelled Course_*).
"""
import json, math, os, sys
import ue
import levelkit as L
from ue import must

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "terrain"))
import course as C

DATA = json.load(open(os.path.join(os.path.dirname(__file__), "..", "..", "art", "heightmaps", "course.json")))
PTS, LENGTH = DATA["points"], DATA["length_m"]
RING, BOOST = "/Game/Game/World/BP_Ring", "/Game/Game/World/BP_BoostPad"
count = {"rings": 0, "boost": 0, "kickers": 0, "landmarks": 0}


def at(s_m):
    """Course point (x, y, floor z in cm, heading in deg) at distance s along the course (linear interpolation)."""
    i = min(int(s_m // 10), len(PTS) - 2)
    a, b = PTS[i], PTS[i + 1]
    t = (s_m - a["s_m"]) / max(b["s_m"] - a["s_m"], 1e-6)
    dh = (b["heading_deg"] - a["heading_deg"] + 180) % 360 - 180
    return (a["x"] + (b["x"] - a["x"]) * t, a["y"] + (b["y"] - a["y"]) * t,
            a["z"] + (b["z"] - a["z"]) * t, a["heading_deg"] + dh * t)


def side(x, y, heading, metres):
    """Point `metres` to the left (+) or right (-) of the course."""
    h = math.radians(heading)
    return x - math.sin(h) * metres * 100, y + math.cos(h) * metres * 100


def ring(label, folder, x, y, z):
    L.place(RING, label, folder, (x, y, z), material=None)
    count["rings"] += 1


# The three big crests are the landmark climbs (course.py): a kicker on top of each, landing on the way down.
BIG_CRESTS = [c * LENGTH for c, w, h in ((0.20, 80, 26), (0.44, 90, 32), (0.76, 100, 30))]
KICK_LEN, KICK_RISE = 2000, 250
kicker_zones = [(s - 30, s + 45) for s in BIG_CRESTS]

# ---------------- start: boost pad into the drop-in, start gate
x, y, z, hd = at(8)
L.place(BOOST, "Course_Start_Boost", "Course/Start", (x, y, L.ground_z(x, y) + 5), (0, hd, 0), material=None)
count["boost"] += 1
x, y, z, hd = at(30)
L.arch("Course_StartGate", "Course/Start", x, y, hd, span=4400, height=1800, thickness=500)
count["landmarks"] += 1

# ---------------- racing line: a ring every 25 m, except where the kicker arcs take over
s = 45.0
while s < LENGTH - 40:
    if not any(a <= s <= b for a, b in kicker_zones):
        x, y, z, hd = at(s)
        ring(f"Course_Ring_{int(s):04d}", "Course/Rings", x, y, L.ground_z(x, y) + 120)
    s += 25

# ---------------- big crests: kicker on top, ring arc over the landing, landmark tower beside
for n, sc in enumerate(BIG_CRESTS, 1):
    sx, sy, sz, shd = at(sc - 25)
    L.ramp(f"Course_Kicker_{n}", "Course/Kickers", sx, sy, shd, length=KICK_LEN, rise=KICK_RISE, width=2400)
    count["kickers"] += 1
    for k in range(7):
        t = (k + 0.5) / 7
        rx, ry, rz, rhd = at(sc - 5 + 40 * t)
        lip = L.ground_z(*at(sc - 5)[:2]) + KICK_RISE
        ring(f"Course_AirRing_{n}_{k}", "Course/Rings", rx, ry, lip + 150 + 600 * 4 * t * (1 - t) - 900 * t * t)
    px, py, pz, phd = at(sc)
    tx, ty = side(px, py, phd, 48)
    L.pillar(f"Course_Tower_{n}", "Course/Landmarks", tx, ty, 3500, 900)
    count["landmarks"] += 1

# ---------------- relaunch after the biggest climb (the slowest spot when running, see simulate_course.py)
x, y, z, hd = at(0.79 * LENGTH)
L.place(BOOST, "Course_Relaunch_Boost", "Course/Boosts", (x, y, L.ground_z(x, y) + 5), (0, hd, 0), material=None)
count["boost"] += 1

# ---------------- finish: gate and a ring circle in the bowl
x, y, z, hd = at(LENGTH - 60)
L.arch("Course_FinishGate", "Course/Finish", x, y, hd, span=4400, height=1800, thickness=500)
count["landmarks"] += 1
fx, fy, fz, fhd = at(LENGTH - 5)
for k in range(10):
    a = math.radians(k * 36)
    x, y = fx + 1800 * math.cos(a), fy + 1800 * math.sin(a)
    ring(f"Course_FinishRing_{k}", "Course/Finish", x, y, L.ground_z(x, y) + 120)

# ---------------- player start on the summit pad, facing down the course
ps = must(ue.call("Scene", "find_actors", {"name": "", "tag": "", "collision_channels": [],
          "actor_type": ue.ref("/Script/Engine.PlayerStart")}), "player start", show=0)[0]
x, y, z, hd = at(2)
must(ue.call("Actor", "set_actor_transform", {"actor": ps, "xform": {"location": {"x": x, "y": y, "z": L.ground_z(x, y) + 120},
     "rotation": {"pitch": 0, "yaw": hd, "roll": 0}}}), "player start")

must(ue.call("Asset", "save_assets", {"asset_paths": []}), "save")
print(count)
