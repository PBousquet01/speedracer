import json, ue
from ue import must, ref
RC = ref("/Game/Game/Core/BP_RunnerCharacter.BP_RunnerCharacter")
P = "/Game/Game/Core/BP_RunnerCharacter.BP_RunnerCharacter"

must(ue.call("Actor", "add_component", {"owner": RC, "component_type": ref("/Game/Game/Abilities/AC_AbilitySystem.AC_AbilitySystem_C"), "name": "AbilitySystem"}), "AbilitySystem")
ball = must(ue.call("Actor", "add_component", {"owner": RC, "component_type": ref("/Script/Engine.StaticMeshComponent"), "name": "SpinBallVisual"}), "SpinBallVisual")
must(ue.call("Obj", "set_properties", {"instance": ball, "values": json.dumps({
    "StaticMesh": "/Engine/BasicShapes/Sphere.Sphere",
    "RelativeScale3D": {"X": 0.9, "Y": 0.9, "Z": 0.9},
    "bVisible": False,
    "CollisionProfileName": "NoCollision",
    "ComponentTags": ["SpinBallVisual"]})}), "ball props")
print(ue.call("Obj", "get_properties", {"instance": ball, "properties": ["StaticMesh", "bVisible", "ComponentTags", "CollisionProfileName"]})[0][:400])

comps = must(ue.call("Actor", "get_components", {"actor": must(ue.call("BP", "get_default_object", {"blueprint": RC}), "cdo", show=0),
             "component_type": ref("/Script/Engine.CharacterMovementComponent")}), "cmc", show=0)
print(comps)
must(ue.call("BP", "add_object_variable", {"blueprint": RC, "name": "SpinBallAbility", "object_class": ref("/Game/Game/Abilities/BP_AbilityBase.BP_AbilityBase_C")}), "var")
must(ue.call("BP", "set_variable_category", {"blueprint": RC, "variable_name": "SpinBallAbility", "category": "Abilities"}), "cat")
must(ue.call("BP", "compile_blueprint", {"blueprint": RC}), "compile")
G = ref(P + ":EventGraph")
for f in ["IA_Spin", "ConstructObject", "EventPossessed", "GetEnhancedInputLocalPlayerSubsystem", "Input|AddMappingContext", "AbilitySystem", "ACAbilitySystem|Grant", "BPAbilityBase|TryActivate", "BPAbilityBase|End"]:
    print(f, "=>", ue.call("BP", "find_node_types", {"graph": G, "type_id_filter": f, "context_pins": []})[0][:400])
