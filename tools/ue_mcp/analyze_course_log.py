"""Print the per-frame log (debug_surface_log on) of the last Play run between two distances along the course.
python analyze_course_log.py <from_m> <to_m>"""
import json, math, os, re, sys
import ue
PTS = json.load(open(os.path.join(os.path.dirname(__file__), "..", "..", "art", "heightmaps", "course.json")))["points"]
lo, hi = float(sys.argv[1]), float(sys.argv[2])
logs = json.loads(ue.call("Logs", "GetLogEntries", {"category": "", "pattern": "DBG ", "maxEntries": 0})[0])["returnValue"]
rows, cur = [], {}
for line in logs:
    m = re.search(r"DBG (\w+)=(.*)$", line)
    if m:
        cur[m.group(1)] = m.group(2).strip()
        if m.group(1) == "ground":
            rows.append(cur); cur = {}
# only the last Play session: frames after the last big jump back to the start (speed ~0 near the summit)
start = 0
for i, r in enumerate(rows):
    if float(r.get("speed", 1)) < 50:
        start = i
out = []
for r in rows[start:]:
    x, y, z = [float(v) for v in re.findall(r"=(-?[\d.]+)", r["loc"])]
    p = min(PTS, key=lambda q: (q["x"] - x) ** 2 + (q["y"] - y) ** 2)
    if lo <= p["s_m"] <= hi:
        out.append(f"s~{p['s_m']:5.0f}  z={z / 100:6.1f} m  speed={float(r['speed']):6.0f}  g={r['grav'][:30]:30} ground={r['ground']}")
print("\n".join(out))
