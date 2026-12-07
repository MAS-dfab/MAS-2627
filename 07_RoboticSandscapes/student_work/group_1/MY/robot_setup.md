# Setting up the virtual robot in RobotStudio

Last updated: 7 December 2026. Written from the sessions of 6-7 December (RobotStudio air test and full carving job, then the same on the real robot).
All paths start from `07_RoboticSandscapes/student_work/group_1/`. Menu names in RobotStudio are partly from memory and may differ slightly by version.

**What it is for:** run the same Python scripts (`MY/send_to_robot_abb_test.py`, `send_to_robot_abb.py`) against a simulated GoFa before using the real one. It shows reach, joint limits, wall collisions, whether RRC accepts the job, and the real run time.

```
Python script  ->  Docker (ros-bridge 9090 -> abb-driver)  ->  RobotStudio virtual controller (RRC, ports 30101 / 30201)
```

---

## 1. What you need

| Item | Where / which |
|---|---|
| RobotStudio | with the station pack `robotstudio/Robotic_Sandscapes_01.rspag` |
| Docker Desktop | running, with "Engine running" shown (the whale icon stops animating) |
| Python | the `mas26_t1` environment (`compas_rrc` 2.0.0) |
| Repo files | `data/settings.json`, `docker/docker-compose.yml`, the job file (e.g. `data/out_operations_1.json`) |

Our robot: **GoFa CRB 15000-10/1.52**, virtual controller `vC161_R161_RW7-19`. Joint 6 range: **±270°** (from `MOC.cfg`).

---

## 2. Open the station

1. RobotStudio: **File -> Open** `robotstudio/Robotic_Sandscapes_01.rspag` (Pack & Go), unpack it to a working folder.
2. The virtual controller starts with the station. Wait until it is ready (Controller tab shows it running).

---

## 3. Check the virtual controller

### 3.1 RRC address setting
- `T_CTRL` -> module `RRC_Config_Ctrl`: **`b_RRC_AutoIPAddress:=TRUE`** for RobotStudio (RRC then listens on `127.0.0.1`).
- The **real** robot needs `FALSE`. Never restore a RobotStudio backup onto the real robot: it would copy this setting (and other things) across.

### 3.2 Tool data and work object (`T_ROB1`, module `MAS_Sand_Scoop`)
They must be **`TASK PERS`** (RRC finds them by name; `LOCAL PERS` would not be found) and must match `data/settings.json`. The robot is the master: the numbers come from the real controller (copy saved in `robotstudio/backup/MAS_Sand_Scoop_real.modx`).

```
TASK PERS wobjdata ob_MAS_Sandbox:=[FALSE,TRUE,"",[[563.2,-376.11,696.61],[0.999977787,0.00048732,-0.005371099,-0.003916418]],[[0,0,0],[1,0,0,0]]];
TASK PERS tooldata t_Carve:=[TRUE,[[0,0,174],[0.707106781,0,0,0.707106781]],[0.8,[0,0,27.2],[1,0,0,0],0,0,0]];
TASK PERS tooldata t_Stamp:=[TRUE,[[0,0,174],[0.707106781,0,0,0.707106781]],[0.8,[0,0,27.3],[1,0,0,0],0,0,0]];
```

| Number | Meaning |
|---|---|
| `[0,0,174]` | blade tip: 135 mm tool model + 39 mm Zimmer tool changer (LWR50F + LWR50L) |
| `[0.707106781,0,0,0.707106781]` | 90° turn about the tool axis: TCP x = along the blade (the tool sits turned 90° on the changer) |
| `0.8`, `[0,0,27.2]` | load: 0.7 kg Zimmer + 0.1 kg printed tool; Zimmer centre of mass assumed halfway up its 39 mm |

### 3.3 Editing RAPID and keeping the 3D model in step
- **The RAPID code is the master; the 3D station follows it.**
- Changed the code: **Synchronize to Station**.
- Changed something in 3D: **Synchronize to RAPID**, tick **only** that item, module `MAS_Sand_Scoop`, type `TASK PERS`.
- After **Apply** in a module, "you will lose the program pointer" is normal: **PP to Main** for all four tasks afterwards.

---

## 4. Station geometry

