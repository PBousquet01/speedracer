import json, ue
from ue import must, ref
P = "/Game/Game/Core/BP_RunnerCharacter.BP_RunnerCharacter"
ball = ref(P + "_C:SpinBallVisual_GEN_VARIABLE")
print(ue.call("Obj", "set_properties", {"instance": ball, "values": json.dumps({"BodyInstance": {"collisionEnabled": "NoCollision"}})}))
print(ue.call("Obj", "get_properties", {"instance": ball, "properties": ["BodyInstance"]})[0][:250])
cmc = ref("/Game/Game/Core/BP_RunnerCharacter.Default__BP_RunnerCharacter_C:CharMoveComp")
props = ue.call("Obj", "get_properties", {"instance": cmc, "properties": ["NavAgentProps", "CrouchedHalfHeight"]})[0]
print(props[:500])
nav = json.loads(json.loads(props)["returnValue"])["NavAgentProps"]
nav["bCanCrouch"] = True
must(ue.call("Obj", "set_properties", {"instance": cmc, "values": json.dumps({"NavAgentProps": nav, "CrouchedHalfHeight": 45.0})}), "crouch")
print(ue.call("Obj", "get_properties", {"instance": cmc, "properties": ["NavAgentProps", "CrouchedHalfHeight"]})[0][:500])
must(ue.call("BP", "compile_blueprint", {"blueprint": ref(P)}), "compile")
