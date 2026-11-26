"""Ball over a valley kicker, frame by frame.
Needs: debug_spinball_hook.py on, debug_hold_forward.py on, debug_surface_log.py on (switch all three off afterwards).
Flags frames where gravity is far from straight down/into a gentle floor (|grav.z| < 0.7) or speed drops sharply."""
import json, math, re, time, ue
import levelkit as L
from ue import must, ref
W = 201600.0
def world(u, v): return (u - 0.5) * W, (v - 0.5) * W
def vec(d): return {"x": d[0], "y": d[1], "z": d[2]}
import sys
RUN = "--no-run" not in sys.argv
if RUN and json.loads(ue.call("Editor", "IsPIERunning", {})[0])["returnValue"]:
    ue.call("Editor", "StopPIE", {})
if RUN:
  ue.call("Editor", "StartPIE", {"options": {"WarmupSeconds": 0.2}})
  time.sleep(0.3)
if RUN:
 char = [a for a in must(ue.call("Scene", "find_actors", {"name": "", "tag": "", "collision_channels": [],
        "actor_type": ref("/Script/Engine.Character")}), "char", show=0) if "UEDPIE" in a["refPath"]][0]
 cmc = must(ue.call("Actor", "get_components", {"actor": char, "component_type": ref("/Script/Engine.CharacterMovementComponent")}), "cmc", show=0)[0]
ax, ay = world(0.24, 0.24); bx, by = world(0.72, 0.62)
yaw = math.atan2(by - ay, bx - ax)
kx, ky = ax + (bx - ax) * 0.30, ay + (by - ay) * 0.30
sx, sy = kx - 1500 * math.cos(yaw), ky - 1500 * math.sin(yaw)
for _ in range(3):   # stay put until the ball is active (hook fires 1.5 s after BeginPlay) and the ground is streamed
    ue.call("Actor", "set_actor_transform", {"actor": char, "xform": {"location": vec((sx, sy, L.ground_z(sx, sy) + 110)),
            "rotation": {"pitch": 0, "yaw": math.degrees(yaw), "roll": 0}}})
    ue.call("Obj", "set_properties", {"instance": cmc, "values": json.dumps({"Velocity": vec((1800 * math.cos(yaw), 1800 * math.sin(yaw), 0))})})
    time.sleep(0.6)
time.sleep(2.0)
ue.call("Editor", "StopPIE", {})
logs = json.loads(ue.call("Logs", "GetLogEntries", {"category": "", "pattern": "DBG ", "maxEntries": 1500})[0])["returnValue"]
rows, cur = [], {}
for line in logs:
    m = re.search(r"DBG (\w+)=(.*)$", line)
    if m:
        cur[m.group(1)] = m.group(2).strip()
        if m.group(1) == "ground":
            rows.append(cur); cur = {}
def gz(r): return float(re.search(r"Z=(-?[\d.]+)", r["grav"]).group(1))
def lx(r): return [float(v) for v in re.findall(r"=(-?[\d.]+)", r["loc"])]
rows = rows[-90:]
prev = None
bad = 0
for r in rows:
    s = float(r["speed"]); x, y, z = lx(r)
    along = (x - kx) * math.cos(yaw) + (y - ky) * math.sin(yaw)   # distance past the kicker start
    flag = ""
    if abs(gz(r)) < 0.7 and -200 < along < 2600: flag += " <-- gravity sideways"
    if prev and s < prev - 100 and -200 < along < 2600: flag += " <-- speed drop"
    if flag or -200 < along < 2600:
        if flag: bad += 1
        print(f"along={along:7.0f}  above ground={z - L.ground_z(x, y):5.0f}  speed={s:6.0f}  g={r['grav'][:34]:34} ground={r['ground']}{flag}")
    prev = s
print("suspicious frames:", bad)


