import json, math, ue
from ue import must, ref

# --- component on the runner ---------------------------------------------
RC = ref("/Game/Game/Core/BP_RunnerCharacter.BP_RunnerCharacter")
comp = must(ue.call("Actor", "add_component", {"owner": RC, "component_type": ref("/Game/Game/Movement/AC_SurfaceAlignment.AC_SurfaceAlignment_C"),
                                               "name": "SurfaceAlignment"}), "add comp")
must(ue.call("Obj", "set_properties", {"instance": comp, "values": json.dumps(
    {"SurfaceProfile": "/Game/Game/Data/DA_SurfaceAlignment_Default.DA_SurfaceAlignment_Default"})}), "assign profile")
must(ue.call("BP", "compile_blueprint", {"blueprint": RC, "warnings_as_errors": True}), "compile runner")

# --- test geometry: runway + loop + wall, all in outliner folder Test ---
CUBE = "/Engine/BasicShapes/Cube"   # 100 cm cube, pivot at centre

def box(name, loc, rot, scale):
    a = must(ue.call("Scene", "add_to_scene_from_asset", {"asset_path": CUBE, "name": name,
             "xform": {"location": dict(zip("xyz", loc)), "rotation": dict(zip(("pitch", "yaw", "roll"), rot)),
                       "scale": dict(zip("xyz", scale))}}), name, show=0)
    ue.call("Actor", "set_label", {"actor": a, "label": name})
    ue.call("Scene", "set_actor_folder", {"actor": a, "folder_path": "Test"})
    return a

Y = 4000.0          # runway line, beside the main floor
# runway: 8000 cm long, 800 wide, top surface at z = 0
box("TestRunway", (0, Y, -25), (0, 0, 0), (80, 8, 0.5))

# vertical loop centred at x = 1000, radius 600 cm, 32 segments of the inner surface
R, N, T = 600.0, 32, 20.0
seg_len = 2 * math.pi * (R + T / 2) / N * 1.15        # 15 % overlap hides seams
cx, cz = 1000.0, R
for i in range(1, N):                                  # i = 0 is the runway itself
    a = 2 * math.pi * i / N                            # 0 at the bottom, counter-clockwise seen from -Y
    # point on the circle (bottom = angle 0), segment centre pushed outward by T/2
    px = cx + (R + T / 2) * math.sin(a)
    pz = cz - (R + T / 2) * math.cos(a)
    pitch = math.degrees(a)                            # tangent rotates with the angle
    box(f"TestLoop_{i:02d}", (px, Y, pz), (pitch, 0, 0), (seg_len / 100, 6, T / 100))

# wall for wall-running: 3000 long, 800 high, standing along the runway at y = Y + 450
box("TestWall", (-2500, Y + 450, 400), (0, 0, 0), (30, 0.4, 8))

must(ue.call("Asset", "save_assets", {"asset_paths": []}), "save")
