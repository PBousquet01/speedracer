"""Part 4, tasks B7 + B8: original hazards, and a hit costs speed.

Creates (or updates) and wires:
  PDA_HitConfig (Game/World) + DA_Hit_Default (Game/Data)   how much a hit costs: speed kept, knock-up, invulnerability
  AC_HitReceiver (Game/World)  capability component on the runner: ReceiveHit(Source) slows its owner down, knocks it
                               up a little, then ignores hits for InvulnerableSeconds. Dispatcher OnHit(Source).
  BP_HazardBase  (Game/World)  any of its components touching an actor with an AC_HitReceiver hits it, unless the hook
                               TryDefeat (false here; enemies override it) says the hazard was beaten. No shape itself.
  BP_Hazard_Spikes   child: a warning plate with two rows of red spikes (static).
  BP_Hazard_Boulder  child: a 2.6 m ball that rolls back and forth across the lane (engine InterpToMovement:
                     no graph, no Tick). Its path (ControlPoints) is set per placed boulder.
  MI_Hazard_Spikes / MI_Hazard_Warning / MI_Hazard_Boulder (Game/Art/Materials)   instances of M_Prop
  BP_RunnerCharacter gets a HitReceiver component.
Subclasses only add components and defaults: a new hazard = a new child Blueprint, zero graph change (Open/Closed).
World objects only know the AC_HitReceiver capability, never the runner class (same pattern as BP_Ring).

Run from tools/ue_mcp:   python build_hazards.py     then   python build_course.py --hazards-only   (places them)
Safe to re-run (graphs rewritten, components re-applied). To change a function's inputs/outputs, delete that
Blueprint first (the tools can't edit a signature in place).
"""
import json
import ue, dsl
import racekit as K
import matkit as M
from ue import must, ref

WORLD, DATA, CORE, ART = "/Game/Game/World", "/Game/Game/Data", "/Game/Game/Core", "/Game/Game/Art/Materials"
PDA = f"{WORLD}/PDA_HitConfig.PDA_HitConfig"
DA = f"{DATA}/DA_Hit_Default.DA_Hit_Default"
RECEIVER = f"{WORLD}/AC_HitReceiver.AC_HitReceiver"
BASE = f"{WORLD}/BP_HazardBase.BP_HazardBase"
SPIKES = f"{WORLD}/BP_Hazard_Spikes.BP_Hazard_Spikes"
BOULDER = f"{WORLD}/BP_Hazard_Boulder.BP_Hazard_Boulder"
RUNNER = f"{CORE}/BP_RunnerCharacter.BP_RunnerCharacter"
PROP = f"{ART}/M_Prop.M_Prop"
CONE, CUBE, SPHERE = "/Engine/BasicShapes/Cone.Cone", "/Engine/BasicShapes/Cube.Cube", "/Engine/BasicShapes/Sphere.Sphere"

# Seeds a fresh DA_Hit_Default only: after the first build, tune in the Data Asset, not here.
HIT_DEFAULTS = {"SpeedKeptFraction": 0.5, "KnockUpSpeedCmPerSec": 600.0, "InvulnerableSeconds": 1.0}

# (scalars, vectors) of each M_Prop instance; colours are linear 0-1
MATERIALS = {
    "MI_Hazard_Spikes": ({"Metallic": 0.8, "Roughness": 0.3, "Glow": 0.6}, {"BaseColor": (0.95, 0.05, 0.03)}),
    "MI_Hazard_Warning": ({"Metallic": 0.0, "Roughness": 0.5, "Glow": 0.25}, {"BaseColor": (1.0, 0.75, 0.02)}),
    "MI_Hazard_Boulder": ({"Metallic": 0.0, "Roughness": 0.85, "Glow": 0.15}, {"BaseColor": (0.35, 0.12, 0.06)}),
}

# Look only: the plate never hits. Hitting parts overlap pawns (no blocking: the hit itself is the reaction).
NO_COLLISION = {"BodyInstance": {"CollisionProfileName": "NoCollision"}, "bGenerateOverlapEvents": False}
HITS = {"BodyInstance": {"CollisionProfileName": "OverlapAllDynamic"}, "bGenerateOverlapEvents": True}

SPIKE_ROWS_X_CM, SPIKE_COLUMNS, SPIKE_SPACING_CM = (-60, 60), 6, 100     # 2 rows x 6 spikes: a 6 m x 2 m strip
SPIKE_SIZE = (0.7, 0.7, 0.8)                                            # cone scale: 70 cm wide, 80 cm tall
BOULDER_DIAMETER_CM, BOULDER_LEG_SECONDS = 260, 2.5          # 24 m crossing in 2.5 s ≈ 10 m/s

