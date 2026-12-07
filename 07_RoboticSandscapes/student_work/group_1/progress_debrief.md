# Progress debrief / 진행 요약 — Group 1, Robotic Sandscapes (ABB GoFa)

State: 5 December 2026, commit `c58edce` and later. Paths start from `07_RoboticSandscapes/student_work/group_1/`.
기준: 2026년 12월 5일, 커밋 `c58edce` 이후. 모든 경로는 `07_RoboticSandscapes/student_work/group_1/` 기준입니다.

| You want to / 하려는 일 | Read / 읽을 곳 |
|---|---|
| Know what changed since Friday / 금요일 이후 변경 사항 | Section 1 |
| Know how the system works now / 현재 시스템 구조 | Sections 2 and 3 |
| Add or change a design input / 디자인 입력 추가·변경 | Section 4 |
| Write code that fits / 코드 스타일 | Section 5 |
| Use an AI (Claude, Codex) / AI 사용 | Section 6, `CLAUDE.md`, `AGENTS.md` |
| Robot setup, full history / 로봇 설정과 전체 기록 | `MY/conversations/abb_robot_guide_and_progress.md` |

---

## 0. In short / 요약

**EN.** `sand_design.gh` was rewritten from scratch into a lean file: about 430 lines of Python in 10 small components, down from about 7,700 lines (components + helper files + library). One design output now drives everything: the **grid rows (or columns) become the design curves**, the curves are sorted into large / medium / small by index, and **every work point on a curve gets one character: a digit makes a carve, a letter makes a stamp**. Carving runs first, then stamping. The motions live in one library, `src/sand_operation_abb.py` (one class per motion). The new sender `send_to_robot_abb.py` sends the exported `data/out_operations.json`. Everything is tested on a **fake robot only**; the new tool data is calculated but **not yet stored on the robot**, so the sender refuses to run.

**KO.** `sand_design.gh`를 처음부터 다시 작성했습니다. 약 7,700줄(컴포넌트 + 헬퍼 파일 + 라이브러리)이던 코드를 작은 컴포넌트 10개, 약 430줄로 줄였습니다. 이제 하나의 디자인 출력이 모든 것을 결정합니다: **격자의 행(또는 열)이 디자인 커브가 되고**, 커브는 순서(index)에 따라 large / medium / small로 나뉘며, **커브 위의 각 작업점은 문자 하나를 받습니다: 숫자는 카빙, 영문자는 스탬프**입니다. 카빙을 먼저 하고, 그다음 스탬프를 합니다. 동작(motion)은 라이브러리 `src/sand_operation_abb.py` 하나에 있습니다(동작마다 클래스 하나). 새 송신 스크립트 `send_to_robot_abb.py`가 내보낸 `data/out_operations.json`을 보냅니다. 모든 것은 **가짜 로봇(fake robot)에서만** 테스트했습니다. 새 툴 데이터는 계산되었지만 **아직 로봇에 저장되지 않았으므로** 송신 스크립트는 실행을 거부합니다.

---

## 1. What changed since Friday / 금요일 이후 변경 사항

### Friday 4 December / 12월 4일 (금)
- **EN.** JW's carving update merged into `sand_design.gh` (carving along curves with the slicer, keyframe stamp output, Plate Rock, angles up to 80 deg). `data/settings.json` became the one reference file. Commits `782230c`, `ca221cb`.
- **KO.** JW의 카빙 업데이트를 `sand_design.gh`에 통합했습니다(슬라이서로 커브를 따라 카빙, 키프레임 스탬프 출력, Plate Rock, 최대 80도 각도). `data/settings.json`이 유일한 기준 파일이 되었습니다. 커밋 `782230c`, `ca221cb`.

