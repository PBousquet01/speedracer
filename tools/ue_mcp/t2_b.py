"""Task 2: AC_MomentumMovement — cache CharacterMovement, slope acceleration, top-speed cap."""
import json, ue, dsl
from ue import must, ref

P = "/Game/Game/Movement/AC_MomentumMovement.AC_MomentumMovement"
AC = ref(P)

# --- members -------------------------------------------------------------
must(ue.call("BP", "add_object_variable", {"blueprint": AC, "name": "CharacterMovement",
     "object_class": ref("/Script/Engine.CharacterMovementComponent")}), "var CharacterMovement")
must(ue.call("BP", "set_variable_category", {"blueprint": AC, "variable_name": "CharacterMovement", "category": "Movement"}), "cat")

slope = must(ue.call("BP", "add_function_graph", {"blueprint": AC, "graph_name": "ApplySlopeAcceleration"}), "fn slope")
must(ue.call("BP", "add_function_param", {"graph": slope, "param_name": "DeltaSeconds", "param_type": "float", "input_param": True}), "param")
must(ue.call("BP", "add_function_graph", {"blueprint": AC, "graph_name": "ClampToTopSpeed"}), "fn clamp")
must(ue.call("BP", "compile_blueprint", {"blueprint": AC}), "compile members")

# --- ApplyMovementProfile: now uses the cached CharacterMovement ----------
dsl.write(P + ":ApplyMovementProfile", r'''
(fn ApplyMovementProfile ()
  (bind profile (Variables|Movement|GetMovementProfile))
  (bind move (Variables|Movement|GetCharacterMovement))
  (Utilities|IsValid profile
    (:"Is Valid"
      (Class|CharacterMovementComponent|SetMaxWalkSpeed :self move :MaxWalkSpeed (Class|PDAMovementProfile|GetMaxRunSpeed :self profile))
      (Class|CharacterMovementComponent|SetMaxAcceleration :self move :MaxAcceleration (Class|PDAMovementProfile|GetAcceleration :self profile))
      (Class|CharacterMovementComponent|SetBrakingDecelerationWalking :self move :BrakingDecelerationWalking (Class|PDAMovementProfile|GetBrakingDeceleration :self profile))
      (Class|CharacterMovementComponent|SetGroundFriction :self move :GroundFriction (Class|PDAMovementProfile|GetGroundFriction :self profile))
      (Class|CharacterMovementComponent|SetJumpZVelocity :self move :JumpZVelocity (Class|PDAMovementProfile|GetJumpZVelocity :self profile))
      (Class|CharacterMovementComponent|SetAirControl :self move :AirControl (Class|PDAMovementProfile|GetAirControl :self profile))
      (Class|CharacterMovementComponent|SetGravityScale :self move :GravityScale (Class|PDAMovementProfile|GetGravityScale :self profile)))
    (:"Is Not Valid"
      (Development|PrintString "AC_MomentumMovement: no MovementProfile assigned"))))
''')

# --- ApplySlopeAcceleration: gravity along the floor speeds up / slows down
dsl.write(P + ":ApplySlopeAcceleration", r'''
(fn ApplySlopeAcceleration (DeltaSeconds)
  (bind move (Variables|Movement|GetCharacterMovement))
  (bind (blocking walkable lineTrace floorDist lineDist floorHit)
    (Utilities|Struct|BreakFindFloorResult (Class|CharacterMovementComponent|GetCurrentFloor :self move)))
  (bind (hBlock hOverlap hTime hDist hLoc hImpactPoint hNormal floorNormal)
    (Collision|BreakHitResult floorHit))
  (bind gravity (* (Pawn|Components|CharacterMovement|GetGravityDirection :self move)
                   (Math|Float|Absolute(Float) (Components|Movement|GetGravityZ :self move))))
  (bind alongFloor (Math|Vector|ProjectVectorontoPlane gravity floorNormal))
  (bind multiplier (Class|PDAMovementProfile|GetSlopeGravityMultiplier :self (Variables|Movement|GetMovementProfile)))
  (Pawn|Components|CharacterMovement|AddImpulse :self move
    :Impulse (* alongFloor (* multiplier DeltaSeconds))
    :bVelocityChange true))
''')

# --- ClampToTopSpeed: absolute safety cap, keeps physics stable ----------
dsl.write(P + ":ClampToTopSpeed", r'''
(fn ClampToTopSpeed ()
  (bind move (Variables|Movement|GetCharacterMovement))
  (bind topSpeed (Class|PDAMovementProfile|GetTopSpeed :self (Variables|Movement|GetMovementProfile)))
  (Class|MovementComponent|SetVelocity :self move
    :Velocity (Math|Vector|ClampVectorSize (Class|MovementComponent|GetVelocity :self move) 0.0 topSpeed)))
''')

# --- Event graph ----------------------------------------------------------
dsl.clear(P + ":EventGraph", keep_entry=False)
dsl.write(P + ":EventGraph", r'''
(event EventBeginPlay
  (bind ownerCharacter (Utilities|Casting|CastToCharacter :Object (Components|GetOwner))
    (:then
      (Variables|Movement|SetCharacterMovement (Class|Character|GetCharacterMovement :self ownerCharacter))
      (CallFunction|ApplyMovementProfile))
    (:CastFailed
      (Development|PrintString "AC_MomentumMovement: owner is not a Character")
      (Components|Tick|SetComponentTickEnabled :bEnabled false))))

(event EventTick (DeltaSeconds)
  (if (Movement|IsMovingonGround :self (Variables|Movement|GetCharacterMovement))
    (CallFunction|ApplySlopeAcceleration DeltaSeconds))
  (CallFunction|ClampToTopSpeed))
''', clear_first=False)

for g in ["EventGraph", "ApplyMovementProfile", "ApplySlopeAcceleration", "ClampToTopSpeed"]:
    nodes = must(ue.call("BP", "find_nodes", {"graph": ref(P + ":" + g), "title": ""}), "nodes " + g, show=0)
    must(ue.call("BP", "arrange_nodes", {"nodes": nodes}), "arrange " + g, show=0)
must(ue.call("BP", "compile_blueprint", {"blueprint": AC, "warnings_as_errors": True}), "compile")
must(ue.call("Asset", "save_assets", {"asset_paths": []}), "save")
