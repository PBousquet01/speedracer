"""Part 4, task A3: checkpoints and respawn.

Creates (or updates) and wires:
  AC_CheckpointTracker (Game/World)  capability component: remembers where to respawn, respawns its owner there.
                                     Dispatchers OnCheckpointReached(CheckpointIndex), OnRespawned.
  BP_Checkpoint        (Game/World)  trigger across the course; tells the tracker of whoever crosses it.
  BP_OutOfBounds       (Game/World)  trigger (safety net under the map); respawns whoever falls into it.
  IA_RespawnAtCheckpoint (Game/Input) R / gamepad Y, added to IMC_Runner: "I'm stuck, put me back".
  BP_RunnerCharacter   gets a CheckpointTracker component and routes IA_RespawnAtCheckpoint to it (input routing only).
World objects only know the AC_CheckpointTracker capability, never the runner class (same pattern as BP_Ring).

Run from tools/ue_mcp, BEFORE `build_race.py hud` (the HUD listens to the tracker):
    python build_checkpoints.py      then   python build_race.py hud mode   and   python build_course.py --checkpoints-only
Safe to re-run (graphs rewritten). To change a function's inputs/outputs, delete that Blueprint first.
"""
import json, sys
import ue, dsl
import racekit as K
import worldkit as wk
from ue import must, ref

WORLD, INPUT, CORE = "/Game/Game/World", "/Game/Game/Input", "/Game/Game/Core"
TRACKER = f"{WORLD}/AC_CheckpointTracker.AC_CheckpointTracker"
CHECKPOINT = f"{WORLD}/BP_Checkpoint.BP_Checkpoint"
OUT_OF_BOUNDS = f"{WORLD}/BP_OutOfBounds.BP_OutOfBounds"
IA = f"{INPUT}/IA_RespawnAtCheckpoint.IA_RespawnAtCheckpoint"
IMC = f"{INPUT}/IMC_Runner.IMC_Runner"
RUNNER = f"{CORE}/BP_RunnerCharacter.BP_RunnerCharacter"
RESPAWN_KEYS = ("R", "Gamepad_FaceButton_Top")

TV = "Variables|Checkpoint|"
TRACKER_FUNCTIONS = {
    # Index 0 = where the owner started: respawning before the first checkpoint puts you back at the start
    "RememberStart": ((), (), f'''
(fn RememberStart ()
  ({TV}SetRespawnTransform (Transformation|GetActorTransform :self (Components|GetOwner :self self)))
  ({TV}SetLastCheckpointIndex 0))
'''),
    # Checkpoints only count forwards: running back through an older one doesn't move the respawn point back
    "ReachCheckpoint": ((("CheckpointIndex", "int"), ("NewRespawnTransform", "Transform")), (), f'''
(fn ReachCheckpoint (CheckpointIndex NewRespawnTransform)
  (if (> CheckpointIndex ({TV}GetLastCheckpointIndex))
    ({TV}SetLastCheckpointIndex CheckpointIndex)
    ({TV}SetRespawnTransform NewRespawnTransform)
    (Default|CallOnCheckpointReached :CheckpointIndex CheckpointIndex)))
'''),
    # Teleport, stop, and face the course (the camera follows the controller's rotation)
    "RespawnAtCheckpoint": ((), (), f'''
(fn RespawnAtCheckpoint ()
  (bind pawn (Utilities|Casting|CastToPawn :Object (Components|GetOwner :self self))
    (:then
      (Transformation|SetActorTransform :self pawn :NewTransform ({TV}GetRespawnTransform) :bTeleport true)
      (Components|Movement|StopMovementImmediately :self (Pawn|GetMovementComponent :self pawn))
      (Pawn|SetControlRotation :self (Pawn|GetController :self pawn) :NewRotation (.rotation ({TV}GetRespawnTransform)))
      (Default|CallOnRespawned))
    (:CastFailed
      (Development|PrintString "AC_CheckpointTracker: the owner is not a Pawn, can't respawn it"))))
'''),
}

