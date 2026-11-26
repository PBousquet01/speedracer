import ue, dsl
from ue import must, ref
B = ref("/Game/Game/Abilities/BP_AbilityBase.BP_AbilityBase")
P = "/Game/Game/Abilities/BP_AbilityBase.BP_AbilityBase"
dsl.write(P + ":TryActivate", r'''
(fn TryActivate ()
  (if (and (not (Variables|Ability|GetIsActive)) (CallFunction|CanActivate))
    (Variables|Ability|SetIsActive true)
    (CallFunction|OnActivated)
    (return true))
  (return false))
''')
dsl.write(P + ":End", r'''
(fn End ()
  (if (Variables|Ability|GetIsActive)
    (Variables|Ability|SetIsActive false)
    (CallFunction|OnEnded)))
''')
dsl.write(P + ":TickAbility", r'''
(fn TickAbility (DeltaSeconds)
  (if (Variables|Ability|GetIsActive)
    (CallFunction|OnTick :DeltaSeconds DeltaSeconds)))
''')
dsl.write(P + ":CanActivate", r'''
(fn CanActivate ()
  (return true))
''')
for g in ["Initialize", "TryActivate", "End", "TickAbility", "CanActivate"]:
    nodes = must(ue.call("BP", "find_nodes", {"graph": ref(P + ":" + g), "title": ""}), "n", show=0)
    must(ue.call("BP", "arrange_nodes", {"nodes": nodes}), "arrange " + g, show=0)
must(ue.call("BP", "compile_blueprint", {"blueprint": B, "warnings_as_errors": True}), "compile")

