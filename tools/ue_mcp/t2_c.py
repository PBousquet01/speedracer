import json, ue, dsl
from ue import must, ref
P = "/Game/Game/Movement/AC_MomentumMovement.AC_MomentumMovement"
AC = ref(P)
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
    (CallFunction|ApplySlopeAcceleration :DeltaSeconds DeltaSeconds))
  (CallFunction|ClampToTopSpeed))
''', clear_first=False)

for g in ["EventGraph", "ApplyMovementProfile", "ApplySlopeAcceleration", "ClampToTopSpeed"]:
    nodes = must(ue.call("BP", "find_nodes", {"graph": ref(P + ":" + g), "title": ""}), "nodes " + g, show=0)
    must(ue.call("BP", "arrange_nodes", {"nodes": nodes}), "arrange " + g, show=0)
must(ue.call("BP", "compile_blueprint", {"blueprint": AC, "warnings_as_errors": True}), "compile")
must(ue.call("Asset", "save_assets", {"asset_paths": []}), "save")

