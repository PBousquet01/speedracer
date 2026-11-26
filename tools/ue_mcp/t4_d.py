"""BP_AbilityBase: template-method lifecycle. Subclasses override CanActivate / OnActivated / OnEnded / OnTick."""
import ue, dsl
from ue import must, ref
must(ue.call("Asset", "create_folder", {"path": "/Game/Game/Abilities"}), "folder")
B = must(ue.call("BP", "create", {"folder_path": "/Game/Game/Abilities", "asset_name": "BP_AbilityBase",
         "asset_type": ref("/Script/CoreUObject.Object")}), "BP_AbilityBase")
P = "/Game/Game/Abilities/BP_AbilityBase.BP_AbilityBase"

must(ue.call("BP", "add_object_variable", {"blueprint": B, "name": "OwnerCharacter", "object_class": ref("/Script/Engine.Character")}), "var owner")
must(ue.call("BP", "add_variable", {"blueprint": B, "name": "bIsActive", "type_name": "bool"}), "var active")
for v in ("OwnerCharacter", "bIsActive"):
    must(ue.call("BP", "set_variable_category", {"blueprint": B, "variable_name": v, "category": "Ability"}), "cat")

def fn(name, inputs=(), outputs=(), obj_inputs=()):
    g = must(ue.call("BP", "add_function_graph", {"blueprint": B, "graph_name": name}), "fn " + name)
    for pname, ptype in inputs:
        must(ue.call("BP", "add_function_param", {"graph": g, "param_name": pname, "param_type": ptype, "input_param": True}), "in")
    for pname, ptype in outputs:
        must(ue.call("BP", "add_function_param", {"graph": g, "param_name": pname, "param_type": ptype, "input_param": False}), "out")
    for pname, cls in obj_inputs:
        must(ue.call("BP", "add_object_function_param", {"graph": g, "param_name": pname, "object_class": ref(cls), "input_param": True}), "obj in")

fn("Initialize", obj_inputs=[("InOwner", "/Script/Engine.Character")])
fn("TryActivate", outputs=[("bActivated", "bool")])
fn("End")
fn("TickAbility", inputs=[("DeltaSeconds", "float")])
fn("CanActivate", outputs=[("bCanActivate", "bool")])   # hook
fn("OnActivated")                                        # hook
fn("OnEnded")                                            # hook
fn("OnTick", inputs=[("DeltaSeconds", "float")])        # hook
must(ue.call("BP", "compile_blueprint", {"blueprint": B}), "compile members")

dsl.write(P + ":Initialize", r'''
(fn Initialize (InOwner)
  (Variables|Ability|SetOwnerCharacter InOwner))
''')
dsl.write(P + ":TryActivate", r'''
(fn TryActivate ()
  (if (and (not (Variables|Ability|GetbIsActive)) (CallFunction|CanActivate))
    (Variables|Ability|SetbIsActive true)
    (CallFunction|OnActivated)
    (return true))
  (return false))
''')
dsl.write(P + ":End", r'''
(fn End ()
  (if (Variables|Ability|GetbIsActive)
    (Variables|Ability|SetbIsActive false)
    (CallFunction|OnEnded)))
''')
dsl.write(P + ":TickAbility", r'''
(fn TickAbility (DeltaSeconds)
  (if (Variables|Ability|GetbIsActive)
    (CallFunction|OnTick :DeltaSeconds DeltaSeconds)))
''')
dsl.write(P + ":CanActivate", r'''
(fn CanActivate ()
  (return true))
''')
for g in ["Initialize", "TryActivate", "End", "TickAbility", "CanActivate"]:
    nodes = must(ue.call("BP", "find_nodes", {"graph": ref(P + ":" + g), "title": ""}), "n", show=0)
    must(ue.call("BP", "arrange_nodes", {"nodes": nodes}), "arrange " + g, show=0)
must(ue.call("BP", "compile_blueprint", {"blueprint": B, "warnings_as_errors": True}), "compile")
