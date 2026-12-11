# Setting up the virtual robot in RobotStudio / RobotStudio 가상 로봇 설정

Last updated: 7 December 2026. Written from the sessions of 6-7 December (RobotStudio air test and full carving job, then the same on the real robot). All paths start from `07_RoboticSandscapes/student_work/group_1/`. Menu names in RobotStudio are partly from memory and may differ slightly by version.
최종 수정: 2026년 12월 7일. 12월 6-7일 작업(RobotStudio 에어 테스트와 전체 카빙 작업, 이후 실제 로봇에서 같은 작업)을 바탕으로 작성. 모든 경로는 `07_RoboticSandscapes/student_work/group_1/` 기준입니다. RobotStudio 메뉴 이름은 일부 기억에 의존하므로 버전에 따라 조금 다를 수 있습니다.

**What it is for / 목적**
- **EN.** Run the same Python scripts (`MY/send_to_robot_abb_test.py`, `send_to_robot_abb.py`) against a simulated GoFa before using the real one. It shows reach, joint limits, wall collisions, whether RRC accepts the job, and the real run time.
- **KO.** 실제 로봇을 쓰기 전에 같은 Python 스크립트(`MY/send_to_robot_abb_test.py`, `send_to_robot_abb.py`)를 시뮬레이션된 GoFa에 실행합니다. 도달 범위, 관절 한계, 벽 충돌, RRC가 작업을 받아들이는지, 실제 실행 시간을 확인할 수 있습니다.

```
Python script  ->  Docker (ros-bridge 9090 -> abb-driver)  ->  RobotStudio virtual controller (RRC, ports 30101 / 30201)
```

---

## 1. What you need / 준비물

| Item / 항목 | Where, which / 위치, 종류 |
|---|---|
| RobotStudio | with the station pack `robotstudio/Robotic_Sandscapes_01.rspag` / 스테이션 팩 `robotstudio/Robotic_Sandscapes_01.rspag` |
| Docker Desktop | running, "Engine running" shown (the whale icon stops animating) / 실행 중, "Engine running" 표시 (고래 아이콘이 멈춤) |
| Python | the `mas26_t1` environment (`compas_rrc` 2.0.0) / `mas26_t1` 환경 (`compas_rrc` 2.0.0) |
| Repo files / 저장소 파일 | `data/settings.json`, `docker/docker-compose.yml`, the job file, e.g. `data/out_operations_1.json` / 작업 파일, 예: `data/out_operations_1.json` |

- **EN.** Our robot: **GoFa CRB 15000-10/1.52**, virtual controller `vC161_R161_RW7-19`. Joint 6 range: **±270°** (from `MOC.cfg`).
- **KO.** 우리 로봇: **GoFa CRB 15000-10/1.52**, 가상 컨트롤러 `vC161_R161_RW7-19`. 6번 관절 범위: **±270°** (`MOC.cfg` 기준).

---

## 2. Open the station / 스테이션 열기

1. **EN.** RobotStudio: **File -> Open** `robotstudio/Robotic_Sandscapes_01.rspag` (Pack & Go), unpack it to a working folder.
   **KO.** RobotStudio: **File -> Open**으로 `robotstudio/Robotic_Sandscapes_01.rspag`(Pack & Go)를 열고 작업 폴더에 풉니다.
2. **EN.** The virtual controller starts with the station. Wait until it is ready (the Controller tab shows it running).
   **KO.** 가상 컨트롤러가 스테이션과 함께 시작됩니다. 준비될 때까지 기다립니다(Controller 탭에서 실행 중으로 표시).

---

## 3. Check the virtual controller / 가상 컨트롤러 확인

### 3.1 RRC address setting / RRC 주소 설정
- **EN.** `T_CTRL` -> module `RRC_Config_Ctrl`: **`b_RRC_AutoIPAddress:=TRUE`** for RobotStudio (RRC then listens on `127.0.0.1`). The **real** robot needs `FALSE`. Never restore a RobotStudio backup onto the real robot: it would copy this setting (and other things) across.
- **KO.** `T_CTRL` -> 모듈 `RRC_Config_Ctrl`: RobotStudio에서는 **`b_RRC_AutoIPAddress:=TRUE`** (RRC가 `127.0.0.1`에서 대기). **실제** 로봇은 `FALSE`가 필요합니다. RobotStudio 백업을 실제 로봇에 절대 복원하지 마세요: 이 설정(과 다른 것들)이 함께 복사됩니다.

