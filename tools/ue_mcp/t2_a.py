import json, ue
from ue import must, ref
PDA = ref("/Game/Game/Movement/PDA_MovementProfile.PDA_MovementProfile")
DA = ref("/Game/Game/Data/DA_MovementProfile_Default.DA_MovementProfile_Default")
FIELDS = [("SlopeGravityMultiplier", 1.0, "Movement|Slope"),
          ("TopSpeed", 6000.0, "Movement|Ground")]
for name, _, cat in FIELDS:
    must(ue.call("BP", "add_variable", {"blueprint": PDA, "name": name, "type_name": "float"}), f"var {name}")
    must(ue.call("BP", "set_variable_category", {"blueprint": PDA, "variable_name": name, "category": cat}), "cat")
    must(ue.call("BP", "set_variable_instance_editable", {"blueprint": PDA, "variable_name": name, "instance_editable": True}), "editable")
must(ue.call("BP", "compile_blueprint", {"blueprint": PDA, "warnings_as_errors": True}), "compile")
vals = json.dumps({n: d for n, d, _ in FIELDS})
must(ue.call("Obj", "set_properties", {"instance": PDA, "values": vals}), "class defaults")
must(ue.call("Obj", "set_properties", {"instance": DA, "values": vals}), "DA values")
print(must(ue.call("Obj", "get_properties", {"instance": DA, "properties": [n for n, _, _ in FIELDS] + ["MaxRunSpeed"]}), "check"))
