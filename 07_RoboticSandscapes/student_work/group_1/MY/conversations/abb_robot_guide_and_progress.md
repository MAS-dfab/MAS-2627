# ABB robot: setup guide and project progress

Last updated: 4 December 2026, session 3
Branch: `sand-group01`. Last commit at that time: `3daa4f9`
Covers: session 1 (2 December), session 2 (3 December) and session 3 (4 December).
All file paths start from `07_RoboticSandscapes/student_work/group_1/`, unless they say otherwise.

## Which part do you need?

| You are | Read |
|---|---|
| **Setting up the robot for the first time** | Part A |
| **Continuing this project** (a person or Claude) | Part B first, then Part C |
| **Fixing a problem** | A8 (connection) and C2 (pitfalls) |

**How sure is each statement?**

| Label | Meaning |
|---|---|
| **Real robot** | Happened on the real robot, seen in the robot log or reported by the user |
| **RobotStudio** | Happened in the simulation |
| **Fake robot** | Ran in a small test program that only records commands |
| **GH check** | Read from the open Grasshopper file through the LAMCP bridge, without changing it |
| **Calculated** | Worked out with numbers, not tried |

Menu names in RobotStudio and on the pendant are partly from memory and may differ.

---

# PART A: Setting up and testing an ABB robot

## A1. How it fits together

```
Python script  ->  Docker (ros-bridge, port 9090)  ->  Docker (abb-driver)  ->  RRC on the robot (ports 30101, 30201)
```

| Word | Meaning |
|---|---|
| RRC | The program on the robot that receives our commands |
| TCP | The working point of a tool, and the direction it points |
| Flange | The plate on the arm where the tool is mounted. `tool0` is the bare flange. |
| Work object (wobj) | Where the sand box is. All planes are measured from it. `wobj0` is the robot's base. |
| Pendant | The robot's handheld screen |
| PP | Program pointer: the line where the program continues |
| RAPID | The robot's programming language |
| Virtual controller | The simulated robot in RobotStudio |

Our robot: **GoFa CRB 15000-10/1.52**. Its address is `192.168.125.1`.

## A2. What you need

- A cable from your computer to the robot. Check it with `ping 192.168.125.1`.
- Docker Desktop, running.
- A Python environment with `compas_rrc`. Ours is `mas26_t1`.
- Your instructor's OK before changing anything on the real robot.
- The emergency stop in your hand for every real move.

## A3. Real robot or RobotStudio?

Change **both** of these together:

| | RobotStudio | Real robot |
|---|---|---|
| `robot_ip` in `docker/docker-compose.yml` (lines 44-45) | `host.docker.internal` | `192.168.125.1` |
| `b_RRC_AutoIPAddress` in `T_CTRL`, module `RRC_Config_Ctrl` | `TRUE` | `FALSE` |
| Which pendant to use | RobotStudio's virtual one | The real one |

Only one `robot_ip` line may be active (without `#`).

## A4. Start Docker

From the `group_1` folder:
```
docker compose -f docker/docker-compose.yml up -d
docker ps
docker inspect abb-driver --format "{{.Config.Cmd}}"
```
- `docker ps` must show `ros-master`, `ros-bridge` and `abb-driver`.
- `docker inspect` must show the `robot_ip` you want. **It appears in the VS Code terminal.**
- After editing the file, run `up -d` again. Saving the file is not enough.
- The warning that `version` is obsolete is harmless.

## A5. Start RRC on the robot

1. Clear the area. Make sure nobody else is using the robot.
2. Press **Stop**. Jog to a safe pose in **Manual**.
3. Turn on all four tasks: `T_ROB1`, `T_CTRL`, `T_RX`, `T_TX`. They wait for each other.
4. Choose **PP to Main** for all four.
5. Switch to **Auto**, turn the **motors on**, press **Play**.
6. Look for these, in order:

| Message | Where | Means |
|---|---|---|
| `Actual IP Address: ...` | Event log | RRC is starting. Must be `192.168.125.1` (real) or `127.0.0.1` (RobotStudio). |
| `RRC Main` | Operator messages | The tasks have started. **The ports are not open yet.** |
| `RRC-Connected` | Operator messages | Docker and RRC are connected |

No move commands were found in RRC's startup code, so the robot should stay still.

## A6. Jogging

- A running program blocks jogging. Press **Stop** first.
- Manual mode, motors on, then the **Jog** app. In RobotStudio you can also use **Mechanism Joint Jog**.
- Joint angles `0, 0, 0, 0, 90, 0` point the tool straight down (RobotStudio).
- To read the bare flange position, choose tool `tool0` and work object `wobj0`.

## A7. Pre-tests, in order

Stop at the first one that fails.

