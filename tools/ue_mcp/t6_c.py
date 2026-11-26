"""BP_Spring and BP_BoostPad."""
import json, ue, worldkit as wk
from ue import must, ref
W = "/Game/Game/World"
print(ue.call("Asset", "delete", {"path": "/Game/Game/Core/BPI_Launchable"})[0])

# ---------------- spring: launches any Character along the spring's up axis
P = W + "/BP_Spring.BP_Spring"
S = wk.create_actor_bp(W, "BP_Spring")
wk.add_component(S, "/Script/Engine.StaticMeshComponent", "Visual", {
    "StaticMesh": "/Engine/BasicShapes/Cylinder.Cylinder", "RelativeScale3D": {"X": 1.0, "Y": 1.0, "Z": 0.3},
    "RelativeLocation": {"X": 0, "Y": 0, "Z": 15}})
trig = wk.add_component(S, "/Script/Engine.BoxComponent", "Trigger", {
    "BoxExtent": {"X": 60, "Y": 60, "Z": 40}, "RelativeLocation": {"X": 0, "Y": 0, "Z": 50}})
wk.add_float(S, "LaunchSpeed", 2500.0, "Spring")
must(ue.call("BP", "compile_blueprint", {"blueprint": S}), "compile", show=0)
must(ue.call("Obj", "set_properties", {"instance": S, "values": json.dumps({"LaunchSpeed": 2500.0})}), "default")
wk.wire_overlap(P, trig, r'''
(fn HandleOverlap (OtherActor)
  (bind character (Utilities|Casting|CastToCharacter :Object OtherActor)
    (:then
      (Character|LaunchCharacter :self character
        :LaunchVelocity (* (Transformation|GetActorUpVector :self self) (Variables|Spring|GetLaunchSpeed))
        :bXYOverride true :bZOverride true))
    (:CastFailed)))
''')

# ---------------- boost pad: pushes any Character along the pad's forward axis
P = W + "/BP_BoostPad.BP_BoostPad"
B = wk.create_actor_bp(W, "BP_BoostPad")
wk.add_component(B, "/Script/Engine.StaticMeshComponent", "Visual", {
    "StaticMesh": "/Engine/BasicShapes/Cube.Cube", "RelativeScale3D": {"X": 2.0, "Y": 1.5, "Z": 0.05},
    "RelativeLocation": {"X": 0, "Y": 0, "Z": 2.5}})
trig = wk.add_component(B, "/Script/Engine.BoxComponent", "Trigger", {
    "BoxExtent": {"X": 100, "Y": 75, "Z": 60}, "RelativeLocation": {"X": 0, "Y": 0, "Z": 60}})
wk.add_float(B, "BoostSpeed", 3500.0, "BoostPad")
must(ue.call("BP", "compile_blueprint", {"blueprint": B}), "compile", show=0)
must(ue.call("Obj", "set_properties", {"instance": B, "values": json.dumps({"BoostSpeed": 3500.0})}), "default")
wk.wire_overlap(P, trig, r'''
(fn HandleOverlap (OtherActor)
  (bind character (Utilities|Casting|CastToCharacter :Object OtherActor)
    (:then
      (Character|LaunchCharacter :self character
        :LaunchVelocity (* (Transformation|GetActorForwardVector :self self) (Variables|BoostPad|GetBoostSpeed))
        :bXYOverride true :bZOverride false))
    (:CastFailed)))
''')
must(ue.call("Asset", "save_assets", {"asset_paths": []}), "save")
