"""Part 4, tasks A1–A2: race structure (countdown, timer, finish line, results) and the live HUD (time, rings, speed).

Creates (or updates) and wires, in this order:
  PDA_RaceConfig (Game/Core)  + DA_Race_OpenWorld (Game/Data)   countdown length and medal times
  BP_FinishLine  (Game/World)  trigger; dispatcher OnRunnerCrossed(Runner). Knows only the engine Character.
  BP_RaceGameState (Game/Core) the race rules: countdown -> race -> finish; dispatchers OnCountdownTick,
                               OnRaceStarted, OnRaceFinished. Listens to every BP_FinishLine of the level.
  WBP_Countdown, WBP_Results, WBP_HUD (Game/UI) dumb views: functions that display what they are given
  BP_RunnerHUD   (Game/UI)     UI composition root: creates the widgets and feeds them from the dispatchers
  BP_RunnerGameMode            GameStateClass = BP_RaceGameState, HUDClass = BP_RunnerHUD

Safe to re-run: graphs are rewritten, widgets and the HUD are rebuilt from scratch. Run from tools/ue_mcp:
    python build_race.py [step ...]      steps: data, finish, state, ui, hud, mode (default: all, in this order;
                                         after `ui` always run `hud mode`, they point at the widget classes)
The finish line is placed by build_course.py (or `python build_course.py --finish-only` to add/move only it).
To change a function's inputs/outputs: delete the Blueprint first (the tools can't edit a signature in place).
"""
import json, sys
import ue, dsl
import racekit as K
import worldkit as wk
from ue import must, ref

CORE, WORLD, DATA, UI = "/Game/Game/Core", "/Game/Game/World", "/Game/Game/Data", "/Game/Game/UI"
PDA = f"{CORE}/PDA_RaceConfig.PDA_RaceConfig"
DA = f"{DATA}/DA_Race_OpenWorld.DA_Race_OpenWorld"
FINISH = f"{WORLD}/BP_FinishLine.BP_FinishLine"
STATE = f"{CORE}/BP_RaceGameState.BP_RaceGameState"
CHAR = "/Script/Engine.Character"

# Tuning of the OpenWorld course (perfect autopilot run ≈ 66–68 s). Change in the Data Asset, not here, after the
# first build: this table only seeds a fresh DA.
RACE_DEFAULTS = {"CountdownSeconds": 3, "GoldTimeSeconds": 75.0, "SilverTimeSeconds": 90.0, "BronzeTimeSeconds": 110.0}


def step_data():
    pda = K.create_bp(CORE, "PDA_RaceConfig", "/Script/Engine.PrimaryDataAsset")
    K.add_var(pda, "CountdownSeconds", "int", "Race|Start", editable=True)
    for medal in ("Gold", "Silver", "Bronze"):
        K.add_var(pda, f"{medal}TimeSeconds", "float", "Race|Medals", editable=True)
    K.compile_bp(pda, "PDA_RaceConfig")
    if not K.exists(f"{DATA}/DA_Race_OpenWorld"):
        must(ue.call("DA", "create", {"folder_path": DATA, "asset_name": "DA_Race_OpenWorld",
                                      "asset_type": ref(PDA + "_C")}), "DA_Race_OpenWorld")
        must(ue.call("Obj", "set_properties", {"instance": ref(DA), "values": json.dumps(RACE_DEFAULTS)}), "DA values")


def step_finish():
    bp = K.create_bp(WORLD, "BP_FinishLine", "/Script/Engine.Actor")
    trig = K.component(bp, FINISH, "/Script/Engine.BoxComponent", "Trigger", {
        # 60 m wide (the 36 m lane + its curved side walls), 30 m tall, 6 m deep: impossible to miss at 75 m/s
        "BoxExtent": {"X": 300, "Y": 3000, "Z": 1500}, "RelativeLocation": {"X": 0, "Y": 0, "Z": 1200}})
    K.add_dispatcher(bp, FINISH, "OnRunnerCrossed", [("Runner", CHAR, "object")])
    must(ue.call("BP", "compile_blueprint", {"blueprint": bp}), "compile", show=0)
    if ":HandleOverlap\"" not in K.graphs(bp):
        wk.wire_overlap(FINISH, trig, HANDLE_FINISH)
    else:
        dsl.write(FINISH + ":HandleOverlap", HANDLE_FINISH)
    K.compile_bp(bp, "BP_FinishLine")