| # | Test | Pass |
|---|---|---|
| 1 | Ping, Docker, RRC | `RRC-Connected` |
| 2 | Air test in RobotStudio | Both tools move and come back |
| 3 | Air test on the real robot, small first: `lift` 20, `tilt` 2, `speed` 10 | Smooth, comes back |
| 4 | Air test: `lift` 50, `tilt` 10, then -10 | The tip stays still |
| 5 | Weigh the tool, find its balance point | Real numbers instead of guesses |
| 6 | Put the tools on the robot (A10) | Names appear on the pendant |
| 7 | Corner check (A9) | Matches the sand box numbers |
| 8 | `send_to_robot_abb.py`, then type `no` | Printed values match the pendant |
| 9 | One operation 150 mm above the sand | Right place and direction |
| 10 | One press, then one dig in the sand | Right depth, no safety stop |

### The air test
```
python MY/send_to_robot_abb_test.py
```
- Starts **from wherever the robot is**. Leave 150 mm free all around, including cables.
- Moves: lift, tilt around the tip, tilt back, return.
- Asks for `go` **once per TCP** in `air_test.tcps`. This is intended. Anything else cancels.
- Refuses to move if the tool is more than about 25 degrees off straight down.
- Compare the printed `flange, robot base` with the pendant (`tool0`, `wobj0`) **before** typing `go`.
- Settings: `air_test` in `data/settings.json`. Tool numbers: `tcps` in the same file. (Since 4 December. Before that: `settings_test.json` and `robot_config.json`, now deleted.)
- It uses `tool0`, so **the robot does not know the tool's weight**. It may stop with a collision warning.
- A TCP with `point: null` (for example `t_Stamp1` today) stops the test with "has no tool data".

| `tilt` | The wrist leans |
|---|---|
| `10` | Back, away from the teeth |
| `-10` | Forward, over the teeth |

### Stopping
- **Ctrl+C does not stop the robot.** It finishes the moves it already has.
- Use the **emergency stop**.

## A8. Connection problems

| What you see | Cause | Fix |
|---|---|---|
| `Failed to connect to ROS` | Docker containers are not running | A4 |
| `Connected.` then `no reply from the robot` | Docker works, RRC does not answer. `Connected.` only means Docker. | Start RRC (A5), check `robot_ip` |
| `Cannot connect ... 30101` in `docker logs abb-driver` | RRC ports closed | RRC stopped, or wrong address (A3) |
| `RRC Main` but no `RRC-Connected` in RobotStudio | RRC uses the real robot's address | Set `b_RRC_AutoIPAddress:=TRUE`, Apply, PP to Main, Start |
| Task toggle is on, but the task says **Stopped** | On means selected, not running | Press Play |
| Socket closed, with no move running | Usually Stop, Manual or PP to Main was pressed | Start RRC again. If needed: `docker restart abb-driver` |
| `No module named compas_rrc` | Wrong Python | Use the `mas26_t1` environment |
| `no force readings` | The robot stopped the force job | Event log: `GetForce failed ERRNO` |

### Disconnecting
1. Make sure no move is running.
2. Press **Stop** on the pendant, switch to Manual, motors off.
3. `docker compose -f docker/docker-compose.yml down`. Then `docker ps` must be empty.
4. RobotStudio: **Release Write Access**, then remove or disconnect the real controller. **Go Offline is not a disconnect button**: as far as we know, it makes a virtual copy.

## A9. Corner check

1. Stop, Manual, emergency stop in hand.
2. Choose a tool and **`ob_MAS_Sandbox`** as the work object. A pointed calibration tip is best, with its own tool data.
3. With the shovel, the tip is the **middle** of a 50 mm wide edge. Hover 1-2 mm above the corner. Do not enter the box.
4. Use the **top inside** corners. Move between corners 100 mm or more above the box.
5. Write down X, Y, Z and the gap.

**In `ob_MAS_Sandbox` (best check, used on 3 December):** the readings should be about

| Corner (seen from the robot) | X | Y | Z |
|---|---|---|---|
| Near right (origin) | 0 | 0 | 0 |
| Far right | 401 | 0 | 0 |
| Near left | 0 | 599 | 0 |
| Far left | 401 | 599 | 0 |

The box inside is 401 x 599 mm (measured outside 453 x 651, walls 26). On 3 December all four corners were within 1-2 mm, **including Z**, so the stored frame (new tilt) matches the box.

**In `wobj0`** (calculated, for a 400 x 600 box): near right 563.2, -376.1, 696.6. Near left 567.9, 223.9, 697.2. Far right 963.2, -379.2, 700.9. Far left 967.9, 220.7, 701.5.

## A10. Putting tools on the robot

**RRC sends only names, never numbers.** Tool data must be stored on the robot.

1. Ask your instructor. Make a **backup of the real robot**.
2. Stop, Manual.
3. RobotStudio: **Controller -> Add Controller -> One Click Connect**. Check that it is the **real** one.
4. **Request Write Access**, accept it on the pendant.
5. Open `MAS_Sand_Scoop` in `T_ROB1`, edit it, click **Apply**.
6. "You will lose the program pointer" is **normal**. Accept it.
7. **Release Write Access**. Then PP to Main for all four tasks and start RRC.
8. Copy the same numbers into `tcps` (or `wobj`) in `data/settings.json`. **The robot is the master**; the file follows it.

