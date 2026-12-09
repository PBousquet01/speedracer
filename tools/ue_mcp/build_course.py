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
PAD_SCALE = (1.5, 14.0, 1.0)       # boost pads span ~21 m of the 36 m lane: at 60 m/s you can't aim at a 1.5 m pad
count = {"rings": 0, "boost": 0, "landmarks": 0}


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


# The three big crests are the landmark climbs (course.py). No kicker on them: at 60-75 m/s a kicker throws the
# runner over the whole downslope (lost speed on landing); riding over the crest and down the far side is what pays.
BIG_CRESTS = [c * LENGTH for c, w, h in ((0.20, 80, 26), (0.44, 90, 32), (0.76, 100, 30))]

# ---------------- start: boost pad into the drop-in, start gate
x, y, z, hd = at(8)
L.place(BOOST, "Course_Start_Boost", "Course/Start", (x, y, L.ground_z(x, y) + 5), (0, hd, 0), PAD_SCALE, material=None)
count["boost"] += 1
x, y, z, hd = at(22)
L.arch("Course_StartGate", "Course/Start", x, y, hd, span=4400, height=1800, thickness=500)
count["landmarks"] += 1
# set piece: the start boost sends you into a ramp right at the edge of the summit pad (the pad is flat up to 40 m,
# then the drop-in falls at 35 deg): you fly off the cliff and land on the steep descent, keeping your speed.
x, y, z, hd = at(26)
L.ramp("Course_CliffRamp", "Course/Start", x, y, hd, length=1200, rise=150, width=2400, segments=4)
for k in range(8):
    t = (k + 0.5) / 8
    rx, ry, rz, rhd = at(40 + 90 * t)
    lip = L.ground_z(*at(38)[:2]) + 150
    ring(f"Course_CliffRing_{k}", "Course/Rings", rx, ry, lip + 100 - 0.5 * 1715 * (90 * t * 100 / 3500) ** 2 / 100 * 100 / 100)

# ---------------- racing line: a ring every 25 m
s = 45.0
while s < LENGTH - 40:
    x, y, z, hd = at(s)
    ring(f"Course_Ring_{int(s):04d}", "Course/Rings", x, y, L.ground_z(x, y) + 120)
    s += 25

# ---------------- big crests: a landmark tower beside each one, so you can see the next climb coming
for n, sc in enumerate(BIG_CRESTS, 1):
    px, py, pz, phd = at(sc)
    tx, ty = side(px, py, phd, 48)
    L.pillar(f"Course_Tower_{n}", "Course/Landmarks", tx, ty, 3500, 900)
    count["landmarks"] += 1

# ---------------- downhill ramps: placed at the START of a long descent, so the jump follows the slope and lands
# further down the same slope (no speed lost). Spots = the descents of 65 m or more steeper than 5 deg
# (start drop-in and the far side of each big climb). Short and gentle: at 60-75 m/s a 1.2 m kick is plenty.
RAMP_SPOTS = (672, 1470, 2530)      # (the drop-in has its own set piece: the cliff ramp at the start)
for n, s0 in enumerate(RAMP_SPOTS, 1):
    x, y, z, hd = at(s0)
    L.ramp(f"Course_Ramp_{n}", "Course/Ramps", x, y, hd, length=1200, rise=120, width=2400, segments=4)
    count["ramps"] = count.get("ramps", 0) + 1
    for k in range(6):
        t = (k + 0.5) / 6
        rx, ry, rz, rhd = at(s0 + 12 + 40 * t)
        ring(f"Course_RampRing_{n}_{k}", "Course/Rings", rx, ry, L.ground_z(rx, ry) + 150 + 300 * 4 * t * (1 - t))

# ---------------- the big jump: launch ramp at the bottom of the drop-in, aimed along the course so the landing is
# the course's own descent (planned with plan_big_jump.py, measured in Play: take-off ~5400 cm/s, ~100 m flight,
# 88 % of the speed kept on landing). The faster you arrive, the further you fly. No tabletop: the course curves,
# so a runner on the course met the table's side as a 6 m wall.
BIG_JUMP = dict(s0=262, length=2500, rise=600, aim_s=445, launch_deg=25, speed=5400)
bx, by, bhd = at(BIG_JUMP["s0"])[0], at(BIG_JUMP["s0"])[1], 0.0
ax, ay = at(BIG_JUMP["aim_s"])[:2]
bhd = math.degrees(math.atan2(ay - by, ax - bx))
L.ramp("Course_BigJump_Launch", "Course/BigJump", bx, by, bhd, length=BIG_JUMP["length"], rise=BIG_JUMP["rise"], width=2400, segments=8)
h = math.radians(bhd)
lip_x, lip_y = bx + math.cos(h) * BIG_JUMP["length"], by + math.sin(h) * BIG_JUMP["length"]


