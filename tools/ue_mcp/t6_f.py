import json, ue, dsl, worldkit as wk
from ue import must, ref
RP = "/Game/Game/World/BP_Ring.BP_Ring"
dsl.write(RP + ":HandleOverlap", r'''
(fn HandleOverlap (OtherActor)
  (bind collector (Utilities|Casting|CastToAC_RingCollector
                    :Object (Actor|GetComponentbyClass :self OtherActor :ComponentClass "/Game/Game/World/AC_RingCollector.AC_RingCollector_C"))
    (:then
      (Class|ACRingCollector|AddRings :self collector :Amount (Variables|Ring|GetRingValue))
      (Actor|DestroyActor :self self))
    (:CastFailed)))
''')
EG = ref(RP + ":EventGraph")
dsl.clear(RP + ":EventGraph", keep_entry=False)
trig = ref("/Game/Game/World/BP_Ring.BP_Ring_C:Trigger_GEN_VARIABLE")
ev = must(ue.call("BP", "add_component_bound_event", {"component": trig, "event_name": "OnComponentBeginOverlap", "graph": EG}), "bound", show=0)
call = must(ue.call("BP", "create_node", {"graph": EG, "type_id": "CallFunction|HandleOverlap", "pos": {"X": 400, "Y": 0}}), "call", show=0)
ev_i, call_i = wk.node_info(ev.get("node", ev)), wk.node_info(call.get("node", call))
must(ue.call("BP", "connect_pins", {"output_pin": wk.pin(ev_i, "then", True), "input_pin": wk.pin(call_i, "execute", False)}), "exec", show=0)
must(ue.call("BP", "connect_pins", {"output_pin": wk.pin(ev_i, "OtherActor", True), "input_pin": wk.pin(call_i, "OtherActor", False)}), "actor", show=0)
for g in ("HandleOverlap", "EventGraph"):
    nodes = must(ue.call("BP", "find_nodes", {"graph": ref(RP + ":" + g), "title": ""}), "n", show=0)
    must(ue.call("BP", "arrange_nodes", {"nodes": nodes}), "arrange", show=0)
must(ue.call("BP", "compile_blueprint", {"blueprint": ref(RP), "warnings_as_errors": True}), "compile ring")
RC = ref("/Game/Game/Core/BP_RunnerCharacter.BP_RunnerCharacter")
must(ue.call("Actor", "add_component", {"owner": RC, "component_type": ref("/Game/Game/World/AC_RingCollector.AC_RingCollector_C"), "name": "RingCollector"}), "runner collector")
must(ue.call("BP", "compile_blueprint", {"blueprint": RC, "warnings_as_errors": True}), "compile runner")
must(ue.call("Asset", "save_assets", {"asset_paths": []}), "save")
