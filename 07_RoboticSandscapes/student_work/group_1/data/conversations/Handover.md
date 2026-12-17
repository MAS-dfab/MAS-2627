# Handover / 인수인계 — Group 1, Robotic Sandscapes: stamping on the ABB PoWa CRB 1920

State: 14 December 2026. This file merges the former `Handover.md` and `progress_debrief.md` (14 Dec); `progress_debrief.md` now only points here. Paths start from `07_RoboticSandscapes/student_work/group_1/`.
기준: 2026년 12월 14일. 이 파일은 이전 `Handover.md`와 `progress_debrief.md`를 합친 것입니다(12월 14일); `progress_debrief.md`는 이제 이 파일을 가리키기만 합니다. 모든 경로는 `07_RoboticSandscapes/student_work/group_1/` 기준입니다.

**How sure is each statement? / 확실성 표시:** **Real robot** (on the PoWa) · **RobotStudio** (simulation / 시뮬레이션) · **Fake robot** (`tests/run_fake.py`, records commands only / 명령만 기록) · **In memory** (calculated / 계산).

| You want to / 하려는 일 | Read / 읽을 곳 |
|---|---|
| Know where things stand / 현재 상황 | Sections 0, 1 |
| Know which files to use / 사용할 파일 | Section 2 |
| Know how the system works / 시스템 구조 | Section 3 |
| Design and export in GH / GH 디자인과 내보내기 | Sections 4, 5 |
| Run a job on the robot / 로봇에서 작업 실행 | Section 6 |
| Look up a robot number / 로봇 숫자 확인 | Section 7 |
| Pick up an open item / 미결 항목 | Section 8 |
| Write code or use an AI (Claude, Codex) / 코드 작성, AI 사용 | Section 9, `CLAUDE.md`, `AGENTS.md`, `.claude/rules/code-style.md` |
| Know what happened, by day / 날짜별 기록 | Section 10, `data/log/project_log.md` |

---

## 0. Fix this first / 먼저 고칠 것

**EN.** **The job is JW's export (user decision, 16 Dec).** The merge `1607209` (14 Dec, 16:01) had mixed JW's new export (`8812c05`, from the updated `sand_design_final.gh`) and the 09:24 export line by line into invalid JSON. `data/out_stamping_gradient.json` is now JW's whole export from `8812c05`: the same 129 stamps (H 13 → R 16 → T 100) in the same places and order as the 09:24 job, depth 12.5-25 mm instead of 5.1-30, tilts up to 14.5° different; fake robot (16 Dec): 129 operations, 3 head prompts, end park, no RAPID errors. **It already ran in full on the real robot on 14 Dec** (13:52, 14:29, 15:30; every logged target equals the job, 0.0 mm; 1.04× planned; found in the other computer's logs on 16 Dec). The open GH (read 16 Dec) makes exactly this job; JW changed only the sand level and the depth / tilt sliders (section 4.1). **The job assumes the sand at Z −30**, 5 mm lower than the 14 Dec morning runs (−25): measure the sand level before the next real run (8A, A9). A4 is also open (8A).
**KO.** **작업은 JW의 내보내기입니다(사용자 결정, 12월 16일).** 병합 `1607209`(12월 14일 16:01)가 JW의 새 내보내기(`8812c05`)와 09:24 내보내기를 줄 단위로 섞어 올바르지 않은 JSON이 되었습니다. `data/out_stamping_gradient.json`은 이제 `8812c05`의 JW 내보내기 전체입니다: 같은 129개 스탬프(H 13 → R 16 → T 100), 같은 위치와 순서, 깊이 12.5-25 mm(이전 5.1-30), 기울기 최대 14.5° 차이; 가짜 로봇(16일) 통과. **12월 14일 실제 로봇에서 이미 전체 실행**(13:52, 14:29, 15:30; 기록된 타깃 모두 작업과 일치, 0.0 mm; 계획의 1.04배; 16일 다른 컴퓨터의 로그에서 확인). 열린 GH(16일 읽음)는 정확히 이 작업을 만듭니다; JW는 모래 높이와 깊이 / 기울기 슬라이더만 바꿨습니다(4.1장). **작업은 모래가 Z −30에 있다고 가정합니다**(14일 오전 실행 −25보다 5 mm 낮음): 다음 실제 실행 전에 모래 높이를 측정하세요(8A, A9). A4도 남아 있습니다(8A).

---

## 1. In short / 요약

**EN.**
- **Stamping works on the real PoWa.** Full jobs ran in the sand on 9 Dec (seven runs, 18-64 stamps, `sand_design_stamping.gh`), 11 Dec (104 stamps, three times, tilt file), 13 Dec (104 stamps, five times; job file not kept) and **14 Dec (129 stamps, six times, `sand_design_final.gh`, 1.04× the planned time)**; on 14 Dec the logged targets of 09:35 equal the 09:24 job and those of 13:52, 14:29 and 15:30 the current job (0.0 mm) (**Real robot**, run logs in `data/log/runs/`).
- **Main files:** `sand_design_final.gh` (design; `sand_design_stamping_tilt.gh` is the fallback, `sand_design_stamping.gh` reference only), `send_to_robot_abb.py` (the one sender: head changes, end park, light ring), `data/settings.json` (robot numbers), `src/sand_operation_abb.py` (motion library), heads `tools/single/3leg_stamp`, `4leg_stamp`, `6leg_stamp`.
- **The robot numbers are RobotStudio's.** The box frame and `t_Stamp` in `settings.json` and on the real controller come from the RobotStudio station. On 14 Dec they were checked on the real PoWa: corner check and pendant +X check per head good, RRC and speed-control settings confirmed (user; 8E). Saving the real controller's module is still open (A4).
- **At the end of a job the robot parks at the tool-change pose** (since 14 Dec; fake robot, then watched on the real PoWa on 14 Dec, A8).
- Carving is paused. The carving file is kept as a backup in `MY/models/gh/sand_design.gh`.
- **Who works on what (from 14 Dec):** the GH freeze of 10-13 Dec is lifted until the file owner announces it again, so `sand_design_final.gh` may be changed. The owner also works on the **back end**: everything after the GH has written the JSON (`send_to_robot_abb.py`, `data/settings.json`, `tests/`) and the motion library `src/sand_operation_abb.py`. The GH components also load `src/sand_operation_abb.py`, so library changes reach the GH at its next solve: keep class names, `params` and `to_dict` / `from_dict` compatible, and test every library change on an existing export (`out_stamping_gradient.json`) with the fake robot.

**KO.**
- **실제 PoWa에서 스탬핑이 작동합니다.** 12월 9일(7회, 스탬프 18-64개, `sand_design_stamping.gh`), 12월 11일(104개, 3회, 틸트 파일), 12월 13일(104개, 5회, 작업 파일 없음), **12월 14일(129개, 6회, `sand_design_final.gh`, 계획 시간의 1.04배)** 모래에서 전체 작업 실행; 12월 14일 09:35 실행은 09:24 작업과, 13:52, 14:29, 15:30 실행은 현재 작업과 기록된 타깃이 일치(0.0 mm)(**실제 로봇**, 실행 로그 `data/log/runs/`).
- **주요 파일:** `sand_design_final.gh`(디자인; `sand_design_stamping_tilt.gh`는 대체용, `sand_design_stamping.gh`는 참고만), `send_to_robot_abb.py`(하나뿐인 송신기: 헤드 교체, 끝 위치 이동, 라이트 링), `data/settings.json`(로봇 숫자), `src/sand_operation_abb.py`(동작 라이브러리), 헤드 `tools/single/3leg_stamp`, `4leg_stamp`, `6leg_stamp`.
- **로봇 숫자는 RobotStudio 값입니다.** `settings.json`과 실제 컨트롤러의 박스 좌표계와 `t_Stamp`는 RobotStudio 스테이션에서 온 값입니다. 12월 14일 실제 PoWa에서 확인: 코너 체크와 헤드별 +X 확인 양호, RRC와 속도 제어 설정 확인(사용자; 8E). 실제 컨트롤러 모듈 저장은 아직 남음(A4).
- **작업이 끝나면 로봇이 툴 교체 자세로 이동해 멈춥니다**(12월 14일부터; 가짜 로봇 테스트 후 12월 14일 실제 PoWa에서 확인, A8).
- 카빙은 멈춘 상태입니다. 카빙 파일은 백업으로 `MY/models/gh/sand_design.gh`에 있습니다.
- **역할 분담(12월 14일부터):** 12월 10-13일의 GH 동결은 파일 담당자가 다시 알릴 때까지 해제되었으므로 `sand_design_final.gh`를 수정할 수 있습니다. 담당자는 **백엔드**도 작업합니다: GH가 JSON을 만든 이후의 모든 것(`send_to_robot_abb.py`, `data/settings.json`, `tests/`)과 동작 라이브러리 `src/sand_operation_abb.py`. GH 컴포넌트도 `src/sand_operation_abb.py`를 불러오므로 라이브러리 변경은 다음 계산 때 GH에도 반영됩니다: 클래스 이름, `params`, `to_dict` / `from_dict` 호환을 유지하고, 라이브러리를 바꿀 때마다 기존 내보내기 파일(`out_stamping_gradient.json`)로 가짜 로봇 테스트를 하세요.

---

## 2. Files: use these, not those / 파일: 사용할 것과 사용하지 말 것

