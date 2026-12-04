# ABB robot: setup guide and project progress

Last updated: 4 December 2026, morning
Branch: `sand-group01`. Last commit at that time: `8409d06`
Covers: session 1 (2 December) and session 2 (3 December).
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
- Asks for `go` **twice**, once per tool. This is intended. Anything else cancels.
- Refuses to move if the tool is more than about 25 degrees off straight down.
- Compare the printed `flange, robot base` with the pendant (`tool0`, `wobj0`) **before** typing `go`.
- Settings: `data/settings_test.json`. Tool numbers: `data/robot_config.json`.
- It uses `tool0`, so **the robot does not know the tool's weight**. It may stop with a collision warning.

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
2. Choose `wobj0` and a tool. A pointed calibration tip is best, with its own tool data.
3. With the shovel, the tip is the **middle** of a 50 mm wide edge. Hover 1-2 mm above the corner. Do not enter the box.
4. Use the **top inside** corners. Move between corners 100 mm or more above the box.
5. Write down X, Y, Z and the gap.

Expected numbers for our box, in `wobj0` (calculated for 400 x 600 mm inside):

| Corner (seen from the robot) | X | Y | Z, new tilt | Z, old tilt |
|---|---|---|---|---|
| Near right (origin) | 563.2 | -376.1 | 696.6 | 696.6 |
| Near left | 567.9 | 223.9 | 697.2 | 690.2 |
| Far right | 963.2 | -379.2 | 700.9 | 697.0 |
| Far left | 967.9 | 220.7 | 701.5 | 690.6 |

## A10. Putting tools on the robot

**RRC sends only names, never numbers.** Tool data must be stored on the robot.

1. Ask your instructor. Make a **backup of the real robot**.
2. Stop, Manual.
3. RobotStudio: **Controller -> Add Controller -> One Click Connect**. Check that it is the **real** one.
4. **Request Write Access**, accept it on the pendant.
5. Open `MAS_Sand_Scoop` in `T_ROB1`, edit it, click **Apply**.
6. "You will lose the program pointer" is **normal**. Accept it.
7. **Release Write Access**. Then PP to Main for all four tasks and start RRC.

| Type | Who can use it |
|---|---|
| `TASK PERS` | All modules in the same task. **Use this.** |
| `PERS` | Also other tasks that declare the same name |
| `LOCAL PERS` | Only the same module. RRC most likely cannot find it. |

The comment lines in the module do not affect the robot. Keep them, they help people.

## A11. RobotStudio: keeping the model right

**One rule: the RAPID code is the master. The 3D model follows it.**

| Button | Copies from | Copies to |
|---|---|---|
| Synchronize to **RAPID** | 3D station | Controller |
| Synchronize to **Station** | Controller | 3D station |

- Changed the code: synchronize to **Station**.
- Changed something in 3D: synchronize to **RAPID**, tick **only** that item, and check that the module is `MAS_Sand_Scoop` and the type is `TASK PERS`.
- TCPs follow the flange by themselves. Do not attach them to anything.
- The shovel part must be attached to the robot. The sand box and its frame must not be.
- Detach `ob_MAS_Sandbox` from the box part. Otherwise moving the box changes the numbers.
- Make a backup before each synchronize.

**Place our shovel** (`tools/shovel_2.3.stp`) as a plain part, without Create Tool:
1. World position **0, 0, 39.003**, rotation **0, 0, 90**. The 39 mm is the adapter.
2. Set its local origin to World 0, 0, 0, with no rotation.
3. Check: the teeth tip is near X -29, Y 29, Z 165.
4. Drag it onto the robot and choose **Yes**.

**Set the sand box frame with three points:** snap to the box's **inside corners** (snap mode End), not to frame axes. X1 = origin corner, X2 = a point along x, Y1 = a point along y. Z must point up.

**Is tool data linked to geometry?** Only if it was made with Create Tool. Otherwise it is only numbers. Right-click the tool: if **Detach** is available, it is attached.

---

# PART B: Where the project stands

## B1. Status