### Saturday 5 December / 12월 5일 (토)
| What / 무엇 | EN | KO |
|---|---|---|
| Shovel | Shovel design removed (`design.gh` kept only as a template for the letter-pattern idea) | 삽(shovel) 디자인 삭제 (`design.gh`는 문자 패턴 아이디어의 템플릿으로만 유지) |
| Force | Force sensing dropped: press to a set depth, with a bounds check instead | 힘 센싱 제외: 정해진 깊이로 누르고, 대신 범위 검사 |
| Design file | `sand_design.gh` rewritten (Stage 9). Old version: `MY/backup_before_lite_2026-12-05/` (reference only, does not run there) | `sand_design.gh` 재작성 (Stage 9). 이전 버전: `MY/backup_before_lite_2026-12-05/` (참고용, 그 위치에서는 실행 안 됨) |
| One design output | Grid rows/columns -> curves (optional wave) -> per work point a carve (digit) or stamp (letter) | 격자 행/열 -> 커브 (웨이브 선택) -> 작업점마다 카빙(숫자) 또는 스탬프(영문자) |
| Order | Carving first, then a pause to swap to the stamp tool, then stamps | 카빙 먼저, 툴 교체를 위해 일시 정지, 그다음 스탬프 |
| Library | `src/sand_operation_abb.py` rewritten: one small class per motion (353 lines, was 1,680) | `src/sand_operation_abb.py` 재작성: 동작마다 작은 클래스 하나 (353줄, 이전 1,680줄) |
| Tools | `tools/single/slice_1-3` = stamping tools, `tools/slicer/slice_4-6` = carving tools. All share one TCP at the blade tip | `tools/single/slice_1-3` = 스탬프 툴, `tools/slicer/slice_4-6` = 카빙 툴. 모두 날 끝의 같은 TCP 사용 |
| Settings | `data/settings.json` simplified: `t_Carve`, `t_Stamp` (+ old shovel TCPs for the air test), `on_robot` flag, faster travel | `data/settings.json` 단순화: `t_Carve`, `t_Stamp` (+ 에어 테스트용 이전 삽 TCP), `on_robot` 플래그, 더 빠른 이동 |
| Sender | `send_to_robot_abb.py` rewritten (161 lines, was 265) | `send_to_robot_abb.py` 재작성 (161줄, 이전 265줄) |
| Tests | Fake robot in the repo: `tests/run_fake.py` | 저장소 안의 가짜 로봇: `tests/run_fake.py` |
| Removed | `src/ref_python/` helpers, quad head assignment, CarveMapping, the stored 600 x 400 carving curves | `src/ref_python/` 헬퍼, 쿼드 헤드 배정, CarveMapping, 저장된 600 x 400 카빙 커브 |

---

## 2. Key specifications / 핵심 사양

### 2.1 Space / 공간
- **Work object `ob_MAS_Sandbox`** = the GH world. Origin = near right **top inside corner** of the box (seen from the robot). **x** away from the robot (short side, **401 mm**), **y** to the left (long side, **599 mm**), **z** up. **Wall top z = 0**, floor z = -73. Box size only in `data/settings.json` (`box`); the GH reads it.
- **작업 좌표계 `ob_MAS_Sandbox`** = GH의 월드 좌표계. 원점 = 로봇에서 본 박스의 **오른쪽 앞, 안쪽 윗모서리**. **x**는 로봇에서 멀어지는 방향(짧은 변, **401 mm**), **y**는 왼쪽(긴 변, **599 mm**), **z**는 위. **벽 윗면 z = 0**, 바닥 z = -73. 박스 크기는 `data/settings.json`(`box`)에만 있고 GH가 읽습니다.
- Units: mm, mm/s, degrees. A **surface frame** sits on the sand with its **z-axis pointing down into the sand**; its x-axis runs along the curve.
- 단위: mm, mm/s, 도(degree). **표면 프레임**은 모래 위에 있고 **z축은 모래 속(아래)** 을 향하며, x축은 커브를 따라갑니다.

### 2.2 Tools and TCPs / 툴과 TCP
| | Carving / 카빙 | Stamping / 스탬프 |
|---|---|---|
| Models | `tools/slicer/slice_4-6` (.3dm for GH, .sat for RobotStudio) | `tools/single/slice_1-3` |
| TCP name | `t_Carve` | `t_Stamp` |
| TCP (flange coordinates) | point [0, 0, 135], quaternion [0.7071068, 0, 0, 0.7071068] | same / 동일 |
| Load (estimated) | 0.1 kg at [0, 0, 42] | 0.1 kg at [0, 0, 43] |
| On the robot? | **No** (`on_robot: false`) | **No** |

- **Model convention (all tools, future tools too):** origin = centre of the flange face, **+Z out of the flange towards the tip**, millimetres, blade along model x, blade tip at z = 135, adapter included. The UR10e wrist layer `RobotWrist` is ignored by the GH (same bolt holes as the GoFa). The tool is mounted turned 90 deg (at joint 6 = 0 the blade lies along box y), so only the robot tool data carries that turn (quaternion above); the GH needs no change.
- **모델 규칙 (모든 툴, 앞으로의 툴 포함):** 원점 = 플랜지 면의 중심, **+Z는 플랜지에서 툴 끝 방향**, 밀리미터, 날은 모델 x 방향, 날 끝은 z = 135, 어댑터 포함. UR10e 손목 레이어 `RobotWrist`는 GH가 무시합니다(GoFa와 볼트 구멍 동일). 툴은 90도 돌려서 장착됩니다(조인트 6 = 0일 때 날이 박스 y 방향). 이 회전은 로봇 툴 데이터(위 쿼터니언)에만 들어가며 GH는 바꿀 필요가 없습니다.