### 3.2 Tool data and work object / 툴 데이터와 작업 좌표계 (`T_ROB1`, module / 모듈 `MAS_Sand_Scoop`)
- **EN.** They must be **`TASK PERS`** (RRC finds them by name; `LOCAL PERS` would not be found) and must match `data/settings.json`. The robot is the master: the numbers come from the real controller (copy saved in `robotstudio/backup/MAS_Sand_Scoop_real.modx`).
- **KO.** 반드시 **`TASK PERS`**여야 하고(RRC는 이름으로 찾음; `LOCAL PERS`는 찾지 못함) `data/settings.json`과 같아야 합니다. 로봇이 기준입니다: 숫자는 실제 컨트롤러에서 옵니다(사본: `robotstudio/backup/MAS_Sand_Scoop_real.modx`).

```
TASK PERS wobjdata ob_MAS_Sandbox:=[FALSE,TRUE,"",[[563.2,-376.11,696.61],[0.999977787,0.00048732,-0.005371099,-0.003916418]],[[0,0,0],[1,0,0,0]]];
TASK PERS tooldata t_Carve:=[TRUE,[[0,0,174],[0.707106781,0,0,0.707106781]],[0.8,[0,0,27.2],[1,0,0,0],0,0,0]];
TASK PERS tooldata t_Stamp:=[TRUE,[[0,0,174],[0.707106781,0,0,0.707106781]],[0.8,[0,0,27.3],[1,0,0,0],0,0,0]];
```

| Number / 숫자 | EN | KO |
|---|---|---|
| `[0,0,174]` | blade tip: 135 mm tool model + 39 mm Zimmer tool changer (LWR50F + LWR50L) | 날 끝: 툴 모델 135 mm + Zimmer 툴 체인저 39 mm (LWR50F + LWR50L) |
| `[0.707106781,0,0,0.707106781]` | 90° turn about the tool axis: TCP x = along the blade (the tool sits turned 90° on the changer) | 툴 축 기준 90° 회전: TCP x = 날 방향 (툴이 체인저 위에 90° 돌려서 장착됨) |
| `0.8`, `[0,0,27.2]` | load: 0.7 kg Zimmer + 0.1 kg printed tool; Zimmer centre of mass assumed halfway up its 39 mm | 하중: Zimmer 0.7 kg + 출력 툴 0.1 kg; Zimmer 무게중심은 39 mm의 중간으로 가정 |

### 3.3 Editing RAPID and keeping the 3D model in step / RAPID 수정과 3D 모델 맞추기
- **EN.** **The RAPID code is the master; the 3D station follows it.** Changed the code: **Synchronize to Station**. Changed something in 3D: **Synchronize to RAPID**, tick **only** that item, module `MAS_Sand_Scoop`, type `TASK PERS`. After **Apply** in a module, "you will lose the program pointer" is normal: **PP to Main** for all four tasks afterwards.
- **KO.** **RAPID 코드가 기준이고 3D 스테이션이 따라갑니다.** 코드를 바꿨으면 **Synchronize to Station**. 3D에서 바꿨으면 **Synchronize to RAPID**에서 그 항목**만** 선택, 모듈 `MAS_Sand_Scoop`, 타입 `TASK PERS`. 모듈에서 **Apply** 후 "프로그램 포인터를 잃는다"는 메시지는 정상입니다: 이후 네 태스크 모두 **PP to Main**.

---

## 4. Station geometry / 스테이션 형상