| Part | Status | Where |
|---|---|---|
| Connection: computer, Docker, RRC | **Works** | Real robot and RobotStudio |
| Air test | **Passed** for both tools. One full real run is in the log (8 moves, back within 0.02 mm). The user says the other runs also work and behave as expected, and the tip stays still. | Real robot and RobotStudio |
| Corner check | **Passed, within 1-2 mm**, says the user. The numbers were not recorded. | Real robot |
| `send_to_robot_abb.py` | All 96 moves sent | **Fake robot only** |
| The design | **Does not fit the current origin. Do not send it.** | - |
| Force readings | **All exactly 0.0** (561 readings), also when pulling on the tool | Real robot |
| Dragging | Works in code. No `t_Dragging` values. | Fake robot |
| Changing TCP on one tool | **Works** without pausing, but **does not lift first**, and each operation type can have only **one** TCP. Plan in B9. | Fake robot |

## B2. Current numbers

**Tools** (from the 1 December backup; directions changed on 3 December):

| | Position (mm) | Direction (w, x, y, z) |
|---|---|---|
| `t_Compaction` (flat base of the shovel) | -11.326, 11.226, 165.106 | 0.382683432, 0, 0, 0.923879533 |
| `t_Excavation` (teeth) | -29.201, 29.014, 165.106 | 0.382683432, 0, 0, 0.923879533 |

- Both are on the **same shovel**. No swap is needed.
- The teeth point to -x, +y of the flange (confirmed by the user). **Tool x points along the teeth.** Z points out of the tool.
- Weight 1 kg and balance point `[0,0,50]` are **guesses**.

**Sand box** `ob_MAS_Sandbox`:
- Origin: **near right** top inside corner, seen from the robot. The user's decision.
- x: away from the robot, short side, about 400 mm. y: to the left, long side, about 600 mm. z: up.
- Position 563.2, -376.11, 696.61.
- Direction, new tilt: 0.999977787, 0.00048732, -0.005371099, -0.003916418
- Direction, old tilt: 0.999977782, -0.005368813, -0.000487723, -0.003920928

| Where | State at the last check |
|---|---|
| `robotstudio/backup/MAS_Sand_Scoop.modx` (15:36) | New tools, box with new tilt. **Probably what is on the real robot, not confirmed.** `Test_Tip` and `t_Tip_test` are not in this file. The user added them and has put them back on the robot. |
| RobotStudio controller | Same values, within 0.003 mm |
| `robotstudio/Robotic_Sandscapes_01.rspag` | Saved again at **17:06 and committed, not checked since.** The 15:52 version was **checked: good**: All 51 RAPID files, RRC complete, tools and box as above, shovel attached to the robot, no `CalibData` in the controller. It is the RobotStudio controller, so it does not prove what is on the real robot. |
| `data/robot_config.json` | Same values, but its notes still say "placeholder", and its weights differ (0.5 and 1) |
| `docker-compose.yml` | Set to the **real robot**, and committed that way |
| Docker | **Running and pointing at the real robot** (4 December, 08:51). Shut it down when not in use (A8). |
| `data/settings.json` | `shovel` for both tools. `joint_first` is still `true`. |
| `data/settings_test.json` | lift 20, tilt 10, speed 10 |

## B3. Next tasks, in order

- [x] **N1. Corner check.** Within 1-2 mm, says the user. **Still to confirm:** that it was compared with the new tilt (Q1).
- [ ] **N2. Confirm `MAS_Sand_Scoop` on the real robot** matches B2.
- [ ] **N3. Weigh the shovel** and find its balance point. Put them in the tool data.
- [ ] **N4. Turn the design in Grasshopper:** new x = 400 - old y, new y = old x. Turn the plane directions too. The old design reaches x 555 on a 400 mm side: about **150 mm past the wall**.
- [ ] **N5. Raise `safe_height` to 135** (slider named `safe_height`; the PS file has two). Now it is 50, and some moves stop only 15 mm above the box top. Part of the rim model is about 11 mm high.
- [ ] **N6. Set `"joint_first": false`** in `data/settings.json`, so the first move is a straight line.
- [ ] **N12. Lift before changing TCP** (B9, part 1). Do it before N8.
- [ ] **N13. Several heads for one operation** (B9, part 2). Only if Q7 says yes.
- [ ] **N7. Save a new `out_operations.json`** and let Claude check it.
- [ ] **N8. Run the whole design in RobotStudio.**
- [ ] **N9. Real robot:** main script, compare the values, type `no`.
- [ ] **N10. Real robot:** one press and one dig, 150 mm above the sand.
- [ ] **N11. Real robot:** one press, then one dig, in the sand. Then 3-4 operations. Then all.

