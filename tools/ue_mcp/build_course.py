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


FINISH_LINE, FINISH_LINE_S_M = "/Game/Game/World/BP_FinishLine", LENGTH - 60   # under the finish gate


def place_finish_line():
    """BP_FinishLine under the finish gate, across the course. Always loaded (not streamed by World Partition):
    BP_RaceGameState finds it at BeginPlay, 3 km away from the player start. Replaces an older one."""
    for a in must(ue.call("Scene", "find_actors", {"name": "Course_FinishLine", "tag": "", "collision_channels": []}), "old", show=0) or []:
        ue.call("Scene", "remove_from_scene", {"actor": a})
    x, y, z, hd = at(FINISH_LINE_S_M)
    line = L.place(FINISH_LINE, "Course_FinishLine", "Course/Finish", (x, y, L.ground_z(x, y)), (0, hd, 0), material=None)
    must(ue.call("Obj", "set_properties", {"instance": line, "values": json.dumps({"bIsSpatiallyLoaded": False})}), "always loaded")


CHECKPOINT, OUT_OF_BOUNDS = "/Game/Game/World/BP_Checkpoint", "/Game/Game/World/BP_OutOfBounds"
CHECKPOINT_AFTER_JUMPS = (1, 3, 5, 6, 8)   # ≈ every 500 m; respawn on the descent just after these jumps' landings
CHECKPOINT_PAST_LANDING_M = 15
CHECKPOINT_MARKER_SIDE_M = 36             # marker towers stand beyond the ridable side walls (18–32 m)


def place_checkpoints():
    """BP_Checkpoint across the course just after some jump landings (still on the descent, so a respawned runner
    picks up speed again), numbered in course order, with two small beacon towers as markers. Plus BP_OutOfBounds:
    a safety net 30–50 m under the lowest terrain, as big as the map, always loaded. Replaces older ones."""
    for a in must(ue.call("Scene", "find_actors", {"name": "Course_Checkpoint", "tag": "", "collision_channels": []}), "old", show=0) or []:
        ue.call("Scene", "remove_from_scene", {"actor": a})
    for a in must(ue.call("Scene", "find_actors", {"name": "Course_OutOfBounds", "tag": "", "collision_channels": []}), "old", show=0) or []:
        ue.call("Scene", "remove_from_scene", {"actor": a})
    jumps = json.load(open(os.path.join(os.path.dirname(__file__), "..", "..", "art", "heightmaps", "jumps.json")))["jumps"]
    for index, n in enumerate(CHECKPOINT_AFTER_JUMPS, 1):
        x, y, z, hd = at(jumps[n - 1]["land_s"] + CHECKPOINT_PAST_LANDING_M)
        folder, label = "Course/Checkpoints", f"Course_Checkpoint_{index}"
        cp = L.place(CHECKPOINT, label, folder, (x, y, L.ground_z(x, y)), (0, hd, 0), material=None)
        must(ue.call("Obj", "set_properties", {"instance": cp, "values": json.dumps({"CheckpointIndex": index})}), label)
        for side_label, metres in (("L", CHECKPOINT_MARKER_SIDE_M), ("R", -CHECKPOINT_MARKER_SIDE_M)):
            L.tower(f"{label}_Marker{side_label}", folder, *side(x, y, hd, metres), height=1200, diameter=250)
    half_map_cm, lowest_cm = (L.N - 1) * 100 / 2 + 2000, float(L._H.min() - 32768) * 100 / 128
    net = L.place(OUT_OF_BOUNDS, "Course_OutOfBounds", "Course/Checkpoints", (0, 0, lowest_cm - 5000), (0, 0, 0),
                  (half_map_cm / 50, half_map_cm / 50, 20), material=None)     # BP_OutOfBounds trigger = 1 m cube
    must(ue.call("Obj", "set_properties", {"instance": net, "values": json.dumps({"bIsSpatiallyLoaded": False})}), "net always loaded")


