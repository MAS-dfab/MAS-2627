# Handover / 인수인계 — Group 1, Robotic Sandscapes: stamping on the ABB PoWa CRB 1920

State: 9 December 2026, evening, after commit `936e912` and the **first real stamping run** (64 stamps, three heads, 15:11); 10 December: RRC troubleshooting (4.1) and who works on what (section 1) added. 11 December: light ring (4.2) and the sender's helper files (section 2) added. 14 December: master GH file `sand_design_final.gh`, GH freeze lifted (sections 1, 2), section 3 rewritten for it, sections 5 and 6 brought up to date. Paths start from `07_RoboticSandscapes/student_work/group_1/`.
기준: 2026년 12월 9일 저녁, 커밋 `936e912`와 **첫 실제 스탬핑 실행**(스탬프 64개, 헤드 3개, 15:11) 이후; 12월 10일: RRC 문제 해결(4.1)과 역할 분담(1장) 추가. 12월 11일: 라이트 링(4.2)과 송신기 보조 파일(2장) 추가. 12월 14일: 주 GH 파일 `sand_design_final.gh`, GH 동결 해제(1, 2장), 3장을 새 파일 기준으로 다시 씀, 5장과 6장 갱신. 모든 경로는 `07_RoboticSandscapes/student_work/group_1/` 기준입니다.

This file is for teammates who **use** the files: design a stamp pattern, export it, and run it on the robot. Background and history: `MY/conversations/progress_debrief.md`; day log: `MY/log/project_log.md`.
이 파일은 파일을 **사용하는** 팀원을 위한 것입니다: 스탬프 패턴 디자인, 내보내기, 로봇 실행. 배경과 기록: `MY/conversations/progress_debrief.md`; 일별 기록: `MY/log/project_log.md`.

**How sure is each statement? / 확실성 표시:** **Real robot** (on the PoWa) · **RobotStudio** (simulation / 시뮬레이션) · **Fake robot** (`tests/run_fake.py`, records commands only / 명령만 기록) · **In memory** (calculated / 계산).

---

## 0. Fix this first / 먼저 고칠 것

**EN.** Nothing at the moment. The stray `bs` line in `send_to_robot_abb.py` (commit `936e912`) was deleted on 10 Dec; the sender and `MY/log/scripts/log_metrics.py` run again (fake robot).
**KO.** 현재 없음. `send_to_robot_abb.py`의 잘못 들어간 `bs` 줄(커밋 `936e912`)은 12월 10일에 삭제되었고, 송신기와 `MY/log/scripts/log_metrics.py`가 다시 실행됩니다(가짜 로봇).

---

## 1. In short / 요약

**EN.**
- **The stamping workflow works on the real robot.** On 9 Dec the full job `data/out_stamps_3.json` ran on the PoWa: 64 Press stamps with three heads (6 hexagon, 12 rhombus, 46 triangle), two head changes at the tool-change pose, all 320 logged targets equal to the job file (**Real robot**).
- **Main files:** `sand_design_final.gh` (design; `sand_design_stamping_tilt.gh` is the fallback, `sand_design_stamping.gh` reference only), `send_to_robot_abb.py` (the one sender, also for head changes), `data/settings.json` (robot numbers), `src/sand_operation_abb.py` (motion library), heads in `tools/single/`.
- **The robot numbers are RobotStudio's.** The box frame and `t_Stamp` in `settings.json` and on the real controller come from the RobotStudio station. A corner check on the real PoWa has not been done (the user accepted this risk). The first real run went well, but **do the open items in section 6A before relying on positions to the millimetre.**
- Carving is paused. The carving file is kept as a backup in `MY/models/gh/sand_design.gh`.
- **Who works on what (from 14 Dec):** the GH freeze of 10-13 Dec is lifted until the file owner announces it again, so `sand_design_final.gh` may be changed. The owner also works on the **back end**: everything after the GH has written the JSON (`send_to_robot_abb.py`, `data/settings.json`, `tests/`) and the motion library `src/sand_operation_abb.py`. Note: the GH components also load `src/sand_operation_abb.py`, so library changes reach the GH at its next solve. Keep class names, `params` and `to_dict` / `from_dict` compatible, and test every library change on an existing export (`out_stamping_gradient.json`) with the fake robot.

**KO.**
- **스탬핑 워크플로가 실제 로봇에서 작동합니다.** 12월 9일 전체 작업 `data/out_stamps_3.json`이 PoWa에서 실행되었습니다: 헤드 3개로 Press 스탬프 64개(육각형 6, 마름모 12, 삼각형 46), 툴 교체 자세에서 헤드 교체 2회, 기록된 타깃 320개 모두 작업 파일과 일치(**실제 로봇**).
- **주요 파일:** `sand_design_final.gh`(디자인; `sand_design_stamping_tilt.gh`는 대체용, `sand_design_stamping.gh`는 참고만), `send_to_robot_abb.py`(헤드 교체까지 하는 하나뿐인 송신기), `data/settings.json`(로봇 숫자), `src/sand_operation_abb.py`(동작 라이브러리), 헤드는 `tools/single/`.
- **로봇 숫자는 RobotStudio 값입니다.** `settings.json`과 실제 컨트롤러의 박스 좌표계와 `t_Stamp`는 RobotStudio 스테이션에서 온 값입니다. 실제 PoWa에서 코너 체크는 하지 않았습니다(사용자가 위험을 감수하기로 함). 첫 실제 실행은 잘 되었지만, **밀리미터 단위 위치를 믿기 전에 6A 항목을 끝내세요.**
- 카빙은 멈춘 상태입니다. 카빙 파일은 백업으로 `MY/models/gh/sand_design.gh`에 있습니다.
- **역할 분담(12월 14일부터):** 12월 10-13일의 GH 동결은 파일 담당자가 다시 알릴 때까지 해제되었으므로 `sand_design_final.gh`를 수정할 수 있습니다. 담당자는 **백엔드**도 작업합니다: GH가 JSON을 만든 이후의 모든 것(`send_to_robot_abb.py`, `data/settings.json`, `tests/`)과 동작 라이브러리 `src/sand_operation_abb.py`. 참고: GH 컴포넌트도 `src/sand_operation_abb.py`를 불러오므로, 라이브러리 변경은 다음 계산 때 GH에도 반영됩니다. 클래스 이름, `params`, `to_dict` / `from_dict` 호환을 유지하고, 라이브러리를 바꿀 때마다 기존 내보내기 파일(`out_stamping_gradient.json`)로 가짜 로봇 테스트를 하세요.