`safe_height` gives this lowest stop above the box top: 50 -> 15 mm, 100 -> 65 mm, 135 -> 100 mm.

## B4. Open questions

| # | Question | Blocks |
|---|---|---|
| Q1 | Was the 1-2 mm corner check compared with the **new** tilt? | N1, N2 |
| Q2 | Should the digs go left or toward the far edge? The teeth follow each plane's x axis. | N4 |
| Q4 | One force limit for all presses (in `data/settings.json`), or one per press? | Force |
| Q5 | Are small pauses while pressing okay? | Force |
| Q6 | What are the values for `t_Dragging`? | Dragging |
| Q7 | Will two heads ever do the **same** operation type, such as a big and a small presser? | N13 |

## B5. Tasks from session 1

| Task | State |
|---|---|
| T1 run the force test | Done, but all readings are zero |
| T2-T5 force | **Paused**, waiting for the instructor |
| T6 tool values | Done for pressing and digging. Dragging is missing. |
| T7 tool directions | Fixed (calculated), air test passed |
| T8 sand box | Done, within 1-2 mm. Only Q1 remains. |
| T9 weight | Open (N3) |
| T10 swap position, T11 sort by tool | Not needed until dragging: one shovel does both |
| T12 RobotStudio | Air test done. Design open (N8). |
| T13, T14 real runs | Open (N10, N11) |
| T15 rename `CurveDrag` in the shared `07_RoboticSandscapes/src/sand_operation.py` | Open. Ask before changing the shared file. |
| T16 check that Grasshopper saves `Dragging`, T17 origin and swap planes, T18 error text | Open |

## B6. Force: what we know

- ABB Force Control (3415-1) is installed, with a limit of 50 N as set now. `RRC_Force_Ctrl` (by CheWei, 1 December 2026) sends the readings.
- **Two likely causes of the zeros, neither confirmed:** `FCCalib` is never called, or the force is read in `T_CTRL` instead of `T_ROB1`.
- **Ask the instructor or CheWei:** "`r_RRC_GetForce` returns exactly 0.0 for all six values, even when we pull on the tool. It runs in `T_CTRL`. Has it worked on this robot? Do we need `FCCalib`, or to read it from `T_ROB1`?"
- The test script takes a new zero each run. Nothing is saved.
- Plan when it works (**option A, confirmed**): move 1 mm, read, repeat. Stop at the force limit or the depth. Only for pressing.
- Option B (the robot presses by itself) uses the same force system, so it probably has the same problem.
- Jogging by hand while reading force probably does not work: Manual mode stops RRC.
- Until then: press to a set depth, with no force limit.

## B7. Files

| File | What it is for |
|---|---|
| `send_to_robot_abb.py` | Sends the design. Uses tools stored on the robot, by name. |
| `data/settings.json` | Names, speeds and switches for the main script |
| `MY/send_to_robot_abb_test.py` | The air test |
| `data/settings_test.json` | Air test settings |
| `data/robot_config.json` | Tool and box numbers for running without stored data. Only the air test uses it now. |
| `config.json` | Used by Grasshopper, `send_to_robot.py` and `MY/abb_send_trial`. **Keep it in `group_1`:** the Grasshopper files look for it there. Its shovel length (126.1) leaves out the 39 mm adapter. |
| `src/sand_operation.py` | Turns operations into planes |
| `data/out_operations.json` | The design (still the one from 2 December) |
| `examples/rrc_measure_force.py` | Prints the force, does not move the robot |
| `docker/docker-compose.yml` | Connects the computer to the robot |
| `robotstudio/backup/C161_R161_RW7-19_BACKUP` | Real robot, 1 December. Has RRC (51 RAPID files). |
| `robotstudio/backup/C161_R161_RW7-19_BACKUP_2` | RobotStudio, 3 December 14:11. Has RRC (51 files). Tool directions are the old ones. |
| `robotstudio/backup/MAS_Sand_Scoop.modx` | The newest tool and box numbers |
| `robotstudio/Robotic_Sandscapes_01.rspag` | RobotStudio pack, checked (15:52). Its `User Files` still hold the bad `BACKUP_2` (no RRC). |