| Type | Who can use it |
|---|---|
| `TASK PERS` | All modules in the same task. **Use this.** |
| `PERS` | Also other tasks that declare the same name |
| `LOCAL PERS` | Only the same module. RRC most likely cannot find it. |

The comment lines in the module do not affect the robot. Keep them, they help people.

**Reading the module without changing it (N2):** connect RobotStudio to the real controller, then **RAPID -> T_ROB1 -> MAS_Sand_Scoop**, right-click, **Save Module As...**, save as `robotstudio/backup/MAS_Sand_Scoop_real.modx`. No write access needed.

## A11. RobotStudio: keeping the model right

**One rule: the RAPID code is the master. The 3D model follows it.**

| Button | Copies from | Copies to |
|---|---|---|
| Synchronize to **RAPID** | 3D station | Controller |
| Synchronize to **Station** | Controller | 3D station |

- Changed the code: synchronize to **Station**.
- Changed something in 3D: synchronize to **RAPID**, tick **only** that item, and check that the module is `MAS_Sand_Scoop` and the type is `TASK PERS`.
- TCPs follow the flange by themselves. Do not attach them to anything.
- The tool part must be attached to the robot. The sand box and its frame must not be.
- Detach `ob_MAS_Sandbox` from the box part. Otherwise moving the box changes the numbers.
- Make a backup before each synchronize.

**Place our shovel** (`tools/shovel_2.3.stp`) as a plain part, without Create Tool:
1. World position **0, 0, 39.003**, rotation **0, 0, 90**. The 39 mm is the adapter.
2. Set its local origin to World 0, 0, 0, with no rotation.
3. Check: the teeth tip is near X -29, Y 29, Z 165.
4. Drag it onto the robot and choose **Yes**.

**Place the quad stamp tool** (Stage 2, not done yet): the same way, using the measured `flange_to_mount` (adapter height and bolt angle) instead of 39 mm and 90 degrees. Check: each `t_StampN` frame sits on its head's contact point, tilted 30 degrees outward like the model.

**Set the sand box frame with three points:** snap to the box's **inside corners** (snap mode End), not to frame axes. X1 = origin corner, X2 = a point along x, Y1 = a point along y. Z must point up.

**Is tool data linked to geometry?** Only if it was made with Create Tool. Otherwise it is only numbers. Right-click the tool: if **Detach** is available, it is attached.

---

# PART B: Where the project stands

## B1. Status

| Part | Status | Where |
|---|---|---|
| Connection: computer, Docker, RRC | **Works** | Real robot and RobotStudio |
| Air test | **Passed** for both shovel TCPs (3 Dec). Script now reads `settings.json`. | Real robot and RobotStudio; new settings: fake robot |
| Corner check | **Passed, within 1-2 mm, Z included**, checked in `ob_MAS_Sandbox`. Q1 closed. | Real robot |
| **Stamp design** `sand_design.gh` | **Works.** Same targets as the JW original (0c). Box from `settings.json`, design follows the box (0d). 187 stamps, 3,977 targets, 0 blocked, heads 12 / 70 / 83 / 22. | GH check |
| `send_to_robot_abb.py` | **Stages 3-5 done:** sends stamps (TCP by `stamp_id`) and shovel operations; 5 moves per stamp (travel 50 mm/s + `Z5` in the air, 5 mm/s + `fine` at the sand); one CSV log per run. **Refuses to connect while any used TCP is `null`.** | Fake robot (placeholder TCPs) |
| `data/out_operations.json` | **Stamp design** exported from `sand_design.gh` (187 stamps). The 2 Dec shovel design is in git history. | - |
| Stamp TCPs `t_Stamp1-4` | **Not on the robot.** `null` in `settings.json`. Stage 2. | - |
| Force readings | **All exactly 0.0**, paused | Real robot |
| Docker | **Down** (checked 4 December) | - |

## B2. Current numbers

**Everything lives in `data/settings.json`** (since 4 December). The robot is the master: numbers are copied from the robot into the file, never the other way round.

| Section | Contents |
|---|---|
| `wobj` | `ob_MAS_Sandbox`: 563.2, -376.11, 696.61 / 0.999977787, 0.00048732, -0.005371099, -0.003916418 (new tilt) |
| `box` | inside 401 x 599, depth 73, wall 26, floor 27. Same frame as `wobj`. |
| `tcps` | Keyed by pendant name. `t_Compaction`, `t_Excavation` (numbers below), `t_Dragging` and `t_Stamp1-4` = `null` |
| `default_tcp` | Compaction, Excavation, Dragging -> their TCP |
| `flange_to_mount` | `null`: not measured (Stage 2) |
| `tcp_tolerance` | 1.0 mm |
| run options | `one_move` true, `joint_first` **true** (N6: set to false), `accel` 30, `max_speed` 100, `turn_speed` 20 |
| `air_test` | t_Compaction, t_Excavation; lift 50, tilt -10, speed 20, accel 10, max_speed 50, turn_speed 5 |