# Only engine Characters count; the finish line announces it and knows nothing about races (Observer pattern).
HANDLE_FINISH = r'''
(fn HandleOverlap (OtherActor)
  (bind character (Utilities|Casting|CastToCharacter :Object OtherActor)
    (:then
      (Default|CallOnRunnerCrossed :Runner character))
    (:CastFailed)))
'''


def state_structure():
    bp = K.create_bp(CORE, "BP_RaceGameState", "/Script/Engine.GameStateBase")
    K.add_obj_var(bp, "RaceConfig", PDA + "_C", "Race")
    K.add_var(bp, "CountdownRemaining", "int", "Race|State")
    K.add_var(bp, "RaceStartTimeSeconds", "float", "Race|State")
    K.add_var(bp, "FinalTimeSeconds", "float", "Race|State")
    K.add_var(bp, "bIsRaceRunning", "bool", "Race|State")
    K.add_var(bp, "bIsRaceFinished", "bool", "Race|State")
    K.add_struct_var(bp, "CountdownTimer", "/Script/Engine.TimerHandle", "Race|State")
    K.add_dispatcher(bp, STATE, "OnCountdownTick", [("SecondsLeft", "int")])
    K.add_dispatcher(bp, STATE, "OnRaceStarted")
    K.add_dispatcher(bp, STATE, "OnRaceFinished", [("TimeSeconds", "float"), ("RingCount", "int"), ("Medal", "text")])
    ue.call("BP", "compile_blueprint", {"blueprint": bp})    # may fail until the Create Events are bound (step_state)
    must(ue.call("Obj", "set_properties", {"instance": bp, "values": json.dumps({"RaceConfig": ref(DA)})}), "RaceConfig default", show=0)
    return bp


# ---- BP_RaceGameState graphs. One function per rule; names say what they do (see docs/ARCHITECTURE.md "Race").
S = "Variables|Race|State|"
STATE_FUNCTIONS = {
    # name: (inputs, outputs, DSL)
    "BeginCountdown": ((), (), f'''
(fn BeginCountdown ()
  ({S}SetCountdownRemaining (Class|PDARaceConfig|GetCountdownSeconds (Variables|Race|GetRaceConfig)))
  (CallFunction|SetRunnerFrozen true)
  (Default|CallOnCountdownTick :SecondsLeft ({S}GetCountdownRemaining))
  ({S}SetCountdownTimer (Utilities|Time|SetTimerbyEvent :Delegate (EventDispatchers|CreateEvent) :Time 1.0 :bLooping true)))
'''),
    "TickCountdown": ((), (), f'''
(fn TickCountdown ()
  ({S}SetCountdownRemaining (- ({S}GetCountdownRemaining) 1))
  (if (> ({S}GetCountdownRemaining) 0)
    (Default|CallOnCountdownTick :SecondsLeft ({S}GetCountdownRemaining))
    (else
      (Utilities|Time|ClearandInvalidateTimerbyHandle :Handle ({S}GetCountdownTimer))
      (CallFunction|StartRace))))
'''),
    "StartRace": ((), (), f'''
(fn StartRace ()
  ({S}SetRaceStartTimeSeconds (Utilities|Time|GetGameTimeinSeconds))
  ({S}SetIsRaceRunning true)
  (CallFunction|SetRunnerFrozen false)
  (Default|CallOnRaceStarted))
'''),
    "FinishRace": ((("Runner", CHAR, "object"),), (), f'''
(fn FinishRace (Runner)
  (if ({S}GetIsRaceRunning)
    ({S}SetFinalTimeSeconds (CallFunction|GetElapsedTimeSeconds))
    ({S}SetIsRaceRunning false)
    ({S}SetIsRaceFinished true)
    (Default|CallOnRaceFinished :TimeSeconds ({S}GetFinalTimeSeconds)
                                :RingCount (CallFunction|GetRingCount :Runner Runner)
                                :Medal (CallFunction|GetMedalForTime :TimeSeconds ({S}GetFinalTimeSeconds)))))
'''),
    "GetElapsedTimeSeconds": ((), (("Seconds", "float"),), f'''
(fn GetElapsedTimeSeconds ()
  (if ({S}GetIsRaceRunning)
    (return (- (Utilities|Time|GetGameTimeinSeconds) ({S}GetRaceStartTimeSeconds)))
    (else
      (return ({S}GetFinalTimeSeconds)))))
'''),
    "GetMedalForTime": ((("TimeSeconds", "float"),), (("Medal", "text"),), '''
(fn GetMedalForTime (TimeSeconds)
  (bind config (Variables|Race|GetRaceConfig))
  (if (<= TimeSeconds (Class|PDARaceConfig|GetGoldTimeSeconds config))
    (return "Gold medal")
    (elif (<= TimeSeconds (Class|PDARaceConfig|GetSilverTimeSeconds config))
      (return "Silver medal")
      (elif (<= TimeSeconds (Class|PDARaceConfig|GetBronzeTimeSeconds config))
        (return "Bronze medal")
        (else
          (return "No medal"))))))
'''),
    "GetRingCount": ((("Runner", "/Script/Engine.Actor", "object"),), (("RingCount", "int"),), '''
(fn GetRingCount (Runner)
  (bind collector (Utilities|Casting|CastToAC_RingCollector
                    :Object (Actor|GetComponentbyClass :self Runner :ComponentClass "/Game/Game/World/AC_RingCollector.AC_RingCollector_C"))
    (:then
      (return (Class|ACRingCollector|GetRingCount collector)))
    (:CastFailed
      (return 0))))
'''),
    # Frozen = the runner's CharacterMovement stops ticking (no input, no gravity, no slope). Pausing the tick
    # survives a pawn restart, unlike Disable Movement (a restart puts the movement mode back to Walking).
    "SetRunnerFrozen": ((("bFrozen", "bool"),), (), '''
(fn SetRunnerFrozen (bFrozen)
  (bind runner (Game|GetPlayerCharacter :PlayerIndex 0))
  (Utilities|IsValid runner
    (:"Is Valid"
      (bind movement (Class|Character|GetCharacterMovement runner))
      (Components|Movement|StopMovementImmediately :self movement)
      (Components|Tick|SetComponentTickEnabled :self movement :bEnabled (not bFrozen)))
    (:"Is Not Valid"
      (Development|PrintString "BP_RaceGameState: no player character to freeze or release"))))
'''),
    "ListenToFinishLines": ((), (("bFoundFinishLine", "bool"),), '''
(fn ListenToFinishLines ()
  (bind lines (Actor|GetAllActorsOfClass :ActorClass "/Game/Game/World/BP_FinishLine.BP_FinishLine_C"))
  (for line lines
    (Default|BindEventtoOnRunnerCrossed :self line :Delegate (EventDispatchers|CreateEvent)))
  (return (> (Utilities|Array|Length lines) 0)))
'''),
    "RestartRace": ((), (), '''
(fn RestartRace ()
  (Game|OpenLevel(byName) :LevelName (Utilities|String|StringToName (Game|GetCurrentLevelName))))
'''),
}
# Which function each Create Event node calls (the DSL can't name it): graph -> function
STATE_DELEGATES = {"BeginCountdown": ("TickCountdown", "Set Timer by Event"),
                   "ListenToFinishLines": ("FinishRace", "Bind Event to On Runner Crossed")}

