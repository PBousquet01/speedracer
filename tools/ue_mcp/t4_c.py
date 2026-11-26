import json, ue
from ue import must, ref
imc = ref("/Game/Game/Input/IMC_Runner.IMC_Runner")
def m(key):
    return {"triggers": [], "modifiers": [], "action": {"refPath": "/Game/Game/Input/IA_Spin.IA_Spin"}, "key": key,
            "settingBehavior": "InheritSettingsFromAction", "playerMappableKeySettings": "None"}
must(ue.call("Obj", "set_properties", {"instance": imc, "values": json.dumps(
    {"DefaultKeyMappings": {"mappings": [m("LeftShift"), m("Gamepad_FaceButton_Right")]}})}), "mappings")
print(must(ue.call("Obj", "get_properties", {"instance": imc, "properties": ["DefaultKeyMappings"]}), "check", show=600))
print(ue.call("Obj", "get_properties", {"instance": ref("/Game/Game/Input/IA_Spin.IA_Spin"), "properties": ["ValueType"]})[0])
must(ue.call("Asset", "save_assets", {"asset_paths": ["/Game/Game/Input/IA_Spin", "/Game/Game/Input/IMC_Runner"]}), "save")