### 4.1 Tool changer and tool / 툴 체인저와 툴
- **EN.**
  - The Zimmer changer part (`pa_Toolchanger_Zimmer_LWR50F-00-01-A`) sits on the flange, **not turned**.
  - Tool models: `tools/slicer/slice_4.sat` (carving) or `tools/single/slice_1.sat` (stamping). Drawn in tool coordinates: origin = the tool's own mount face, +Z to the tip, blade tip at z 135, **blade along model x**.
  - Import as a **plain part** (no Create Tool: it makes its own tool data and `CalibData`, which is not a calibration). Place it on the changer at **position 0, 0, 39** (the changer height), **rotation 0, 0, 90**, then attach it to the robot.
  - **The model turn (0, 0, 90) and the tool data quaternion (90° about z) belong together.** Change one, change both. Turning only the `.sat` file never changes what the real robot does.
- **KO.**
  - Zimmer 체인저 파트(`pa_Toolchanger_Zimmer_LWR50F-00-01-A`)는 플랜지 위에 **회전 없이** 있습니다.
  - 툴 모델: `tools/slicer/slice_4.sat`(카빙) 또는 `tools/single/slice_1.sat`(스탬프). 툴 좌표로 그려져 있음: 원점 = 툴 자체의 장착면, +Z는 끝 방향, 날 끝 z 135, **날은 모델 x 방향**.
  - **일반 파트**로 가져옵니다(Create Tool 사용 안 함: 자체 툴 데이터와 `CalibData`를 만들며, 이는 캘리브레이션이 아님). 체인저 위 **위치 0, 0, 39**(체인저 높이), **회전 0, 0, 90**에 놓고 로봇에 붙입니다.
  - **모델 회전(0, 0, 90)과 툴 데이터 쿼터니언(z축 90°)은 한 쌍입니다.** 하나를 바꾸면 둘 다 바꾸세요. `.sat` 파일만 돌려도 실제 로봇의 동작은 바뀌지 않습니다.

**Check (2 minutes) / 확인 (2분)**
1. **EN.** Show the `t_Carve` frame: the TCP sits on the blade tip, and its **red x-axis lies along the blade edge**.
   **KO.** `t_Carve` 프레임 표시: TCP가 날 끝에 있고 **빨간 x축이 날 모서리를 따라** 놓여야 합니다.
2. **EN.** Jog to joints **0, 0, 0, 0, 90, 0** (tool straight down, joint 6 = 0): tool0 z points down, tool0 x points towards the robot, and **the blade lies along the box's long side (Y)**. That is also how the real tool sits.
   **KO.** 관절 **0, 0, 0, 0, 90, 0**으로 조그(툴이 수직 아래, 6번 관절 = 0): tool0 z는 아래, tool0 x는 로봇 쪽, **날은 박스의 긴 변(Y) 방향**. 실제 툴도 이렇게 장착되어 있습니다.

### 4.2 Sand box / 모래 박스
- **EN.** The `Sandbox` part is a hollow box (walls and floor only, inside 401 x 599 mm, 73 deep). Its geometry carries its own 90° turn; with it, the inside corners land exactly on `ob_MAS_Sandbox` (0..401, 0..599, floor -73). The box part and its frame must **not** be attached to the robot. Detach `ob_MAS_Sandbox` from the box part, otherwise moving the part changes the numbers.
- **KO.** `Sandbox` 파트는 속이 빈 박스입니다(벽과 바닥만, 내부 401 x 599 mm, 깊이 73). 형상 자체에 90° 회전이 들어 있으며, 이를 적용하면 안쪽 모서리가 `ob_MAS_Sandbox`(0..401, 0..599, 바닥 -73)와 정확히 맞습니다. 박스 파트와 그 프레임은 로봇에 붙이면 **안 됩니다**. `ob_MAS_Sandbox`를 박스 파트에서 분리하세요. 그렇지 않으면 파트를 옮길 때 숫자가 바뀝니다.

---

## 5. Collision set (optional, recommended for job runs) / 충돌 세트 (선택, 작업 실행 시 권장)

1. **EN.** **Simulation -> Create Collision Set**: `CollisionSet_1` appears in the Layout browser with `ObjectsA` and `ObjectsB`.
   **KO.** **Simulation -> Create Collision Set**: Layout 브라우저에 `ObjectsA`, `ObjectsB`가 있는 `CollisionSet_1`이 생깁니다.