# No finish line = free roam (L_Sandbox). The countdown starts one frame late, so every listener (BP_RunnerHUD)
# has bound to the dispatchers in its own BeginPlay before the first OnCountdownTick.
STATE_EVENTS = '''
(event EventBeginPlay
  (if (CallFunction|ListenToFinishLines)
    (Utilities|FlowControl|DelayUntilNextTick)
    (CallFunction|BeginCountdown)))
'''


def step_state():
    bp = state_structure()
    for name, (ins, outs, _) in STATE_FUNCTIONS.items():     # all signatures first: functions call each other
        K.add_function(bp, STATE, name, ins, outs)
    ue.call("BP", "compile_blueprint", {"blueprint": bp})    # signatures only; may fail until the events are bound
    for name, (_, _, code) in STATE_FUNCTIONS.items():
        K.write_dsl(f"{STATE}:{name}", code)
    for graph, (fn, consumer) in STATE_DELEGATES.items():
        K.bind_create_event(f"{STATE}:{graph}", fn, consumer)
    dsl.write(STATE + ":EventGraph", STATE_EVENTS)
    for name in list(STATE_FUNCTIONS) + ["EventGraph"]:
        K.arrange(f"{STATE}:{name}")
    K.compile_bp(bp, "BP_RaceGameState")


