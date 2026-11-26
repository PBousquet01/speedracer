"""Print the last ball run (debug_surface_log on) around valley kicker 1, without starting Play."""
import json, math, re, sys, ue
import levelkit as L
W = 201600.0
def world(u, v): return (u - 0.5) * W, (v - 0.5) * W
ax, ay = world(0.24, 0.24); bx, by = world(0.72, 0.62)
yaw = math.atan2(by - ay, bx - ax)
kx, ky = ax + (bx - ax) * 0.30, ay + (by - ay) * 0.30
logs = json.loads(ue.call("Logs", "GetLogEntries", {"category": "", "pattern": "DBG ", "maxEntries": 0})[0])["returnValue"]
rows, cur = [], {}
for line in logs:
    m = re.search(r"DBG (\w+)=(.*)$", line)
    if m:
        cur[m.group(1)] = m.group(2).strip()
        if m.group(1) == "ground":
            rows.append(cur); cur = {}
lo, hi = float(sys.argv[1]), float(sys.argv[2])
last = []
for r in rows[-6000:]:
    x, y, z = [float(v) for v in re.findall(r"=(-?[\d.]+)", r["loc"])]
    along = (x - kx) * math.cos(yaw) + (y - ky) * math.sin(yaw)
    if lo <= along <= hi:
        last.append(f"along={along:6.0f} above ground={z - L.ground_z(x, y):5.0f} speed={float(r['speed']):6.0f} g={r['grav'][:30]} ground={r['ground']}")
print("\n".join(last[-60:]))