2. **EN.** Drag into **ObjectsA**: `slice_4`, `pa_Toolchanger_Zimmer_LWR50F-00-01-A`, the robot `CRB15000_10_152__01`.
   **KO.** **ObjectsA**로 끌어 넣기: `slice_4`, `pa_Toolchanger_Zimmer_LWR50F-00-01-A`, 로봇 `CRB15000_10_152__01`.
3. **EN.** Drag into **ObjectsB**: `Sandbox`.
   **KO.** **ObjectsB**로 끌어 넣기: `Sandbox`.
4. **EN.** Right-click -> **Modify Collision Set**: Active on, **near miss 1 mm** (the same as the GH Wall clearance). Red = touching, yellow = closer than the near miss.
   **KO.** 오른쪽 클릭 -> **Modify Collision Set**: Active 켜기, **near miss 1 mm**(GH의 Wall clearance와 같음). 빨강 = 접촉, 노랑 = near miss보다 가까움.
5. **EN.** If there is an option for when collisions are checked (File -> Options -> Simulation -> Collisions), choose **Always**: the robot is moved by RRC, not by Simulation Play.
   **KO.** 충돌 검사 시점 옵션이 있으면(File -> Options -> Simulation -> Collisions) **Always**를 선택: 로봇은 Simulation Play가 아니라 RRC가 움직입니다.
6. **EN.** Test it by jogging the blade into a wall, then jog back. **Jogging stops RRC: start RRC again afterwards (step 7).**
   **KO.** 날을 벽 쪽으로 조그해서 시험한 뒤 다시 돌아옵니다. **조그하면 RRC가 멈춥니다: 이후 RRC를 다시 시작하세요(7단계).**

- **EN.** The sand itself is not modelled, so going into the sand is not a collision; only walls and floor count.
- **KO.** 모래 자체는 모델링되어 있지 않으므로 모래 속으로 들어가는 것은 충돌이 아닙니다; 벽과 바닥만 해당됩니다.

---

## 6. Point Docker at RobotStudio / Docker를 RobotStudio로 연결

1. **EN.** `docker/docker-compose.yml`: swap which line has the `#`:
   **KO.** `docker/docker-compose.yml`: `#`가 붙은 줄을 서로 바꿉니다:
```
      - robot_ip:=host.docker.internal  # Virtual Controller
      # - robot_ip:=192.168.125.1         # Real Robot Service or Managment Port
```
2. **EN.** From `group_1`:
   **KO.** `group_1`에서:
```
docker compose -f docker/docker-compose.yml up -d
docker ps
docker inspect abb-driver --format "{{.Config.Cmd}}"
```
   **EN.** `docker ps` lists `ros-master`, `ros-bridge`, `abb-driver`; `inspect` shows `host.docker.internal`. The warning that `version` is obsolete is harmless.
   **KO.** `docker ps`에 `ros-master`, `ros-bridge`, `abb-driver`가 보이고, `inspect`에 `host.docker.internal`이 보여야 합니다. `version`이 obsolete라는 경고는 무시해도 됩니다.
3. **EN.** Saving the file is not enough after a change: run `up -d` again.
   **KO.** 파일을 바꾼 뒤 저장만으로는 부족합니다: `up -d`를 다시 실행하세요.

---

## 7. Start RRC on the virtual controller / 가상 컨트롤러에서 RRC 시작

| # | EN | KO |
|---|---|---|
| 1 | Virtual FlexPendant: **Auto**, **Motors On** | 가상 FlexPendant: **Auto**, **Motors On** |
| 2 | All four tasks ticked: `T_ROB1`, `T_CTRL`, `T_RX`, `T_TX` | 네 태스크 모두 선택: `T_ROB1`, `T_CTRL`, `T_RX`, `T_TX` |
| 3 | **PP to Main** for all four, then **Play** | 네 태스크 모두 **PP to Main**, 그다음 **Play** |
| 4 | Operator window: `RRC Main`, then **`RRC-Connected`** | Operator 창: `RRC Main`, 그다음 **`RRC-Connected`** |
| 5 | In the task list `T_ROB1` must show **Running**. In Manual mode the robot task only runs while the enable button is held, even though `RRC-Connected` may appear | 태스크 목록에서 `T_ROB1`이 **Running**이어야 합니다. Manual 모드에서는 `RRC-Connected`가 보여도 인에이블 버튼을 누르고 있는 동안만 로봇 태스크가 실행됩니다 |

