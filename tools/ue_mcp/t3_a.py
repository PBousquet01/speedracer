"""Fix: slope acceleration uses WORLD gravity (so loops cost speed going up)."""
import ue, dsl
from ue import must, ref
P = "/Game/Game/Movement/AC_MomentumMovement.AC_MomentumMovement"
dsl.write(P + ":ApplySlopeAcceleration", r'''
(fn ApplySlopeAcceleration (DeltaSeconds)
  (bind move (Variables|Movement|GetCharacterMovement))
  (bind (blocking walkable lineTrace floorDist lineDist floorHit)
    (Utilities|Struct|BreakFindFloorResult (Class|CharacterMovementComponent|GetCurrentFloor :self move)))
  (bind (hBlock hOverlap hTime hDist hLoc hImpactPoint hNormal floorNormal)
    (Collision|BreakHitResult floorHit))
  (bind worldGravity (Math|Vector|MakeVector :X 0.0 :Y 0.0 :Z (Components|Movement|GetGravityZ :self move)))
  (bind alongFloor (Math|Vector|ProjectVectorontoPlane worldGravity floorNormal))
  (bind multiplier (Class|PDAMovementProfile|GetSlopeGravityMultiplier :self (Variables|Movement|GetMovementProfile)))
  (Pawn|Components|CharacterMovement|AddImpulse :self move
    :Impulse (* alongFloor (* multiplier DeltaSeconds))
    :bVelocityChange true))
''')
nodes = must(ue.call("BP", "find_nodes", {"graph": ref(P + ":ApplySlopeAcceleration"), "title": ""}), "nodes", show=0)
must(ue.call("BP", "arrange_nodes", {"nodes": nodes}), "arrange", show=0)
must(ue.call("BP", "compile_blueprint", {"blueprint": ref(P), "warnings_as_errors": True}), "compile")