**Shovel tools** (from `MAS_Sand_Scoop.modx`, 3 Dec):

| | Position (mm) | Direction (w, x, y, z) |
|---|---|---|
| `t_Compaction` | -11.326, 11.226, 165.106 | 0.382683432, 0, 0, 0.923879533 |
| `t_Excavation` | -29.201, 29.014, 165.106 | 0.382683432, 0, 0, 0.923879533 |

Weight 1 kg and balance point `[0,0,50]` are **guesses**.

**Stamp heads (model only, not calibrated):** the quad tool model gives each head a contact point in the tool's mount coordinates: 53 mm from the centre, 104.3 mm out, tilted 30 degrees outward. Head 1 is at (53, 0, 104.3), head 2 at (0, 53, 104.3), head 3 at (-53, 0, 104.3), head 4 at (0, -53, 104.3). Robot TCP = `flange_to_mount` x model TCP (Stage 2).

**Box:** the GH box and the robot box are now the **same frame**. Origin = near right top inside corner seen from the robot, x away from the robot (401, short side), y to the left (599, long side), z up, top edge z = 0, floor z = -73.

| Where | State at the last check |
|---|---|
| `robotstudio/backup/MAS_Sand_Scoop.modx` (3 Dec, 15:36) | Shovel tools and box as above. **Probably** what is on the real robot (N2). No stamp TCPs. |
| `robotstudio/Robotic_Sandscapes_01.rspag` | 15:52 version checked: good. Saved again later, not checked. |
| `docker-compose.yml` | Set to the **real robot** |
| Git | Stage 0 committed up to `3daa4f9`. **Not committed yet:** air test edits, deleted `robot_config.json` / `settings_test.json`, `settings.json`, `send_to_robot_abb.py`, `sand_box.py`, the three helper edits, `sand_design.gh` |

## B3. Stage plan

Rules: Claude shows code and line numbers, the user edits and commits. Tested on a fake robot after each stage, in RobotStudio where noted.

- [x] **Stage 0. Stamp GH linked to the ABB backend**
  - [x] 0a. Lift before a TCP change removed (not needed: the stamp path changes heads at about z = 280)
  - [x] 0b. `sand_design.gh` linked to `src/sand_operation_abb.py` and `src/ref_python/` (16 path edits)
  - [x] 0c. Same 180 stamps / 3,770 targets as the JW original, 0.0 mm apart (GH check)
  - [x] 0d. GH box = robot box, size from `settings.json`; grid fits the box (`fit_to_box`); attractors as u/v fractions of the box. Follow test 380 x 560 passed, then set back to 401 x 599.
- [x] **Stage 1. Checkpoint.** Air test reads `settings.json` (fake robot), old JSON files deleted, committed.
- [ ] **Stage 2. Stamp TCPs.** Measure `flange_to_mount`, weigh the tool (N3). Claude calculates `t_Stamp1-4`. Put them in `MAS_Sand_Scoop` (instructor, A10), check N2 at the same time, sync to RobotStudio, place the quad tool (A11), fill `settings.json`.
- [x] **Stage 3. Sending stamps.** `send_to_robot_abb.py` imports `sand_operation_abb`; `MultiToolStamp` -> TCP by `stamp_id`; shovel -> `default_tcp`. Stops before connecting if a TCP is missing, `null`, not allowed for the operation, or its model TCP (through `flange_to_mount`) is more than `tcp_tolerance` off. Fake robot: 3,977 moves, flange does not move at head changes; old shovel JSON still runs.
- [x] **Stage 4. Run time.** `robot_moves()`: per stamp one straight transfer, then high -> hover -> press -> hover -> high. Travel 50 mm/s + `Z5` in the air, stamp speed + `fine` at the sand. Frames the robot passes anyway are left out (`thin`, 0.1 mm / 0.1 deg). A transfer keeps its planned frames if one straight move would take the mount more than 1 mm lower. `one_move` false: a whole stamp is sent at once. Fake robot: **935 moves, about 0.9 h** (was 3,977 and 7.1 h; acceleration and stops not included), path inside each stamp identical (0.0000 mm).
- [x] **Stage 5. Log.** `data/logs/run_YYYYMMDD_HHMMSS.csv` (ignored by git, `group_1/.gitignore`): operation, type, tcp, move, x, y, z, speed, zone, planned_s, actual_s.
- [ ] **Stage 6. Runs.** RobotStudio whole design (N8): check the wrist on transfers (up to about 140 deg turn in one move) and the real run time. Real robot: values + `no` (N9), one stamp 150 mm above (N10), one stamp in sand, a few, all (N11).
- [ ] **Stage 7. Guide** after each stage.
- [ ] **Stage 8. JW carving update** (`JW/261204/CARVING_CHANGES.txt`). Decided 4 Dec: take **all four** JW changes (J1 carving along curves with the slicer tool, J2 keyframe output for stamps, J3 Plate Rock motion, J4 angles up to 80 deg). Method: start from JW's new files and re-apply our edits. Copy of our files before the merge: `MY/backup_before_jw_merge_2026-12-04/`. The slicer is a **separate physical tool** (own TCP, tool swap pause).
  - [ ] 8a. Read the JW GH components (user opens `JW/261204/261204_Stamp.gh`), list differences from `sand_design.gh`
  - [ ] 8b. Second round of questions (removed Stamp Movements inputs: wall rotation, Single/Quad, Live update, ...)
  - [ ] 8c. Backend merge into `src/sand_operation_abb.py` and `src/ref_python/`; keep paths and the `settings.json` box (JW added new fixed 600 / 400 / -73 numbers)
  - [ ] 8d. GH merge into `sand_design.gh`
  - [ ] 8e. `send_to_robot_abb.py` + `settings.json` for carving: own TCP (carving ops also carry `tool_id`, which must **not** map to `t_Stamp1`), speed and zone rules
  - [ ] 8f. Guide