# ---- Widgets (Game/UI): dumb views. They only display what BP_RunnerHUD hands them (no game logic inside).
U = "UMGToolSet.UMGToolSet"
COUNTDOWN = f"{UI}/WBP_Countdown.WBP_Countdown"
RESULTS = f"{UI}/WBP_Results.WBP_Results"
HUD = f"{UI}/BP_RunnerHUD.BP_RunnerHUD"
FONT = "/Engine/EngineFonts/Roboto.Roboto"
WHITE = {"specifiedColor": {"r": 1, "g": 1, "b": 1, "a": 1}, "colorUseRule": "UseColor_Specified"}
GOLD = {"specifiedColor": {"r": 1, "g": 0.75, "b": 0.1, "a": 1}, "colorUseRule": "UseColor_Specified"}
CENTRED = {"layoutData": {"offsets": {"left": 0, "top": 0, "right": 0, "bottom": 0},
                          "anchors": {"minimum": {"x": 0.5, "y": 0.5}, "maximum": {"x": 0.5, "y": 0.5}},
                          "alignment": {"x": 0.5, "y": 0.5}}, "bAutoSize": True}


def text_style(size, color=WHITE, outline=3):
    return {"font": {"fontObject": ref(FONT), "typefaceFontName": "Bold", "size": size,
                     "outlineSettings": {"outlineSize": outline}}, "colorAndOpacity": color, "justification": "Center"}


def fresh_widget_bp(name):
    """Widget layouts are rebuilt from scratch every run (the tree is data in this script)."""
    if K.exists(f"{UI}/{name}"):
        must(ue.call("Asset", "delete", {"path": f"{UI}/{name}"}), "delete old " + name, show=0)
    wbp = must(ue.call(U, "CreateWidgetBlueprint", {"folderPath": UI, "assetName": name,
                                                   "parentClass": ref("/Script/UMG.UserWidget")}), name, show=0)
    root = must(ue.call(U, "AddWidget", {"widgetBlueprint": wbp, "widgetClass": ref("/Script/UMG.CanvasPanel"),
                                         "widgetDisplayName": "Root"}), "Root", show=0)["widget"]
    return wbp, root


def add_widget(wbp, cls, name, parent, props=None, slot=None, variable=False):
    w = must(ue.call(U, "AddWidget", {"widgetBlueprint": wbp, "widgetClass": ref("/Script/UMG." + cls),
                                      "widgetDisplayName": name, "parentWidget": parent}), name, show=0)
    for obj, values in ((w["widget"], props), (w["slot"], slot)):
        if values:
            must(ue.call("Obj", "set_properties", {"instance": obj, "values": json.dumps(values)}), "props " + name, show=0)
    if variable:
        must(ue.call(U, "ToggleWidgetAsVariable", {"widgetBlueprint": wbp, "widget": w["widget"], "bIsVariable": True}), "var " + name, show=0)
    return w["widget"]


COUNTDOWN_FUNCTIONS = {
    "ShowSecondsLeft": ((("SecondsLeft", "int"),), (), '''
(fn ShowSecondsLeft (SecondsLeft)
  (Widget|SetText(Text) :self (Variables|WBP_Countdown|GetCountdownText) :InText (Utilities|Text|ToText(Integer) :Value SecondsLeft)))
'''),
    # "GO!" stays on screen for GoDisplaySeconds, then the widget removes itself
    "ShowGo": ((), (), '''
(fn ShowGo ()
  (Widget|SetText(Text) :self (Variables|WBP_Countdown|GetCountdownText) :InText "GO!")
  (Utilities|Time|SetTimerbyEvent :Delegate (EventDispatchers|CreateEvent) :Time (Variables|UI|GetGoDisplaySeconds) :bLooping false))
'''),
    "HideCountdown": ((), (), '''
(fn HideCountdown ()
  (Widget|RemovefromParent :self self))
'''),
}

RESULTS_FUNCTIONS = {
    "ShowResults": ((("TimeSeconds", "float"), ("RingCount", "int"), ("Medal", "text")), (), '''
(fn ShowResults (TimeSeconds RingCount Medal)
  (Widget|SetText(Text) :self (Variables|WBP_Results|GetTimeText)
    :InText (Utilities|Text|ToText(String) (Utilities|String|Append :A "Time  " :B (Utilities|String|TimeSecondstoString :InSeconds TimeSeconds))))
  (Widget|SetText(Text) :self (Variables|WBP_Results|GetRingsText)
    :InText (Utilities|Text|ToText(String) (Utilities|String|Append :A "Rings  " :B (Utilities|String|ToString(Integer) :InInt RingCount))))
  (Widget|SetText(Text) :self (Variables|WBP_Results|GetMedalText) :InText Medal)
  (Widget|SetKeyboardFocus :self (Variables|WBP_Results|GetRestartButton)))
'''),
    # The button asks the race to restart; the race decides how (the widget holds no game logic)
    "RequestRestart": ((), (), f'''
(fn RequestRestart ()
  (bind race (Utilities|Casting|CastToBP_RaceGameState :Object (Game|GetGameState))
    (:then
      (Class|BPRaceGameState|RestartRace :self race))
    (:CastFailed)))
'''),
}


