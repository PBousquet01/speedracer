"""Test track in L_Sandbox, outliner folder 'Track', along +X at Y = -8000."""
import math, ue
from ue import must, ref
Y = -8000.0
CUBE = "/Engine/BasicShapes/Cube"

def place(asset, label, loc, rot=(0, 0, 0), scale=(1, 1, 1)):
    a = must(ue.call("Scene", "add_to_scene_from_asset", {"asset_path": asset, "name": label,
             "xform": {"location": dict(zip("xyz", loc)), "rotation": dict(zip(("pitch", "yaw", "roll"), rot)),
                       "scale": dict(zip("xyz", scale))}}), label, show=0)
    ue.call("Actor", "set_label", {"actor": a, "label": label})
    ue.call("Scene", "set_actor_folder", {"actor": a, "folder_path": "Track"})
    return a

# ground: 12 000 x 2 000, top at z = 0, from x = -1000 to 11 000
place(CUBE, "Track_Floor", (5000, Y, -25), scale=(120, 20, 0.5))
# start: boost pad facing +X
place("/Game/Game/World/BP_BoostPad", "Track_BoostPad", (0, Y, 0))
# row of rings
for i in range(8):
    place("/Game/Game/World/BP_Ring", f"Track_Ring_{i:02d}", (1500 + i * 250, Y, 100))
# spring + arc of rings above it
place("/Game/Game/World/BP_Spring", "Track_Spring", (5000, Y, 0))
for i in range(5):
    place("/Game/Game/World/BP_Ring", f"Track_AirRing_{i}", (5000, Y, 400 + i * 250))
# quarter-pipe at the end: 90 deg arc, radius 800, 16 segments, rising towards +X
R, N, T = 800.0, 16, 20.0
cx, cz = 9000.0, R
seg = 2 * math.pi * (R + T / 2) / (4 * N) * 1.15
for i in range(1, N + 1):
    a = (math.pi / 2) * (i - 0.5) / N
    px, pz = cx + (R + T / 2) * math.sin(a), cz - (R + T / 2) * math.cos(a)
    place(CUBE, f"Track_QuarterPipe_{i:02d}", (px, Y, pz), (math.degrees(a), 0, 0), (seg / 100, 20, T / 100))
must(ue.call("Asset", "save_assets", {"asset_paths": []}), "save")
