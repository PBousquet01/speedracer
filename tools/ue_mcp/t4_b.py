import json, ue
from ue import must, ref
must(ue.call("Asset", "create_folder", {"path": "/Game/Game/Input"}), "folder")
ia = must(ue.call("DA", "create", {"folder_path": "/Game/Game/Input", "asset_name": "IA_Spin",
          "asset_type": ref("/Script/EnhancedInput.InputAction")}), "IA_Spin")
imc = must(ue.call("DA", "create", {"folder_path": "/Game/Game/Input", "asset_name": "IMC_Runner",
          "asset_type": ref("/Script/EnhancedInput.InputMappingContext")}), "IMC_Runner")
props = json.loads(must(ue.call("Obj", "list_properties", {"instance": imc}), "imc props", show=0))
print(list(props.keys()))
for k in props:
    if "mapping" in k.lower():
        print(k, json.dumps(props[k])[:1500])
