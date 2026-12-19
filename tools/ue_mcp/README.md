# tools/ue_mcp — driving the Unreal editor from scripts

Python scripts that talk to the editor's MCP server (`http://127.0.0.1:8000/mcp`).
The editor must be open with Speedracer, and the editor language must be **English** (node names are English).
Run everything from this folder: `python <script>.py`.

## Library
| File | What it is |
|---|---|
| `ue.py` | Minimal MCP client. CLI: `python ue.py toolsets`, `tools BP`, `sig BP <tool>`, `call <toolset> <tool> '<json>'`. In code: `ue.call(...)`, `ue.must(...)`, `ue.ref(path)`. |
| `dsl.py` | `dsl.write(graph, code)`: clear a Blueprint graph and write it from the DSL. |
| `worldkit.py` | Helpers to build trigger actors (component + `HandleOverlap` wiring). |
| `racekit.py` | Helpers for `build_race.py`: idempotent Blueprints / components / variables / functions / dispatchers, and `bind_create_event(s)`, which plugs a *Create Event* node into a timer or a *Bind Event to …* node and points it at a function (the DSL can't draw delegate wires). |
| `nodes.py <graph>` | Lists the nodes of a graph and their links (quick review). |
| `find.py <graph> <filter…>` | Finds node type ids (e.g. `find.py ...:EventGraph LaunchCharacter`). |
| `capture_view.py <out.png> [x y z pitch yaw]` | Saves a viewport image (current camera, or the given pose; `0 0 250000 -90 0` = whole map from above). |
| `capture_editor.py <out.png>` | Saves an image of the whole editor window (to check a panel's settings). |

## Checks and tests
| Script | What it checks |
|---|---|
| `check_all.py` | Compiles every Blueprint and widget in `/Game/Game` with warnings as errors. Should print `0`. |
| `test_loop_course.py` | `L_OpenWorld` (part 4, C10): the runner, sent at 30 m/s over the loop's boost pad with no stick, climbs over the top of the corkscrew held to the band, and lands on the exit lane still fast (2 checks). |
| `test_enemies.py` | `L_OpenWorld` (part 4, B9): landing on a bug beats it and bounces the runner, touching one standing up is a hit, rolling sets `AC_AttackState`, rolling into a bug beats it (4 checks). Switches `debug_auto_roll` on and off itself. |
| `test_hazards.py` | `L_OpenWorld` (part 4, B7–B8): a spike strip costs about half the speed and hops the runner up, a second touch during the grace period is ignored, the grace period ends after `InvulnerableSeconds`, a boulder moves by itself and touching it is a hit (5 checks). |
| `test_race.py` | `L_OpenWorld`: countdown freezes the runner, GO releases it, the HUD clock / speed / ring counter update, checkpoint 1 is recorded (HUD message), the out-of-bounds net respawns the runner there, the finish line stops the clock and shows the results (8 checks). |
| `test_slope.py` | (L_Sandbox) Same start speed on flat ground / downhill / uphill (20° ramp). |
| `test_coast.py [speed]` | (L_Sandbox) Coasting deceleration on flat ground with no input. |
| `test_loop.py [speed]` | (L_Sandbox) Trajectory from the bottom of `TestLoop` (3000 = falls off, 4500 = full loop). |
| `test_loop_log.py [speed]` | Same, frame by frame. Needs `debug_surface_log.py on` first (and `off` afterwards). |
| `test_spinball.py` | Spin ball activation / auto-end. Needs `debug_spinball_hook.py on` first (and `off` afterwards). |
| `test_speed_camera.py` | Boom length / FOV at rest and at high speed. |
| `test_launch_ramp.py [speed] [angle] [yaw]` | `L_OpenWorld`: temporary `BP_LaunchRamp` near the start, runner teleported into it in Play; prints the launch speed, climb angle and aim (then deletes the trigger). |
| `test_track.py` | (L_Sandbox) Boost pad, rings, spring and quarter-pipe on the test track. |
| `test_openworld_spawn.py` | `L_OpenWorld`: the runner spawns on the ground with no component warnings. |
| `test_course_start.py [seconds]` | `L_OpenWorld`: run from the summit with the stick held and an autopilot that steers along the course; logs distance, offset from the racing line, speed and rings. Needs `debug_hold_forward.py on` first (and `off` afterwards). |
| `test_course_vs_sim.py [seconds]` | `L_OpenWorld`: same autopilot run, printing the game speed next to the simulated speed at the same distance. With `debug_hold_forward.py on` = "always run"; with `debug_auto_roll.py on` = skilled player (rolls while descending, stands up while climbing). Switch the hook `off` afterwards. |
| `analyze_course_log.py <from_m> <to_m>` | Prints the per-frame log of the last Play run between two course distances (needs `debug_surface_log.py on` during the run). |
| `plan_crest_jumps.py` | Plans one launch-ramp jump per hill of `course.py` (ramp position, aim, `LaunchAngleDeg`, `LaunchSpeed`): flight >= 4 m above the terrain until the top, landing on the far descent, < 8 m from the racing line, boost pad on near-flat ground (<= 5°: a pad on a climb throws the runner over the ramp), landing early enough to leave the next hill such a ramp start, softest landing first. Writes `art/heightmaps/jumps.json` (read by `build_course.py`). ~10 min. |
| `test_perfect_run.py [timeout_s] [--ground]` | `L_OpenWorld`: waits for GO, then plays the whole course with the skilled technique (switches `debug_auto_roll` on and off itself) and an autopilot that aims at each boost pad and follows each ramp's axis; takes the high routes (aims at spring 1, then holds the route's axis; if it passes spring 1 without touching it, it gives the route up and rides the ground jump; `--ground` ignores them to compare); reports finish time (and the race clock stopped by `BP_FinishLine`), speed every 100 m, pads hit / missed, every jump (lands on the descent or not, speed kept), every hazard hit (where, how far off the line) and sudden speed losses on the ground. With `debug_surface_log.py on` the per-frame log can be read afterwards. |
| `plan_high_routes.py` | Plans the high routes (spring 1 beside a jump's pad → slab with spring 2 → sky bridge → exact drop onto the descent of the second hill), straight lines beside the course, with the same flight model as `plan_crest_jumps.py`: every landing works with the stick held or released, no flight hits a slab side or the terrain, the bridge stays ≥ 10 m above the ground and away from the hill jumps' flights. Writes `art/heightmaps/high_routes.json` (read by `build_course.py` and `test_perfect_run.py`). ~5 min. |
| `plan_big_jump.py <s0> <length> <rise> <speed> <launch_deg> [aim_s]` | Plans a launch ramp: flight length, apex, landing point on the course and drift from the racing line. |
| `check_terrain_import.py [scale]` | Traces the landscape along the course and compares with the designed heights (should be within a few cm). |
| `compare_heightmaps.py` | Compares the landscape with the old and new heightmaps (diagnosis of a bad import). |
| `audit_duplicates.py` | Lists actors sharing a label (load the whole World Partition map first). |

> Teleporting far away in Play: World Partition needs a moment to stream the terrain in. A runner that "falls forever" right after a teleport is a test artifact, not a hole in the map.

## Level building (L_OpenWorld)
| File | What it is |
|---|---|
| `levelkit.py` | Terrain height read from the heightmap (`ground_z`, from `H_Course.png`) + parametric pieces: `ramp` (curved kicker), `quarter_pipe`, `half_pipe`, `pillar`, `arch`, `platform`, `box`. |
| `build_course.py` | Dresses the course from `art/heightmaps/course.json` and `jumps.json`: start boost, cliff ramp and gate, one jump per hill (curved ramp + `BP_LaunchRamp` at the lip + small boost pad pitched to the slope + ring arc), a ring every 25 m on the racing line (not inside jumps), a landmark tower beside each big climb, a relaunch boost, finish gate and ring circle, player start on the summit, and the high routes (`Course/HighRoutes/RouteX`: tilted springs, slab, bridge slabs, bridge boost pad, drop trigger, ring arcs). To change the jumps: re-run `plan_crest_jumps.py`, then `clear_old_dressing.py` + `build_course.py`. |
| `build_checkpoints.py` | Checkpoints (part 4, A3): `AC_CheckpointTracker`, `BP_Checkpoint`, `BP_OutOfBounds`, `IA_RespawnAtCheckpoint` (+ `IMC_Runner` keys), the runner's `CheckpointTracker` component and input routing. Run before `build_race.py hud`. A new input action is only usable by the graph tools after an editor restart: the script says so and skips the routing. |
| `build_course.py --checkpoints-only` | Adds or moves only the 5 checkpoints (with marker towers) and the out-of-bounds net. |
| `build_hazards.py` | Hazards (part 4, B7–B8): `PDA_HitConfig` + `DA_Hit_Default`, `AC_HitReceiver` (+ the runner's `HitReceiver` component), `BP_HazardBase` and its children `BP_Hazard_Spikes` / `BP_Hazard_Boulder`, materials `MI_Hazard_*`. Safe to re-run. |
| `build_enemies.py` | Enemies (part 4, B9), after `build_hazards.py`: `AC_AttackState` (+ the runner's `AttackState` component, + `BP_Ability_SpinBall.SetOwnerAttacking` called from its `OnActivated` / `OnEnded`), `PDA_EnemyConfig` + `DA_Enemy_Thornbug`, `BP_Enemy_Thornbug`, materials `MI_Enemy_*`. Safe to re-run. |
| `build_course.py --loop-only` | Adds or moves only the corkscrew loop (part 4, C10) at 3140 m, its boost pad and ring trail (labels `Course_Loop*`, outliner folder `Course/Loop`). Geometry from `levelkit.corkscrew`. |
| `build_steep_input.py` | Part 4, C10: `AC_SurfaceAlignment.IsOnSteepSurface` and the runner's `Move` override (stick ignored on steep ground). Safe to re-run. |
| `build_course.py --enemies-only` | Adds or moves only the 5 thornbugs (labels `Course_Enemy_*`). |
| `build_course.py --hazards-only` | Adds or moves only the hazards (7 spike strips beside the racing line, 3 boulders crossing the lane; labels `Course_Hazard_*`). |
| `build_course.py --finish-only` | Adds or moves only `Course_FinishLine` (`BP_FinishLine`, always loaded), without rebuilding the course. |
| `build_race.py [steps]` | Race structure and HUD (part 4, A1–A2): `PDA_RaceConfig` + `DA_Race_OpenWorld`, `BP_FinishLine`, `BP_RaceGameState`, `WBP_Countdown`, `WBP_Results`, `WBP_HUD`, `BP_RunnerHUD`, game mode classes. Safe to re-run (graphs rewritten, widgets and HUD rebuilt). Details in the script's docstring. |
| `build_launch_ramp.py` | Creates `BP_LaunchRamp` (trigger + aim arrow + `LaunchSpeed` / `LaunchAngleDeg`, `HandleOverlap` graph). |
| `clear_old_dressing.py` | Deletes everything built by the level scripts (labels `Course_*` and older prefixes, rings, springs, boost pads). Run it before `build_course.py` to rebuild. |
| `delete_landscape.py` | Deletes the landscape and its World Partition pieces (before re-creating it from a heightmap). |

## Art pass (L_OpenWorld look)
Run in this order (from the repo root for `tools/art`, from this folder for the rest). Details: `docs/ARCHITECTURE.md`, "Art pass".
| File | What it is |
|---|---|
| `../art/make_art_textures.py` | Draws the textures (`art/textures/*.png`): grass, rock, dirt, stone, racing-line mask. |
| `../art/make_art_meshes.py` | Writes the meshes (`art/meshes/*.obj`): ring, spring, boost pad, rocks, trees. |
| `matkit.py` | Helpers to write a material graph from a script (`Graph`, `instance`, `import_texture`). |
| `build_materials.py` | Imports the textures, builds `M_Landscape`, `M_CourseSurface` and the `MI_Course_*` instances. |
| `build_meshes.py` | Imports the meshes, builds `M_Prop` (+ instances) and `M_BoostPadArrows`, assigns materials to slots. |
| `apply_art.py` | Landscape material + new `Visual` mesh of `BP_Ring` / `BP_Spring` / `BP_BoostPad` (+ ring `Spin`). Then rebuild the course so placed actors pick it up. |
| `levelkit.py` materials | `MAT_STRUCT` (stone), `MAT_MARK` (teal trim), `MAT_RAMP` (chevrons), `MAT_BEACON` (glow); `tower()` = pillar + beacon. |
| `dress_scenery.py` | Trees and rocks away from the racing line, jumps and high routes (idempotent, batched in the editor). |
| `setup_lighting.py` | Sun, sky light, fog and the `Art_PostProcess` volume (idempotent). |

## Editor setting needed for tests
`editor_allow_background_play.py` turns off *Use Less CPU when in Background*. Without it, PIE runs at ~3 FPS while the editor isn't focused and the physics tests are meaningless. Turn it back on in *Editor Preferences → General → Performance* when you're done.

## Rules
- `debug_*` scripts add **temporary** nodes. Always switch them `off` before committing.
- Never commit with a debug hook on: run `check_all.py` and a quick `nodes.py` review first.
- World Partition: load the whole map (*Window → World Partition → World Partition Editor*, select all, *Load Region from Selection*) before scripts that delete or count actors.
