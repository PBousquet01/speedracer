"""Task 14: dress the flow course of L_OpenWorld (outliner folder Course/<Part>).

Everything is placed from the course data (art/heightmaps/course.json, made by tools/terrain/make_course_heightmap.py),
so changing the course and re-running both scripts keeps objects on the racing line.
Not idempotent: run clear_old_dressing.py first (it removes everything labelled Course_*).
"""
import json, math, os, sys
import ue
import levelkit as L
import plan_crest_jumps as PLAN          # flight model shared with the planner (ring arcs follow the planned flight)
from ue import must

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "terrain"))
import course as C

DATA = json.load(open(os.path.join(os.path.dirname(__file__), "..", "..", "art", "heightmaps", "course.json")))
PTS, LENGTH = DATA["points"], DATA["length_m"]
RING, BOOST = "/Game/Game/World/BP_Ring", "/Game/Game/World/BP_BoostPad"
PAD_SCALE = (1.0, 1.0, 1.0)        # boost pads stay small: aiming at them is part of the skill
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


# The three big crests are the landmark climbs (the tallest hills of course.HILLS): each gets a tower.
BIG_CRESTS = [c * LENGTH for c, w, h in C.HILLS if h >= 26]

def place_pad(label, folder, x, y, yaw_deg):
    """Boost pad lying ON the slope: pitched like the ground along its axis, resting on the higher of its two sides
    (2 cm above), so it never sticks out of the ground or floats in front of the runner."""
    h = math.radians(yaw_deg)
    fx, fy = math.cos(h) * 100, math.sin(h) * 100                     # 1 m forward / back (pad is 2 m long)
    pitch = math.degrees(math.atan2(L.ground_z(x + fx, y + fy) - L.ground_z(x - fx, y - fy), 200))
    z = max(L.ground_z(x - fy * 0.75, y + fx * 0.75), L.ground_z(x + fy * 0.75, y - fx * 0.75)) + 2
    count["boost"] += 1
    return L.place(BOOST, label, folder, (x, y, z), (pitch, yaw_deg, 0), PAD_SCALE, material=None)


# ---------------- start: boost pad into the drop-in, start gate
x, y, z, hd = at(8)
place_pad("Course_Start_Boost", "Course/Start", x, y, hd)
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

# ---------------- big crests: a landmark tower beside each one, so you can see the next climb coming
for n, sc in enumerate(BIG_CRESTS, 1):
    px, py, pz, phd = at(sc)
    tx, ty = side(px, py, phd, 48)
    L.pillar(f"Course_Tower_{n}", "Course/Landmarks", tx, ty, 3500, 900)
    count["landmarks"] += 1

# ---------------- hill jumps: one per hill, planned by plan_crest_jumps.py (art/heightmaps/jumps.json).
# Each jump = small boost pad -> curved ramp in the valley -> BP_LaunchRamp trigger at the lip, which sets the take-off
# exactly (LaunchSpeed, LaunchAngleDeg along the ramp's yaw), so the runner clears the hill and lands on its far descent.
# The pad is on the ramp's axis, normal size: hitting it is the skill, the ramp works without it.
# (Replaces the old big jump, crest jumps and the downhill ramps at 672 / 1470 / 2530 m, which the jumps now fly over.)
JUMPS = json.load(open(os.path.join(os.path.dirname(__file__), "..", "..", "art", "heightmaps", "jumps.json")))["jumps"]
LAUNCH, JUMP_BOOST_SPEED, PAD_BEFORE_RAMP_CM = "/Game/Game/World/BP_LaunchRamp", 6000.0, 1500
TRIGGER_BACK_CM, TRIGGER_DOWN_CM = 100, 100     # trigger box starts 1 m below the lip and ends at it




jump_spans = []                                  # (ramp start, landing) in course metres: no racing-line rings there
for n, j in enumerate(JUMPS, 1):
    folder, yaw = f"Course/Jumps/Jump{n}", j["yaw_deg"]
    h = math.radians(yaw)
    x0, y0 = at(j["s0"])[:2]
    L.ramp(f"Course_Jump{n}_Ramp", folder, x0, y0, yaw, length=j["ramp_length"], rise=j["rise"], width=2400, segments=6)
    lx, ly, lz = j["lip"]
    trig = L.place(LAUNCH, f"Course_Jump{n}_Launch", folder,
                   (lx - math.cos(h) * TRIGGER_BACK_CM, ly - math.sin(h) * TRIGGER_BACK_CM, lz - TRIGGER_DOWN_CM), (0, yaw, 0), material=None)
    must(ue.call("Obj", "set_properties", {"instance": trig, "values": json.dumps(
        {"LaunchSpeed": float(j["speed"]), "LaunchAngleDeg": float(j["launch_deg"])})}), f"jump {n} launch", show=0)
    px, py = x0 - math.cos(h) * PAD_BEFORE_RAMP_CM, y0 - math.sin(h) * PAD_BEFORE_RAMP_CM
    pad = place_pad(f"Course_Jump{n}_Boost", folder, px, py, yaw)
    must(ue.call("Obj", "set_properties", {"instance": pad, "values": json.dumps({"BoostSpeed": JUMP_BOOST_SPEED})}), f"jump {n} pad", show=0)
    count["jumps"] = count.get("jumps", 0) + 1
    # ring arc along the planned flight (stick held, same model as the planner)
    vh, vz = j["speed"] * math.cos(math.radians(j["launch_deg"])), j["speed"] * math.sin(math.radians(j["launch_deg"]))
    for k in range(int(j["flight_s"] / 0.35)):
        t = 0.35 * (k + 1)
        d = vh * t + 0.5 * PLAN.AIR_ACCEL_STICK * t * t
        ring(f"Course_Jump{n}_Ring_{k}", folder, lx + math.cos(h) * d, ly + math.sin(h) * d,
             lz + PLAN.CAPSULE_CM + vz * t - 0.5 * PLAN.G * t * t)
    jump_spans.append((j["s0"] - PAD_BEFORE_RAMP_CM / 100 - 5, j["land_s"]))

# ---------------- racing line: a ring every 25 m (not on the jumps: the flight has its own ring arc)
s = 45.0
while s < LENGTH - 40:
    if not any(a <= s <= b for a, b in jump_spans):
        x, y, z, hd = at(s)
        ring(f"Course_Ring_{int(s):04d}", "Course/Rings", x, y, L.ground_z(x, y) + 120)
    s += 25

# ---------------- relaunch after the biggest climb (the slowest spot when running, see simulate_course.py)
x, y, z, hd = at(0.79 * LENGTH)
place_pad("Course_Relaunch_Boost", "Course/Boosts", x, y, hd)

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