**Committed** in `8409d06` (3 December, 16:49): the moved files, both script changes and this document. Changed since: this document, and the `.rspag` (17:06).

## B8. Rules for Claude

- **Show code. Do not change scripts** unless the user asks for that file. The user edits, saves and commits.
- Test copies only on a fake robot. Never send anything to the real robot.
- Read the newest saved files before giving line numbers.
- Keep `sys.path` pointing at `src`.
- Use plain, short language.
- Say where each result comes from: real robot, RobotStudio, fake robot or calculated.
- **Start a new session like this:** read this file, run `git status` and `git log`, re-read the files in B7, say where things stand, then ask Q1 and Q7, and the first open task in B3.
- Check where Docker points before any test (`docker inspect`). At the end of session 2 it pointed at the **real robot**.
- The JSON files moved to `data/` on 3 December. `conversation_01.md` still shows the old places.

## B9. Changing TCP on one tool: plan (tested on a fake robot only)

**What works now:** `data/settings.json` gives each operation type a `tcp` and a `tool`. Same tool: it switches TCP without pausing. Different tool: it pauses for a swap.

**What is missing:**
1. It switches TCP **without lifting**. With the current design, some switches happen only 15 mm above the box top, and the arm may turn there.
2. Each operation type has **one** TCP. Two heads for the same operation, such as a big and a small presser, are not possible.

**The line numbers below are for `send_to_robot_abb.py` as committed in `8409d06`. Read the file again before editing, and edit from the bottom up.**

### Part 1: lift before switching (N12)

Add `"tcp_lift": 100,` to `data/settings.json`.

After line 87:
```python
        if change:
            previous = move_above(abb, previous, operation.get_frames()[0], operation.speed)
```
After line 79:
```python
        change = tcp is not None and new_tcp != tcp
        if change:
            move_above(abb, previous, previous, operation.speed)
```
Above line 61 (`def wait`):
```python
def move_above(abb, start, frame, speed):
    target = frame.translated(Vector(0, 0, TCP_LIFT))
    speed, override = get_speed(start, target, speed)
    abb.send(rrc.SetMaxSpeed(override, MAX_SPEED))
    abb.send_and_wait(rrc.MoveToFrame(target, speed, rrc.Zone.FINE, rrc.Motion.LINEAR, rrc.FeedbackLevel.DONE), timeout = 120)
    return target

```
After line 24:
```python
TCP_LIFT = SETTINGS["tcp_lift"] # mm, extra height for changing the TCP
```
Line 6: add `, Vector` at the end.

**Result:** lift, switch, move above the next spot, come down. A tool swap also waits up there. The current design gets 22 extra moves.

### Part 2: several heads for one operation (N13)

Each operation gets an optional `head` name. Without one, nothing changes, so old designs still load.

| File | Change |
|---|---|
| `src/sand_operation.py` line 66 | Add `head=data.get("head"),` before `**data["params"]` |
| Line 55 | Below it, add `"head": self.head,` |
| Line 25 | Below it, add `self.head = head` |
| Line 21 | Add `head=None` after `safe_height=50.0` |
| `07_RoboticSandscapes/src/sand_operation.py` | The same four edits. Grasshopper uses this shared copy, so **ask first**. |
| `data/settings.json`, in `tcps` | For example: `"SmallHead": {"tcp": "t_SmallHead", "tool": "shovel"},` |
| Grasshopper | Add a `head` input and pass it on: `Compaction(..., head=head)` |
| Robot, `MAS_Sand_Scoop` | Add `t_SmallHead`, with the **same weight and balance point** as the other shovel TCPs |

