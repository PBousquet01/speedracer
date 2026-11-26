# Project ground rules

High-speed 3D platformer (momentum, slopes, loops) — **original character and world**, no SEGA assets or names.
Engine: **Unreal Engine 5.8.3**, **Blueprint only**. Base: Third Person template.

This is a graded school project. The teacher grades **code quality and maintainability**, so every rule below is mandatory. When a rule and speed of delivery conflict, the rule wins.

---

## 0. Top priority: a human must find it easy to maintain

Everything is written for a **student opening the project for the first time**, not for the machine and not for Claude.

- **Readable beats clever.** Plain nodes over tricks. If a graph needs effort to follow, rewrite it simpler.
- **SOLID, but KISS and YAGNI too.** Only create an interface, base class or Data Asset when it is needed now or clearly next. No abstraction "just in case": too many layers hurt maintainability as much as a god-Blueprint.
- **One pattern per problem, used everywhere.** Same way to talk to world objects (interfaces), same way to report events (dispatchers), same way to tune (Data Assets). No exceptions without a comment explaining why.
- **Findable in 30 seconds.** The name tells what an asset does, the folder tells where it belongs, and `docs/ARCHITECTURE.md` tells who owns each feature.
- **Self-explaining graphs.** Each logical block sits in a comment box saying *why* it exists. Each function and variable has a tooltip. Units and ranges are written in the descriptions.
- **Changeable without reading everything.** Tuning the game feel must never need a graph edit; it happens in Data Assets.
- **Small steps, each one working.** Every commit leaves the project compiling and playable.
- When Claude builds something, it **explains it in plain words** (what it does, where it lives, how to change it), so the user can maintain it alone and defend it in front of the teacher.

---

## 1. SOLID, applied to Blueprints

### S — Single Responsibility
- One Blueprint = one job. If you need "and" to describe it, split it.
- Gameplay features live in **Actor Components** (`AC_`), not in the character graph.
- The character (`BP_RunnerCharacter`) only **owns components and routes input**. No movement math in it.
- One function = one task, ideally ≤ ~15 nodes. Longer → extract sub-functions or a macro.

### O — Open/Closed
- New moves (spin dash, homing attack, air dash…) are **new subclasses of `BP_AbilityBase`**, never new branches in existing code.
- Tuning values (speeds, accelerations, angles, camera distances) live in **Data Assets** (`DA_`), never hard-coded in graphs. A new feel = a new Data Asset, zero code change.
- No `Switch on <class>` / chains of `Cast To` to decide behaviour: use polymorphism or interfaces.

### L — Liskov Substitution
- Any subclass must work wherever its parent is used. Overrides keep the parent's contract (same meaning of inputs/outputs, no surprise side effects).
- Call **Parent** in overridden events unless the override is explicitly meant to replace it (comment why).

### I — Interface Segregation
- Small, focused contracts: one capability component per capability (`AC_RingCollector`, …), never one "god" component or interface.
- An actor carries only the capabilities it actually needs.