HUD_WIDGET = f"{UI}/WBP_HUD.WBP_HUD"
HUD_WIDGET_FUNCTIONS = {
    "ShowTime": ((("TimeSeconds", "float"),), (), '''
(fn ShowTime (TimeSeconds)
  (Widget|SetText(Text) :self (Variables|WBP_HUD|GetTimerText)
    :InText (Utilities|Text|ToText(String) (Utilities|String|TimeSecondstoString :InSeconds TimeSeconds))))
'''),
    "ShowRingCount": ((("RingCount", "int"),), (), '''
(fn ShowRingCount (RingCount)
  (Widget|SetText(Text) :self (Variables|WBP_HUD|GetRingsText)
    :InText (Utilities|Text|ToText(String) (Utilities|String|Append :A "Rings  " :B (Utilities|String|ToString(Integer) :InInt RingCount)))))
'''),
    # "Checkpoint N" in the middle of the screen for MessageDisplaySeconds
    "ShowCheckpointReached": ((("CheckpointIndex", "int"),), (), '''
(fn ShowCheckpointReached (CheckpointIndex)
  (Widget|SetText(Text) :self (Variables|WBP_HUD|GetMessageText)
    :InText (Utilities|Text|ToText(String) (Utilities|String|Append :A "Checkpoint " :B (Utilities|String|ToString(Integer) :InInt CheckpointIndex))))
  (Utilities|Time|SetTimerbyEvent :Delegate (EventDispatchers|CreateEvent) :Time (Variables|UI|GetMessageDisplaySeconds) :bLooping false))
'''),
    "ClearMessage": ((), (), '''
(fn ClearMessage ()
  (Widget|SetText(Text) :self (Variables|WBP_HUD|GetMessageText) :InText ""))
'''),
    # Speed in km/h, rounded: cm/s × KmPerHourPerCmPerSecond
    "ShowSpeed": ((("SpeedCmPerSec", "float"),), (), '''
(fn ShowSpeed (SpeedCmPerSec)
  (Widget|SetText(Text) :self (Variables|WBP_HUD|GetSpeedText)
    :InText (Utilities|Text|ToText(String) (Utilities|String|Append
      :A (Utilities|String|ToString(Integer) :InInt (Math|Float|Round :A (* SpeedCmPerSec (Variables|UI|GetKmPerHourPerCmPerSecond))))
      :B " km/h"))))
'''),
}


def corner(x, y, dx, dy):
    """Canvas slot pinned to a screen corner (x, y in 0..1), dx / dy pixels in from it."""
    return {"layoutData": {"offsets": {"left": dx, "top": dy, "right": 0, "bottom": 0},
                           "anchors": {"minimum": {"x": x, "y": y}, "maximum": {"x": x, "y": y}},
                           "alignment": {"x": x, "y": y}}, "bAutoSize": True}


def write_functions(bp, bp_path, functions):
    for name, (ins, outs, _) in functions.items():
        K.add_function(bp, bp_path, name, ins, outs)
    ue.call("BP", "compile_blueprint", {"blueprint": bp})
    for name, (_, _, code) in functions.items():
        K.write_dsl(f"{bp_path}:{name}", code)
        K.arrange(f"{bp_path}:{name}")