### 2.3 Motions (library) / 동작 (라이브러리)
| Char | Class | What it does / 동작 |
|---|---|---|
| `P` | `Press` | one press / 한 번 누르기 |
| `R` | `Rock` | press, then press again with the opposite tilt (+ extra depth) / 누른 뒤 반대 기울기로 다시 누르기 |
| `S` | `PressShift` | press, slide by shift, press again / 누르고 옆으로 이동해 다시 누르기 |
| `T` | `Twist` | press, then twist while pressing deeper / 누르고 비틀며 더 깊이 |
| `L` | `PlateRock` | straight down, rock +/- plate angle about the tip, back, lift / 수직으로 누르고 끝점 기준 +/- 흔들기 |
| `1` | `SidePress` | carve: centre -> one side -> centre / 카빙: 중앙 -> 한쪽 -> 중앙 |
| `2` | `DoublePress` | carve: centre -> one side -> other side -> centre / 중앙 -> 한쪽 -> 반대쪽 -> 중앙 |
| `3` | `Zigzag` | carve: alternating side poses, stays in the sand / 좌우 교대, 모래 속에 머묾 |
| `4` | `Drag` | carve: passes through the centre, stays in the sand / 중앙 통과, 모래 속에 머묾 |
| `5` | `CurveStamp` | carve: down, press, up / 내려가서 누르고 올라옴 |
| `-` | | point left out (a drag runs through it) / 점 생략 (드래그는 통과) |

- Carving along one curve = one `CarvePath` (its stations in order, drags along the curve between them or lifts). A drag (4) or zigzag (3) keeps the blade in the sand to and from its neighbours; 5 always lifts; **Continuous** makes 1 and 2 stay in too.
- 한 커브의 카빙 = `CarvePath` 하나 (스테이션 순서대로, 사이를 커브를 따라 드래그하거나 들어 올림). 드래그(4)나 지그재그(3)는 이웃 점까지 날을 모래 속에 유지; 5는 항상 들어 올림; **Continuous**를 켜면 1과 2도 모래 속에 머뭅니다.
- Every operation gives `get_targets()` = (frame, speed, kind), kind = `travel` (at the travel height), `hover` (8 mm above the sand), `work` (in the sand).

### 2.4 Checks and limits / 검사와 제한
| Limit | Where | Value now |
|---|---|---|
| Max lean from vertical (measured from z, all targets) / 수직에서 최대 기울기 | 04, Max angle | 45 deg |
| Lowest blade tip / 날 끝 최저 높이 | 04, Min above floor | floor + 10 mm (z -63) |
| Tool distance to the walls (below the wall top) / 벽과의 거리 | 02, Wall clearance | 1 mm |
| Tool clearance above the walls while travelling / 이동 시 벽 위 여유 | 05, Travel clearance | 23 mm |
| Stamps near a wall: turned 0, +15, -15 ... up to 180 deg, else left out / 벽 근처 스탬프: 회전 후 안 되면 제외 | 05 | warning + Stamps check panel |
| Carving never turns (the blade follows the curve); a curve that hits a wall is left out / 카빙은 회전하지 않음; 벽에 닿는 커브는 제외 | 05 | warning + Carving check panel |
| Sender: refuses if a TCP is not `on_robot`, or a target is outside the box or below the floor / 송신기 거부 조건 | `send_to_robot_abb.py` | before connecting |

### 2.5 Sending / 송신
- Travel 150 mm/s and zone `Z20` at the travel height; hovers and presses stop exactly (`fine`); carving targets that stay in the sand `Z1`; work speed from Speed START/END (now 5 mm/s); turning never faster than 45 deg/s. First move is a straight line. One CSV log per run in `data/logs/` (not in git).
- 이동 150 mm/s, 이동 높이에서 zone `Z20`; 호버와 누르기는 정확히 정지(`fine`); 모래 속에 머무는 카빙 타깃은 `Z1`; 작업 속도는 Speed START/END(현재 5 mm/s); 회전은 45도/초 이하. 첫 동작은 직선. 실행마다 `data/logs/`에 CSV 로그(git 제외).

