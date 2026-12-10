"""Creates BP_LaunchRamp (Game/World): an invisible trigger placed at the lip of a jump ramp.

Any engine Character that enters it is launched with an exact velocity:
  direction = the actor's forward axis tilted up by LaunchAngleDeg,  speed = LaunchSpeed.
Fixed values on purpose: the landing point no longer depends on how much speed the curved ramp ate, so a planner
(plan_crest_jumps.py) can aim every jump at the far side of a hill. Same pattern as BP_BoostPad / BP_Spring
(depends only on the engine Character class, wired through worldkit.wire_overlap).

Run once from tools/ue_mcp: python build_launch_ramp.py   (on a fresh project: delete the asset first to rebuild it)
"""
import json, ue, worldkit as wk
from ue import must

W = "/Game/Game/World"
P = W + "/BP_LaunchRamp.BP_LaunchRamp"
DEFAULTS = {"LaunchSpeed": 5500.0, "LaunchAngleDeg": 20.0}

must(ue.call("Asset", "save_assets", {"asset_paths": []}), "save before")
B = wk.create_actor_bp(W, "BP_LaunchRamp")
trig = wk.add_component(B, "/Script/Engine.BoxComponent", "Trigger", {
    "BoxExtent": {"X": 100, "Y": 1200, "Z": 200}, "RelativeLocation": {"X": 0, "Y": 0, "Z": 200}})
wk.add_component(B, "/Script/Engine.ArrowComponent", "LaunchDirection", {"ArrowSize": 4.0})   # editor-only: shows the aim
wk.add_float(B, "LaunchSpeed", DEFAULTS["LaunchSpeed"], "LaunchRamp")
wk.add_float(B, "LaunchAngleDeg", DEFAULTS["LaunchAngleDeg"], "LaunchRamp")
must(ue.call("BP", "compile_blueprint", {"blueprint": B}), "compile", show=0)
must(ue.call("Obj", "set_properties", {"instance": B, "values": json.dumps(DEFAULTS)}), "defaults")
wk.wire_overlap(P, trig, r'''
(fn HandleOverlap (OtherActor)
  (bind character (Utilities|Casting|CastToCharacter :Object OtherActor)
    (:then
      (Character|LaunchCharacter :self character
        :LaunchVelocity (* (Math|Vector|GetForwardVector
                             :InRot (Math|Rotator|MakeRotator :Pitch (Variables|LaunchRamp|GetLaunchAngleDeg)
                                                              :Yaw (.yaw (Transformation|GetActorRotation :self self))))
                           (Variables|LaunchRamp|GetLaunchSpeed))
        :bXYOverride true :bZOverride true))
    (:CastFailed)))
''')
must(ue.call("Asset", "save_assets", {"asset_paths": []}), "save after")