---

## 8. Tests / 테스트

### 8.1 Air test (no design, moves the bare flange `tool0`) / 에어 테스트 (디자인 없이, 플랜지 `tool0`만 움직임)
1. **EN.** `data/settings.json` -> `air_test`: `"tcps": ["t_Carve"]`; small values first (`lift` 20, `tilt` 2, `speed` 10), then `lift` 50 with `tilt` 10 and -10.
   **KO.** `data/settings.json` -> `air_test`: `"tcps": ["t_Carve"]`; 먼저 작은 값(`lift` 20, `tilt` 2, `speed` 10), 그다음 `lift` 50에 `tilt` 10과 -10.
2. **EN.** Pose: joints **0, 0, 0, 0, 90, 0** (tool down within about 25°, or the script refuses).
   **KO.** 자세: 관절 **0, 0, 0, 0, 90, 0** (툴이 약 25° 이내로 아래를 향해야 함, 아니면 스크립트가 거부).
3. **EN.** Run `python MY/send_to_robot_abb_test.py`. Before typing `go`, compare:
   **KO.** `python MY/send_to_robot_abb_test.py` 실행. `go`를 입력하기 전에 비교:

| Printed / 출력 | Expected at joints 0, 0, 0, 0, 90, 0 / 관절 0, 0, 0, 0, 90, 0에서 예상값 |
|---|---|
| `flange, robot base` | x 867.0, y 0.0, z 1116.0 (= RobotStudio `tool0`; "Copy position" gives metres / "Copy position"은 미터 단위) |
| `tip, robot base` | x 867.0, y 0.0, z 942.0 (174 mm below the flange / 플랜지 아래 174 mm) |
| `tip, from the sand box corner` | x 303.5, y 378.7, z 241.8 |

4. **EN.** Extra check: set the jog tool to `t_Carve`; RobotStudio's TCP position must equal the printed `tip, robot base`.
   **KO.** 추가 확인: 조그 툴을 `t_Carve`로 설정; RobotStudio의 TCP 위치가 출력된 `tip, robot base`와 같아야 합니다.
