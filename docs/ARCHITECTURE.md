# Architecture — Speedracer

Who owns what. Update this file every time a system is added or changed.

## Overview

```
BP_RunnerGameMode ──spawns──▶ BP_RunnerCharacter   (child of the template's BP_ThirdPersonCharacter)
                                 ├─ MomentumMovement : AC_MomentumMovement
                                 │      ├─ reads ─▶ DA_MovementProfile_Default (PDA_MovementProfile)
                                 │      └─ writes ─▶ CharacterMovement: speeds, friction, slope impulse
                                 ├─ SurfaceAlignment : AC_SurfaceAlignment
                                 │      ├─ reads ─▶ DA_SurfaceAlignment_Default (PDA_SurfaceAlignmentProfile)
                                 │      └─ writes ─▶ CharacterMovement: gravity direction
                                 ├─ AbilitySystem : AC_AbilitySystem ── owns & ticks ─▶ BP_AbilityBase instances
                                 │                                                    └─ BP_Ability_SpinBall (reads DA_SpinBall_Default)
                                 │                                                         └─ calls MomentumMovement.SwitchMovementProfile(DA_MovementProfile_Rolling)
                                 ├─ SpinBallVisual : StaticMeshComponent (sphere, hidden, tag "SpinBallVisual")
                                 ├─ SpeedCamera : AC_SpeedCamera ── reads DA_SpeedCamera_Default ── drives CameraBoom length + FollowCamera FOV
                                 ├─ RingCollector : AC_RingCollector ── RingCount, OnRingCountChanged
                                 ├─ HitReceiver : AC_HitReceiver ── slows the runner on a hit, OnHit
                                 └─ AttackState : AC_AttackState ── "attacking now?" (spin ball on/off), read by enemies

World objects (Game/World) ── know only engine Character / AC_RingCollector ── BP_Spring, BP_BoostPad, BP_Ring, BP_FinishLine
BP_HazardBase (BP_Hazard_Spikes, BP_Hazard_Boulder, BP_Enemy_Thornbug) ── know only ─▶ AC_HitReceiver (on the runner, reads DA_Hit_Default) ── OnHit
BP_Enemy_Thornbug ── reads ─▶ AC_AttackState (on the runner) ◀── switched on/off by BP_Ability_SpinBall

Race (part 4): BP_RaceGameState ── listens to ─▶ BP_FinishLine.OnRunnerCrossed ── reads ─▶ DA_Race_OpenWorld (PDA_RaceConfig)
                 └─ dispatchers OnCountdownTick / OnRaceStarted / OnRaceFinished ─▶ BP_RunnerHUD ─▶ WBP_Countdown, WBP_Results
AC_RingCollector.OnRingCountChanged ─▶ BP_RunnerHUD ─▶ WBP_HUD (time, rings, speed)
BP_Checkpoint / BP_OutOfBounds ── know only ─▶ AC_CheckpointTracker (on the runner) ── OnCheckpointReached ─▶ BP_RunnerHUD
IA_RespawnAtCheckpoint (R / gamepad Y) ─▶ BP_RunnerCharacter (routes only) ─▶ CheckpointTracker.RespawnAtCheckpoint

Input: IMC_Runner (added on possession) ─ IA_Spin (Left Shift / gamepad B) ─ Started ▶ SpinBallAbility.TryActivate, Completed ▶ SpinBallAbility.End
```

Data flow: **Input → Character → Components → CharacterMovement**. Lower layers never reference higher ones.

## Assets

| Asset | Path | Responsibility |
|---|---|---|
| `BP_RunnerGameMode` | `Game/Core` | Sets `BP_RunnerCharacter` as default pawn. Project default game mode, and override in `L_Sandbox`. |
| `BP_RunnerCharacter` | `Game/Core` | The player. Owns components only. Input, camera and mesh are inherited from the template for now. |
| `PDA_MovementProfile` | `Game/Movement` | *Class* of the movement tuning data (the fields below). |
| `DA_MovementProfile_Default` | `Game/Data` | *Values* used by the runner. **Tune the game feel here.** |
| `AC_MomentumMovement` | `Game/Movement` | Applies the movement profile at BeginPlay. Every tick: slope acceleration while on the ground, and a hard top-speed cap. |
| `AC_SurfaceAlignment` | `Game/Movement` | Every tick: on the ground, gravity points into the surface underfoot (walls, loops, ceilings). Too slow on a steep surface → gravity snaps back to world-down and the runner falls. In the air, gravity smoothly returns to world-down. |
| `PDA_SurfaceAlignmentProfile` / `DA_SurfaceAlignment_Default` | `Game/Movement` / `Game/Data` | Tuning of surface alignment (fields below). |
| `L_Sandbox` | `Game/Maps` | Copy of the template level, uses `BP_RunnerGameMode`. Editor startup map and game default map. Test geometry in outliner folder `Test`: 20° ramp (`TestRamp_20deg`, Y = -4000), runway (`TestRunway`, Y = 4000) and a 6 m radius loop (`TestLoop_01..31`, centred at X = 1000 on the runway). Test track in folder `Track` (Y = -8000), see task 6. |
| `IA_Spin`, `IMC_Runner` | `Game/Input` | Spin input (Left Shift / gamepad B) and the mapping context the runner adds on possession. |
| Abilities, camera, world objects | `Game/Abilities`, `Game/Camera`, `Game/World` | See their sections below. |

## PDA_MovementProfile — fields