SPIKES, BOULDER = "/Game/Game/World/BP_Hazard_Spikes", "/Game/Game/World/BP_Hazard_Boulder"
# Spike strips (6 m x 2 m) beside the racing line, on either side: (course distance m, offset m, + = left).
# The centre (ring line) stays clear; cutting a corner or drifting wide is the risk. Kept >= 40 m away from boost
# pads and jump ramps (the autopilot aims at those) and away from the checkpoints' respawn spots.
# Also off the way to the high routes' spring 1 (left of jumps 1 and 7). Strip 2 moved from 1350 m when jump 5's pad
# moved to 1355 m (Dec 18).
SPIKE_STRIPS = ((240, -7), (1645, -7), (1680, 7), (1840, -7), (2690, -7), (2960, 7), (3160, -7))
# Boulders rolling back and forth across the lane on three long descents (course distance m).
BOULDER_CROSSINGS_M, BOULDER_HALF_PATH_M, BOULDER_RADIUS_CM = (180, 1760, 3080), 12, 130


def place_hazards():
    """B7: spike strips lying on the slope beside the racing line, and boulders crossing the lane (their path, in world
    axes, is written into each placed boulder's Travel component). Replaces older ones (labels Course_Hazard_*)."""
    for a in must(ue.call("Scene", "find_actors", {"name": "Course_Hazard", "tag": "", "collision_channels": []}), "old", show=0) or []:
        ue.call("Scene", "remove_from_scene", {"actor": a})
    folder = "Course/Hazards"
    for n, (s_m, offset_m) in enumerate(SPIKE_STRIPS, 1):
        cx, cy, _, hd = at(s_m)
        x, y = side(cx, cy, hd, offset_m)
        h = math.radians(hd)
        fx, fy = math.cos(h) * 100, math.sin(h) * 100
        pitch = math.degrees(math.atan2(L.ground_z(x + fx, y + fy) - L.ground_z(x - fx, y - fy), 200))
        L.place(SPIKES, f"Course_Hazard_Spikes_{n}", folder, (x, y, L.ground_z(x, y) - 5), (pitch, hd, 0), material=None)
    for n, s_m in enumerate(BOULDER_CROSSINGS_M, 1):
        cx, cy, _, hd = at(s_m)
        start, end = side(cx, cy, hd, -BOULDER_HALF_PATH_M), side(cx, cy, hd, BOULDER_HALF_PATH_M)
        path_ground = max(L.ground_z(*side(cx, cy, hd, d)) for d in range(-BOULDER_HALF_PATH_M, BOULDER_HALF_PATH_M + 1, 2))
        b = L.place(BOULDER, f"Course_Hazard_Boulder_{n}", folder, (*start, path_ground + BOULDER_RADIUS_CM - 20), (0, hd, 0), material=None)
        set_back_and_forth(b, start, end)


def set_back_and_forth(actor, start, end):
    """Write the path of an actor's InterpToMovement (boulder, enemy): from where it stands (start) to end and back.
    Control points are world-axis offsets (engine rule), so each placed actor gets its own."""
    travel = must(ue.call("Actor", "get_components", {"actor": actor, "component_type": ue.ref("/Script/Engine.InterpToMovementComponent")}), "travel", show=0)[0]
    must(ue.call("Obj", "set_properties", {"instance": travel, "values": json.dumps({"ControlPoints": [
        {"PositionControlPoint": {"X": 0, "Y": 0, "Z": 0}, "bPositionIsRelative": True},
        {"PositionControlPoint": {"X": end[0] - start[0], "Y": end[1] - start[1], "Z": 0}, "bPositionIsRelative": True}]})}),
        "path", show=0)


THORNBUG = "/Game/Game/World/BP_Enemy_Thornbug"
# B9: thorny bugs patrolling 8 m across the ring line on descents (where you roll anyway): roll into one (or land on
# it) to bounce off it, touch it standing up and it hits you. Away from hazards, pads, ramps and checkpoints.
ENEMY_PATROLS_M, ENEMY_HALF_PATROL_M = (120, 1720, 1805, 3000, 3120), 4


