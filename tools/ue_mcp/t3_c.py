import ue, dsl
from ue import must, ref
P = "/Game/Game/Movement/AC_SurfaceAlignment.AC_SurfaceAlignment"

dsl.write(P + ":ComputeTargetGravityDirection", r'''
(fn ComputeTargetGravityDirection ()
  (bind move (Variables|Surface|GetCharacterMovement))
  (bind profile (Variables|Surface|GetSurfaceProfile))
  (bind worldDown (Math|Vector|MakeVector :X 0.0 :Y 0.0 :Z -1.0))
  (if (not (Movement|IsMovingonGround :self move))
    (return worldDown))
  (bind (blocking walkable lineTrace floorDist lineDist floorHit)
    (Utilities|Struct|BreakFindFloorResult (Class|CharacterMovementComponent|GetCurrentFloor :self move)))
  (bind (hBlock hOverlap hTime hDist hLoc hImpactPoint hNormal floorNormal)
    (Collision|BreakHitResult floorHit))
  (bind isSteep (< (Math|Vector|DotProduct floorNormal (Math|Vector|MakeVector :X 0.0 :Y 0.0 :Z 1.0))
                   (Math|Trig|Cos(Degrees) (Class|PDASurfaceAlignmentProfile|GetSteepSurfaceAngle :self profile))))
  (bind isTooSlow (< (Math|Vector|VectorLength (Class|MovementComponent|GetVelocity :self move))
                     (Class|PDASurfaceAlignmentProfile|GetMinWallRunSpeed :self profile)))
  (if (and isSteep isTooSlow)
    (return worldDown))
  (return (Math|Vector|NegateVector floorNormal)))
''')

dsl.write(P + ":UpdateGravityDirection", r'''
(fn UpdateGravityDirection (DeltaSeconds)
  (bind move (Variables|Surface|GetCharacterMovement))
  (bind target (CallFunction|ComputeTargetGravityDirection))
  (if (Movement|IsMovingonGround :self move)
    (Pawn|Components|CharacterMovement|SetGravityDirection :self move :GravityDir target)
    (else
      (bind blended (Math|Interpolation|VInterpTo
        :Current (Pawn|Components|CharacterMovement|GetGravityDirection :self move)
        :Target target
        :DeltaTime DeltaSeconds
        :InterpSpeed (Class|PDASurfaceAlignmentProfile|GetAirRealignSpeed :self (Variables|Surface|GetSurfaceProfile))))
      (Pawn|Components|CharacterMovement|SetGravityDirection :self move :GravityDir (Math|Vector|Normalize blended)))))
''')

dsl.clear(P + ":EventGraph", keep_entry=False)
dsl.write(P + ":EventGraph", r'''
(event EventBeginPlay
  (Utilities|IsValid (Variables|Surface|GetSurfaceProfile)
    (:"Is Valid"
      (bind ownerCharacter (Utilities|Casting|CastToCharacter :Object (Components|GetOwner))
        (:then
          (Variables|Surface|SetCharacterMovement (Class|Character|GetCharacterMovement :self ownerCharacter)))
        (:CastFailed
          (Development|PrintString "AC_SurfaceAlignment: owner is not a Character")
          (Components|Tick|SetComponentTickEnabled :bEnabled false))))
    (:"Is Not Valid"
      (Development|PrintString "AC_SurfaceAlignment: no SurfaceProfile assigned")
      (Components|Tick|SetComponentTickEnabled :bEnabled false))))

(event EventTick (DeltaSeconds)
  (CallFunction|UpdateGravityDirection :DeltaSeconds DeltaSeconds))
''', clear_first=False)

for g in ["EventGraph", "ComputeTargetGravityDirection", "UpdateGravityDirection"]:
    nodes = must(ue.call("BP", "find_nodes", {"graph": ref(P + ":" + g), "title": ""}), "nodes " + g, show=0)
    must(ue.call("BP", "arrange_nodes", {"nodes": nodes}), "arrange " + g, show=0)
must(ue.call("BP", "compile_blueprint", {"blueprint": ref(P), "warnings_as_errors": True}), "compile")
