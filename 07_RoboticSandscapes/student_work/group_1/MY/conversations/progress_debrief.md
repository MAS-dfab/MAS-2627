# Progress debrief / 진행 요약 — Group 1, Robotic Sandscapes (ABB GoFa → ABB PoWa CRB 1920)

State: 9 December 2026, evening (after commit `936e912` and the first real stamping run on the PoWa). Paths start from `07_RoboticSandscapes/student_work/group_1/`.
기준: 2026년 12월 9일 저녁 (커밋 `936e912`와 PoWa 첫 실제 스탬핑 실행 이후). 모든 경로는 `07_RoboticSandscapes/student_work/group_1/` 기준입니다.

| You want to / 하려는 일 | Read / 읽을 곳 |
|---|---|
| **Use the files now: design, export, run a stamping job; open items** / **지금 파일 사용: 디자인, 내보내기, 스탬핑 실행; 미결 항목** | **`MY/conversations/Handover.md`** |
| Know where things stand / 현재 상황 | Section 0 |
| Know what changed, by day / 날짜별 변경 사항 | Section 1 |
| Know how the system works now / 현재 시스템 구조 | Sections 2 and 3 |
| Add or change a design input / 디자인 입력 추가·변경 | Section 4 |
| Write code that fits / 코드 스타일 | Section 5 |
| Use an AI (Claude, Codex) / AI 사용 | Section 6, `CLAUDE.md`, `AGENTS.md` |
| What comes next / 다음 단계 | Section 7 |
| Robot setup, full history / 로봇 설정과 전체 기록 | `MY/conversations/abb_robot_guide_and_progress.md`, `MY/conversations/conversation_02.md` |
| Day-by-day log for the presentation / 발표용 일별 기록 | `MY/log/project_log.md` |

---

## 0. In short / 요약

**EN, 14 December (current).** The master GH file is now `sand_design_final.gh` (JW, `4b46f63`); `sand_design_stamping_tilt.gh` is the fallback and `sand_design_stamping.gh` is reference only. The GH freeze of 10 December is lifted until the file owner announces it again. For the current files, job and open items read `MY/conversations/Handover.md`; the sections below describe 8-9 December.

**KO, 12월 14일 (현재).** 주 GH 파일은 이제 `sand_design_final.gh`(JW, `4b46f63`)입니다; `sand_design_stamping_tilt.gh`는 대체용, `sand_design_stamping.gh`는 참고만. 12월 10일의 GH 동결은 파일 담당자가 다시 알릴 때까지 해제되었습니다. 현재 파일, 작업, 미결 항목은 `MY/conversations/Handover.md`를 읽으세요; 아래 내용은 12월 8-9일 상태입니다.