- [ ] **Stage 9. Slimming down** with the user's reference scripts (style and size), after Stage 8. Includes restyling the new JW code.

**Old N-list, where it went:** N1 done. N2, N3 -> Stage 2. N4 done (route 1, the box turned in GH). N5 (`safe_height` 135) only for the old shovel `design.gh`. N6 (`joint_first` false) still open, do before Stage 6. N7 -> Stage 3. N8-N11 -> Stage 6. N12 dropped (no lift). N13 replaced by `stamp_id`.

## B4. Open questions

| # | Question | Blocks |
|---|---|---|
| Q8 | `travel_speed` above the box, and zone size between non-contact targets? | Stage 4 |
| Q9 | `flange_to_mount`: adapter height and bolt angle of the quad tool? | Stage 2 |
| Q10 | Weight and balance point of the quad tool? | Stage 2 |
| Q4 | One force limit for all presses, or one per press? | Force |
| Q5 | Are small pauses while pressing okay? | Force |
| Q6 | What are the values for `t_Dragging`? | Dragging |
| Q2 | Should digs go left or toward the far edge? | Shovel design only |

Answered on 4 December: **Q1** (corner check had Z within 1-2 mm in `ob_MAS_Sandbox`), **Q7** (yes, several heads do the same operation: solved by `stamp_id`).

## B5. Tasks from session 1

| Task | State |
|---|---|
| T1 run the force test | Done, but all readings are zero |
| T2-T5 force | **Paused**, waiting for the instructor |
| T6 tool values | Shovel done. Dragging missing. Stamps: Stage 2. |
| T7 tool directions | Fixed, air test passed |
| T8 sand box | Done |
| T9 weight | Open (Stage 2) |
| T12 RobotStudio | Air test done. Design: Stage 6. |
| T13, T14 real runs | Stage 6 |
| T15 rename `CurveDrag` in the shared file | Not needed for the stamp workflow (`sand_operation_abb.py` has `CurveDrag`) |

## B6. Force, speed and sensing: what we know

**Force**
- ABB Force Control (3415-1) is installed. `RRC_Force_Ctrl` (by CheWei, 1 Dec) sends the readings. All six values are exactly 0.0.
- **Two likely causes, neither confirmed:** `FCCalib` is never called, or the force is read in `T_CTRL` instead of `T_ROB1`.
- **Ask the instructor or CheWei:** "`r_RRC_GetForce` returns exactly 0.0 for all six values, even when we pull on the tool. It runs in `T_CTRL`. Has it worked on this robot? Do we need `FCCalib`, or to read it from `T_ROB1`?"
- Until then: press to a set depth, with no force limit.

**Speed as a load signal (calculated, not tested):** probably not useful. The robot controls position: it keeps its speed against the sand until its own collision detection stops it. Ways to measure: time per move in Python (free, no robot change), position during a move with `r_RRC_GetRobT` in `T_CTRL` (already on the robot; may report the planned position), joint torque (needs new RAPID). Stopping in the middle of a move is not possible with RRC as it is. Stepped pressing (stop before the next small step) is possible but **on hold**: stamp depths are only 0.5-1 mm.

**Options on the controller** (from `system.xml` in the 1 Dec backup): 3124-1 Externally Guided Motion (EGM), 3114-1 Multitasking, 3123-1 Path Corrections, 3108-1 SoftMove, 3415-1 Force Control.

**Laser scanning (background research, 4 Dec):** possible only with an added scanner (laser line or 3D camera). Simplest: a fixed camera above the box (no robot change), or stop-and-scan with RRC as it is. Continuous scanning needs EGM to stream positions (robot change). It would measure the sand before and after stamping; it does not replace force sensing.