---

## 3. The GH file / GH 파일 (`sand_design.gh`)

```
01 BOX ─> 02 GRID + CURVES ─> 04 CURVE OPERATIONS ─> 05 TRAVEL + CHECK ─> 07 JOB + EXPORT ─> data/out_operations.json ─> send_to_robot_abb.py
                               ▲ 03 MOTION VALUES                         └─> 06 IMPRINT (preview)
```

| Group | Components | Main inputs / 주요 입력 | Output |
|---|---|---|---|
| 01 BOX | Box | `data/settings.json` | folder, box size, panels |
| 02 GRID + CURVES | Grid | counts, gaps START/END + Spacing graph, Row shift + graph, Layout direction, Fit to area, Edge margin, Area X/Y start/end (0-1 of the box), Wall clearance, **Curves along** (X rows / Y columns), **Wave graph / amplitude / phase** | points, **curves** |
| 03 MOTION VALUES | (panels) | Depth, Extra depth, Tilt, Rotation, Press angle, Press shift, Shift direction, Twist (`start,end`), Speed START/END, Motion graph | to 04 |
| 04 CURVE OPERATIONS | Carve stations, Motion values (carve), Curve operations | Work points per curve, Z graph, Min above floor, Large/Medium every, Large/Medium/Small **pattern** and **depth**, Attractor, Continuous, Side, Max angle | carving, stamps |
| 05 TRAVEL + CHECK | Tool, Travel + check (stamps), Travel + check (carve) | Stamp model, Carve model, Travel clearance, Max turn, Turn step, Turn stamps/carving, Preview target | checked jobs, tool preview, check panels |
| 06 IMPRINT | Imprint | Update imprint (slow), resolution | sand surface mesh |
| 07 JOB + EXPORT | Job + export | **Job** (Carving / Stamps / Both), **Export JSON** button | `data/out_operations.json` |

- **EN.** Curves are sorted by index `c` (0 = first): `c % Large every == 0` -> large, else `c % Medium every == 0` -> medium, else small. Each work point takes the next character of its size's pattern (the pattern repeats). Stamps sit on the work points, blade along the curve, turned by Rotation, depth from the Depth panel. Carve depth comes from the size's depth panel. Values change along each curve with the Motion graph (0 at the start of the curve, 1 at the end).
- **KO.** 커브는 순서 `c`(0 = 첫 커브)로 분류됩니다: `c % Large every == 0` -> large, 아니면 `c % Medium every == 0` -> medium, 나머지는 small. 각 작업점은 해당 크기 패턴의 다음 문자를 받습니다(패턴은 반복). 스탬프는 작업점 위에 놓이고, 날은 커브 방향, Rotation만큼 회전, 깊이는 Depth 패널. 카빙 깊이는 크기별 depth 패널. 값은 Motion graph에 따라 커브를 따라 변합니다(커브 시작 0, 끝 1).

---

## 4. How to add or change design inputs / 디자인 입력 추가·변경 방법

Golden rule: **design in the box frame, change one group at a time, test, then export.**
원칙: **박스 좌표계에서 디자인하고, 한 번에 한 그룹만 바꾸고, 테스트한 뒤 내보내기.**