def step_ui():
    # WBP_Countdown: one big number in the middle of the screen
    wbp, root = fresh_widget_bp("WBP_Countdown")
    above_centre = json.loads(json.dumps(CENTRED))
    above_centre["layoutData"]["anchors"] = {"minimum": {"x": 0.5, "y": 0.3}, "maximum": {"x": 0.5, "y": 0.3}}
    add_widget(wbp, "TextBlock", "CountdownText", root, dict(text_style(160, GOLD, 6), text=""), above_centre, variable=True)
    K.add_var(wbp, "GoDisplaySeconds", "float", "UI")
    ue.call("BP", "compile_blueprint", {"blueprint": wbp})
    must(ue.call("Obj", "set_properties", {"instance": wbp, "values": json.dumps({"GoDisplaySeconds": 1.0})}), "GoDisplaySeconds", show=0)
    write_functions(wbp, COUNTDOWN, COUNTDOWN_FUNCTIONS)
    K.bind_create_event(COUNTDOWN + ":ShowGo", "HideCountdown", "Set Timer by Event")
    dsl.clear(COUNTDOWN + ":EventGraph", keep_entry=False)   # drop the default ghost events (no dead code)
    K.compile_bp(wbp, "WBP_Countdown")

    # WBP_Results: a dark panel with the time, the rings, the medal and a Restart button
    wbp, root = fresh_widget_bp("WBP_Results")
    panel = add_widget(wbp, "Border", "Panel", root, {"brushColor": {"r": 0, "g": 0, "b": 0, "a": 0.6},
                       "padding": {"left": 60, "top": 30, "right": 60, "bottom": 30}}, CENTRED)
    column = add_widget(wbp, "VerticalBox", "Column", panel)
    line = {"horizontalAlignment": "HAlign_Center", "padding": {"left": 0, "top": 8, "right": 0, "bottom": 8}}
    add_widget(wbp, "TextBlock", "TitleText", column, dict(text_style(64, GOLD), text="FINISH!"), line)
    for name in ("TimeText", "RingsText", "MedalText"):
        add_widget(wbp, "TextBlock", name, column, dict(text_style(40), text=""), line, variable=True)
    button = add_widget(wbp, "Button", "RestartButton", column, None,
                        dict(line, padding={"left": 0, "top": 24, "right": 0, "bottom": 0}), variable=True)
    add_widget(wbp, "TextBlock", "RestartLabel", button, dict(text_style(32, outline=0), text="  Restart  ",
               colorAndOpacity={"specifiedColor": {"r": 0.05, "g": 0.05, "b": 0.05, "a": 1}, "colorUseRule": "UseColor_Specified"}))
    write_functions(wbp, RESULTS, RESULTS_FUNCTIONS)
    dsl.clear(RESULTS + ":EventGraph", keep_entry=False)     # drop the default ghost events (no dead code)
    clicked = must(ue.call(U, "BindToEventProperty", {"widgetBlueprint": wbp, "eventName": "OnClicked",
                   "propertyName": "RestartButton", "propertyClass": ref("/Script/UMG.Button")}), "OnClicked", show=0)
    call_node_after(RESULTS + ":EventGraph", "Clicked", "CallFunction|RequestRestart")
    K.compile_bp(wbp, "WBP_Results")

    # WBP_HUD: race time top-left, rings under it, speed bottom-right
    wbp, root = fresh_widget_bp("WBP_HUD")
    left = dict(text_style(48), justification="Left")
    add_widget(wbp, "TextBlock", "TimerText", root, dict(left, text=""), corner(0, 0, 40, 30), variable=True)
    add_widget(wbp, "TextBlock", "RingsText", root, dict(left, font=dict(left["font"], size=36), colorAndOpacity=GOLD, text=""),
               corner(0, 0, 40, 95), variable=True)
    add_widget(wbp, "TextBlock", "SpeedText", root, dict(text_style(48), justification="Right", text=""),
               corner(1, 1, -40, -30), variable=True)
    message_slot = json.loads(json.dumps(CENTRED))
    message_slot["layoutData"]["anchors"] = {"minimum": {"x": 0.5, "y": 0.22}, "maximum": {"x": 0.5, "y": 0.22}}
    add_widget(wbp, "TextBlock", "MessageText", root, dict(text_style(56, GOLD, 4), text=""), message_slot, variable=True)
    K.add_var(wbp, "KmPerHourPerCmPerSecond", "float", "UI")
    K.add_var(wbp, "MessageDisplaySeconds", "float", "UI")
    ue.call("BP", "compile_blueprint", {"blueprint": wbp})
    must(ue.call("Obj", "set_properties", {"instance": wbp, "values": json.dumps(
        {"KmPerHourPerCmPerSecond": 0.036, "MessageDisplaySeconds": 1.5})}), "widget defaults", show=0)
    write_functions(wbp, HUD_WIDGET, HUD_WIDGET_FUNCTIONS)
    K.bind_create_event(HUD_WIDGET + ":ShowCheckpointReached", "ClearMessage", "Set Timer by Event")
    dsl.clear(HUD_WIDGET + ":EventGraph", keep_entry=False)   # drop the default ghost events (no dead code)
    K.compile_bp(wbp, "WBP_HUD")


