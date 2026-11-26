# Build plan — Speedracer

Each task ends with a check-in: what was built, how to test it, then go/no-go for the next one.
All work follows [CLAUDE.md](../CLAUDE.md). Details of every system: [ARCHITECTURE.md](ARCHITECTURE.md).

| # | Task | Status | Result you can test |
|---|------|--------|---------------------|
| 1 | **Foundations** — `Content/Game/` folders, `PDA_MovementProfile` + `DA_MovementProfile_Default`, `BP_RunnerCharacter`, game mode, `L_Sandbox` | ✅ done | Play: tuning values come from the Data Asset |
| 2 | **Momentum** — `AC_MomentumMovement`: slope gain/loss, top speed cap, low braking friction | ✅ done | Downhill speeds you up, uphill slows you down |
| 3 | **Surface alignment & loops** — `AC_SurfaceAlignment`: gravity follows the floor | ✅ done | `TestLoop`: full loop at 4500 cm/s, falls off when too slow |
| 4 | **Abilities** — `BP_AbilityBase`, `AC_AbilitySystem`, `BP_Ability_SpinBall` | ✅ done | Hold **Left Shift** while running: ball, keeps momentum, ends below 300 cm/s |
| 5 | **Speed camera** — `AC_SpeedCamera` (distance / FOV from speed) | ✅ done | The faster you go, the further and wider the camera |
| 6 | **World objects & test track** — `BP_Spring`, `BP_BoostPad`, `BP_Ring` + `AC_RingCollector`, track in `L_Sandbox` (folder `Track`) | ✅ done | Boost pad → rings → spring → quarter-pipe |
| 7 | **Review & docs** — zero compile warnings, docs pass, tools tidied | ✅ done | `tools/ue_mcp/check_all.py` prints 0 |

## Still to do by hand
- Paste the **tooltips and comment boxes** listed in ARCHITECTURE.md (the MCP tools can't write them).
- Play-test **holding Left Shift** (the tools can't hold a key in Play).

## Next ideas (not started)
- Track along a **spline** with corkscrew loops (a loop you can enter while running).
- HUD showing the ring count (listen to `AC_RingCollector.OnRingCountChanged`).
- Speed trails / particles (Niagara), original character model and animations.
- Spin dash / homing attack as new `BP_AbilityBase` subclasses.