def place_enemies():
    """BP_Enemy_Thornbug on the ground facing up the course (thorns towards the runner), patrolling across the lane.
    Replaces older ones (labels Course_Enemy_*)."""
    for a in must(ue.call("Scene", "find_actors", {"name": "Course_Enemy", "tag": "", "collision_channels": []}), "old", show=0) or []:
        ue.call("Scene", "remove_from_scene", {"actor": a})
    for n, s_m in enumerate(ENEMY_PATROLS_M, 1):
        cx, cy, _, hd = at(s_m)
        start, end = side(cx, cy, hd, -ENEMY_HALF_PATROL_M), side(cx, cy, hd, ENEMY_HALF_PATROL_M)
        ground = max(L.ground_z(*side(cx, cy, hd, d)) for d in range(-ENEMY_HALF_PATROL_M, ENEMY_HALF_PATROL_M + 1))
        bug = L.place(THORNBUG, f"Course_Enemy_Thornbug_{n}", "Course/Enemies", (*start, ground), (0, hd + 180, 0), material=None)
        set_back_and_forth(bug, start, end)


# C10: an optional corkscrew loop on the straight finish stretch. Its entry lane is LOOP_LANE_M right of the ring line,
# it drifts LOOP_SHIFT_CM to the left over one turn and lands on the same heading left of the line; a runner on the
# line passes underneath (8 m gap). A boost pad on the entry lane makes sure you arrive fast enough to go round.
LOOP_S_M, LOOP_LANE_M, LOOP_RADIUS_CM, LOOP_WIDTH_CM, LOOP_SHIFT_CM = 3140, -8, 1000, 800, 1600
LOOP_PAD_BEFORE_M, LOOP_BOOST_SPEED, LOOP_RING_EVERY = 15, 7000.0, 6       # a ring every 6 of the 72 segments


def place_loop():
    """Corkscrew (levelkit.corkscrew), its boost pad and a ring trail 1.2 m above the band. Replaces older ones
    (labels Course_Loop*)."""
    for a in must(ue.call("Scene", "find_actors", {"name": "Course_Loop", "tag": "", "collision_channels": []}), "old", show=0) or []:
        ue.call("Scene", "remove_from_scene", {"actor": a})
    folder = "Course/Loop"
    cx, cy, _, hd = at(LOOP_S_M)
    x, y = side(cx, cy, hd, LOOP_LANE_M)
    pts = L.corkscrew("Course_Loop", folder, x, y, L.ground_z(x, y), hd, LOOP_RADIUS_CM, LOOP_WIDTH_CM, LOOP_SHIFT_CM)
    h = math.radians(hd)
    pad = place_pad("Course_Loop_Boost", folder, x - math.cos(h) * LOOP_PAD_BEFORE_M * 100, y - math.sin(h) * LOOP_PAD_BEFORE_M * 100, hd)
    must(ue.call("Obj", "set_properties", {"instance": pad, "values": json.dumps({"BoostSpeed": LOOP_BOOST_SPEED})}), "loop pad", show=0)
    for k in range(LOOP_RING_EVERY, len(pts) - 1, LOOP_RING_EVERY):
        px, py, pz, n = pts[k]
        ring(f"Course_LoopRing_{k}", folder, px + n[0] * 120, py + n[1] * 120, pz + n[2] * 120)


if "--hazards-only" in sys.argv:         # python build_course.py --hazards-only : add/move the hazards only
    place_hazards()
    must(ue.call("Asset", "save_assets", {"asset_paths": []}), "save")
    sys.exit()

if "--loop-only" in sys.argv:            # python build_course.py --loop-only : add/move the corkscrew loop only
    place_loop()
    must(ue.call("Asset", "save_assets", {"asset_paths": []}), "save")
    sys.exit()

if "--enemies-only" in sys.argv:         # python build_course.py --enemies-only : add/move the enemies only
    place_enemies()
    must(ue.call("Asset", "save_assets", {"asset_paths": []}), "save")
    sys.exit()

if "--checkpoints-only" in sys.argv:     # python build_course.py --checkpoints-only : add/move checkpoints and the net only
    place_checkpoints()
    must(ue.call("Asset", "save_assets", {"asset_paths": []}), "save")
    sys.exit()