---

## 2. Files: use these, not those / 파일: 사용할 것과 사용하지 말 것

| File / 파일 | Use / 용도 | Note / 참고 |
|---|---|---|
| `sand_design_final.gh` | **Design and export** (main since 14 Dec) / **디자인과 내보내기**(12월 14일부터 주 파일) | JW's final version (`4b46f63`; read 14 Dec, section 3): Tilt OFF controls removed, curve-based stamping order, depth and tilt set per side, NURBS sand surface, concrete cast preview. Fallback: `sand_design_stamping_tilt.gh` (hover height, tilt mode, vertical fallback: `JW/conversations/STAMP_TILT_UPDATE_2026-12-11.md`) / JW의 최종 버전(12월 14일 읽음, 3장): Tilt OFF 삭제, 커브 기반 스탬핑 순서, 양쪽 깊이와 기울기 따로, NURBS 모래 표면, 콘크리트 캐스트 미리보기. 대체용: `sand_design_stamping_tilt.gh` |
| `send_to_robot_abb.py` | **The only sender** (stamps, carving, head changes) / **유일한 송신기** | `JOB` line = the job to run / `JOB` 줄 = 실행할 작업 |
| `data/settings.json` | Robot numbers, run options / 로봇 숫자, 실행 옵션 | The robot is the master: change numbers on the robot first, then here / 로봇이 기준: 로봇에서 먼저 바꾸고 여기에 |
| `src/sand_operation_abb.py` | Motion classes (`Press` etc.), `stamp_shape` | Loaded by the GH and the sender / GH와 송신기가 불러옴 |
| `src/abb_checks.py`, `src/abb_moves.py`, `src/abb_lights.py` | Helpers of the sender: safety checks, robot moves, light ring / 송신기 보조 파일: 안전 검사, 로봇 이동, 라이트 링 | Loaded only by the sender, not by the GH; they never read `settings.json` themselves (the sender passes the values in) / 송신기만 불러옴(GH는 아님); `settings.json`을 직접 읽지 않음(송신기가 값을 넘겨줌) |
| `tools/single/3leg_stamp`, `4leg_stamp`, `6leg_stamp` (.3dm + .sat) | Heads in use: triangle, rhombus, hexagon / 사용 중인 헤드: 삼각형, 마름모, 육각형 | PS tool changer included in the model from z 0, pad tips at z 135 (`t_Stamp`, `tool_changer` 0) / PS 툴 체인저 포함(z 0부터), 패드 끝 z 135 |
| `data/out_stamping_gradient.json` | **The current job** / **현재 작업** | 129 Press: 13 hexagons → 16 rhombi → 100 triangles, depth 5-30 mm, tilt −30° to +30°, 20 mm/s; exported 14 Dec 09:24 from `sand_design_final.gh` (`e405dbd`), fake robot OK. The 11 Dec job (104 stamps, ran in full on the real robot) is in Git `1bd0100` / 프레스 129개: 육각형 13 → 마름모 16 → 삼각형 100, 깊이 5-30 mm, 기울기 −30° ~ +30°, 20 mm/s; 12월 14일 09:24 `sand_design_final.gh`에서 내보냄(`e405dbd`), 가짜 로봇 통과. 12월 11일 작업(스탬프 104개, 실제 로봇에서 전체 실행)은 Git `1bd0100`에 있음 |
| `tests/run_fake.py` | Fake robot test before every real run / 실제 실행 전 가짜 로봇 테스트 | Nothing is sent anywhere / 아무것도 보내지 않음 |
| `docker/docker-compose.yml` | `robot_ip`: real (`192.168.125.1`, active now) or RobotStudio (`host.docker.internal`) | Restart Docker after changing it / 바꾼 뒤 Docker 재시작 |
| `robotstudio/backup/MAS_Sand_Scoop_real_new.modx` | Tool data and box frame module (from the **virtual** PoWa) / 툴 데이터와 박스 모듈(**가상** PoWa에서) | Load only this module onto the real robot, never the whole RobotStudio backup / 실제 로봇에는 이 모듈만, RobotStudio 백업 전체는 절대 안 됨 |
| **Do not run / 실행 금지:** `data/out_stamps_1.json`, `out_stamps_2.json` | Old head orientation: the pads would miss the corners / 이전 헤드 방향: 패드가 꼭짓점을 벗어남 | Kept in `data/` on purpose (decision 10 Dec): never run them / 의도적으로 `data/`에 보관(12월 10일 결정): 절대 실행 금지 |
| Reference only / 참고만: `sand_design_stamping.gh` (9 Dec stamping file / 12월 9일 스탬핑 파일), `sand_design_JW.gh`, `JW/` (incl. `send_to_robot_abb_JW.py`), `MY/models/gh/sand_design.gh` (carving; to be revived) | | Never change `JW/` / `JW/`는 절대 변경 금지 |