# ---- BP_RunnerHUD: the UI composition root. Listens to the race, creates and feeds the widgets.
HUD_FUNCTIONS = {
    # Only in a level with a race (BP_RaceGameState): free-roam levels show no countdown
    "ListenToRace": ((), (), f'''
(fn ListenToRace ()
  (bind race (Utilities|Casting|CastToBP_RaceGameState :Object (Game|GetGameState))
    (:then
      (Variables|UI|SetRaceState race)
      (Variables|UI|SetCountdownWidget (UserInterface|CreateWidget :Class "{COUNTDOWN}_C" :OwningPlayer (HUD|GetOwningPlayerController :self self)))
      (UserInterface|Viewport|AddtoViewport :self (Variables|UI|GetCountdownWidget))
      (Default|BindEventtoOnCountdownTick :self race :Delegate (EventDispatchers|CreateEvent))
      (Default|BindEventtoOnRaceStarted :self race :Delegate (EventDispatchers|CreateEvent))
      (Default|BindEventtoOnRaceFinished :self race :Delegate (EventDispatchers|CreateEvent)))
    (:CastFailed)))
'''),
    "HandleCountdownTick": ((("SecondsLeft", "int"),), (), '''
(fn HandleCountdownTick (SecondsLeft)
  (Class|WBPCountdown|ShowSecondsLeft :self (Variables|UI|GetCountdownWidget) :SecondsLeft SecondsLeft))
'''),
    "HandleRaceStarted": ((), (), '''
(fn HandleRaceStarted ()
  (Class|WBPCountdown|ShowGo :self (Variables|UI|GetCountdownWidget)))
'''),
    # Results on screen, mouse and keyboard go to the menu (game input stops)
    "HandleRaceFinished": ((("TimeSeconds", "float"), ("RingCount", "int"), ("Medal", "text")), (), f'''
(fn HandleRaceFinished (TimeSeconds RingCount Medal)
  (bind player (HUD|GetOwningPlayerController :self self))
  (bind results (UserInterface|CreateWidget :Class "{RESULTS}_C" :OwningPlayer player))
  (UserInterface|Viewport|AddtoViewport :self results)
  (Input|SetInputModeUIOnly :PlayerController player)
  (Class|PlayerController|SetShowMouseCursor :self player :bShowMouseCursor true)
  (Class|WBPResults|ShowResults :self results :TimeSeconds TimeSeconds :RingCount RingCount :Medal Medal))
'''),
}
HUD_FUNCTIONS.update({
    "CreateHudWidget": ((), (), f'''
(fn CreateHudWidget ()
  (Variables|UI|SetHudWidget (UserInterface|CreateWidget :Class "{HUD_WIDGET}_C" :OwningPlayer (HUD|GetOwningPlayerController :self self)))
  (UserInterface|Viewport|AddtoViewport :self (Variables|UI|GetHudWidget)))
'''),
    # Rings come from the runner's AC_RingCollector capability (no dependency on the runner class)
    "ListenToRings": ((), (), '''
(fn ListenToRings ()
  (bind collector (Utilities|Casting|CastToAC_RingCollector
                    :Object (Actor|GetComponentbyClass :self (HUD|GetOwningPawn :self self) :ComponentClass "/Game/Game/World/AC_RingCollector.AC_RingCollector_C"))
    (:then
      (Class|WBPHUD|ShowRingCount :self (Variables|UI|GetHudWidget) :RingCount (Class|ACRingCollector|GetRingCount collector))
      (Default|BindEventtoOnRingCountChanged :self collector :Delegate (EventDispatchers|CreateEvent)))
    (:CastFailed
      (Development|PrintString "BP_RunnerHUD: the player pawn has no AC_RingCollector, no ring counter"))))
'''),
    # Checkpoints come from the runner's AC_CheckpointTracker capability
    "ListenToCheckpoints": ((), (), '''
(fn ListenToCheckpoints ()
  (bind tracker (Utilities|Casting|CastToAC_CheckpointTracker
                  :Object (Actor|GetComponentbyClass :self (HUD|GetOwningPawn :self self) :ComponentClass "/Game/Game/World/AC_CheckpointTracker.AC_CheckpointTracker_C"))
    (:then
      (Default|BindEventtoOnCheckpointReached :self tracker :Delegate (EventDispatchers|CreateEvent)))
    (:CastFailed)))
'''),
    "HandleCheckpointReached": ((("CheckpointIndex", "int"),), (), '''
(fn HandleCheckpointReached (CheckpointIndex)
  (Class|WBPHUD|ShowCheckpointReached :self (Variables|UI|GetHudWidget) :CheckpointIndex CheckpointIndex))
'''),
    "HandleRingCountChanged": ((("NewRingCount", "int"),), (), '''
(fn HandleRingCountChanged (NewRingCount)
  (Class|WBPHUD|ShowRingCount :self (Variables|UI|GetHudWidget) :RingCount NewRingCount))
'''),
    # Speed and time change every frame, so they are pushed every frame from EventTick (no event to listen to)
    "UpdateSpeedDisplay": ((), (), '''
(fn UpdateSpeedDisplay ()
  (bind pawn (HUD|GetOwningPawn :self self))
  (Utilities|IsValid pawn
    (:"Is Valid"
      (Class|WBPHUD|ShowSpeed :self (Variables|UI|GetHudWidget) :SpeedCmPerSec (Math|Vector|VectorLength :A (Transformation|GetVelocity :self pawn))))
    (:"Is Not Valid")))
'''),
    "UpdateTimeDisplay": ((), (), '''
(fn UpdateTimeDisplay ()
  (bind race (Variables|UI|GetRaceState))
  (Utilities|IsValid race
    (:"Is Valid"
      (Class|WBPHUD|ShowTime :self (Variables|UI|GetHudWidget) :TimeSeconds (Class|BPRaceGameState|GetElapsedTimeSeconds :self race)))
    (:"Is Not Valid")))
'''),
})
HUD_BINDINGS = [("HandleCountdownTick", "Bind Event to On Countdown Tick"),
                ("HandleRaceStarted", "Bind Event to On Race Started"),
                ("HandleRaceFinished", "Bind Event to On Race Finished")]
