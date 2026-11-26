import json, ue, dsl
from ue import must, ref
MP = "/Game/Game/Movement/AC_MomentumMovement.AC_MomentumMovement"
PDA_MOVE = "/Game/Game/Movement/PDA_MovementProfile.PDA_MovementProfile_C"

# 1) AC_MomentumMovement.SetMovementProfile(NewProfile)
g = must(ue.call("BP", "add_function_graph", {"blueprint": ref(MP), "graph_name": "SetMovementProfile"}), "fn")
must(ue.call("BP", "add_object_function_param", {"graph": g, "param_name": "NewProfile", "object_class": ref(PDA_MOVE), "input_param": True}), "param")
must(ue.call("BP", "compile_blueprint", {"blueprint": ref(MP)}), "compile")
dsl.write(MP + ":SetMovementProfile", r'''
(fn SetMovementProfile (NewProfile)
  (Variables|Movement|SetMovementProfile NewProfile)
  (CallFunction|ApplyMovementProfile))
''')
nodes = must(ue.call("BP", "find_nodes", {"graph": ref(MP + ":SetMovementProfile"), "title": ""}), "n", show=0)
must(ue.call("BP", "arrange_nodes", {"nodes": nodes}), "arrange", show=0)
must(ue.call("BP", "compile_blueprint", {"blueprint": ref(MP), "warnings_as_errors": True}), "compile")

# 2) DA_MovementProfile_Rolling: same as default but slippery and slope-hungry
must(ue.call("Asset", "duplicate", {"path": "/Game/Game/Data/DA_MovementProfile_Default", "new_path": "/Game/Game/Data/DA_MovementProfile_Rolling"}), "dup")
must(ue.call("Obj", "set_properties", {"instance": ref("/Game/Game/Data/DA_MovementProfile_Rolling.DA_MovementProfile_Rolling"),
     "values": json.dumps({"Acceleration": 300.0, "GroundFriction": 0.5, "BrakingDeceleration": 150.0,
                           "BrakingFriction": 0.1, "SlopeGravityMultiplier": 1.6})}), "rolling values")

# 3) PDA_SpinBallConfig + DA_SpinBall_Default
C = must(ue.call("BP", "create", {"folder_path": "/Game/Game/Abilities", "asset_name": "PDA_SpinBallConfig",
         "asset_type": ref("/Script/Engine.PrimaryDataAsset")}), "PDA_SpinBallConfig")
must(ue.call("BP", "add_object_variable", {"blueprint": C, "name": "RollingProfile", "object_class": ref(PDA_MOVE)}), "var")
must(ue.call("BP", "add_variable", {"blueprint": C, "name": "MinRollSpeed", "type_name": "float"}), "var")
must(ue.call("BP", "add_variable", {"blueprint": C, "name": "BallRadius", "type_name": "float"}), "var")
for v in ("RollingProfile", "MinRollSpeed", "BallRadius"):
    must(ue.call("BP", "set_variable_category", {"blueprint": C, "variable_name": v, "category": "SpinBall"}), "cat")
    must(ue.call("BP", "set_variable_instance_editable", {"blueprint": C, "variable_name": v, "instance_editable": True}), "edit")
must(ue.call("BP", "compile_blueprint", {"blueprint": C, "warnings_as_errors": True}), "compile")
vals = json.dumps({"MinRollSpeed": 300.0, "BallRadius": 45.0,
                   "RollingProfile": "/Game/Game/Data/DA_MovementProfile_Rolling.DA_MovementProfile_Rolling"})
must(ue.call("Obj", "set_properties", {"instance": C, "values": json.dumps({"MinRollSpeed": 300.0, "BallRadius": 45.0})}), "class defaults")
D = must(ue.call("DA", "create", {"folder_path": "/Game/Game/Data", "asset_name": "DA_SpinBall_Default",
         "asset_type": ref("/Game/Game/Abilities/PDA_SpinBallConfig.PDA_SpinBallConfig_C")}), "DA_SpinBall_Default")
must(ue.call("Obj", "set_properties", {"instance": D, "values": vals}), "DA values")
print(must(ue.call("Obj", "get_properties", {"instance": D, "properties": ["RollingProfile", "MinRollSpeed", "BallRadius"]}), "check"))
must(ue.call("Asset", "save_assets", {"asset_paths": []}), "save")