---

## 3. The stamping GH file / 스탬핑 GH 파일 (`sand_design_final.gh`)

```
01 BOX ─> 02 PATTERN ─> 03 DEPTH + TILT ─> 04 STAMP PLANES + OPERATIONS
   ─> 05 STAMP TOOL + TRAVEL CHECK ─> 07 STAMP JOB + EXPORT ─> data/<file_name> ─> send_to_robot_abb.py
                                  └─> 06 SAND + CONCRETE SURFACES, 08 PREVIEW (previews only, not physics / 미리보기만, 물리 계산 아님)
```

Values = GH inputs on 14 Dec (snapshot `MY/log/data/2026-12-14_final_gh_parameters.json`). They match `data/out_stamping_gradient.json` (export 14 Dec 09:24, commit `e405dbd`) exactly: all 129 operations compared (sand Z −25, hover 80, travel Z 155.4 in the file).
값 = 12월 14일 GH 입력(스냅숏 `MY/log/data/2026-12-14_final_gh_parameters.json`). `data/out_stamping_gradient.json`(12월 14일 09:24 내보내기, 커밋 `e405dbd`)과 정확히 일치: 129개 작업 모두 비교(파일의 모래 Z −25, 호버 80, 이동 Z 155.4).

| Group / 그룹 | What you set / 설정하는 것 | Values on 14 Dec / 12월 14일 값 |
|---|---|---|
| 01 BOX / measured settings | **Sand / fabric level Z [mm]**: measure it before each session and after any box-frame change / 매 세션 전과 박스 좌표계 변경 후 측정 | −25 |
| 02 PATTERN / shape curves or attractors | Pattern mode; **Shape source**: Curve distance (Shape curves: right-click → Set Multiple Curves) or Attractors (Hexagon / Triangle points); **On curve** (the shape a crossed cell takes); Shape reach [mm]; Triangle side (tied to the head set: keep 40); Count X / Y; area X/Y Start/End; edge margin; Pattern graph + transition centre / width / 패턴 모드; **형태 소스**: 커브 거리(Shape curves: 오른쪽 클릭 → Set Multiple Curves) 또는 어트랙터(육각형 / 삼각형 점); **On curve**(커브가 지나는 셀의 형태); 형태 도달 거리; 삼각형 변(헤드 세트에 맞춤: 40 유지); 개수; 영역; 여백; 패턴 그래프 | Hexagon → Rhombus → Triangle; Curve distance (1 shape curve); On curve Hexagon → Triangle; reach 125; side 40; 5 × 7; X 10-390, Y 0-599; margin 30; transition 70 % / 100 %; 129 stamps (H 13 / R 16 / T 100) |
| 03 DEPTH + TILT / one curve, two sides | **Motion curve** (wired to the shape curve of 02 unless rewired); per side, Left and Right: min / max depth [mm], near / far tilt [deg], reach [mm], depth graph, tilt graph; **Swap L / R**; Speed START / END [mm/s], Speed graph, Speed reach [mm]; Min above floor [mm] / **동작 커브**(다시 연결하지 않으면 02의 형태 커브); 왼쪽 / 오른쪽 각각: 최소 / 최대 깊이, 가까운 / 먼 기울기, 도달 거리, 깊이 그래프, 기울기 그래프; **Swap L / R**; 속도 시작 / 끝, 속도 그래프, 속도 도달 거리; 바닥 위 최소 | Left 10-25 mm, −20° → 30°, reach 150 (64 stamps); Right 5-30 mm, 20° → −30°, reach 150 (65 stamps); swap off; speed 20 → 20 mm/s (constant); floor 5. In the job: depth 5.1-30.0 mm, tilt −30.0° to +30.0° |
| 04 STAMP PLANES + OPERATIONS | Stamp tool order (head order); the route inside each head is fixed (3.1) / 헤드 순서; 각 헤드 안의 경로는 고정(3.1) | Hexagon → Rhombus → Triangle |
| 05 STAMP TOOL + TRAVEL CHECK | Triangle / Rhombus / Hexagon model panels; **02 Hover plane above sand [mm]**; 01 Travel plane above walls [mm]; Wall clearance [mm]; **Vertical fallback** toggle / 헤드 모델 패널; **호버 높이**; 이동 높이; 벽 여유; **수직 대체** 토글 | `3leg` / `4leg` / `6leg_stamp`, turns −60° / −90° / 0°; hover 80; travel 13.5 (travel Z 155.4); wall clearance 2 mm (keep 5 until the corner check, 6A / 코너 체크 전에는 5 유지); fallback on: 0 rejected, 7 vertical replacements |
| 06 SAND + CONCRETE SURFACES, 08 PREVIEW | Show sand surface / concrete cast / stamp order / tilt arrows / guides on order; Cloth fullness [%]; Relief display scale [x]; Surface detail / 표시 토글; 천 여유; 릴리프 배율; 표면 정밀도 | all shown; fullness 65 %; relief ×1; detail 4 |
| 07 STAMP JOB + EXPORT | `file_name`, Export button / `file_name`, 내보내기 버튼 | `out_stamping_gradient.json`: overwritten on purpose at each export; earlier versions stay in Git (11 Dec job: `1bd0100`) / 매번 의도적으로 덮어씀; 이전 버전은 Git에 있음(12월 11일 작업: `1bd0100`) |