if "--finish-only" in sys.argv:          # python build_course.py --finish-only : add/move the finish line, nothing else
    place_finish_line()
    must(ue.call("Asset", "save_assets", {"asset_paths": []}), "save")
    sys.exit()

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
    L.tower(f"Course_Tower_{n}", "Course/Landmarks", tx, ty, 3500, 900)
    count["landmarks"] += 1

# ---------------- hill jumps: one per hill, planned by plan_crest_jumps.py (art/heightmaps/jumps.json).
# Each jump = small boost pad -> curved ramp in the valley -> BP_LaunchRamp trigger at the lip, which sets the take-off
# exactly (LaunchSpeed, LaunchAngleDeg along the ramp's yaw), so the runner clears the hill and lands on its far descent.
# The pad is on the ramp's axis, normal size: hitting it is the skill, the ramp works without it.
# (Replaces the old big jump, crest jumps and the downhill ramps at 672 / 1470 / 2530 m, which the jumps now fly over.)
JUMPS = json.load(open(os.path.join(os.path.dirname(__file__), "..", "..", "art", "heightmaps", "jumps.json")))["jumps"]
LAUNCH, JUMP_BOOST_SPEED = "/Game/Game/World/BP_LaunchRamp", 6000.0
PAD_BEFORE_RAMP_CM = PLAN.PAD_BEFORE_RAMP_CM      # the planner checks the ground under the pad is near-flat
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

# ---------------- high routes: planned by plan_high_routes.py (art/heightmaps/high_routes.json). Each route is a
# straight line beside the course: spring 1 on the valley floor (left of a jump's boost pad) -> landing slab with
# spring 2 -> sky bridge of floating slabs, gently descending -> BP_LaunchRamp trigger at its end, which sets the
# take-off exactly so the drop lands on the far descent of the second hill. Rings trace the flights and the bridge.
ROUTES = json.load(open(os.path.join(os.path.dirname(__file__), "..", "..", "art", "heightmaps", "high_routes.json")))["routes"]
SPRING, SPRING_SCALE = "/Game/Game/World/BP_Spring", (2.0, 2.0, 2.0)   # 2.4 m trigger: aiming is still the skill
SLAB_WIDTH_CM, SLAB_THICK_CM = 1000, 100
BRIDGE_SLAB_CM, BRIDGE_GAP_CM = 2500, 150      # floating slabs with small gaps (you run across them at speed)
RING_EVERY_PTS, BRIDGE_RING_CM = 15, 2500
BRIDGE_PAD_AFTER_LANDING_CM, BRIDGE_BOOST_SPEED = 1000, 7500.0   # the gentle bridge barely accelerates: a pad does      # a ring every 15 planned flight points (0.3 s), every 25 m on the bridge


def place_spring(label, folder, x, y, z, yaw, angle_deg, speed):
    """BP_Spring launching along its up axis: tilted forward so that axis points angle_deg above the horizontal."""
    sp = L.place(SPRING, label, folder, (x, y, z), (-(90 - angle_deg), yaw, 0), SPRING_SCALE, material=None)
    must(ue.call("Obj", "set_properties", {"instance": sp, "values": json.dumps({"LaunchSpeed": float(speed)})}), label, show=0)


