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
| `AC_MomentumMovement` | `Game/Movement` | Applies the movement profile to the owner's `CharacterMovement` at BeginPlay. Slope momentum will be added in task 2. |
| `L_Sandbox` | `Game/Maps` | Copy of the template level, uses `BP_RunnerGameMode`. Editor startup map and game default map. |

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
| Category | | | `Movement|Ground` (first four), `Movement|Air` (last three) |

## AC_MomentumMovement

| Member | Kind | Tooltip text |
|---|---|---|
| `MovementProfile` | variable (`PDA_MovementProfile`, instance editable, category `Movement`) | Tuning values applied to the owner's CharacterMovement. Required. |
| `ApplyMovementProfile` | function | Copies every value of MovementProfile onto the owner's CharacterMovement. Prints a warning if no profile is set or the owner is not a Character. |
| `EventBeginPlay` | event | Applies the profile once when the game starts. |

**Comment boxes to add** (in `ApplyMovementProfile`):
1. Around *Get MovementProfile → Is Valid*: "Guard: a profile must be assigned on the component."
2. Around *Get Owner → Cast To Character → Set …*: "Copy each tuning value onto the engine's CharacterMovement. Data lives in the Data Asset, not here (Open/Closed)."

## Known tool limitations (MCP)

- **Tooltips, function descriptions and comment boxes can't be written by the MCP tools** in UE 5.8.3. Their text is listed above so they can be pasted by hand: select the variable or function → *Details → Tooltip / Description*.
- The Blueprint graph tools only recognise **English** node names, so the editor language must stay English.