def along_flight(d_m):
    return lip_x + math.cos(h) * d_m * 100, lip_y + math.sin(h) * d_m * 100


# ring arc along the trajectory at the expected take-off speed
G, v = 1715.0, BIG_JUMP["speed"]
vx, vz = v * math.cos(math.radians(BIG_JUMP["launch_deg"])), v * math.sin(math.radians(BIG_JUMP["launch_deg"]))
lip_z = L.ground_z(lip_x, lip_y) + BIG_JUMP["rise"]
for k in range(10):
    t = 0.3 + k * 0.3
    rx, ry = along_flight(vx * t / 100)
    ring(f"Course_BigJumpRing_{k}", "Course/Rings", rx, ry, lip_z + vz * t - 0.5 * G * t * t + 100)
count["landmarks"] += 1

# ---------------- crest jumps: same recipe as the big jump, over the medium crests (planned with plan_crest_jumps.py).
# Ramp at the bottom of the valley before the crest, aimed at the crest's far side; arrive fast and you fly over the
# top onto the way down, arrive slow and you meet the crest's rising side (that's the skill element).
CREST_JUMPS = [dict(s0=842, aim_s=957, length=2000, rise=300, speed=5600, launch_deg=19),
               dict(s0=2762, aim_s=2877, length=2000, rise=300, speed=5900, launch_deg=18)]
for n, j in enumerate(CREST_JUMPS, 1):
    jx, jy = at(j["s0"])[:2]
    tx, ty = at(j["aim_s"])[:2]
    jhd = math.degrees(math.atan2(ty - jy, tx - jx))
    L.ramp(f"Course_CrestJump_{n}", "Course/CrestJumps", jx, jy, jhd, length=j["length"], rise=j["rise"], width=2400, segments=6)
    jh = math.radians(jhd)
    lx, ly = jx + math.cos(jh) * j["length"], jy + math.sin(jh) * j["length"]
    lz = L.ground_z(lx, ly) + j["rise"]
    jvx, jvz = j["speed"] * math.cos(math.radians(j["launch_deg"])), j["speed"] * math.sin(math.radians(j["launch_deg"]))
    for k in range(8):
        t = 0.25 + k * 0.25
        rx, ry = lx + math.cos(jh) * jvx * t, ly + math.sin(jh) * jvx * t
        ring(f"Course_CrestJumpRing_{n}_{k}", "Course/Rings", rx, ry, lz + jvz * t - 0.5 * 1715.0 * t * t + 100)

# ---------------- jump boosters: a boost pad 15 m before each jump ramp, aimed like the ramp, so everyone arrives
# with at least JUMP_BOOST_SPEED (a boost pad never slows a faster player down).
JUMP_BOOST_SPEED = 6000.0
for name, s_ramp, aim in [("BigJump", BIG_JUMP["s0"], BIG_JUMP["aim_s"])] + \
        [(f"CrestJump{n}", j["s0"], j["aim_s"]) for n, j in enumerate(CREST_JUMPS, 1)]:
    px, py = at(s_ramp - 15)[:2]
    tx, ty = at(aim)[:2]
    pyaw = math.degrees(math.atan2(ty - py, tx - px))
    pad = L.place(BOOST, f"Course_{name}_Boost", "Course/Boosts", (px, py, L.ground_z(px, py) + 5), (0, pyaw, 0), PAD_SCALE, material=None)
    ue.call("Obj", "set_properties", {"instance": pad, "values": json.dumps({"BoostSpeed": JUMP_BOOST_SPEED})})
    count["boost"] += 1

# ---------------- relaunch after the biggest climb (the slowest spot when running, see simulate_course.py)
x, y, z, hd = at(0.79 * LENGTH)
L.place(BOOST, "Course_Relaunch_Boost", "Course/Boosts", (x, y, L.ground_z(x, y) + 5), (0, hd, 0), PAD_SCALE, material=None)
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


