"""PDA_SpeedCameraProfile + DA_SpeedCamera_Default + AC_SpeedCamera skeleton."""
import json, ue
from ue import must, ref
must(ue.call("Asset", "create_folder", {"path": "/Game/Game/Camera"}), "folder")
PDA = must(ue.call("BP", "create", {"folder_path": "/Game/Game/Camera", "asset_name": "PDA_SpeedCameraProfile",
           "asset_type": ref("/Script/Engine.PrimaryDataAsset")}), "PDA")
FIELDS = [("SpeedForMinEffect", 600.0), ("SpeedForMaxEffect", 4000.0),
          ("ArmLengthAtMin", 400.0), ("ArmLengthAtMax", 650.0),
          ("FieldOfViewAtMin", 90.0), ("FieldOfViewAtMax", 110.0),
          ("InterpSpeed", 3.0)]
for name, _ in FIELDS:
    must(ue.call("BP", "add_variable", {"blueprint": PDA, "name": name, "type_name": "float"}), "var " + name)
    must(ue.call("BP", "set_variable_category", {"blueprint": PDA, "variable_name": name, "category": "Camera"}), "cat")
    must(ue.call("BP", "set_variable_instance_editable", {"blueprint": PDA, "variable_name": name, "instance_editable": True}), "edit")
must(ue.call("BP", "compile_blueprint", {"blueprint": PDA, "warnings_as_errors": True}), "compile PDA")
vals = json.dumps(dict(FIELDS))
must(ue.call("Obj", "set_properties", {"instance": PDA, "values": vals}), "defaults")
DA = must(ue.call("DA", "create", {"folder_path": "/Game/Game/Data", "asset_name": "DA_SpeedCamera_Default",
          "asset_type": ref("/Game/Game/Camera/PDA_SpeedCameraProfile.PDA_SpeedCameraProfile_C")}), "DA")
must(ue.call("Obj", "set_properties", {"instance": DA, "values": vals}), "DA values")

AC = must(ue.call("BP", "create", {"folder_path": "/Game/Game/Camera", "asset_name": "AC_SpeedCamera",
          "asset_type": ref("/Script/Engine.ActorComponent")}), "AC")
must(ue.call("BP", "add_object_variable", {"blueprint": AC, "name": "CameraProfile", "object_class": ref("/Game/Game/Camera/PDA_SpeedCameraProfile.PDA_SpeedCameraProfile_C")}), "var")
must(ue.call("BP", "set_variable_instance_editable", {"blueprint": AC, "variable_name": "CameraProfile", "instance_editable": True}), "edit")
must(ue.call("BP", "add_object_variable", {"blueprint": AC, "name": "SpringArm", "object_class": ref("/Script/Engine.SpringArmComponent")}), "var")
must(ue.call("BP", "add_object_variable", {"blueprint": AC, "name": "Camera", "object_class": ref("/Script/Engine.CameraComponent")}), "var")
for v in ("CameraProfile", "SpringArm", "Camera"):
    must(ue.call("BP", "set_variable_category", {"blueprint": AC, "variable_name": v, "category": "Camera"}), "cat")
g = must(ue.call("BP", "add_function_graph", {"blueprint": AC, "graph_name": "GetSpeedAlpha"}), "fn")
must(ue.call("BP", "add_function_param", {"graph": g, "param_name": "Alpha", "param_type": "float", "input_param": False}), "out")
g = must(ue.call("BP", "add_function_graph", {"blueprint": AC, "graph_name": "UpdateCamera"}), "fn")
must(ue.call("BP", "add_function_param", {"graph": g, "param_name": "DeltaSeconds", "param_type": "float", "input_param": True}), "in")
must(ue.call("BP", "compile_blueprint", {"blueprint": AC}), "compile AC")
G = ref("/Game/Game/Camera/AC_SpeedCamera.AC_SpeedCamera:EventGraph")
for f in ["MapRangeClamped", "Math|Float|Lerp", "FInterpTo", "SpringArmComponent|SetTargetArmLength", "SpringArmComponent|GetTargetArmLength",
          "CameraComponent|SetFieldOfView", "CameraComponent|GetFieldOfView", "CastToSpringArmComponent", "CastToCameraComponent", "Variables|Camera", "PDASpeedCameraProfile|Get"]:
    print(f, "=>", ue.call("BP", "find_node_types", {"graph": G, "type_id_filter": f, "context_pins": []})[0][:420])