### 4.1 Tool changer and tool
- The Zimmer changer part (`pa_Toolchanger_Zimmer_LWR50F-00-01-A`) sits on the flange, **not turned**.
- Tool models: `tools/slicer/slice_4.sat` (carving) or `tools/single/slice_1.sat` (stamping). Drawn in tool coordinates: origin = the tool's own mount face, +Z to the tip, blade tip at z 135, **blade along model x**.
- Import as a **plain part** (no Create Tool: it makes its own tool data and `CalibData`, which is not a calibration). Place it on the changer at **position 0, 0, 39** (the changer height), **rotation 0, 0, 90**, then attach it to the robot.
- **The model turn (0, 0, 90) and the tool data quaternion (90° about z) belong together.** Change one, change both. Turning only the `.sat` file never changes what the real robot does.

**Check (2 minutes):**
1. Show the `t_Carve` frame: the TCP sits on the blade tip, and its **red x-axis lies along the blade edge**.
2. Jog to joints **0, 0, 0, 0, 90, 0** (tool straight down, joint 6 = 0): tool0 z points down, tool0 x points towards the robot, and **the blade lies along the box's long side (Y)**. That is also how the real tool sits.

### 4.2 Sand box
- The `Sandbox` part is a hollow box (walls and floor only, inside 401 x 599 mm, 73 deep). Its geometry carries its own 90° turn; with it, the inside corners land exactly on `ob_MAS_Sandbox` (0..401, 0..599, floor -73).
- The box part and its frame must **not** be attached to the robot. Detach `ob_MAS_Sandbox` from the box part, otherwise moving the part changes the numbers.

---

## 5. Collision set (optional, recommended for job runs)

1. **Simulation -> Create Collision Set**: `CollisionSet_1` appears in the Layout browser with `ObjectsA` and `ObjectsB`.
2. Drag into **ObjectsA**: `slice_4`, `pa_Toolchanger_Zimmer_LWR50F-00-01-A`, the robot `CRB15000_10_152__01`.
3. Drag into **ObjectsB**: `Sandbox`.
4. Right-click -> **Modify Collision Set**: Active on, **near miss 1 mm** (the same as the GH Wall clearance). Red = touching, yellow = closer than the near miss.
5. If there is an option for when collisions are checked (File -> Options -> Simulation -> Collisions), choose **Always**: the robot is moved by RRC, not by Simulation Play.
6. Test it by jogging the blade into a wall, then jog back. **Jogging stops RRC: start RRC again afterwards (step 7).**

The sand itself is not modelled, so going into the sand is not a collision; only walls and floor count.

---

## 6. Point Docker at RobotStudio

1. `docker/docker-compose.yml`: swap which line has the `#`:
```
      - robot_ip:=host.docker.internal  # Virtual Controller
      # - robot_ip:=192.168.125.1         # Real Robot Service or Managment Port
```
2. From `group_1`:
```
docker compose -f docker/docker-compose.yml up -d
docker ps
docker inspect abb-driver --format "{{.Config.Cmd}}"
```
   `docker ps` lists `ros-master`, `ros-bridge`, `abb-driver`; `inspect` shows `host.docker.internal`. The warning that `version` is obsolete is harmless.
3. Saving the file is not enough after a change: run `up -d` again.

---

## 7. Start RRC on the virtual controller

1. Virtual FlexPendant: **Auto**, **Motors On**.
2. All four tasks ticked: `T_ROB1`, `T_CTRL`, `T_RX`, `T_TX`.
3. **PP to Main** for all four, then **Play**.
4. Operator window: `RRC Main`, then **`RRC-Connected`**.
5. In the task list `T_ROB1` must show **Running**. In Manual mode the robot task only runs while the enable button is held, even though `RRC-Connected` may appear.

---

## 8. Tests

### 8.1 Air test (no design, moves the bare flange `tool0`)
1. `data/settings.json` -> `air_test`: `"tcps": ["t_Carve"]`; small values first (`lift` 20, `tilt` 2, `speed` 10), then `lift` 50 with `tilt` 10 and -10.
2. Pose: joints **0, 0, 0, 0, 90, 0** (tool down within about 25°, or the script refuses).
3. Run `python MY/send_to_robot_abb_test.py`. Before typing `go`, compare:

| Printed | Expected at joints 0, 0, 0, 0, 90, 0 |
|---|---|
| `flange, robot base` | x 867.0, y 0.0, z 1116.0 (= RobotStudio `tool0`, which "Copy position" gives in metres) |
| `tip, robot base` | x 867.0, y 0.0, z 942.0 (174 mm below the flange) |
| `tip, from the sand box corner` | x 303.5, y 378.7, z 241.8 |