| File / 파일 | Use / 용도 | Note / 참고 |
|---|---|---|
| `sand_design_final.gh` | **Design and export** (main since 14 Dec) / **디자인과 내보내기**(12월 14일부터 주 파일) | JW's final version (`4b46f63`; read 14 Dec, section 4): one motion curve with Left / Right depth and tilt, curve-based stamping order, NURBS sand surface, concrete cast preview / JW의 최종 버전(12월 14일 읽음, 4장) |
| `send_to_robot_abb.py` | **The only sender** (stamps, carving, head changes, end park) / **유일한 송신기** | `JOB` line = the job to run / `JOB` 줄 = 실행할 작업 |
| `data/settings.json` | Robot numbers, run options / 로봇 숫자, 실행 옵션 | The robot is the master: change numbers on the robot first, then here / 로봇이 기준: 로봇에서 먼저 바꾸고 여기에 |
| `src/sand_operation_abb.py` | Motion classes (`Press` etc.), `stamp_shape`, `hover_height` | Loaded by the GH and the sender / GH와 송신기가 불러옴 |
| `src/abb_checks.py`, `src/abb_moves.py`, `src/abb_lights.py` | Helpers of the sender: safety checks, robot moves, light ring / 송신기 보조 파일: 안전 검사, 로봇 이동, 라이트 링 | Loaded only by the sender, not by the GH; they never read `settings.json` themselves (the sender passes the values in) / 송신기만 불러옴(GH는 아님); `settings.json`을 직접 읽지 않음(송신기가 값을 넘겨줌) |
| `tools/single/3leg_stamp`, `4leg_stamp`, `6leg_stamp` (.3dm + .sat) | Heads in use: triangle, rhombus, hexagon / 사용 중인 헤드: 삼각형, 마름모, 육각형 | PS tool changer included in the model from z 0, pad tips at z 135 (`t_Stamp`, `tool_changer` 0) / PS 툴 체인저 포함(z 0부터), 패드 끝 z 135 |
| `data/out_stamping_gradient.json` | **The current job** / **현재 작업** | 129 Press: 13 hexagons → 16 rhombi → 100 triangles, sand Z −30, depth 12.5-25 mm, tilt −30° to +30°, 20 mm/s; JW's export from the updated `sand_design_final.gh` (`8812c05`, taken whole on 16 Dec); equals the open GH (16 Dec); fake robot OK; **ran in full on the real robot on 14 Dec 13:52, 14:29 and 15:30** (logs, 0.0 mm). The 09:24 job that ran on 14 Dec 09:35 (sand Z −25, depth 5-30 mm) is in Git `e405dbd`, the 11 Dec job (104 stamps) in `1bd0100` / 프레스 129개: 육각형 13 → 마름모 16 → 삼각형 100, 모래 Z −30, 깊이 12.5-25 mm, 기울기 −30° ~ +30°, 20 mm/s; 갱신된 GH에서 JW가 내보냄(`8812c05`, 16일 전체 선택); 열린 GH와 일치(16일); 가짜 로봇 통과; **14일 13:52, 14:29, 15:30 실제 로봇에서 전체 실행**(로그, 0.0 mm). 14일 09:35에 실행된 09:24 작업(모래 Z −25, 깊이 5-30 mm)은 Git `e405dbd`, 12월 11일 작업(104개)은 `1bd0100` |
| `tests/run_fake.py` | Fake robot test before every real run / 실제 실행 전 가짜 로봇 테스트 | Nothing is sent anywhere / 아무것도 보내지 않음 |
| `docker/docker-compose.yml` | `robot_ip`: real (`192.168.125.1`, active now) or RobotStudio (`host.docker.internal`) | Restart Docker after changing it / 바꾼 뒤 Docker 재시작 |
| `robotstudio/backup/MAS_Sand_Scoop_real_new.modx` | Tool data and box frame module (from the **virtual** PoWa) / 툴 데이터와 박스 모듈(**가상** PoWa에서) | Load only this module onto the real robot, never the whole RobotStudio backup / 실제 로봇에는 이 모듈만, RobotStudio 백업 전체는 절대 안 됨 |
| `data/log/project_log.md`, `data/log/data/` | Day log for the presentation: what was done, parameters, code size, runs / 발표용 일별 기록 | `data/log/data/runs_summary.csv` = every robot run; made by `data/log/scripts/gh_snapshot.py` (GH, in Rhino) and `data/log/scripts/log_metrics.py` (Python, runs, in `mas26_t1`) / 모든 로봇 실행; 두 스크립트로 생성 |
| **Do not run / 실행 금지:** `data/out_stamps_1.json`, `out_stamps_2.json` | Old head orientation: the pads would miss the corners / 이전 헤드 방향: 패드가 꼭짓점을 벗어남 | Kept in `data/` on purpose (decision 10 Dec): never run them / 의도적으로 `data/`에 보관(12월 10일 결정): 절대 실행 금지 |
| Reference only / 참고만: `sand_design_stamping_tilt.gh` (fallback / 대체용), `sand_design_stamping.gh`, `JW/261204/` (JW's 4 Dec stamp project), `MY/models/gh/sand_design.gh` (carving; to be revived). `JW/sand_design_JW.gh`, `JW/send_to_robot_abb_JW.py` and JW's notes in `JW/conversations/`: deleted by JW on purpose, 16 Dec (`3577f6e`); in Git at `3577f6e^` / JW가 16일 일부러 삭제, Git `3577f6e^`에 있음 | Section 4.4 / 4.4장 | Never change `JW/` / `JW/`는 절대 변경 금지 |

---

## 3. How the system works / 시스템 구조

```
sand_design_final.gh (box frame, mm) ─> data/<job>.json (Press operations, compas Data)
   ─> send_to_robot_abb.py (+ src/abb_checks.py, abb_moves.py, abb_lights.py; numbers from data/settings.json)
   ─> Docker (ros-master, ros-bridge, abb-driver) ─> RRC on the PoWa (or RobotStudio)
```

### 3.1 Space / 공간
- **Work object `ob_MAS_Sandbox`** = the GH world. Origin = near right **top inside corner** of the box (seen from the robot). **x** away from the robot (short side, **401 mm**), **y** to the left (long side, **599 mm**), **z** up. **Wall top z = 0**, floor z = −73. Box size only in `data/settings.json` (`box`); the GH reads it. The same convention held on the GoFa; only the frame's numbers on the robot change.
- **작업 좌표계 `ob_MAS_Sandbox`** = GH의 월드 좌표계. 원점 = 로봇에서 본 박스의 **오른쪽 앞, 안쪽 윗모서리**. **x**는 로봇에서 멀어지는 방향(짧은 변, **401 mm**), **y**는 왼쪽(긴 변, **599 mm**), **z**는 위. **벽 윗면 z = 0**, 바닥 z = −73. 박스 크기는 `data/settings.json`(`box`)에만 있고 GH가 읽습니다. GoFa에서도 같은 규칙이었고, 로봇의 좌표계 숫자만 바뀝니다.
- Units: mm, mm/s, degrees. A **surface frame** sits on the sand with its **z-axis pointing down into the sand**.
- 단위: mm, mm/s, 도(degree). **표면 프레임**은 모래 위에 있고 **z축은 모래 속(아래)** 을 향합니다.

### 3.2 Tools and TCPs / 툴과 TCP

| TCP | Tool family / 툴 | Models / 모델 | `settings.json` now / 현재 값 | Status / 상태 |
|---|---|---|---|---|
| `t_Stamp` | stamp | `tools/single`: `6leg_stamp` (hexagon), `4leg_stamp` (rhombus), `3leg_stamp` (triangle) | [−0.0005, −0.0002, 135], not turned; 1 kg at [0, 0, 48.7] | **RobotStudio** numbers, also on the real PoWa; ran 9, 11, 14 Dec / 실제 PoWa에서 실행 |
| `t_Carve` | slicer | `tools/slicer/` | [0, 0, 174], 90°; 0.8 kg at [0, 0, 27.2] | **GoFa** numbers (7-8 Dec), not set up on the PoWa; kept for the carving file / PoWa 미설정 |
| `t_Carve45` | slicer_45 | `tools/slicer_45/` (blade on the 45° diagonal) | [0, 0, 189], 135°; 1 kg at [0, 0, 48.7] | same / 같음 |

- **EN.**
  - **Model convention (all tools):** origin = the tool's own mount face, **+Z towards the tip**, mm, blade along model x (45° slicers: along the 45° diagonal, `blade_angle` 45). Stamp pads end at model z 135. The PoWa heads include the PS tool changer from z 0, so `tool_changer` is 0 (it was 39 mm on the GoFa).
  - **Tool data by folder:** each `settings.json` TCP has a `models` folder; the GH picks the TCP from the model's folder and stops if it does not fit. Scripts choose behaviour by **operation type**, never by a `t_...` name.
  - **Stamp heads:** one centred head per file. They are bolted turned 30° anticlockwise (seen facing the flange), and their models show them that way; `t_Stamp` itself is not turned. The **Stamp tools** component (05) reads each head's pads and computes the turn that puts them on the pattern corners: hexagon 0°, rhombus −90°, triangle −60° (14 Dec).
  - **Loads:** 1 kg at [0, 0, 48.7] kept on purpose (heads printed at 25 % infill, not weighed).
  - **Bolt patterns (for carving):** the old tools have 4 holes on a 50 mm circle at 45°; the PoWa flange has 6 holes, so the old tools can only hold on **2 bolts** (instructor to approve), and `t_Carve45`'s turn needs a **pendant jog check** before any carving on the PoWa.
- **KO.**
  - **모델 규칙(모든 툴):** 원점 = 툴 자체의 장착면, **+Z는 툴 끝 방향**, mm, 날은 모델 x 방향(45° 슬라이서: 45° 대각선, `blade_angle` 45). 스탬프 패드 끝은 모델 z 135. PoWa 헤드는 z 0부터 PS 툴 체인저를 포함하므로 `tool_changer`는 0(GoFa에서는 39 mm).
  - **폴더로 툴 데이터 선택:** `settings.json`의 각 TCP에는 `models` 폴더가 있고, GH가 모델 폴더로 TCP를 고르며 맞지 않으면 멈춥니다. 스크립트는 `t_...` 이름이 아니라 **작업 종류**로 동작을 고릅니다.
  - **스탬프 헤드:** 파일마다 가운데 맞춘 헤드 하나. 플랜지를 마주 보았을 때 반시계 30° 돌아간 상태로 볼트 고정되며 모델도 그렇게 되어 있습니다; `t_Stamp` 자체는 회전 없음. **Stamp tools** 컴포넌트(05)가 헤드의 패드를 읽고 패턴 꼭짓점에 맞는 회전을 계산합니다: 육각형 0°, 마름모 −90°, 삼각형 −60°(12월 14일).
  - **하중:** 1 kg, [0, 0, 48.7]을 의도적으로 유지(헤드는 25 % 채움으로 출력, 무게 미측정).
  - **볼트 패턴(카빙용):** 기존 툴은 지름 50 mm 원 위 45° 위치에 구멍 4개, PoWa 플랜지는 구멍 6개이므로 기존 툴은 **볼트 2개**로만 고정 가능(강사 승인 필요)하고, PoWa에서 카빙하기 전에 `t_Carve45` 회전을 **펜던트 조그로 확인**해야 합니다.

### 3.3 Motions (library) / 동작 (라이브러리)

`src/sand_operation_abb.py`: one class per motion, `to_dict` / `from_dict` for the JSON. **The final GH uses only `Press`**; the others stay for old jobs and the carving file.
`src/sand_operation_abb.py`: 동작마다 클래스 하나, JSON용 `to_dict` / `from_dict`. **최종 GH는 `Press`만 사용**; 나머지는 이전 작업과 카빙 파일용으로 남아 있습니다.

| Char | Class | What it does / 동작 |
|---|---|---|
| `P` | `Press` | one press (with tilt and roll) / 한 번 누르기(기울기, 회전 포함) |
| `R` | `Rock` | press, then press again with the opposite tilt (+ extra depth) / 누른 뒤 반대 기울기로 다시 누르기 |
| `S` | `PressShift` | press, slide by shift, press again / 누르고 옆으로 이동해 다시 누르기 |
| `T` | `Twist` | press, then twist while pressing deeper / 누르고 비틀며 더 깊이 |
| `L` | `PlateRock` | straight down, rock +/- plate angle about the tip, back, lift / 수직으로 누르고 끝점 기준 +/- 흔들기 |
| `1`-`5` | `SidePress`, `DoublePress`, `Zigzag`, `Drag`, `CurveStamp` | carving stations along one `CarvePath` (carving file only) / 카빙 스테이션(카빙 파일만) |

- Every operation gives `get_targets()` = (frame, speed, kind), kind = `travel` (at the travel height), `hover` (above the sand), `work` (in the sand). **Hover height** is stored per stamp (`hover_height`; the final GH sets 80 mm; the library default is 8 mm). Approach and retreat follow the tilted tool axis.
- 모든 작업은 `get_targets()` = (frame, speed, kind)를 줍니다. kind = `travel`(이동 높이), `hover`(모래 위), `work`(모래 속). **호버 높이**는 스탬프마다 저장됩니다(`hover_height`; 최종 GH는 80 mm; 라이브러리 기본값 8 mm). 접근과 후퇴는 기울어진 툴 축을 따릅니다.

### 3.4 Checks and limits / 검사와 제한

| Check / 검사 | Where / 위치 | Value now / 현재 값 |
|---|---|---|
| Head pads fit the pattern corners (`6/6`, `4/4`, `3/3`, tip error 0.00 mm); export blocked otherwise / 패드가 꼭짓점에 맞음; 아니면 내보내기 차단 | GH 05 Stamp tools, 07 export | – |
| Full tool against walls and floor, swept between targets, clipped at the wall top / 툴 전체와 벽·바닥 검사 | GH 05 Travel + check | wall clearance 2 mm (used in the 14 Dec job; corner check good, A3) |
| Travel height above the walls (covers the largest tool radius, 141.9 mm, for turns between stamps) / 벽 위 이동 높이 | GH 05, 01 Travel plane | 13.5 mm → travel Z 155.4 |
| Lowest point / 최저점 | GH 03 Min above floor | floor + 5 mm |
| Tilt / 기울기 | GH 03 near / far tilt; Stamp operations | −45° to +45° |
| Rejected tilted stamps / 거부된 기울어진 스탬프 | GH 05 Vertical fallback | retried straight down with the same checks (14 Dec: 7 replaced, 0 rejected) |
| Design area / 디자인 영역 | GH 02 X/Y Start/End, Pattern edge margin | X 10-390, Y 0-599, margin 30 |
| Sender, before connecting: every TCP `on_robot`, every target inside the box and above the floor, a tool-change pose if the job changes heads, light colours ≤ 8388608 / 송신기, 연결 전 | `src/abb_checks.py`, `src/abb_lights.py` | stops / 정지 |
| Sender, before `go`: stored tool and box frame vs `settings.json` / 송신기, `go` 전 | `src/abb_checks.py` | stops above 1 mm / 1° |
| Tool turning speed / 툴 회전 속도 | `src/abb_moves.py` | ≤ 45°/s (`turn_speed`) |

### 3.5 Sending / 송신

**EN.** `send_to_robot_abb.py` reads the job in its `JOB` line, checks it (3.4), prints `Target: real` or `robotstudio` (from the active `robot_ip` line of `docker/docker-compose.yml`) and asks you to mount the first head and type `go`. Then:
- **Moves:** travel 150 mm/s, zone `Z20` at the travel height; hover and press points stop exactly (`fine`); press speed from the job (20 mm/s now); accel 30 %, max 250 mm/s (the PoWa's collaborative speed control also limits the tool to 250 mm/s). A whole operation is sent at once (`one_move` false).
- **Head change** (each `stamp_shape` counts as its own tool): lift straight up to `swap_z` (150 mm above the wall top), joint move to **`swap_joints` [135, 10, 10, 0, −20, 0]**, wait for `go`, joint move back.
- **End of the job (since 14 Dec):** the same lift and joint move to the tool-change pose, so the last head can come off. Not after a stop, and not while `swap_joints` is null.
- **Light ring** (6.2), **test runs** with `lift` / `count` (6, step 9), **one CSV log per run** in `data/log/runs/run_<date>_<time>_<real|robotstudio>.csv` (in Git since 16 Dec; summaries in `data/log/data/`).

**KO.** `send_to_robot_abb.py`는 `JOB` 줄의 작업을 읽고 검사(3.4)한 뒤, `docker/docker-compose.yml`의 활성 `robot_ip` 줄로 `Target: real` 또는 `robotstudio`를 출력하고, 첫 헤드를 장착한 뒤 `go`를 입력하라고 묻습니다. 그다음:
- **이동:** 이동 150 mm/s, 이동 높이에서 zone `Z20`; 호버와 누르기 점은 정확히 정지(`fine`); 누르기 속도는 작업 파일에서(현재 20 mm/s); 가속 30 %, 최대 250 mm/s(PoWa의 협동 속도 제어도 250 mm/s로 제한). 작업 하나를 한 번에 보냄(`one_move` false).
- **헤드 교체**(`stamp_shape`마다 별도 툴): `swap_z`(벽 윗면 위 150 mm)로 수직 상승, **`swap_joints` [135, 10, 10, 0, −20, 0]**로 관절 이동, `go` 대기, 관절 이동으로 복귀.
- **작업 끝(12월 14일부터):** 같은 상승과 관절 이동으로 툴 교체 자세에 가서 마지막 헤드를 뗄 수 있게 합니다. 정지 후나 `swap_joints`가 null이면 이동하지 않음.
- **라이트 링**(6.2), `lift` / `count` **테스트 실행**(6장, 9단계), **실행마다 CSV 로그** `data/log/runs/run_<날짜>_<시간>_<real|robotstudio>.csv`(12월 16일부터 Git에 포함; 요약은 `data/log/data/`).

---

## 4. The GH files / GH 파일

### 4.1 The stamping file / 스탬핑 파일: `sand_design_final.gh`

```
01 BOX ─> 02 PATTERN ─> 03 DEPTH + TILT ─> 04 STAMP PLANES + OPERATIONS
   ─> 05 STAMP TOOL + TRAVEL CHECK ─> 07 STAMP JOB + EXPORT ─> data/<file_name> ─> send_to_robot_abb.py
                                  └─> 06 SAND + CONCRETE SURFACES, 08 PREVIEW (previews only, not physics / 미리보기만, 물리 계산 아님)
```

Values = GH inputs on 16 Dec (snapshot `data/log/data/2026-12-16_final_gh_parameters.json`). They match `data/out_stamping_gradient.json` (JW's export `8812c05`) exactly: all 129 operations compared (sand Z −30, hover 80, travel Z 155.4 in the file). Against 14 Dec only seven sliders changed: the sand level and the depth / tilt values in 03; the scripts are unchanged. 11 script components, 1,312 lines.
값 = 12월 16일 GH 입력(스냅숏 `data/log/data/2026-12-16_final_gh_parameters.json`). `data/out_stamping_gradient.json`(JW의 내보내기 `8812c05`)과 정확히 일치: 129개 작업 모두 비교(파일의 모래 Z −30, 호버 80, 이동 Z 155.4). 14일과 비교해 슬라이더 7개만 바뀜: 모래 높이와 03의 깊이 / 기울기 값; 스크립트는 그대로. 스크립트 컴포넌트 11개, 1,312줄.

| Group / 그룹 | What you set / 설정하는 것 | Values on 16 Dec / 12월 16일 값 |
|---|---|---|
| 01 BOX / measured settings | **Sand / fabric level Z [mm]**: measure it before each session and after any box-frame change / 매 세션 전과 박스 좌표계 변경 후 측정 | −30 (−25 until 14 Dec) |
| 02 PATTERN / shape curves or attractors | Pattern mode; **Shape source**: Curve distance (Shape curves: right-click → Set Multiple Curves) or Attractors (Hexagon / Triangle points); **On curve** (the shape a crossed cell takes); Shape reach [mm]; Triangle side (tied to the head set: keep 40); Count X / Y; area X/Y Start/End; edge margin; Pattern graph + transition centre / width / 패턴 모드; **형태 소스**: 커브 거리(Shape curves: 오른쪽 클릭 → Set Multiple Curves) 또는 어트랙터(육각형 / 삼각형 점); **On curve**(커브가 지나는 셀의 형태); 형태 도달 거리; 삼각형 변(헤드 세트에 맞춤: 40 유지); 개수; 영역; 여백; 패턴 그래프 | Hexagon → Rhombus → Triangle; Curve distance (1 shape curve); On curve Hexagon → Triangle; reach 125; side 40; 5 × 7; X 10-390, Y 0-599; margin 30; transition 70 % / 100 %; 129 stamps (H 13 / R 16 / T 100) |
| 03 DEPTH + TILT / one curve, two sides | **Motion curve** (wired to the shape curve of 02 unless rewired); per side, Left and Right: min / max depth [mm], near / far tilt [deg], reach [mm], depth graph, tilt graph; **Swap L / R**; Speed START / END [mm/s], Speed graph, Speed reach [mm]; Min above floor [mm] / **동작 커브**(다시 연결하지 않으면 02의 형태 커브); 왼쪽 / 오른쪽 각각: 최소 / 최대 깊이, 가까운 / 먼 기울기, 도달 거리, 깊이 그래프, 기울기 그래프; **Swap L / R**; 속도 시작 / 끝, 속도 그래프, 속도 도달 거리; 바닥 위 최소 | Left 12.5-25 mm, −5° → 30°, reach 150 (64 stamps); Right 12.5-25 mm, 10° → −30°, reach 150 (65 stamps); swap off; speed 20 → 20 mm/s (constant); floor 5. In the job: depth 12.5-25.0 mm, tilt −30.0° to +30.0° |
| 04 STAMP PLANES + OPERATIONS | Stamp tool order (head order); the route inside each head is fixed (4.2) / 헤드 순서; 각 헤드 안의 경로는 고정(4.2) | Hexagon → Rhombus → Triangle |
| 05 STAMP TOOL + TRAVEL CHECK | Triangle / Rhombus / Hexagon model panels; **02 Hover plane above sand [mm]**; 01 Travel plane above walls [mm]; Wall clearance [mm]; **Vertical fallback** toggle / 헤드 모델 패널; **호버 높이**; 이동 높이; 벽 여유; **수직 대체** 토글 | `3leg` / `4leg` / `6leg_stamp`, turns −60° / −90° / 0°; hover 80; travel 13.5 (travel Z 155.4); wall clearance 2 mm (used in the 14 Dec job; corner check good, A3 / 14일 작업에 사용, 코너 체크 양호); fallback on: 0 rejected, 7 vertical replacements |
| 06 SAND + CONCRETE SURFACES, 08 PREVIEW | Show sand surface / concrete cast / stamp order / tilt arrows / guides on order; Cloth fullness [%]; Relief display scale [x]; Surface detail / 표시 토글; 천 여유; 릴리프 배율; 표면 정밀도 | all shown; fullness 65 %; relief ×1; detail 4 |
| 07 STAMP JOB + EXPORT | `file_name`, Export button / `file_name`, 내보내기 버튼 | `out_stamping_gradient.json`: overwritten on purpose at each export; earlier versions stay in Git (11 Dec job: `1bd0100`) / 매번 의도적으로 덮어씀; 이전 버전은 Git에 있음(12월 11일 작업: `1bd0100`) |

### 4.2 What changed from the tilt file / 틸트 파일과 달라진 점

**EN.**
- **No Tilt mode.** Tilt is always on. Depth and tilt come from the distance to one **Motion curve** (by default the shape curve of 02). Each side of the curve has its own values: Near = at the curve, Far = at the reach and beyond, and the graphs blend between them (falling parts of a graph stay flat). **Swap L / R** exchanges the two sides' values. Stamps on the curve press vertically, at the smaller of the two min depths.
- **Tilt direction.** Tilt leans along the hex-grid diagonal at 30° to +X. The MOTION panel gives the signs for leaning up-right (14 Dec: Left +, Right −). The team accepted this direction on 14 Dec (B2 closed).
- **Speed** also follows the distance to the curve (START at the curve, END at Speed reach, Speed graph between). Both are 20 mm/s now, so the press speed is constant.
- **Pattern source** is independent of the motion: Curve distance (cells the curve crosses take the On curve shape; moving away, the mix changes through 2R + 2T and 1R + 4T up to Shape reach) or Attractors.
- **Order.** One job with the heads grouped (head changes only between shape groups, in the Stamp tool order). Hexagons run from the top left downwards; the other heads go up the right side and down the left (`within_shape_order` in the job file). This replaces the radial outside → inside order and the Stamp order axis.
- **Hover height and vertical fallback** work as in the tilt file. Each press starts and ends at the hover height above the sand; approach and retreat follow the tilted tool axis at press speed, so a lower hover makes a shorter job. A tilted stamp that fails the wall / floor check is tried again straight down, with the depth of the nearest accepted stamp on the same side (closest curve distance, then XY), and must pass the same checks. The previews show it dashed with a `V`.
- **Previews.** The fabric mesh is replaced by a cubic NURBS **sand surface** and an inverse **concrete cast** (same XY, relief mirrored about the sand level, Z −30). Both are shape estimates only: no sand flow or fabric tension.

**KO.**
- **틸트 모드 없음.** 기울기는 항상 켜져 있습니다. 깊이와 기울기는 하나의 **동작 커브**(기본: 02의 형태 커브)까지의 거리에서 나옵니다. 커브의 양쪽은 각자의 값을 가집니다: Near = 커브 위, Far = 도달 거리와 그 너머, 그래프가 그 사이를 이어 줍니다(그래프가 내려가는 부분은 평평하게 유지). **Swap L / R**은 양쪽 값을 서로 바꿉니다. 커브 위의 스탬프는 두 최소 깊이 중 작은 값으로 수직으로 누릅니다.
- **기울기 방향.** 기울기는 +X에서 30°인 육각 그리드 대각선을 따릅니다. MOTION 패널은 오른쪽 위로 기울 때의 부호를 보여 줍니다(12월 14일: 왼쪽 +, 오른쪽 −). 팀이 12월 14일 이 방향을 확인했습니다(B2 종료).
- **속도**도 커브까지의 거리를 따릅니다(커브에서 START, Speed reach에서 END, 그 사이는 속도 그래프). 지금은 둘 다 20 mm/s이므로 누르기 속도는 일정합니다.
- **패턴 소스**는 동작과 별개입니다: 커브 거리(커브가 지나는 셀은 On curve 형태; 멀어질수록 2R + 2T, 1R + 4T를 거쳐 Shape reach까지 바뀜) 또는 어트랙터.
- **순서.** 헤드별로 묶인 하나의 작업(헤드 교체는 형태 그룹 사이에서만, Stamp tool order 순). 육각형은 왼쪽 위에서 아래로; 다른 헤드는 오른쪽을 올라가고 왼쪽을 내려갑니다(작업 파일의 `within_shape_order`). 방사 순서(바깥 → 안쪽)와 순서 축을 대신합니다.
- **호버 높이와 수직 대체**는 틸트 파일과 같습니다. 누르기는 모래 위 호버 높이에서 시작하고 끝납니다; 접근과 후퇴는 기울어진 툴 축을 따라 누르기 속도로 움직이므로, 호버를 낮추면 작업이 짧아집니다. 벽 / 바닥 검사를 통과하지 못한 기울어진 스탬프는 같은 쪽에서 가장 가까운 통과 스탬프의 깊이(커브 거리, 그다음 XY 기준)로 수직으로 다시 시도하며, 같은 검사를 통과해야 합니다. 미리보기에서 점선과 `V`로 표시됩니다.
- **미리보기.** 패브릭 메시 대신 3차 NURBS **모래 표면**과 반전된 **콘크리트 캐스트**(같은 XY, 모래 높이 Z −30 기준으로 릴리프 반전)가 있습니다. 둘 다 형태 추정일 뿐입니다: 모래 흐름이나 패브릭 장력 없음.

### 4.3 Before you export / 내보내기 전에

**EN.** **TOOL + TRAVEL CHECK** must show every head with all pads fitting (`6/6`, `4/4`, `3/3`, tip error 0.00 mm) and the number rejected; **MOTION / before travel checks** shows the stamps per side and the depth and tilt ranges; **JOB / EXPORT STATUS** must say "Ready"; **STAMP ROUTE** and **ORDER PREVIEW** show the stamp count, the head order and the head changes. Keep the Stamp tool order and the preview in sync (the **TEAM HANDOFF** panel in 07 sums up these rules). Only the Export button writes a job. Then run the fake robot on it (`python tests/run_fake.py data/<file_name> real`); if you export under a new name, set the `JOB` line in `send_to_robot_abb.py` to it. When you add an input to a script component, GH resets the type hints of **all** its inputs to "ghdoc Object": set them back to **No Type Hint**.
**KO.** **TOOL + TRAVEL CHECK**에 모든 헤드의 패드가 맞고(`6/6`, `4/4`, `3/3`, 끝 오차 0.00 mm) 거부된 개수가 보여야 하고, **MOTION / before travel checks**에서 양쪽 스탬프 수와 깊이 / 기울기 범위를 확인하고, **JOB / EXPORT STATUS**에 "Ready"가 있어야 하며, **STAMP ROUTE**와 **ORDER PREVIEW**에서 스탬프 수, 헤드 순서, 헤드 교체를 확인합니다. 헤드 순서와 미리보기를 맞춰 두세요(07의 **TEAM HANDOFF** 패널에 요약). 작업은 내보내기 버튼으로만 저장됩니다. 그다음 가짜 로봇으로 테스트하세요(`python tests/run_fake.py data/<file_name> real`); 새 이름으로 내보냈다면 `send_to_robot_abb.py`의 `JOB` 줄을 그 이름으로 바꾸세요. 스크립트 컴포넌트에 입력을 추가하면 GH가 **모든** 입력의 type hint를 "ghdoc Object"로 되돌립니다: 다시 **No Type Hint**로 설정하세요.

### 4.4 The other GH files / 다른 GH 파일

| File / 파일 | Role / 역할 | State / 상태 |
|---|---|---|
| `sand_design_stamping_tilt.gh` | Fallback / 대체용 | JW, 11-13 Dec: Tilt mode (centre / outer), radial order, hover height, vertical fallback; ran the three 104-stamp jobs on 11 Dec. Notes: `JW/conversations/STAMP_TILT_UPDATE_2026-12-11.md` (deleted by JW on purpose, 16 Dec (`3577f6e`); in Git at `3577f6e^`) |
| `sand_design_stamping.gh` | Reference / 참고 | 9 Dec: JW's shared-vertex fabric pattern cleaned to our style, vertical presses only; ran the first 64-stamp job. Notes: `JW/conversations/STAMP_UPDATE_2026-12-09.md` (deleted by JW on purpose, 16 Dec (`3577f6e`); in Git at `3577f6e^`) |
| `JW/sand_design_JW.gh` | Gone / 삭제됨 | JW's original fabric workflow (9 Dec); deleted by JW on purpose, 16 Dec (`3577f6e`); in Git at `3577f6e^` / JW가 16일 일부러 삭제 |
| `MY/models/gh/sand_design.gh` | **Carving backup** / **카빙 백업** | 8 Dec state, three carve components disabled (user's choice); to be revived later with what the final file learned (D4). Changes and integration notes: `JW/conversations/sand_design_changes_JW.md` (deleted by JW on purpose, 16 Dec (`3577f6e`); in Git at `3577f6e^`) |

**Carving file (8 Dec state) / 카빙 파일 (12월 8일 상태):**
```
01 BOX ─> DESIGN INPUT: Design curves (02 Grid, 02b Sine curves, or your own) ─> Curve order ─> 04 Carve stations
   ─> 03 Gradient position ─> 04 Motion values (carve) ─> 04 Curve operations ─> 05 Travel + check (carve / stamps)
   ─> 07 Job + export ─> data/<file_name>.json ─> send_to_robot_abb.py
                     └─> 06 Imprint, 06B Surface estimate, 08 Preview geometry (previews only)
```
- **EN.** Any list of curves drawn in box coordinates plugs into **Design curves**; **Curve order** sets the robot order (As drawn / Centre out / Outside in). Size classes use the **drawn** index `c`: `c % Large every == 0` → large, else `c % Medium every == 0` → medium, else small. Each work point takes the next character of its size's pattern (letters = stamps, digits = carve stations, `-` = left out). Carving runs first, then stamps; carving targets that stay in the sand use zone `Z1` (`drag_zone`). Edge margin about 40 mm (the blade reaches 25-30 mm past each curve end); 06B surface estimate is slow (5-8 s): keep it off while designing. A new carve type: a `CarveStation` subclass with `poses(index)` in the library, added to `STATIONS`, plus a free digit in Curve operations.
- **KO.** 박스 좌표로 그린 커브 목록은 **Design curves**에 연결; **Curve order**가 로봇 순서를 정함(As drawn / Centre out / Outside in). 크기 분류는 **그린 순서** 번호 `c`를 씀: `c % Large every == 0` → large, 아니면 `c % Medium every == 0` → medium, 나머지는 small. 각 작업점은 크기 패턴의 다음 문자를 받음(문자 = 스탬프, 숫자 = 카빙 스테이션, `-` = 생략). 카빙 먼저, 그다음 스탬프; 모래 속에 머무는 카빙 타깃은 zone `Z1`(`drag_zone`). 여백 약 40 mm(날이 커브 끝을 25-30 mm 넘어감); 06B 표면 추정은 느림(5-8초): 디자인 중에는 끄기. 새 카빙 종류: 라이브러리에 `poses(index)`를 가진 `CarveStation` 하위 클래스를 만들어 `STATIONS`에 추가하고, Curve operations에 빈 숫자 하나.

---

## 5. How to add or change things / 추가·변경 방법

Golden rule: **design in the box frame, change one group at a time, test, then export.**
원칙: **박스 좌표계에서 디자인하고, 한 번에 한 그룹만 바꾸고, 테스트한 뒤 내보내기.**

| I want to / 하고 싶은 것 | Do this / 방법 |
|---|---|
| **Use my own shape curves** / **직접 그린 형태 커브** | Draw them in Rhino **in box coordinates** (x 0-401, y 0-599). 02: Shape source = Curve distance; Shape curves → right-click → Set Multiple Curves. The motion curve in 03 follows unless rewired. / Rhino에서 박스 좌표로 그리고 02 Shape curves에 연결. 03의 동작 커브도 따라감 |
| Use attractor points / 어트랙터 점 | 02: Shape source = Attractors; Hexagon / Triangle attractors → Set Multiple Points / 02: 어트랙터 선택, 점 지정 |
| Move or shrink the design area / 디자인 영역 이동·축소 | 02: X/Y Start/End, Pattern edge margin |
| Change the shape mix / 형태 구성 변경 | 02: Pattern mode, On curve, Shape reach, Pattern graph, Transition centre / width |
| Deeper, shallower, more tilt / 깊이, 기울기 | 03: Left / Right min / max depth, near / far tilt, reach, graphs; Swap L / R. Hard limit: Min above floor. Measure the sand level (01)! / 03 양쪽 값; 바닥 위 최소; 모래 높이 측정 |
| Faster / 더 빠르게 | 03: Speed START / END + graph (press speed); 05: a lower hover; travel speed: `travel_speed` in `data/settings.json` |
| Another head order / 다른 헤드 순서 | 04: Stamp tool order |
| **A new head** / **새 헤드** | Model it by 3.2 (one centred head per file in `tools/single`, PS tool changer from z 0, pads at z 135) and set its model panel in 05; TOOL + TRAVEL CHECK must show all pads fitting. Another tip length or weight: tool data **on the robot first** (instructor), then `settings.json`. / 3.2대로 모델링, 05 패널 지정; 다른 길이·무게는 로봇 먼저 |
| **A new stamp motion** / **새 스탬프 동작** | (1) Library: a subclass of `Stamp` with `get_poses()`, added to `OPERATIONS`. (2) GH: Stamp operations (04) builds only `Press`, and Stamp job + export (07) refuses anything else: change both. (3) Fake robot test. / 라이브러리 클래스; GH 04와 07은 `Press`만 처리하므로 둘 다 수정; 가짜 로봇 테스트 |
| A new design value / 새 디자인 값 | A slider / panel / graph in the right numbered group, a new input on the component (then reset **all** type hints to No Type Hint), stored in the class `params()` if the robot needs it. / 번호 그룹에 슬라이더, 컴포넌트 입력(type hint 다시 설정), 필요하면 `params()` |
| Send it / 보내기 | 07: `file_name`, Export. Fake robot: `python tests/run_fake.py data/<file>.json real`. Set the sender's `JOB` line. The real robot only with the instructor, step by step (section 6). / 내보내기, 가짜 로봇, `JOB` 줄, 실제 로봇은 6장 순서대로 |

---

## 6. Running a stamping job, step by step / 스탬핑 작업 실행 순서

Always with the instructor's OK and the emergency stop in reach. **Ctrl+C does not stop the robot.**
항상 강사의 허락을 받고 비상 정지 버튼을 손 닿는 곳에 두세요. **Ctrl+C로는 로봇이 멈추지 않습니다.**

| # | EN | KO |
|---|---|---|
| 1 | **Measure the sand level** (3-5 points, box z, wall top = 0) and set it in 01 BOX. | **모래 높이 측정**(3-5곳, 박스 z, 벽 윗면 = 0)하고 01 BOX에 입력. |
| 2 | Design in GH, check the panels (4.3), set `file_name`, press Export. | GH에서 디자인, 패널 확인(4.3), `file_name` 지정, Export 누르기. |
| 3 | In `send_to_robot_abb.py`, set the `JOB` line to the file (if the name changed) and **save (Ctrl+S)**. | `send_to_robot_abb.py`의 `JOB` 줄을 그 파일로 바꾸고(이름이 바뀐 경우) **저장(Ctrl+S)**. |
| 4 | Fake robot, from `group_1` in the `mas26_t1` environment: `python tests/run_fake.py data/<file>.json real`. Must show "all N operations done" followed by "moving to the tool-change pose" (the end park), one prompt per head, and a lowest target above the floor limit. (Ignore `travel_speed_into_sand` and `largest_gap_to_target_mm` for jobs with head changes: the joint moves shift the test's pairing; see C2.) | 가짜 로봇(`group_1`, `mas26_t1` 환경): `python tests/run_fake.py data/<file>.json real`. "all N operations done"에 이어 "moving to the tool-change pose"(끝 위치로 이동), 헤드마다 안내 하나, 바닥 제한 위의 최저 타깃이어야 함. (헤드 교체가 있는 작업에서는 `travel_speed_into_sand`와 `largest_gap_to_target_mm`는 무시: 관절 이동 때문에 테스트의 짝이 어긋남; C2 참고.) |
| 5 | Docker: the active `robot_ip` line in `docker/docker-compose.yml` must be `192.168.125.1` (real). `docker compose -f docker/docker-compose.yml up -d`, then `docker ps` (ros-master, ros-bridge, abb-driver). | Docker: `docker/docker-compose.yml`의 활성 `robot_ip` 줄이 `192.168.125.1`(실제)이어야 함. `up -d` 후 `docker ps` 확인. |
| 6 | Pendant: four tasks on (`T_ROB1`, `T_CTRL`, `T_RX`, `T_TX`), PP to Main, Auto, motors on, Play. Keep the **scanner zone clear** (collaborative speed control waits while someone is in it). Wait for `RRC-Connected`. On the real robot `b_RRC_AutoIPAddress` stays **FALSE**. Light ring in use (6.2): **ASI Setting** app → Light → **Enabled off**. | 펜던트: 네 태스크 켜기, PP to Main, Auto, 모터 on, Play. **스캐너 구역을 비우기**(사람이 있으면 협동 속도 제어가 기다림). `RRC-Connected` 기다리기. 실제 로봇에서 `b_RRC_AutoIPAddress`는 **FALSE** 유지. 라이트 링 사용 시(6.2): **ASI Setting** 앱 → Light → **Enabled off**. |
| 7 | Mount the **first head** of the job (14 Dec job: hexagon; always the same holes: the models assume the heads sit turned 30° anticlockwise, seen facing the flange). | 작업의 **첫 헤드** 장착(12월 14일 작업: 육각형; 항상 같은 구멍: 모델은 플랜지를 마주 보았을 때 반시계 30° 돌아간 장착을 가정). |
| 8 | `python send_to_robot_abb.py`. Check the printout: `Target: real`, the job name, and the check line **robot vs settings.json 0.00 mm, 0.00 deg** (it stops above 1 mm / 1°). First time with a new job: type `no` (nothing moves). | `python send_to_robot_abb.py`. 출력 확인: `Target: real`, 작업 이름, 확인 줄 **0.00 mm, 0.00 deg**(1 mm / 1° 넘으면 멈춤). 새 작업은 처음에 `no` 입력(움직이지 않음). |
| 9 | Test run: `settings.json` `"lift": 150` (whole job 150 mm in the air) and `"count": N` (only the first N stamps); type `go`. Then `lift` 50, then `lift` 0. **Set both back to 0** for the real job. | 테스트: `settings.json`의 `"lift": 150`(전체 작업을 150 mm 위에서), `"count": N`(처음 N개만); `go`. 그다음 `lift` 50, `lift` 0. 실제 작업 전 **둘 다 0으로**. |
| 10 | **Head change:** after the last stamp of a head the robot lifts to 150 mm above the wall top, makes a joint move to the change pose **[135, 10, 10, 0, −20, 0]** (beside the left wall, flange horizontal, about 5-8 s), and asks: "Tool change: mount the rhombus stamp, step away, then type go". Change the head, step out of the cell, type `go`. Anything else stops the run (nothing for the next head is sent). | **헤드 교체:** 한 헤드의 마지막 스탬프 후 로봇이 벽 윗면 위 150 mm로 올라가고, 교체 자세 **[135, 10, 10, 0, −20, 0]**(왼쪽 벽 옆, 플랜지 수평, 약 5-8초)로 관절 이동한 뒤 묻습니다: "Tool change: mount the rhombus stamp, step away, then type go". 헤드를 바꾸고 셀 밖으로 나온 뒤 `go`. 다른 입력은 실행을 멈춤. |
| 11 | **End of the job:** after the last stamp the robot lifts to 150 mm above the wall top and makes the same joint move to the change pose (also after a test run with `lift` / `count`); the ring turns green once it is there. Take the last head off there. After a stop (`no`, Ctrl+C, error) it does **not** park: it stays where it stopped. The log is `data/log/runs/run_<date>_<time>_real.csv` (in Git: commit it). Note sand level, photos, imprint depths, stops (8B) and pass the log on for the day log. | **작업 끝:** 마지막 스탬프 후 로봇이 벽 윗면 위 150 mm로 올라가 같은 관절 이동으로 교체 자세에 갑니다(`lift` / `count` 테스트 후에도); 도착하면 링이 초록으로 바뀝니다. 마지막 헤드는 거기서 떼세요. 정지(`no`, Ctrl+C, 오류) 후에는 이동하지 **않고** 멈춘 자리에 있습니다. 로그는 `data/log/runs/run_<날짜>_<시간>_real.csv`(Git에 포함: 커밋하기). 모래 높이, 사진, 자국 깊이, 정지 기록(8B) 후 로그 전달. |
| 12 | Stop: no move running → Stop on the pendant, Manual, motors off → `docker compose -f docker/docker-compose.yml down`. If the light ring was used: **ASI Setting** → Light → **Enabled on** again (the robot's status colours come back). | 종료: 움직임 없음 확인 → 펜던트 Stop, Manual, 모터 off → `docker compose ... down`. 라이트 링을 썼다면: **ASI Setting** → Light → **Enabled on**으로 되돌리기(로봇 상태 색이 돌아옴). |

**RobotStudio instead of the real robot / 실제 로봇 대신 RobotStudio:** `robot_ip` → `host.docker.internal` and `up -d`; in the virtual controller `b_RRC_AutoIPAddress` TRUE and `ISH_b_FunctionalityIsUsed := FALSE` (**virtual only**; on the real PoWa the speed control routine stays on). The sender prints `Target: robotstudio` and names the log `_robotstudio`.
`robot_ip` → `host.docker.internal` 후 `up -d`; 가상 컨트롤러에서 `b_RRC_AutoIPAddress` TRUE, `ISH_b_FunctionalityIsUsed := FALSE`(**가상에서만**; 실제 PoWa에서는 속도 제어 루틴을 켜 둠). 송신기는 `Target: robotstudio`를 출력하고 로그 이름에 `_robotstudio`를 붙입니다.

### 6.1 RRC stays at "Main", never "RRC-Connected" / RRC가 "Main"에서 멈추고 "RRC-Connected"가 안 될 때

**EN.** `RRC Main` means RRC runs on the controller and waits. `RRC-Connected` appears only when the `abb-driver` Docker container on the laptop reaches the controller on ports 30101 / 30201 (no Python script needed). So the cause is almost always on the laptop / network side, or the address RRC listens on. Nothing below moves the robot.
**KO.** `RRC Main`은 RRC가 컨트롤러에서 실행 중이며 기다린다는 뜻입니다. `RRC-Connected`는 노트북의 `abb-driver` Docker 컨테이너가 포트 30101 / 30201로 컨트롤러에 연결될 때만 나타납니다(Python 스크립트는 필요 없음). 따라서 원인은 거의 항상 노트북 / 네트워크 쪽이거나 RRC가 듣는 주소입니다. 아래 항목은 로봇을 움직이지 않습니다.

| # | Cause / 원인 | Check / 확인 | Fix / 해결 |
|---|---|---|---|
| 1 | Docker not running, or `abb-driver` gave up / exited / Docker가 안 돌거나 `abb-driver`가 포기·종료 | `docker ps` (ros-master, ros-bridge, abb-driver); `docker logs abb-driver` shows `Cannot connect ... 30101` | `docker compose -f docker/docker-compose.yml up -d`; with RRC at Main: `docker restart abb-driver` |
| 2 | Wrong `robot_ip` (still `host.docker.internal` from RobotStudio), or the file was edited without `up -d` again / 잘못된 `robot_ip` 또는 수정 후 `up -d` 안 함 | `docker inspect abb-driver --format "{{.Config.Cmd}}"` must show `robot_ip:=192.168.125.1` | Fix the active line in `docker/docker-compose.yml` (only one without `#`), `up -d` |
| 3 | Network: cable not in the service / management port, laptop not in `192.168.125.x`, Wi-Fi / VPN on the same range, firewall / 네트워크: 케이블, 주소, Wi-Fi / VPN, 방화벽 | `ping 192.168.125.1` | Right port, wired only, VPN off |
| 4 | RRC listens on another address: `b_RRC_AutoIPAddress` left TRUE (e.g. the RobotStudio backup was restored onto the real robot) / RRC가 다른 주소 사용 | Event Log: `Actual IP Address:` must be `192.168.125.1` | Instructor: `T_CTRL` → `RRC_Config_Ctrl`: `b_RRC_AutoIPAddress` FALSE, `st_RRC_IP_AddressMan` `"192.168.125.1"`, PP to Main, Play |
| 5 | Tasks selected but not running, or `T_ROB1` waiting in the collaborative speed control START routine (someone in the scanner zone) / 태스크가 선택만 되고 실행 안 됨, 또는 스캐너 구역에 사람 | Each of the four tasks shows Running, not Stopped | PP to Main for all four, Auto, motors on, Play; clear the scanner zone |
| 6 | Another client holds the connection (another laptop's Docker, old containers) / 다른 클라이언트가 연결 중 | Ask who else is connected | `docker compose ... down` there, then restart RRC (PP to Main, Play) |
| 7 | Not waited long enough: ports open a few seconds after `RRC Main` / 충분히 기다리지 않음 | – | Wait about 30 s before changing anything |

Check order / 확인 순서: Event Log IP → `ping` → `docker ps` → `docker inspect` → `docker logs abb-driver` → `docker restart abb-driver`. More: guide A3-A5 and A8 (written for the GoFa; the address and ports are the same on the PoWa). Not tested here; collected from the compose file, the guide and earlier sessions.
더 보기: 가이드 A3-A5, A8(GoFa 기준이지만 주소와 포트는 PoWa에서도 같음). 여기서 테스트하지 않음; compose 파일, 가이드, 이전 세션에서 정리.

### 6.2 Light ring / 라이트 링

**EN.** With `"enabled": true` in the `lights` block of `data/settings.json`, the sender shows the job on the light ring at the flange (10 LEDs, signals `PoWaAsiLed1RGB` to `PoWaAsiLed10RGB`). The robot normally paints its own status colours into the same LEDs at every move, so its light control must be **off** during the job (pendant: **ASI Setting** app → Light → **Enabled off**) and **on** again afterwards. While it is off the ring shows **no robot status** (no red for errors, no yellow for collaborative running): tell people in the cell. Tested on the real PoWa, 11 Dec.
**KO.** `data/settings.json`의 `lights` 블록에서 `"enabled": true`이면 송신기가 플랜지의 라이트 링(LED 10개, 신호 `PoWaAsiLed1RGB` ~ `PoWaAsiLed10RGB`)에 작업 상태를 표시합니다. 로봇은 평소 움직일 때마다 같은 LED에 자체 상태 색을 칠하므로, 작업 중에는 로봇의 라이트 제어를 **끄고**(펜던트: **ASI Setting** 앱 → Light → **Enabled off**) 작업 후 다시 **켜야** 합니다. 꺼져 있는 동안 링은 **로봇 상태를 보여 주지 않습니다**(오류 빨강, 협동 운전 노랑 없음): 셀 안의 사람들에게 알리세요. 12월 11일 실제 PoWa에서 테스트.

| Ring / 링 | Means / 의미 |
|---|---|
| Red → orange → yellow → green, in 10 steps | Progress of the current head: red = start, green = last stamp / 현재 헤드 진행: 빨강 = 시작, 초록 = 마지막 스탬프 |
| Steady orange | Lifting, or moving to / from the tool-change pose / 들어 올리거나 툴 교체 자세로 이동 중 |
| Blinking orange | Waiting at the tool-change pose: change the head, step away, type `go` / 툴 교체 자세에서 대기: 헤드 교체, 물러난 뒤 `go` |
| Green at the end | Job done and parked at the tool-change pose, or stopped (`no`, Ctrl+C, error) / 작업 완료 후 툴 교체 자세에 도착, 또는 정지(`no`, Ctrl+C, 오류) |

- **EN.** Colours are whole numbers 0xBBGGRR (blue byte first): red 255, green 65280, orange 20735. RRC sends them as a RAPID `num`, so each must be at most 8388608 (blue at most 127), else RAPID stops with "illegal value in argument value"; the sender checks this before connecting. `enabled: false` = no light commands at all. Code: `src/abb_lights.py`.
- **KO.** 색은 0xBBGGRR 정수(파랑 바이트가 먼저): 빨강 255, 초록 65280, 주황 20735. RRC가 RAPID `num`으로 보내므로 각 값은 8388608 이하(파랑 127 이하)여야 하며, 넘으면 RAPID가 "illegal value in argument value"로 멈춥니다; 송신기가 연결 전에 확인합니다. `enabled: false` = 라이트 명령 없음. 코드: `src/abb_lights.py`.

---

## 7. Current numbers / 현재 값

| Item / 항목 | Value / 값 | Source / 출처 |
|---|---|---|
| Robot | ABB PoWa CRB 1920-20/1.67, RobotWare 8.2.1, RRC v1.1.0, collaborative speed control (max 250 mm/s) | instructor / 강사 |
| `ob_MAS_Sandbox` | [344.36, 866.16, 711.53], q [0.709399146, 0.004575412, −0.003168727, 0.704784986] (box turned about 89.6° in the base) | **RobotStudio** station, taught again on 11 Dec (about 3.4 mm lower than 9 Dec); same numbers loaded on the real robot, real runs on 11 and 14 Dec OK; **corner check on the real PoWa good, 14 Dec** (user) |
| Box (in `ob_MAS_Sandbox`) | inside 401 × 599 mm, wall top z 0, floor z −73 | measured / 측정 |
| `t_Stamp` (all heads) | [−0.0005, −0.0002, 135], q [1, 0, 0, 0] (not turned) | **RobotStudio** (from the head models); runs fine on the real robot; pendant +X check per head good, 14 Dec (user) |
| Load | 1 kg at [0, 0, 48.7] in `settings.json` and in `MAS_Sand_Scoop_real_new.modx`; kept on purpose (11 Dec): heads printed at 25 % infill, PS tool changer included in the models | **not weighed** / **무게 미측정**; weigh only if the heads change |
| `tool_changer` | 0 (heads bolt straight onto the flange) | – |
| Sand level | −30 in the current job (JW; ran 14 Dec 13:52-15:30); −25 in the 14 Dec 09:24 job and in the 11 and 13 Dec runs, −32 on 9 Dec, −35 on the GoFa box (7 Dec) | GH slider; **measurement not recorded** |
| Run options | travel 150 mm/s, Z20; press 20 mm/s; accel **30 %** (RobotStudio rehearsal used 50 %); max 250 mm/s; turn ≤ 45°/s; `lift` 0, `count` 0; `swap_z` 150; `swap_joints` [135, 10, 10, 0, −20, 0] | `settings.json` |
| Head turns in GH | hexagon 0°, rhombus −90°, triangle −60° (`6leg` / `4leg` / `3leg_stamp`) | **In memory**, GH TOOL + TRAVEL CHECK panel, 14 Dec |
| Time, 14 Dec job | 28.7 min planned, 29.9 min of moves, 31:21 log span (start prompt and two head changes about 1.5 min); per stamp: hexagon 11.9 s, rhombus 12.7 s, triangle 14.3 s | **Real robot**, `data/log/data/runs_summary.csv` |

---

## 8. Open items / 미결 항목

### 8A. Before the next real run / 다음 실제 실행 전

**EN.** A3, A5, A7 and A8 were done on the real PoWa on 14 Dec (user; see 8E). Still open:
**KO.** A3, A5, A7, A8은 12월 14일 실제 PoWa에서 완료(사용자; 8E 참고). 남은 항목:

| # | Item / 항목 | Who / 누구 | How / 방법 |
|---|---|---|---|
| A4 | **Save the real controller's `MAS_Sand_Scoop` module** (RobotStudio → One Click Connect → check it is the **real** controller, not the virtual one → RAPID → `T_ROB1` → `MAS_Sand_Scoop` → Save Module As) under a new name, e.g. `robotstudio/backup/MAS_Sand_Scoop_powa_real.modx`, so we know everything that is really stored (loads, other tool data). `MAS_Sand_Scoop_real_new.modx` is the module from the **virtual** PoWa (9 / 11 Dec), not a save from the real controller. Already known: the sender's check before `go` found the real robot's `t_Stamp` and box frame equal to `settings.json` (within 1 mm / 1°) on every run. / 실제 컨트롤러 모듈을 새 이름으로 저장; `_real_new`는 가상 PoWa 모듈. | user | guide A10 (no write access needed) |
| A9 | **Measure the sand level before the next real run** (section 6, step 1: 3-5 points, box z, wall top = 0). The current job (`data/out_stamping_gradient.json`, `8812c05`) assumes Z −30. If the reading differs: level the sand to −30, or set the sand slider in 01 BOX to the reading, export again and rerun the fake robot. Write the reading in `data/log/project_log.md`. / 다음 실제 실행 전 모래 높이 측정(6장 1단계). 현재 작업은 Z −30 가정; 다르면 모래를 −30으로 고르거나 01 BOX 슬라이더를 측정값으로 바꾸고 다시 내보내기 + 가짜 로봇. 측정값은 `data/log/project_log.md`에. | user | section 6, step 1 |

### 8B. To record (presentation data) / 기록할 것(발표 자료)

| # | Item / 항목 | Where to put it / 위치 |
|---|---|---|
| B1 | Measurements only the team can make, per real run: sand level and how it was levelled (9, 11, 14 Dec), accel and pendant speed override (11, 14 Dec; see C1), imprint depths at a few marked stamps vs the design and photos (9, 11, 14 Dec; also the concrete cast, if made), head-change times (9, 11 Dec), why the 14 Dec 09:29 air test ended at stamp 3, how the 11 Dec box frame was made, and the corner-check readings of 14 Dec / 팀만 할 수 있는 측정: 모래 높이, 가속과 속도 오버라이드, 자국 깊이와 사진, 헤드 교체 시간, 14일 공중 테스트 중단 이유, 11일 박스 좌표계, 14일 코너 체크 값 | `data/log/project_log.md`, the "To fill in" table of each day |

### 8C. Code and files (propose → the person edits) / 코드와 파일(제안 → 사람이 수정)

| # | Item / 항목 |
|---|---|
| C2 | `tests/run_fake.py`: its summary pairs the recorded moves with the job's targets one by one, in order. The lift and joint moves of a head change (and now the end park) are extra moves, so after the first head change the pairs are shifted: `travel_speed_into_sand` and `largest_gap_to_target_mm` then show false alarms (20 and 242.5 mm for the current job). The robot is not affected; only the fake-robot report is. Fix: skip moves that are not job targets. Deferred until asked. / 가짜 로봇 요약의 짝 맞춤 오류(헤드 교체 이동 때문); 로봇에는 영향 없음; 요청 시 수정. |
| C8 | GH canvas tidy-up in `sand_design_final.gh`, cosmetic only: the MODELS panel (05) shows a literal `<br>` (an HTML line break typed into the panel text); an ungrouped panel reading `300~599.0` and a loose `Data` parameter (645 items, the robot target planes) sit outside any group, probably left from testing. Delete them or put them into their group. / GH 정리(표시만): MODELS 패널의 `<br>`, 그룹 밖의 패널과 `Data` 파라미터. |

### 8D. Later / 나중에

| # | Item / 항목 |
|---|---|
| D1 | Carving on the PoWa: **paused until the owner's call.** `t_Carve` / `t_Carve45` exist only as GoFa / RobotStudio numbers; the old 4-hole tools hold on 2 bolts only (instructor), and `t_Carve45`'s turn needs a pendant check (`MY/models/gh/sand_design.gh`, three carve components disabled). / 카빙: 담당자 결정 때까지 보류. |
| D3 | Ideas from 8-9 Dec, not built: (a) **point Z as stamp depth**: design points whose height sets each stamp's depth (the final file sets depth from the curve distance instead); (b) **sand level group**: a separate red input group for the measured sand level (now the slider in 01 BOX); (c) **other stamp motions** with the new heads (`Rock`, `PressShift`, `Twist`, `PlateRock` are in the library, but GH 04 builds only `Press` and 07 refuses anything else, section 5). / 만들지 않은 아이디어: 점 Z 깊이, 모래 높이 그룹, 다른 스탬프 동작. |
| D4 | Merge the parallel GH files: **tabled until the owner says so.** `sand_design_final.gh` replaces the stamping and tilt files; the carving backup `MY/models/gh/sand_design.gh` stays separate. / 담당자 지시 때까지 보류. |
| D5 | Laser scanning (Baumer OADM 13U6475/S35A on the flange connector C1, pin 6 analog input) for the sand level and imprint depths: **tabled until the owner says so** (shelved 11 Dec). Plan: `data/conversations/conversation_03.md`. / 레이저 스캔: 담당자 지시 때까지 보류. |

### 8E. Closed / 종료된 항목

| # | Item / 항목 | Closed / 종료 |
|---|---|---|
| A1 | Stray `bs` line in `send_to_robot_abb.py` deleted / 잘못된 `bs` 줄 삭제 | 10 Dec |
| A2 | `out_stamps_1/2.json` kept in `data/`, never run; the current job is overwritten under the same name, old versions in Git / 보관, 실행 금지 | decided 10 Dec |
| A3 | Corner check on the real PoWa with `t_Stamp` in `ob_MAS_Sandbox`: good (readings to be recorded, B1) / 실제 PoWa 코너 체크: 양호 | 14 Dec, user |
| A5 | Pendant +X check per head: good / 헤드별 +X 확인: 양호 | 14 Dec, user |
| A6 | Head weights: `t_Stamp` keeps 1 kg at [0, 0, 48.7]; weigh only if the heads change (robot first, then `settings.json`) / 1 kg 유지 | decided 11 Dec |
| A7 | Real controller: `b_RRC_AutoIPAddress` FALSE, `ISH_b_FunctionalityIsUsed` TRUE confirmed. Still never restore the RobotStudio backup onto the real robot. / 실제 설정 확인; RobotStudio 백업 복원 금지는 계속 | 14 Dec, user |
| A8 | End park at the tool-change pose watched on the real PoWa: good (run from another computer; its run logs are in Git since 16 Dec: `data/log/runs/` tracked from `13686b7`, logs pushed in `3577f6e`) / 끝 위치 이동 실제 확인: 양호(다른 컴퓨터에서 실행, 로그는 16일부터 Git에 있음) | 14 Dec, user |
| B2 | Tilt direction in the 14 Dec imprint matches the design (MOTION panel: Left +, Right − = up-right) / 기울기 방향이 디자인과 일치 | 14 Dec, user |
| B3 | RobotStudio rehearsal items of 9 Dec: not needed; the tool-change pose and the jobs were checked on the real robot and passed / 실제 로봇에서 확인되어 불필요 | 14 Dec, user |
| C1 | Speed ratio 1.27 (11 Dec) vs 1.04 (14 Dec): the difference is only in the press moves; accel 30 % on both days, pendant speed override mostly 100 % (user), so the likely cause is the collaborative speed control slowing the robot while someone was in the scanner zone. No code change. The run logs (16 Dec) show the same job at different speeds on the same day (11 Dec 12:34 1.05× → 14:50 / 16:25 1.24 / 1.27×; 13 Dec 14:25 1.26× → from 15:40 1.04×); the only settings change in between (`t_Stamp` load 0.8 → 1 kg) is never sent by the sender, so the cause is outside the code. / 속도 비율 차이는 누르기 이동뿐; 코드 변경 없음; 로그: 같은 날 같은 작업도 속도가 다름 → 원인은 코드 밖 | 14 Dec |
| C3 | Sender comments cleaned / 송신기 주석 정리 | 10 Dec |
| C4 | Outdated `t_Stamp` `_note` deleted / 오래된 노트 삭제 | 10 Dec |
| C5 | `CLAUDE.md` / `AGENTS.md` name `sand_design_final.gh` / AI 규칙 파일 갱신 | 14 Dec |
| C6 | `abb_robot_guide_and_progress.md` updated for both GoFa and PoWa (new B0, B8, Part A, PoWa pitfalls in C2) / 가이드를 두 로봇에 맞게 갱신 | 14 Dec |
| C7 | Backup files (`*.3dmbak`, `*.satbak`, `*.stpbak`, `*.rhl`; 38 on 14 Dec) stay tracked in Git as an archive / 백업 파일은 아카이브로 Git에 유지 | decided 14 Dec |
| D2 | Final heads: `3leg_stamp`, `4leg_stamp`, `6leg_stamp` (`tools/single`); `stamp_1`-`stamp_6` are not used / 최종 헤드 확정 | decided 14 Dec |
| – | End park at the tool-change pose built into the sender (fake robot, 8 cases) / 끝 위치 이동 추가 | 14 Dec |
| – | `Handover.md` and `progress_debrief.md` merged into this file / 두 문서 통합 | 14 Dec |

---

## 9. Rules and code style / 규칙과 코드 스타일

### 9.1 Rules for people and AIs / 사람과 AI를 위한 규칙

**EN.** Claude Code reads `CLAUDE.md`, Codex reads `AGENTS.md`; both hold the same strict rules. In short:
- **The robot is the master:** numbers go onto the robot first, then into `settings.json`. Never invent them.
- **The AI proposes, the person edits.** The AI shows tested code and exactly where it goes; the teammate makes the change. The AI writes a new file only when asked (the day log in `data/log/` is one: Claude keeps it at the user's request).
- **Never** send anything to the real robot from an AI session, never change `JW/`.
- **Test on the fake robot before every real run**, and say what was tested and where (real robot / RobotStudio / fake robot / in memory).

**KO.** Claude Code는 `CLAUDE.md`를, Codex는 `AGENTS.md`를 읽습니다. 두 파일에 같은 엄격한 규칙이 있습니다. 요약:
- **로봇이 기준:** 숫자는 로봇에 먼저, 그다음 `settings.json`에. 만들어 내지 않기.
- **AI는 제안하고, 사람이 수정합니다.** AI는 테스트한 코드와 정확한 위치를 보여 주고, 팀원이 직접 수정합니다. AI는 요청받았을 때만 새 파일을 만듭니다(`data/log/`의 일별 기록이 그 예: 사용자 요청으로 Claude가 관리).
- AI 세션에서 실제 로봇에 **절대** 아무것도 보내지 않고, `JW/`를 바꾸지 않습니다.
- **실제 실행 전 가짜 로봇으로 테스트**하고, 무엇을 어디서 테스트했는지 밝힙니다(실제 로봇 / RobotStudio / 가짜 로봇 / 메모리).

### 9.2 Style rules / 스타일 규칙

How to propose a change: `.claude/rules/code-style.md`. / 변경 제안 방법: `.claude/rules/code-style.md`.

**EN.** The style follows the reference scripts in `MY/ref_scripts/` (`sample_gh_1.gh`, `send_to_robot_test.py`).
1. **GH components: plain scripts**, no `Script_Instance` class; inputs are used by name, outputs are assigned variables. A function only when it is used more than once (under `# DEFINITIONS` at the top).
2. **Annotation:** numbered sections (`# 1. ...`) and **one short comment per step saying what it is for**. No long docstrings, no header blocks listing inputs.
3. **Lean:** few lines; checks only where a wrong value could really cause harm (robot safety, bounds, angles, Rhino hanging).
4. **Every design value is an external slider, panel, value list or Graph Mapper**, never hard-coded; English labels with units, e.g. `Depth [mm]`. Fixed non-design limits (computation limits, display colours) are named constants at the top.
5. New inputs: **No Type Hint**, the right access (item / list / tree), faint wires, objects in the right numbered group.
6. Choose behaviour by **operation type**, never by a tool-data name.
7. Shared code goes in `src/sand_operation_abb.py` (one class per motion, `to_dict` / `from_dict`); GH components load it from `src/` next to the GH file and drop it from memory first (`sys.modules.pop("sand_operation_abb", None)`).
8. Trees: `ghpythonlib.treehelpers`, or `[list(b) for b in tree.Branches]` when path depths differ. f-strings.
9. **Change procedure:** record the current outputs → draft → compare old and new on the live inputs (through to the export and the fake robot) → paste → check the live outputs.

**KO.** 스타일은 `MY/ref_scripts/`의 참고 스크립트(`sample_gh_1.gh`, `send_to_robot_test.py`)를 따릅니다.
1. **GH 컴포넌트는 단순 스크립트**: `Script_Instance` 클래스 없음; 입력은 이름으로, 출력은 변수에 대입. 함수는 두 번 이상 쓸 때만(맨 위 `# DEFINITIONS` 아래).
2. **주석:** 번호 섹션(`# 1. ...`)과 **각 단계마다 목적을 말하는 짧은 주석 한 줄**. 긴 docstring이나 입력 목록 헤더 없음.
3. **간결하게:** 적은 줄 수; 검사는 잘못된 값이 실제로 해를 끼칠 곳(로봇 안전, 범위, 각도, Rhino 멈춤)에만.
4. **모든 디자인 값은 외부 슬라이더, 패널, 값 목록, Graph Mapper**; 영어 라벨과 단위, 예: `Depth [mm]`. 고정된 비디자인 한계값(계산 한계, 표시 색)은 맨 위의 이름 있는 상수.
5. 새 입력: **No Type Hint**, 올바른 access(item / list / tree), faint 와이어, 맞는 번호 그룹.
6. 동작은 툴 데이터 이름이 아니라 **작업 종류**로 선택.
7. 공유 코드는 `src/sand_operation_abb.py`에(동작마다 클래스 하나, `to_dict` / `from_dict`); GH 컴포넌트는 GH 파일 옆 `src/`에서 불러오고 먼저 메모리에서 제거(`sys.modules.pop(...)`).
8. 트리: `ghpythonlib.treehelpers`, 또는 경로 깊이가 다를 때 `[list(b) for b in tree.Branches]`. f-string.
9. **변경 절차:** 현재 출력 기록 → 초안 → 실시간 입력으로 이전/새 비교(내보내기와 가짜 로봇까지) → 붙여 넣기 → 실시간 출력 확인.

---

## 10. History by day / 날짜별 기록

Detail: `data/log/project_log.md` (day log, tests, runs, metrics), the session records `data/conversations/conversation_01.md`-`conversation_04.md`, the guide `data/conversations/abb_robot_guide_and_progress.md` (Part C: decisions, pitfalls, log to 8 Dec), and `data/log/data/runs_summary.csv` (every robot run).
자세한 내용: `data/log/project_log.md`(일별 기록, 테스트, 실행, 지표), 세션 기록 `conversation_01.md`-`conversation_04.md`, 가이드(Part C: 결정, 주의점, 12월 8일까지의 기록), `data/log/data/runs_summary.csv`(모든 로봇 실행).

| Day / 날짜 | EN | KO | Ran on / 실행 |
|---|---|---|---|
| 30 Nov - 1 Dec | Setup: course files, compas_rrc, teammates' GH and scripts copied in | 설정: 수업 파일, compas_rrc, 팀원 GH와 스크립트 | – |
| 2 Dec | First ABB sender, `settings.json`, dragging; force sensing researched | 첫 ABB 송신기, `settings.json`, 드래깅; 힘 센싱 조사 | fake robot |
| 3 Dec | Force test (all readings zero, paused); RobotStudio pack; box frame; **first real moves** (air test, back within 0.02 mm) | 힘 테스트(모두 0, 보류); RobotStudio; 박스 좌표계; **첫 실제 이동** | real GoFa, RobotStudio |
| 4 Dec | `sand_design.gh`, motion library, JW's stamp and carving work merged | `sand_design.gh`, 동작 라이브러리, JW 스탬프·카빙 통합 | fake robot |
| 5 Dec | **Lean rewrite** (Stage 9): one design output, one class per motion, new sender, fake robot; Python 6,099 → 767 lines; shovel and force dropped | **간결한 재작성**: Python 6,099 → 767줄; 삽과 힘 센싱 제외 | fake robot |
| 6 Dec | `lift` / `count` test runs, Zimmer tool changer 39 mm, same blade direction, DESIGN INPUT; Row shift 0 against joint-6 wind-up | 테스트 실행 옵션, 툴 체인저 39 mm, 날 방향, DESIGN INPUT; 6축 감김 방지 | RobotStudio, fake robot |
| 7 Dec | **First carving in the sand**: 7 runs, 1.12-1.50× planned; sand Z −35; stored-tool check; tool-change stop; 45° slicers (`t_Carve45`) | **첫 모래 카빙**: 7회, 계획의 1.12-1.50배; 모래 Z −35; 툴 교체 정지; 45° 슬라이서 | real GoFa, RobotStudio |
| 8 Dec | `t_Carve45` stored; Curve order; job 3 `data/out_operations_3.json` (carving + 200 Rock stamps, RobotStudio 2.47× planned); **move to the PoWa CRB 1920**; focus on point stamping; day log started | `t_Carve45` 저장; Curve order; 작업 3; **PoWa로 이동**; 점 스탬핑 방향; 일별 기록 시작 | real GoFa, RobotStudio |
| 9 Dec | JW's fabric workflow adopted (`sand_design_stamping.gh`); PS heads; head turns fitted to the pattern; one sender with a tool-change pose; RobotStudio rehearsal 1.09×; **first real stamping** `data/out_stamps_3.json`: 64 stamps, three heads, 1.37× planned | JW 워크플로 채택; 헤드 회전; 송신기 하나; RobotStudio 1.09배; **첫 실제 스탬핑**: 64개, 1.37배 | real PoWa, RobotStudio |
| 10-11 Dec | New box frame; JW's tilt file (hover height, tilt, vertical fallback); heads `3/4/6leg_stamp` with the PS tool changer; **three full 104-stamp jobs** (1.05× / 1.24× / 1.27×); light ring; sender split into `src/abb_*.py`; laser scanner planned and shelved; housekeeping into `MY/models`, `data/backups` | 새 박스 좌표계; 틸트 파일; 새 헤드; **104개 작업 3회**; 라이트 링; 송신기 분리; 스캐너 보류; 정리 | real PoWa, fake robot |
| 12 Dec | Decisions: tilt file main, shovel TCPs and air test retired, carving kept for later (no commits) | 결정: 틸트 파일 주 파일, 삽 TCP와 에어 테스트 폐기, 카빙은 나중에 | – |
| 13 Dec | Back-end clean-up (P1-P5): `log_metrics.py` runs again, `settings.json` trimmed, `t_Stamp` load 1 kg at [0, 0, 48.7]; Handover for the tilt file; **real PoWa (other computer): seven runs of a 104-stamp job** (air test 13:49, part run 14:05, five full runs 14:25-17:55, 1.26× then 1.04×), photo runs and fabric tests | 백엔드 정리; `t_Stamp` 하중 1 kg; **실제 PoWa: 104개 작업 7회**(사진, 패브릭 테스트) | real PoWa, fake robot |
| 14 Dec | JW's **`sand_design_final.gh`** becomes the master; **six full 129-stamp runs in the sand** (1.04-1.05× planned; 13:52, 14:29, 15:30 = the current job); end park at the tool-change pose; this merged handover; afternoon: corner check, +X check per head, RRC settings, end park watched (all good) | **`sand_design_final.gh`** 주 파일; **129개 작업 6회**(1.04-1.05배; 13:52, 14:29, 15:30 = 현재 작업); 끝 위치 이동; 문서 통합; 오후: 코너 체크, +X 확인, RRC 설정, 끝 위치 이동 확인(모두 양호) | real PoWa, fake robot |
| 16 Dec | Broken merged job replaced by JW's export (`8812c05`: sand Z −30, depth 12.5-25 mm, same 129 stamps); updated GH read: equals the job; the other computer's 54 run logs in Git: JW's job had already run three times on 14 Dec | 깨진 작업을 JW의 내보내기로 교체(모래 Z −30, 깊이 12.5-25 mm); 갱신된 GH 확인: 작업과 일치; 다른 컴퓨터의 로그 54개 Git에: JW 작업은 14일 이미 3회 실행 | fake robot |
