# Build plan — Speedracer

Each task ends with a check-in: what was built, how to test it, then go/no-go for the next one.
All work follows [CLAUDE.md](../CLAUDE.md).

| # | Task | Result you can test |
|---|------|---------------------|
| 1 | **Foundations** — `Content/Game/` folders, `PDA_MovementProfile` + `DA_MovementProfile_Default`, `BP_RunnerCharacter`, `docs/ARCHITECTURE.md` | Play: runner moves like the template, tuning values live in the Data Asset |
| 2 | **Momentum** — `AC_MomentumMovement`: acceleration curve, top speed, slope gain/loss, low friction | Running down a ramp speeds you up, up a ramp slows you down |
| 3 | **Surface alignment & loops** — `AC_SurfaceAlignment`: ground-normal trace → custom gravity direction + rotation | Run up walls and around a loop when fast enough; fall off when too slow |
| 4 | **Abilities** — `BP_AbilityBase`, `AC_AbilitySystem`, `BP_Ability_SpinBall` | Spin ball on jump/crouch, rolling keeps momentum on slopes |
| 5 | **Speed camera & feedback** — `AC_SpeedCamera` (distance/FOV/lag from speed), `AC_SpeedFeedback` (trail, speed lines) | The faster you go, the more it *feels* fast |
| 6 | **World objects & test level** — `BPI_Bounceable`/`BP_Spring`, `BPI_Collectible`/`BP_Ring`, `BP_BoostPad`, `L_TestTrack` with slopes and a loop | Full test track playable |
| 7 | **Review & docs** — zero compile warnings, tooltips/comments check, architecture doc final pass | Ready to show the teacher |