## B7. Files

| File | What it is for |
|---|---|
| `send_to_robot_abb.py` | **The only sender.** Uses tools stored on the robot, by name. Shovel only until Stage 3. |
| `data/settings.json` | **The one reference file**: wobj, box, TCPs, run options, air test |
| `MY/send_to_robot_abb_test.py` | The air test |
| `sand_design.gh` | **The stamp design.** Writes `data/out_operations.json` when Export JSON is pressed (replaces the shovel design). |
| `src/sand_operation_abb.py` | **Master** operation classes for the ABB workflow (stamps, drags, shovel). Restyled from the JW file, same output. |
| `src/ref_python/` | Helper modules that `sand_design.gh` **loads while running** (not copies of component code). Do not move or rename them. |
| `src/ref_python/sand_box.py` | Reads `box` from `settings.json` for the helpers |
| `src/sand_operation.py` | Shovel classes, used by `send_to_robot_abb.py` until Stage 3 and by the old `design.gh` |
| `tools/quad/`, `tools/single/` | Stamp tool models used by `sand_design.gh` |
| `config.json` | Only for the old shovel `design.gh` (its TCPs are the **old directions**, see C2). Keep it in `group_1`. |
| `design.gh` | Old shovel design. Not changed. |
| `JW/261204/` | JW's stamp GH, its own `src/` and `robot_job.py`. Reference only. Updated 4 Dec with carving (`CARVING_CHANGES.txt`): source for Stage 8. |
| `MY/backup_before_jw_merge_2026-12-04/` | Copy of our adapted files before the Stage 8 merge |
| `data/logs/` | Run logs (CSV), ignored by git through `group_1/.gitignore` |
| `data/out_operations.json` | The design to send. Still the shovel design from 2 December. |
| `examples/rrc_measure_force.py` | Prints the force, does not move the robot |
| `docker/docker-compose.yml` | Connects the computer to the robot |
| `robotstudio/backup/C161_R161_RW7-19_BACKUP` | Real robot, 1 December. Has RRC. |
| `robotstudio/backup/MAS_Sand_Scoop.modx` | Newest tool and box numbers (3 Dec) |
| `robotstudio/Robotic_Sandscapes_01.rspag` | RobotStudio pack |

**Not used anymore:** `data/robot_config.json` and `data/settings_test.json` (merged into `settings.json`, deleted). `JW/261204/robot_job.py` is an offline checker for the JW JSON; it sends nothing and is not needed.

## B8. Rules for Claude

- **Show code. Do not change scripts** unless the user asks for that file. The user edits, saves and commits. On request, Claude wrote `data/settings.json` and `src/sand_operation_abb.py`. Claude keeps this guide.
- Test copies only on a fake robot. Never send anything to the real robot.
- **Give edits as whole blocks or by their text, not only by line number.** Line numbers shift after the first edit (see C2).
- Do not give a function the same name as a GH component input.
- Read the newest saved files before giving line numbers.
- Use plain, short language. Say where each result comes from.
- Grasshopper: read components through the LAMCP bridge (serialising a script component needs the UI thread). **Never load a .gh file through the bridge**: ask the user to open it.
- **Start a new session like this:** read this file, run `git status` and `git log`, check Docker (`docker ps`, `docker inspect`), say where things stand, then ask about the open questions in B4 and the next stage in B3.

## B9. How `send_to_robot_abb.py` works (Stages 3-5)

- **Choosing a TCP:** `get_name()`. A `MultiToolStamp` has `tool_id` 1-4; the script finds the entry in `tcps` with that `stamp_id`. Other operations use `default_tcp`. A different `tool` than the one mounted pauses for a swap; a different TCP on the same tool switches without pausing.
- **Checks before connecting** (`load_operations`, `check_model_tcp`): TCP exists, operation allowed, numbers not `null`, model TCP within `tcp_tolerance` (three points of each frame, so 1 mm at 100 mm = about 0.6 deg).
- **Moves** (`robot_moves`): shovel operations are sent as they are; stamps as transfer + high, hover, press, hover, high. `thin()` leaves out frames that lie on the robot's own straight move. Speeds go through `get_speed()` so the tool never turns faster than `turn_speed`.
- **No box transform:** frames in the JSON are already in `ob_MAS_Sandbox`.
- **Export flags:** the stamp export always writes `robot_execution_supported: false` and `tcp_calibrated: false`. The script ignores these and uses its own checks instead.
- **Fake robot:** `fake_rrc.py` + run scripts in Claude's scratchpad (not in the repo): records commands, tracks the flange, uses placeholder TCPs = model TCPs with `flange_to_mount` = no offset.
- **Ctrl+C** stops sending after the current stamp (`one_move` false). The emergency stop is unchanged.

---

# PART C: Decisions, pitfalls and log