H = "Variables|Hit|"
RECEIVER_FUNCTIONS = {
    # The single entry point for hazards (and later enemies): one hit, then a short grace period.
    "ReceiveHit": ((("Source", "/Script/Engine.Actor", "object"),), (), f'''
(fn ReceiveHit (Source)
  (if (not ({H}GetIsInvulnerable))
    (CallFunction|SlowDownOwner)
    (CallFunction|BeginInvulnerability)
    (Default|CallOnHit :Source Source)))
'''),
    # Keep SpeedKeptFraction of the horizontal speed and replace the vertical speed by a small hop.
    "SlowDownOwner": ((), (), f'''
(fn SlowDownOwner ()
  (bind character (Utilities|Casting|CastToCharacter :Object (Components|GetOwner :self self))
    (:then
      (bind kept (* (Transformation|GetVelocity :self character) (Class|PDAHitConfig|GetSpeedKeptFraction ({H}GetHitConfig))))
      (Character|LaunchCharacter :self character
        :LaunchVelocity (Math|Vector|MakeVector :X (.x kept) :Y (.y kept)
                                                :Z (Class|PDAHitConfig|GetKnockUpSpeedCmPerSec ({H}GetHitConfig)))
        :bXYOverride true :bZOverride true))
    (:CastFailed
      (Development|PrintString "AC_HitReceiver: the owner is not a Character, can't slow it down"))))
'''),
    "BeginInvulnerability": ((), (), f'''
(fn BeginInvulnerability ()
  ({H}SetIsInvulnerable true)
  (Utilities|Time|SetTimerbyEvent :Delegate (EventDispatchers|CreateEvent)
    :Time (Class|PDAHitConfig|GetInvulnerableSeconds ({H}GetHitConfig)) :bLooping false))
'''),
    "EndInvulnerability": ((), (), f'''
(fn EndInvulnerability ()
  ({H}SetIsInvulnerable false))
'''),
}

# Any component of the hazard touching an actor that carries an AC_HitReceiver hits it, unless the hazard is defeated
# first. TryDefeat is a hook (template method, like BP_AbilityBase): plain hazards can't be beaten; an enemy child
# overrides it (BP_Enemy_Thornbug, built by build_enemies.py).
BASE_HANDLE = r'''
(fn HandleOverlap (OtherActor)
  (if (not (CallFunction|TryDefeat :OtherActor OtherActor))
    (bind receiver (Utilities|Casting|CastToAC_HitReceiver
                     :Object (Actor|GetComponentbyClass :self OtherActor :ComponentClass "/Game/Game/World/AC_HitReceiver.AC_HitReceiver_C"))
      (:then
        (Class|ACHitReceiver|ReceiveHit :self receiver :Source self))
      (:CastFailed))))
'''
BASE_TRY_DEFEAT = '''
(fn TryDefeat (OtherActor)
  (return false))
'''
BASE_EVENTS = '''
(event Collision|EventActorBeginOverlap
  (CallFunction|HandleOverlap :OtherActor OtherActor))
'''


def build_materials():
    for name, (scalars, vectors) in MATERIALS.items():
        M.instance(ART, name, ref(PROP), scalars, vectors)


def build_data():
    pda = K.create_bp(WORLD, "PDA_HitConfig", "/Script/Engine.PrimaryDataAsset")
    K.add_var(pda, "SpeedKeptFraction", "float", "Hit", editable=True)
    K.add_var(pda, "KnockUpSpeedCmPerSec", "float", "Hit", editable=True)
    K.add_var(pda, "InvulnerableSeconds", "float", "Hit", editable=True)
    K.compile_bp(pda, "PDA_HitConfig")
    if not K.exists(f"{DATA}/DA_Hit_Default"):
        must(ue.call("DA", "create", {"folder_path": DATA, "asset_name": "DA_Hit_Default",
                                      "asset_type": ref(PDA + "_C")}), "DA_Hit_Default")
        must(ue.call("Obj", "set_properties", {"instance": ref(DA), "values": json.dumps(HIT_DEFAULTS)}), "DA values")


def build_receiver():
    bp = K.create_bp(WORLD, "AC_HitReceiver", "/Script/Engine.ActorComponent")
    K.add_obj_var(bp, "HitConfig", PDA + "_C", "Hit")
    K.add_var(bp, "bIsInvulnerable", "bool", "Hit")
    K.add_dispatcher(bp, RECEIVER, "OnHit", [("Source", "/Script/Engine.Actor", "object")])
    for name, (ins, outs, _) in RECEIVER_FUNCTIONS.items():
        K.add_function(bp, RECEIVER, name, ins, outs)
    ue.call("BP", "compile_blueprint", {"blueprint": bp})
    must(ue.call("Obj", "set_properties", {"instance": bp, "values": json.dumps({"HitConfig": ref(DA)})}), "HitConfig default", show=0)
    for name, (_, _, code) in RECEIVER_FUNCTIONS.items():
        K.write_dsl(f"{RECEIVER}:{name}", code)
    K.bind_create_event(f"{RECEIVER}:BeginInvulnerability", "EndInvulnerability", "Set Timer by Event")
    for name in RECEIVER_FUNCTIONS:
        K.arrange(f"{RECEIVER}:{name}")
    K.compile_bp(bp, "AC_HitReceiver")


