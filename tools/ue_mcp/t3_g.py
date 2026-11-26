import ue, dsl
from ue import must, ref
P = "/Game/Game/Movement/AC_MomentumMovement.AC_MomentumMovement"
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
      (Class|CharacterMovementComponent|SetUseSeparateBrakingFriction :self move :bUseSeparateBrakingFriction true)
      (Class|CharacterMovementComponent|SetBrakingFriction :self move :BrakingFriction (Class|PDAMovementProfile|GetBrakingFriction :self profile))
      (Class|CharacterMovementComponent|SetJumpZVelocity :self move :JumpZVelocity (Class|PDAMovementProfile|GetJumpZVelocity :self profile))
      (Class|CharacterMovementComponent|SetAirControl :self move :AirControl (Class|PDAMovementProfile|GetAirControl :self profile))
      (Class|CharacterMovementComponent|SetGravityScale :self move :GravityScale (Class|PDAMovementProfile|GetGravityScale :self profile)))
    (:"Is Not Valid"
      (Development|PrintString "AC_MomentumMovement: no MovementProfile assigned"))))
''')
nodes = must(ue.call("BP", "find_nodes", {"graph": ref(P + ":ApplyMovementProfile"), "title": ""}), "nodes", show=0)
must(ue.call("BP", "arrange_nodes", {"nodes": nodes}), "arrange", show=0)
must(ue.call("BP", "compile_blueprint", {"blueprint": ref(P), "warnings_as_errors": True}), "compile")
must(ue.call("Asset", "save_assets", {"asset_paths": []}), "save")