## C1. Decisions

| Topic | Decision |
|---|---|
| Tools and box for the main script | Stored on the robot, used by name |
| One reference file | `data/settings.json`. The robot is the master; the file copies it. |
| Sender | `send_to_robot_abb.py` only. `robot_job.py` is not used. |
| Stamp backend | `src/sand_operation_abb.py` (master) + helpers in `src/ref_python/` |
| Box frame | **GH space = `ob_MAS_Sandbox`.** The GH box was turned to the robot's orientation (route 1). No transform anywhere. |
| Box size | Only in `settings.json` (`box`). GH and helpers read it. |
| Design and box | The grid fits the box (`fit_to_box`, keeps the gaps, centred). Attractors are u/v fractions of the box. |
| Stamp heads | `tool_id` -> `stamp_id` in `settings.json` |
| TCP change | **No lift.** The stamp path changes heads high above the box (about z = 280). |
| Moves sent to the robot | Only the frames the robot needs (Stage 4, option B). Option A (leaner GH output) comes with the JW keyframes in Stage 8. |
| Speeds | Travel 50 mm/s and `Z5` in the air; stamp speed and `fine` at the sand; `one_move` false |
| Run log | One CSV per run in `data/logs/`, not committed |
| JW carving update | Take all of it (Stage 8), starting from JW's files, re-applying our edits; slimming down after (Stage 9) |
| Carving tool | Separate physical tool from the quad stamp tool |
| Tool changes | Same physical tool: carry on. Different tool: pause for a person. |
| Compaction | The flat base of the shovel, not a separate tool |
| Digging | Upright, not tilted 30 degrees |
| Tool x | Along the teeth, for both shovel tools |
| Box origin | Near right top inside corner |
| First real move | The air test, before any design |
| Force | Option A, for pressing only. Paused. |
| Speed sensing, stepped pressing | Not a stop signal (calculated). Stepped pressing on hold. |
| `load_tcps` | Kept for shovel classes only. Stamps carry their own TCP. |
| Type `go` before moving | Keep |
| Slow turns, one move at a time | Keep |

## C2. Pitfalls

### Numbers and directions

| Pitfall | What happened | How to avoid it |
|---|---|---|
| **Tool axes** | The design says down is z. `t_MAS_Shovel` says -y. | Check x, y and z of every tool |
| **Tool x across the teeth** | Digging would go sideways | Point x along the teeth |
| **Box x along the short side** | Old designs had x along the 600 side | GH box now = robot box (route 1) |
| **Same corner, different tilt** | Two box directions differ by up to 11 mm at the far corner | Measure all four corners |
| **Two shovel lengths** | 126.1 and 165.1 mm looked like a conflict | The difference is the 39 mm adapter |
| **`config.json` TCPs are the old directions** | x = (0.707, -0.707, 0), turned 180 degrees from the robot's `t_Compaction` | Only `design.gh` uses it. Do not trust its preview direction. |
| **Guessed weight** | 1 kg, 0.5 kg, `[0,0,1]`, `[0,0,50]` are all guesses | Weigh it |
| **All-zero data looks fine** | The no-load force test was first called good | Look at the raw numbers |

### Grasshopper and Python

| Pitfall | What happened | How to avoid it |
|---|---|---|
| **Helpers are loaded by path, with fingerprints** | Moving them to `src/ref_python` broke the GH until 16 paths were changed | Keep the folder layout. Change paths in components and helpers together. |
| **Line numbers shift after an edit** | A 4-line block became 7 lines; the next "line 58" edit landed on a `raise` | Edit from the bottom up, or give whole blocks |
| **Function named like a GH input** | `def fit_to_box` overwrote the `fit_to_box` toggle, so it was always on | Different names (`fit_grid_to_box`) |
| **GH does not watch files** | Editing `settings.json` or a `.py` changes nothing on screen | Recompute (F5). Stamp Movements reloads the box helpers itself. |
| **Python keeps modules in memory** | A changed box would stay old in the helpers | Handled in Stamp Movements `modules()` (checks the time stamp of `settings.json`) |
| **Export replaces the shovel design** | `sand_design.gh` writes `data/out_operations.json` | Git keeps the old one |
| **Two toggles named "Toggle"** | One is LAMCP `enable`, one is `fit_to_box` | Rename them |
| **Value list: only the selected value counts** | Layout direction needed 135, which was not in the list | Add one item; do not shift all |
| **Wiring copies** | All four Scale NU took the first point | Check each wire after copying components |
| **Stale stamp JSON** | `robot_job.py` refused the JW JSON: "loader changed since export" | Export again after changing helpers |
| **`assembly_id` includes file paths** | Changed when the tools moved folders, with the same model | Harmless |
| **7.1 hours** | Stamp speed 5 mm/s is used for all travel too | Stage 4 |

### RobotStudio