def build_base():
    bp = K.create_bp(WORLD, "BP_HazardBase", "/Script/Engine.Actor")
    K.add_function(bp, BASE, "HandleOverlap", [("OtherActor", "/Script/Engine.Actor", "object")])
    K.add_function(bp, BASE, "TryDefeat", [("OtherActor", "/Script/Engine.Actor", "object")], [("bDefeated", "bool")])
    ue.call("BP", "compile_blueprint", {"blueprint": bp})
    dsl.write(BASE + ":TryDefeat", BASE_TRY_DEFEAT)
    dsl.write(BASE + ":HandleOverlap", BASE_HANDLE)
    dsl.write(BASE + ":EventGraph", BASE_EVENTS)
    for g in ("TryDefeat", "HandleOverlap", "EventGraph"):
        K.arrange(f"{BASE}:{g}")
    K.compile_bp(bp, "BP_HazardBase")


def mesh(mesh_path, material, location, scale, collision):
    return dict(collision, StaticMesh=mesh_path, OverrideMaterials=[f"{ART}/{material}.{material}"],
                RelativeLocation=dict(zip("XYZ", location)), RelativeScale3D=dict(zip("XYZ", scale)))


def build_spikes():
    bp = K.create_bp(WORLD, "BP_Hazard_Spikes", BASE + "_C")
    sm = "/Script/Engine.StaticMeshComponent"
    width_cm = SPIKE_COLUMNS * SPIKE_SPACING_CM
    K.component(bp, SPIKES, sm, "Plate", mesh(CUBE, "MI_Hazard_Warning", (0, 0, 5),
                (2.6, width_cm / 100 + 0.4, 0.1), NO_COLLISION))
    for row, x in enumerate(SPIKE_ROWS_X_CM):
        for col in range(SPIKE_COLUMNS):
            y = (col - (SPIKE_COLUMNS - 1) / 2) * SPIKE_SPACING_CM + (row - 0.5) * SPIKE_SPACING_CM / 2   # staggered rows
            K.component(bp, SPIKES, sm, f"Spike_{row}_{col}", mesh(CONE, "MI_Hazard_Spikes",
                        (x, y, 10 + SPIKE_SIZE[2] * 50), SPIKE_SIZE, HITS))       # cone pivot = its centre
    K.compile_bp(bp, "BP_Hazard_Spikes")


def build_boulder():
    bp = K.create_bp(WORLD, "BP_Hazard_Boulder", BASE + "_C")
    s = BOULDER_DIAMETER_CM / 100
    K.component(bp, BOULDER, "/Script/Engine.StaticMeshComponent", "Body",
                mesh(SPHERE, "MI_Hazard_Boulder", (0, 0, 0), (s, s, s), HITS))
    # No spin component: a RotatingMovement on the same root throws InterpToMovement off its path, and a plain-coloured
    # ball doesn't show its rotation anyway (KISS). Removed here if an older build added one.
    ue.call("Actor", "remove_component", {"component": ref(f"{BOULDER}_C:Roll_GEN_VARIABLE")})
    # Default path: 24 m to the actor's +Y and back. Offsets are in world axes (engine rule), so build_course.py sets
    # each placed boulder's ControlPoints across its own lane.
    K.component(bp, BOULDER, "/Script/Engine.InterpToMovementComponent", "Travel", {
        "Duration": BOULDER_LEG_SECONDS, "BehaviourType": "PingPong", "ControlPoints": [
            {"PositionControlPoint": {"X": 0, "Y": 0, "Z": 0}, "bPositionIsRelative": True},
            {"PositionControlPoint": {"X": 0, "Y": 2400, "Z": 0}, "bPositionIsRelative": True}]})
    K.compile_bp(bp, "BP_Hazard_Boulder")


def build_runner():
    bp = ref(RUNNER)
    K.component(bp, RUNNER, RECEIVER + "_C", "HitReceiver")
    K.compile_bp(bp, "BP_RunnerCharacter")


if __name__ == "__main__":
    must(ue.call("Asset", "save_assets", {"asset_paths": []}), "save before", show=0)
    build_materials()
    build_data()
    build_receiver()
    build_base()
    build_spikes()
    build_boulder()
    build_runner()
    must(ue.call("Asset", "save_assets", {"asset_paths": []}), "save after", show=0)
    print("hazards built")