| I want to / 하고 싶은 것 | Do this / 방법 |
|---|---|
| Move or shrink the design area / 디자인 영역 이동·축소 | 02: Area X/Y start/end (fractions of the box), Edge margin. Keep Edge margin >= about 30 mm for carving along rows (the 51 mm blade reaches ~25 mm past each curve end) / 02: Area X/Y, Edge margin. 행을 따라 카빙할 때 Edge margin은 약 30 mm 이상 |
| Curves along the long side / 긴 변 방향 커브 | 02: Curves along = "Y: columns". Set Row shift to 0 for straight columns / Row shift를 0으로 하면 곧은 열 |
| Wavy curves / 물결 커브 | 02: Wave graph (0.5 = straight; right-click -> Graph types -> Sine), Wave amplitude, Wave phase (0 = parallel, 0.5 = alternate) |
| **Use my own drawn curves** / **직접 그린 커브 사용** | Draw them in Rhino **in box coordinates** (x 0-401, y 0-599). Add a Curve parameter, reference them, and connect it to Carve stations `curves` instead of Grid `curves` (list access, order = curve index). / Rhino에서 **박스 좌표로** 그리고, Curve 파라미터로 참조해 Carve stations의 `curves`에 연결 |
| Change what happens at each point / 점마다 작업 변경 | 04: the Large / Medium / Small pattern panels (e.g. `24`, `14`, `P4P4`, `2-4`, `PPR`) and Large/Medium every |
| Change the size rule / 크기 규칙 변경 | Curve operations, section 2: the `if c % ... / elif / else` block (3 lines). Propose the change, then edit / 제안 후 수정 |
| Deeper or shallower / 더 깊게·얕게 | Carving: Large/Medium/Small depth (`start,end`). Stamps: Depth, Extra depth (03). Surface level: Z graph, or the `height(u, i)` line in Carve stations. Hard limit: Min above floor |
| Faster / 더 빠르게 | 03: Speed START/END (work speed). Travel speed: `travel_speed` in `data/settings.json` |
| **A new stamp motion** / **새 스탬프 동작** | (1) Library: a subclass of `Stamp` with `get_poses()` returning (surface frame, pose) pairs; add it to `OPERATIONS`. (2) Curve operations: add a free letter to `MOTIONS`. (3) Test on the fake robot. / 라이브러리에 `Stamp` 하위 클래스 + `OPERATIONS` 등록, Curve operations의 `MOTIONS`에 영문자 추가, 가짜 로봇 테스트 |
| **A new carve type** / **새 카빙 종류** | (1) Library: a subclass of `CarveStation` with `poses(index)`; set `STAYS_IN` / `LIFTS`; add it to `STATIONS`. (2) Curve operations: add a free digit to `STATIONS`. (3) Test. |
| A new motion value (e.g. a new range) / 새 동작 값 | (1) Panel `start,end` in 03. (2) Motion values (carve): one `at(...)` line + an output. (3) Curve operations: an input (tree access) + pass it to the class. (4) Library: the class stores it in `params()`. |
| A new tool / 새 툴 | Model it by the convention in 2.2 (TCP at the same place if it should share `t_Carve` / `t_Stamp`). Put it in `tools/single/` or `tools/slicer/`, set the Stamp model / Carve model panel in 05. A different TCP needs a new entry in `settings.json` and on the robot (instructor). |
| Send it / 보내기 | 07: Job -> Export JSON. Then `python tests/run_fake.py` (fake robot). The real robot only with the instructor, after the TCPs are stored (`on_robot: true`). |

---

## 5. Style rules / 스타일 규칙

**EN.** The style follows the reference scripts in `MY/ref_scripts/` (`sample_gh_1.gh`, `send_to_robot_test.py`).
1. **GH components: plain scripts**, no `Script_Instance` class; inputs are used by name, outputs are assigned variables. A function only when it is used more than once.
2. **Annotation:** numbered sections (`# 1. ...`, `# A) ...`) and **one short comment per step saying what it is for**. No long docstrings, no header blocks listing inputs.
3. **Lean:** few lines, simple list comprehensions; checks only where a wrong value could really cause harm (robot safety, the bounds and angle limits). No defensive checking of every input.
4. **Every design value is an external slider, panel, value list or Graph Mapper**, never hard-coded. English labels with units in brackets, e.g. `Depth [mm]`.
5. Wires drawn **faint**; one group per stage, numbered.
6. Shared code goes in `src/sand_operation_abb.py` (one class per motion, `get_poses()` / `poses()` only, `to_dict` / `from_dict`); GH components load it from `src/` next to the GH file and drop it from memory first (`sys.modules.pop("sand_operation_abb", None)`), so the newest saved version always runs.
7. Trees in GH: `ghpythonlib.treehelpers` (`tree_to_list`, `list_to_tree`), or `[list(b) for b in tree.Branches]` when path depths differ.
8. Change one thing, then compare the output before and after (same targets unless the change meant otherwise).

