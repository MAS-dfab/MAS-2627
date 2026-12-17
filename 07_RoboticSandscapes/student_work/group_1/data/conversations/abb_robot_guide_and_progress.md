# ABB robot: setup guide and project progress

Last updated: 14 December 2026 (Part A for both robots, new B0, B8 and the PoWa pitfalls in C2). Before that: 7 December 2026, end of sessions 5-6 (last commit `dc45cd1`)
Branch: `sand-group01`.
Covers: session 1 (2 December), session 2 (3 December), session 3 (4-5 December), session 4 (5 December) and sessions 5-6 (6-7 December: RobotStudio, first real-robot carving, JW merge, 45° slicers).
**Start at B0**, which points to `data/conversations/Handover.md` for the current state. Robots: **GoFa CRB 15000** (2-8 Dec) and **PoWa CRB 1920** (since 8 Dec); Part A covers both.
All file paths start from `07_RoboticSandscapes/student_work/group_1/`, unless they say otherwise.

## Which part do you need?

| You are | Read |
|---|---|
| **Continuing this project** (a person or Claude) | **B0 first** (it points to `data/conversations/Handover.md`), then Part C |
| **Setting up the robot for the first time** | Part A |
| **Fixing a problem** | A8 (connection), `Handover.md` 6.1 (RRC stays at Main) and C2 (pitfalls) |
| **Setting up the virtual robot in RobotStudio** | `MY/models/python/robot_setup.md` (step by step, English + Korean; written for the GoFa, 7 Dec), plus A3 for the PoWa |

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

Our robots: **GoFa CRB 15000-10/1.52** (2-8 Dec) and, since 8 Dec, **PoWa CRB 1920-20/1.67** (RobotWare 8.2.1, RRC v1.1.0, collaborative speed control, max 250 mm/s). Both at `192.168.125.1`; the four RRC tasks, the ports and the Docker setup are the same.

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

**PoWa:** the virtual controller also needs `ISH_b_FunctionalityIsUsed := FALSE` (otherwise the collaborative speed control START routine blocks `T_ROB1` without a SafeMove configuration). **Virtual only:** on the real PoWa it stays TRUE and `b_RRC_AutoIPAddress` stays FALSE (confirmed 14 Dec). The package `robotstudio/Robotic_Sandscapes_01.rspag` holds both virtual values: **never restore it or a virtual backup onto the real robot**; load only the module `robotstudio/backup/MAS_Sand_Scoop_real_new.modx`.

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

**PoWa:** keep the scanner zone clear: while someone is inside, the collaborative speed control holds `T_ROB1` in its START routine or slows the robot. If the light ring is used (`Handover.md` 6.2): **ASI Setting** app → Light → **Enabled off** before the job, **on** again afterwards.

## A6. Jogging

- A running program blocks jogging. Press **Stop** first.
- Manual mode, motors on, then the **Jog** app. In RobotStudio you can also use **Mechanism Joint Jog**.
- GoFa: joint angles `0, 0, 0, 0, 90, 0` point the tool straight down (RobotStudio). PoWa: not recorded; the tool-change pose **[135, 10, 10, 0, −20, 0]** (flange horizontal, beside the left wall, jogged on the robot) is `swap_joints` in `data/settings.json`.
- To read the bare flange position, choose tool `tool0` and work object `wobj0`.

## A7. Pre-tests, in order

Stop at the first one that fails.

**PoWa (since 9 Dec):** the air test script was retired on 12 Dec (archived in `MY/models/python/`, where it no longer starts). Pre-test with the sender itself: type `no` first (values only), then `lift` 150 with a small `count` (in the air), then `lift` 50, then `lift` 0 (`Handover.md` section 6). Tests 5-7 were done on the PoWa: load kept at 1 kg (11 Dec), tools on the robot, corner check (14 Dec). The table and the air test below are the GoFa procedure (2-8 Dec).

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

### The air test (GoFa, retired 12 Dec)
```
python MY/send_to_robot_abb_test.py
```
(Now archived as `MY/models/python/send_to_robot_abb_test.py`.)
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
| Real robot: all four tasks at `RRC Main`, never `RRC-Connected` (10 Dec, PoWa) | Docker down or `abb-driver` gave up; wrong `robot_ip` or no `up -d` after editing; network (port, laptop not in 192.168.125.x, VPN); `b_RRC_AutoIPAddress` TRUE on the real robot; a task not really running or `T_ROB1` waiting in the speed control START routine (scanner zone); another client connected | Full table and check order: `data/conversations/Handover.md` 4.1 |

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

The box inside is 401 x 599 mm (measured outside 453 x 651, walls 26). On 3 December (GoFa) all four corners were within 1-2 mm, **including Z**, so the stored frame (new tilt) matches the box.

**PoWa:** the same corners and readings in `ob_MAS_Sandbox`, with `t_Stamp` (the head centre) instead of the shovel. The frame was taught in the RobotStudio station (11 Dec) and loaded on the real robot; the corner check on the real PoWa on 14 Dec was good (user; readings still to be recorded, `Handover.md` B1).

**In `wobj0`, GoFa only** (calculated, for a 400 x 600 box): near right 563.2, -376.1, 696.6. Near left 567.9, 223.9, 697.2. Far right 963.2, -379.2, 700.9. Far left 967.9, 220.7, 701.5.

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

**PoWa:** no tool changer. The heads `tools/single/3leg_stamp`, `4leg_stamp`, `6leg_stamp` include the PS tool changer and bolt onto the 6-hole flange, always on the same holes (turned 30° anticlockwise, seen facing the flange). One tool data for all heads: `t_Stamp` [−0.0005, −0.0002, 135], not turned, load 1 kg at [0, 0, 48.7]. Module from the virtual PoWa: `robotstudio/backup/MAS_Sand_Scoop_real_new.modx`; saving the real controller's module under a new name is still open (`Handover.md` A4). `MAS_Sand_Scoop_real.modx` is the GoFa record of 8 Dec.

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

**GoFa only (history). Place our shovel** (`tools/shovel_2.3.stp`) as a plain part, without Create Tool:
1. World position **0, 0, 39.003**, rotation **0, 0, 90**. The 39 mm is the adapter.
2. Set its local origin to World 0, 0, 0, with no rotation.
3. Check: the teeth tip is near X -29, Y 29, Z 165.
4. Drag it onto the robot and choose **Yes**.

**Quad stamp tool** (GoFa plan, dropped on 5 Dec for single-head stamps): the same way, using the measured `flange_to_mount` (adapter height and bolt angle) instead of 39 mm and 90 degrees. Check: each `t_StampN` frame sits on its head's contact point, tilted 30 degrees outward like the model.

**Set the sand box frame with three points:** snap to the box's **inside corners** (snap mode End), not to frame axes. X1 = origin corner, X2 = a point along x, Y1 = a point along y. Z must point up.

**Is tool data linked to geometry?** Only if it was made with Create Tool. Otherwise it is only numbers. Right-click the tool: if **Detach** is available, it is attached.

---

# PART B: Where the project stands

## B0. Pick up here (14 December 2026)

**Current state, files, run steps, numbers and open items: `data/conversations/Handover.md`** (merged with the former `progress_debrief.md` on 14 Dec). This guide keeps Part A (robot setup, GoFa and PoWa), the GoFa history of Part B (2-8 Dec) and Part C (decisions, pitfalls, log).

**In one paragraph:** since 8 Dec the project runs on an **ABB PoWa CRB 1920-20/1.67** (RobotWare 8.2.1, RRC v1.1.0, collaborative speed control) and does **point stamping** with three heads (`tools/single/3leg_stamp`, `4leg_stamp`, `6leg_stamp`, one tool data `t_Stamp`). Design file `sand_design_final.gh`, one sender `send_to_robot_abb.py` (head changes at the tool-change pose, end park, light ring). Full jobs ran in the sand on the real PoWa on 9 Dec (64 stamps), 11 Dec (104, twice) and 14 Dec (129, 1.04× the planned time). On 14 Dec the team checked the corners and each head's +X direction, confirmed the RRC and speed-control settings and watched the end park (user). Carving (`t_Carve`, `t_Carve45`, GoFa numbers) is paused. Day by day: `data/log/project_log.md`; session records: `data/conversations/conversation_01.md` to `conversation_05.md`.

**How Claude starts a session:** follow `group_1/CLAUDE.md`; read `Handover.md`, then section 0 of the newest `conversation_0x.md`; `git status`, `git log --oneline -5`; check which GH file is open through the LAMCP bridge (never open a .gh from a script); state where things stand and ask which open item to take. Never contact the robot.

## B0 (7 December, GoFa). Pick up here at the end of sessions 5-6, kept for reference

**Where things stand in one paragraph:** The lean workflow from session 4 has now run in **RobotStudio** (full job, 1,145 moves) and on the **real robot** (air test, corner check and carving runs with `t_Carve`, 7 December). The tools sit on a **Zimmer tool changer (39 mm)**, so the blade tip is at **174 mm** from the flange; `t_Carve` and `t_Stamp` are stored on the real robot and match `settings.json`. The sender now **checks the robot's stored tool and work object before `go`**, has **test-run options** (`lift`, `count`) and a **tool-change stop** (lift to 150 mm, type `go`). The GH got a red **DESIGN INPUT** group (any design curves plug in there), a **Sine curves** test design, **same blade direction** on every curve, adjustable **curve-follow tolerance**, and JW's **spatial gradient, 08 PREVIEW and 06B estimated surface**. New **45° slicers** (`tools/slicer_45`) have their own tool data **`t_Carve45`** (tip 189 mm, 135° turn), picked automatically by the Carve model's folder. **Not done yet:** `t_Carve45` on the real robot is unconfirmed (the saved "real" module turned out to be the virtual one), the newest export has no stamps, and nothing with `t_Carve45` or the tool change has run on a robot. The project may move to an **ABB PoWa cobot** (specifications to be advised).

