"""Plan a big launch ramp: for a launch point on the course, a ramp length/rise and an arrival speed, compute the
flight (straight line along the launch heading) and check how far it drifts from the course and where it lands."""
import json, math, os, sys
import levelkit as L

PTS = json.load(open(os.path.join(os.path.dirname(__file__), "..", "..", "art", "heightmaps", "course.json")))["points"]
G = 1715.0   # cm/s^2


def at(s_m):
    i = min(int(s_m // 10), len(PTS) - 2)
    a, b = PTS[i], PTS[i + 1]
    t = (s_m - a["s_m"]) / max(b["s_m"] - a["s_m"], 1e-6)
    return a["x"] + (b["x"] - a["x"]) * t, a["y"] + (b["y"] - a["y"]) * t, a["heading_deg"]


def course_offset(x, y):
    p = min(PTS, key=lambda q: (q["x"] - x) ** 2 + (q["y"] - y) ** 2)
    return p["s_m"], math.hypot(p["x"] - x, p["y"] - y) / 100


def plan(s0, length, rise, speed, launch_deg, aim_s=None):
    """aim_s: aim the ramp at the course point at that distance instead of following the course heading."""
    x0, y0, hd = at(s0)
    if aim_s is not None:
        ax, ay, _ = at(aim_s)
        hd = math.degrees(math.atan2(ay - y0, ax - x0))
    h = math.radians(hd)
    lx, ly = x0 + math.cos(h) * length, y0 + math.sin(h) * length
    lz = L.ground_z(lx, ly) + rise
    vx, vz = speed * math.cos(math.radians(launch_deg)), speed * math.sin(math.radians(launch_deg))
    t, rows = 0.0, []
    while t < 8:
        t += 0.05
        d = vx * t
        x, y, z = lx + math.cos(h) * d, ly + math.sin(h) * d, lz + vz * t - 0.5 * G * t * t
        g = L.ground_z(x, y)
        s, off = course_offset(x, y)
        rows.append((t, d / 100, z - g, s, off))
        if z <= g + 100:
            break
    return (lx, ly, lz, hd), rows


if __name__ == "__main__":
    s0, length, rise, speed, launch = map(float, sys.argv[1:6])
    aim = float(sys.argv[6]) if len(sys.argv) > 6 else None
    lip, rows = plan(s0, length, rise, speed, launch, aim)
    print(f"ramp yaw {lip[3]:.1f} deg")
    apex = max(r[2] for r in rows)
    t, d, hgt, s, off = rows[-1]
    print(f"lip at height {lip[2] / 100:.1f} m; flight {t:.2f} s, {d:.0f} m; apex {apex / 100:.0f} m above ground; "
          f"lands at course s={s:.0f} m, {off:.1f} m off the line")
    print("max drift from the course during the flight: %.1f m" % max(r[4] for r in rows))