**KO.** 스타일은 `MY/ref_scripts/`의 참고 스크립트(`sample_gh_1.gh`, `send_to_robot_test.py`)를 따릅니다.
1. **GH 컴포넌트는 단순 스크립트**: `Script_Instance` 클래스 없음; 입력은 이름으로 바로 사용, 출력은 변수에 대입. 함수는 두 번 이상 쓸 때만.
2. **주석:** 번호 붙인 섹션(`# 1. ...`, `# A) ...`)과 **각 단계마다 무엇을 위한 것인지 짧은 주석 한 줄**. 긴 docstring이나 입력 목록 헤더는 쓰지 않음.
3. **간결하게:** 적은 줄 수, 단순한 리스트 컴프리헨션; 검사는 잘못된 값이 실제로 해를 끼칠 수 있는 곳(로봇 안전, 범위와 각도 제한)에만.
4. **모든 디자인 값은 외부 슬라이더, 패널, 값 목록, Graph Mapper**로 두고 코드에 고정하지 않음. 라벨은 영어, 단위는 대괄호, 예: `Depth [mm]`.
5. 와이어는 **faint**로; 단계마다 번호 붙은 그룹 하나.
6. 공유 코드는 `src/sand_operation_abb.py`에 (동작마다 클래스 하나, `get_poses()` / `poses()`만, `to_dict` / `from_dict`); GH 컴포넌트는 GH 파일 옆 `src/`에서 불러오고 먼저 메모리에서 제거(`sys.modules.pop(...)`)하여 항상 최신 저장본이 실행되게 함.
7. GH 트리: `ghpythonlib.treehelpers` 또는 경로 깊이가 다를 때 `[list(b) for b in tree.Branches]`.
8. 한 가지를 바꾸고, 바꾸기 전후 출력을 비교.

Example of the style / 스타일 예시 (from the Grid component):

```python
# 1. Design area: a rectangle inside the box, set as fractions of the box, minus the edge margin
x0, x1 = area_x_start * box_x + edge_margin, area_x_end * box_x - edge_margin
y0, y1 = area_y_start * box_y + edge_margin, area_y_end * box_y - edge_margin

# 3. Serpentine order: even rows run +x, odd rows run back
ordered = [p for j, row in enumerate(rows) for p in (row if j % 2 == 0 else row[::-1])]
```

---

## 6. Rules for people and AIs / 사람과 AI를 위한 규칙

**EN.** Claude Code reads `CLAUDE.md`, Codex reads `AGENTS.md`; both files in `group_1/` hold the same strict rules. In short:
- **The AI proposes, the person edits.** The AI shows tested code and exactly where it goes; the teammate makes the change in `sand_design.gh`, the library, the sender or `settings.json`. The AI writes a new file only when asked.
- **Never** send anything to the real robot, never change `JW/`, never put numbers into `settings.json` that did not come from the robot (the robot is the master).
- Test on the fake robot (`python tests/run_fake.py`) before saying something works, and say what was tested.

**KO.** Claude Code는 `CLAUDE.md`를, Codex는 `AGENTS.md`를 읽습니다. `group_1/`의 두 파일에 같은 엄격한 규칙이 있습니다. 요약:
- **AI는 제안하고, 사람이 수정합니다.** AI는 테스트한 코드와 정확한 위치를 보여 주고, 팀원이 `sand_design.gh`, 라이브러리, 송신 스크립트, `settings.json`을 직접 수정합니다. AI는 요청받았을 때만 새 파일을 만듭니다.
- 실제 로봇에 **절대** 아무것도 보내지 않고, `JW/`를 바꾸지 않으며, 로봇에서 온 값이 아닌 숫자를 `settings.json`에 넣지 않습니다(로봇이 기준).
- 작동한다고 말하기 전에 가짜 로봇(`python tests/run_fake.py`)으로 테스트하고, 무엇을 테스트했는지 밝힙니다.

---

## 7. Outstanding steps / 남은 단계

| # | EN | KO |
|---|---|---|
| 1 | Backup of the real robot (instructor) | 실제 로봇 백업 (강사) |
| 2 | Store `t_Carve` and `t_Stamp` on the robot (guide A10) | `t_Carve`, `t_Stamp`를 로봇에 저장 (가이드 A10) |
| 3 | Check the 90 deg mount turn in RobotStudio | RobotStudio에서 90도 장착 회전 확인 |
| 4 | Tool models into RobotStudio (.sat, rotation 0, 0, 90, hide the UR10e wrist) | 툴 모델을 RobotStudio로 (.sat, 회전 0, 0, 90, UR10e 손목 숨기기) |
| 5 | Set `on_robot: true`; air test with `t_Carve` | `on_robot: true` 설정; `t_Carve`로 에어 테스트 |
| 6 | Stage 6: a small job in RobotStudio, then the real robot step by step | Stage 6: RobotStudio에서 작은 작업, 그다음 실제 로봇에서 단계별로 |
| 7 | Weigh the printed tools (now estimated 0.1 kg) | 출력한 툴 무게 측정 (현재 추정 0.1 kg) |

Full details: `MY/conversations/abb_robot_guide_and_progress.md`, section B0.
자세한 내용: `MY/conversations/abb_robot_guide_and_progress.md`, B0 섹션.