CHECKPOINT_HANDLE = r'''
(fn HandleOverlap (OtherActor)
  (bind tracker (Utilities|Casting|CastToAC_CheckpointTracker
                  :Object (Actor|GetComponentbyClass :self OtherActor :ComponentClass "/Game/Game/World/AC_CheckpointTracker.AC_CheckpointTracker_C"))
    (:then
      (Class|ACCheckpointTracker|ReachCheckpoint :self tracker
        :CheckpointIndex (Variables|Checkpoint|GetCheckpointIndex)
        :NewRespawnTransform (Math|Transform|MakeTransform
          :Location (+ (Transformation|GetActorLocation :self self) (Math|Vector|MakeVector :X 0.0 :Y 0.0 :Z (Variables|Checkpoint|GetRespawnHeightCm)))
          :Rotation (Transformation|GetActorRotation :self self))))
    (:CastFailed)))
'''

OUT_OF_BOUNDS_HANDLE = r'''
(fn HandleOverlap (OtherActor)
  (bind tracker (Utilities|Casting|CastToAC_CheckpointTracker
                  :Object (Actor|GetComponentbyClass :self OtherActor :ComponentClass "/Game/Game/World/AC_CheckpointTracker.AC_CheckpointTracker_C"))
    (:then
      (Class|ACCheckpointTracker|RespawnAtCheckpoint :self tracker))
    (:CastFailed)))
'''


def build_tracker():
    bp = K.create_bp(WORLD, "AC_CheckpointTracker", "/Script/Engine.ActorComponent")
    K.add_struct_var(bp, "RespawnTransform", "/Script/CoreUObject.Transform", "Checkpoint")
    K.add_var(bp, "LastCheckpointIndex", "int", "Checkpoint")
    K.add_dispatcher(bp, TRACKER, "OnCheckpointReached", [("CheckpointIndex", "int")])
    K.add_dispatcher(bp, TRACKER, "OnRespawned")
    for name, (ins, outs, _) in TRACKER_FUNCTIONS.items():
        K.add_function(bp, TRACKER, name, ins, outs)
    ue.call("BP", "compile_blueprint", {"blueprint": bp})
    for name, (_, _, code) in TRACKER_FUNCTIONS.items():
        dsl.write(f"{TRACKER}:{name}", code)
        K.arrange(f"{TRACKER}:{name}")
    dsl.write(TRACKER + ":EventGraph", "(event EventBeginPlay\n  (CallFunction|RememberStart))\n")
    K.compile_bp(bp, "AC_CheckpointTracker")


def build_trigger(path, name, extent, handle, extra_vars=()):
    """Trigger actor whose HandleOverlap is `handle` (same recipe as BP_FinishLine / BP_LaunchRamp)."""
    folder, bp_name = path.rsplit("/", 1)[0], path.rsplit(".", 1)[1]
    bp = K.create_bp(folder, bp_name, "/Script/Engine.Actor")
    trig = K.component(bp, path, "/Script/Engine.BoxComponent", "Trigger",
                       {"BoxExtent": extent, "RelativeLocation": {"X": 0, "Y": 0, "Z": extent["Z"]}})
    for var, type_name, editable, default in extra_vars:
        K.add_var(bp, var, type_name, "Checkpoint", editable=editable)
    ue.call("BP", "compile_blueprint", {"blueprint": bp})
    if extra_vars:
        must(ue.call("Obj", "set_properties", {"instance": bp, "values": json.dumps({v[0]: v[3] for v in extra_vars})}), "defaults", show=0)
    if ':HandleOverlap"' not in K.graphs(bp):
        wk.wire_overlap(path, trig, handle)
    else:
        dsl.write(path + ":HandleOverlap", handle)
    K.compile_bp(bp, name)


