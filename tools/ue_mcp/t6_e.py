import json, ue, dsl, worldkit as wk
from ue import must, ref
P = "/Game/Game/World/AC_RingCollector.AC_RingCollector"
dsl.write(P + ":AddRings", r'''
(fn AddRings (Amount)
  (Variables|Rings|SetRingCount (+ (Variables|Rings|GetRingCount) Amount))
  (Default|CallOnRingCountChanged :NewRingCount (Variables|Rings|GetRingCount)))
''')
nodes = must(ue.call("BP", "find_nodes", {"graph": ref(P + ":AddRings"), "title": ""}), "n", show=0)
must(ue.call("BP", "arrange_nodes", {"nodes": nodes}), "arrange", show=0)
must(ue.call("BP", "compile_blueprint", {"blueprint": ref(P), "warnings_as_errors": True}), "compile collector")

# ---------------- BP_Ring: spins, gives 1 ring to any actor that has an AC_RingCollector
W = "/Game/Game/World"
R = wk.create_actor_bp(W, "BP_Ring")
RP = W + "/BP_Ring.BP_Ring"
wk.add_component(R, "/Script/Engine.StaticMeshComponent", "Visual", {
    "StaticMesh": "/Engine/BasicShapes/Cylinder.Cylinder", "RelativeScale3D": {"X": 0.6, "Y": 0.6, "Z": 0.08},
    "RelativeRotation": {"Pitch": 90, "Yaw": 0, "Roll": 0}, "BodyInstance": {"collisionEnabled": "NoCollision"}})
trig = wk.add_component(R, "/Script/Engine.SphereComponent", "Trigger", {"SphereRadius": 60})
wk.add_component(R, "/Script/Engine.RotatingMovementComponent", "Spin", {"RotationRate": {"Pitch": 0, "Yaw": 180, "Roll": 0}})
wk.add_float(R, "RingValue", 1.0, "Ring")      # placeholder replaced below by an int
must(ue.call("BP", "remove_variable", {"blueprint": R, "name": "RingValue"}), "drop placeholder", show=0)
must(ue.call("BP", "add_variable", {"blueprint": R, "name": "RingValue", "type_name": "int"}), "var int")
must(ue.call("BP", "set_variable_category", {"blueprint": R, "variable_name": "RingValue", "category": "Ring"}), "cat")
must(ue.call("BP", "set_variable_instance_editable", {"blueprint": R, "variable_name": "RingValue", "instance_editable": True}), "edit")
must(ue.call("BP", "compile_blueprint", {"blueprint": R}), "compile", show=0)
must(ue.call("Obj", "set_properties", {"instance": R, "values": json.dumps({"RingValue": 1})}), "default")
wk.wire_overlap(RP, trig, r'''
(fn HandleOverlap (OtherActor)
  (bind collector (Utilities|Casting|CastToAC_RingCollector
                    :Object (Actor|GetComponentbyClass :self OtherActor :ComponentClass "/Game/Game/World/AC_RingCollector.AC_RingCollector_C"))
    (:then
      (Class|ACRingCollector|AddRings :self collector :Amount (Variables|Ring|GetRingValue))
      (Utilities|DestroyActor :self self))
    (:CastFailed)))
''')

# ---------------- runner gets the capability
RC = ref("/Game/Game/Core/BP_RunnerCharacter.BP_RunnerCharacter")
must(ue.call("Actor", "add_component", {"owner": RC, "component_type": ref(P + "_C"), "name": "RingCollector"}), "runner collector")
must(ue.call("BP", "compile_blueprint", {"blueprint": RC, "warnings_as_errors": True}), "compile runner")
must(ue.call("Asset", "save_assets", {"asset_paths": []}), "save")
