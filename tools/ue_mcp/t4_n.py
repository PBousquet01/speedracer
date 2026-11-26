"""Runner: SpinBallAbility var, grant on BeginPlay, IMC_Runner on possession, IA_Spin -> ability."""
import ue, dsl
from ue import must, ref
RC = ref("/Game/Game/Core/BP_RunnerCharacter.BP_RunnerCharacter")
P = "/Game/Game/Core/BP_RunnerCharacter.BP_RunnerCharacter"
must(ue.call("BP", "add_object_variable", {"blueprint": RC, "name": "SpinBallAbility", "object_class": ref("/Game/Game/Abilities/BP_AbilityBase.BP_AbilityBase_C")}), "var")
must(ue.call("BP", "set_variable_category", {"blueprint": RC, "variable_name": "SpinBallAbility", "category": "Abilities"}), "cat")
must(ue.call("BP", "compile_blueprint", {"blueprint": RC}), "compile")

dsl.write(P + ":EventGraph", r'''
(event EventBeginPlay
  (bind created (Game|ConstructObjectfromClass :Class "/Game/Game/Abilities/BP_Ability_SpinBall.BP_Ability_SpinBall_C" :self self))
  (bind spinBall (Utilities|Casting|CastToBP_AbilityBase :Object created)
    (:then
      (Variables|Abilities|SetSpinBallAbility spinBall)
      (Class|ACAbilitySystem|GrantAbility :self (Variables|Default|GetAbilitySystem) :Ability spinBall))
    (:CastFailed
      (Development|PrintString "BP_RunnerCharacter: could not create the spin ball ability"))))

(event EventPossessed (NewController)
  (bind playerController (Utilities|Casting|CastToPlayerController :Object NewController)
    (:then
      (Input|AddMappingContext
        :self (PlayerController|LocalPlayerSubsystems|GetEnhancedInputLocalPlayerSubsystem :PlayerController playerController)
        :MappingContext "/Game/Game/Input/IMC_Runner.IMC_Runner"
        :Priority 1))
    (:CastFailed)))

(Input|EnhancedActionEvents|IA_Spin
  (:Started
    (Class|BPAbilityBase|TryActivate :self (Variables|Abilities|GetSpinBallAbility)))
  (:Completed
    (Class|BPAbilityBase|End :self (Variables|Abilities|GetSpinBallAbility))))
''', clear_first=False)
nodes = must(ue.call("BP", "find_nodes", {"graph": ref(P + ":EventGraph"), "title": ""}), "n", show=0)
must(ue.call("BP", "arrange_nodes", {"nodes": nodes}), "arrange", show=0)
must(ue.call("BP", "compile_blueprint", {"blueprint": RC, "warnings_as_errors": True}), "compile")
must(ue.call("Asset", "save_assets", {"asset_paths": []}), "save")