for r in ROUTES:
    folder, name, yaw = f"Course/HighRoutes/Route{r['name']}", f"Course_HighRoute{r['name']}", r["yaw_deg"]
    ox, oy, oz = r["origin"]
    h = math.radians(yaw)
    pos = lambda d: (ox + math.cos(h) * d, oy + math.sin(h) * d)
    place_spring(name + "_Spring1", folder, ox, oy, oz + 2, yaw, r["spring1"]["angle"], r["spring1"]["speed"])
    sl = r["slab"]
    L.box(name + "_Slab", folder, (*pos((sl["d0"] + sl["d1"]) / 2), sl["z"] - SLAB_THICK_CM / 2),
          (sl["d1"] - sl["d0"], SLAB_WIDTH_CM, SLAB_THICK_CM), 0, yaw)
    place_spring(name + "_Spring2", folder, *pos(r["spring2"]["d"]), sl["z"] + 2, yaw, r["spring2"]["angle"], r["spring2"]["speed"])
    b = r["bridge"]
    slope = math.radians(b["slope_deg"])
    d, k = b["d0"], 0
    while d < b["d1"]:                                   # the bridge's slabs; each one's top follows the planned line
        length = min(BRIDGE_SLAB_CM, b["d1"] - d)
        mid = d + length / 2
        top = b["z0"] - (mid - b["d0"]) * math.tan(slope) - 5          # 5 cm under the line: no step at the joins
        L.box(f"{name}_Bridge_{k}", folder, (*pos(mid), top - SLAB_THICK_CM / 2 / math.cos(slope)),
              (length / math.cos(slope), SLAB_WIDTH_CM, SLAB_THICK_CM), -b["slope_deg"], yaw)
        d, k = d + length + BRIDGE_GAP_CM, k + 1
    for dr in range(b["d0"] + BRIDGE_RING_CM, b["d1"] - 500, BRIDGE_RING_CM):
        ring(f"{name}_BridgeRing_{dr // 100}", folder, *pos(dr), b["z0"] - (dr - b["d0"]) * math.tan(slope) + 120)
    pad_d = r["spring2"]["land"][1] + BRIDGE_PAD_AFTER_LANDING_CM       # small pad just after spring 2's landings
    pad = L.place(BOOST, name + "_BridgeBoost", folder, (*pos(pad_d), b["z0"] - (pad_d - b["d0"]) * math.tan(slope) + 2),
                  (-b["slope_deg"], yaw, 0), PAD_SCALE, material=None)
    count["boost"] += 1
    must(ue.call("Obj", "set_properties", {"instance": pad, "values": json.dumps({"BoostSpeed": BRIDGE_BOOST_SPEED})}), name + " pad", show=0)
    lx, ly = pos(b["d1"] - TRIGGER_BACK_CM)              # same trigger placement as the hill jumps
    trig = L.place(LAUNCH, name + "_Drop", folder, (lx, ly, b["z1"] - TRIGGER_DOWN_CM), (0, yaw, 0), material=None)
    must(ue.call("Obj", "set_properties", {"instance": trig, "values": json.dumps(
        {"LaunchSpeed": float(r["drop"]["speed"]), "LaunchAngleDeg": float(r["drop"]["angle"])})}), name + " drop", show=0)
    for n, arc in enumerate(r["arcs"]):
        for i in range(RING_EVERY_PTS // 2, len(arc), RING_EVERY_PTS):
            ring(f"{name}_ArcRing_{n}_{i}", folder, *pos(arc[i][0]), arc[i][1])
    count["high_routes"] = count.get("high_routes", 0) + 1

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

# ---------------- finish: gate, finish line (stops the race clock) and a ring circle in the bowl
x, y, z, hd = at(LENGTH - 60)
L.arch("Course_FinishGate", "Course/Finish", x, y, hd, span=4400, height=1800, thickness=500)
count["landmarks"] += 1
fx, fy, fz, fhd = at(LENGTH - 5)
for k in range(10):
    a = math.radians(k * 36)
    x, y = fx + 1800 * math.cos(a), fy + 1800 * math.sin(a)
    ring(f"Course_FinishRing_{k}", "Course/Finish", x, y, L.ground_z(x, y) + 120)
place_finish_line()
place_checkpoints()
place_hazards()
place_enemies()
place_loop()

# ---------------- player start on the summit pad, facing down the course
ps = must(ue.call("Scene", "find_actors", {"name": "", "tag": "", "collision_channels": [],
          "actor_type": ue.ref("/Script/Engine.PlayerStart")}), "player start", show=0)[0]
x, y, z, hd = at(2)
must(ue.call("Actor", "set_actor_transform", {"actor": ps, "xform": {"location": {"x": x, "y": y, "z": L.ground_z(x, y) + 120},
     "rotation": {"pitch": 0, "yaw": hd, "roll": 0}}}), "player start")

must(ue.call("Asset", "save_assets", {"asset_paths": []}), "save")
print(count)