| Pitfall | What happened | How to avoid it |
|---|---|---|
| **`CalibData` is not a calibration** | RobotStudio makes it from the 3D model for new tools | Delete it |
| **Create Tool with the part in the wrong place** | The shovel ended up far from its tool | Use a plain part (A11) |
| **RRC disappeared from the controller** | 3 Dec, 11:42. Cause unknown. | Backup often |
| **Two folders called BACKUP_2** | The one in `C:\RobotStudio\Projects\...\User Files` has **no RRC** | Use only the one in the repo |
| **`.rspag` packs** | Some saves lost RRC or had old tools | Check a pack before committing it |
| **Restoring a backup resets settings** | `AutoIPAddress` and the tools go back | Set them again afterwards |
| **Restoring a RobotStudio backup to the real robot** | Would copy the wrong address setting | **Never do it** |

### Robot and script

| Pitfall | How to avoid it |
|---|---|
| Ctrl+C does not stop the robot | Emergency stop |
| Typing `go` about 2 seconds after the position appears | Compare with the pendant first |
| Skipping the small first run | Start with lift 20, tilt 2, speed 10 |
| The first joint move can swing widely | `"joint_first": false` (N6) |
| Docker left pointing at the real robot | Check with `docker inspect` before every test |
| A move reports back only with `FeedbackLevel.DONE` | Always ask for it |
| `speed` limits travel, not turning | Keep `turn_speed` |
| Acceleration is in % of the maximum | Not mm/s2 |
| Asking for stored tool numbers also switches that tool on | Remember it when checking |
| JSON: `"false"` in quotes counts as true | Write `true` and `false` without quotes |
| `.gitignore` does not hide files that git already tracks | - |

### Corrections to Claude's own advice
- Session 1: said the stored tool was probably wrong. Its axes only had other names.
- Called the no-load force test valid without seeing the numbers.
- Suggested jogging by hand while reading force. Manual mode stops RRC.
- Said the box part would move with the frame. It was the other way round.
- Said `safe_height` 100 was enough. 135 is needed for 100 mm clearance.
- Session 3: gave `git checkout` to undo the lift after it had already been committed.
- Session 3: line numbers in the 0b and 0d instructions shifted after the first edit.
- Session 3: named a function `fit_to_box`, the same as the GH input.
- Session 3: labelled the formula "robot x = 400 - GH y" as near left; it belongs to the far right corner.
- Session 3: said the JW helper modules might be copies of component code. They are libraries the components load.

## C3. Log

| When | What happened |
|---|---|
| **2 Dec** | Script, `settings.json` and dragging written. 96 moves sent on a fake robot. Force Control found in the robot backup. |
| **3 Dec, morning** | Force test on the real robot: connection works, all readings zero. Force paused. |
| 3 Dec, 10:05-12:07 | RobotStudio pack, air test, `robot_config.json`. RRC lost and restored in RobotStudio. |
| 3 Dec, 14:10 | New box frame at the near right corner |
| 3 Dec, 14:41 | **First moves on the real robot:** air test, 8 moves, back within 0.02 mm |
| 3 Dec, afternoon | Tools and box on the real robot. Corner check within 1-2 mm. JSON files moved to `data/`. Commit `8409d06`. |
| **4 Dec, morning** | Session 3. Docker down. Lift before TCP change written (committed in `59008ae`), then dropped. |
| 4 Dec | JW stamp GH (`JW/261204/261204_Stamp.gh`) read: own backend, `MultiToolStamp`, Quad, 180 stamps, 3,770 targets, 7 h at 5 mm/s |
| 4 Dec | `sand_design.gh` made by the user. `sand_operation_abb.py` restyled (same output, fake data). 0b paths, 0c identical targets. Commits `ad503d5`, `3daa4f9`. |
| 4 Dec | `settings.json` made the one reference file. Both scripts updated (fake robot). |
| 4 Dec | Route 1: GH box = robot box (401 x 599), `sand_box.py`, `fit_to_box`, attractors u/v. Follow test passed. 187 stamps, 0 blocked. |
| 4 Dec | Background research: laser scanning possible with an added scanner (B6) |
| 4 Dec, afternoon | Stamp design exported. Stages 3-5 in `send_to_robot_abb.py`, tested on a fake robot: 935 moves, about 0.9 h. `group_1/.gitignore` for `data/logs/`. |
| 4 Dec, evening | JW carving update (`b76f9d7`) read. Decisions for Stage 8 made. Backup copy in `MY/backup_before_jw_merge_2026-12-04/`. |

## C4. Sources
- Session 1 log: `MY/conversations/conversation_01.md` (old file places)
- ABB manual 3HAC083267, "Force control Standard for GoFa" (from session 1)
- Robot backups in `robotstudio/backup/`
- JW stamp project: `JW/261204/` (README, `robot_job.py`, original GH)
- UR reference for plane transforms: `MY_FILES/03_WEEK_03/101_roboting_trials.gh` (outside the repo; not changed)
