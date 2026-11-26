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
| `nodes.py <graph>` | Lists the nodes of a graph and their links (quick review). |
| `find.py <graph> <filter…>` | Finds node type ids (e.g. `find.py ...:EventGraph LaunchCharacter`). |

## Checks and tests
| Script | What it checks |
|---|---|
| `check_all.py` | Compiles every Blueprint in `/Game/Game` with warnings as errors. Should print `0`. |
| `test_slope.py` | Same start speed on flat ground / downhill / uphill (20° ramp). |
| `test_coast.py [speed]` | Coasting deceleration on flat ground with no input. |
| `test_loop.py [speed]` | Trajectory from the bottom of `TestLoop` (try 3000 = falls off, 4500 = full loop). |
| `test_loop_log.py [speed]` | Same, frame by frame. Needs `debug_surface_log.py on` first (and `off` afterwards). |
| `test_spinball.py` | Spin ball activation / auto-end. Needs `debug_spinball_hook.py on` first (and `off` afterwards). |
| `test_speed_camera.py` | Boom length / FOV at rest and at high speed. |
| `test_track.py` | Boost pad, rings, spring and quarter-pipe on the test track. |
| `test_openworld_spawn.py` | `L_OpenWorld`: the runner spawns on the ground with no component warnings. |
| `test_openworld_zones.py` | `L_OpenWorld`: a valley kicker launches the runner; the plain's half-pipe sends it back. |
| `test_openworld_gameplay.py` | `L_OpenWorld`: start rings counted, canyon boost pad, mountain spring. |
| `test_ball_kicker.py` + `analyze_ball_log.py <from> <to>` | Ball rolling over valley kicker 1, frame by frame (needs `debug_spinball_hook`, `debug_hold_forward` and `debug_surface_log` **on**, then **off**). The analyzer prints the logged frames between two distances along the ramp. |
| `audit_duplicates.py` | Lists actors sharing a label (load the whole World Partition map first). |
| `test_downhill_feel.py` | Speed over 6 s with the stick held, downhill vs flat. Needs `debug_hold_forward.py on` first (and `off` afterwards). |

> Teleporting far away in Play: World Partition needs a moment to stream the terrain in. The open-world tests re-place the runner until it stands on the ground; a runner that "falls forever" right after a teleport is a test artifact, not a hole in the map.

## Level building (L_OpenWorld)
| File | What it is |
|---|---|
| `levelkit.py` | Terrain height read from the heightmap (`ground_z`) + parametric pieces: `ramp`, `quarter_pipe`, `half_pipe`, `pillar`, `arch`, `platform`, `box`. |
| `build_zones.py` | The layout of every zone, as code. **Not idempotent**: delete the outliner folder `Zones` before running it again. |
| `build_gameplay.py` | Boost pads, springs and ring trails, as code. **Not idempotent**: delete the outliner folder `Gameplay` first. |

## Editor setting needed for tests
`editor_allow_background_play.py` turns off *Use Less CPU when in Background*. Without it, PIE runs at ~3 FPS while the editor isn't focused and the physics tests are meaningless. Turn it back on in *Editor Preferences → General → Performance* when you're done, if you prefer.

## Rules
- `debug_*` scripts add **temporary** nodes. Always switch them `off` before committing.
- Never commit with a debug hook on: run `check_all.py` and a quick `nodes.py` review first.