| Field | Unit | Default | Tooltip text |
|---|---|---|---|
| `MaxRunSpeed` | cm/s | 1500 | Top speed reachable from stick input alone on flat ground. |
| `Acceleration` | cm/s² | 1200 | How fast the runner gains speed when the stick is held. |
| `BrakingDeceleration` | cm/s² | 800 | How fast the runner slows down when the stick is released. |
| `GroundFriction` | — | 4 | Ground grip. Lower keeps speed longer and makes turns wider. |
| `JumpZVelocity` | cm/s | 900 | Initial upward speed of a jump. Higher = higher jump. |
| `AirControl` | 0–1 | 0.35 | How much the stick can steer the runner in the air. |
| `GravityScale` | × gravity | 1.75 | Multiplier on world gravity. Higher = snappier, less floaty jumps. |
| `BrakingFriction` | — | 0.5 | Friction used only when the stick is released. Low = long coasting, keeps momentum. (Replaces UE's default of 2 × GroundFriction, which stopped the runner almost instantly.) |
| `TopSpeed` | cm/s | 6000 | Absolute speed cap (slopes included). Keeps physics stable at very high speed. |
| `SlopeGravityMultiplier` | × gravity | 1.0 | How strongly slopes speed you up downhill and slow you down uphill. 0 = slopes have no effect. |
| Category | | | `Movement|Ground` (MaxRunSpeed, Acceleration, BrakingDeceleration, GroundFriction, TopSpeed), `Movement|Air` (JumpZVelocity, AirControl, GravityScale), `Movement|Slope` (SlopeGravityMultiplier) |

## AC_MomentumMovement

| Member | Kind | Tooltip text |
|---|---|---|
| `MovementProfile` | variable (`PDA_MovementProfile`, instance editable, category `Movement`) | Tuning values applied to the owner's CharacterMovement. Required. |
| `CharacterMovement` | variable (private, category `Movement`) | Owner's CharacterMovement, cached at BeginPlay so Tick never has to cast. |
| `ApplyMovementProfile` | function | Copies every value of MovementProfile onto CharacterMovement. Prints a warning if no profile is set. |
| `ApplySlopeAcceleration(DeltaSeconds)` | function | Adds the part of gravity that runs along the floor to the velocity: downhill speeds up, uphill slows down. Strength = SlopeGravityMultiplier. |
| `ClampToTopSpeed` | function | Caps the velocity at TopSpeed. |
| `EventBeginPlay` | event | Caches CharacterMovement, then applies the profile. If the owner isn't a Character: warning + tick disabled. |
| `EventTick` | event | Sequence: (1) on the ground → ApplySlopeAcceleration; (2) always → UpdateSpeedCap, ClampToTopSpeed. |

**How the slope physics works** (for the oral defense): gravity `g` is split in two. The part pushing *into* the floor is cancelled by the floor; the part *along* the floor (`ProjectVectorOnToPlane(g, floorNormal)`) is what a real ball would feel. We add it to the velocity every frame (`AddImpulse` with *Velocity Change*). It deliberately uses **world** gravity `(0, 0, GravityZ)`, not the character's rotated gravity: that way climbing a loop costs speed and coming down gives it back, like real physics.

**Comment boxes to add**
- `ApplyMovementProfile`: around *Is Valid*: "Guard: a profile must be assigned on the component." Around the *Set…* chain: "Copy each tuning value onto CharacterMovement. Data lives in the Data Asset, not here (Open/Closed)."
- `ApplySlopeAcceleration`: around *Get Current Floor → Break Hit Result*: "Floor normal under the runner." Around *Gravity Direction × |Gravity Z|*: "Gravity vector, works with rotated gravity." Around *Project Vector On To Plane → Add Impulse*: "Keep only the part of gravity along the floor and add it to the velocity."
- `EventGraph`: around BeginPlay: "Cache the movement component once." Around Tick: "Slopes only matter on the ground. The speed cap follows the speed everywhere, also in the air: otherwise CharacterMovement brakes every launch back to the last ground speed."

**Tested** (task 2): same start speed 1000 cm/s, no input, after 0.5 s → downhill 774, flat 0, uphill ≈ 0 (starts sliding back). *(Measured before BrakingFriction was added in task 3.)*

## AC_SurfaceAlignment

| Member | Kind | Tooltip text |
|---|---|---|
| `SurfaceProfile` | variable (`PDA_SurfaceAlignmentProfile`, instance editable, category `Surface`) | Tuning values for wall and loop running. Required. |
| `CharacterMovement` | variable (private) | Owner's CharacterMovement, cached at BeginPlay. |
| `ComputeTargetGravityDirection → TargetDirection` | function | The gravity direction we want this frame: into the floor while on the ground, world-down in the air or when too slow on a steep surface. |
| `UpdateGravityDirection(DeltaSeconds)` | function | On the ground: snaps gravity to the target. In the air: blends towards it at AirRealignSpeed. |
| `EventBeginPlay` | event | Checks the profile, caches CharacterMovement. Disables tick with a warning if something is missing. |
| `EventTick` | event | Calls UpdateGravityDirection. |

### PDA_SurfaceAlignmentProfile — fields (category `Surface`)

| Field | Unit | Default | Tooltip text |
|---|---|---|---|
| `MinWallRunSpeed` | cm/s | 900 | Below this speed the runner can't stick to steep surfaces and falls off. |
| `SteepSurfaceAngle` | degrees | 50 | Surfaces tilted more than this from horizontal count as walls (they need MinWallRunSpeed). |
| `AirRealignSpeed` | — | 4 | How fast gravity returns to straight down while airborne. Higher = snappier. |

**How it works** (oral defense): since UE 5.4, CharacterMovement supports any gravity direction, and "walkable" is judged relative to that gravity. Each frame on the ground we set gravity = `-floorNormal`. On a smooth curve (loop, quarter-pipe) every next piece of floor is only a few degrees steeper than the current one, so it stays walkable and the runner follows the curve all the way round. A sharp 90° corner is *not* followed. That's intended: level design uses curved transitions, as in the genre.

**Comment boxes to add**
- `ComputeTargetGravityDirection`: around *Is Moving On Ground → Return world down*: "In the air: let gravity go back to normal." Around *Dot / Cos / Vector Length / AND*: "Steep and too slow → fall off." Last return: "Stick to the surface: gravity points into it."
- `UpdateGravityDirection`: around the *True* branch: "On the ground: follow the surface instantly." Around the *False* branch: "In the air: blend back smoothly."

**Tested** (task 3, no input, starting at the bottom of the 6 m loop):
- 4500 cm/s → full loop. On the ceiling gravity points up (0, 0, 1), and the runner comes back down the far side at ≈1300 cm/s.
- 3000 cm/s → climbs past vertical (≈110°), slows below MinWallRunSpeed, falls off.

## Abilities (task 4)

### Design: template method
`BP_AbilityBase` (a plain Object, not an actor) owns the **lifecycle**, subclasses only fill in **hooks**. This is Open/Closed: a new move (spin dash, homing attack…) is a new subclass, existing code is never touched.

| BP_AbilityBase member | Kind | Tooltip text |
|---|---|---|
| `OwnerCharacter` | variable | The character this ability acts on. Set by Initialize. |
| `bIsActive` | variable | True while the ability is running. |
| `Initialize(InOwner)` | function | Called once by AC_AbilitySystem when the ability is granted. |
| `TryActivate → bActivated` | function | Starts the ability if it isn't running and CanActivate allows it. **Do not override.** |
| `End` | function | Stops the ability if it is running. **Do not override.** |
| `TickAbility(DeltaSeconds)` | function | Called every frame by AC_AbilitySystem; forwards to OnTick while active. **Do not override.** |
| `CanActivate → bCanActivate` | hook (function) | Override: return false to refuse activation. Base: always true. |
| `OnActivated` / `OnEnded` / `OnTick(DeltaSeconds)` | hooks (events in subclasses) | Override: what the ability does when it starts / stops / each frame while active. Base: nothing. |

| AC_AbilitySystem member | Kind | Tooltip text |
|---|---|---|
| `Abilities` | variable (array of BP_AbilityBase) | Abilities granted to the owner. |
| `GrantAbility(Ability)` | function | Initializes the ability with the owning Character and adds it to Abilities. |
| `EventTick` | event | Calls TickAbility on every granted ability. |

### BP_Ability_SpinBall
| Member | Kind | Tooltip text |
|---|---|---|
| `Config` | variable (`PDA_SpinBallConfig`, default `DA_SpinBall_Default`) | Tuning of the spin ball. |
| `MomentumMovement`, `PreviousProfile`, `BallVisual` | variables (private) | Cached on activation so the ability can restore everything when it ends. |
| `CanActivate` (override) | function | Only on the ground and at MinRollSpeed or more. |
| `OnActivated` | event | Swap the movement profile for the rolling one, crouch (smaller capsule), hide the body, show the ball. |
| `OnEnded` | event | Restore the previous movement profile, stand up, show the body, hide the ball. |
| `OnTick` | event | End below MinRollSpeed; otherwise spin the ball according to speed (angle = distance / radius). |

`PDA_SpinBallConfig` fields (category `SpinBall`): `RollingProfile` (movement profile used while rolling, default `DA_MovementProfile_Rolling`), `MinRollSpeed` (cm/s, 300: below this you can't start rolling and the roll ends), `BallRadius` (cm, 45: used to spin the ball at the right rate).

`DA_MovementProfile_Rolling` = default profile with Acceleration 300 (steering only), GroundFriction 0.5, BrakingDeceleration 150, BrakingFriction 0.1, SlopeGravityMultiplier 1.6.

`AC_MomentumMovement.SwitchMovementProfile(NewProfile)`: tooltip "Use another movement profile from now on (e.g. rolling) and apply it immediately."

Runner changes: CharacterMovement `Can Crouch` = true, `Crouched Half Height` = 45 (ball-sized capsule).

**Comment boxes to add**
- `BP_AbilityBase.TryActivate`: "Template method: lifecycle lives here, subclasses only override the hooks."
- `BP_Ability_SpinBall` EventGraph: one box per event: "Start rolling: swap profile, shrink, show ball", "Stop rolling: restore everything", "Too slow → stop. Otherwise spin the ball: angle = distance / radius."
- `BP_RunnerCharacter` EventGraph: around BeginPlay: "Create and grant abilities (composition root)." Around Possessed: "Our extra input mapping (IA_Spin)." Around IA_Spin: "Hold to roll, release to stand."

**Tested** (task 4, runway, 2500 cm/s, ability auto-activated by a temporary hook): on activation friction 4 → 0.5, braking friction 0.5 → 0.1, crouched, ball visible, body hidden. Coasting deceleration went from ≈1600 to ≈230 cm/s². Below 300 cm/s the ability ended by itself and everything was restored. *The Shift key itself couldn't be pressed by the tools: please check it in Play (hold Shift while running).*

## Speed camera (task 5)

`AC_SpeedCamera` (`Game/Camera`) makes speed *visible*: the faster the runner goes, the further back the camera sits and the wider its field of view. Both changes are smoothed so the camera never jumps.

| Member | Kind | Tooltip text |
|---|---|---|
| `CameraProfile` | variable (`PDA_SpeedCameraProfile`, instance editable) | Tuning of the speed camera. Required. |
| `SpringArm`, `Camera` | variables (private) | The owner's camera boom and camera, found at BeginPlay. |
| `GetSpeedAlpha → Alpha` | function | 0 at SpeedForMinEffect or below, 1 at SpeedForMaxEffect or above, linear in between. |
| `UpdateCamera(DeltaSeconds)` | function | Blends boom length and FOV towards the values for the current speed. |
| `EventBeginPlay` | event | Finds the boom and camera. Missing anything → warning + tick disabled. |
| `EventTick` | event | Calls UpdateCamera. |

`PDA_SpeedCameraProfile` fields (category `Camera`), defaults in `DA_SpeedCamera_Default`:

| Field | Unit | Default | Tooltip text |
|---|---|---|---|
| `SpeedForMinEffect` | cm/s | 600 | Below this speed the camera stays at its "Min" values. |
| `SpeedForMaxEffect` | cm/s | 4000 | At this speed and above the camera reaches its "Max" values. |
| `ArmLengthAtMin` / `ArmLengthAtMax` | cm | 400 / 650 | Camera distance at low / high speed. |
| `FieldOfViewAtMin` / `FieldOfViewAtMax` | degrees | 90 / 110 | Field of view at low / high speed. Wider = feels faster. |
| `InterpSpeed` | — | 3 | How quickly the camera catches up with the target values. |

**Comment boxes to add**: `UpdateCamera`: "Speed → 0..1 → target distance and FOV, smoothed with FInterpTo."

**Tested** (task 5): at rest boom 400 / FOV 90. Held at ≈3930 cm/s, the boom reached 634 within 1 s; after stopping it eased back to 400 / 90.

**Not done on purpose (YAGNI)**: particle trails / speed lines (`AC_SpeedFeedback` in the first plan). They need art assets (Niagara) and add nothing to the code architecture; they can be a later subscriber to the runner's speed.

## World objects (task 6)

All in `Game/World`. Each one is a trigger volume whose *BeginOverlap* calls a single function `HandleOverlap(OtherActor)`. None of them knows `BP_RunnerCharacter` (dependency inversion):

| Asset | Depends on | What it does | Per-instance setting (tooltip text) |
|---|---|---|---|
| `BP_Spring` | engine `Character` | Launches the character along the spring's **up** axis (rotate the spring to aim it). | `LaunchSpeed` (cm/s, 2500): "Speed given to the character, along the spring's up axis." |
| `BP_BoostPad` | engine `Character` | Sets the character's horizontal speed along the pad's **forward** axis, keeps vertical speed. | `BoostSpeed` (cm/s, 3500): "Horizontal speed given along the pad's forward axis." |
| `BP_LaunchRamp` | engine `Character` | Invisible trigger at the lip of a jump ramp: sets the character's velocity to exactly `LaunchSpeed` along the actor's **forward** axis tilted up by `LaunchAngleDeg` (the arrow shows the aim). Fixed launch, so a planned jump always lands in the same place, whatever speed the curved ramp ate. | `LaunchSpeed` (cm/s, 5500): "Exact speed given at take-off, whatever the arrival speed." `LaunchAngleDeg` (degrees, 20): "Take-off angle above the horizontal, along the actor's forward axis." |
| `BP_Ring` | `AC_RingCollector` capability | Spins (RotatingMovement); gives `RingValue` rings to any actor carrying an `AC_RingCollector`, then disappears. | `RingValue` (int, 1): "How many rings this pickup is worth." |
| `AC_RingCollector` | — | Capability component on the runner: `RingCount`, `AddRings(Amount)`, dispatcher `OnRingCountChanged(NewRingCount)` for a future HUD. | — |

Why per-instance variables here and Data Assets elsewhere: a spring's strength is a **level-design** choice that differs for each placed spring, whereas movement tuning is shared by every runner.

**Comment boxes to add**: in each `HandleOverlap`: "Only reacts to engine Characters (spring / boost pad) or to actors with an AC_RingCollector (ring): no dependency on our runner class." In `BP_LaunchRamp.HandleOverlap`, around *Make Rotator / Get Forward Vector*: "Aim = the actor's yaw, tilted up by LaunchAngleDeg (pitch). Both overrides on: the launch replaces the velocity, so the landing is predictable." In `AC_RingCollector.AddRings`: "Count, then announce the new total (UI listens, the collector doesn't know the UI)."

### Test track (`L_Sandbox`, outliner folder `Track`, along +X at Y = -8000)
Boost pad (X = 0) → 8 rings (X = 1500 to 3250) → spring with 5 rings above it (X = 5000) → quarter-pipe (radius 8 m, from X = 9000).

**Tested** (task 6):
- Boost pad: 765 → 3412 cm/s on contact; rings counted while running through the row.
- Spring: launched at ≈2340 cm/s upward, reached 14 m, collected the air rings; landing on it again relaunches.
- Quarter-pipe: entered at ≈2200 cm/s with no input, rode up to ≈42°, then stopped (the engine's brake-to-stop holds it on the slope).

## Open world `L_OpenWorld` (task 8)

| What | Where / value |
|---|---|
| Map | `Game/Maps/L_OpenWorld`: World Partition (streams the map in cells), sky, clouds, fog, lighting from the engine's *Open World* template. **Editor startup map and game default map.** `L_Sandbox` stays for tests. |
| Game mode | World Settings override → `BP_RunnerGameMode`. |
| Terrain | Landscape 2 km × 2 km (2017 × 2017 vertices, scale 100), centred on the origin, created from `art/heightmaps/H_Highlands.png`. |
| Terrain source | `tools/terrain/make_heightmap.py` regenerates the heightmap, a coloured preview and `zones.json` (zone centres in world cm). Height encoding: value = 32768 + metres × 128. |
| Player start | Start plateau, (-64512, -64512, 12250), facing the valley (yaw 45°). |

Zones (see `art/heightmaps/H_Highlands_preview.png`): start plateau 120 m (NW), downhill valley road 110 m → 5 m over ≈1.2 km, landmark mountain 180 m (NE), canyon with a half-pipe profile 25 m deep (E), rolling hills (SW), flat speed plain (S), raised map border.

**How the terrain was made** (oral defense): the MCP tools can't sculpt, so the terrain is described in code (plateau, road, mountain…) as height functions, combined, smoothed (so CharacterMovement never meets sharp edges), and exported as a 16-bit heightmap. The landscape was then created from that file in Landscape mode. Changing the map = editing the script and re-importing.

**Why not copy the template map with the tools**: duplicating a World Partition map only copies the actors loaded in the editor (10 of 138). The terrain cells were lost, so the runner fell through the world. The landscape is therefore created by Unreal itself from the heightmap.

### Zones and structures (task 10)

Built by `tools/ue_mcp/build_zones.py` (layout as code) with `levelkit.py` (parametric pieces made of boxes, prototype-grid materials). Outliner folder `Zones/<Zone>`, 76 actors:

| Zone | Structures |
|---|---|
| `StartPlateau` | `StartGate`: arch over the start of the valley road (landmark). |
| `Valley` | 3 kicker ramps on the road (at 30 %, 55 %, 80 % of its length), 20 m long, +3.5 m. |
| `SpeedPlain` | Half-pipe (8 m radius, 40 m wide), jump gap (kicker + landing ramp), 12 m quarter-pipe wall. |
| `Canyon` | Exit kicker at the north end (towards the mountain). The canyon itself is a half-pipe carved in the terrain. |
| `Mountain` | 50 m summit tower (landmark) + 3 floating steps on the flank (springs below them in task 11). |
| `Hills` | 4 rock landmarks. |

Why build from code: every piece is placed from the terrain height (`ground_z` reads the heightmap, because World Partition doesn't load distant terrain in the editor), so the layout is reproducible and easy to tweak, and nothing floats or sinks by accident. Ramps start 20 cm *under* the terrain so the runner never catches on a lip.

**Tested** (task 10): valley kicker 1 at 4000 cm/s → airborne ≈4.5 m above the ground, clean landing. Half-pipe at 2500 cm/s → climbs ≈3.6 m and comes back.

**Tuning note**: with no input, braking at high speed is strong (BrakingFriction × speed). On long downhill runs, holding the stick or rolling (Shift) keeps the momentum. If it feels too sticky in play, lower `BrakingFriction` in `DA_MovementProfile_Default`.

### Gameplay objects (task 11)

Built by `tools/ue_mcp/build_gameplay.py`, outliner folder `Gameplay/<Zone>`: **173 rings, 6 boost pads, 3 springs**.
- Valley: boost pad at the start, a ring every 25 m down the road, a ring arc over each kicker.
- Routes: ring lines valley → plain → canyon → mountain; boost pads at the valley bottom and towards the canyon.
- Canyon: 3 boost pads (4000 cm/s) heading north, rings along the floor.
- Mountain: a spring 10 m before each floating step, tilted 8° towards it (3000 cm/s), a ring on each step.
- Start plateau: 8 rings around the spawn.

**Tested**: start ring collected (counter = 1); canyon boost pad 1500 → ≈3600 cm/s.

### Downhill feel fix (task 11, after play-testing)

Play-test feedback: "I don't feel the acceleration going downhill". Two causes, both fixed in `AC_MomentumMovement`:
1. **CharacterMovement brakes anything above `MaxWalkSpeed`** while the stick is held, so slope gains were erased. New function `UpdateSpeedCap(DeltaSeconds)` (tooltip: "Raise the speed cap to the current speed so slope gains and launches are kept; the extra speed fades at OverspeedDecay.") sets `MaxWalkSpeed = max(MaxRunSpeed, speed − OverspeedDecay × dt)` every tick (on the ground only until Dec 9, see *Jumps that clear the hills*).
2. **The slope gain arrived one frame late** (`AddImpulse` is only applied during the next movement update, after the cap was computed). `ApplySlopeAcceleration` now adds the gain to the velocity directly (`SetVelocity`).

New profile field `OverspeedDecay` (cm/s², category `Movement|Ground`): "How fast extra speed (above MaxRunSpeed) fades on flat ground while running." Retuned values, closer to the genre's exaggerated slopes: Default `SlopeGravityMultiplier` 2.5, `OverspeedDecay` 100. Rolling `SlopeGravityMultiplier` 3.5, `OverspeedDecay` 50, `BrakingFriction` 0.02.

**Tested** (stick held via `debug_hold_forward.py`): valley road 1500 → ≈4000 cm/s in 6.5 s; flat plain stays at 1500.

### Flow course terrain (task 13)

The course is **data** in `tools/terrain/course.py`: a centreline (spline through control points) and a height profile built only from smooth pieces (steep drop-in, then a crest about every 250 m, pump waves, a finish bowl). Change the course there, nowhere else.

| Script | What it does |
|---|---|
| `tools/terrain/simulate_course.py [running\|rolling]` | 1D speed check along the course with the game's tuning (stick held). Used to tune the profile *before* importing anything. |
| `tools/terrain/make_course_heightmap.py` | Builds `art/heightmaps/H_Course.png` (terrain), `H_Course_preview.png` and `course.json` (centreline every 10 m, world cm, for placing objects). |
| `tools/terrain/check_cross_sections.py` | Prints the terrain profile across the course at regular points. |

Cross-section: 36 m running lane (`FLOOR_HALF` 18 m), curved side walls rising 9 m between 18 and 32 m from the centre (ridable), banking up to ±3 m on the outside of turns, then a smooth blend into rolling hills. Course length 3.3 km, from 130 m (summit, NW) to 0 m (finish bowl, SE).

**Simulated** (stick held, after the first drop): running 1480–5760 cm/s, median 4590, back to run speed only on the biggest crests; rolling 3460–5920 cm/s, median 5420, never below 2000. Chaining (rolling on the way down) is what keeps the speed.

**Tuning applied to match**: `OverspeedDecay` 300 (default and rolling, was 100 / 50) so extra speed must be earned again; rolling `SlopeGravityMultiplier` 3.0 (was 3.5).

### Skill must pay off (after play-testing the course)

Feedback: *"I always lose speed, it doesn't matter how well I play."* Cause: the passive `OverspeedDecay` (3 m/s² in both profiles) ate every gain, so every player ended up at the same speed.

New rule (the genre's core technique): **roll on the way down, stand up to climb.**

| Profile | Downhill × | Uphill × | OverspeedDecay | TopSpeed |
|---|---|---|---|---|
| `DA_MovementProfile_Default` (running) | 2.5 | **0.6** | 300 | 7500 |
| `DA_MovementProfile_Rolling` | 2.0 | **2.0** | **100** | 7500 |

Rolling barely loses speed on flat ground but pays a lot on climbs; running is efficient uphill but fades on flat ground.
`tools/terrain/simulate_strategies.py` compares three players on the course (`tune_strategies.py` searched the values):

| Player | Time | Median speed |
|---|---|---|
| always runs | 60 s | 5950 cm/s |
| always rolls | 66 s | 5450 cm/s |
| **rolls down, runs up** | **50 s** | **7280 cm/s** |

*Validated in simulation; needs a hands-on play-test (the tools can't hold Shift during a run).*

**Second play-test: "still losing speed".** Measured in Play with `test_course_vs_sim.py` (autopilot + `debug_hold_forward` or `debug_auto_roll`, which rolls while descending and stands up while climbing):
1. **Landings threw speed away**: CharacterMovement drops the vertical part of the velocity on landing. New `AC_MomentumMovement.HandleLanded(ImpactNormal)` (tooltip: "On landing, turn the fall into speed along the ground: keeps at least LandingSpeedRetention of the total speed.") called by `BP_RunnerCharacter`'s `EventOnLanded` (the character only routes it). New profile field `LandingSpeedRetention` (0–1, category `Movement|Air`, 0.8 in both profiles). Measured: after the big jump the runner kept ≈5400 cm/s instead of ≈4100.
2. **The kickers on top of the big climbs were the real speed killers**: at 60–75 m/s they threw the runner over the whole downslope (flights of 120 m, landing 30 m off the line on flat ground or a wall). Removed; the climbs are now ridden over and down the far side. Jump pads belong where a gap and a downhill landing are designed for them.

**Ramps, the right way** (play-test request "I still want ramps"): ramps go at the **start of a long descent**, never on a crest, so the jump follows the slope and lands further down the same slope. `build_course.py` places:
- **Cliff set piece** at the start: the start boost pad → `Course_CliffRamp` right at the edge of the summit pad → you fly off the cliff into the 35° drop-in (8 rings trace the fall). Measured: takeoff 3560 cm/s, 55 m flight, landing 4090 (84 % kept), 6190 cm/s at 255 m.
- *(Removed Dec 9: the hill jumps fly over these spots.)* **Downhill ramps** (`Course_Ramp_2..4`, 12 m long, 1.2 m kick, 6-ring arc) at the start of the far side of each big climb (672, 1470, 2530 m: the descents of 65 m or more). Measured: 94–95 % of the speed kept on landing, and the runner speeds up during the flight.

*(The big jump and the crest jumps below were replaced on Dec 9 by one planned jump per hill, see* Jumps that clear the hills*.)*

**The big jump** (play-test request "I want an actual ramp"): a 25 m curved launch ramp (6 m high, ≈25° at the lip) at the bottom of the drop-in (s = 262 m), **aimed** at the course point at s = 445 m rather than along the course heading, because the course curves right after (planned with `tools/ue_mcp/plan_big_jump.py`). The faster you arrive, the further you fly. Measured in Play: take-off ≈5400 cm/s, ≈100 m flight about 10 m above the lip, landing on the course's own descent with 88 % of the speed kept, back to 5700 cm/s. A ring arc traces the trajectory. *(A tabletop landing was tried and removed: the course curves, so a runner on the course met the table's side as a 6 m wall.)*

**More jumps, same recipe** (`CREST_JUMPS` in `build_course.py`, planned with `tools/ue_mcp/plan_crest_jumps.py`): a 20 m ramp (+3 m, ≈19° launch) at the bottom of the valley before the medium crests at ≈930 m and ≈2850 m, aimed at the crest's far side, with a ring arc. Arrive fast and you fly over the top; arrive slow and you meet the rising side (the skill element). The big climbs (26–32 m) are too tall to clear and stay ridden.

**Jump boosters** (play-test idea): a boost pad 15 m before each jump ramp, at 6000 cm/s. Two changes made them work:
- `BP_BoostPad` now sets the horizontal speed to **max(current speed, BoostSpeed)**: a boost pad never slows a faster player down (it used to force 3500 cm/s).
- Boost pads were made **21 m wide** (actor scale Y 14) — undone after play-testing: small pads make aiming part of the skill.

Measured in Play on crest jump 1: 4640 → **5860** cm/s on the booster, take-off 5650, landing at the crest top with 93 % kept, 5750 cm/s on the way down (before the boosters: take-off 3720, landing on the rising side, down to 2600).

*Known: most ramps still lose 3–15 % just before the lip; to be investigated.*

**Bug found while testing it** — when CharacterMovement reports a floor without a valid hit (ramp seams, lips), the floor normal was zero, so gravity snapped to straight down for a few frames and Unreal cut the velocity component pointing up the slope (6025 → 4114 cm/s on the launch ramp). `ComputeTargetGravityDirection` now keeps the current gravity and `ApplySlopeAcceleration` skips the frame when the floor isn't a blocking, walkable hit.

Result in Play (45 s, stick held + autopilot): always running covers **1370 m**, the skilled technique covers **1854 m (+35 %)** and stays ≈7500 cm/s for the first 800 m.

### Jumps that clear the hills (Dec 9)

Play-test feedback: jumps must clearly clear the hills and land on the slope going down; boost pads stay small. Physical ramps alone can't do it: the curved ramp eats 15–40 % of the speed, more the faster you arrive, so the landing point was unpredictable.

| Piece | Where | What it does |
|---|---|---|
| `BP_LaunchRamp` | `Game/World` (see *World objects*) | Invisible trigger at a ramp's lip: exact take-off (`LaunchSpeed`, `LaunchAngleDeg` along the actor's yaw). The curved ramp stays as the part you see and ride. |
| `tools/ue_mcp/plan_crest_jumps.py` | planner | For each hill of `course.HILLS`: searches ramp position (in the valley), aim, angle and speed so the flight stays ≥ 4 m above the terrain until the top and lands on the hill's **far descent**, < 8 m from the racing line, **with the stick held or released** (air control adds ≈ 440 cm/s² of horizontal speed). Prefers soft landings. Writes `art/heightmaps/jumps.json`. Two more rules (Dec 18): the jump's boost pad must lie on ground pitched ≤ 5° (`MAX_PAD_PITCH_DEG`), and a landing must leave the next hill a ramp start with such a pad (+ 60 m runout). |
| `build_course.py` | level | Per jump (`Course/Jumps/JumpN`): curved ramp, launch trigger, small boost pad (scale 1, 6000 cm/s) 15 m before the ramp on its axis, ring arc along the planned flight. Removed: old big jump, crest jumps, downhill ramps at 672 / 1470 / 2530 m. |

Bugs found and fixed on the way (each one was hiding behind the previous one):
1. **The air braked every launch.** `UpdateSpeedCap` only ran on the ground, so in the air `MaxWalkSpeed` stayed at the last ground speed and CharacterMovement braked the runner down to it while the stick was held (5685 → 3270 cm/s in 0.4 s). `EventTick` now runs it always (Sequence). This also fixes springs and boost pads used in the air.
2. **Ramp supports stuck out.** `levelkit.ramp` put the support block's flat top 1 m under the *lip*; on a steep ramp the surface 3.5 m back is lower, so the block poked through and stopped the runner dead (5300 → 150 cm/s). Its top now follows the lowest surface point above it.
3. **Boost pads were obstacles.** Their visual mesh blocked the runner (`QueryAndPhysics`) and they lay flat on slopes, one edge in the air. The `Visual` component is now `NoCollision` (only the trigger matters), and `build_course.py` pitches each pad to the ground.
4. **The test autopilot teleported the runner** (`set_actor_transform` with a position read one poll earlier): that snapped it back 3–6 m every poll and lost it at 335 m. It now only turns it (`look_at`) and steers the velocity, aiming at each pad.

**Measured** (`test_perfect_run.py`, skilled technique, autopilot): finishes in ≈ 66 s (was not finishing); the jumps take off at their planned speed and land **on their descent**, keeping 85–96 % of the speed in the air. Exception: jump 5, when its boost pad is hit (see `docs/PLAN.md`, known issues). Play-tested by hand: "it feels great … playing well feels rewarded".

**Tooltip to add** on `BP_BoostPad`'s `Visual` component: "Look only: no collision, the Trigger does the work."

### High routes (WOW effect 1, Dec 10)

Play-test feedback: "lacks WOW effects, the path is extremely simple". A **high route** is an optional shortcut above the course, built only from existing pieces (no new Blueprint):

| Piece | What it does |
|---|---|
| Spring 1 (`BP_Spring`, scale 2) | On the valley floor, 14 m **left** of a jump's boost pad: centre = ground jump, left = high route. Tilted forward so its up axis points along the route (`LaunchSpeed` along the up axis, both overrides on = exact launch). |
| Landing slab + spring 2 | Floating slab ≈ 15 m up; you land on it and run into spring 2 at its far end (the speed lost on landing doesn't matter: the spring sets the speed). |
| Sky bridge | Floating slabs (10 m wide, 1.5 m gaps, 2° down), 10–22 m above the ground, beside the course over the inside of its curve. A small boost pad (7500 cm/s) just after spring 2's landing zone. |
| Drop (`BP_LaunchRamp`) | Invisible trigger at the bridge's end: exact take-off, so the landing on the far descent of the second hill doesn't depend on the speed you kept on the bridge. |

Routes: **A** 275 m → hill 2's descent (≈ 670 m), **B** 2140 m → hill 8's descent (≈ 2550–2580 m). Each skips two hill jumps; the ground path and `jumps.json` are unchanged.

`tools/ue_mcp/plan_high_routes.py` plans each route as one straight line (seen from above), with the flight model of `plan_crest_jumps.py`: every landing must work with the stick held (air control) or released; a flight that meets the side of a slab or the terrain is rejected; the bridge stays ≥ 10 m above the ground and away from every hill jump's flight. Among valid plans: softest landings and shortest flights (a high route must be fast). Writes `art/heightmaps/high_routes.json`; `build_course.py` builds it in `Course/HighRoutes/RouteX`.

**Class change**: `BP_Spring`'s `Visual` component is now `NoCollision` (like `BP_BoostPad`): a spring is never a bump, only its trigger matters. Tooltip to add on it: "Look only: no collision, the Trigger does the work."

**Tested**: by hand, "feels great". The autopilot (`test_perfect_run.py`) rides route B's springs exactly as planned (take-off 6743 cm/s, lands on the slab) but can't yet complete a route, so the time saved isn't measured (ground path: 9.7 s for 275 → 850 m, 10.6 s for 2140 → 2710 m).

### Course dressing (task 14)

The old zones and gameplay objects (tasks 10–11) were deleted (283 actors) and replaced by `tools/ue_mcp/build_course.py`, which places everything from `course.json` (outliner folder `Course/<Part>`):
- **Start**: player start on the summit pad facing the course, a boost pad into the drop-in, a start gate.
- **Racing line**: a ring every 25 m (152 rings in total with the arcs and the finish).
- **Each big climb** (at 20 %, 44 % and 76 % of the course): a curved kicker on top, a ring arc over the landing (which is on the way down), and a 35 m landmark tower beside it.
- **Relaunch**: a boost pad just after the biggest climb (the slowest spot when running).
- **Finish**: gate and a ring circle in the bowl.

`BP_Ring`'s trigger radius went from 60 cm to 150 cm: at 40–60 m/s, a 60 cm pickup was almost impossible to hit.

**Tested** (stick held + autopilot steering, running, not rolling): drop-in 950 → 6000 cm/s in 3 s; the runner stays within ≈5 m of the racing line through the banked turns; speed breathes 3500–6000 and falls back to run speed on top of the big climbs (as in the simulation for running; rolling is what keeps the speed).

### Asymmetric slopes (part 3)

New profile field `UphillSlopeMultiplier` (category `Movement|Slope`), tooltip: "How strongly slopes slow you down when climbing. Lower than SlopeGravityMultiplier so momentum carries you up walls and cliffs." `ApplySlopeAcceleration` picks `SlopeGravityMultiplier` when the velocity points downhill (dot product with the downhill direction > 0), `UphillSlopeMultiplier` otherwise. Values: Default 0.8, Rolling 1.0 (downhill stays 2.5 / 3.5).

### Ball collisions at the end of ramps (task 11, after play-testing)

Play-test feedback: "as a ball, at the end of a ramp, there are collisions". Three causes found with a frame-by-frame log (`test_ball_kicker.py` + `analyze_ball_log.py`):
1. **The ball can't walk off ledges.** CharacterMovement's `Can Walk Off Ledges When Crouching` is off by default, and rolling = crouched, so the ramp's lip acted like a wall (1496 → 203 cm/s in one frame, then stuck on the edge). Turned **on** in `BP_RunnerCharacter` (CharacterMovement).
2. **Crouched speed cap.** Crouched characters are capped by `MaxWalkSpeedCrouched` (default 300). `ApplyMovementProfile` and `UpdateSpeedCap` now set it to the same value as `MaxWalkSpeed`.
3. **Flat-board ramps on a slope** made a sudden angle change at the entry (a bump). Ramps are now **curved**: 6 segments bending from the ground's slope to the launch angle (`levelkit.ramp`).

After the fixes: the ball climbs the curved kicker smoothly, leaves the lip at ≈1500 cm/s and flies.

> Testing note: with *Use Less CPU when in Background* on, Play runs at ~4 FPS when the editor isn't focused, which creates fake collisions (5 m per frame on a curved ramp). Run `editor_allow_background_play.py` before physics tests. It was switched back on afterwards.

**Tested** (task 8): Play spawns `BP_RunnerCharacter` on the plateau (z ≈ 121 m), walking, no component warnings (`tools/ue_mcp/test_openworld_spawn.py`).

## Art pass of `L_OpenWorld` (Dec 14)

Goal: replace the prototype grid with a real, original look (sunny green highlands, stylized), without moving any
gameplay object. **Every art asset is generated by our own scripts** (no third-party textures or meshes, so no licence
to track): Python draws the textures and meshes, the MCP scripts import them and build the materials.

| Asset | Path | What it is |
|---|---|---|
| `T_Grass_D`, `T_Rock_D`, `T_Dirt_D`, `T_Stone_D` | `Game/Art/Textures` | Tileable colour maps (drawn by `tools/art/make_art_textures.py`) |
| `T_CourseMask` | `Game/Art/Textures` | Whole-map mask, 2 m per pixel: R = racing line, G = large-scale variation (linear, no sRGB) |
| `M_Landscape` | `Game/Art/Materials` | Landscape auto-material: grass, dirt on the racing line, rock on steep slopes, drier grass high up. No painting. |
| `M_CourseSurface` + `MI_Course_Stone / Trim / LaunchRamp / Beacon` | `Game/Art/Materials` | Course pieces: world-aligned stone × colour, optional chevrons (launch ramps), optional glow (tower beacons) |
| `M_Prop` + `MI_Ring_Gold`, `MI_Spring_*`, `MI_BoostPad_Body`, `MI_Rock`, `MI_Tree_*` | `Game/Art/Materials` | Simple prop master: colour, metallic, roughness, glow |
| `M_BoostPadArrows` | `Game/Art/Materials` | Boost pad top panel: cyan chevrons scrolling forward (Time), always glowing |
| `SM_Ring`, `SM_Spring`, `SM_BoostPad` | `Game/Art/Meshes` | Game-object looks (drawn by `tools/art/make_art_meshes.py`) |
| `SM_Rock_A/B/C`, `SM_Pine`, `SM_RoundTree` | `Game/Art/Meshes` | Scenery |
| `Art_PostProcess` | level, folder `Art` | Unbound post-process volume (grade, bloom, exposure speed) |

**Who owns what**
- Look of a world object = its Blueprint's `Visual` component (mesh only, `NoCollision`). The trigger and the
  gameplay values are untouched, so the art can change without touching gameplay (Single Responsibility).
- `BP_Ring` has a `Spin` component (`RotatingMovementComponent`, 120°/s yaw): a pure look, no graph, no Tick code.
  The ring's `Visual` is now `NoCollision` too (it used to block, see the known issues of the jumps).
- Tuning the look never needs a graph edit: change a value in the material instance (or in the script's table and re-run).

**Rebuild order** (all in `tools/`):
`art/make_art_textures.py` → `art/make_art_meshes.py` → `ue_mcp/build_materials.py` → `ue_mcp/build_meshes.py`
→ `ue_mcp/apply_art.py` → `ue_mcp/clear_old_dressing.py` + `ue_mcp/build_course.py` → `ue_mcp/dress_scenery.py`
→ `ue_mcp/setup_lighting.py`.

**Scenery rules** (`dress_scenery.py`): nothing within 32 m of the racing line or 28 m of a jump flight / high route,
trees only below 22° of slope, forests in patches, nothing beyond 380 m from the course. Fixed seed: same layout every run.

**Tooltips to add** (MCP can't): `BP_Ring.Spin`: "Look only: slow turn so a ring reads as a pickup."

## Race structure and HUD (part 4, tasks A1–A2)

Turns the course into a race: **3-2-1-GO, the clock runs, the finish line stops it, a results screen shows time,
rings and medal, Restart reloads the level.** Built and rebuilt by `tools/ue_mcp/build_race.py` (graphs as data in
the script); the finish line is placed by `build_course.py`.

| Asset | Path | Responsibility |
|---|---|---|
| `PDA_RaceConfig` / `DA_Race_OpenWorld` | `Game/Core` / `Game/Data` | Countdown length and medal times of a course. **Tune the race here.** |
| `BP_FinishLine` | `Game/World` | Trigger across the course (60 × 30 × 6 m). Any engine `Character` entering it → dispatcher `OnRunnerCrossed(Runner)`. Knows nothing about races (Observer pattern). Placed *always loaded* (not streamed by World Partition), so the race finds it at BeginPlay. |
| `BP_RaceGameState` | `Game/Core` | The race rules: countdown → race → finished. Owns the clock. Announces every step through dispatchers. Project game state (set in `BP_RunnerGameMode`). |
| `BP_RunnerHUD` | `Game/UI` | UI composition root (project HUD class). Listens to the race and creates / feeds the widgets. |
| `WBP_Countdown`, `WBP_Results` | `Game/UI` | Dumb views: functions that display what they are given. No game logic. |

**Why this split** (oral defense):
- *Single Responsibility*: the finish line only detects, the game state only applies the rules, the HUD only decides
  what is on screen, the widgets only draw.
- *Dependency Inversion*: nothing knows `BP_RunnerCharacter`. The finish line depends on the engine `Character`; the
  game state finds the runner through `Get Player Character` and its rings through the `AC_RingCollector` capability.
- *Events flow up*: finish line → (dispatcher) → game state → (dispatchers) → HUD → widgets. Lower layers never call
  higher ones: the game state has no idea a HUD exists.
- *Open/Closed*: a new course gets its own `DA_Race_…` (medal times) and its own `BP_FinishLine`, zero graph change.
- **Free roam**: a level without a `BP_FinishLine` (`L_Sandbox`) has no countdown and no freeze, so the sandbox tests
  are unchanged.

### PDA_RaceConfig — fields

| Field | Unit | `DA_Race_OpenWorld` | Category | Tooltip text |
|---|---|---|---|---|
| `CountdownSeconds` | s (int) | 3 | `Race|Start` | Seconds counted down before GO. The runner is frozen meanwhile. |
| `GoldTimeSeconds` | s | 75 | `Race|Medals` | Finish at or under this time for gold. (The autopilot's perfect run: ≈ 66–72 s.) |
| `SilverTimeSeconds` | s | 90 | `Race|Medals` | Finish at or under this time for silver. |
| `BronzeTimeSeconds` | s | 110 | `Race|Medals` | Finish at or under this time for bronze. Slower = no medal. |

### BP_FinishLine

| Member | Kind | Tooltip text |
|---|---|---|
| `Trigger` | Box component | The finish line: wide and tall so it can't be missed at full speed. |
| `OnRunnerCrossed(Runner)` | dispatcher | A Character crossed the finish line. The race listens to it; the finish line doesn't know who listens. |
| `HandleOverlap(OtherActor)` | function | Only engine Characters count: announce them through OnRunnerCrossed. |

### BP_RaceGameState

| Member | Kind | Category | Tooltip text |
|---|---|---|---|
| `RaceConfig` | variable (`PDA_RaceConfig`, default `DA_Race_OpenWorld`) | `Race` | Countdown length and medal times of this course. Required. |
| `CountdownRemaining` | variable (int, s) | `Race|State` | Seconds left before GO. 0 once the race has started. |
| `RaceStartTimeSeconds` | variable (float, s) | `Race|State` | Game time at GO. |
| `FinalTimeSeconds` | variable (float, s) | `Race|State` | Race time when the finish line was crossed. 0 until then. |
| `bIsRaceRunning` | variable | `Race|State` | True between GO and the finish line. |
| `bIsRaceFinished` | variable | `Race|State` | True once the finish line has been crossed. |
| `CountdownTimer` | variable (timer handle) | `Race|State` | The looping 1 s countdown timer, cleared at GO. |
| `OnCountdownTick(SecondsLeft)` | dispatcher | | One second of the countdown has passed (3, 2, 1). |
| `OnRaceStarted` | dispatcher | | GO: the clock runs and the runner can move. |
| `OnRaceFinished(TimeSeconds, RingCount, Medal)` | dispatcher | | The finish line was crossed: final time, rings collected and medal won. |
| `ListenToFinishLines → bFoundFinishLine` | function | | Binds FinishRace to every BP_FinishLine of the level. False = no finish line: free roam, no race. |
| `BeginCountdown` | function | | Freezes the runner, announces the first second and starts the 1 s countdown timer. |
| `TickCountdown` | function | | Called every second by the timer: announces the seconds left, or starts the race at 0. |
| `StartRace` | function | | GO: notes the start time, releases the runner, announces OnRaceStarted. |
| `FinishRace(Runner)` | function | | Bound to every finish line. Stops the clock (once), works out rings and medal, announces OnRaceFinished. |
| `GetElapsedTimeSeconds → Seconds` | function (getter) | | Race time so far; the final time once finished; 0 before GO. |
| `GetMedalForTime(TimeSeconds) → Medal` | function (getter) | | Gold / Silver / Bronze medal or No medal, from RaceConfig's medal times. |
| `GetRingCount(Runner) → RingCount` | function (getter) | | Rings carried by the runner's AC_RingCollector; 0 if it has none. |
| `SetRunnerFrozen(bFrozen)` | function | | Stops or restarts the player character's CharacterMovement tick (no input, no gravity while frozen). |
| `RestartRace` | function | | Reloads the current level: a fresh race. Called by the Restart button (and later the pause menu). |
| `EventBeginPlay` | event | | Listen to the finish lines; if there is one, start the countdown on the next frame. |

**Comment boxes to add**
- `EventGraph`: "No finish line = free roam (sandbox). The countdown starts one frame late so every listener (HUD) has bound in its own BeginPlay before the first OnCountdownTick."
- `ListenToFinishLines`: around the loop: "Observer: the race subscribes to the finish lines; a finish line never knows the race."
- `BeginCountdown`: around *Set Timer by Event*: "Create Event → TickCountdown: called every second until GO."
- `FinishRace`: around the *Branch*: "Only the first crossing counts." Around *Call OnRaceFinished*: "Announce the result; the HUD decides how to show it."
- `SetRunnerFrozen`: "Pausing the movement tick (rather than Disable Movement) survives the pawn's restart at the start of Play, which puts the movement mode back to Walking."

### BP_RunnerHUD (UI composition root)

| Member | Kind | Category | Tooltip text |
|---|---|---|---|
| `CountdownWidget` | variable (`WBP_Countdown`) | `UI` | The 3-2-1-GO widget, created when a race is found. |
| `ListenToRace` | function | | If the game state is a BP_RaceGameState: create the countdown widget and bind the three race dispatchers. Otherwise (free roam) do nothing. |
| `HandleCountdownTick(SecondsLeft)` | function | | Bound to OnCountdownTick: show the number. |
| `HandleRaceStarted` | function | | Bound to OnRaceStarted: show GO!. |
| `HandleRaceFinished(TimeSeconds, RingCount, Medal)` | function | | Bound to OnRaceFinished: results screen on, mouse cursor on, keyboard/mouse go to the menu. |

| `RaceState` | variable (`BP_RaceGameState`) | `UI` | The race, if this level has one. Read every frame for the clock. |
| `HudWidget` | variable (`WBP_HUD`) | `UI` | The always-on HUD: time, rings, speed. |
| `CreateHudWidget` | function | | Create WBP_HUD and put it on screen. |
| `ListenToRunner` | function | | Find the AC_RingCollector of the player pawn, show its count and bind OnRingCountChanged. Prints a warning if the pawn has none. |
| `HandleRingCountChanged(NewRingCount)` | function | | Bound to OnRingCountChanged: show the new count. |
| `UpdateSpeedDisplay` | function | | Every frame: push the pawn's speed to WBP_HUD. |
| `UpdateTimeDisplay` | function | | Every frame: push the race clock to WBP_HUD (nothing in free roam). |
| `EventBeginPlay` | event | | HUD widget, then listen to the race, then (one frame later, once the pawn is possessed) listen to the runner. |
| `EventTick` | event | | Speed and time change every frame, so they are pushed every frame. |

**Comment boxes**: `ListenToRace`: "Create Event → Handle… functions: the HUD reacts to the race, the race never calls the HUD."
`ListenToRunner`: "Rings come from the AC_RingCollector capability, not from the runner class (Dependency Inversion)."
`EventTick`: "The only per-frame UI work: values with no event (speed, clock). Rings use the dispatcher."

### Widgets

| Widget | Member | Tooltip text |
|---|---|---|
| `WBP_Countdown` | `GoDisplaySeconds` (float, s, 1.0, category `UI`) | How long GO! stays on screen. |
| | `ShowSecondsLeft(SecondsLeft)` | Display a countdown number. |
| | `ShowGo` | Display GO!, then remove the widget after GoDisplaySeconds. |
| | `HideCountdown` | Remove the widget from the screen (called by ShowGo's timer). |
| `WBP_Results` | `ShowResults(TimeSeconds, RingCount, Medal)` | Fill in the time (mm:ss.cc), rings and medal; put keyboard focus on Restart. |
| | `RequestRestart` | Ask the race to restart (the widget doesn't know how). Called by the Restart button. |
| `WBP_HUD` | `KmPerHourPerCmPerSecond` (float, 0.036, category `UI`) | Unit conversion for the speed display: km/h = cm/s × this. |
| | `ShowTime(TimeSeconds)` | Display the race clock (mm:ss.cc). |
| | `ShowRingCount(RingCount)` | Display "Rings N". |
| | `ShowSpeed(SpeedCmPerSec)` | Display the speed in km/h, rounded. |

Layout (rebuilt by the script): `WBP_Countdown` = one 160 pt gold number at 30 % of the screen height. `WBP_Results` =
centred dark panel: FINISH!, Time, Rings, Medal, a Restart button (Enter or click). `WBP_HUD` (task A2) = clock
top-left (48 pt), gold ring count under it (36 pt), speed in km/h bottom-right (48 pt).

**Tested** (`test_race.py`, 6/6 with A2: the HUD clock runs, the speed shows while falling, putting the runner on a
ring turns the counter to 1): frozen during the countdown (lifted 2 m, stays in the air), free after GO (falls),
the finish line stops the clock and the results screen shows (cursor on). `test_perfect_run.py` now waits for GO and
reports the race clock: 71.6 s, stopped by the finish line. `check_all.py`: 0 (it now compiles the widgets too).

**Known limits**: medals are text, not an enum (`E_Medal` would be cleaner, but the MCP tools can't create enums);
the getters are not marked *Pure* (see *Known tool limitations*). The finish line is the only way to end a race: falling off
the map is handled by checkpoints (task A3).

## Checkpoints and respawn (part 4, task A3)

**Pass a checkpoint and it becomes your respawn point. Fall off the world and you're put back there; stuck, press
R (gamepad Y) to go back yourself.** The race clock keeps running: a respawn costs time, that's the penalty.
Built by `tools/ue_mcp/build_checkpoints.py`; placed by `build_course.py` (`--checkpoints-only` for just these).

| Asset | Path | Responsibility |
|---|---|---|
| `AC_CheckpointTracker` | `Game/World` | Capability component on the runner: remembers the respawn point and the last checkpoint index, respawns its owner. Same idea as `AC_RingCollector`. |
| `BP_Checkpoint` | `Game/World` | Trigger across the course (60 × 30 × 6 m). Tells the tracker of whoever crosses it: "checkpoint N, respawn here". |
| `BP_OutOfBounds` | `Game/World` | Trigger (1 m cube, scaled per placed instance). Respawns whoever enters it. Placed as one safety net 30–50 m under the lowest terrain, as big as the map, always loaded. |
| `IA_RespawnAtCheckpoint` | `Game/Input` | R / gamepad Y in `IMC_Runner`. `BP_RunnerCharacter` will route it to `CheckpointTracker.RespawnAtCheckpoint` (**not wired yet**: the graph tools only see a new input action after an editor restart; then re-run `build_checkpoints.py`). |

Placement (`build_course.py`): 5 checkpoints, 15 m after the landings of jumps 1, 3, 5, 6 and 8 (≈ every 500 m),
still on the descent, so a respawned runner picks up speed again. Each has two small beacon towers 36 m left and
right (beyond the ridable side walls).

**Why this design** (oral defense):
- *Dependency Inversion*: checkpoints and the net only know the `AC_CheckpointTracker` capability. Any actor
  carrying one can use checkpoints; no world object knows `BP_RunnerCharacter`.
- *Single Responsibility*: the tracker remembers and teleports; checkpoints only say "you're here"; the character
  only routes the key; the HUD only shows the message.
- *Why a trigger net, not a height check every frame*: no Tick, no level-specific number in the component, and a
  designer can drop extra `BP_OutOfBounds` volumes anywhere (pits, off a high route) without touching a graph.
- *Why no automatic "stuck" detection*: standing still is normal during the countdown and on the results screen, and
  the tracker would have to know about the race to tell. The R key is simpler and the player decides (KISS).

### AC_CheckpointTracker

| Member | Kind | Category | Tooltip text |
|---|---|---|---|
| `RespawnTransform` | variable (Transform) | `Checkpoint` | Where the owner reappears: the last checkpoint's respawn point, or its start position. |
| `LastCheckpointIndex` | variable (int) | `Checkpoint` | Index of the last checkpoint reached; 0 = the start. |
| `OnCheckpointReached(CheckpointIndex)` | dispatcher | | A new checkpoint became the respawn point. The HUD listens. |
| `OnRespawned` | dispatcher | | The owner was just put back at the respawn point. |
| `RememberStart` | function | | Makes the owner's starting position checkpoint 0. Called at BeginPlay. |
| `ReachCheckpoint(CheckpointIndex, NewRespawnTransform)` | function | | Called by BP_Checkpoint. Only a higher index counts, so running back through an older checkpoint changes nothing. |
| `RespawnAtCheckpoint` | function | | Teleports the owner to RespawnTransform, stops it and turns the camera to face the course. |

**Comment boxes**: `ReachCheckpoint`: "Checkpoints only count forwards." `RespawnAtCheckpoint`: "Teleport, stop, face the course (the camera follows the controller's rotation)."

### BP_Checkpoint / BP_OutOfBounds

| Member | Kind | Tooltip text |
|---|---|---|
| `BP_Checkpoint.CheckpointIndex` | int, instance editable, category `Checkpoint` | Order of this checkpoint along the course (1, 2, 3…). Higher = further. |
| `BP_Checkpoint.RespawnHeightCm` | float, 150, category `Checkpoint` | The runner reappears this high above the checkpoint's origin (on the ground), so it never spawns inside the floor. |
| `BP_Checkpoint.HandleOverlap(OtherActor)` | function | Actors with an AC_CheckpointTracker get this checkpoint as their respawn point. |
| `BP_OutOfBounds.HandleOverlap(OtherActor)` | function | Actors with an AC_CheckpointTracker are put back at their last checkpoint. |

**Comment box** in both `HandleOverlap`: "Only actors carrying an AC_CheckpointTracker react: no dependency on our runner class."

### HUD additions
- `WBP_HUD`: `MessageText` (centre, 22 % from the top); `MessageDisplaySeconds` (float, s, 1.5, category `UI`, tooltip "How long a message such as 'Checkpoint 2' stays on screen."); `ShowCheckpointReached(CheckpointIndex)` (tooltip "Show 'Checkpoint N', cleared after MessageDisplaySeconds."); `ClearMessage` (tooltip "Empty the message line. Called by ShowCheckpointReached's timer.").
- `BP_RunnerHUD`: `ListenToRunner` was split into `ListenToRings` and `ListenToCheckpoints` (tooltip "Find the AC_CheckpointTracker of the player pawn and bind OnCheckpointReached."); `HandleCheckpointReached(CheckpointIndex)` (tooltip "Bound to OnCheckpointReached: show the message.").

**Tested** (`test_race.py`, 8/8): put on checkpoint 1, the tracker index becomes 1 and the HUD says "Checkpoint 1";
dropped into the net, the runner is back 1.2 m from checkpoint 1. Perfect run still finishes (73.0 s on the race clock).
*Seen once in ~6 runs: the "frozen during the countdown" check failed when Play took unusually long to start (1.2 s);
it passed in every other run.*

## Hazards and hits (part 4, tasks B7–B8)

**Spike strips beside the racing line and boulders rolling across the lane. Touch one and you keep only half your
speed, get hopped up a little, and can't be hit again for 1 s.** Nothing is lost or dropped: the penalty is time
(original rule, no collectible scattering). Built by `tools/ue_mcp/build_hazards.py`; placed by `build_course.py`
(`--hazards-only` for just these).

| Asset | Path | Responsibility |
|---|---|---|
| `PDA_HitConfig` / `DA_Hit_Default` | `Game/World` / `Game/Data` | How much a hit costs. **Tune the penalty here.** |
| `AC_HitReceiver` | `Game/World` | Capability component on the runner: "I can be hit". Slows its owner down, knocks it up, then ignores hits for a moment. Dispatcher `OnHit(Source)`. Same idea as `AC_RingCollector`. |
| `BP_HazardBase` | `Game/World` | The rule shared by every hazard: when any of its components touches an actor carrying an `AC_HitReceiver`, call `ReceiveHit`. Has no shape of its own. |
| `BP_Hazard_Spikes` | `Game/World` | Child of `BP_HazardBase`: a yellow warning plate (look only) with 2 staggered rows of 6 red spikes (6 m × 2 m). Static. |
| `BP_Hazard_Boulder` | `Game/World` | Child of `BP_HazardBase`: a 2.6 m ball moved back and forth by the engine's `InterpToMovement` (`Travel`, ping-pong, 2.5 s per crossing). No graph, no Tick. |
| `MI_Hazard_Spikes`, `MI_Hazard_Warning`, `MI_Hazard_Boulder` | `Game/Art/Materials` | Red glowing spikes, yellow plate, dark red-brown boulder (instances of `M_Prop`): danger reads at a glance. |

Placement (`build_course.py`, `SPIKE_STRIPS` and `BOULDER_CROSSINGS_M`): 7 spike strips 7 m left or right of the
racing line, lying on the slope, ≥ 40 m from boost pads and jump ramps, off the way to the high routes' springs and away from checkpoint
respawns; 3 boulders (180 m, 1760 m, 3080 m) crossing 24 m of lane. The ring line in the centre stays clear of spikes:
the risk is cutting corners or drifting wide; boulders cross the ring line and must be timed.

**Why this design** (oral defense):
- *Dependency Inversion*: hazards only know the `AC_HitReceiver` capability, never `BP_RunnerCharacter`. The receiver
  only knows the engine `Character` (for `Launch Character`).
- *Open/Closed* + *Liskov*: a new hazard is a new child of `BP_HazardBase` that only adds components and defaults
  (spikes, boulder: zero graph). Every child keeps the parent's contract "touch me = one hit".
- *Single Responsibility*: hazards detect, the receiver applies the penalty, the Data Asset holds the numbers, the
  engine movement components move the boulder.
- *Why the base listens to Actor Begin Overlap* instead of a `Trigger` box like the other world objects: each child
  has a different shape (a row of spikes, a ball), so the hitting shape is the child's own meshes (collision preset
  `OverlapAllDynamic`, *Generate Overlap Events* on). Still one function `HandleOverlap(OtherActor)`, like every
  world object.
- *Why a grace period*: a runner crossing a strip touches several spikes and leaves and re-enters overlaps; without it
  one strip would cost the speed several times.
- *Why the boulder doesn't spin*: a `RotatingMovement` on the same root throws `InterpToMovement` off its path, and a
  plain-coloured ball shows no rotation anyway (KISS).
- *Why each placed boulder has its own path*: `InterpToMovement` control points are offsets in **world** axes (engine
  rule), so `build_course.py` writes each boulder's crossing into its `Travel` component. Placing one by hand: move
  the actor to one side of the lane, then edit `Travel → Control Points` (the editor draws the path).

### PDA_HitConfig — fields (category `Hit`)

| Field | Unit | `DA_Hit_Default` | Tooltip text |
|---|---|---|---|
| `SpeedKeptFraction` | 0–1 | 0.5 | Share of the horizontal speed kept after a hit (0.5 = half). |
| `KnockUpSpeedCmPerSec` | cm/s | 600 | Upward speed given by a hit: a small hop that shows you were hit. |
| `InvulnerableSeconds` | s | 1.0 | After a hit, further hits are ignored for this long. |

### AC_HitReceiver

| Member | Kind | Category | Tooltip text |
|---|---|---|---|
| `HitConfig` | variable (`PDA_HitConfig`, default `DA_Hit_Default`) | `Hit` | How much a hit costs. Required. |
| `bIsInvulnerable` | variable (bool) | `Hit` | True during the grace period after a hit: hits are ignored. |
| `OnHit(Source)` | dispatcher | | The owner was just hit by Source. For feedback (HUD, sound, VFX); the receiver doesn't know who listens. |
| `ReceiveHit(Source)` | function | | Called by hazards (and later enemies). Outside the grace period: slow the owner down, start the grace period, announce OnHit. |
| `SlowDownOwner` | function | | Keep SpeedKeptFraction of the owner's horizontal speed and replace its vertical speed by a small hop. The owner must be a Character. |
| `BeginInvulnerability` | function | | Start the grace period; a timer ends it after InvulnerableSeconds. |
| `EndInvulnerability` | function | | End the grace period (called by BeginInvulnerability's timer). |

**Comment boxes**: `ReceiveHit`, around the *Branch*: "One hit, then a short grace period: crossing a strip touches several spikes." `SlowDownOwner`, around *Launch Character*: "Both overrides on: the new velocity replaces the old one (kept share of the horizontal speed + a hop)." `BeginInvulnerability`, around *Set Timer by Event*: "Create Event → EndInvulnerability: no Tick needed."

### BP_HazardBase and children

| Member | Kind | Tooltip text |
|---|---|---|
| `BP_HazardBase.HandleOverlap(OtherActor)` | function | Unless TryDefeat says the hazard was beaten, actors carrying an AC_HitReceiver are hit by this hazard. |
| `BP_HazardBase.TryDefeat(OtherActor) → bDefeated` | function (hook, B9) | Override in a child that can be beaten (enemies). Base: always false, a plain hazard can't be beaten. |
| `BP_Hazard_Spikes.Plate` | Static mesh | Warning plate under the spikes. Look only (no collision). |
| `BP_Hazard_Spikes.Spike_R_C` | Static mesh (×12) | One spike. Overlaps pawns: touching it is a hit. |
| `BP_Hazard_Boulder.Body` | Static mesh | The boulder. Overlaps pawns: touching it is a hit. |
| `BP_Hazard_Boulder.Travel` | InterpToMovement | Moves the boulder back and forth across the lane. Control points are world-axis offsets, set per placed boulder. |

**Comment box** in `BP_HazardBase`: `EventGraph`: "Any component of a child (spike, boulder) touching an actor starts this: children only add shapes, never graphs." `HandleOverlap`: "Template method: ask TryDefeat first, hit otherwise. Only actors carrying an AC_HitReceiver are hit: no dependency on our runner class."

**Tested** (`test_hazards.py`, 5/5): runner sent into spike strip 1 at 30 m/s → ≈ 10 m/s 0.25 s later (half, plus
ground friction) and moving up; dropped back on the strip at once → no new hop; grace period over after 1 s; boulder 1
moves ≈ 5 m in 0.5 s; touching it is a hit. `test_race.py` 8/8 (its checkpoint lookup now uses the exact label).
`test_perfect_run.py` now lists every hazard hit. It finished in 92.1 s (one hit, on spike strip 1, which sat on the way
to high route A's spring: moved to the other side) and later runs touch no hazard. **Known, older than the hazards:**
when the autopilot hits jump 5's boost pad (1405 m), the runner flies ≈ 320 m instead of ≈ 160 m, then misses high
route B's spring 1 and gets stuck at 2236 m. The same happens with every hazard removed from the level (checked: 1 run
finished in 69.8 s, 1 stuck at 2236 m), so the perfect run only finishes when that pad is missed.

### Jump 5 overshoot fixed (Dec 18)

**Cause (real gameplay, not the autopilot):** `plan_crest_jumps.py` plans the hills in order, and a ramp may only
start 60 m after the previous landing. Jump 4 landed at 1330 m, so jump 5's ramp started at 1420 m, 70 m up the climb,
and its boost pad lay on a 24° slope. `BP_BoostPad` keeps the vertical speed, so on that slope the pad threw the runner
into the air: it took off **at the pad** and flew over the 1.15 m ramp and its `BP_LaunchRamp` trigger (≈ 7500 cm/s at
24° → lands ≈ 1730 m, as seen). Then the autopilot reached high route B late, missed spring 1 and kept holding the
route's axis into its slab (stuck at 2236 m).

**Fixes:**
- `plan_crest_jumps.py`: a jump's boost pad must lie on ground pitched ≤ 5° (`MAX_PAD_PITCH_DEG`, `pad_pitch_deg`), and
  a landing must leave the next hill a ramp start with such a pad (`latest_flat_ramp_start` − 60 m runout). Re-planned:
  jumps 1–2 and 6–9 unchanged; jump 3 → ramp 860 m, lands 1060–1070; jump 4 → ramp 1130 m, lands 1290–1310; jump 5 →
  ramp 1370 m (pad 1355 m, flat), 34° at 5250 cm/s, lands 1560–1590 m. `build_course.py` reads `PAD_BEFORE_RAMP_CM`
  from the planner (one source). Spike strip 2 moved 1350 → 1645 m (it was now 5 m from jump 5's pad).
- `test_perfect_run.py`: when the runner passes a high route's spring 1 without touching it (still on the ground 3 m
  past it, closest pass > 1.5 m), the autopilot gives the route up and rides the ground jump, as a player would. The
  report prints "GIVEN UP".

**Measured** (`test_perfect_run.py`, 3 runs in a row on the final layout): all finish, race clock 66.1 / 69.7 / 64.8 s;
jump 5 lands on its descent (≈ 1587 m) every run, with or without its pad; route B completed once (12.4 s from spring 1
to the bottom of hill 8), given up the other times.

## Enemies to bounce on (part 4, task B9)

**Thornbugs patrol across the ring line on five descents. Roll into one (spin ball) or land on it and it pops: you
bounce up and keep your speed. Touch it standing up and it's a normal hit (half speed, hop, 1 s grace).** That gives
the spin ball a use beyond going fast. Built by `tools/ue_mcp/build_enemies.py` (after `build_hazards.py`); placed by
`build_course.py` (`--enemies-only` for just these).

| Asset | Path | Responsibility |
|---|---|---|
| `AC_AttackState` | `Game/World` | Capability component on the runner: "is my owner attacking right now?". `BP_Ability_SpinBall` switches it on when the roll starts and off when it ends. Enemies read it. |
| `PDA_EnemyConfig` / `DA_Enemy_Thornbug` | `Game/World` / `Game/Data` | Bounce speed and stomp margin of the thornbug. **Tune it here.** |
| `BP_Enemy_Thornbug` | `Game/World` | Child of `BP_HazardBase`: purple beetle (shell, red thorns forward and to the sides, glowing eyes) patrolling 8 m across the lane (`Patrol`, `InterpToMovement`, 1.6 s per crossing). Overrides `TryDefeat`. |
| `MI_Enemy_Shell`, `MI_Enemy_Eye` | `Game/Art/Materials` | Instances of `M_Prop`; the thorns reuse `MI_Hazard_Spikes` (red = dangerous, everywhere). |

Placement (`build_course.py`, `ENEMY_PATROLS_M`): 120, 1720, 1805, 3000 and 3120 m, facing up the course (thorns
towards the runner), patrolling 4 m either side of the ring line, on descents where a skilled player rolls anyway.

**Why this design** (oral defense):
- *Dependency Inversion*: the enemy knows the engine `Character` (to bounce it, like `BP_Spring`) and the
  `AC_AttackState` capability. It never knows `BP_Ability_SpinBall` or `BP_RunnerCharacter`. The spin ball only knows
  the capability too, and does nothing if its owner has none.
- *Why a capability flag, not the crouch state* (the spin ball crouches): reading "crouched" would be a hidden coupling
  (a future crouch-slide would suddenly defeat enemies). The flag says what it means, and a future attack move (air
  dash, homing dash) only has to switch it on.
- *Template method + Liskov*: `BP_HazardBase.HandleOverlap` asks the hook `TryDefeat` first and hits otherwise. The base
  answers false, so spikes and boulders behave exactly as before; the thornbug overrides only the hook. Same pattern as
  `BP_AbilityBase` (lifecycle in the base, hooks in the children). The override replaces the parent's answer on purpose
  (no Parent call: the parent only says "can't be beaten").
- *Single Responsibility*: the bug decides whether it is beaten (`IsDefeatedBy` = attacking or stomping) and bounces
  the runner; the receiver still owns the hit penalty; the Data Asset owns the numbers.
- *Stomp rule*: falling **and** the runner's centre at least `StompHeightCm` (130) above the bug's base. A standing
  runner's centre is ≈ 96 cm up and running downhill always means falling, so a lower margin would turn every
  downhill touch into a stomp.

### PDA_EnemyConfig — fields (category `Enemy`)

| Field | Unit | `DA_Enemy_Thornbug` | Tooltip text |
|---|---|---|---|
| `BounceSpeedCmPerSec` | cm/s | 1400 | Upward speed given to the runner when it beats the enemy. The horizontal speed is kept. |
| `StompHeightCm` | cm | 130 | A falling runner whose centre is at least this high above the enemy's base is landing on it. Higher than a standing runner (≈ 96). |

### AC_AttackState

| Member | Kind | Category | Tooltip text |
|---|---|---|---|
| `bIsAttacking` | variable (bool) | `Attack` | True while an attack move (the spin ball) is running. |
| `SetAttacking(bAttacking)` | function | | Called by attack abilities when they start and end. |
| `IsAttacking → bAttacking` | function (getter) | | Is the owner attacking right now? Read by enemies. |

### BP_Ability_SpinBall addition

| Member | Kind | Tooltip text |
|---|---|---|
| `SetOwnerAttacking(bAttacking)` | function | Tell the owner's AC_AttackState (if it has one) that the roll is an attack, or no longer. |

Called first thing in `OnActivated` (true) and `OnEnded` (false). **Comment box** around it in both events: "The roll
is an attack: enemies read AC_AttackState, they never know this ability."

### BP_Enemy_Thornbug

| Member | Kind | Category | Tooltip text |
|---|---|---|---|
| `EnemyConfig` | variable (`PDA_EnemyConfig`, default `DA_Enemy_Thornbug`) | `Enemy` | Bounce speed and stomp margin. Required. |
| `Body`, `ThornFront`, `ThornLeft`, `ThornRight` | Static meshes | | The bug. Overlap pawns: touching any of them starts the contact rule. |
| `EyeLeft`, `EyeRight` | Static meshes | | Look only (no collision). |
| `Patrol` | InterpToMovement | | Walks the bug back and forth across the lane. Control points are world-axis offsets, set per placed bug. |
| `TryDefeat(OtherActor) → bDefeated` | function (override) | | A Character that is attacking or landing on the bug beats it: bounce the runner, remove the bug. Anyone else: not beaten (the base then hits them). |
| `IsDefeatedBy(Runner) → bDefeated` | function | | True if the runner is attacking or stomping. |
| `IsRunnerAttacking(Runner) → bAttacking` | function | | Reads the runner's AC_AttackState; false if it has none. |
| `IsRunnerStomping(Runner) → bStomping` | function | | Falling, with its centre at least StompHeightCm above the bug's base. |
| `BounceRunner(Runner)` | function | | Launch the runner up at BounceSpeedCmPerSec, keeping its horizontal speed. |

**Comment boxes**: `TryDefeat`: "Beaten = bounce the runner and disappear; not beaten = the base class hits the runner."
`IsRunnerAttacking`: "Capability, not class: any actor with an AC_AttackState can attack." `BounceRunner`: "Z override
only: the runner keeps its horizontal speed."

**Tested** (`test_enemies.py`, 4/4, switches `debug_auto_roll` on and off itself): dropped on a bug → gone, runner
bounced up (≈ 9 m/s 0.35 s later), not hit; touching one standing up → hit, bug still there; rolling down the first
descent → `AC_AttackState` on; rolling into bug 1 → gone, bounced up. The test slows the bug's patrol first (its
`Duration` set to 1000 s): a script with ~0.3 s of delay can't land on a bug walking at 5 m/s. `test_hazards.py` 5/5
(once 4/5: the runner stopped dead at spike strip 1 right after the course rebuild, passed on the re-run),
`test_race.py` 8/8, `check_all.py` 0.
`test_perfect_run.py` (with the enemies) finishes: race clock 75.7 s, bounced by the bugs on the way (79 m flight off
bug 5 at 3120 m), one hit on spike strip 4 (1840 m) 35 m after bug 3, while landing 4.5 m off the line. That pairing is
a fair risk for a player who rolls through bug 3 off-centre; move bug 3 or strip 4 if play-testing finds it mean.

## Loop on the course (part 4, task C10)

**A 20 m corkscrew loop on the straight finish stretch (3140 m), 8 m right of the ring line. Hit its boost pad and the
loop carries you round on momentum, over the top, and puts you down 16 m to the left, on the other side of the line.
Stay on the line and you pass underneath it.** Geometry from `levelkit.corkscrew`, placed by `build_course.py`
(`--loop-only` for just the loop).

**Why a corkscrew:** a flat loop's way down sits on its own way in (the runner stops dead against it, seen in task 5).
This band follows a helix: one turn, drifting `LOOP_SHIFT_CM` (16 m) sideways. On a cylinder, a runner held to the
surface follows a helix by itself, so entering straight is enough. 72 segments (5° each): with 36 the joints are visible.

| `build_course.py` constant | Value | Meaning |
|---|---|---|
| `LOOP_S_M` / `LOOP_LANE_M` | 3140 / −8 | Where the loop starts on the course, and its entry lane (m from the ring line, + = left). |
| `LOOP_RADIUS_CM` / `LOOP_WIDTH_CM` / `LOOP_SHIFT_CM` | 1000 / 800 / 1600 | Loop size, band width, sideways drift over the turn. |
| `LOOP_PAD_BEFORE_M` / `LOOP_BOOST_SPEED` | 15 / 7000 | The loop's own boost pad (a `BP_BoostPad` with `BoostSpeed` 7000 cm/s): the speed that carries the runner round. |

### Momentum only on steep ground

**Problem found:** the template's `Move` turns the stick into a world-horizontal direction (camera yaw). On a wall or a
ceiling that direction is wrong, and holding the stick pulled the runner off the band at ≈ 80°: it flew 70 m up. With
no stick it rode the loop every time. **Rule chosen:** on steep ground (tilted more than `SteepSurfaceAngle`, 50°) the
stick does nothing; the runner keeps the speed it brought, as in the genre. Same angle as "too slow on a wall → fall
off", so one number in `DA_SurfaceAlignmentProfile` sets both.

| Member | Kind | Tooltip text |
|---|---|---|
| `AC_SurfaceAlignment.IsOnSteepSurface → bSteep` | function | True on the ground when the floor is tilted more than SteepSurfaceAngle (walls, loops, ceilings). The stick is ignored there. |
| `BP_RunnerCharacter` `Event Move` | override of the template's `Move` | Stick → movement, except on steep ground where the runner rides on momentum. |

**Comment boxes**: `IsOnSteepSurface`: "Gravity points into the floor (this component sets it), so its tilt is the
floor's tilt." `Event Move`: "Loops and walls: momentum only. A horizontal stick would pull the runner off the surface."
Around the two `Add Movement Input`: "Same as the template's Move. The MCP tools can't place a Parent call in an
event override, so these two lines are repeated here (Liskov: same inputs, same effect on flat ground)."

**Design (oral defense):** the rule "is this ground steep?" belongs to the component that already knows the surface
(`AC_SurfaceAlignment`, Single Responsibility); the character only routes input and asks it (`Get Component by
Class`, no cast to a concrete class). Tuning stays in the profile Data Asset.

**Tested** (`test_loop_course.py`, 2/2 twice): sent at 30 m/s, no stick, over the loop's pad (→ 70 m/s): it climbs to
19.1 m of the 20 m loop, walking the whole way up, and is back down 15 m to the left (exit lane 16 m) at ≈ 28 m/s.
The test drives with no stick: a script can't hold the real stick (the debug hooks push along the actor's facing, which
tilts above the band on the climb and is not what a player's camera-based stick does). `check_all.py` 0,
`test_race.py` 8/8, `test_hazards.py` 5/5, `test_enemies.py` 4/4. The perfect run stays on the ring line and passes
under the loop (its pad is not an autopilot target).
`test_perfect_run.py` with the loop in place: finishes, race clock 64.2 s, no sudden speed loss near the loop (same
spike-strip-4 hit at 1837 m as in B9).

## Level design notes

- A loop built as a flat circle **blocks its own entrance**: the descending side sits on the approach path (seen in the task 5 test: the runner stopped dead at X ≈ 527 on the runway). Real loops shift sideways as they go round: done in part 4, task C10 (corkscrew on the course). The physics side of loops is proven by `TestLoop` (start inside it with `test_loop.py`).
- Wall running needs a **curved** transition from the floor (quarter-pipe). A 90° corner is just a wall.

## Test scripts (`tools/ue_mcp/`)

All checks and tests are listed in [tools/ue_mcp/README.md](../tools/ue_mcp/README.md). Before every commit: `python check_all.py` must print 0, and no `debug_*` hook may be left on.

> The physics tests need *Editor Preferences → Performance → Use Less CPU when in Background* turned **off** while they run (`editor_allow_background_play.py`). Otherwise PIE drops to ~3 FPS when the editor isn't focused. It was turned back on after the task 7 review.

## Known tool limitations (MCP)

- **Tooltips, function descriptions and comment boxes can't be written by the MCP tools** in UE 5.8.3. Their text is listed above so they can be pasted by hand: select the variable or function → *Details → Tooltip / Description*.
- The Blueprint graph tools only recognise **English** node names, so the editor language must stay English.
- **Blueprint Interfaces** can't be created or implemented through the tools, hence capability components (see CLAUDE.md, Dependency Inversion).
- The tools can't press-and-hold keys in Play, so held inputs (spin ball on Shift) were tested through a temporary hook and must be checked by hand once.
- **Pure** can't be set by the tools: every function is created with exec pins, getters included (`GetSpeedAlpha`, `GetElapsedTimeSeconds`…). Ticking *Pure* by hand later removes the exec pins of each call node, so the exec wire through it must be re-linked by hand.
- No **custom events** from the graph DSL, and no **enums**: timers and dispatcher bindings use *Create Event* nodes bound to functions (`racekit.bind_create_event`), medals are text.


