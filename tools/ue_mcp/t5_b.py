"""AC_SpeedCamera graphs + add to runner."""
import json, ue, dsl
from ue import must, ref
P = "/Game/Game/Camera/AC_SpeedCamera.AC_SpeedCamera"

dsl.write(P + ":GetSpeedAlpha", r'''
(fn GetSpeedAlpha ()
  (bind profile (Variables|Camera|GetCameraProfile))
  (return (Math|Float|MapRangeClamped
    :Value (Math|Vector|VectorLength (Transformation|GetVelocity :self (Components|GetOwner)))
    :InRangeA (Class|PDASpeedCameraProfile|GetSpeedforMinEffect :self profile)
    :InRangeB (Class|PDASpeedCameraProfile|GetSpeedforMaxEffect :self profile)
    :OutRangeA 0.0
    :OutRangeB 1.0)))
''')

dsl.write(P + ":UpdateCamera", r'''
(fn UpdateCamera (DeltaSeconds)
  (bind profile (Variables|Camera|GetCameraProfile))
  (bind alpha (CallFunction|GetSpeedAlpha))
  (bind interpSpeed (Class|PDASpeedCameraProfile|GetInterpSpeed :self profile))
  (bind arm (Variables|Camera|GetSpringArm))
  (bind camera (Variables|Camera|GetCamera))
  (bind targetArm (Math|Float|Lerp
    :A (Class|PDASpeedCameraProfile|GetArmLengthatMin :self profile)
    :B (Class|PDASpeedCameraProfile|GetArmLengthatMax :self profile)
    :Alpha alpha))
  (Class|SpringArmComponent|SetTargetArmLength :self arm
    :TargetArmLength (Math|Interpolation|FInterpTo
      :Current (Class|SpringArmComponent|GetTargetArmLength :self arm) :Target targetArm
      :DeltaTime DeltaSeconds :InterpSpeed interpSpeed))
  (bind targetFov (Math|Float|Lerp
    :A (Class|PDASpeedCameraProfile|GetFieldOfViewatMin :self profile)
    :B (Class|PDASpeedCameraProfile|GetFieldOfViewatMax :self profile)
    :Alpha alpha))
  (Class|CameraComponent|SetFieldOfView :self camera
    :FieldOfView (Math|Interpolation|FInterpTo
      :Current (Class|CameraComponent|GetFieldOfView :self camera) :Target targetFov
      :DeltaTime DeltaSeconds :InterpSpeed interpSpeed)))
''')

dsl.clear(P + ":EventGraph", keep_entry=False)
dsl.write(P + ":EventGraph", r'''
(event EventBeginPlay
  (bind owner (Components|GetOwner))
  (Variables|Camera|SetSpringArm (Utilities|Casting|CastToSpringArmComponent
      :Object (Actor|GetComponentbyClass :self owner :ComponentClass "/Script/Engine.SpringArmComponent")))
  (Variables|Camera|SetCamera (Utilities|Casting|CastToCameraComponent
      :Object (Actor|GetComponentbyClass :self owner :ComponentClass "/Script/Engine.CameraComponent")))
  (if (and (and (Utilities|IsValid (Variables|Camera|GetCameraProfile)) (Utilities|IsValid (Variables|Camera|GetSpringArm)))
           (Utilities|IsValid (Variables|Camera|GetCamera)))
    (else
      (Development|PrintString "AC_SpeedCamera: needs a CameraProfile, a SpringArm and a Camera on the owner")
      (Components|Tick|SetComponentTickEnabled :bEnabled false))))

(event EventTick (DeltaSeconds)
  (CallFunction|UpdateCamera :DeltaSeconds DeltaSeconds))
''', clear_first=False)
for g in ["GetSpeedAlpha", "UpdateCamera", "EventGraph"]:
    nodes = must(ue.call("BP", "find_nodes", {"graph": ref(P + ":" + g), "title": ""}), "n", show=0)
    must(ue.call("BP", "arrange_nodes", {"nodes": nodes}), "arrange " + g, show=0)
must(ue.call("BP", "compile_blueprint", {"blueprint": ref(P), "warnings_as_errors": True}), "compile")

RC = ref("/Game/Game/Core/BP_RunnerCharacter.BP_RunnerCharacter")
comp = must(ue.call("Actor", "add_component", {"owner": RC, "component_type": ref(P + "_C"), "name": "SpeedCamera"}), "add comp")
must(ue.call("Obj", "set_properties", {"instance": comp, "values": json.dumps({"CameraProfile": "/Game/Game/Data/DA_SpeedCamera_Default.DA_SpeedCamera_Default"})}), "profile")
must(ue.call("BP", "compile_blueprint", {"blueprint": RC, "warnings_as_errors": True}), "compile runner")
must(ue.call("Asset", "save_assets", {"asset_paths": []}), "save")

