"""Game vs simulation, 'always run' player (needs `debug_hold_forward.py on`, then `off`).
Runs the course in Play with an autopilot and prints, at each sample, the game speed next to the simulated speed
at the same distance along the course."""
import json, math, os, sys, time
import numpy as np
import ue
from ue import must, ref
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "terrain"))
import simulate_strategies as S

SECONDS = float(sys.argv[1]) if len(sys.argv) > 1 else 60
PTS = json.load(open(os.path.join(os.path.dirname(__file__), "..", "..", "art", "heightmaps", "course.json")))["points"]
sim_s, sim_v = S.run("always_run")


def props(o, n): return json.loads(json.loads(ue.call("Obj", "get_properties", {"instance": o, "properties": n})[0])["returnValue"])


def along(x, y):
    """Distance along the course of the closest point (projection on the segment between two samples)."""
    i = min(range(len(PTS)), key=lambda k: (PTS[k]["x"] - x) ** 2 + (PTS[k]["y"] - y) ** 2)
    j = min(i + 1, len(PTS) - 1) if i == 0 else i - 1 if i == len(PTS) - 1 else (i + 1 if (PTS[i + 1]["x"] - x) ** 2 + (PTS[i + 1]["y"] - y) ** 2 < (PTS[i - 1]["x"] - x) ** 2 + (PTS[i - 1]["y"] - y) ** 2 else i - 1)
    a, b = PTS[min(i, j)], PTS[max(i, j)]
    dx, dy = b["x"] - a["x"], b["y"] - a["y"]
    t = max(0, min(1, ((x - a["x"]) * dx + (y - a["y"]) * dy) / (dx * dx + dy * dy)))
    px, py = a["x"] + dx * t, a["y"] + dy * t
    return a["s_m"] + (b["s_m"] - a["s_m"]) * t, math.hypot(px - x, py - y) / 100


if json.loads(ue.call("Editor", "IsPIERunning", {})[0])["returnValue"]:
    ue.call("Editor", "StopPIE", {})
ue.call("Editor", "StartPIE", {"options": {"WarmupSeconds": 0.5}})
time.sleep(0.5)
char = [a for a in must(ue.call("Scene", "find_actors", {"name": "", "tag": "", "collision_channels": [],
        "actor_type": ref("/Script/Engine.Character")}), "char", show=0) if "UEDPIE" in a["refPath"]][0]
cmc = must(ue.call("Actor", "get_components", {"actor": char, "component_type": ref("/Script/Engine.CharacterMovementComponent")}), "cmc", show=0)[0]
t0, rows = time.time(), []
while time.time() - t0 < SECONDS:
    time.sleep(0.2)
    tr = json.loads(ue.call("Actor", "get_actor_transform", {"actor": char})[0])["returnValue"]
    l = tr["location"]
    p = props(cmc, ["Velocity", "MovementMode", "MaxWalkSpeed"])
    sp = math.sqrt(sum(float(v) ** 2 for v in p["Velocity"].values()))
    s, off = along(l["x"], l["y"])
    tgt = min(PTS, key=lambda q: abs(q["s_m"] - (s + 30)))
    yaw = math.degrees(math.atan2(tgt["y"] - l["y"], tgt["x"] - l["x"]))
    ue.call("Actor", "set_actor_transform", {"actor": char, "xform": {"location": l, "rotation": {"pitch": tr["rotation"]["pitch"], "yaw": yaw, "roll": tr["rotation"]["roll"]}}})
    sim = float(np.interp(s, sim_s, sim_v)) * 100
    rows.append((s, sp, sim, off, p["MovementMode"], p["MaxWalkSpeed"]))
    print(f"along={s:6.0f} m  off={off:4.1f} m  game={sp:5.0f}  sim={sim:5.0f}  diff={sp - sim:+6.0f}  cap={p['MaxWalkSpeed']:5.0f}  {p['MovementMode']}")
ue.call("Editor", "StopPIE", {})