# The pawn may not be possessed yet in the HUD's BeginPlay: the runner's components are looked up one frame later.
HUD_EVENTS = '''
(event EventBeginPlay
  (CallFunction|CreateHudWidget)
  (CallFunction|ListenToRace)
  (Utilities|FlowControl|DelayUntilNextTick)
  (CallFunction|ListenToRings)
  (CallFunction|ListenToCheckpoints))

(event EventTick (DeltaSeconds)
  (CallFunction|UpdateSpeedDisplay)
  (CallFunction|UpdateTimeDisplay))
'''


def step_hud():
    if K.exists(f"{UI}/BP_RunnerHUD"):            # rebuilt from scratch: its variables point at the widget classes
        must(ue.call("Asset", "delete", {"path": f"{UI}/BP_RunnerHUD"}), "delete old BP_RunnerHUD", show=0)
    bp = K.create_bp(UI, "BP_RunnerHUD", "/Script/Engine.HUD")
    K.add_obj_var(bp, "RaceState", STATE + "_C", "UI")
    K.add_obj_var(bp, "CountdownWidget", COUNTDOWN + "_C", "UI")
    K.add_obj_var(bp, "HudWidget", HUD_WIDGET + "_C", "UI")
    write_functions(bp, HUD, HUD_FUNCTIONS)
    K.bind_create_events(HUD + ":ListenToRace", HUD_BINDINGS)
    K.bind_create_events(HUD + ":ListenToRings", [("HandleRingCountChanged", "Bind Event to On Ring Count Changed")])
    K.bind_create_events(HUD + ":ListenToCheckpoints", [("HandleCheckpointReached", "Bind Event to On Checkpoint Reached")])
    dsl.write(HUD + ":EventGraph", HUD_EVENTS)
    K.arrange(HUD + ":EventGraph")
    K.compile_bp(bp, "BP_RunnerHUD")


def step_mode():
    mode = ref(f"{CORE}/BP_RunnerGameMode.BP_RunnerGameMode")
    must(ue.call("Obj", "set_properties", {"instance": mode, "values": json.dumps(
        {"GameStateClass": ref(STATE + "_C"), "HUDClass": ref(HUD + "_C")})}), "game mode classes")
    K.compile_bp(mode, "BP_RunnerGameMode")


def call_node_after(graph_path, event_title, call_type):
    """Event (made by a tool) -> call of one of our functions. The DSL can't write bound widget events."""
    ev = K.node_info(K.find_node(graph_path, event_title))
    call = must(ue.call("BP", "create_node", {"graph": ref(graph_path), "type_id": call_type, "pos": {"X": 400, "Y": 0}}), "call", show=0)
    call = K.node_info(call.get("node", call) if isinstance(call, dict) and "node" in call else call)
    must(ue.call("BP", "connect_pins", {"output_pin": K.pin_id(ev, "then", True),
                                        "input_pin": K.pin_id(call, "execute", False)}), "wire " + event_title, show=0)


if __name__ == "__main__":
    steps = sys.argv[1:] or ["data", "finish", "state", "ui", "hud", "mode"]
    must(ue.call("Asset", "save_assets", {"asset_paths": []}), "save before", show=0)
    for s in steps:
        globals()["step_" + s]()
    must(ue.call("Asset", "save_assets", {"asset_paths": []}), "save after", show=0)