4. Extra check: set the jog tool to `t_Carve`; RobotStudio's TCP position must equal the printed `tip, robot base`.
5. Type `go`. **Pass:** the blade tip stays still during the tilt (the tilt is about the tip's y-axis = box X, so the arm swings sideways and the blade tips lengthwise), and it ends with `done, 0.00 mm from where it started`.

### 8.2 The job
1. `data/settings.json`: the tools used must have `"on_robot": true` (they are stored on the real robot now; if a tool exists only in RobotStudio, set it `true` for the test and back to `false` afterwards).
2. Optional partial runs: `"lift"` (mm added to every target's z; 150 = in the air) and `"count"` (only the first N curves; 0 = all). Set both back to 0 afterwards.
3. Run `python send_to_robot_abb.py` (the job file is set in its `JOB = ...` line).
4. Before `go`, check:
```
Job: data\out_operations_1.json, 6 operations
t_Carve in ob_MAS_Sandbox: tip now at x ...  y ...  z ...; robot vs settings.json 0.00 mm, 0.00 deg
```
   `0.00 mm, 0.00 deg` = the controller's `t_Carve` and `ob_MAS_Sandbox` agree with `settings.json`. Over 1 mm or 1°, the sender stops before moving.
5. Type `go`. Watch joint 6 (between curves it should hardly turn), the blade along each curve, the collision set, RRC errors.
6. The run log is written to `data/logs/run_YYYYMMDD_HHMMSS.csv` (planned vs actual time per move; not in git).

---

## 9. Problems we met

| What you see | Cause | Fix |
|---|---|---|
| `failed to connect to the docker API at npipe:////./pipe/dockerDesktopLinuxEngine` | Docker Desktop is not running | Start Docker Desktop, wait for "Engine running", check `docker version` shows a Server section |
| `no reply from the robot` from the air test | RRC not running: after jogging, Stop, Manual or a controller restart | Step 7 again (Auto, motors on, PP to Main, Play, `T_ROB1` Running) |
| `no reply` keeps coming back after RobotStudio / controller restarts | A message with `feedback_level` over 255 (the old sender used 10001) is rejected by the ROS bridge (`docker logs ros-bridge`: "field feedback_level exceeds specified width [uint8]"), and afterwards nothing gets through | Restart Docker: `docker compose -f docker/docker-compose.yml down`, then `up -d`. The current sender no longer sends such messages; `tests/fake_rrc.py` now rejects them too |
| `Cannot connect ... Network is unreachable` in `docker logs abb-driver` | RRC is restarting; the driver retries every 10 s | Wait for "Socket connected" (the driver prints these lines late, in batches) |
| Is the controller listening at all? | | PowerShell: `Get-NetTCPConnection -LocalPort 30101,30201`: `Vrchost64` listening, `com.docker.backend` connected |
| Side presses take about 4 s per 20° tilt | The sender slows turns on the spot to 45 °/s (9 % override); with acceleration at 30 % they come out slower still. The real robot does the same | Expected: the planned time is about 1.3-1.5x too short on jobs with side presses |

---

## 10. Afterwards: back to the real robot

1. `docker compose -f docker/docker-compose.yml down`
2. Undo the temporary edits only, for example: `git restore docker/docker-compose.yml` (and `data/settings.json` if you changed `on_robot` or `air_test` just for the test). Check with `git status`.
3. `docker inspect abb-driver` must show `192.168.125.1` the next time Docker starts for the real robot (only with the cable in and the instructor's OK).
4. Save the station: **Pack & Go** to `robotstudio/Robotic_Sandscapes_01.rspag`, then commit it.

---

## 11. The real robot, in short (same scripts)

Instructor's OK, emergency stop in hand, Ctrl+C does **not** stop the robot.
1. Backup of the real robot. Tool data on the real controller (RobotStudio -> real controller -> Request Write Access -> `MAS_Sand_Scoop` -> add the lines from 3.2 by hand -> Apply -> Release Write Access). Save the module as `robotstudio/backup/MAS_Sand_Scoop_real.modx`.
2. Mount the tool; at joint 6 = 0 (tool down) the blade lies along the box's long side.
3. Docker on `192.168.125.1`; RRC as in step 7 with the real pendant.
4. Air test (8.1), then the corner check with `t_Carve` on the pendant (origin corner about X 0, Y 0, Z 0), then measure the sand height (Sand Z in the GH).
5. Job (8.2): values only first (type `no`), then `lift` 150 / `count` 1 in the air, then in the sand with `count` 1, a few, all.