def build_input():
    if not K.exists(f"{INPUT}/IA_RespawnAtCheckpoint"):
        must(ue.call("DA", "create", {"folder_path": INPUT, "asset_name": "IA_RespawnAtCheckpoint",
                                      "asset_type": ref("/Script/EnhancedInput.InputAction")}), "IA_RespawnAtCheckpoint")
    must(ue.call("Obj", "set_properties", {"instance": ref(IA), "values": json.dumps({"ValueType": "Boolean"})}), "IA bool", show=0)
    current = json.loads(json.loads(ue.call("Obj", "get_properties", {"instance": ref(IMC), "properties": ["DefaultKeyMappings"]})[0])["returnValue"])
    mappings = [m for m in current["DefaultKeyMappings"]["mappings"] if "IA_RespawnAtCheckpoint" not in json.dumps(m["action"])]
    for key in RESPAWN_KEYS:
        mappings.append({"triggers": [], "modifiers": [], "action": ref(IA), "key": key,
                         "settingBehavior": "InheritSettingsFromAction", "playerMappableKeySettings": "None"})
    must(ue.call("Obj", "set_properties", {"instance": ref(IMC), "values": json.dumps({"DefaultKeyMappings": {"mappings": mappings}})}), "IMC_Runner mappings")


def build_runner_routing():
    """Add the component and the input event -> RespawnAtCheckpoint. The runner's EventGraph is edited node by node:
    rewriting it with the DSL would lose the IA_Spin event, which the DSL can't write back."""
    bp = ref(RUNNER)
    K.component(bp, RUNNER, TRACKER + "_C", "CheckpointTracker")
    ue.call("BP", "compile_blueprint", {"blueprint": bp})
    g = RUNNER + ":EventGraph"
    for old in must(ue.call("BP", "find_nodes", {"graph": ref(g), "title": "IA_RespawnAtCheckpoint"}), "old", show=0) or []:
        for n in must(ue.call("BP", "get_connected_subgraph", {"node": old}), "sub", show=0):
            ue.call("BP", "delete_node", {"node": n.get("node", n)})
    event_type = "Input|EnhancedActionEvents|IA_RespawnAtCheckpoint"
    known = json.loads(ue.call("BP", "find_node_types", {"graph": ref(g), "type_id_filter": event_type, "context_pins": []})[0])["returnValue"]
    if event_type not in known:
        # The editor lists input actions created in this editor session only after a restart.
        print("!! IA_RespawnAtCheckpoint isn't known to the graph tools yet: restart the editor, then re-run this script.")
        K.compile_bp(bp, "BP_RunnerCharacter")
        return
    ev = must(ue.call("BP", "create_node", {"graph": ref(g), "type_id": event_type, "pos": {"X": 0, "Y": 900}}), "input event", show=0)
    get = must(ue.call("BP", "create_node", {"graph": ref(g), "type_id": "Variables|Default|GetCheckpointTracker", "pos": {"X": 250, "Y": 1050}}), "get", show=0)
    call = must(ue.call("BP", "create_node", {"graph": ref(g), "type_id": "Class|ACCheckpointTracker|RespawnAtCheckpoint",
                                               "pos": {"X": 500, "Y": 900}}), "call", show=0)
    ev, get, call = (K.node_info(n.get("node", n) if isinstance(n, dict) and "node" in n else n) for n in (ev, get, call))
    must(ue.call("BP", "connect_pins", {"output_pin": K.pin_id(ev, "Started", True), "input_pin": K.pin_id(call, "execute", False)}), "Started", show=0)
    must(ue.call("BP", "connect_pins", {"output_pin": K.pin_id(get, "CheckpointTracker", True), "input_pin": K.pin_id(call, "self", False)}), "target", show=0)
    K.compile_bp(bp, "BP_RunnerCharacter")


if __name__ == "__main__":
    must(ue.call("Asset", "save_assets", {"asset_paths": []}), "save before", show=0)
    build_tracker()
    # 60 m wide like the finish line (lane + side walls), 30 m tall so a high flight still counts
    build_trigger(CHECKPOINT, "BP_Checkpoint", {"X": 300, "Y": 3000, "Z": 1500}, CHECKPOINT_HANDLE,
                  [("CheckpointIndex", "int", True, 1), ("RespawnHeightCm", "float", False, 150.0)])
    # 1 m cube scaled per placed instance (build_course.py makes it a net under the whole map)
    build_trigger(OUT_OF_BOUNDS, "BP_OutOfBounds", {"X": 50, "Y": 50, "Z": 50}, OUT_OF_BOUNDS_HANDLE)
    build_input()
    build_runner_routing()
    must(ue.call("Asset", "save_assets", {"asset_paths": []}), "save after", show=0)
