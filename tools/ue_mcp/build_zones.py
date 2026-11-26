"""Task 10: structures of every zone in L_OpenWorld (outliner folder Zones/<Zone>).

Re-runnable layout description: positions are given in map fractions (u = east, v = south) like the heightmap,
converted to world cm. Run with the editor on L_OpenWorld.
"""
import math, ue
import levelkit as L
from ue import must

W = 201600.0
def world(u, v): return (u - 0.5) * W, (v - 0.5) * W

# ---------------- Start plateau -> downhill valley
ax, ay = world(0.24, 0.24)
bx, by = world(0.72, 0.62)
road_yaw = math.degrees(math.atan2(by - ay, bx - ax))
def on_road(t): return ax + (bx - ax) * t, ay + (by - ay) * t

x, y = on_road(0.02)
L.arch("StartGate", "Zones/StartPlateau", x, y, road_yaw, span=4000, height=3000)
for i, t in enumerate((0.30, 0.55, 0.80), 1):
    x, y = on_road(t)
    L.ramp(f"Valley_Kicker_{i}", "Zones/Valley", x, y, road_yaw, length=2000, rise=350, width=2500)

# ---------------- Speed plain (flat, 0 m)
L.half_pipe("Plain_HalfPipe", "Zones/SpeedPlain", 15000, 64000, yaw=0, flat=2000, radius=800, width=4000)
L.ramp("Plain_JumpKick", "Zones/SpeedPlain", 33000, 74000, 0, length=2000, rise=500, width=1500)
L.ramp("Plain_JumpLand", "Zones/SpeedPlain", 41000, 74000, 180, length=2000, rise=500, width=1500)
L.quarter_pipe("Plain_Wall", "Zones/SpeedPlain", 52000, 80000, 0, radius=1200, width=4000, segments=20)

# ---------------- Canyon: kicker out of the north end, towards the mountain
x, y = world(0.90, 0.36)
L.ramp("Canyon_ExitKicker", "Zones/Canyon", x, y, -90, length=2500, rise=500, width=3000)

# ---------------- Mountain: summit tower + floating steps on the flank (springs go below them in task 11)
mx, my = world(0.78, 0.18)
L.pillar("Mountain_SummitTower", "Zones/Mountain", mx, my, 5000, 1500)
for i, (ang, r) in enumerate(((210, 15000), (240, 11000), (270, 7000)), 1):
    px, py = mx + r * math.cos(math.radians(ang)), my + r * math.sin(math.radians(ang))
    L.platform(f"Mountain_Step_{i}", "Zones/Mountain", px, py, L.ground_z(px, py) + 1200, size=1500)

# ---------------- Hills: rock landmarks
for i, (u, v, s) in enumerate(((0.15, 0.70, 1800), (0.30, 0.85, 2400), (0.38, 0.68, 1500), (0.12, 0.90, 2000)), 1):
    x, y = world(u, v)
    L.box(f"Hills_Rock_{i}", "Zones/Hills", (x, y, L.ground_z(x, y) + s * 0.3), (s, s * 0.8, s * 0.9), 12 * i, 37 * i, 8, material=L.MAT_MARK)

must(ue.call("Asset", "save_assets", {"asset_paths": []}), "save")
