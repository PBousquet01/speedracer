"""Task 3: PDA_SurfaceAlignmentProfile + DA + AC_SurfaceAlignment."""
import json, ue, dsl
from ue import must, ref

# ---- profile class + default asset --------------------------------------
PDA = must(ue.call("BP", "create", {"folder_path": "/Game/Game/Movement", "asset_name": "PDA_SurfaceAlignmentProfile",
           "asset_type": ref("/Script/Engine.PrimaryDataAsset")}), "PDA")
FIELDS = [("MinWallRunSpeed", 900.0),     # cm/s needed to stay on steep surfaces
          ("SteepSurfaceAngle", 50.0),    # deg from world up: beyond this a surface counts as a wall
          ("AirRealignSpeed", 4.0)]       # how fast gravity returns to world-down in the air
for name, _ in FIELDS:
    must(ue.call("BP", "add_variable", {"blueprint": PDA, "name": name, "type_name": "float"}), "var " + name)
    must(ue.call("BP", "set_variable_category", {"blueprint": PDA, "variable_name": name, "category": "Surface"}), "cat")
    must(ue.call("BP", "set_variable_instance_editable", {"blueprint": PDA, "variable_name": name, "instance_editable": True}), "edit")
must(ue.call("BP", "compile_blueprint", {"blueprint": PDA, "warnings_as_errors": True}), "compile PDA")
vals = json.dumps(dict(FIELDS))
must(ue.call("Obj", "set_properties", {"instance": PDA, "values": vals}), "defaults")
DA = must(ue.call("DA", "create", {"folder_path": "/Game/Game/Data", "asset_name": "DA_SurfaceAlignment_Default",
          "asset_type": ref("/Game/Game/Movement/PDA_SurfaceAlignmentProfile.PDA_SurfaceAlignmentProfile_C")}), "DA")
must(ue.call("Obj", "set_properties", {"instance": DA, "values": vals}), "DA values")

# ---- component ----------------------------------------------------------
P = "/Game/Game/Movement/AC_SurfaceAlignment.AC_SurfaceAlignment"
AC = must(ue.call("BP", "create", {"folder_path": "/Game/Game/Movement", "asset_name": "AC_SurfaceAlignment",
          "asset_type": ref("/Script/Engine.ActorComponent")}), "AC")
must(ue.call("BP", "add_object_variable", {"blueprint": AC, "name": "SurfaceProfile",
     "object_class": ref("/Game/Game/Movement/PDA_SurfaceAlignmentProfile.PDA_SurfaceAlignmentProfile_C")}), "var profile")
must(ue.call("BP", "set_variable_category", {"blueprint": AC, "variable_name": "SurfaceProfile", "category": "Surface"}), "cat")
must(ue.call("BP", "set_variable_instance_editable", {"blueprint": AC, "variable_name": "SurfaceProfile", "instance_editable": True}), "edit")
must(ue.call("BP", "add_object_variable", {"blueprint": AC, "name": "CharacterMovement",
     "object_class": ref("/Script/Engine.CharacterMovementComponent")}), "var cmc")
must(ue.call("BP", "set_variable_category", {"blueprint": AC, "variable_name": "CharacterMovement", "category": "Surface"}), "cat")

fn_target = must(ue.call("BP", "add_function_graph", {"blueprint": AC, "graph_name": "ComputeTargetGravityDirection"}), "fn target")
must(ue.call("BP", "add_function_param", {"graph": fn_target, "param_name": "TargetDirection", "param_type": "Vector", "input_param": False}), "out")
fn_upd = must(ue.call("BP", "add_function_graph", {"blueprint": AC, "graph_name": "UpdateGravityDirection"}), "fn update")
must(ue.call("BP", "add_function_param", {"graph": fn_upd, "param_name": "DeltaSeconds", "param_type": "float", "input_param": True}), "param")
must(ue.call("BP", "compile_blueprint", {"blueprint": AC}), "compile members")