### 3.1 What changed from the tilt file / 틸트 파일과 달라진 점

**EN.**
- **No Tilt mode.** Tilt is always on. Depth and tilt come from the distance to one **Motion curve** (by default the shape curve of 02). Each side of the curve has its own values: Near = at the curve, Far = at the reach and beyond, and the graphs blend between them (falling parts of a graph stay flat). **Swap L / R** exchanges the two sides' values. Stamps on the curve press vertically, at the smaller of the two min depths.
- **Tilt direction.** Tilt leans along the hex-grid diagonal at 30° to +X. The MOTION panel gives the signs for leaning up-right (14 Dec: Left +, Right −). Which way a positive tilt leans on the real robot has not been checked.
- **Speed** also follows the distance to the curve (START at the curve, END at Speed reach, Speed graph between). Both are 20 mm/s now, so the press speed is constant.
- **Pattern source** is independent of the motion: Curve distance (cells the curve crosses take the On curve shape; moving away, the mix changes through 2R + 2T and 1R + 4T up to Shape reach) or Attractors.
- **Order.** One job with the heads grouped (head changes only between shape groups, in the Stamp tool order). Hexagons run from the top left downwards; the other heads go up the right side and down the left (`within_shape_order` in the job file). This replaces the radial outside → inside order and the Stamp order axis.
- **Hover height and vertical fallback** work as in the tilt file. Each press starts and ends at the hover height above the sand; approach and retreat follow the tilted tool axis at press speed, so a lower hover makes a shorter job. A tilted stamp that fails the wall / floor check is tried again straight down, with the depth of the nearest accepted stamp on the same side (closest curve distance, then XY), and must pass the same checks. The previews show it dashed with a `V`.
- **Previews.** The fabric mesh is replaced by a cubic NURBS **sand surface** and an inverse **concrete cast** (same XY, relief mirrored about Z −25). Both are shape estimates only: no sand flow or fabric tension.

**KO.**
- **틸트 모드 없음.** 기울기는 항상 켜져 있습니다. 깊이와 기울기는 하나의 **동작 커브**(기본: 02의 형태 커브)까지의 거리에서 나옵니다. 커브의 양쪽은 각자의 값을 가집니다: Near = 커브 위, Far = 도달 거리와 그 너머, 그래프가 그 사이를 이어 줍니다(그래프가 내려가는 부분은 평평하게 유지). **Swap L / R**은 양쪽 값을 서로 바꿉니다. 커브 위의 스탬프는 두 최소 깊이 중 작은 값으로 수직으로 누릅니다.
- **기울기 방향.** 기울기는 +X에서 30°인 육각 그리드 대각선을 따릅니다. MOTION 패널은 오른쪽 위로 기울 때의 부호를 보여 줍니다(12월 14일: 왼쪽 +, 오른쪽 −). 실제 로봇에서 양의 기울기가 어느 쪽으로 기우는지는 확인하지 않았습니다.
- **속도**도 커브까지의 거리를 따릅니다(커브에서 START, Speed reach에서 END, 그 사이는 속도 그래프). 지금은 둘 다 20 mm/s이므로 누르기 속도는 일정합니다.
- **패턴 소스**는 동작과 별개입니다: 커브 거리(커브가 지나는 셀은 On curve 형태; 멀어질수록 2R + 2T, 1R + 4T를 거쳐 Shape reach까지 바뀜) 또는 어트랙터.
- **순서.** 헤드별로 묶인 하나의 작업(헤드 교체는 형태 그룹 사이에서만, Stamp tool order 순). 육각형은 왼쪽 위에서 아래로; 다른 헤드는 오른쪽을 올라가고 왼쪽을 내려갑니다(작업 파일의 `within_shape_order`). 방사 순서(바깥 → 안쪽)와 순서 축을 대신합니다.
- **호버 높이와 수직 대체**는 틸트 파일과 같습니다. 누르기는 모래 위 호버 높이에서 시작하고 끝납니다; 접근과 후퇴는 기울어진 툴 축을 따라 누르기 속도로 움직이므로, 호버를 낮추면 작업이 짧아집니다. 벽 / 바닥 검사를 통과하지 못한 기울어진 스탬프는 같은 쪽에서 가장 가까운 통과 스탬프의 깊이(커브 거리, 그다음 XY 기준)로 수직으로 다시 시도하며, 같은 검사를 통과해야 합니다. 미리보기에서 점선과 `V`로 표시됩니다.
- **미리보기.** 패브릭 메시 대신 3차 NURBS **모래 표면**과 반전된 **콘크리트 캐스트**(같은 XY, Z −25 기준으로 릴리프 반전)가 있습니다. 둘 다 형태 추정일 뿐입니다: 모래 흐름이나 패브릭 장력 없음.

### 3.2 Before you export / 내보내기 전에

