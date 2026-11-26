import ue, dsl
from ue import must, ref
P = "/Game/Game/Abilities/AC_AbilitySystem.AC_AbilitySystem"
dsl.write(P + ":GrantAbility", r'''
(fn GrantAbility (Ability)
  (Utilities|IsValid Ability
    (:"Is Valid"
      (bind ownerCharacter (Utilities|Casting|CastToCharacter :Object (Components|GetOwner))
        (:then
          (Class|BPAbilityBase|Initialize :self Ability :InOwner ownerCharacter)
          (Utilities|Array|AddUnique :TargetArray (Variables|Ability|GetAbilities) :NewItem Ability))
        (:CastFailed
          (Development|PrintString "AC_AbilitySystem: owner is not a Character"))))
    (:"Is Not Valid"
      (Development|PrintString "AC_AbilitySystem: GrantAbility called with no ability"))))
''')
dsl.clear(P + ":EventGraph", keep_entry=False)
dsl.write(P + ":EventGraph", r'''
(event EventTick (DeltaSeconds)
  (for ability (Variables|Ability|GetAbilities)
    (Class|BPAbilityBase|TickAbility :self ability :DeltaSeconds DeltaSeconds)))
''', clear_first=False)
for g in ["GrantAbility", "EventGraph"]:
    nodes = must(ue.call("BP", "find_nodes", {"graph": ref(P + ":" + g), "title": ""}), "n", show=0)
    must(ue.call("BP", "arrange_nodes", {"nodes": nodes}), "arrange " + g, show=0)
must(ue.call("BP", "compile_blueprint", {"blueprint": ref(P), "warnings_as_errors": True}), "compile")
