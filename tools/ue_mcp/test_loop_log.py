"""Needs `debug_surface_log.py on` first. Run the loop start (speed V) for ~1.5 s and dump the per-frame debug log."""
import json, re, sys, time, ue
from ue import must, ref
V = float(sys.argv[1]) if len(sys.argv) > 1 else 3000.0
def vec(d): return {"x": d[0], "y": d[1], "z": d[2]}
if json.loads(ue.call("Editor", "IsPIERunning", {})[0])["returnValue"]:
    ue.call("Editor", "StopPIE", {})
ue.call("Editor", "StartPIE", {"options": {"WarmupSeconds": 1.0}})
time.sleep(1.0)
char = [a for a in must(ue.call("Scene", "find_actors", {"name": "", "tag": "", "collision_channels": [],
        "actor_type": ref("/Script/Engine.Character")}), "char", show=0) if "UEDPIE" in a["refPath"]][0]
cmc = must(ue.call("Actor", "get_components", {"actor": char, "component_type": ref("/Script/Engine.CharacterMovementComponent")}), "cmc", show=0)[0]
must(ue.call("Actor", "set_actor_transform", {"actor": char, "xform": {"location": vec((1000, 4000, 100))}}), "place", show=0)
time.sleep(0.5)
ue.call("Obj", "set_properties", {"instance": cmc, "values": json.dumps({"Velocity": vec((V, 0, 0))})})
time.sleep(1.5)
ue.call("Editor", "StopPIE", {})
logs = json.loads(ue.call("Logs", "GetLogEntries", {"category": "", "pattern": "DBG ", "maxEntries": 400})[0])["returnValue"]
rows, cur = [], {}
for line in logs:
    m = re.search(r"DBG (\w+)=(.*)$", line)
    if not m: continue
    k, v = m.group(1), m.group(2).strip()
    cur[k] = v
    if k == "ground":
        rows.append(cur); cur = {}
# keep the part after the velocity was set (speed jumps)
start = next((i for i, r in enumerate(rows) if float(r.get("speed", 0)) > V * 0.8), 0)
for r in rows[max(0, start - 2): start + 60]:
    print(f"{float(r['speed']):7.0f}  {r['loc'][:40]:40}  g={r['grav'][:36]:36} {r['ground']}")