In `send_to_robot_abb.py`, replace lines 34-40. Do this after Part 1's edits, except its edits to lines 24 and 6, so the line numbers still match:
```python
        if get_head(operation) not in TCPS:
            raise SystemExit(f"{get_head(operation)} has no TCP: add it to data/settings.json")
    return operations

def get_head(operation):
    return operation.head or operation.__class__.__name__

def get_tcp(operation):
    entry = TCPS[get_head(operation)]
    return entry["tcp"], entry["tool"]
```

### Fake robot results (3 December)

| Test | Result |
|---|---|
| Old design | 24 operations, 118 moves, 1 question (`go`) |
| Two operations with `SmallHead` | Uses `t_SmallHead`, no pause |
| A different tool | Still pauses |
| A wrong head name | Stops before connecting |
| Save and load | The head name is kept |

---

# PART C: Decisions, pitfalls and log

## C1. Decisions

| Topic | Decision |
|---|---|
| Tools and box for the main script | Stored on the robot, used by name |
| Numbers without stored data | `data/robot_config.json`. The script works out the flange position itself and uses `tool0`. |
| Tool changes | Same physical tool: carry on. Different tool: pause for a person. |
| Compaction | It is the flat base of the shovel, not a separate tool |
| Digging | Upright, not tilted 30 degrees |
| Tool x | Along the teeth, for both tools, so the wrist does not turn 90 degrees between operations |
| Box origin | Near right corner. The design must be turned to fit. |
| Aiming a dig | Turn the plane in Grasshopper. Do not turn the box frame. |
| First real move | The air test, before any design |
| Force | Option A, for pressing only. Paused. |
| Digging and dragging | Follow the planes exactly, with no force check |
| JSON settings | In `data/`. `config.json` stays in `group_1` for Grasshopper. |
| TCP changes on one tool | Lift first (planned, B9) |
| Type `go` before moving | Keep |
| Slow turns, one move at a time | Keep |

## C2. Pitfalls

### Numbers and directions

| Pitfall | What happened | How to avoid it |
|---|---|---|
| **Tool axes** | The design says down is z. `t_MAS_Shovel` says -y. | Check x, y and z of every tool |
| **Tool x across the teeth** | Digging would go sideways, and the test tilted sideways | Point x along the teeth |
| **Box x along the short side** | The design would hit the wall | Compare the design size with the box axes |
| **Same corner, different tilt** | Two box directions differ by up to 11 mm at the far corner | Measure all four corners |
| **Two shovel lengths** | 126.1 and 165.1 mm looked like a conflict | The difference is the 39 mm adapter |
| **Guessed weight** | 1 kg, 0.5 kg, `[0,0,1]`, `[0,0,50]` are all guesses | Weigh it |
| **All-zero data looks fine** | The no-load force test was first called good | Look at the raw numbers. A real sensor jumps a little. |

### RobotStudio

| Pitfall | What happened | How to avoid it |
|---|---|---|
| **`CalibData` is not a calibration** | RobotStudio makes it from the 3D model, by default, for new tools. Its balance point was 1.4 m off. | Delete it. Do not rename or copy it. |
| **Create Tool with the part in the wrong place** | The shovel was about 0.9 m sideways and 1.3 m up from its tool, then not attached | Use a plain part (A11) |
| **RRC disappeared from the controller** | Around 11:42 on 3 December. Cause not known. | Backup often. Check `T_CTRL`, `T_RX`, `T_TX` after restarts. |
| **Two folders called BACKUP_2** | The one in `C:\RobotStudio\Projects\Robotic_Sandscapes_01\User Files` has **no RRC** (4 files) | Use only the one in the repo |
| **`.rspag` packs** | Saved 11:46: RRC gone. Saved 12:08: RRC is back, but with the old tool and box. Saved 15:52 (in `robotstudio/`): good. | Check a pack before committing it |
| **Restoring a backup resets settings** | `AutoIPAddress` and the tools go back | Set them again afterwards |
| **Restoring a RobotStudio backup to the real robot** | Would copy the wrong address setting | **Never do it** |
| **Locked RRC modules** | Not visible as text in the controller folder. This is normal. | Check the backup file list instead |

