"""BP_Ability_SpinBall graphs."""
import ue, dsl
from ue import must, ref
P = "/Game/Game/Abilities/BP_Ability_SpinBall.BP_Ability_SpinBall"
MM_CLASS = "/Game/Game/Movement/AC_MomentumMovement.AC_MomentumMovement_C"

dsl.write(P + ":CanActivate", r'''
(fn CanActivate ()
  (bind owner (Variables|Ability|GetOwnerCharacter))
  (bind speed (Math|Vector|VectorLength (Transformation|GetVelocity :self owner)))
  (bind minSpeed (Class|PDASpinBallConfig|GetMinRollSpeed :self (Variables|SpinBall|GetConfig)))
  (return (and (Movement|IsMovingonGround :self (Class|Character|GetCharacterMovement :self owner))
               (>= speed minSpeed))))
''')

dsl.clear(P + ":EventGraph", keep_entry=False)
dsl.write(P + ":EventGraph", r'''
(event EventOnActivated
  (bind owner (Variables|Ability|GetOwnerCharacter))
  (bind momentum (Utilities|Casting|CastToAC_MomentumMovement
                   :Object (Actor|GetComponentbyClass :self owner :ComponentClass "''' + MM_CLASS + r'''"))
    (:then
      (Variables|SpinBall|SetMomentumMovement momentum)
      (Variables|SpinBall|SetPreviousProfile (Class|ACMomentumMovement|GetMovementProfile :self momentum))
      (Class|ACMomentumMovement|SwitchMovementProfile :self momentum
        :NewProfile (Class|PDASpinBallConfig|GetRollingProfile :self (Variables|SpinBall|GetConfig)))
      (Character|Crouch :self owner)
      (Rendering|SetVisibility :self (Class|Character|GetMesh :self owner) :bNewVisibility false)
      (bind ball (Utilities|Casting|CastToSceneComponent
                   :Object (Utilities|Array|Get(acopy)
                             (Actor|GetComponentsbyTag :self owner :ComponentClass "/Script/Engine.SceneComponent" :Tag "SpinBallVisual") 0))
        (:then
          (Variables|SpinBall|SetBallVisual ball)
          (Rendering|SetVisibility :self ball :bNewVisibility true))
        (:CastFailed
          (Development|PrintString "BP_Ability_SpinBall: owner has no component tagged SpinBallVisual"))))
    (:CastFailed
      (Development|PrintString "BP_Ability_SpinBall: owner has no AC_MomentumMovement"))))

(event EventOnEnded
  (bind owner (Variables|Ability|GetOwnerCharacter))
  (Utilities|IsValid (Variables|SpinBall|GetMomentumMovement)
    (:"Is Valid"
      (Class|ACMomentumMovement|SwitchMovementProfile :self (Variables|SpinBall|GetMomentumMovement)
        :NewProfile (Variables|SpinBall|GetPreviousProfile))
      (Character|UnCrouch :self owner)
      (Rendering|SetVisibility :self (Class|Character|GetMesh :self owner) :bNewVisibility true)
      (Utilities|IsValid (Variables|SpinBall|GetBallVisual)
        (:"Is Valid"
          (Rendering|SetVisibility :self (Variables|SpinBall|GetBallVisual) :bNewVisibility false))
        (:"Is Not Valid")))
    (:"Is Not Valid")))

(event EventOnTick (DeltaSeconds)
  (bind owner (Variables|Ability|GetOwnerCharacter))
  (bind config (Variables|SpinBall|GetConfig))
  (bind speed (Math|Vector|VectorLength (Transformation|GetVelocity :self owner)))
  (if (< speed (Class|PDASpinBallConfig|GetMinRollSpeed :self config))
    (CallFunction|End)
    (else
      (Utilities|IsValid (Variables|SpinBall|GetBallVisual)
        (:"Is Valid"
          (Transformation|AddLocalRotation :self (Variables|SpinBall|GetBallVisual)
            :DeltaRotation (Math|Rotator|MakeRotator :Roll 0.0 :Yaw 0.0
              :Pitch (* -57.2958 (/ (* speed DeltaSeconds) (Class|PDASpinBallConfig|GetBallRadius :self config))))))
        (:"Is Not Valid")))))
''', clear_first=False)

for g in ["CanActivate", "EventGraph"]:
    nodes = must(ue.call("BP", "find_nodes", {"graph": ref(P + ":" + g), "title": ""}), "n", show=0)
    must(ue.call("BP", "arrange_nodes", {"nodes": nodes}), "arrange " + g, show=0)
must(ue.call("BP", "compile_blueprint", {"blueprint": ref(P), "warnings_as_errors": True}), "compile")
must(ue.call("Asset", "save_assets", {"asset_paths": []}), "save")