**EN.** **TOOL + TRAVEL CHECK** must show every head with all pads fitting (`6/6`, `4/4`, `3/3`, tip error 0.00 mm) and the number rejected; **MOTION / before travel checks** shows the stamps per side and the depth and tilt ranges; **JOB / EXPORT STATUS** must say "Ready"; **STAMP ROUTE** and **ORDER PREVIEW** show the stamp count, the head order and the head changes. Keep the Stamp tool order and the preview in sync. Only the Export button writes a job. Then run the fake robot on it (`python tests/run_fake.py data/<file_name> real`); if you export under a new name, set the `JOB` line in `send_to_robot_abb.py` to it. When you add an input to a script component, GH resets the type hints of **all** its inputs to "ghdoc Object": set them back to **No Type Hint**.
**KO.** **TOOL + TRAVEL CHECK**에 모든 헤드의 패드가 맞고(`6/6`, `4/4`, `3/3`, 끝 오차 0.00 mm) 거부된 개수가 보여야 하고, **MOTION / before travel checks**에서 양쪽 스탬프 수와 깊이 / 기울기 범위를 확인하고, **JOB / EXPORT STATUS**에 "Ready"가 있어야 하며, **STAMP ROUTE**와 **ORDER PREVIEW**에서 스탬프 수, 헤드 순서, 헤드 교체를 확인합니다. 헤드 순서와 미리보기를 맞춰 두세요. 작업은 내보내기 버튼으로만 저장됩니다. 그다음 가짜 로봇으로 테스트하세요(`python tests/run_fake.py data/<file_name> real`); 새 이름으로 내보냈다면 `send_to_robot_abb.py`의 `JOB` 줄을 그 이름으로 바꾸세요. 스크립트 컴포넌트에 입력을 추가하면 GH가 **모든** 입력의 type hint를 "ghdoc Object"로 되돌립니다: 다시 **No Type Hint**로 설정하세요.

---

## 4. Running a stamping job, step by step / 스탬핑 작업 실행 순서

Always with the instructor's OK and the emergency stop in reach. **Ctrl+C does not stop the robot.**
항상 강사의 허락을 받고 비상 정지 버튼을 손 닿는 곳에 두세요. **Ctrl+C로는 로봇이 멈추지 않습니다.**