### D — Dependency Inversion
- World objects (springs, rings, boost pads, enemies) never cast to `BP_RunnerCharacter`. They depend on an **abstraction**: an engine base class (`Character`) or a small **capability component** (e.g. `AC_RingCollector`) that any actor can carry. *(Blueprint Interfaces would be the textbook choice, but the MCP tools can't create or implement them in UE 5.8.3; capability components give the same decoupling.)*
- Components find each other via `Get Component by Class` / interfaces, not by casting the owner to a concrete class.
- Upward communication (component → owner, gameplay → UI/FX) uses **Event Dispatchers**. Lower layers never know about higher layers (movement never references UI, camera, or audio).

---

## 2. Architecture

```
BP_RunnerCharacter              (thin: components + input routing)
 ├─ CharacterMovement          (engine; custom gravity direction for loops)
 ├─ AC_MomentumMovement        slope acceleration / friction / top speed
 ├─ AC_SurfaceAlignment        ground-normal trace → gravity direction + rotation
 ├─ AC_AbilitySystem           owns & activates BP_AbilityBase instances
 ├─ AC_SpeedCamera             camera distance / FOV / lag from speed
 └─ AC_SpeedFeedback           VFX/SFX reacting to dispatchers (no gameplay logic)

BP_AbilityBase (Object)        CanActivate / Activate / Tick / End
 ├─ BP_Ability_SpinBall
 ├─ BP_Ability_SpinDash
 └─ BP_Ability_HomingAttack

DA_MovementProfile, DA_CameraProfile, DA_AbilityConfig   (PrimaryDataAsset)
```

Data flow: **Input → Character → Components → CharacterMovement**. Events flow back up through dispatchers only.

---

## 3. Naming (Unreal style-guide prefixes)

| Asset | Prefix | Example |
|---|---|---|
| Blueprint class | `BP_` | `BP_Spring` |
| Actor Component | `AC_` | `AC_MomentumMovement` |
| Blueprint Interface | `BPI_` | `BPI_Bounceable` |
| Data Asset / its class | `DA_` / `PDA_` | `DA_MovementProfile_Default` |
| Enum / Struct | `E_` / `S_` | `E_MovementState`, `S_SpeedThresholds` |
| Widget | `WBP_` | `WBP_HUD` |
| Material / Instance | `M_` / `MI_` | `MI_Ground_Grass` |
| Static / Skeletal Mesh | `SM_` / `SK_` | `SM_Loop_Large` |
| Anim Blueprint / Montage | `ABP_` / `AM_` | `ABP_Runner` |
| Niagara system | `NS_` | `NS_SpeedTrail` |
| Sound cue | `SC_` | `SC_Jump` |
| Input Action / Mapping | `IA_` / `IMC_` | `IA_Jump`, `IMC_Default` |
| Level | `L_` | `L_TestTrack` |

- Variables: PascalCase, booleans start with `b` (`bIsRolling`). Units in the name when ambiguous (`TopSpeedCmPerSec`, `MaxSlopeDeg`).
- Functions: verb first (`ApplySlopeForce`, `ComputeGravityDirection`). Pure getters are `Get…` / `Is…` and marked **Pure**.
- Event Dispatchers: `On…` (`OnSpeedTierChanged`, `OnLanded`).

---

## 4. Folder layout

```
Content/Game/
  Core/          character, input, game mode, interfaces
  Movement/      movement components, data assets
  Abilities/     BP_AbilityBase + subclasses
  Camera/
  World/         springs, rings, boost pads, loops (gameplay actors)
  UI/
  FX/            Niagara, sounds
  Data/          all Data Assets
  Maps/
  Art/           meshes, materials, animations (imported/third-party)
```
Template and Starter Content stay in their own folders, untouched; we copy what we need into `Game/`.

---

## 5. Blueprint hygiene

- **No Event Tick** unless the feature is genuinely per-frame (movement, camera). Prefer timers, events, and dispatchers. Ticking components disable tick when idle.
- **Every function and variable has a tooltip/description.** Comment boxes around each logical block, explaining *why*, not *what*.
- **Variables private by default**; expose with *Instance Editable* only when a designer must tweak it per instance (and then prefer a Data Asset).
- Categories on all variables/functions (`Movement|Slope`, `Camera|FOV`…).
- No magic numbers: named variables or Data Asset fields.
- Reroute nodes so wires don't cross over nodes; graphs readable left→right.
- **No dead code**: delete unused nodes, variables, functions, and assets.
- Blueprints compile with **zero warnings**. Run *Fix Up Redirectors* after moving/renaming assets.
- Validate inputs: `Is Valid` on object references from outside the Blueprint.

---

## 6. Working rules (for Claude and humans)

1. **Save the project before and after any bulk change** done through MCP.
2. Build in small steps; compile and test in PIE after each step.
3. Before adding a feature, decide which component/ability owns it. If none fits, create a new one rather than bloating an existing one.
4. Each new system gets a short entry in `docs/ARCHITECTURE.md` (what it does, who it talks to, which dispatchers/interfaces it uses).
5. Use git; commit after each working feature with a clear message. Large binary assets go through Git LFS.
6. No third-party Sonic framework code (Springworks, Dash Engine, etc.) is copied into this project.
7. The Unreal editor stays in **English**: the Blueprint graph tools only understand English node names.
8. MCP tools can't write tooltips or comment boxes: put their exact text in `docs/ARCHITECTURE.md` so the user can paste them.
9. Work through `docs/PLAN.md` one task at a time and check in with the user after each task.
10. **Commits never mention Claude**: no `Co-Authored-By` trailer, no "Generated with" line, no AI mention. The user is the only contributor.
