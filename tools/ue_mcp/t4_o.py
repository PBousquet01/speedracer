import json, ue, dsl
from ue import must, ref
RC = ref("/Game/Game/Core/BP_RunnerCharacter.BP_RunnerCharacter")
P = "/Game/Game/Core/BP_RunnerCharacter.BP_RunnerCharacter"
G = ref(P + ":EventGraph")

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
''', clear_first=False)

def node(type_id, x, y):
    r = must(ue.call("BP", "create_node", {"graph": G, "type_id": type_id, "pos": {"X": x, "Y": y}}), type_id, show=0)
    n = r["node"] if isinstance(r, dict) and "node" in r else r
    return must(ue.call("BP", "get_node_infos", {"nodes": [n]}), "info", show=0)[0]

def pin(info, name, out):
    pins = info["output_pins" if out else "input_pins"]
    return next(p["pin_id"] for p in pins if p["name"] == name)

def link(a, b):
    must(ue.call("BP", "connect_pins", {"source": a, "dest": b}), "link", show=0)

ev = node("Input|EnhancedActionEvents|IA_Spin", 0, 1200)
get1 = node("Variables|Abilities|GetSpinBallAbility", 250, 1350)
act = node("Class|BPAbilityBase|TryActivate", 500, 1150)
get2 = node("Variables|Abilities|GetSpinBallAbility", 250, 1550)
end = node("Class|BPAbilityBase|End", 500, 1450)
link(pin(ev, "Started", True), pin(act, "execute", False))
link(pin(get1, "SpinBallAbility", True), pin(act, "self", False))
link(pin(ev, "Completed", True), pin(end, "execute", False))
link(pin(get2, "SpinBallAbility", True), pin(end, "self", False))

nodes = must(ue.call("BP", "find_nodes", {"graph": G, "title": ""}), "n", show=0)
must(ue.call("BP", "arrange_nodes", {"nodes": nodes}), "arrange", show=0)
must(ue.call("BP", "compile_blueprint", {"blueprint": RC, "warnings_as_errors": True}), "compile")
must(ue.call("Asset", "save_assets", {"asset_paths": []}), "save")