### Robot and script

| Pitfall | How to avoid it |
|---|---|
| Ctrl+C does not stop the robot | Emergency stop |
| Typing `go` about 2 seconds after the position appears | Compare with the pendant first |
| Skipping the small first run | Start with lift 20, tilt 2, speed 10 |
| Tool 14 degrees off straight down still passes the check | Jog closer to vertical |
| The first joint move can swing widely | `"joint_first": false` |
| A TCP switch close to the box: the arm may turn there | Lift first (B9) |
| Docker left pointing at the real robot | Check with `docker inspect` before every test, and shut it down afterwards |
| A move reports back only with `FeedbackLevel.DONE` | Always ask for it |
| `speed` limits travel, not turning | Keep `turn_speed` |
| Acceleration is in % of the maximum | Not mm/s2 |
| Asking for stored tool numbers also switches that tool on | Remember it when checking |
| Two copies of `sand_operation.py` | Change both together. Ask before changing the shared one. |
| JSON: `"false"` in quotes counts as true | Write `true` and `false` without quotes |
| `.gitignore` does not hide files that git already tracks | - |

### Corrections to Claude's own advice
- Called the no-load force test valid without seeing the numbers.
- Suggested jogging by hand while reading force. Manual mode stops RRC.
- Said the box part would move with the frame. It was the other way round.
- Suggested moving the origin to the far right corner. The user kept near right.
- Said `safe_height` 100 was enough. 135 is needed for 100 mm clearance.
- Session 1: said the stored tool was probably wrong. Its axes only had other names.

## C3. Log

| When | What happened |
|---|---|
| **2 Dec** | Script, `settings.json` and dragging written. 96 moves sent on a fake robot. Force Control found in the robot backup. |
| **3 Dec, morning** | Force test ran on the real robot: connection works, all readings zero. Force paused. |
| 10:05 | RobotStudio pack committed. Air test and `robot_config.json` written. |
| 10:22 | Air test moved to `MY`, for both tools on one shovel. |
| 10:30 | `AutoIPAddress` set to `TRUE` in RobotStudio. |
| 10:45 | Shovel not attached: the tool was made in the wrong place. |
| 11:42 | RRC lost in RobotStudio. 11:46 pack checked: 4 RAPID files. |
| 12:07 | 1 December backup restored. RRC back. |
| 14:10 | New box frame at the near right corner. |
| Afternoon | Air test passed in RobotStudio, with tilt 10 and -10, after turning the tools. |
| 14:41 | **First moves on the real robot:** air test, 8 moves, back within 0.02 mm. |
| Afternoon | Socket closed 65 s after the test, with no move running. User: all tests good. |
| About 15:00-15:25 | Tools and box prepared for the real robot. Corner check, within 1-2 mm. |
| 15:36 | `MAS_Sand_Scoop.modx` saved in the repo. |
| 15:45 | Docker shut down. This document written. |
| 15:52 | New RobotStudio pack saved and checked: good. |
| About 15:55 | `settings.json`, `settings_test.json` and `robot_config.json` moved to `data/`. Both scripts updated and tested on a fake robot. |
| Afternoon | Corner check within 1-2 mm. Other air test runs fine. `Test_Tip` and `t_Tip_test` put back by the user. |
| 16:49 | Commit `8409d06`: housekeeping. |
| Afternoon | TCP switching works but does not lift first. Plan for lifting and several heads tested on a fake robot (B9). |
| 17:06 | `.rspag` saved again (not checked). |
| **4 Dec, 08:51** | Session 2 closed. Docker was running and pointing at the real robot. |

## C4. Sources
- Session 1 log: `MY/conversations/conversation_01.md`
- ABB manual 3HAC083267, "Force control Standard for GoFa" (from session 1)
- Robot backups in `robotstudio/backup/`
