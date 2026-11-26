"""Profile gets BrakingFriction; ApplyMovementProfile uses separate braking friction."""
import json, ue, dsl
from ue import must, ref
PDA = ref("/Game/Game/Movement/PDA_MovementProfile.PDA_MovementProfile")
DA = ref("/Game/Game/Data/DA_MovementProfile_Default.DA_MovementProfile_Default")
must(ue.call("BP", "add_variable", {"blueprint": PDA, "name": "BrakingFriction", "type_name": "float"}), "var")
must(ue.call("BP", "set_variable_category", {"blueprint": PDA, "variable_name": "BrakingFriction", "category": "Movement|Ground"}), "cat")
must(ue.call("BP", "set_variable_instance_editable", {"blueprint": PDA, "variable_name": "BrakingFriction", "instance_editable": True}), "edit")
must(ue.call("BP", "compile_blueprint", {"blueprint": PDA, "warnings_as_errors": True}), "compile PDA")
for o in (PDA, DA):
    must(ue.call("Obj", "set_properties", {"instance": o, "values": json.dumps({"BrakingFriction": 0.5})}), "value")

P = "/Game/Game/Movement/AC_MomentumMovement.AC_MomentumMovement"
print(ue.call("BP", "find_node_types", {"graph": ref(P + ":EventGraph"), "type_id_filter": "SeparateBrakingFriction", "context_pins": []})[0])
print(ue.call("BP", "find_node_types", {"graph": ref(P + ":EventGraph"), "type_id_filter": "CharacterMovementComponent|SetBrakingFriction", "context_pins": []})[0])