| # | EN | KO |
|---|---|---|
| 1 | **Measure the sand level** (3-5 points, box z, wall top = 0) and set it in 01 BOX. | **모래 높이 측정**(3-5곳, 박스 z, 벽 윗면 = 0)하고 01 BOX에 입력. |
| 2 | Design in GH, check the panels (section 3), give a **new `file_name`**, press Export. | GH에서 디자인, 패널 확인(3장), **새 `file_name`**, Export 누르기. |
| 3 | In `send_to_robot_abb.py`, set the `JOB` line to the new file and **save (Ctrl+S)**. | `send_to_robot_abb.py`의 `JOB` 줄을 새 파일로 바꾸고 **저장(Ctrl+S)**. |
| 4 | Fake robot, from `group_1` in the `mas26_t1` environment: `python tests/run_fake.py data/<file>.json real`. Must end with "all N operations done", one prompt per head, and a lowest target above the floor limit. (Ignore `travel_speed_into_sand` and `largest_gap_to_target_mm` for jobs with head changes: the joint moves shift the test's pairing; see 6C.) | 가짜 로봇(`group_1`, `mas26_t1` 환경): `python tests/run_fake.py data/<file>.json real`. "all N operations done", 헤드마다 안내 하나, 바닥 제한 위의 최저 타깃이어야 함. (헤드 교체가 있는 작업에서는 `travel_speed_into_sand`와 `largest_gap_to_target_mm`는 무시: 관절 이동 때문에 테스트의 짝이 어긋남; 6C 참고.) |
| 5 | Docker: the active `robot_ip` line in `docker/docker-compose.yml` must be `192.168.125.1` (real). `docker compose -f docker/docker-compose.yml up -d`, then `docker ps` (ros-master, ros-bridge, abb-driver). | Docker: `docker/docker-compose.yml`의 활성 `robot_ip` 줄이 `192.168.125.1`(실제)이어야 함. `up -d` 후 `docker ps` 확인. |
| 6 | Pendant: four tasks on (`T_ROB1`, `T_CTRL`, `T_RX`, `T_TX`), PP to Main, Auto, motors on, Play. Keep the **scanner zone clear** (collaborative speed control waits while someone is in it). Wait for `RRC-Connected`. On the real robot `b_RRC_AutoIPAddress` stays **FALSE**.  Light ring in use (4.2): **ASI Setting** app → Light → **Enabled off**.| 펜던트: 네 태스크 켜기, PP to Main, Auto, 모터 on, Play. **스캐너 구역을 비우기**(사람이 있으면 협동 속도 제어가 기다림). `RRC-Connected` 기다리기. 실제 로봇에서 `b_RRC_AutoIPAddress`는 **FALSE** 유지. 라이트 링 사용 시(4.2): **ASI Setting** 앱 → Light → **Enabled off**.|
| 7 | Mount the **hexagon** head (always the same holes: the models assume the heads sit turned 30° anticlockwise, seen facing the flange). | **육각형** 헤드 장착(항상 같은 구멍: 모델은 플랜지를 마주 보았을 때 반시계 30° 돌아간 장착을 가정). |
| 8 | `python send_to_robot_abb.py`. Check the printout: `Target: real`, the job name, and the check line **robot vs settings.json 0.00 mm, 0.00 deg** (it stops above 1 mm / 1°). First time with a new job: type `no` (nothing moves). | `python send_to_robot_abb.py`. 출력 확인: `Target: real`, 작업 이름, 확인 줄 **0.00 mm, 0.00 deg**(1 mm / 1° 넘으면 멈춤). 새 작업은 처음에 `no` 입력(움직이지 않음). |
| 9 | Test run: `settings.json` `"lift": 150` (whole job 150 mm in the air) and `"count": N` (only the first N stamps); type `go`. Then `lift` 50, then `lift` 0. **Set both back to 0** for the real job. | 테스트: `settings.json`의 `"lift": 150`(전체 작업을 150 mm 위에서), `"count": N`(처음 N개만); `go`. 그다음 `lift` 50, `lift` 0. 실제 작업 전 **둘 다 0으로**. |
| 10 | **Head change:** after the last stamp of a head the robot lifts to 150 mm above the wall top, makes a joint move to the change pose **[135, 10, 10, 0, −20, 0]** (beside the left wall, flange horizontal, about 5-8 s), and asks: "Tool change: mount the rhombus stamp, step away, then type go". Change the head, step out of the cell, type `go`. Anything else stops the run (nothing for the next head is sent). | **헤드 교체:** 한 헤드의 마지막 스탬프 후 로봇이 벽 윗면 위 150 mm로 올라가고, 교체 자세 **[135, 10, 10, 0, −20, 0]**(왼쪽 벽 옆, 플랜지 수평, 약 5-8초)로 관절 이동한 뒤 묻습니다: "Tool change: mount the rhombus stamp, step away, then type go". 헤드를 바꾸고 셀 밖으로 나온 뒤 `go`. 다른 입력은 실행을 멈춤. |
| 11 | After the run: the log is `data/logs/run_<date>_<time>_real.csv` (not in git). Note sand level, photos, imprint depths, stops (section 6B) and pass the log on for the day log. | 실행 후: 로그는 `data/logs/run_<날짜>_<시간>_real.csv`(git 제외). 모래 높이, 사진, 자국 깊이, 정지 기록(6B) 후 로그 전달. |
| 12 | Stop: no move running → Stop on the pendant, Manual, motors off → `docker compose -f docker/docker-compose.yml down`. If the light ring was used: **ASI Setting** → Light → **Enabled on** again (the robot's status colours come back).| 종료: 움직임 없음 확인 → 펜던트 Stop, Manual, 모터 off → `docker compose ... down`. 라이트 링을 썼다면: **ASI Setting** → Light → **Enabled on**으로 되돌리기(로봇 상태 색이 돌아옴).|

**RobotStudio instead of the real robot / 실제 로봇 대신 RobotStudio:** `robot_ip` → `host.docker.internal` and `up -d`; in the virtual controller `b_RRC_AutoIPAddress` TRUE and `ISH_b_FunctionalityIsUsed := FALSE` (**virtual only**; on the real PoWa the speed control routine stays on). The sender prints `Target: robotstudio` and names the log `_robotstudio`.
`robot_ip` → `host.docker.internal` 후 `up -d`; 가상 컨트롤러에서 `b_RRC_AutoIPAddress` TRUE, `ISH_b_FunctionalityIsUsed := FALSE`(**가상에서만**; 실제 PoWa에서는 속도 제어 루틴을 켜 둠). 송신기는 `Target: robotstudio`를 출력하고 로그 이름에 `_robotstudio`를 붙입니다.

### 4.1 RRC stays at "Main", never "RRC-Connected" / RRC가 "Main"에서 멈추고 "RRC-Connected"가 안 될 때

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

---
**EN.** With `"enabled": true` in the `lights` block of `data/settings.json`, the sender shows the job on the light ring at the flange (10 LEDs, signals `PoWaAsiLed1RGB` to `PoWaAsiLed10RGB`). The robot normally paints its own status colours into the same LEDs at every move, so its light control must be **off** during the job (pendant: **ASI Setting** app → Light → **Enabled off**) and **on** again afterwards. While it is off the ring shows **no robot status** (no red for errors, no yellow for collaborative running): tell people in the cell. Tested on the real PoWa, 11 Dec.
**KO.** `data/settings.json`의 `lights` 블록에서 `"enabled": true`이면 송신기가 플랜지의 라이트 링(LED 10개, 신호 `PoWaAsiLed1RGB` ~ `PoWaAsiLed10RGB`)에 작업 상태를 표시합니다. 로봇은 평소 움직일 때마다 같은 LED에 자체 상태 색을 칠하므로, 작업 중에는 로봇의 라이트 제어를 **끄고**(펜던트: **ASI Setting** 앱 → Light → **Enabled off**) 작업 후 다시 **켜야** 합니다. 꺼져 있는 동안 링은 **로봇 상태를 보여 주지 않습니다**(오류 빨강, 협동 운전 노랑 없음): 셀 안의 사람들에게 알리세요. 12월 11일 실제 PoWa에서 테스트.

| Ring / 링 | Means / 의미 |
|---|---|
| Red → orange → yellow → green, in 10 steps | Progress of the current head: red = start, green = last stamp / 현재 헤드 진행: 빨강 = 시작, 초록 = 마지막 스탬프 |
| Steady orange | Lifting, or moving to / from the tool-change pose / 들어 올리거나 툴 교체 자세로 이동 중 |
| Blinking orange | Waiting at the tool-change pose: change the head, step away, type `go` / 툴 교체 자세에서 대기: 헤드 교체, 물러난 뒤 `go` |
| Green at the end | Job done, or stopped (`no`, Ctrl+C, error) / 작업 완료 또는 정지(`no`, Ctrl+C, 오류) |

- **EN.** Colours are whole numbers 0xBBGGRR (blue byte first): red 255, green 65280, orange 20735. RRC sends them as a RAPID `num`, so each must be at most 8388608 (blue at most 127), else RAPID stops with "illegal value in argument value"; the sender checks this before connecting. `enabled: false` = no light commands at all. Code: `src/abb_lights.py`.
- **KO.** 색은 0xBBGGRR 정수(파랑 바이트가 먼저): 빨강 255, 초록 65280, 주황 20735. RRC가 RAPID `num`으로 보내므로 각 값은 8388608 이하(파랑 127 이하)여야 하며, 넘으면 RAPID가 "illegal value in argument value"로 멈춥니다; 송신기가 연결 전에 확인합니다. `enabled: false` = 라이트 명령 없음. 코드: `src/abb_lights.py`.

---
## 5. Current numbers / 현재 값

| Item / 항목 | Value / 값 | Source / 출처 |
|---|---|---|
| Robot | ABB PoWa CRB 1920-20/1.67, RobotWare 8.2.1, RRC v1.1.0, collaborative speed control (max 250 mm/s) | instructor / 강사 |
| `ob_MAS_Sandbox` | [344.36, 866.16, 711.53], q [0.709399146, 0.004575412, −0.003168727, 0.704784986] (box turned about 89.6° in the base) | **RobotStudio** station, taught again on 11 Dec (about 3.4 mm lower than 9 Dec); same numbers loaded on the real robot, real run on 11 Dec OK; **no corner check yet** |
| Box (in `ob_MAS_Sandbox`) | inside 401 × 599 mm, wall top z 0, floor z −73 | measured / 측정 |
| `t_Stamp` (all heads) | [−0.0005, −0.0002, 135], q [1, 0, 0, 0] (not turned) | **RobotStudio** (from the head models); runs fine on the real robot |
| Load | 1 kg at [0, 0, 48.7] in `settings.json` and in `MAS_Sand_Scoop_real_new.modx`; kept on purpose (11 Dec): heads printed at 25 % infill, PS tool changer included in the models | **not weighed** / **무게 미측정**; weigh only if the heads change |
| `tool_changer` | 0 (heads bolt straight onto the flange) | – |
| Sand level | −25 in the current job and in the 11 Dec job (−32 on 9 Dec, −35 on the GoFa box, 7 Dec) | GH slider; **measurement not recorded** |
| Run options | travel 150 mm/s, Z20; press 20 mm/s; accel **30 %** (RobotStudio rehearsal used 50 %); `lift` 0, `count` 0; `swap_z` 150; `swap_joints` [135, 10, 10, 0, −20, 0] | `settings.json` |
| Head turns in GH | hexagon 0°, rhombus −90°, triangle −60° (`6leg` / `4leg` / `3leg_stamp`) | **In memory**, GH TOOL + TRAVEL CHECK panel, 14 Dec |

---

## 6. Open items to resolve / 해결할 항목

### 6A. Before the next real run / 다음 실제 실행 전

| # | Item / 항목 | Who / 누구 | How / 방법 |
|---|---|---|---|
| A1 | ~~Delete the stray `bs` line in `send_to_robot_abb.py`~~ **Done 10 Dec.** / 완료(12월 10일). | user / 사용자 | – |
| A2 | ~~Delete or rename `data/out_stamps_1.json` and `out_stamps_2.json`~~ **Decided 10 Dec:** keep them in `data/`, but never run them (old head orientation). The current job is overwritten under the same name at each export; earlier versions stay in Git (11 Dec job: `1bd0100`). / 결정(12월 10일): `data/`에 보관하되 절대 실행하지 않음; 현재 작업은 같은 이름으로 덮어쓰고, 이전 버전은 Git에 있음. | user | – |
| A3 | **Corner check on the real PoWa** with `t_Stamp` in `ob_MAS_Sandbox` (guide A9): inside corners (0, 0), (401, 0), (0, 599), (401, 599), first at a safe height, then at z 0. Within 2-3 mm: keep the frame (wall clearance 5 mm covers it). Further off: teach the frame again on the real robot (3 points), then copy it into RobotStudio and `settings.json`. / 실제 PoWa 코너 체크. | user + instructor | pendant, Manual |
| A4 | **Save the real controller's `MAS_Sand_Scoop` module** (RobotStudio → One Click Connect → check it is the **real** controller → RAPID → `T_ROB1` → Save Module As) next to the virtual one, so we know what is really stored. / 실제 컨트롤러 모듈 저장. | user | guide A10 (no write access needed) |
| A5 | **Pendant +X check per head** (Tool frame `t_Stamp`, jog +X): hexagon → +X points at a pad; rhombus → its short diagonal lies 30° from +X; triangle → one pad on +Y. Confirms the head turns. If it was done today, record it. / 헤드별 펜던트 +X 확인. | user | pendant, slow jog |
| A6 | ~~Weigh the three heads~~ **Decided 11 Dec:** `t_Stamp` keeps 1 kg at [0, 0, 48.7] (robot module and `settings.json` agree; heads at 25 % infill). Weigh them only if the heads change; then put the values on the robot first, then into `settings.json`. / 결정(12월 11일): 1 kg 유지; 헤드가 바뀔 때만 측정(로봇 먼저, 그다음 파일). | user + instructor | scale |
| A7 | **Never restore the RobotStudio backup onto the real robot** (it would bring `b_RRC_AutoIPAddress` TRUE and the switched-off speed control). Confirm on the real controller: `b_RRC_AutoIPAddress` FALSE, `ISH_b_FunctionalityIsUsed` TRUE. / RobotStudio 백업 복원 금지; 실제 설정 확인. | user + instructor | – |

### 6B. To record (presentation data) / 기록할 것(발표 자료)

| # | Item / 항목 | Where to put it / 위치 |
|---|---|---|
| B1 | Measured sand level for the 15:11 run (−32 used) and how it was levelled / 측정한 모래 높이와 평탄화 방법 | `MY/log/project_log.md`, "To fill in" |
| B2 | Imprint depth at a few marked stamps vs designed depth (12-28 mm) / 표시한 몇 개 스탬프의 자국 깊이 vs 설계 깊이 | same |
| B3 | Photos of the imprint (top view, file name = run name, e.g. `run_20261209_151129_real.jpg`) / 사진 | same |
| B4 | Head-change time. The 15:11 log spans 15:11:29-15:26:21 (about 15 min) but holds 6.75 min of moves, so about 8 min went to the start prompt and two head changes (**In memory**, from the log) / 헤드 교체 시간 | same |
| B5 | What the 14:55 (28 stamps at `lift` 150), 15:02 (6 hexagons at `lift` 50) and 15:10 (2 stamps at `lift` 50) runs were for, and any stops / 이전 실행의 목적과 정지 | same |
| B6 | RobotStudio rehearsal items still open: collisions / joint limits / wrist near the walls, `tool0` reading at the change pose (expected about −691 / 834 / 1028 mm) / RobotStudio 미결 항목 | same |

### 6C. Code and files (propose → the person edits) / 코드와 파일(제안 → 사람이 수정)

| # | Item / 항목 |
|---|---|
| C1 | **Speed:** real runs took **1.37×** the planned time (RobotStudio: 1.09×). Settings now have accel 30 % (the rehearsal had 50 %). Decide the accel for real runs; test a few stamps at 50 % with `count`. / 실제 실행은 계획 시간의 1.37배; 가속 결정. |
| C2 | `tests/run_fake.py`: `travel_speed_into_sand` and `largest_gap_to_target_mm` pair moves with targets by position, so the joint moves of a head change make them wrong. Should skip joint moves. Claude can propose the change. / 가짜 로봇 검사 수정. |
| C3 | Sender comments: the `TARGET` line carries the old `SWAP_JOINTS` comment and `SWAP_JOINTS` has none; the `COUNT` comment appears three times; the `SWAP_Z` line ends with a stray comment; the joint-move comment still says "can take a minute or more" (full speed now, timeout 120 s); a dangling `# adds` in `run()`. / 송신기 주석 정리. |
| C4 | ~~`settings.json` `t_Stamp` `_note` describes the old slicers~~ **Done:** the note is deleted. / 완료: 노트 삭제됨. |
| C5 | ~~`CLAUDE.md` and `AGENTS.md` name an old GH file~~ **Done 14 Dec:** they name `sand_design_final.gh` (fallback `sand_design_stamping_tilt.gh`, reference `sand_design_stamping.gh`). / 완료(12월 14일). |
| C6 | `abb_robot_guide_and_progress.md`: B0 still at 7 Dec, Part A still describes the GoFa (address, "tool down" pose, A9 `wobj0` numbers). Update for the PoWa. / 가이드 PoWa용 갱신. |
| C7 | `.gitignore`: 32 backup files are tracked (12 new today). Add `*.3dmbak`, `*.satbak`, `*.stpbak`, `*.rhl` and `git rm --cached` them. / 백업 파일 git 제외. |
| C8 | GH canvas tidy-up in `sand_design_final.gh`: groups are numbered 01-08, and JW's new `TEAM HANDOFF` text fits the one-sender workflow (checked 14 Dec). Left: the MODELS panel shows a literal `<br>`; an ungrouped panel `300~599.0` and a loose `Data` parameter sit on the canvas. GH changes are allowed again (section 1). / GH 정리: 그룹 01-08, 새 `TEAM HANDOFF` 문구 확인(12월 14일). 남은 것: MODELS 패널의 `<br>`, 그룹 밖 패널 `300~599.0`과 `Data` 파라미터. GH 수정 다시 가능(1장). |

### 6D. Later / 나중에

| # | Item / 항목 |
|---|---|
| D1 | Carving on the PoWa: `t_Carve` / `t_Carve45` exist only as RobotStudio numbers; the old 4-hole tools hold on 2 bolts only (instructor), and `t_Carve45`'s turn needs a pendant check. Decide whether carving comes back (`MY/models/gh/sand_design.gh`, three carve components disabled). / PoWa에서 카빙 여부 결정. |
| D2 | Which heads are final: `stamp_6` (hexagon 40.47) and `stamp_2` / `stamp_3` are not used now. / 최종 헤드 결정. |
| D3 | Point Z as stamp depth, sand level group (change 2, on hold), other stamp motions (Rock, Twist) with the new heads. / 점 Z 깊이 등. |
| D4 | Merge the parallel GH files. **Partly done 14 Dec:** `sand_design_final.gh` replaces the stamping and tilt files (both kept as reference / fallback). Still separate: the carving backup `MY/models/gh/sand_design.gh` (to be revived later with what the final file learned). / 일부 완료(12월 14일): 최종 파일이 스탬핑과 틸트 파일을 대신함; 카빙 백업은 아직 별도. |

---

## 7. Rules and where to read more / 규칙과 참고 자료

- **The robot is the master:** numbers go onto the robot first, then into `settings.json`. Never invent them. / **로봇이 기준.**
- **Test on the fake robot before every real run**, and say where something was tested (real robot / RobotStudio / fake robot / in memory). / **실제 실행 전 가짜 로봇 테스트.**
- **AIs propose, people edit** (`CLAUDE.md`, `AGENTS.md`). Never change `JW/`. / **AI는 제안, 사람이 수정.** `JW/` 변경 금지.
- More: `MY/conversations/progress_debrief.md` (system, by day), `MY/conversations/abb_robot_guide_and_progress.md` (robot setup, Part A; pitfalls C2), `MY/log/project_log.md` (day log with tests and runs), `MY/log/data/runs_summary.csv` (every run). / 더 보기: 위 파일들.