**EN, 9 December.**
- **Stamping works on the real PoWa.** The full job `data/out_stamps_3.json` ran in the sand: 64 Press stamps with three heads (hexagon `stamp_1`, rhombus `stamp_5`, triangle `stamp_4`), two head changes at the tool-change pose, every logged target equal to the job; 6.75 min of moves vs 4.94 planned (1.37×).
- **Main files now:** `sand_design_stamping.gh` (based on JW's shared-vertex fabric pattern, cleaned to our style), the **one sender** `send_to_robot_abb.py` (also stops for head changes), `data/settings.json`. The carving file moved to `MY/sand_design.gh` as a backup.
- **Robot numbers:** box frame and `t_Stamp` are the **RobotStudio** numbers, loaded on the real controller as well; no corner check on the PoWa yet; heads not weighed. **The committed sender has a stray line `bs` that stops it: delete it first** (`Handover.md` section 0).
- **From 10 December:** the file owner leaves `sand_design_stamping.gh` alone until they announce otherwise, and works on the back end (`send_to_robot_abb.py`, `settings.json`, `tests/`) and `src/sand_operation_abb.py`. Library changes reach the GH too, so they must stay compatible with existing exports. RRC troubleshooting ("stays at Main"): `Handover.md` 4.1.
- The 8 December notes below are kept for the history.

**KO, 12월 9일.**
- **실제 PoWa에서 스탬핑이 작동합니다.** 전체 작업 `data/out_stamps_3.json`이 모래에서 실행되었습니다: 헤드 3개(육각형 `stamp_1`, 마름모 `stamp_5`, 삼각형 `stamp_4`)로 Press 스탬프 64개, 툴 교체 자세에서 헤드 교체 2회, 기록된 모든 타깃이 작업과 일치; 동작 시간 6.75분 vs 계획 4.94분(1.37배).
- **현재 주요 파일:** `sand_design_stamping.gh`(JW의 꼭짓점 공유 패브릭 패턴 기반, 우리 스타일로 정리), **하나뿐인 송신기** `send_to_robot_abb.py`(헤드 교체에서도 멈춤), `data/settings.json`. 카빙 파일은 백업으로 `MY/sand_design.gh`로 옮김.
- **로봇 숫자:** 박스 좌표계와 `t_Stamp`는 **RobotStudio** 값이며 실제 컨트롤러에도 같은 값이 들어감; PoWa 코너 체크 아직 없음; 헤드 무게 미측정. **커밋된 송신기에 실행을 막는 `bs` 한 줄이 있음: 먼저 지우기**(`Handover.md` 0장).
- **12월 10일부터:** 파일 담당자는 별도로 알릴 때까지 `sand_design_stamping.gh`를 건드리지 않고, 백엔드(`send_to_robot_abb.py`, `settings.json`, `tests/`)와 `src/sand_operation_abb.py`를 작업합니다. 라이브러리 변경은 GH에도 반영되므로 기존 내보내기 파일과 호환되어야 합니다. RRC 문제 해결("Main에서 멈춤"): `Handover.md` 4.1.
- 아래 12월 8일 내용은 기록으로 남겨 둡니다.

**EN, 8 December.**
- The lean workflow from 5 December has run in **RobotStudio** and **carved in the sand on the real GoFa** (7 December: 7 runs, 1.18x the planned time). Since then: 45° slicers with their own tool data `t_Carve45`, stamps in the same job as carving with a **tool change stop**, a **Curve order** component, JW's spatial gradient, 06B surface estimate and 08 PREVIEW. Stamps, `t_Carve45` and the tool change have run in RobotStudio only.
- **8 December: the project moves to an ABB PoWa CRB 1920-20/1.67.** There is no tool changer (tools bolt straight onto the flange), the flange has **6 holes**, and the sand box sits turned 89.5° in the robot base. The GH works in box coordinates, so **the design itself does not change**, only the robot numbers. Those numbers exist from **RobotStudio** but not yet from the real controller, so `data/settings.json` still holds the **GoFa** numbers. **Do not run anything on the PoWa before Stage 1 (section 7) is done.**
- **Design direction:** the focus moves to **simple point stamping** with new hexagonal stamps (`tools/single/stamp_1-3`). Carving stays in the GH in case it is needed. Grids (regular / diagrid / hexagrid), design points and point sorting are planned (Stage 3), not built yet.

**KO, 12월 8일.**
- 12월 5일의 간결한 워크플로가 **RobotStudio**에서 실행되었고, **실제 GoFa로 모래를 카빙**했습니다(12월 7일: 7회 실행, 계획 시간의 1.18배). 그 이후: 자체 툴 데이터 `t_Carve45`를 가진 45° 슬라이서, 카빙과 같은 작업 안의 스탬프와 **툴 교체 정지**, **Curve order** 컴포넌트, JW의 공간 그라디언트, 06B 표면 추정, 08 PREVIEW. 스탬프, `t_Carve45`, 툴 교체는 RobotStudio에서만 실행되었습니다.
- **12월 8일: 프로젝트가 ABB PoWa CRB 1920-20/1.67로 옮겨갑니다.** 툴 체인저가 없고(툴을 플랜지에 바로 볼트로 고정), 플랜지 구멍은 **6개**이며, 모래 박스는 로봇 베이스 기준으로 89.5° 돌아가 있습니다. GH는 박스 좌표로 작업하므로 **디자인 자체는 바뀌지 않고** 로봇 숫자만 바뀝니다. 그 숫자는 **RobotStudio**에는 있지만 실제 컨트롤러에서는 아직 확인되지 않았으므로, `data/settings.json`에는 아직 **GoFa** 숫자가 있습니다. **7장의 Stage 1이 끝나기 전에는 PoWa에서 아무것도 실행하지 마세요.**
- **디자인 방향:** 새 육각형 스탬프(`tools/single/stamp_1-3`)를 사용한 **단순한 점 스탬핑**에 집중합니다. 카빙은 필요할 경우를 위해 GH에 남겨 둡니다. 격자(정격자 / 다이아그리드 / 육각 격자), 디자인 점, 점 정렬은 계획 단계(Stage 3)이며 아직 만들지 않았습니다.

---

## 1. What changed, by day / 날짜별 변경 사항

### 4-5 December / 12월 4-5일
- **EN.** JW's carving merged (4 Dec), then `sand_design.gh` rewritten as a lean file (5 Dec, Stage 9): one design output, one class per motion in `src/sand_operation_abb.py`, new sender, fake robot in `tests/`. Shovel and force sensing dropped; single-head stamps and slicers instead of the quad tool. Python went from 6,099 to 767 lines with the same features.
- **KO.** JW의 카빙 통합(4일), 이후 `sand_design.gh`를 간결한 파일로 재작성(5일, Stage 9): 하나의 디자인 출력, `src/sand_operation_abb.py`에 동작마다 클래스 하나, 새 송신 스크립트, `tests/`의 가짜 로봇. 삽과 힘 센싱 제외; 쿼드 툴 대신 단일 헤드 스탬프와 슬라이서. 같은 기능으로 Python이 6,099줄에서 767줄로 줄었습니다.

### Saturday 6 December / 12월 6일 (토)
| What / 무엇 | EN | KO |
|---|---|---|
| Test runs | `lift` (mm added to every target, 150 = in the air) and `count` (only the first operations) in `settings.json` | `settings.json`의 `lift`(모든 타깃에 더하는 mm, 150 = 공중) 와 `count`(처음 몇 개 작업만) |
| Tool changer | Zimmer changer 39 mm → TCP 174 (`tool_changer` in `settings.json`, used by the Tool component) | Zimmer 체인저 39 mm → TCP 174 (`settings.json`의 `tool_changer`, Tool 컴포넌트가 사용) |
| Blade direction | Every curve's frames line up with the previous curve (`same_direction`), no 180° flips between curves | 각 커브 프레임을 이전 커브와 맞춤(`same_direction`), 커브 사이 180° 뒤집힘 없음 |
| DESIGN INPUT | Red group: any list of curves plugs into **Design curves** | 빨간 그룹: 어떤 커브 목록이든 **Design curves**에 연결 |
| Wind-up | Row shift 34 made loops and joint-6 wind-up; design set to Row shift 0 | Row shift 34가 루프와 6축 감김을 만듦; Row shift 0으로 수정 |

### Sunday 7 December / 12월 7일 (일)
| What / 무엇 | EN | KO |
|---|---|---|
| RobotStudio | Full carving job, 1,145 moves, 18.1 min vs 13.5 planned | 전체 카빙 작업, 1,145 동작, 계획 13.5분 대비 18.1분 |
| Real robot | `t_Carve` and `t_Stamp` stored; air test 0.04 mm; corner check good; **7 carving runs in the sand** (1.12-1.50x planned time). Sand Z measured: **-35** (first value -31 was 4 mm too high) | `t_Carve`, `t_Stamp` 저장; 에어 테스트 0.04 mm; 코너 체크 양호; **모래에서 카빙 7회**(계획 시간의 1.12-1.50배). 모래 높이 측정: **-35**(처음 값 -31은 4 mm 높았음) |
| Sender | Checks the robot's stored tool and box frame against `settings.json` before `go` (stops above 1 mm / 1°); **tool change stop**: lifts to `swap_z` (150 mm above the wall top) and waits for `go` | `go` 전에 로봇에 저장된 툴과 박스 좌표계를 `settings.json`과 비교(1 mm / 1° 초과 시 정지); **툴 교체 정지**: `swap_z`(벽 윗면 위 150 mm)로 올라가 `go`를 기다림 |
| JW merge | Spatial gradient (03), **06B** estimated surface, **08 PREVIEW** colours and visibility | 공간 그라디언트(03), **06B** 표면 추정, **08 PREVIEW** 색과 표시 |
| 45° slicers | `tools/slicer_45/slice_7-13`, own tool data **`t_Carve45`** (tip 189, turned 135°); the Tool component picks tool data by the model's **folder** and stops if the model does not fit it | `tools/slicer_45/slice_7-13`, 자체 툴 데이터 **`t_Carve45`**(끝 189, 135° 회전); Tool 컴포넌트가 모델 **폴더**로 툴 데이터를 고르고, 맞지 않으면 멈춤 |
| Sine curves | 02b test design: sine curves into Design curves | 02b 테스트 디자인: 사인 커브를 Design curves로 |

### Monday 8 December / 12월 8일 (월)
| What / 무엇 | EN | KO |
|---|---|---|
| Real GoFa | `t_Carve45` stored; air test and corner check with it (about 6 mm offset in -Y, left for the new robot) | `t_Carve45` 저장; 에어 테스트와 코너 체크(-Y 약 6 mm 오차, 새 로봇에서 재보정) |
| Job 3 | 5 carving curves (`t_Carve45`) + 200 Rock stamps (`t_Stamp`), one tool change, centre-out. RobotStudio: 66 min vs 27 planned (Rock stamps 2.75x: each tilts on the spot twice) | 카빙 커브 5개(`t_Carve45`) + Rock 스탬프 200개(`t_Stamp`), 툴 교체 1회, 중앙→바깥. RobotStudio: 계획 27분 대비 66분(Rock 스탬프 2.75배: 제자리 기울기 2회) |
| Curve order | New DESIGN INPUT component: As drawn / Centre out / Outside in (optional Order centre point). Size classes still use the **drawn** index | 새 DESIGN INPUT 컴포넌트: As drawn / Centre out / Outside in(선택: Order centre 점). 크기 분류는 여전히 **그린 순서** 번호 사용 |
| Restyles | Gradient position, Preview geometry, Surface estimate (now with stamp dents), Motion values: same outputs, cleaner code | Gradient position, Preview geometry, Surface estimate(스탬프 자국 포함), Motion values: 같은 출력, 정리된 코드 |
| **New robot** | ABB PoWa CRB 1920-20/1.67 (RobotWare 8.2.1, RRC v1.1.0, collaborative speed control 250 mm/s). No tool changer: TCP z 135 / 150. 6-hole flange. RobotStudio station and numbers made; real controller numbers to come | ABB PoWa CRB 1920-20/1.67(RobotWare 8.2.1, RRC v1.1.0, 협동 속도 제어 250 mm/s). 툴 체인저 없음: TCP z 135 / 150. 6구멍 플랜지. RobotStudio 스테이션과 숫자 준비; 실제 컨트롤러 숫자는 예정 |
| **New stamps** | `tools/single/stamp_1-3`: hexagonal flat faces (75 / 55 / 55 mm across the flats), 6 × M6 holes | `tools/single/stamp_1-3`: 육각형 평면(평행면 사이 75 / 55 / 55 mm), M6 구멍 6개 |
| **Direction** | Focus on simple point stamping; carving kept; plan in section 7 | 단순한 점 스탬핑에 집중; 카빙은 유지; 계획은 7장 |
| Log | Day-by-day log with parameters, code size, time and path per operation: `MY/log/` | 파라미터, 코드 규모, 작업별 시간과 경로를 담은 일별 기록: `MY/log/` |

### Tuesday 9 December / 12월 9일 (화)
| What / 무엇 | EN | KO |
|---|---|---|
| JW's workflow adopted | JW's stamp-only fabric workflow (shared-vertex pattern: hexagon → rhombi → triangles, Press only, `stamp_shape` in the library) became the base: `sand_design_stamping.gh`. Her later area update (X/Y Start/End, per-stamp check) merged in | JW의 스탬프 전용 패브릭 워크플로(꼭짓점 공유 패턴: 육각형 → 마름모 → 삼각형, Press만, 라이브러리의 `stamp_shape`)를 기본으로 채택: `sand_design_stamping.gh`. 이후 영역 업데이트(X/Y Start/End, 스탬프별 검사)도 통합 |
| Heads | PS's 40 mm set: hexagon `stamp_1`, rhombus `stamp_5`, triangle `stamp_4` (`tools/single`). All six head models turned **+30°** about Z to match how they are bolted | PS의 40 mm 세트: 육각형 `stamp_1`, 마름모 `stamp_5`, 삼각형 `stamp_4`. 실제 장착 방향에 맞게 헤드 모델 6개 모두 Z축 **+30°** 회전 |
| Stamp tools | Tool data picked by the model's folder; each head's turn fitted onto the pattern (now 0° / −90° / 60°), export blocked if a head does not fit (her check let pads land up to 20.7 mm off) | 모델 폴더로 툴 데이터 선택; 헤드마다 패턴에 맞는 회전 계산(현재 0° / −90° / 60°), 맞지 않으면 내보내기 차단(이전 검사는 패드가 최대 20.7 mm 벗어나도 통과) |
| One sender | `send_to_robot_abb.py` treats each head as its own tool: lift to `swap_z`, joint move to the change pose **[135, 10, 10, 0, −20, 0]**, wait for `go`, move back. Prints `Target: real / robotstudio` (from `docker-compose.yml`) and puts it in the log name. JW's sender retired to `JW/` | `send_to_robot_abb.py`가 헤드마다 별도 툴로 처리: `swap_z`로 올라가 교체 자세 **[135, 10, 10, 0, −20, 0]**로 관절 이동, `go` 대기, 복귀. `Target: real / robotstudio` 출력 및 로그 이름에 표시. JW의 송신기는 `JW/`로 |
| RobotStudio (virtual PoWa) | Stage 6 done: full job 5.15 min vs 4.74 planned (1.09×). Needed `b_RRC_AutoIPAddress` TRUE and, **virtual only**, `ISH_b_FunctionalityIsUsed := FALSE` | Stage 6 완료: 전체 작업 계획 4.74분 대비 5.15분(1.09배). `b_RRC_AutoIPAddress` TRUE와 **가상에서만** `ISH_b_FunctionalityIsUsed := FALSE` 필요 |
| `settings.json` | RobotStudio numbers: box frame, `t_Stamp` [≈0, ≈0, 135] not turned, `tool_changer` 0; wall clearance 5 mm; press 20 mm/s | RobotStudio 값: 박스 좌표계, 회전 없는 `t_Stamp` [≈0, ≈0, 135], `tool_changer` 0; 벽 여유 5 mm; 누르기 20 mm/s |
| **Real PoWa** | 14:55 air run (28 stamps, `lift` 150), 15:02 and 15:10 short runs at `lift` 50, **15:11 the full job in the sand**: 64 stamps, depth 12-28 mm below sand Z −32, two head changes; 4.5 / 6.0 / 6.7 s per stamp (hexagon / rhombus / triangle), 1.37× planned | 14:55 공중 실행(28개, `lift` 150), 15:02와 15:10 `lift` 50 짧은 실행, **15:11 모래에서 전체 작업**: 64개, 모래 Z −32 아래 12-28 mm, 헤드 교체 2회; 스탬프당 4.5 / 6.0 / 6.7초, 계획의 1.37배 |
| Handover | `MY/conversations/Handover.md`: how to use the files and the open items | `MY/conversations/Handover.md`: 파일 사용법과 미결 항목 |

---

## 2. Key specifications / 핵심 사양

### 2.1 Space / 공간
- **Work object `ob_MAS_Sandbox`** = the GH world. Origin = near right **top inside corner** of the box (seen from the robot). **x** away from the robot (short side, **401 mm**), **y** to the left (long side, **599 mm**), **z** up. **Wall top z = 0**, floor z = -73. Box size only in `data/settings.json` (`box`); the GH reads it. The same convention holds on the PoWa (only the frame's numbers on the robot change).
- **작업 좌표계 `ob_MAS_Sandbox`** = GH의 월드 좌표계. 원점 = 로봇에서 본 박스의 **오른쪽 앞, 안쪽 윗모서리**. **x**는 로봇에서 멀어지는 방향(짧은 변, **401 mm**), **y**는 왼쪽(긴 변, **599 mm**), **z**는 위. **벽 윗면 z = 0**, 바닥 z = -73. 박스 크기는 `data/settings.json`(`box`)에만 있고 GH가 읽습니다. PoWa에서도 같은 규칙입니다(로봇의 좌표계 숫자만 바뀜).
- Units: mm, mm/s, degrees. A **surface frame** sits on the sand with its **z-axis pointing down into the sand**; its x-axis runs along the curve.
- 단위: mm, mm/s, 도(degree). **표면 프레임**은 모래 위에 있고 **z축은 모래 속(아래)** 을 향하며, x축은 커브를 따라갑니다.

### 2.2 Tools and TCPs / 툴과 TCP
| TCP | Tool family / 툴 | Models / 모델 | GoFa (stored, 7-8 Dec) | PoWa (RobotStudio, 8 Dec, **to confirm** / **확인 필요**) |
|---|---|---|---|---|
| `t_Carve` | slicer | `tools/slicer/slice_4-6` | [0, 0, 174], 90°, 0.8 kg | [0, 0, 135], 90° |
| `t_Carve45` | slicer_45 | `tools/slicer_45/slice_7-13` (blade on the 45° diagonal) | [0, 0, 189], 135°, 0.8 kg | [0, 0.004, 150], 90° (open: see below / 미결: 아래 참고) |
| `t_Stamp` | stamp | in use: `tools/single/stamp_1` (hexagon), `stamp_5` (rhombus), `stamp_4` (triangle) / 사용 중 | [0, 0, 174], 90°, 0.8 kg | [≈0, ≈0, 135], **not turned** (RobotStudio numbers, also loaded on the real PoWa; ran 9 Dec) / **회전 없음** |

- **EN.**
  - **Model convention (all tools):** origin = the tool's own mount face, **+Z towards the tip**, mm, blade along model x (45° slicers: along the 45° diagonal, `blade_angle` 45 in `settings.json`). Tips at model z 135 (slicers, stamps) and 150 (45° slicers). The GH adds `tool_changer` (39 mm on the GoFa, 0 on the PoWa).
  - **Tool data by folder:** each `settings.json` TCP has a `models` folder; the Tool component picks the TCP from the model's folder and stops if the tip or blade does not fit it. Scripts choose behaviour by **operation type**, never by a `t_...` name.
  - **Bolt patterns:** the old tools have 4 holes on a 50 mm circle at 45°; the new hex stamps have 6 × M6 at 0° / 60°; the PoWa flange has 6 holes. On it, the old tools can only hold on **2 bolts** (instructor to approve; their holes are Ø4.9 mm), and the 45° slicer can never have the same turn as the straight tools, so the `t_Carve45` turn above needs a **pendant jog check** (Tool frame, +X must slide along the blade).
  - **Loads:** the PoWa tool data still has a placeholder (1 kg at [0, 0, 1]); the tools must be weighed. The hex stamps are heavier than the old ones (solid 271-346 cm³).
  - **Stamp heads (9 Dec):** the heads are bolted turned 30° anticlockwise (seen facing the flange), and their models show them that way; `t_Stamp` itself is not turned. The **Stamp tools** component in `sand_design_stamping.gh` reads each head's pads and computes the turn that puts them on the pattern corners (now hexagon 0°, rhombus −90°, triangle 60°).
- **KO.**
  - **모델 규칙(모든 툴):** 원점 = 툴 자체의 장착면, **+Z는 툴 끝 방향**, mm, 날은 모델 x 방향(45° 슬라이서: 45° 대각선, `settings.json`의 `blade_angle` 45). 끝은 모델 z 135(슬라이서, 스탬프)와 150(45° 슬라이서). GH가 `tool_changer`를 더함(GoFa 39 mm, PoWa 0).
  - **폴더로 툴 데이터 선택:** `settings.json`의 각 TCP에는 `models` 폴더가 있고, Tool 컴포넌트는 모델 폴더로 TCP를 고르며 끝이나 날이 맞지 않으면 멈춥니다. 스크립트는 `t_...` 이름이 아니라 **작업 종류**로 동작을 고릅니다.
  - **볼트 패턴:** 기존 툴은 지름 50 mm 원 위 45° 위치에 구멍 4개, 새 육각 스탬프는 0° / 60° 위치에 M6 6개, PoWa 플랜지는 구멍 6개. 따라서 기존 툴은 **볼트 2개**로만 고정 가능(강사 승인 필요; 구멍 Ø4.9 mm)하고, 45° 슬라이서는 일반 슬라이서와 같은 회전을 가질 수 없으므로 위 `t_Carve45` 회전은 **펜던트 조그 확인**이 필요합니다(Tool 좌표계, +X가 날을 따라 움직여야 함).
  - **하중:** PoWa 툴 데이터는 아직 임시값(1 kg, [0, 0, 1]); 툴 무게를 재야 합니다. 육각 스탬프는 기존 툴보다 무겁습니다(속이 찬 부피 271-346 cm³).
  - **스탬프 헤드(9일):** 헤드는 플랜지를 마주 보았을 때 반시계 30° 돌아간 상태로 볼트 고정되며, 모델도 그렇게 되어 있습니다; `t_Stamp` 자체는 회전 없음. `sand_design_stamping.gh`의 **Stamp tools** 컴포넌트가 헤드의 패드를 읽고 패턴 꼭짓점에 맞는 회전을 계산합니다(현재 육각형 0°, 마름모 −90°, 삼각형 60°).

### 2.3 Motions (library) / 동작 (라이브러리)
| Char | Class | What it does / 동작 |
|---|---|---|
| `P` | `Press` | one press / 한 번 누르기 |
| `R` | `Rock` | press, then press again with the opposite tilt (+ extra depth); tilt 0 = two identical presses / 누른 뒤 반대 기울기로 다시 누르기; 기울기 0 = 같은 누르기 두 번 |
| `S` | `PressShift` | press, slide by shift, press again / 누르고 옆으로 이동해 다시 누르기 |
| `T` | `Twist` | press, then twist while pressing deeper / 누르고 비틀며 더 깊이 |
| `L` | `PlateRock` | straight down, rock +/- plate angle about the tip, back, lift / 수직으로 누르고 끝점 기준 +/- 흔들기 |
| `1` | `SidePress` | carve: centre -> one side -> centre / 카빙: 중앙 -> 한쪽 -> 중앙 |
| `2` | `DoublePress` | carve: centre -> one side -> other side -> centre / 중앙 -> 한쪽 -> 반대쪽 -> 중앙 |
| `3` | `Zigzag` | carve: alternating side poses, stays in the sand / 좌우 교대, 모래 속에 머묾 |
| `4` | `Drag` | carve: passes through the centre, stays in the sand / 중앙 통과, 모래 속에 머묾 |
| `5` | `CurveStamp` | carve: down, press, up / 내려가서 누르고 올라옴 |
| `-` | | point left out (a drag runs through it) / 점 생략 (드래그는 통과) |

- Carving along one curve = one `CarvePath` (it carries its TCP name, `t_Carve` or `t_Carve45`). A drag (4) or zigzag (3) keeps the blade in the sand to and from its neighbours; 5 always lifts; **Continuous** makes 1 and 2 stay in too.
- 한 커브의 카빙 = `CarvePath` 하나(TCP 이름 `t_Carve` 또는 `t_Carve45`를 가짐). 드래그(4)나 지그재그(3)는 이웃 점까지 날을 모래 속에 유지; 5는 항상 들어 올림; **Continuous**를 켜면 1과 2도 모래 속에 머뭅니다.
- Every operation gives `get_targets()` = (frame, speed, kind), kind = `travel` (at the travel height), `hover` (8 mm above the sand), `work` (in the sand). With the new focus, most jobs will use `P` (one motion for all points).
- 모든 작업은 `get_targets()` = (frame, speed, kind)를 줍니다. kind = `travel`(이동 높이), `hover`(모래 위 8 mm), `work`(모래 속). 새 방향에서는 대부분의 작업이 `P`(모든 점에 같은 동작)를 씁니다.

### 2.4 Checks and limits / 검사와 제한
| Limit | Where | Value now |
|---|---|---|
| Max lean from vertical / 수직에서 최대 기울기 | 04, Max angle | 45° |
| Lowest blade tip / 날 끝 최저 높이 | 04, Min above floor | floor + 5 mm (z -68) |
| Curve ends near walls / 벽 근처 커브 끝 | 02 / 02b, Edge margin | 40 mm |
| Tool distance to the walls (below the wall top) / 벽과의 거리 | 02, Wall clearance | 1 mm |
| Tool clearance above the walls while travelling / 이동 시 벽 위 여유 | 05, Travel clearance | 23 mm (travel height 23.0 carving, 27.5 stamps) |
| Stamps near a wall: turned in 15° steps up to 180°, else left out / 벽 근처 스탬프: 15°씩 회전, 안 되면 제외 | 05 | Stamps check panel |
| Carving never turns; a curve that hits a wall is left out / 카빙은 회전하지 않음; 벽에 닿는 커브는 제외 | 05 | Carving check panel |
| Sender, before connecting: every TCP `on_robot`, every target inside the box and above the floor / 송신기, 연결 전 | `send_to_robot_abb.py` | stops |
| Sender, before `go`: stored tool and box frame vs `settings.json` / 송신기, `go` 전: 저장된 툴과 박스 좌표계 비교 | `send_to_robot_abb.py` | stops above 1 mm / 1° |

### 2.5 Sending / 송신
- **EN, 9 December.** One sender for everything. `JOB` now = `data/out_stamps_3.json` (the job that ran on the real PoWa). Each stamp head (`stamp_shape`) counts as its own tool: at a head change the robot lifts to `swap_z`, makes a joint move to **`swap_joints` [135, 10, 10, 0, −20, 0]** (beside the left wall, about 5-8 s), waits for `go`, and moves back; a job with several heads stops before connecting while `swap_joints` is empty. The sender prints `Target: real` or `robotstudio` from the active `robot_ip` line of `docker/docker-compose.yml`, and logs go to `data/logs/run_<date>_<time>_<real|robotstudio>.csv`. Press speed 20 mm/s, accel 30 % in `settings.json` (the RobotStudio rehearsal used 50 %). Step-by-step use: `Handover.md` section 4.
- **KO, 12월 9일.** 모든 작업에 송신기 하나. `JOB` = `data/out_stamps_3.json`(실제 PoWa에서 실행된 작업). 스탬프 헤드(`stamp_shape`)마다 별도 툴로 처리: 헤드 교체 시 `swap_z`로 올라가 **`swap_joints` [135, 10, 10, 0, −20, 0]**(왼쪽 벽 옆, 약 5-8초)로 관절 이동, `go` 대기 후 복귀; `swap_joints`가 비어 있으면 헤드가 여러 개인 작업은 연결 전에 멈춤. 송신기는 `docker/docker-compose.yml`의 활성 `robot_ip` 줄로 `Target: real` 또는 `robotstudio`를 출력하고, 로그는 `data/logs/run_<날짜>_<시간>_<real|robotstudio>.csv`. 누르기 속도 20 mm/s, `settings.json`의 가속 30 %(RobotStudio 리허설은 50 %). 단계별 사용법: `Handover.md` 4장.
- **EN, 8 December (carving).** The sender reads the job named in its `JOB` line (now `data/out_operations_3.json`): change that line with every new export. Travel 150 mm/s, zone `Z20` at the travel height; hovers and presses stop exactly (`fine`); carving targets that stay in the sand `Z1`; work speed from Speed START/END (5 mm/s); acceleration 30 %, max 250 mm/s; turning never faster than 45°/s. Test runs: `lift` 150 = the whole job 150 mm in the air, `count` = only the first operations (set both back to 0). Tool change: the robot lifts to `swap_z` and waits until you type `go`. One CSV log per run in `data/logs/` (not in git; the summaries are in `MY/log/data/`). The PoWa's collaborative speed control limits the tool to 250 mm/s.
- **KO, 12월 8일 (카빙).** 송신 스크립트는 `JOB` 줄에 적힌 작업(현재 `data/out_operations_3.json`)을 읽습니다: 새로 내보낼 때마다 이 줄을 바꾸세요. 이동 150 mm/s, 이동 높이에서 zone `Z20`; 호버와 누르기는 정확히 정지(`fine`); 모래 속에 머무는 카빙 타깃은 `Z1`; 작업 속도는 Speed START/END(5 mm/s); 가속 30 %, 최대 250 mm/s; 회전은 45°/초 이하. 테스트 실행: `lift` 150 = 전체 작업을 150 mm 공중에서, `count` = 처음 몇 개 작업만(끝나면 둘 다 0으로). 툴 교체: 로봇이 `swap_z`로 올라가 `go`를 입력할 때까지 기다림. 실행마다 `data/logs/`에 CSV 로그(git 제외; 요약은 `MY/log/data/`). PoWa의 협동 속도 제어는 툴 속도를 250 mm/s로 제한합니다.

---

## 3. The GH files / GH 파일
### 3.1 Stamping (main 9-11 December, reference only since 14 December) / 스탬핑 (12월 9-11일 주 파일, 12월 14일부터 참고만): `sand_design_stamping.gh`

```
01 BOX ─> 02 SHARED-VERTEX PATTERN ─> 03 STAMP VALUES ─> 04 STAMP PLANES + OPERATIONS
   ─> 05 STAMP TOOL + TRAVEL CHECK ─> 07 STAMP JOB + EXPORT ─> data/<file_name> ─> send_to_robot_abb.py
                                  └─> 06 FABRIC CONTACT PREVIEW, 08 PREVIEW (previews only)
```

| Group | Components | Main inputs / 주요 입력 |
|---|---|---|
| 01 BOX | Box | `data/settings.json`; **Sand / fabric level Z [mm]** |
| 02 SHARED-VERTEX PATTERN | Shared-vertex pattern | Triangle side (40 = the head set), Count X / Y, area X/Y Start/End, edge margin, Pattern graph, transition centre / width, optional guide curve |
| 03 STAMP VALUES | Stamp values | Press depth `start,end`, Speed START/END, Motion graph, Min above floor |
| 04 STAMP PLANES + OPERATIONS | Stamp centre planes + order, Stamp operations | Stamp order (X first / Y first); head turns from 05 |
| 05 STAMP TOOL + TRAVEL CHECK | Stamp tools, Travel + check / stamps | Hexagon / Rhombus / Triangle model panels, wall clearance (5), travel clearance |
| 06 FABRIC CONTACT PREVIEW | Fabric contact preview | preview only (no physics) |
| 07 STAMP JOB + EXPORT | Stamp job + export | `file_name` (new each time), Export |
| 08 PREVIEW | Preview geometry, Stamp order diagram | colours, visibility, order numbers |

- **EN.** 11 script components, 679 lines (JW's original: 738), about 1.5 s per full solve (9 Dec snapshot). Order: all hexagons, then rhombi, then triangles (one head change between groups); within a group, rows (or columns), the next stamp sharing a corner where possible.
- **KO.** 스크립트 컴포넌트 11개, 679줄(JW 원본: 738), 전체 계산 약 1.5초(9일 기록). 순서: 육각형 전부, 그다음 마름모, 그다음 삼각형(그룹 사이 헤드 교체 1회); 그룹 안에서는 행(또는 열) 순서, 가능하면 꼭짓점을 공유하는 다음 스탬프.

### 3.2 Carving (backup since 9 December) / 카빙 (12월 9일부터 백업): `MY/sand_design.gh`

Three carve components are disabled (user's choice). The description below is the 8 December state.
카빙 컴포넌트 3개는 꺼져 있습니다(사용자 선택). 아래 설명은 12월 8일 상태입니다.

```
01 BOX ─> DESIGN INPUT: Design curves (02 Grid, 02b Sine curves, or your own) ─> Curve order ─> 04 Carve stations
   ─> 03 Gradient position ─> 04 Motion values (carve) ─> 04 Curve operations ─> 05 Travel + check (carve / stamps)
   ─> 07 Job + export ─> data/<file_name>.json ─> send_to_robot_abb.py
                     └─> 06 Imprint, 06B Surface estimate, 08 Preview geometry (previews only)
```

| Group | Components | Main inputs / 주요 입력 | Output |
|---|---|---|---|
| 01 BOX | Box | `data/settings.json` | folder, box size, panels |
| DESIGN INPUT (red) | Curve order | **Design curves** (list), Sand Z, Work points per curve, Curve order (As drawn / Centre out / Outside in), Order centre (optional point) | ordered curves, `index`, `reference` |
| 02 GRID + CURVES | Grid | counts, gaps START/END + Spacing graph, Row shift + graph, Layout direction, Fit to area, Edge margin, Area X/Y, Wall clearance, Curves along, Wave graph / amplitude / phase | points, curves |
| 02b SINE CURVES | Sine curves | curve count, waves per curve, amplitude, phase step, variation graph | curves (test design) |
| 03 MOTION VALUES | Gradient position + panels | Depth, Extra depth, Tilt, Rotation, Press angle, Press shift, Shift direction, Twist (`start,end`), Speed START/END, Motion graph, Spatial gradient / direction / guide curve | `u` along each curve or across the box |
| 04 CURVE OPERATIONS | Carve stations, Motion values (carve), Curve operations | Z graph, Min above floor, Large/Medium every, Large/Medium/Small **pattern** and **depth**, Attractor, Continuous, Side, Max angle, Follow tolerance / angle, Max point spacing, same_direction | carving, stamps |
| 05 TRAVEL + CHECK | Tool, Travel + check (stamps / carve) | Stamp model, Carve model, Travel clearance, Max turn, Turn step, Turn stamps / carving, Preview targets | checked jobs, tool preview, check panels |
| 06 IMPRINT | Imprint | Update imprint, resolution | flat-sand imprint |
| 06B ESTIMATED SURFACE | Surface estimate | Update surface (**off while designing**, 5-8 s per update), resolution, pileup, spread, slope, settle steps / stop, side preview offset | uncalibrated surface preview |
| 07 JOB + EXPORT | Job + export | **Job** (Carving / Stamps / Both), `file_name`, Export button | `data/<file_name>.json` |
| 08 PREVIEW | Preview geometry + swatches | plane size, colours, visibility | all previews |

- **EN.** Size classes use the **drawn** index `c` of each design curve: `c % Large every == 0` -> large, else `c % Medium every == 0` -> medium, else small. Curve order changes only the robot order. Each work point takes the next character of its size's pattern. Carving runs first, then stamps, both in the curve order. The point-based path (grids, design points, point order, hex stamps) will be added next to this chain in Stage 3; the curve path stays.
- **KO.** 크기 분류는 각 디자인 커브의 **그린 순서** 번호 `c`를 씁니다: `c % Large every == 0` -> large, 아니면 `c % Medium every == 0` -> medium, 나머지는 small. Curve order는 로봇 순서만 바꿉니다. 각 작업점은 해당 크기 패턴의 다음 문자를 받습니다. 카빙 먼저, 그다음 스탬프, 둘 다 커브 순서대로. 점 기반 경로(격자, 디자인 점, 점 순서, 육각 스탬프)는 Stage 3에서 이 흐름 옆에 추가되며, 커브 경로는 유지됩니다.

---

## 4. How to add or change design inputs / 디자인 입력 추가·변경 방법

Golden rule: **design in the box frame, change one group at a time, test, then export.**
원칙: **박스 좌표계에서 디자인하고, 한 번에 한 그룹만 바꾸고, 테스트한 뒤 내보내기.**

| I want to / 하고 싶은 것 | Do this / 방법 |
|---|---|
| **Use my own drawn curves** / **직접 그린 커브 사용** | Draw them in Rhino **in box coordinates** (x 0-401, y 0-599), reference them into **Design curves** (DESIGN INPUT, list; the list order = the drawn index = size class). Curve z is ignored. / Rhino에서 **박스 좌표로** 그려 **Design curves**에 참조(목록 순서 = 그린 번호 = 크기 분류). 커브 z는 무시 |
| Another robot order / 다른 로봇 순서 | Curve order value list; optional Order centre point / Curve order 값 목록; 선택: Order centre 점 |
| Move or shrink the design area / 디자인 영역 이동·축소 | 02: Area X/Y start/end, Edge margin (keep about 40 mm for carving: the blade reaches 25-30 mm past each curve end) / 02: Area X/Y, Edge margin(카빙은 약 40 mm 유지) |
| Change what happens at each point / 점마다 작업 변경 | 04: Large / Medium / Small pattern panels and Large/Medium every |
| Deeper or shallower / 더 깊게·얕게 | Carving: Large/Medium/Small depth. Stamps: Depth, Extra depth, Tilt (a tilted face presses deeper at its edge). Surface: Sand Z (measure it!), Z graph. Hard limit: Min above floor |
| Faster / 더 빠르게 | 03: Speed START/END (work speed). Travel speed: `travel_speed` in `data/settings.json` |
| **A new stamp motion** / **새 스탬프 동작** | (1) Library: a subclass of `Stamp` with `get_poses()`; add it to `OPERATIONS`. (2) Curve operations: a free letter in `MOTIONS`. (3) Fake robot test. |
| **A new carve type** / **새 카빙 종류** | (1) Library: a subclass of `CarveStation` with `poses(index)`, `STAYS_IN` / `LIFTS`; add it to `STATIONS`. (2) Curve operations: a free digit in `STATIONS`. (3) Test. |
| A new motion value / 새 동작 값 | (1) Panel `start,end` in 03. (2) Motion values (carve): one `at(...)` line + an output. (3) Curve operations: a tree input. (4) Library: stored in the class `params()`. |
| **A new tool** / **새 툴** | Model it by 2.2. Same TCP as an existing family: put it in that family's folder. A new family: its own folder, its own `settings.json` entry (`models`, `blade_angle`), and its own tool data **on the robot first** (instructor). Then set the Stamp model / Carve model panel in 05. |
| Send it / 보내기 | 07: Job, `file_name` (new name each time), Export. Set the sender's `JOB` line. Fake robot: `python tests/run_fake.py data/<file>.json real`. The real robot only with the instructor, step by step (`no` → `lift` 150 / `count` 1 → in the sand). |

---

## 5. Style rules / 스타일 규칙

**EN.** The style follows the reference scripts in `MY/ref_scripts/` (`sample_gh_1.gh`, `send_to_robot_test.py`).
1. **GH components: plain scripts**, no `Script_Instance` class; inputs are used by name, outputs are assigned variables. A function only when it is used more than once (under `# DEFINITIONS` at the top).
2. **Annotation:** numbered sections (`# 1. ...`) and **one short comment per step saying what it is for**. No long docstrings, no header blocks listing inputs.
3. **Lean:** few lines; checks only where a wrong value could really cause harm (robot safety, bounds, angles, Rhino hanging).
4. **Every design value is an external slider, panel, value list or Graph Mapper**, never hard-coded; English labels with units, e.g. `Depth [mm]`. Fixed non-design limits (computation limits, display colours) are named constants at the top.
5. New inputs: **No Type Hint**, the right access (item / list / tree), faint wires, objects in the right numbered group.
6. Choose behaviour by **operation type**, never by a tool-data name.
7. Shared code goes in `src/sand_operation_abb.py` (one class per motion, `to_dict` / `from_dict`); GH components load it from `src/` next to the GH file and drop it from memory first (`sys.modules.pop("sand_operation_abb", None)`).
8. Trees: `ghpythonlib.treehelpers`, or `[list(b) for b in tree.Branches]` when path depths differ. f-strings.
9. **Change procedure:** record the current outputs → draft → compare old and new on the live inputs (through to Job + export and the fake robot) → paste → check the live outputs.

**KO.** 스타일은 `MY/ref_scripts/`의 참고 스크립트(`sample_gh_1.gh`, `send_to_robot_test.py`)를 따릅니다.
1. **GH 컴포넌트는 단순 스크립트**: `Script_Instance` 클래스 없음; 입력은 이름으로, 출력은 변수에 대입. 함수는 두 번 이상 쓸 때만(맨 위 `# DEFINITIONS` 아래).
2. **주석:** 번호 섹션(`# 1. ...`)과 **각 단계마다 목적을 말하는 짧은 주석 한 줄**. 긴 docstring이나 입력 목록 헤더 없음.
3. **간결하게:** 적은 줄 수; 검사는 잘못된 값이 실제로 해를 끼칠 곳(로봇 안전, 범위, 각도, Rhino 멈춤)에만.
4. **모든 디자인 값은 외부 슬라이더, 패널, 값 목록, Graph Mapper**; 영어 라벨과 단위, 예: `Depth [mm]`. 고정된 비디자인 한계값(계산 한계, 표시 색)은 맨 위의 이름 있는 상수.
5. 새 입력: **No Type Hint**, 올바른 access(item / list / tree), faint 와이어, 맞는 번호 그룹.
6. 동작은 툴 데이터 이름이 아니라 **작업 종류**로 선택.
7. 공유 코드는 `src/sand_operation_abb.py`에(동작마다 클래스 하나, `to_dict` / `from_dict`); GH 컴포넌트는 GH 파일 옆 `src/`에서 불러오고 먼저 메모리에서 제거(`sys.modules.pop(...)`).
8. 트리: `ghpythonlib.treehelpers`, 또는 경로 깊이가 다를 때 `[list(b) for b in tree.Branches]`. f-string.
9. **변경 절차:** 현재 출력 기록 → 초안 → 실시간 입력으로 이전/새 비교(Job + export와 가짜 로봇까지) → 붙여 넣기 → 실시간 출력 확인.

---

## 6. Rules for people and AIs / 사람과 AI를 위한 규칙

**EN.** Claude Code reads `CLAUDE.md`, Codex reads `AGENTS.md`; both hold the same strict rules. In short:
- **The AI proposes, the person edits.** The AI shows tested code and exactly where it goes; the teammate makes the change. The AI writes a new file only when asked (the day log in `MY/log/` is one: Claude keeps it at the user's request).
- **Never** send anything to the real robot, never change `JW/`, never put numbers into `settings.json` that did not come from the robot (the robot is the master).
- Test on the fake robot (`python tests/run_fake.py`) before saying something works, and say what was tested and where (real robot / RobotStudio / fake robot / in memory).

**KO.** Claude Code는 `CLAUDE.md`를, Codex는 `AGENTS.md`를 읽습니다. 두 파일에 같은 엄격한 규칙이 있습니다. 요약:
- **AI는 제안하고, 사람이 수정합니다.** AI는 테스트한 코드와 정확한 위치를 보여 주고, 팀원이 직접 수정합니다. AI는 요청받았을 때만 새 파일을 만듭니다(`MY/log/`의 일별 기록이 그 예: 사용자 요청으로 Claude가 관리).
- 실제 로봇에 **절대** 아무것도 보내지 않고, `JW/`를 바꾸지 않으며, 로봇에서 온 값이 아닌 숫자를 `settings.json`에 넣지 않습니다(로봇이 기준).
- 작동한다고 말하기 전에 가짜 로봇(`python tests/run_fake.py`)으로 테스트하고, 무엇을 어디서 테스트했는지 밝힙니다(실제 로봇 / RobotStudio / 가짜 로봇 / 메모리).

---

## 7. What comes next / 다음 단계

**From 9 December / 12월 9일부터:** Stage 6 (RobotStudio) is done and Stage 7 has started (first real stamping run). Stages 2 and 3 were replaced by JW's pattern and the Stamp tools component. The open items, in order, are in **`Handover.md` section 6**:
Stage 6(RobotStudio) 완료, Stage 7 시작(첫 실제 스탬핑). Stage 2와 3은 JW의 패턴과 Stamp tools 컴포넌트로 대체되었습니다. 미결 항목은 순서대로 **`Handover.md` 6장**에 있습니다:

| | EN | KO |
|---|---|---|
| 6A | Before the next real run: delete the stray `bs` line in the sender; retire `out_stamps_1/2.json`; corner check on the PoWa; save the real controller's module; pendant +X check per head; weigh the heads; keep the real controller's RRC address and speed control settings | 다음 실제 실행 전: 송신기의 `bs` 줄 삭제; `out_stamps_1/2.json` 정리; PoWa 코너 체크; 실제 컨트롤러 모듈 저장; 헤드별 펜던트 +X 확인; 헤드 무게 측정; 실제 컨트롤러의 RRC 주소와 속도 제어 설정 유지 |
| 6B | Record: measured sand level, imprint depths, photos, head-change time, RobotStudio rehearsal items | 기록: 측정 모래 높이, 자국 깊이, 사진, 헤드 교체 시간, RobotStudio 리허설 항목 |
| 6C | Code and files: accel for real runs (1.37× planned), fake-robot checks with joint moves, sender comments, `t_Stamp` note, `CLAUDE.md` / `AGENTS.md` file name, guide Part A / B0 for the PoWa, `.gitignore` backups, GH tidy-up | 코드와 파일: 실제 실행 가속(계획의 1.37배), 관절 이동이 있는 가짜 로봇 검사, 송신기 주석, `t_Stamp` 메모, `CLAUDE.md` / `AGENTS.md` 파일 이름, PoWa용 가이드 Part A / B0, `.gitignore` 백업, GH 정리 |
| 6D | Later: carving on the PoWa, final head set, point Z as depth, other stamp motions, merging the GH files | 나중에: PoWa에서 카빙, 최종 헤드 세트, 점 Z 깊이, 다른 스탬프 동작, GH 파일 통합 |

The 8 December plan, kept for reference / 12월 8일 계획(참고용):

| Stage | EN | KO |
|---|---|---|
| 1 | **PoWa robot numbers:** instructor (bolts, 2-bolt hold, speed limits); save the tool module from the **real** controller; pendant jog check of each tool's direction; weigh the tools; then update `settings.json` (`wobj`, TCPs, `tool_changer` 0, loads) | **PoWa 로봇 숫자:** 강사(볼트, 2볼트 고정, 속도 제한); **실제** 컨트롤러에서 툴 모듈 저장; 펜던트 조그로 각 툴 방향 확인; 툴 무게 측정; 그다음 `settings.json` 수정(`wobj`, TCP, `tool_changer` 0, 하중) |
| 2 | **Tool component for flat stamps:** keep the blade check for carving tools, check only the face centre for stamps; stamp model from a value list | **평면 스탬프용 Tool 컴포넌트:** 카빙 툴은 날 검사 유지, 스탬프는 면 중심만 검사; 스탬프 모델은 값 목록에서 |
| 3 | **Point design path:** Point grid (Regular / Diagrid / Hexagrid, Cell size [mm]), Design points plug, Point order (Z height, attractor distance with the box centre as default, rows / serpentine), Point stamps (one motion, depth from Z, turn aligned to the grid, one stamp per job) | **점 디자인 경로:** Point grid(Regular / Diagrid / Hexagrid, Cell size [mm]), Design points 입력, Point order(Z 높이, 어트랙터 거리(기본 박스 중심), 행 / 지그재그), Point stamps(동작 하나, Z로 깊이, 격자에 맞춘 회전, 작업당 스탬프 하나) |
| 4 | **Merge the parallel GH files** into `sand_design.gh` | **병렬 GH 파일**을 `sand_design.gh`에 통합 |
| 5 | Log data in the pipeline (path length and time per operation in the export; optional measured positions) | 파이프라인에 기록 데이터 추가(내보내기에 작업별 경로와 시간; 선택: 측정 위치) |
| 6 | **RobotStudio on the CRB 1920:** only the active tool attached, `b_RRC_AutoIPAddress` TRUE, Docker to RobotStudio and back; check reach (far corners about 1.27 m), joints, wrist near the walls | **CRB 1920으로 RobotStudio:** 사용하는 툴만 부착, `b_RRC_AutoIPAddress` TRUE, Docker를 RobotStudio로 전환 후 되돌리기; 도달 거리(먼 코너 약 1.27 m), 관절, 벽 근처 손목 확인 |
| 7 | **Real PoWa:** air test per stamp, corner check, **measure Sand Z on the new box**, stamp job step by step, measure imprint depths, **photos**, send the logs | **실제 PoWa:** 스탬프별 에어 테스트, 코너 체크, **새 박스의 모래 높이 측정**, 단계별 스탬프 작업, 자국 깊이 측정, **사진**, 로그 전달 |
| 8 | Later: carving on 2 bolts if needed, faster rocks / side presses, housekeeping, sand scanning, guide Part A and `MY/robot_setup.md` for the PoWa | 나중에: 필요 시 볼트 2개로 카빙, 더 빠른 rock / 사이드 프레스, 정리 작업, 모래 스캔, PoWa용 가이드 Part A와 `MY/robot_setup.md` |

Full details: `MY/conversations/Handover.md` (current use and open items), `MY/conversations/abb_robot_guide_and_progress.md` (robot setup; B0 is still the 7 December state) and `MY/conversations/conversation_02.md`; day log: `MY/log/project_log.md`.
자세한 내용: `MY/conversations/Handover.md`(현재 사용법과 미결 항목), `MY/conversations/abb_robot_guide_and_progress.md`(로봇 설정; B0는 아직 12월 7일 상태)와 `MY/conversations/conversation_02.md`; 일별 기록: `MY/log/project_log.md`.
