# Architecture — Speedracer

Who owns what. Update this file every time a system is added or changed.

## Overview

```
BP_RunnerGameMode ──spawns──▶ BP_RunnerCharacter   (child of the template's BP_ThirdPersonCharacter)
                                 └─ MomentumMovement : AC_MomentumMovement
                                        └─ reads ─▶ DA_MovementProfile_Default (PDA_MovementProfile)
                                        └─ writes ─▶ CharacterMovement (engine component)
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
| `L_Sandbox` | `Game/Maps` | Copy of the template level, uses `BP_RunnerGameMode`. Editor startup map and game default map. Has a 20° ramp (`TestRamp_20deg`, outliner folder `Test`) at Y = -4000. |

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
| `EventTick` | event | On the ground → ApplySlopeAcceleration. Always → ClampToTopSpeed. |

**How the slope physics works** (for the oral defense): gravity `g` is split in two. The part pushing *into* the floor is cancelled by the floor; the part *along* the floor (`ProjectVectorOnToPlane(g, floorNormal)`) is what a real ball would feel. We add it to the velocity every frame (`AddImpulse` with *Velocity Change*). Using the movement component's gravity *direction* (not a hard-coded "down") means this keeps working when gravity is rotated for loops in task 3.

**Comment boxes to add**
- `ApplyMovementProfile`: around *Is Valid*: "Guard: a profile must be assigned on the component." Around the *Set…* chain: "Copy each tuning value onto CharacterMovement. Data lives in the Data Asset, not here (Open/Closed)."
- `ApplySlopeAcceleration`: around *Get Current Floor → Break Hit Result*: "Floor normal under the runner." Around *Gravity Direction × |Gravity Z|*: "Gravity vector, works with rotated gravity." Around *Project Vector On To Plane → Add Impulse*: "Keep only the part of gravity along the floor and add it to the velocity."
- `EventGraph`: around BeginPlay: "Cache the movement component once." Around Tick: "Slopes only matter on the ground; the speed cap always applies."

**Tested** (task 2): same start speed 1000 cm/s, no input, after 0.5 s → downhill 774, flat 0, uphill ≈ 0 (starts sliding back).

## Known tool limitations (MCP)

- **Tooltips, function descriptions and comment boxes can't be written by the MCP tools** in UE 5.8.3. Their text is listed above so they can be pasted by hand: select the variable or function → *Details → Tooltip / Description*.
- The Blueprint graph tools only recognise **English** node names, so the editor language must stay English.