5. **EN.** Type `go`. **Pass:** the blade tip stays still during the tilt (the tilt is about the tip's y-axis = box X, so the arm swings sideways and the blade tips lengthwise), and it ends with `done, 0.00 mm from where it started`.
   **KO.** `go` 입력. **통과:** 기울이는 동안 날 끝이 제자리에 있고(기울기 축은 날 끝의 y축 = 박스 X이므로 팔은 옆으로 흔들리고 날은 길이 방향으로 기움), `done, 0.00 mm from where it started`로 끝납니다.

### 8.2 The job / 작업 실행
1. **EN.** `data/settings.json`: the tools used must have `"on_robot": true` (they are stored on the real robot now; if a tool exists only in RobotStudio, set it `true` for the test and back to `false` afterwards).
   **KO.** `data/settings.json`: 사용하는 툴은 `"on_robot": true`여야 합니다(현재 실제 로봇에 저장됨; RobotStudio에만 있는 툴이면 테스트 동안만 `true`, 끝나면 `false`로).
2. **EN.** Optional partial runs: `"lift"` (mm added to every target's z; 150 = in the air) and `"count"` (only the first N curves; 0 = all). Set both back to 0 afterwards.
   **KO.** 부분 실행(선택): `"lift"`(모든 타깃의 z에 더하는 mm; 150 = 공중) 와 `"count"`(처음 N개 커브만; 0 = 전부). 끝나면 둘 다 0으로.
3. **EN.** Run `python send_to_robot_abb.py` (the job file is set in its `JOB = ...` line).
   **KO.** `python send_to_robot_abb.py` 실행(작업 파일은 `JOB = ...` 줄에서 지정).
4. **EN.** Before `go`, check:
   **KO.** `go` 전에 확인:
```
Job: data\out_operations_1.json, 6 operations
t_Carve in ob_MAS_Sandbox: tip now at x ...  y ...  z ...; robot vs settings.json 0.00 mm, 0.00 deg
```
   **EN.** `0.00 mm, 0.00 deg` = the controller's `t_Carve` and `ob_MAS_Sandbox` agree with `settings.json`. Over 1 mm or 1°, the sender stops before moving.
   **KO.** `0.00 mm, 0.00 deg` = 컨트롤러의 `t_Carve`와 `ob_MAS_Sandbox`가 `settings.json`과 일치. 1 mm 또는 1°를 넘으면 송신기가 움직이기 전에 멈춥니다.
5. **EN.** Type `go`. Watch joint 6 (between curves it should hardly turn), the blade along each curve, the collision set, RRC errors.
   **KO.** `go` 입력. 6번 관절(커브 사이에서 거의 돌지 않아야 함), 각 커브를 따라가는 날, 충돌 세트, RRC 오류를 지켜봅니다.
6. **EN.** The run log is written to `data/logs/run_YYYYMMDD_HHMMSS.csv` (planned vs actual time per move; not in git).
   **KO.** 실행 로그는 `data/logs/run_YYYYMMDD_HHMMSS.csv`에 저장됩니다(동작별 계획/실제 시간; git에는 포함 안 됨).

---

## 9. Problems we met / 겪었던 문제

| What you see / 증상 | Cause / 원인 | Fix / 해결 |
|---|---|---|
| `failed to connect to the docker API at npipe:////./pipe/dockerDesktopLinuxEngine` | Docker Desktop is not running / Docker Desktop이 실행 중이 아님 | Start Docker Desktop, wait for "Engine running", check `docker version` shows a Server section / Docker Desktop 시작, "Engine running" 대기, `docker version`에 Server 항목 확인 |
| `no reply from the robot` from the air test / 에어 테스트에서 | RRC not running: after jogging, Stop, Manual or a controller restart / RRC 미실행: 조그, Stop, Manual, 컨트롤러 재시작 후 | Step 7 again (Auto, motors on, PP to Main, Play, `T_ROB1` Running) / 7단계 다시 |
| `no reply` keeps coming back after RobotStudio / controller restarts / RobotStudio·컨트롤러를 재시작해도 계속 `no reply` | A message with `feedback_level` over 255 (the old sender used 10001) is rejected by the ROS bridge (`docker logs ros-bridge`: "field feedback_level exceeds specified width [uint8]"), and afterwards nothing gets through / `feedback_level`이 255를 넘는 메시지(이전 송신기는 10001 사용)를 ROS 브리지가 거부하고, 그 뒤로 아무것도 전달되지 않음 | Restart Docker: `docker compose -f docker/docker-compose.yml down`, then `up -d`. The current sender no longer sends such messages; `tests/fake_rrc.py` now rejects them too / Docker 재시작. 현재 송신기는 이런 메시지를 보내지 않으며, `tests/fake_rrc.py`도 이제 거부함 |
| `Cannot connect ... Network is unreachable` in `docker logs abb-driver` | RRC is restarting; the driver retries every 10 s / RRC 재시작 중; 드라이버가 10초마다 재시도 | Wait for "Socket connected" (the driver prints these lines late, in batches) / "Socket connected"를 기다림(이 줄은 늦게 한꺼번에 출력됨) |
| Is the controller listening at all? / 컨트롤러가 대기 중인지? | | PowerShell: `Get-NetTCPConnection -LocalPort 30101,30201`: `Vrchost64` listening, `com.docker.backend` connected / `Vrchost64` 대기, `com.docker.backend` 연결 |
| Side presses take about 4 s per 20° tilt / 옆 누르기가 20° 기울기마다 약 4초 | The sender slows turns on the spot to 45 °/s (9 % override); with acceleration at 30 % they come out slower still. The real robot does the same / 송신기가 제자리 회전을 45 °/s(9 % override)로 늦추고, 가속도 30 %로 더 느려짐. 실제 로봇도 같음 | Expected: the planned time is about 1.3-1.5x too short on jobs with side presses / 예상된 동작: 옆 누르기가 있는 작업은 계획 시간보다 약 1.3-1.5배 걸림 |

---

## 10. Afterwards: back to the real robot / 끝난 뒤: 실제 로봇으로 되돌리기

1. **EN.** `docker compose -f docker/docker-compose.yml down`
   **KO.** `docker compose -f docker/docker-compose.yml down`
2. **EN.** Undo the temporary edits only, for example `git restore docker/docker-compose.yml` (and `data/settings.json` if you changed `on_robot` or `air_test` just for the test). Check with `git status`.
   **KO.** 임시 수정만 되돌립니다. 예: `git restore docker/docker-compose.yml`(테스트용으로 `on_robot`이나 `air_test`를 바꿨다면 `data/settings.json`도). `git status`로 확인.
3. **EN.** `docker inspect abb-driver` must show `192.168.125.1` the next time Docker starts for the real robot (only with the cable in and the instructor's OK).
   **KO.** 다음에 실제 로봇용으로 Docker를 시작하면 `docker inspect abb-driver`에 `192.168.125.1`이 보여야 합니다(케이블 연결과 강사의 허락이 있을 때만).
4. **EN.** Save the station: **Pack & Go** to `robotstudio/Robotic_Sandscapes_01.rspag`, then commit it.
   **KO.** 스테이션 저장: **Pack & Go**로 `robotstudio/Robotic_Sandscapes_01.rspag`에 저장한 뒤 커밋.

---

## 11. The real robot, in short (same scripts) / 실제 로봇 요약 (같은 스크립트)

**EN.** Instructor's OK, emergency stop in hand, Ctrl+C does **not** stop the robot.
**KO.** 강사의 허락, 비상 정지 버튼을 손에, Ctrl+C로는 로봇이 멈추지 **않습니다**.

| # | EN | KO |
|---|---|---|
| 1 | Backup of the real robot. Tool data on the real controller (RobotStudio -> real controller -> Request Write Access -> `MAS_Sand_Scoop` -> add the lines from 3.2 by hand -> Apply -> Release Write Access). Save the module as `robotstudio/backup/MAS_Sand_Scoop_real.modx` | 실제 로봇 백업. 실제 컨트롤러에 툴 데이터 저장(RobotStudio -> 실제 컨트롤러 -> Request Write Access -> `MAS_Sand_Scoop` -> 3.2의 줄을 직접 추가 -> Apply -> Release Write Access). 모듈을 `robotstudio/backup/MAS_Sand_Scoop_real.modx`로 저장 |
| 2 | Mount the tool; at joint 6 = 0 (tool down) the blade lies along the box's long side | 툴 장착; 6번 관절 = 0(툴 아래 방향)에서 날이 박스의 긴 변 방향 |
| 3 | Docker on `192.168.125.1`; RRC as in step 7 with the real pendant | Docker를 `192.168.125.1`로; 실제 펜던트로 7단계처럼 RRC 시작 |
| 4 | Air test (8.1), then the corner check with `t_Carve` on the pendant (origin corner about X 0, Y 0, Z 0), then measure the sand height (Sand Z in the GH) | 에어 테스트(8.1), 그다음 펜던트에서 `t_Carve`로 코너 체크(원점 코너 약 X 0, Y 0, Z 0), 그다음 모래 높이 측정(GH의 Sand Z) |
| 5 | Job (8.2): values only first (type `no`), then `lift` 150 / `count` 1 in the air, then in the sand with `count` 1, a few, all | 작업(8.2): 먼저 값만 확인(`no` 입력), 그다음 `lift` 150 / `count` 1로 공중에서, 그다음 모래에서 `count` 1, 몇 개, 전부 |
