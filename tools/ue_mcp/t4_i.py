import json, ue
from ue import must, ref
S = ref("/Game/Game/Abilities/BP_Ability_SpinBall.BP_Ability_SpinBall")
P = "/Game/Game/Abilities/BP_Ability_SpinBall.BP_Ability_SpinBall"
must(ue.call("BP", "compile_blueprint", {"blueprint": S}), "compile")
must(ue.call("Obj", "set_properties", {"instance": S, "values": json.dumps({"Config": "/Game/Game/Data/DA_SpinBall_Default.DA_SpinBall_Default"})}), "default config")
G = ref(P + ":EventGraph")
for f in ["OnActivated", "OnEnded", "OnTick", "Crouch", "UnCrouch", "Character|GetMesh", "Rendering|SetVisibility", "GetComponentsbyTag", "Array|Get", "AddLocalRotation",
          "MakeRotator", "CastToAC_MomentumMovement", "ACMomentumMovement|", "PDASpinBallConfig|Get", "Actor|GetVelocity", "Variables|SpinBall",
          "Variables|Ability", "Class|BPAbilityBase|End"]:
    print(f, "=>", ue.call("BP", "find_node_types", {"graph": G, "type_id_filter": f, "context_pins": []})[0][:500])