### Current numbers (the robot is the master)
| Item | Value | Real robot | RobotStudio pack | `settings.json` |
|---|---|---|---|---|
| Tool changer | Zimmer LWR50F + LWR50L, **39 mm**, 0.7 kg (user's value from the data sheets) | mounted | `pa_Toolchanger_Zimmer_LWR50F-00-01-A` on the flange, not turned | `"tool_changer": 39.0` |
| `t_Carve` (slicers `tools/slicer`, slice_4-6) | [0, 0, **174**], q [0.707106781, 0, 0, 0.707106781] (90° mount turn), 0.8 kg at [0, 0, 27.2] | ✓ stored (module saved 7 Dec 09:50, commit `22012fe`) | ✓ | ✓ `on_robot: true`, `models: tools/slicer`, `blade_angle: 0` |
| `t_Stamp` (stamps `tools/single`, slice_1-3) | [0, 0, 174], same turn, 0.8 kg at [0, 0, 27.3] | ✓ stored | ✓ | ✓ `on_robot: true`, `models: tools/single` |
| **`t_Carve45`** (45° slicers `tools/slicer_45`, slice_7-13) | [0, 0, **189**] (tip at model z 150 + 39), q [0.382683432, 0, 0, 0.923879533] (**135°** = 90° mount + 45° blade), 0.8 kg at [0, 0, 27] (estimate) | **unconfirmed** (see outstanding 1) | ✓ (pack 7 Dec 22:52; `Slice_45` placed at 39 mm; TCP x along the blade, 0.0°) | **`on_robot: false`**, `models: tools/slicer_45`, `blade_angle: 45` |
| `ob_MAS_Sandbox` | unchanged (B2) | ✓ | ✓ | ✓ |
| Sand Z | **-35** (measured 7 Dec; the first value -31 was 4 mm too high) | – | – | GH slider |
| Joint 6 range | ±270° (from `MOC.cfg`) | | | |
| tool0 at joints 0, 0, 0, 0, 90, 0 (RobotStudio) | 867, 0, 1116 mm; tool0 z down, x towards the robot; with `t_Carve` the blade lies along box Y | | | |
| Run options | travel 150 mm/s, Z20; drag Z1; accel 30 %; max speed 250; turn 45 °/s; **`lift` 0, `count` 0, `swap_z` 150** | | | ✓ |

### Outstanding steps, in order
| # | Step | Who / waiting on | How |
|---|---|---|---|
| 1 | **Save `MAS_Sand_Scoop` again from the REAL controller.** The file `robotstudio/backup/MAS_Sand_Scoop_real.modx` saved on 7 Dec 22:51 is byte-identical to the virtual (RobotStudio) module: it has RobotStudio's shovel numbers (165.104, -11.327) and lacks `t_MAS_Shovel`, `Test_Tip`, `t_Tip_test`, which are on the real robot. The true real record of 09:50 is in commit `22012fe`. | User (+ instructor) | RobotStudio -> Controller -> Add Controller -> **One Click Connect**, check it is the real controller (192.168.125.1, not `vC161_R161_RW7-19`) -> RAPID -> `T_ROB1` -> `MAS_Sand_Scoop` -> Save Module As. Claude compares it with `settings.json`. |
| 2 | **Store `t_Carve45` on the real robot** if it is not there, then set `"on_robot": true` | User + instructor | Guide A10: `TASK PERS tooldata t_Carve45:=[TRUE,[[0,0,189],[0.382683432,0,0,0.923879533]],[0.8,[0,0,27],[1,0,0,0],0,0,0]];` (keep the other entries). Re-save the module (step 1) for Claude to check. |
| 3 | **Air test with `t_Carve45`** | User | `air_test.tcps` = `["t_Carve45"]` (now `["t_Carve"]`); small first, then larger tilts (A7); the tip must stay still |
| 4 | **Corner check with `t_Carve45`** | User | A9 with tool `t_Carve45`: origin corner about X 0, Y 0, Z 0. Confirms the 189 mm tip (RobotStudio once had 191 from a part placed at 41 mm). |
| 5 | **Stamps in the job.** `data/out_operations_3.json` is set to Job = Both but has **0 stamps**: Large every = 1 makes every curve large and the Large pattern `34` has only digits | User (design) | Give some points a letter (e.g. Large every 2 so small curves take `R`, or a letter in the Large pattern like `3R4`), export with a new `file_name`, set the sender's `JOB` line, run `tests/run_fake.py`; Claude checks the order (all carving, tool change, stamps) |
| 6 | **Ask the instructor how tool swaps must be done.** The sender lifts to `swap_z` (150 mm above the wall top) and waits for `go` with RRC running. If the rule is motors off / emergency stop during a swap, RRC stops: then run carving and stamps as two separate jobs | User + instructor | – |
| 7 | **Real-robot runs with `t_Carve45`** and the first **tool change** | User (+ instructor) | Values only (type `no`; check line `0.00 mm, 0.00 deg`) -> `lift` 150 / `count` 1 -> in the sand `count` 1 -> a few -> all. Set `lift`/`count` back to 0 afterwards. |
| 8 | **Send the run logs** (`data/log/runs/run_*.csv`) for checking; explain the 12:34 run on 7 Dec (its log stops after 9 moves of curve 3, which looks like Ctrl+C) | User | Claude compares planned and actual time per move |
| 9 | **Weigh** the printed tools (slicer, 45° slicer, stamp) and, if possible, the Zimmer parts | User | Replace the estimated 0.8 kg loads: robot first, then `settings.json` |
| 10 | **Check slice_7 and slice_8 shapes.** slice_7's tip is 36 mm wide across the blade (passes the GH check at 1.8x); slice_8 has a small tip and leaves 1 sine curve out at the wall (edge margin 40) | User | Look at the models / prints |
| 11 | **Possible move to an ABB PoWa cobot (specifications to be advised).** See the list below. | Waiting on the specifications | – |
| 12 | Optional: faster side presses. Each on-the-spot 20° tilt takes about 4 s (RobotStudio and real robot), so jobs with side presses take 1.3-1.5x the planned time | Claude proposes, user decides | The sender slows on-the-spot turns to 45 °/s with a 9 % override; acceleration 30 % slows them further |
| 13 | Housekeeping | User | (a) sender comments: the `COUNT` line has its comment three times, the `STORED_TOLERANCE` comment sits at the end of the `SWAP_Z` line; library docstring line for `TCP` missing; (b) GH: Preview Off on the components now duplicated by 08 PREVIEW, Update surface off while designing, wire `Gradient guide curve` to the "Gradient guide" preview row, name the `Work points per curve` panel, Job + export comment still says `data/out_operations.json`; (c) `*.rhl`, `*.3dmbak`, `*.satbak` in `group_1/.gitignore` (17 such files tracked; `git rm --cached`); (d) the fallback lines `ROOT = ...` (sender) and `folder = ...` (Box) can become `ROOT = HERE` / `folder = gh_folder`; (e) `progress_debrief.md` still describes 5 December: update it for teammates (English + Korean) |

**Move to an ABB PoWa cobot (outstanding 11), what will need redoing once the specifications are known:**
| Area | What changes / what to check |
|---|---|
| RobotStudio | New robot model and virtual controller with RRC (four tasks `T_ROB1`, `T_CTRL`, `T_RX`, `T_TX`; `b_RRC_AutoIPAddress`); rebuild the station (changer, tools, box, collision set); update `MY/robot_setup.md` |
| Real controller | Is RRC installed and configured? Network address -> `robot_ip` in `docker/docker-compose.yml` (A3) |
| Box position | A new robot base means a **new `ob_MAS_Sandbox`** (3-point frame in RobotStudio + corner check A9). The GH works in box coordinates, so the design itself does not change; only the robot side does |
| Flange and tools | Does the Zimmer LWR50F fit the PoWa flange? If an adapter is needed, `tool_changer` and all TCP heights change; the **mount turn** (90° now) may change, and with it every quaternion (`t_Carve`, `t_Stamp`, `t_Carve45`); loads |
| Joint limits and reach | Read `MOC.cfg` (joint 6 range: wrist wind-up between curves); reach over the whole box at the travel height; the "tool down" pose (joints 0, 0, 0, 0, 90, 0 is GoFa-specific) |
| Speeds | Collaborative speed limits vs `travel_speed` 150, `max_speed` 250, `accel`, `turn_speed`; the side-press timing |
| Re-test | Fake robot -> RobotStudio air test and job -> real air test, corner check, values only, in the air, in the sand (as in sessions 5-6) |
| Documents | Part A of this guide, `settings.json` notes, `MY/robot_setup.md`, `progress_debrief.md` |

### What was tested in sessions 5-6, and how
| Thing | Result | Label |
|---|---|---|
| Air test, `t_Carve` | Tip still during the tilt; `done, 0.00 mm` | RobotStudio |
| Full carving job (1,145 moves, sine-free Grid design) | Ran through, no collision highlights, 18.0 min vs 13.5 planned (2.8 min of it: 46 side-press tilts at about 4 s each) | RobotStudio |
| Air test, `t_Carve` (lift 50, tilt -30, speed 40) | `done, 0.04 mm`; flange-to-tip 174.0 mm | Real robot |
| Corner check, `t_Carve` | "good" (readings not recorded) | Real robot |
| Carving runs 7 Dec (`t_Carve`, sand assumed at -31) | 12:34 curves 1-2 + 9 moves of curve 3 logged (stopped); 12:41 curve 1 at `lift` 150 (31 moves); 12:44 curves 1-4 in the sand (159 moves, 6.8 min vs 4.6 planned). Cuts were about 4 mm shallower than designed (real sand at -35) | Real robot |
| Stored-tool check, `lift`/`count`, job-file print | As designed; wrong tool data (90°, 39 mm, 2 mm work object) stops before `go` | Fake robot |
| Tool change (lift to 150, `go`) | `go` -> stamps run; anything else -> stops, nothing for the stamp sent | Fake robot only |
| `t_Carve45` job | Check line 0.00 mm, 0.00°; blade along every curve (0.0°) | Fake robot + GH in memory; RobotStudio station geometry |
| Same-direction frames, follow sliders, sine curves, JW gradient (Spatial = False identical), Imprint / estimator fix | Identical results where expected; see C3 | GH in memory |
| **Not tested anywhere on a robot** | `t_Carve45`, the tool change, stamps after carving, Spatial gradient = True, the sine design | – |

**How Claude starts the next session:** read this B0, then C1-C3 "Sessions 5-6"; `git status`, `git log --oneline -5`; `docker ps` (never against the real robot); check which GH files are open through the LAMCP bridge (never open a .gh from a script); state where things stand and ask which outstanding step to take. Follow `group_1/CLAUDE.md` (propose, the user edits; tests on the fake robot or in memory).

---

## B0 (previous). Pick up here (end of session 4, 5 December, after 9f), kept for reference

**Where things stand in one paragraph (session 4, after 9f, commit `c58edce`):** Stage 9 is done. `sand_design.gh` is now the lean rewrite (B3 Stage 9; 11 small Python components, groups 01 BOX, 02 GRID + CURVES, 03 MOTION VALUES, 04 CURVE OPERATIONS, 05 TRAVEL + CHECK, 06 IMPRINT, 07 JOB + EXPORT): the grid rows (or columns, "Curves along") become the design curves (optional wave graph), sorted by index into large / medium / small; per work point a digit makes a carve and a letter a stamp; carving runs first, then stamps. Motions live in the library `src/sand_operation_abb.py` (one class per motion); `send_to_robot_abb.py` (new, 161 lines) sends the exported `data/out_operations.json`. Tested on a fake robot only (user's export: 7 carving curves, 2,666 moves, about 21 min). Tool data `t_Carve` (slice_4-6) and `t_Stamp` (slice_1-3) are calculated (both [0, 0, 135], 90 deg mount turn) but **not on the robot** (`on_robot: false`, so the sender refuses). The old design, sender and library are in `MY/backup_before_lite_2026-12-05/`. Nothing of the new design has run in RobotStudio or on the real robot; the last real-robot activity was the air test and the corner check on 3 December (shovel tool).

**Outstanding steps (after 9f), in order:**

| # | Step | Who / waiting on | How |
|---|---|---|---|
| 1 | Backup of the real robot | User + instructor | A10 step 1 |
| 2 | **Store `t_Carve` and `t_Stamp` on the robot** (`MAS_Sand_Scoop`, `TASK PERS`) | User + instructor | A10. Both: point [0, 0, 135], quaternion [0.7071068, 0, 0, 0.7071068]; load 0.1 kg at [0, 0, 42] (carve) / [0, 0, 43] (stamp) |
| 3 | **Check the 90 deg mount turn** in RobotStudio | User | At joint 6 = 0 the blade lies along box y; tool0 x should then point along world x. If not, only the quaternion in `settings.json` (and on the robot) changes, the GH does not |
| 4 | Tool models in RobotStudio | User | A11: attach the .sat (`tools/slicer/slice_4.sat`, `tools/single/slice_1.sat`) with rotation 0, 0, 90 and no offset; hide or delete the UR10e wrist bodies |
| 5 | Compare the robot module with `settings.json` (N2) | User | Save `MAS_Sand_Scoop` as `robotstudio/backup/MAS_Sand_Scoop_real.modx`; Claude compares |
| 6 | Set `on_robot: true` for the stored TCPs | User | `data/settings.json` |
| 7 | Air test with the new tool | User | `air_test.tcps` = `["t_Carve"]`; A7 tests 2-4 (RobotStudio, then real, small first) |
| 8 | **Stage 6 in RobotStudio** | Claude + user | Export a small job (1-2 curves); check wrist turns on transfers, carving drags, side presses near walls, real run time (fake robot: about 21 min for 7 curves) |
| 9 | Stage 6 on the real robot | User (+ instructor) | `send_to_robot_abb.py`, type `no` first (values), then one operation 150 mm above the sand (lift the design), then one in the sand, then a few, then all (N9-N11) |
| 10 | Weigh the printed tools | User | Replace the estimated 0.1 kg (A10, `settings.json`) |
| 11 | Optional tidy-up | Claude shows, user edits | The two "copy in MY/" fallback lines (Box component `folder = ...`, sender `ROOT = ...`) can become `folder = gh_folder` / `ROOT = HERE` |
| 12 | Q11: `*.rhl` in `group_1/.gitignore` | User | Housekeeping |

Teammates: see `group_1/progress_debrief.md`; their AIs follow `group_1/CLAUDE.md` / `group_1/AGENTS.md`. The fake robot is now in the repo: `python tests/run_fake.py` (from `group_1`, `mas26_t1`).

**Outstanding tasks (older list, kept for reference; items 2, 4, 5 done in session 4):**

**Session 4 (5 December) decisions:** reference scripts are in `MY/ref_scripts/` (`sample_gh_1.gh`, `send_to_robot_test.py`), style in B10. **Shovel design scrapped** (Q2): delete it in the repo, keep the shovel tool data on the robot until a stamp TCP replaces it in the air test. **Force dropped** (Q4, Q5): stronger tools plus a bounds check in the sender. **Tools that will run: single-head stamps (`tools/single/`) and the slicer. The quad tool is not used.** `t_Dragging` goes with the shovel (Q6). Q8: faster travel and larger zones (B4).

| # | Task | Waiting on | Details |
|---|---|---|---|
| 1 | ~~Commit Stage 8e~~ | - | Done in `ca221cb` (which also changed `send_to_robot_abb.py`, `settings.json`, `sand_design.gh`: "JW properties", not yet reviewed by Claude) |
| 2 | **Stage 9: rewrite as `MY/sand_design_lite.gh`** (plan 9a-9f in B3) | 9a: user runs the `git rm` and the `settings.json` edit. 9c: user creates the empty GH file and makes it active. | Style: B10 |
| 3 | **Stage 2: real TCPs** for the **single-head stamps** and `t_Carve` | **End effector models** in `tools/single/` and `tools/slicer/` (ideally with the adapter and flange bolt pattern), weights (Q9, Q10), and how many single tools | Claude calculates the tool data; then A10 (robot), A11 (RobotStudio), N2. `settings.json` needs one tool entry per single-head tool; the quad entries go. |
| 4 | Export again from `sand_design.gh` | Before Stage 6 | `data/out_operations.json` is still the old sampled stamp export from before Stage 8 |
| 5 | N6: set `"joint_first": false`; Q8 speeds and zones | Before Stage 6 | `data/settings.json` |
| 6 | **Stage 6: runs** | Stages 2, 4, 5 | RobotStudio first: wrist on transfers (up to about 140 deg, now about 25 mm above the box top), **edge stamps with the larger travel zone**, carving drags, real run time. Then the real robot step by step (N9-N11). |
| 7 | ~~Force sensing~~ | - | Dropped 5 Dec (Q4, Q5) |
| 8 | Q11: `*.rhl` in `group_1/.gitignore`? | User | Housekeeping. `PS/End_Effector_Slicer.3dm.rhl` was committed in `ca221cb`. |

**How Claude starts a new session:**
1. Read this file (B0, then B1-B9 and Part C).
2. Run `git status` and `git log --oneline -5` in `group_1`. Check that the uncommitted files listed at the top were committed.
3. Check Docker: `docker ps` (and `docker inspect abb-driver` if running). Never test against the real robot.
4. If the user works in Grasshopper, check which files are open through the LAMCP bridge (`Grasshopper.Instances.DocumentServer`). **Never open a .gh through the bridge.** Grasshopper only solves the active tab.
5. Say where things stand in a few lines, then ask which outstanding task to take (normally 2 or 3 above), and ask for what it is waiting on.

**The fake robot is now in the repo** (5 Dec): `tests/fake_rrc.py` + `tests/run_fake.py`; run `python tests/run_fake.py [job.json] [real]` from `group_1`. It reports moves, prompts, zones, travel-speed moves into the sand and the largest gap to a planned target. (Older notes on how it was first built:)
- `fake_rrc.py` replaces `compas_rrc`: it records every command, and tracks the flange (`MoveToFrame` target × inverse tool frame) so `GetFrame` returns the current TCP pose. `Debug(SetTool(...))` returns the tool's 7 numbers; `Zone` has `FINE`, `Z1`, `Z5`.
- A runner loads `send_to_robot_abb.py` as text, points `HERE`, the `settings.json` path, the job path and `LOGS` at test copies, replaces `input()` with "go", and runs `main()`.
- **Placeholder TCPs:** every `t_Stamp*` / `t_Carve` = the model TCP of its operations (`op.TCP`), with `flange_to_mount` = no offset (`[0,0,0]`, `[1,0,0,0]`) for both tools.
- **Checks used:** number of moves, `SetTool` names, prompts, zones, no travel-speed move below the hover height, every planned carving frame sent in order, flange not moving at head changes, refusal before connecting with the real `null` settings.

## B1. Status

*State up to session 4 (5 December). For the current state and numbers see B0.*

| Part | Status | Where |
|---|---|---|
| Connection: computer, Docker, RRC | **Works** | Real robot and RobotStudio |
| Air test | **Passed** for both shovel TCPs (3 Dec). Script now reads `settings.json`. | Real robot and RobotStudio; new settings: fake robot |
| Corner check | **Passed, within 1-2 mm, Z included**, checked in `ob_MAS_Sandbox`. Q1 closed. | Real robot |
| **Stamp + carving design** `sand_design.gh` | **Works** (Stage 8). Carving value list 0 = stamps: 187 stamps, **1,121 keyframe targets** (5-6 per stamp), 0 blocked, heads 12 / 70 / 83 / 22. 1-5 = carving along curves with the slicer: e.g. mode 1, 3 curves, 90 work sites, 452 targets. Box from `settings.json`; grid, attractors and carving curves follow the box. Travel height lowered automatically (contact z about 25 instead of 280). | GH check |
| `send_to_robot_abb.py` | **Stages 3-5 and 8e done:** sends stamps (TCP by `stamp_id`, 5 moves per stamp), carving (`t_Carve`, stop 8 mm above the sand to change speed, `Z1` in drags) and shovel operations; travel 50 mm/s + `Z5` in the air; one CSV log per run. **Refuses to connect while any used TCP or `flange_to_mount` is `null`.** | Fake robot (placeholder TCPs) |
| `data/out_operations.json` | Stamp design exported on 4 Dec in the **old sampled format** (before Stage 8). Export again from `sand_design.gh` for keyframes or carving. The 2 Dec shovel design is in git history. | - |
| TCPs `t_Stamp1-4`, `t_Carve` | **Not on the robot.** `null` in `settings.json`, as are both `flange_to_mount`. Stage 2. | - |
| Force readings | **All exactly 0.0**, paused | Real robot |
| Docker | **Down** (checked 4 December) | - |

## B2. Current numbers

*Numbers as of session 4. The tool data changed in sessions 5-6 (tool changer 39 mm, `t_Carve` / `t_Stamp` at 174, new `t_Carve45`): see the table in B0. `wobj` and `box` below are unchanged.*

**Everything lives in `data/settings.json`** (since 4 December). The robot is the master: numbers are copied from the robot into the file, never the other way round.

| Section | Contents |
|---|---|
| `wobj` | `ob_MAS_Sandbox`: 563.2, -376.11, 696.61 / 0.999977787, 0.00048732, -0.005371099, -0.003916418 (new tilt) |
| `box` | inside 401 x 599, depth 73, wall 26, floor 27. Same frame as `wobj`. |
| `tcps` | Keyed by pendant name. `t_Compaction`, `t_Excavation` (numbers below); `t_Dragging`, `t_Stamp1-4` (tool `quad`) and `t_Carve` (tool `slicer`, the 5 carving types) = `null` |
| `default_tcp` | Compaction, Excavation, Dragging -> their TCP; the 5 carving types -> `t_Carve` |
| `tools` | `quad` and `slicer`, each with `flange_to_mount` = `null`: not measured (Stage 2) |
| `tcp_tolerance` | 1.0 mm |
| run options | `one_move` **false**, `travel_speed` 50, `travel_zone` `Z5`, `drag_zone` `Z1`, `joint_first` **true** (N6: set to false), `accel` 30, `max_speed` 100, `turn_speed` 20 |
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
| Git | Up to Stage 8 committed (`782230c`). Uncommitted at the end of session 3: the Stage 8e edits (`send_to_robot_abb.py`, `data/settings.json`), `tools/slicer/`, this guide (see B0). |

## B3. Stage plan

Rules: Claude shows code and line numbers, the user edits and commits. Tested on a fake robot after each stage, in RobotStudio where noted.

- [x] **Stage 0. Stamp GH linked to the ABB backend**
  - [x] 0a. Lift before a TCP change removed (not needed: the stamp path changes heads at about z = 280)
  - [x] 0b. `sand_design.gh` linked to `src/sand_operation_abb.py` and `src/ref_python/` (16 path edits)
  - [x] 0c. Same 180 stamps / 3,770 targets as the JW original, 0.0 mm apart (GH check)
  - [x] 0d. GH box = robot box, size from `settings.json`; grid fits the box (`fit_to_box`); attractors as u/v fractions of the box. Follow test 380 x 560 passed, then set back to 401 x 599.
- [x] **Stage 1. Checkpoint.** Air test reads `settings.json` (fake robot), old JSON files deleted, committed.
- [ ] **Stage 2. Stamp and carving TCPs.** Measure `flange_to_mount` for the **quad** tool and the **slicer**, weigh both (N3). Claude calculates `t_Stamp1-4` and `t_Carve` from the model TCPs. Put them in `MAS_Sand_Scoop` (instructor, A10), check N2 at the same time, sync to RobotStudio, place both tools (A11), fill `settings.json`.
- [x] **Stage 3. Sending stamps.** `send_to_robot_abb.py` imports `sand_operation_abb`; `MultiToolStamp` -> TCP by `stamp_id`; shovel -> `default_tcp`. Stops before connecting if a TCP is missing, `null`, not allowed for the operation, or its model TCP (through `flange_to_mount`) is more than `tcp_tolerance` off. Fake robot: 3,977 moves, flange does not move at head changes; old shovel JSON still runs.
- [x] **Stage 4. Run time.** `robot_moves()`: per stamp one straight transfer, then high -> hover -> press -> hover -> high. Travel 50 mm/s + `Z5` in the air, stamp speed + `fine` at the sand. Frames the robot passes anyway are left out (`thin`, 0.1 mm / 0.1 deg). A transfer keeps its planned frames if one straight move would take the mount more than 1 mm lower. `one_move` false: a whole stamp is sent at once. Fake robot: **935 moves, about 0.9 h** (was 3,977 and 7.1 h; acceleration and stops not included), path inside each stamp identical (0.0000 mm).
- [x] **Stage 5. Log.** `data/log/runs/run_YYYYMMDD_HHMMSS.csv` (ignored by git, `group_1/.gitignore`): operation, type, tcp, move, x, y, z, speed, zone, planned_s, actual_s.
- [ ] **Stage 6. Runs.** RobotStudio whole design (N8): check the wrist on transfers (up to about 140 deg turn in one move, now only about 25 mm above the box top because of the automatic travel height), carving drags, and the real run time. Real robot: values + `no` (N9), one stamp 150 mm above (N10), one stamp in sand, a few, all (N11).
- [ ] **Stage 7. Guide** after each stage.
- [x] **Stage 8. JW carving update** (`JW/261204/CARVING_CHANGES.txt`, commit `b76f9d7`). Took **all four** JW changes (J1 carving along curves with the slicer tool, J2 keyframe output for stamps, J3 Plate Rock motion, J4 angles up to 80 deg). Method: started from JW's new files and re-applied our edits. **JW files were not changed.** Copy of our files before the merge: `MY/backup_before_jw_merge_2026-12-04/`.
  - [x] 8a. JW GH read (only 05 Stamp Movements, 04 MotionGradient and the three 06 previews changed)
  - [x] 8b. Decisions: follow JW on the 12 removed Stamp Movements inputs (fixed defaults: wall rotation on, Live update on, frame output keyframes); JW's automatic travel height; carving curves mapped onto the box; carving drags smooth (`Z1`), the rest stops
  - [x] 8c. `src/sand_operation_abb.py` = JW's new `sand_operation.py` + 4 edits (helper paths, box from `stamp_boundary_v16`); `stamp_export.py` + 5 path lines; `stamp_imprint_v16.py` + `sand_box` in 9 places; `stamp_gradient.py`, `stamp_solid_preview_v12.py` as JW. Existing stamps unchanged (fake data). Slicer model copied to `tools/slicer/`.
  - [x] 8d. JW's Stamp Movements and carving controls pasted into `sand_design.gh`; merged scripts (JW + our paths/box) in Stamp Movements, MotionGradient and the three previews; old controls removed (Tool mode selector kept). New **CarveMapping** component: `S` = JW's 600 x 400 design box turned onto the robot axes, `T` = 401 x 599 from SandBox -> Rectangle Mapping -> `carve_curves`.
  - [x] 8e. `settings.json`: `tools` (quad, slicer) with `flange_to_mount` each, `t_Carve`, carving types in `default_tcp`, `drag_zone` Z1. `send_to_robot_abb.py`: carving never uses `stamp_id`; `carving_moves()`; model TCP check per tool. Fixed a rounding bug in `robot_moves()` (keyframe stamps). Fake robot: all 6 carving variants and both stamp formats run; nothing at travel speed below the hover height.
  - [x] 8f. Guide
- [x] **Stage 9. Slimming down** (done 5 Dec, commit `c58edce`; the sub-steps below kept their original plan text, the progress notes say what was built) to the style in B10 (decided 5 Dec: section headers + one short comment per step; `src/` keeps its classes but is trimmed). Each step: tested copy in the scratchpad first, GH output compared before/after (same targets), sender on the fake robot.
  - **Decided 5 Dec (later): rewrite, not trim.** A new lean copy `MY/sand_design_lite.gh` in the `sample_gh_1` structure (components pass plain points, curves and plane trees). It keeps **all 5 stamp motions, all 5 carving modes, wall avoidance by turning and the sand imprint preview**, labels **English only**. It replaces the earlier choice to keep the classes in `src/`. `sand_design.gh` stays as the reference until the copy matches it.
  - **Progress 5 Dec:** 9a done by the user (staged, not committed). 9b force scripts removed with it. 9c started: **01 Box (13 lines), 02 Grid (45), 03 Motion values (30) built** in `MY/sand_design_lite.gh` and saved; inputs copied from `sand_design` with English labels, faint wires, GooConverter on every input. Checks: same 187 points in the same order (0.0 mm) and the same motion values (5e-7 mm) as `sand_design` at its current settings; old and new grid code run side by side on 5 other settings (fit/no fit, uneven gaps, bent and wavy graphs, 0/45/90/135 deg, wall clearance 5-30): identical (1e-13 mm). Next: 04 Stamp planes. The quad head assignment (StampAssignment) is left out: one stamping TCP.
  - **Decided 5 Dec (later): `sand_operation_abb.py` stays as an external library of motion classes**, written like the old shovel `sand_operation.py` (base class + one small subclass per motion, `get_frames()`, `to_dict`/`from_dict`, `Sequence`). **Letters in a Pattern panel pick the class per point**, as in `design.gh` (`CCEE`): P Press, R Rock, S PressShift, T Twist, L PlateRock, any other character = empty point. The lean library is at **`MY/src/sand_operation_abb.py`** (153 lines) while the lite file lives in `MY/`; it replaces `src/sand_operation_abb.py` at 9f. The GH loads it from `src/` next to the GH file and drops it from memory first (`sys.modules.pop`), so the newest saved version always runs and the old `sand_design` copy is never used. `design.gh` was brought back by the user (on disk, still staged as deleted: `git restore --staged design.gh`).
  - **Progress 5 Dec (later):** Grid got an optional **Design area** curve (any closed curve from Rhino: the grid fits its bounding box and leaves out points outside it; empty = box minus edge margin; toggle renamed Fit to area). Tested: same 48 points as the old code at the user's current sliders; a circle r 120 gives 49 inside, 32 left out. Group outlines fixed (the groups had no colour). **04 Stamp planes built:** library + component (24 lines), Pattern panel `P`, a Letters note panel, temporary Travel height slider 25 mm (06 will compute it from the tool). Stamp mode value list and the `motion`/`mode` ports of Motion values removed (letters decide). Library vs old `MultiToolStamp` keyframes: **45 cases (5 motions x 3 value sets with tilt, rotation, extra depth, shift, twist, plate angle x roll 0/45/-90) identical (1e-13 mm)**; targets per stamp Press 5, Rock/PressShift/Twist 7, PlateRock 8. `PRSTL-` on 48 points -> 40 operations of the right classes. Note: the old code refuses plate angles over 30 deg; the panel in `sand_design` is set to 45 (it only errors in plate rock mode). The new library has no such limit.
  - **Progress 5 Dec (evening):** the Design area curve was replaced, on request, by a **rectangle set with 4 sliders as fractions of the inside box** (Area X/Y start/end, 0-1; it follows the box if `settings.json` changes). The edge margin now applies inside that rectangle (slider minimum 0), points outside it are left out also with Fit to area off, and Grid has an `area` output for preview. Default 0-1 gives the same 48 points as before; far-right quarter with 10 mm margin: 15 points inside x 210.5-391, y 10-289.5. **Max angle slider (30 deg)** on Stamp planes: stops with a message naming the point if the tilt (P/R/S/T) or plate angle (L) of a used point is over it. Pattern wraps (`pattern[i % len(pattern)]`). Carving modes per curve accepted: every point of a curve uses that curve's carving class.
  - Git: the user's commit `90d645f` (15:09) already contained the deletions, **including `design.gh`**, so `git restore --staged` had nothing to undo; `design.gh` is untracked on disk (21 KB, a newer version than the 13 KB last committed). To keep it: `git add design.gh` and commit. `90d645f` also added `MY/end_effector_variations.3dmbak` (18 MB Rhino backup).
  - **05 CARVE built (5 Dec, evening).** User's choice: **carving class per work point** (not per curve). Library (now 344 lines) got `CarveStation` + `SidePress` (1), `DoublePress` (2), `Zigzag` (3, stays in), `Drag` (4, stays in), `CurveStamp` (5, lifts), and `CarvePath` (one per curve: stations in order, drags along the curve between them or lifts; Continuous makes 1/2 stay in too; closed curves drag round to the start). `get_targets()` gives (frame, speed) per target. Canvas: carving curves, CarveMapping and Rectangle Mapping copied from `sand_design`; **Carve stations** (32 lines: curve -> polyline, work points by length, curve points between them, plane x along the curve, z down); **Motion values (carve)** = the same Motion values code with a `u` input (position along each curve), so depth / press angle / shift / speed follow the motion graph along each curve as before (the main Motion values got the same code with `u` unconnected); **Carve planes** (31 lines): **Carve pattern panel, one line per curve (lines repeat), one character per work point**: 1-5 as above, `-` leaves the point out and a drag runs through it. Tests: vs old `CurveSidePress`...`CurveStamp` on 6 curves (3 user curves, open polyline, closed circle, closed rectangle) x 5 modes x continuous on/off x side +/-1 = **120 cases, 9,992 targets identical** (positions 6e-14 mm, axes 3e-16, speeds equal; first try differed by ~1.4 deg at 3 polyline corners until lengths were measured with 2D hypot like the old code). Mixed patterns `12-45`, `1/3/4` per line, `4-`, `5` correct; JSON save/load gives identical targets. Live: 450 targets (old 452 = +2 repeated entry targets); all 270 in-sand targets match `sand_design` in x/y and orientation, 20 mm apart in z only because the user set Sand Z to -20 in the lite file (-40 in `sand_design`). Stamp 45-case test re-run after the library change: still identical.
  - Note: the old Carve planes looked "all the same direction" to the user; they do follow the curve (53 directions over 90 planes), the three curves are just long and fairly straight, mostly along y, so the planes look alike.
  - **05 rules (5 Dec, night), as asked by the user:** curves sorted by index into sizes with if statements: `c % Large every == 0` -> large, else `c % Medium every == 0` -> medium, else small (sliders, now 3 and 2). Each size has its own **pattern panel** (large `24`, medium `14`, small `345`) and **depth panel** (start,end along the Motion graph; placeholders 3,4 / 1.5,2.5 / 0.5,1). Motion values got a `weight` output (graph weight) so Carve planes applies the size's depth range. **Attractor** (point or curve, optional): every side press goes away from it (no attractor = the Side list). **Library rule change:** a drag (4) or zigzag (3) keeps the blade in the sand to and from its neighbours (`a.STAYS_IN or b.STAYS_IN`), so `24` keeps dragging; single-character patterns unchanged. **Height line** in Carve stations: `def height(u, i): return 0.0` (mm above the sand per point, u along the curve, i = curve index). **Max angle** is now one rule for stamps and carving: no target may lean more than Max angle from vertical, measured on the real frames (`acos(-z.z)`), slider shared. Tests: uniform patterns still identical to the old code (120 cases); sizes for 6 curves L S M L M S; attractor at -x on a +y curve -> side -1, blade moves +x (away); `24`/`14`/`4` -> one lift in and out per curve; lean 45 deg stops at 30, runs at 45; height `5 sin(pi u)` -> -40 / -35 / -40. Live: Carve planes stops with "leans 45.0 deg ... over the max angle of 30" because the Press angle panel is still 45,45 (user's value, not changed). Stamp planes 160 stamps / 800 planes.
  - Stamps and carving are two independent sets, both computed; 08 Export will get a switch for which one is written (and previewed).
  - `design.gh` re-committed by the user (`83195e2`).
  - **Carve Z control (5 Dec, night; user chose "graph + clamp"):** height = where a work point sits (the surface the blade enters from, measured from Sand Z); depth = how far the blade goes below it; blade tip = Sand Z + height - depth. New in Carve stations: **Z graph** (Graph Mapper along each curve, 0 = floor + min, 1 = sand top; flat at 1 by default = no change) and **Min above floor** slider (10 mm; floor = -box depth from `settings.json`, so the lowest tip is -63); the `height(u, i)` line still adds on top. Every point is held between floor + min and the sand top; Carve planes also holds each blade depth so the tip never goes below floor + min. Both show a warning with the number of points held. Tests: neutral = identical to before, no warnings; ramp graph -63 -> -40 along the curve; height +10 -> 520 points held at the sand top; depth 50-60 -> 141 depths held, lowest tip exactly -63. (Pitfall: a Graph Mapper's graph is read-only; a copied Bezier graph only takes new grip values after its non-public `UpdateEquation` is called.)
  - **End effector model format (decided 5 Dec):** send **.3dm (master, read by the GH) + .sat (exported from it, for RobotStudio, like `tools/examples/Sandbox.sat`, `Shovel.sat`)**; not .obj (mesh only, no units, no named points). Convention: model each tool in **flange (tool0) coordinates**: origin = centre of the flange face, +Z out of the flange towards the tip, X = flange x (bolt pattern); then the TCP read from the model is the robot tool data directly (no flange_to_mount measurement, no RobotStudio placement offset). TCP on its own layer `TCP` (point at the tip + short line along the axis, or a plane); adapter included; mm; one file per tool in `tools/single/` and `tools/slicer/`.
  - **Slicer models received (5 Dec, 16:22-16:25):** `tools/slicer/slice_1`...`slice_6` (.3dm + .sat). The old `End_Effector_Slicer.3dm` moved to `tools/examples/` (so `sand_design`'s carving model path now points to a missing file). Read from the .3dm (not opened in Rhino): mm; layers `RobotWrist` (UR10e wrist, 4 bodies, z -40.9..0, for reference: same ISO bolt holes as the GoFa) and `End-Effector_Design::STAMP` (tool, 1 body for slice_1-3, 2 for slice_4-6). Flange face at z = 0, tool along +Z: matches the convention. No `TCP` layer; from the geometry every blade ends in a straight edge at **z = 135, 51 mm long along model x (x -25.5..25.5), centred** (slice_4: 7 mm wide edge, y +/-3.5), so **TCP = (0, 0, 135), z along the tool axis, x along the blade**; the carving frames put x along the curve, so the blade runs along the curve (old slicer blade was at 45 deg). **slice_6 sits 0.5 mm lower** (z -0.5..134.5, tip at 134.5). Solid volumes 135-195 cm3 (about 0.17-0.24 kg if printed solid PLA; much lighter than the 1 kg guess: weigh). The **.sat files contain the UR10e wrist too** (5-6 bodies = 4 wrist + tool; `Shovel.sat` has 2), by the user's choice for importing into RobotStudio. Still open: which way the blade sits relative to the GoFa tool0 x when bolted (4 holes -> 90 deg steps), weights, which slicer for which carve, the stamping tools.
  - **Quick test of `sand_design_lite.gh` (full recompute, 5 Dec ~16:30):** no errors; only warning = the optional Attractor is empty. User settings at the time: Sand Z -20, Max angle 45, Press angle 45,45, travel 25, floor + min -63, 160 grid points. Stamps: 160 Press, 800 targets, lean 0, lowest -21, none outside the box. Carving: 3 CarvePaths, 456 targets, all 5 station types used (patterns 24/14/345), max lean 45.0 (= limit), lowest -24 (above -63), none outside the box. JSON save/load identical for both. Times: Stamp planes 412 ms, Carve planes 415 ms, the rest < 35 ms each (old Stamp Movements 4,076 ms + ToolAssembly 1,063 ms, but that includes tool/wall checks the lite file does not have yet).
  - **Tool decisions (5 Dec, evening):** slice_6 re-exported: now z 0..135, tip at 135 like the others. **All slicers share one TCP and can do every carve**; future slicers will follow the same spec. `End_Effector_Slicer.3dm` moved back to `tools/slicer/` (old tool, not used in future). **At joint 6 = 0 the blade lies along world/box Y** (the long edge), unlike the model (blade along model X): the tool sits on the flange turned 90 deg about the tool axis. If tool0 x points along world +/-X in that pose (to check in RobotStudio), the blade lies along tool0 y, so **`t_Carve` = point [0, 0, 135], quaternion [0.7071068, 0, 0, 0.7071068]** (90 deg about z: TCP x = blade). Only the robot tool data carries this turn; in the GH the model and its TCP turn together, so the tool preview needs no change. In RobotStudio, attach the .sat with rotation 0, 0, 90 and no offset, then hide or delete the UR10e wrist bodies.
  - **Estimated weights** (user: 3 walls of PLA, 15 % grid infill; assumed 0.4 mm lines = 1.2 mm walls, same for top and bottom, solid where thinner than 2.4 mm, PLA 1.24 g/cm3, bolts not included; Monte Carlo with 200,000 points per tool, volume within 1 % of the exact volume): slice_1 69 g, slice_2 82 g, slice_3 74 g, slice_4 74 g, slice_5 76 g, slice_6 76 g; centre of mass on the axis at z 40-45 mm. slice_4 and slice_5 each have a blade body that sits 25 cm3 inside the main body (Boolean union fails; slicer software merges them). Proposal: one tool load for all slicers, **0.1 kg at [0, 0, 42]** (heaviest + about 20 g of bolts).
  - **Draft stamp TCP** (no new stamp models yet; from `tools/single/assembly_single.3dm`, partly "Approximate" parts): head contact face at model z 0, mount plate top at z 101, tool pointing -Z in the model. In flange coordinates (flange at the plate top, +Z to the head): **`t_Stamp` = point [0, 0, 101]**, same 90 deg mount turn assumed; about 25 g, centre of mass [0, 0, 59].
  - **Carving curves fixed:** they were stored in the GH parameter in JW's 600 x 400 design-box orientation and turned onto the box every solve by CarveMapping + Rectangle Mapping. The parameter now holds the curves already in box coordinates (x 0-401, y 0-599); **CarveMapping and Rectangle Mapping removed**. Carve points identical (393 points, 0.0 mm). New curves should be drawn directly in box coordinates.
  - **Proposed `settings.json` simplification (with the sender rewrite, 9e):** keep only `t_Stamp` and `t_Carve` (plus the shovel TCPs for the air test until replaced); drop `operations`, `stamp_id`, `default_tcp` (the library classes name their TCP), the quad `t_Stamp1-4`, `tools`/`flange_to_mount` and `tcp_tolerance` (the models are now drawn in flange coordinates, so there is no model-to-robot offset to check).
  - **Settings + sender (5 Dec, ~17:00, user: "apply the settings change"):** `data/settings.json` rewritten: tcps `t_Carve` [0, 0, 135] and `t_Stamp` [0, 0, 101] (draft), both quaternion [0.707106781, 0, 0, 0.707106781] (90 deg mount turn), loads 0.1 kg / 0.05 kg, **`on_robot: false`** (the sender refuses them until they are on the robot); shovel TCPs kept for the air test (`on_robot: true`). Dropped `default_tcp`, `operations`, `stamp_id`, `tools`/`flange_to_mount`, `tcp_tolerance`, quad TCPs. **Q8 and N6 applied too:** travel 150 mm/s, Z20, max speed 250, turn 45 deg/s, `joint_first` false. Library: `get_targets()` now gives (frame, speed, kind) with kind travel / hover / work; CarvePath got hover points (8 mm above the sand) on the way in and out like the stamps (stamps unchanged: 45 cases identical; carving work targets identical to the old code in all 120 cases, every hover exactly 8 mm above the sand). **New sender `MY/send_to_robot_abb.py`** (127 lines, style of `send_to_robot_test.py`): loads the lite JSON with the library, checks before connecting (TCP on the robot, every target inside the box and above its floor), moves to/from travel targets at travel speed with `travel_zone`, hovers and presses `fine`, carving targets that stay in the sand `drag_zone`; tool swap pause, turn-speed limit, CSV log kept; `thin()` and the quad transfer logic dropped (keyframes only). **Fake robot** (rebuilt in the scratchpad, `fake_robot/`): stamps 160 ops / 800 moves, carving 3 ops / 500 moves, both together (swap prompt "Mount the slicer"), all moves = planned targets, no travel-speed move into the sand, zones fine / Z1 / Z20, first move linear; refuses with the real settings ("t_Carve is not on the robot yet") and a target outside the box. **The old `group_1/send_to_robot_abb.py` no longer runs with the new settings** (replaced at 9f). Air test keys unchanged.
  - **06 Travel + check:** draft stamp model converted to the flange convention as `tools/single/stamp_single_flange.3dm` (mount plate z 0-6, head face z 101; original untouched). **Tool** component (reads both models, all layers except `RobotWrist`, TCP points from `settings.json` with the model axes). **Travel + check** (one for stamps, one for carving): working copy of the job; tool points snapped to a 2 mm grid in TCP coordinates (deterministic, within 1 mm; stamp 340 points, slicer about 2,000; a first version with mesh Reduce gave different results from run to run); per operation tries turns 0, +step, -step ... up to Max turn until no tool point below the wall top (z 0) is closer than the wall clearance to a wall, else leaves it out (warning + `blocked` points); bounds error if a target is outside the box or below floor + min; travel height = lowest at which the whole tool stays Travel clearance above the wall top at every travel target and in between (samples); tool preview at any target. Tests in memory: user grid (edge margin 10) -> 125 kept, 35 left out (all 14-31 mm from a wall; the draft stamp's backing plate reaches 26.4 mm from the axis just above the head, so it needs about 31 mm), travel height 23.0 mm; test stamps at x 20 / 30 / 40 -> 20 and 30 left out, 40 kept; carving 3 paths clear, travel 23.1 mm. Temporary travel slider removed from Stamp/Carve planes. **On the canvas** (user's wall clearance slider at 1 mm): stamps 128 kept, 32 left out, travel 23.0 mm, 2.3 s; carving 3 clear, travel 23.0 mm, 2.3 s; same as the in-memory run with the same inputs; no errors anywhere. Group 06 placed right of 04; no overlapping objects or groups (01 BOX moved up out of 02). Pitfall: `SetSource` solves at once with "ghdoc Object" hints; with a mesh input this stalled for minutes (pause the solver while changing code).
  - **Tools changed (5 Dec, evening):** after testing, the user moved `slice_1`-`slice_3` to `tools/single/` as **stamping tools**; `slice_4`-`slice_6` stay the slicers. `settings.json`: **`t_Stamp` = [0, 0, 135]** (same blade tip and 90 deg mount turn as `t_Carve`), 0.1 kg at [0, 0, 43]; `t_Carve` note now slice_4-6, 0.1 kg at [0, 0, 42]. Tool component panels: stamp `tools/single/slice_1.3dm`, carve `tools/slicer/slice_4.3dm`. My converted draft stamp `stamp_single_flange.3dm` deleted (no longer needed). With slice_1 as the stamp: 158 kept, 16 turned, 2 left out (the blade is slimmer than the draft's backing plate). **06 sped up** (same results, same turns, same travel height): only tool points that can come below the wall top / below the tip at the job's largest lean are checked (a point at height -c up the axis and r off it sits at least -c cos(lean) - r sin(lean) above the tip); stamps 9.9 -> 2.6 s, carving 4.0 -> 2.1 s.
  - **08 JOB + EXPORT:** Job value list (Stamps / Carving / Both: stamps first, then the swap pause), **Export JSON** button writes `data/out_operations.json` (`{"job": ..., "operations": [...]}`, read by `MY/send_to_robot_abb.py`), Job info panel. Component 11 lines. Tested in memory: 158 / 3 / 161 operations, file written (to the scratchpad in the test).
  - **07 IMPRINT:** runs only while **Update imprint** is on (off by default); Imprint resolution slider (2 mm). Sand as a grid of heights at Sand Z; every tool pose in the sand (work targets plus a pose every 5 mm along drags) lowers each cell to the lowest tool point there; tool surface sampled every resolution mm, only where it can reach the sand, snapped to half the resolution. Output: the sand surface as a mesh + info (cells pressed, deepest point). Tested in memory: stamps deepest 0.9 mm (depth 0.5-1), 4.5 s; carving deepest 6.7 mm, 7.3 s (deeper than the 4 mm tip: tilted 45 deg for side presses, the wider tool body sits lower than the tip; the floor + min bound only covers the TCP, the preview shows the body).
  - Live after building: no errors anywhere; Job = Stamps (158 operations, 790 targets); imprint off; no overlapping objects or groups; saved. **Not yet done on the canvas: the imprint switched on, the job switch, the export button, the fake-robot run on the exported file** (the user asked to be told before the file is tested).
  - **One design output (5 Dec, evening; user's choices):** carving and stamps now both come from **the grid rows as design curves**: 02 GRID got a `curves` output (one interpolated curve through the kept points of each row, serpentine direction); the 3 stored carving curves are removed. **Carve planes became "Curve operations"** (84 lines): each work point takes the next character of its size's pattern: **digits = carve points (1-5), letters = stamps (P R S T L), `-` = left out**, in any size's pattern. Stamps sit on the work points (same "Work points per curve"), **blade along the curve**, turned by Rotation, depth from the Depth panel, tilt / extra depth / shift / twist / press angle / speed from the same Motion values along the curve; they are collected and **done after all carving**. Outputs `carving`, `stamps` (+ targets). Removed: Stamp planes, the grid Motion values, the Motion direction list, the stamp Pattern / Letters panels. **Job order: carving first** (Job list: Carving / Stamps / Both (carving, then stamps), set to Both). Small pattern set to `P3P4P5` (the old `345` was a placeholder). Groups renumbered: 01 BOX, 02 GRID + CURVES, 03 MOTION VALUES, 04 CURVE OPERATIONS (carves + stamps), 05 TRAVEL + CHECK, 06 IMPRINT, 07 JOB + EXPORT. Tests: with digit-only patterns the carving is identical to the old Carve planes on the same curves (20 paths, 0.0 mm); with `P3P4P5` 105 stamps, every blade along its curve, depths 0.5-1 from the Depth panel. Live: 20 curves, 2,136 curve points, carving 2,571 targets, 105 stamps; Travel + check: stamps 104 kept / 1 left out, **carving 2 kept / 18 left out** because with the user's edge margin 10 mm the rows run nearly wall to wall and the 51 mm blade lying along the curve reaches ~25 mm past each end into the wall (carving cannot turn). In memory: **edge margin 30 mm -> 18 curves, all carving clear, all 90 stamps fit** (40 mm the same). The user's slider was left at 10 for their tests. No errors anywhere; no overlaps; saved.
  - **User tests (5 Dec, ~18:20):** edge margin set to 30 by the user (no warnings: nothing left out), patterns, imprint and job switch fine. Export worked but wrote one long line: the Job component used `json.dump` without indent (the old export used compas `json_dump(pretty=True)`): now `indent=2`. Added **Stamps check / Carving check panels** (the Travel + check `info`: kept, turned, left out, travel height); warnings themselves show as orange balloons on the component. Added **Curves along** value list in 02 GRID: X: rows, short side (default) / Y: columns, long side (one curve through each column, serpentine). Tested in memory at margin 30: X 18 curves (225-239 mm), carving and 90 stamps all clear; Y 7 curves (565-593 mm: the row shift of 34 mm staggers odd rows, so columns wiggle), carving and 30 stamps all clear. Live after the change: no errors, Carving check 18 / 0 left out, Stamps check 90 / 0 left out, imprint 15,702 cells, deepest 6.7 mm, 7.8 s (the user left Update imprint on). Saved.
  - **Fewer curve points, wavy curves (5 Dec, evening):** the user re-exported (indented, 38,863 lines, job = carving, 18 CarvePaths). Asked why so many planes: Carve stations cut every curve into 4 mm pieces (JW's method), so a 290 mm row had ~70 drag points besides its 30 work points. Now `Curve.ToPolyline(0.5 mm, 5 deg, 0.5, 20 mm)`: points only where the curve bends, at most 20 mm apart (so heights and depths still follow it): curve points 1,717 -> 810, carving targets 1,768 -> 1,000; on the straight rows the polyline is exact, on a wavy test curve within 0.15 mm. **Curves along** (X rows / Y columns) was already there; the user had not found it. **Wavy curves (user chose graph-driven):** Grid inputs `wave_graph` (Graph Mapper "Wave graph", flat at 0.5 = straight; 1 = full offset left, 0 = right), `wave_amplitude` (slider, 20 mm), `wave_phase` (0-1 per curve: 0 = all parallel, 0.5 = alternate). Each curve is resampled every ~5 mm, offset sideways (measured in one fixed direction, so curves stay parallel although the path alternates), held inside the design area, re-interpolated, then reversed on every second curve for the serpentine path. Tests: flat = unchanged (3e-13 mm), directions kept; sine, 20 mm -> 40 mm swing (34.5 on the first row, held at the area edge); phase 0 neighbours both +20, phase 0.5 the next one -20; all inside the box. Groups 03 and 04 moved down 200 to make room; no overlaps; saved. Pitfall: a new Graph Mapper's graph is read-only; copy an existing one, set grip Y, call the non-public `UpdateEquation`.
  - **Fake-robot run on the user's export (5 Dec, 20:18 file):** job carving, 7 CarvePaths (curves along Y), 2,666 moves, all to the planned targets, zones fine / Z1 / Z20, first move linear, no travel-speed move into the sand, lowest target -24. Planned time about 21 min (no acceleration or stops), 20 min of it in or near the sand at the carving speed (Speed START/END sliders in 03, now 5 mm/s). Where the depths are set (answered): carving = Large / Medium / Small depth panels (04, start,end along the Motion graph); stamps = Depth and Extra depth panels (03); also Z graph / height line (04), Min above floor (hard limit), Sand Z.
  - Next: 9f (replace `sand_design.gh`, `send_to_robot_abb.py`, `src/sand_operation_abb.py` with the lite versions), then Stage 2 on the robot (store `t_Carve` / `t_Stamp`, check the 90 deg mount turn in RobotStudio, set `on_robot`).
  - [ ] 9a. Scrap the shovel (Q2): `git rm` of `design.gh`, `config.json`, `send_to_robot.py`, `src/sand_operation.py`, `tools/shovel_*`; `settings.json`: remove `t_Dragging` and the Compaction/Excavation/Dragging `default_tcp` lines. **`t_Compaction`, `t_Excavation` stay for the air test** until Stage 2. `src/261202_Edited_sand_operation_PS.py` stays (PS). Shovel code inside the sender and `sand_operation_abb.py` is not edited: the rewrite replaces both.
  - [ ] 9b. Force out (`examples/*force*.py`).
  - [ ] 9c. **Build `MY/sand_design_lite.gh`** (the user makes the empty file and makes it the active tab; Claude adds components through the bridge, copies sliders and graph mappers from `sand_design`): Box, Grid, Motion values, Stamp planes (5 motions, wall turning), Carve planes (5 modes), Travel + check (bounds: no target outside the box or below a set depth), Imprint preview, Export (simple JSON: per target frame, speed, in-sand flag; tool name per job).
  - [ ] 9d. **Compare** with `sand_design.gh` at the same slider values: same stamp count and centres, press planes within 0.1 mm / 0.1 deg for each motion, carving targets for each mode.
  - [ ] 9e. **New sender** for the simple JSON, in the style of `send_to_robot_test.py`, with the bounds check and the Q8 settings; fake robot.
  - [x] 9f. Replace `sand_design.gh` with the lite file (old one kept in `MY/` and git); retire `sand_operation_abb.py` and the unused `src/ref_python/` helpers. **Done 5 Dec by the user** (`git mv` of the old `sand_design.gh`, `send_to_robot_abb.py`, `src/sand_operation_abb.py`, `src/ref_python/` into `MY/backup_before_lite_2026-12-05/`; lite file, new sender and new library moved into place; `MY/src` removed; committed `c58edce` with the tools move, settings, export and `MY/ref_scripts/`). The `Remove-Item src/ref_python` line in Claude's instructions failed harmlessly: `git mv` had already moved the folder with its cache. Checked after: the sender and library are byte-identical to the tested copies; `sand_design.gh` opened from `group_1`: every component solved, no errors or warnings, Box folder = `group_1`, library loaded from `group_1/src/`; sender at its new place on the fake robot: 2,666 moves, refuses with the real settings. The old `sand_design.gh` in the backup folder does not run there (expects `data/` beside it): reference only.
  - [x] 9a-9e done along the way (see the progress notes above): shovel removed, force removed, lite file built and compared, new sender.

**Old N-list, where it went:** N1 done. N2, N3 -> Stage 2. N4 done (route 1, the box turned in GH). N5 (`safe_height` 135) only for the old shovel `design.gh`. N6 (`joint_first` false) still open, do before Stage 6. N7 -> Stage 3. N8-N11 -> Stage 6. N12 dropped (no lift). N13 replaced by `stamp_id`.

## B4. Open questions

| # | Question | Blocks |
|---|---|---|
| Q9 | `flange_to_mount`: the user exports the models **with the adapter and bolt angle** and sends them | Stage 2 |
| Q10 | Weight: "similar to the shovel" (about 1 kg, still a guess) | Stage 2 |
| Q11 | Add `*.rhl` (Rhino lock files) to `group_1/.gitignore`? | Housekeeping |
| Q13 | Is `t_Carve45` stored on the **real** controller? (the saved "real" module of 7 Dec 22:51 is the virtual one) | 45° runs (B0 1-2) |
| Q14 | How must tool swaps be done: robot waiting at `swap_z` with RRC running, or motors off / emergency stop (then two separate jobs)? | Stamps after carving in one run (B0 6) |
| Q15 | What stopped the 12:34 run on 7 Dec in curve 3 (log ends after 9 moves)? | – |
| Q16 | ABB PoWa cobot: model, flange, controller, RRC, mounting position | Robot move (B0 11) |
| Q17 | Are the slice_7 (36 mm wide tip) and slice_8 (small tip) shapes intended? | Using those two tools |
| Q18 | Real weights of the printed tools and the Zimmer parts (0.7 kg was taken from the data sheets) | Load data |
| Q19 | Real corner-check readings with `t_Carve` (7 Dec, reported "good") | Record only |
| Q20 | Sand scanning (`examples/202_sensor_scan.py`) to calibrate 06B? The example logs a distance sensor every 0.1 s through a controller cyclic job (`r_RRC_InitScanCycle` / `r_RRC_FlyByScan`, raw `/rob1/robot_response` topic), robot-base coordinates, console output only (its `scan_*.json` is never written). Our log (`send_to_robot_abb.py`) writes one CSV row per finished move (planned target in box coordinates, planned vs actual s). Before use: the scan routines are not on our controller (2-3 Dec backups have only `r_RRC_CyJobEnd` and the force job), the stop is sent before the moves finish, no sensor offset / calibration, raster hard-coded in robot base. Revisit after the move to the PoWa | Instructor (RAPID), sensor |

Answered in sessions 5-6: **Q9** (tools are modelled from their own mount face; the Zimmer changer adds 39 mm; mount turn 90°), **Q10** (0.7 kg Zimmer + about 0.1 kg tool = 0.8 kg, estimate), `t_Tip_test` / `Test_Tip` on the real robot are someone else's and not used.

**Q12 (answered 5 Dec):** at most two motions, **carving** and **stamping** (texturing; its motion is not decided, likely a stamp). Each has several physical tools, designed with the **same reference TCP**, so one TCP per motion (`t_Stamp`, `t_Carve`) and a pause for a person at each tool swap. `src/261202_Edited_sand_operation_PS.py` stays (PS's file).

Answered on 4 December: **Q1** (corner check had Z within 1-2 mm in `ob_MAS_Sandbox`), **Q7** (yes, several heads do the same operation: solved by `stamp_id`).
Answered on 5 December:
- **Q8:** faster travel, zones Z20-50 in the air. Claude's advice (calculated): start with `travel_zone` Z20, check the edge stamps in RobotStudio (travel is only about 25 mm above the walls and a large zone starts the descent early and sideways), then Z50. Speeds: `travel_speed` 150, `max_speed` 250, `turn_speed` 45 as a start (`turn_speed` 20 makes a 140 deg turn take 7 s). Needs the tool weights.
- **Q4, Q5:** force dropped. Stronger tools, press to a set depth, plus a bounds check in the sender; GoFa collision detection as the last stop; N10 hover test catches a wrong sand height.
- **Q6:** `t_Dragging` dropped with the shovel.
- **Q2:** shovel design scrapped.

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
| `send_to_robot_abb.py` | **The only sender** (since 9f: the 161-line rewrite). Loads `data/out_operations.json` with the library, checks before connecting (TCP `on_robot`, every target inside the box and above the floor), travel moves at `travel_speed` / `travel_zone`, hovers and presses `fine`, carving drags `drag_zone`, pause at a tool swap, turn-speed limit, CSV log. |
| `data/settings.json` | **The one reference file**: wobj, box, TCPs (`t_Carve`, `t_Stamp`, shovel TCPs for the air test; `on_robot` flag, load), run options, air test |
| `MY/send_to_robot_abb_test.py` | The air test |
| `sand_design.gh` | **The design** (since 9f: the lean rewrite). Grid rows/columns -> design curves (wave graph) -> per work point a carve (digit) or stamp (letter) -> Travel + check (wall turning for stamps, travel height, bounds) -> Imprint preview -> Job (Carving / Stamps / Both, carving first) + **Export JSON** to `data/out_operations.json`. Finds `data/` and `src/` next to itself. |
| `src/sand_operation_abb.py` | **The motion library** (since 9f, 353 lines): `SandOperation`, stamps `Press`, `Rock`, `PressShift`, `Twist`, `PlateRock`; carving `CarvePath` with stations `SidePress`, `DoublePress`, `Zigzag`, `Drag`, `CurveStamp`; `Sequence`; `get_targets()` gives (frame, speed, travel / hover / work). A new motion = a new class + one line in `OPERATIONS` (or `STATIONS`) + a character in Curve operations. |
| `tools/single/slice_1-3` | **Stamping tools** (.3dm read by the GH, .sat for RobotStudio); TCP [0, 0, 135] |
| `tools/slicer/slice_4-6` | **Carving tools**; TCP [0, 0, 135]. `End_Effector_Slicer.3dm` = JW's old slicer, not used. |
| `MY/backup_before_lite_2026-12-05/` | The pre-9f `sand_design.gh`, `send_to_robot_abb.py`, `src/sand_operation_abb.py` and `src/ref_python/` (reference only; the GH does not run from there) |
| `MY/ref_scripts/` | The user's reference scripts for the writing style (B10) |
| `data/conversations/progress_debrief.md` | **For teammates** (English + Korean): changes since Friday 4 Dec, key specifications, the GH map, how to add design inputs, style, AI rules, outstanding steps |
| `CLAUDE.md`, `AGENTS.md` | **AI harness** (Claude Code / Codex, same text, English + Korean): strict propose-only rules, style, test and answer checklists. They also apply to the owner's own Claude sessions in `group_1` |
| `tests/fake_rrc.py`, `tests/run_fake.py` | **Fake robot**: `python tests/run_fake.py [job.json] [real]` from `group_1` (`mas26_t1`); sends nothing anywhere |
| `tools/quad/`, `tools/single/assembly_single.3dm`, `stamp1.3dm` | Old quad and draft single stamp models (not used) |
| `design.gh` | Template for the letter-pattern idea (shovel era); its `src/sand_operation.py` and `config.json` were removed, so it no longer runs. |
| `JW/261204/` | JW's stamp GH, its own `src/` and `robot_job.py`. Reference only. Updated 4 Dec with carving (`CARVING_CHANGES.txt`): source for Stage 8. |
| `MY/backup_before_jw_merge_2026-12-04/` | Copy of our adapted files before the Stage 8 merge |
| `data/log/runs/` | Run logs (CSV), ignored by git through `group_1/.gitignore` |
| `data/out_operations.json` | The job to send, written by Export JSON in `sand_design.gh` (`{"job": ..., "operations": [...]}`, indented). Now: the user's carving export of 5 Dec (7 curves). |
| `docker/docker-compose.yml` | Connects the computer to the robot (now set to the real robot, `192.168.125.1`) |
| **Since sessions 5-6:** | |
| `send_to_robot_abb.py` | + `check_stored()` (robot's tool + work object vs `settings.json` via `GetFrame`, 1 mm / 1°, before `go`), `LIFT` / `COUNT` test options, job-file name in the `JOB = ...` line (edit it per job) and a `Job: ...` print, tool change: lift to `SWAP_Z` and type `go` |
| `src/sand_operation_abb.py` | `CarvePath` carries its tool data name (`tcp`, default `t_Carve`; saved in the job file; old files load as `t_Carve`) |
| `data/settings.json` | + `tool_changer` (39), `lift`, `count`, `swap_z`; per tool `models` (folder of its models) and `blade_angle` (blade direction in the model); `t_Carve45` |
| `tests/fake_rrc.py`, `tests/run_fake.py` | Fake robot now models work objects (`WOBJS`) and rejects feedback levels over 255 like the ROS bridge |
| `tools/slicer_45/` | 45° slicers slice_7-13 (.3dm + .sat): tip at model z 150, blade along the model's 45° diagonal; tool data `t_Carve45` |
| `data/out_operations_1.json`, `_2`, `_3` | Exports: 1 = Grid design (`t_Carve`); 2 = sine design (`t_Carve`); 3 = sine design (`t_Carve45`, Job = Both but no stamps). The sender sends the file named in its `JOB` line |
| `robotstudio/backup/MAS_Sand_Scoop_real.modx` | Meant as the copy of the real controller's module. **The version committed on 7 Dec (22:51) is the virtual one** (B0 1); the real one of 09:50 is in commit `22012fe` |
| `MY/robot_setup.md` | Setting up the virtual robot in RobotStudio, step by step (English + Korean) |
| `sand_design_JW.gh`, `sand_design_changes_JW.md` | JW's file and integration log (spatial gradient, 08 PREVIEW, 06B). Merged into `sand_design.gh` on 7 Dec; reference only |
| `robotstudio/backup/C161_R161_RW7-19_BACKUP` | Real robot, 1 December. Has RRC. |
| `robotstudio/backup/MAS_Sand_Scoop.modx` | Newest tool and box numbers (3 Dec) |
| `robotstudio/Robotic_Sandscapes_01.rspag` | RobotStudio pack |

**Not used anymore:** `data/robot_config.json` and `data/settings_test.json` (merged into `settings.json`, deleted). `JW/261204/robot_job.py` is an offline checker for the JW JSON; it sends nothing and is not needed.

## B8. Rules for Claude

The binding rules are in `group_1/CLAUDE.md` (Codex: `AGENTS.md`); where this list differs, they apply. Before session 4 (5 Dec) Claude also wrote `data/settings.json`, `src/sand_operation_abb.py` and this guide on request; since then it does not.
- **Propose, never edit existing files.** Show tested changes as whole blocks or by their exact text (with the punctuation next to them), say exactly where they go; the user edits, saves and commits. New files only when asked (the day log in `data/log/`, the session records).
- **Never change anything in `JW/`. Never contact the real robot.** Test on the fake robot (`tests/run_fake.py`) or in memory, and say where each result comes from.
- Prepare bigger changes as tested whole files in the scratchpad; after the user's edit, check it by a diff against the tested copy.
- Test the **whole chain** a change can reach: GH changes through to the export and the fake robot; library changes (`src/sand_operation_abb.py`, also loaded by the GH) on an existing export.
- Grasshopper: read through the LAMCP bridge; **never load a .gh file through the bridge** (ask the user to open it); read a script component's text on the UI thread. New inputs reset **all** type hints of a component to "ghdoc Object": tell the user to set No Type Hint again. Do not give a function the same name as a GH component input.
- When a value list, toggle or `settings.json` value is changed for a test, set it back afterwards and say so.
- When a file is meant to come from the real controller, compare it with the last known real copy (Git) before trusting it.
- Use plain, short language. The user likes staged plans for approval, multiple-choice questions with room for their own answer, and a check after every edit.
- **Start a new session** as described in B0.

## B10. Writing style (Stage 9), from `MY/ref_scripts/`

Read from `sample_gh_1.gh` (10 Python components, through the bridge, unchanged) and `send_to_robot_test.py` on 5 December.

- **GH components:** plain script from top to bottom, no classes; a function only when it is used more than once. Inputs used by name. `th.tree_to_list` at the top, `th.list_to_tree` at the bottom. Imports `rg`, `m`, `th`. Size 4-178 lines, mostly 35-90.
- **Annotation (decided):** numbered or lettered sections (`# 1. ...`, `# A) ...`) and one short comment per step saying what it is for. No INPUTS/OUTPUTS header block.
- **Empty inputs:** default values, with a printed warning where it matters.
- **Checks:** only where a wrong value would really cause harm. Robot safety checks in the sender stay.
- **Shared code:** loaded from `src/` next to the GH file, then `reload()`. `src/` keeps its classes (the JSON and the sender depend on them) but is trimmed.
- **Sender:** settings at the top with units, small load functions, one `main()`, a comment per step.

## B9. How `send_to_robot_abb.py` works (Stages 3-5)

- **Choosing a TCP:** `get_name()`. A `MultiToolStamp` has `tool_id` 1-4; the script finds the entry in `tcps` with that `stamp_id`. Carving operations also carry `tool_id` = 1 but are recognised first (`is_carving`) and use `default_tcp` -> `t_Carve`. Other operations use `default_tcp`. One JSON holds one job (stamps **or** carving), so the only tool question is at the start.
- **Carving moves** (`carving_moves`): all planned targets are sent. Where a move crosses 8 mm above the sand (`HOVER`), a stop is added on that same straight move to change speed: travel speed above, the planned carving speed (`frame_speeds`) below. In the sand: `Z1` for drags (`continuous`), `fine` otherwise and where the tool leaves the sand.
- **Model TCP check** uses the `flange_to_mount` of the TCP's tool (`tools` in `settings.json`). A different `tool` than the one mounted pauses for a swap; a different TCP on the same tool switches without pausing.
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
| Stamp backend | `src/sand_operation_abb.py` (master) + helpers in `src/ref_python/`. **From Stage 9:** a lean motion library (one class per motion), classes picked per point by letters in a Pattern panel (as in `design.gh`) |
| Box frame | **GH space = `ob_MAS_Sandbox`.** The GH box was turned to the robot's orientation (route 1). No transform anywhere. |
| Box size | Only in `settings.json` (`box`). GH and helpers read it. |
| Design and box | The grid fits the box (`fit_to_box`, keeps the gaps, centred). Attractors are u/v fractions of the box. |
| Stamp heads | `tool_id` -> `stamp_id` in `settings.json` |
| TCP change | **No lift.** The stamp path changes heads high above the box (about z = 280). |
| Moves sent to the robot | Only the frames the robot needs (Stage 4, option B). Option A (leaner GH output) comes with the JW keyframes in Stage 8. |
| Speeds | Travel 50 mm/s and `Z5` in the air; stamp speed and `fine` at the sand; `one_move` false |
| Run log | One CSV per run in `data/log/runs/`, not committed |
| JW carving update | Taken in full (Stage 8), starting from JW's files, re-applying our edits; slimming down after (Stage 9) |
| Carving tool | Separate physical tool (`slicer`, TCP `t_Carve`, own `flange_to_mount`) |
| Stamp Movements controls | JW's fixed defaults (12 inputs removed); Single/Quad still from the Tool mode selector |
| Travel height | JW's automatic lowest safe height (whole tool >= Travel clearance, 23 mm, above the walls) |
| Stamp export | Keyframes (about 6 targets per stamp); dense frames only for the GH wall checks |
| Carving curves | Drawn in a design box, mapped onto the real box (CarveMapping + Rectangle Mapping) |
| Carving moves | Drags `Z1` in the sand, everything else `fine`; speed changes 8 mm above the sand |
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
| **Sessions 5-6 (6-7 December):** | |
| Tool changer | Zimmer LWR50F + LWR50L, 39 mm, stored once in `settings.json` (`tool_changer`). Tool models start at the tool's own mount face; the GH lifts them by 39 mm. TCP = model tip + 39 (slicers and stamps 174) |
| Mount turn | Tools sit on the changer turned 90°: the turn lives only in the tool data quaternion; the RobotStudio model is placed at 0, 0, 39 with rotation 0, 0, 90. Model turn and quaternion always change together; rotating only the `.sat` changes nothing on the robot |
| Tool load | 0.7 kg Zimmer (user, from the data sheets) + about 0.1 kg tool = 0.8 kg; centre of mass from the Zimmer centre assumed halfway up its 39 mm. Estimate until weighed |
| Stored tool data check | Before `go`, the sender compares the robot's `t_*` + `ob_MAS_Sandbox` with `settings.json` through `GetFrame` (flange with `tool0`/`wobj0`, tip with the named tool/wobj): over 1 mm or 1° it stops. Never use `Debug(..., feedback_level=10001)` (rejected by the ROS bridge) |
| Partial runs | `lift` (mm added to every target's z) and `count` (first N operations) in `settings.json`; 0 = the real job |
| Job file | Chosen by editing the `JOB = ...` line in the sender (team choice; no command-line argument); the GH `file_name` panel names each export |
| Tool change | The sender lifts straight up to `swap_z` (150 mm above the wall top), asks `Tool change: mount the …, step away, then type go`; anything else stops before the next tool is used |
| Carving order | Job = Both exports all carving first, then all stamps (Job + export). One carving tool per job |
| Frames between curves | **Same blade direction on every curve** (Carve stations toggle `same_direction`, on): a curve that starts against the previous one's end gets its frames turned 180° about the sand normal (all tools are 180°-symmetric). Option A: Side +1 = the same world side on every curve |
| Curve following | Carve stations sliders `Follow tolerance [mm]`, `Follow angle [deg]`, `Max point spacing [mm]` (now 2 / 5 / 20). Bend points, not work points, set most of the frame count |
| Design input | The red **DESIGN INPUT** group: `Design curves` (the plug), `Sand Z`, `Work points per curve`, rules panel. Any design = an ordered list of curves in box coordinates; index = robot order and size class; curve z is ignored |
| Test design | `02b SINE CURVES`: curves along Y with their own amplitude, waves and phase (start,end panels + optional `Sine variation graph` fed by `Graph 0-1`) |
| Sizes | `c % Large every == 0` -> large, else `c % Medium every == 0` -> medium, else small. Large every = 1 makes every curve large |
| Design limits used | Sand Z -35 (measured); Press angle 20° (45° pushed zigzags into the walls at 30-40 mm deep); Edge margin 40 for the sine curves; floor + min -63 holds the blade depth |
| JW features | Merged into our `sand_design.gh` (not the other way round): `Gradient position` (03, feeds `Motion values (carve).u`), 08 PREVIEW, 06B estimated surface (uncalibrated, preview only). Our newer Carve stations / Job + export scripts kept |
| Tool models in previews | Imprint and 06B pick the tool model by operation type (`CarvePath` = carving), never by a tool-data name |
| 45° slicers | Own tool data `t_Carve45` ([0, 0, 189], 135°), not a rotation of the GH planes (side presses and drags are built around the curve direction). `settings.json` per tool: `models` (folder) and `blade_angle`; the Tool component picks the tool data by the Carve model's folder and **stops if the model does not fit it** (tip within 1 mm of the TCP, centred within 1 mm, tip at least 1.5x longer along the TCP x than across) |
| RobotStudio collision set | A = slicer part + Zimmer changer + robot; B = Sandbox; near miss 1 mm; jog test, then restart RRC |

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
| **Two GH files open share Python modules** | With the JW GH open, `stamp_gradient` etc. were loaded from `JW/261204/src` | Components check paths and reload, but work with one file active at a time; Grasshopper only solves the active tab |
| **Comparing orientations with `acos`** | 0.0000017 deg of rounding broke an exact match in 39 stamps | Compare with a tolerance (`STRAIGHT`), never with ~0 |
| **Pasted JW component runs at once** | Errors until its script is replaced | Expected; replace the script, then rewire |
| **Carving curves from another box** | JW's curves were drawn for 600 x 400: "Carving path rejected: right X wall" | Map them with CarveMapping |
| **Shell variable missing** | `cp $M/...` with an empty `$M` copied nothing; one file landed as `~` | Check copies (`cmp`) after running them |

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

### Sessions 5-6 (6-7 December)

**Design and GH**
| Pitfall | What happened | How to avoid it |
|---|---|---|
| **Loops in the design curves** | Y columns + Row shift 34 + wave 20: the wave offset (20 mm) was larger than the bend radius at the zig-zag tips, so curves crossed themselves (14 crossings). The blade would spin up to 180° on 0.4 mm moves in the sand and joint 6 would wind about 1,020° (it has 540°) | Row shift END 0 with columns, or wave 0; check exports for self-crossings and big turns on tiny moves in the sand |
| **180° turns between serpentine curves** | Every second curve runs the other way, so the wrist turned 176-179° between curves; near 180° the robot may turn either way and wind joint 6 | Keep `same_direction` on in Carve stations |
| **Frame count barely follows Work points** | 20 or 30 work points gave 1,145 / 1,207 targets: ~950 were bend points from a slightly wiggly curve | Straight curves, or a coarser `Follow tolerance` |
| **"Every N" counts curve numbers** | Large every = 1 and Medium every = 1 made every curve large; medium was never reached | Choose N for the rhythm wanted (e.g. 3 and 2 -> L S M L M) |
| **Curve ends near the walls** | Sine curves run to the edge of the design area; the 51-60 mm blade reaches ~25-30 mm past each end; at depth with tilted zigzags, Travel + check left curves out | Edge margin 40 (sine, sand -35); read the Carving check panel before exporting |
| **Sand Z sets every depth** | Measured -31 at first, later -35: the 7 Dec cuts were ~4 mm shallower than designed; with large depths the blade is held at floor + min | Measure the flattened sand before exporting; watch the "held at floor + min" warning |
| **Job = Both can contain no stamps** | Export 3 had 0 stamps: no point had a letter | Check the Job info / export before going to the robot |
| **GH does not notice file changes** | After editing `settings.json`, components keep old values until a recompute | F5 |
| **A trailing comma breaks `settings.json`** | `".",},` stopped the Tool component (JSON error) and everything after it | Validate: `python -c "import json; json.load(open('data/settings.json'))"` |
| **Tool names written into scripts** | Imprint (`tools[op.TCP]`) failed with `t_Carve45`; 06B (`if op.TCP != 't_Carve'`) silently skipped all 45° curves | Choose by operation type; grep scripts for `t_Carve` / `t_Stamp` when adding tool data |
| **Copied objects keep references** | JW's `Gradient guide curve` still pointed at a curve in JW's Rhino file | Right-click -> Clear values after pasting |
| **Two GH files open** | They share Python modules; only the active tab solves | Copy, then close the other tab without saving |

**Tools and tool data**
| Pitfall | What happened | How to avoid it |
|---|---|---|
| **Tool changer not in the models** | Models end at z 135 / 150 from their own mount face; the changer adds 39 mm. Without it the GH placed the tool 39 mm too high (wall check on the unsafe side) | `tool_changer` in `settings.json`; the Tool component lifts the models |
| **45° tools are 15 mm longer** | Tip at model z 150 -> 189 from the flange. Run with `t_Carve` (174) they would cut 15 mm deeper. A folder number can carry the angle, not the height | Own tool data; the Tool component's model check stops on a mismatch |
| **Part placement sets the TCP in RobotStudio** | `Slice_45` was placed at 41 mm instead of 39, so its TCP came out at 191 | Place every tool part at 0, 0, 39 on the changer; compare the pack's tool data with `settings.json` |
| **RobotStudio tool data placeholders** | A new tool data had 1 kg at [0, 0, 1] | Enter the real load |
| **A "real" module that is not real** | The module saved on 7 Dec 22:51 was the virtual one (shovel 165.104 / -11.327, no `t_MAS_Shovel`, `Test_Tip`, `t_Tip_test`) | Check the controller name / address before Save Module As; compare with the last real copy in git |
| **RobotStudio "Copy position" units** | Gives metres (0.867 = 867 mm) | – |
| **ACIS geometry can carry its own transform** | The `Sandbox` .sab has an internal 90° turn; reading only its vertices made the box look turned | Apply the body transform (it matches `ob_MAS_Sandbox` exactly) |

**Robot, RRC and Docker**
| Pitfall | What happened | How to avoid it |
|---|---|---|
| **Feedback level over 255** | The old sender asked for tool data with `feedback_level=10001`; the ROS bridge rejects it (field is uint8): "no reply", and afterwards the Docker link passed nothing until Docker was restarted (RobotStudio restarts did not help) | Never send it (now `check_stored`); after such a message: `docker compose ... down` then `up -d`. The fake robot now rejects such messages too |
| **Docker Desktop not running** | `failed to connect to the docker API at npipe:////./pipe/dockerDesktopLinuxEngine` | Start Docker Desktop, wait for "Engine running" |
| **Jogging stops RRC** | After jogging for the collision-set test, nothing answered | Restart RRC (Auto, motors on, PP to Main, Play) |
| **Manual mode** | `RRC-Connected` can show while `T_ROB1` only runs with the enable button held | Auto mode; `T_ROB1` must show Running |
| **Driver log** | "Network is unreachable" while RRC restarts; "Socket connected" lines appear late, in batches | Wait; check the time stamps |
| **Ctrl+C** | Stops the sender's waiting and logging, not the robot: the robot finishes the curve it already has (the 12:34 log ended mid-curve) | Emergency stop for a real stop |
| **`count` = the first N operations** | Running `count` 0 after `count` 4 re-cuts curves 1-4 | Flatten the sand, or plan which curves to run |
| **Side presses are slow** | Each on-the-spot 20° tilt took ~4 s (planned ~0.5 s), in RobotStudio and on the real robot | Expect 1.3-1.5x the planned time on jobs with side presses |
| **Shortest wrist turn** | RRC moves with `MoveL` and `ConfL\Off`: every move takes the shortest turn; joint 6 has ±270° | Keep turns between curves small (`same_direction`) |
| **RRC finds tool data by name** | `SetTool` with a name that is not on the controller stops RRC (no reply) | `on_robot: true` only after the tool data is on the real robot (the sender refuses otherwise) |

### PoWa (8-14 December)
- **Virtual controller only:** `b_RRC_AutoIPAddress` TRUE and `ISH_b_FunctionalityIsUsed := FALSE`. The RobotStudio package `robotstudio/Robotic_Sandscapes_01.rspag` holds both: never restore it or a virtual backup onto the real PoWa (A3).
- **RRC stays at `RRC Main`:** almost always the laptop, Docker or network side; check order in `Handover.md` 6.1.
- **Scanner zone:** while someone is inside, the collaborative speed control holds `T_ROB1` in its START routine or slows the robot.
- **Light ring:** colours are 0xBBGGRR, not RGB; RRC sends them as a RAPID `num`, so a value above 8388608 stops RAPID ("illegal value in argument value"); the robot repaints the ring at every move unless **ASI Setting → Light → Enabled** is off (switch it on again afterwards).
- **Flange:** 6 holes; the old 4-hole GoFa tools hold on 2 bolts only, and `t_Carve45` cannot share the 90° turn of the straight tools (pendant check before any carving).
- **Head models:** the heads are bolted turned 30° anticlockwise (seen facing the flange) and the models show that; `out_stamps_1/2.json` were exported before and must never run.
- **Box frame:** taught again on 11 Dec, about 3.4 mm lower, so the same sand reads about 3.4 mm higher in box z: measure the sand level after any frame change.
- **`settings.json`:** deleting a key once left a trailing comma (10 Dec): invalid JSON stops the sender, the GH Box component and the fake robot. Parse the file after every edit.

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
- Session 5: the collision-set instructions asked to jog the robot without saying that RRC must be started again afterwards.
- Session 5: the sender's tool-data printout (`feedback_level=10001`, written in session 4) was never tested against the ROS bridge; the fake robot did not check message sizes.
- Session 6: the in-memory test of the 45° change stopped at Travel + check, so the tool-name lookups in Imprint and 06B were missed until the user hit the error.
- Session 6: unclear wording: "carve_name should read t_Carve while the model is slice_4" was meant as a first check, before switching to slice_9.
- Session 6: misread a `git diff` (said `lift`/`count` were missing from `settings.json`; they were in the working file) and corrected it after checking the file.
- Session 6: the first reading of the RobotStudio box geometry ignored its internal ACIS turn; corrected before it was reported as a problem.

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
| 4 Dec, afternoon | Stamp design exported. Stages 3-5 in `send_to_robot_abb.py`, tested on a fake robot: 935 moves, about 0.9 h. `group_1/.gitignore` for `data/log/runs/`. |
| 4 Dec, evening | JW carving update (`b76f9d7`) read. Decisions for Stage 8 made. Backup copy in `MY/backup_before_jw_merge_2026-12-04/`. |
| 4 Dec, night | Stage 8 done: backend merged (8c), GH merged with CarveMapping (8d), sender handles carving (8e). Stamps 1,121 keyframe targets, carving mode 1 452 targets, all inside the box; fake robot runs all modes. Commits `a82e568` (backup), `782230c` (Stage 8). |
| 5 Dec | Guide updated for handover (B0). Session 3 closed. Waiting on: reference scripts (Stage 9) and tool measurements (Stage 2). |
| **5 Dec** | Session 4. `ca221cb` committed Stage 8e. Reference scripts read (B10). Decisions: shovel scrapped, force dropped, single-head stamps + slicer instead of the quad tool, Q8 speeds. Stage 9 planned. Canvases compared (`sample_gh_1` about 650 lines of Python vs `sand_design` about 7,700 with helpers): decided to **rewrite as `MY/sand_design_lite.gh`**, keeping all features, English labels. `ca221cb` reviewed: its sender/settings changes are exactly Stage 8e. |
| 5 Dec, afternoon-evening | Stage 9 built and tested component by component (B3 progress notes): lite GH, motion library, curves as the one design output, slicer tools, simplified settings, new sender, Travel + check, Imprint, Job + export, wave graph; user tests passed. |
| 5 Dec, night | **9f** by the user, committed `c58edce`; checked by Claude. Outstanding steps listed in B0. Teammate debrief `progress_debrief.md`, AI harness `CLAUDE.md` / `AGENTS.md` (strict propose-only, English + Korean), fake robot in `tests/`. Session 4 closed. |

| **6 Dec, evening** | Session 5. Export check: loops and joint 6 wind-up (Y columns, Row shift 34, wave 20) -> design fixed with Row shift 0. Joint 6 ±270° read from `MOC.cfg`; RRC moves with `ConfL\Off`. Proposals tested and applied by the user: test-run options `lift`/`count`; tool changer 39 mm -> TCP 174 (`tool_changer`, Tool component); quaternion confirmed in RobotStudio (TCP x along the blade, part at 0, 0, 39, rotation 0, 0, 90); load 0.8 kg; same blade direction between curves; red DESIGN INPUT group; follow-tolerance sliders; job file name panel. RobotStudio air test with `t_Carve` passed. Sender bug found: `feedback_level=10001` rejected by the ROS bridge. `MY/robot_setup.md` written (later English + Korean). |
| **7 Dec, morning** | Docker restart cleared the stuck link (the old sender's rejected message was the cause). `check_stored` and the fake-robot update applied. RobotStudio full job with collision set: 1,145 moves, 18.0 min vs 13.5 planned (side-press tilts ~4 s each). `t_Carve` and `t_Stamp` stored on the real robot (module saved 09:50, matched `settings.json`). |
| **7 Dec, midday** | **Real robot:** air test with `t_Carve` (`done, 0.04 mm`, tilt -30), corner check good, sand measured (-31; later corrected to -35). Runs: 12:34 (in the sand, logging stopped in curve 3), 12:41 (curve 1, `lift` 150), 12:44 (curves 1-4 in the sand, 159 moves, 6.8 min vs 4.6). |
| **7 Dec, afternoon** | Sine curves test design (02b) and Graph Mapper wiring explained; all-large curves need Edge margin 40 at Sand Z -35. JW's `sand_design_JW.gh` read through the bridge (not opened by script): spatial gradient, 08 PREVIEW and 06B copied into our file by the user; verified identical behaviour with Spatial = False; stale guide-curve reference cleared. |
| **7 Dec, evening** | Tool change (lift to `swap_z` 150, type `go`) added to the sender. 45° slicers measured (tip 150, blade 45°): `t_Carve45` [0, 0, 189], 135°; tool data picked by model folder with a model-vs-tool-data check; `CarvePath` carries its tool name; Imprint and 06B fixed to choose by operation type. RobotStudio pack fixed (`Slice_45` at 39 mm, load 0.8 kg). Export 3 (`t_Carve45`, no stamps). The saved "real" module turned out to be the virtual one. Outstanding steps and the possible move to an ABB PoWa cobot logged in B0. Session 6 closed. |
| **8 Dec** | Session 7. `MAS_Sand_Scoop` re-saved from the real controller: `t_Carve45` stored and matching `settings.json` (`on_robot: true`). Real robot: air test ±30 with `t_Carve` (0.02 / 0.04 mm, 45° slicer mounted) and `t_Carve45` (tilt along the blade, tip moved slightly); corner check with `t_Carve45`: about 6 mm offset in -Y at all four corners, box size right, Z within ~2 mm (recalibrate after the move to the PoWa). Export 3: 5 carving curves + 200 Rock stamps (one tool change), centre-out; fake robot passed. New **Curve order** component; JW's Gradient position, Preview geometry, Surface estimate (now with stamp dents, no fallback) and Motion values (carve) restyled with identical outputs (in memory + live checks).|
| **8-14 Dec** | PoWa period: see the day log `data/log/project_log.md`, `data/conversations/conversation_02.md` to `conversation_05.md` and, for the current state, `data/conversations/Handover.md`. |

## C4. Sources
- Session 1 log: `data/conversations/conversation_01.md` (old file places)
- ABB manual 3HAC083267, "Force control Standard for GoFa" (from session 1)
- Robot backups in `robotstudio/backup/`
- JW stamp project: `JW/261204/` (README, `robot_job.py`, original GH)
- UR reference for plane transforms: `MY_FILES/03_WEEK_03/101_roboting_trials.gh` (outside the repo; not changed)
- Sessions 5-6: RRC RAPID read from the robot backup and the RobotStudio pack (`RRC_Base_Instructions_Rob.sysx`: `SetTool` feedback, `MoveToFrame` with `ConfL\Off`, `GetRobtarget` with the active tool and work object; `RRC_Config_Ctrl.sysx`; `MOC.cfg` joint limits); `compas_rrc` 2.0.0 source in `mas26_t1`; Docker logs (`abb-driver`, `ros-bridge`)
- JW integration log: `sand_design_changes_JW.md`; RobotStudio setup: `MY/models/python/robot_setup.md` (GoFa)
- Zimmer LWR50F-00-01-A and LWR50L-26-00001-A product pages (weights taken by the user; not opened by Claude)
