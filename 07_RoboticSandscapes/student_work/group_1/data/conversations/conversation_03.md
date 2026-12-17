# Conversation 03: box frame, tilt file, light ring and sender split / 대화 03: 박스 좌표계, 틸트 파일, 라이트 링, 송신기 분리

Session 10, 10-11 December 2026 / 세션 10, 2026년 12월 10-11일
Branch / 브랜치: `sand-group01` · last commit at the end / 마지막 커밋: `8a73148` (Housekeeping, 11 Dec 23:33)
Paths start from / 경로 기준: `07_RoboticSandscapes/student_work/group_1/`

Related files / 관련 파일: `MY/conversations/Handover.md` (use of the files, open items / 파일 사용법, 미결 항목), `MY/conversations/progress_debrief.md` (system overview / 시스템 개요), `MY/conversations/abb_robot_guide_and_progress.md` (robot setup / 로봇 설정), `MY/conversations/STAMP_TILT_UPDATE_2026-12-11.md` (JW's tilt file / JW의 틸트 파일), `MY/log/project_log.md` (day log, section "10-11 Dec" / 일별 기록), `CLAUDE.md` / `AGENTS.md` (AI rules / AI 규칙).

**Where a statement comes from / 출처:** **Real robot** (PoWa) · **Fake robot** (`tests/run_fake.py`) · **In memory** (computed without the robot / 로봇 없이 계산) · **Git**.

---

## 0. New session: start here / 새 세션: 여기서 시작

**EN**
1. Read this file, sections 1 and 4 first. Then `Handover.md` sections 4 and 4.2.
2. `git status`, `git log --oneline -5`. Trust the files over this text.
3. Do section 4.1 first, then apply / check the tested edits of section 4.4 (P1-P5) and ask for the open decisions listed under it.
4. GH: read the open file through the LAMCP bridge only (never open a `.gh` from a script). The working GH file is now `sand_design_stamping_tilt.gh`.
5. Follow `CLAUDE.md`: propose, the user edits; test on the fake robot or in memory; say what was tested.

**KO**
1. 이 파일의 1장과 4장을 먼저 읽고, `Handover.md` 4장과 4.2를 읽습니다.
2. `git status`, `git log --oneline -5`. 이 글보다 실제 파일을 믿습니다.
3. 4.1을 먼저 하고, 4.4의 테스트된 수정(P1-P5)을 적용·확인하며, 그 아래의 결정 대기 항목을 묻습니다.
4. GH: LAMCP 브리지로 열려 있는 파일만 읽습니다(스크립트로 `.gh`를 열지 않음). 현재 작업 GH 파일은 `sand_design_stamping_tilt.gh`입니다.
5. `CLAUDE.md`를 따릅니다: 제안만 하고 사용자가 수정; 가짜 로봇이나 메모리에서 테스트; 무엇을 테스트했는지 밝히기.

---

## 1. Where things stand / 현재 상태

**EN.** Stamping runs on the real PoWa with JW's **tilt file** (`sand_design_stamping_tilt.gh`, hover height, tilt, vertical fallback) and the new heads **`3leg` / `4leg` / `6leg_stamp`** on the PS tool changer: two full 104-stamp jobs ran in the sand on 11 Dec (press 10 and 20 mm/s; actual / planned 1.24 and 1.27). The **box frame was re-made** (about 3.4 mm lower than on 9 Dec). The **light ring** shows each head's progress (red → green), orange at a head change (blinking while waiting for `go`) and green at the end; it works on the real robot **only with the robot's own light control switched off** (ASI Setting app). The **sender is split**: `send_to_robot_abb.py` (151 lines, sending only) plus `src/abb_checks.py`, `src/abb_moves.py`, `src/abb_lights.py`; on the fake robot it sends exactly the same commands as before; **not yet run on a robot after the split**. The **laser scanner** is planned and shelved. The housekeeping commit moved files into `MY/models/` and `MY/backups/`; two paths broke (section 4.1).

**KO.** JW의 **틸트 파일**(`sand_design_stamping_tilt.gh`, 호버 높이, 기울기, 수직 대체)과 PS 툴 체인저의 새 헤드 **`3leg` / `4leg` / `6leg_stamp`**로 실제 PoWa에서 스탬핑이 실행됩니다: 12월 11일 104개 스탬프 전체 작업 2회가 모래에서 실행(누르기 10, 20 mm/s; 실제/계획 1.24, 1.27). **박스 좌표계를 새로 만들었습니다**(12월 9일보다 약 3.4 mm 낮음). **라이트 링**은 헤드별 진행(빨강 → 초록), 헤드 교체 시 주황(`go`를 기다리는 동안 깜빡임), 끝에 초록을 보여 줍니다; 실제 로봇에서는 **로봇 자체 라이트 제어를 끈 경우에만** 작동합니다(ASI Setting 앱). **송신기가 분리되었습니다**: `send_to_robot_abb.py`(151줄, 송신만)와 `src/abb_checks.py`, `src/abb_moves.py`, `src/abb_lights.py`; 가짜 로봇에서 이전과 완전히 같은 명령을 보냄; **분리 후 아직 로봇에서 실행하지 않음**. **레이저 스캐너**는 계획 후 보류. 정리 커밋이 파일을 `MY/models/`와 `MY/backups/`로 옮겼고, 경로 두 개가 깨졌습니다(4.1).

### Current numbers / 현재 값 (the robot is the master / 로봇이 기준)
| Item / 항목 | Value / 값 | Source / 출처 |
|---|---|---|
| Robot | ABB PoWa CRB 1920-20/1.67, RobotWare 8.2.1, Robots 2.2.1, PoWa ASI 1.0.3 | backup `backinfo.txt` |
| `ob_MAS_Sandbox` | [344.36, 866.16, 711.53], q [0.709399146, 0.004575412, −0.003168727, 0.704784986] | RobotStudio station, loaded on the real PoWa; `settings.json` = module file |
| `t_Stamp` | [−0.000495, −0.000249, 135], q [1, 0, 0, 0]; load **1 kg at [0, 0, 48.7]** on the robot (decision: keep), 0.8 kg at [0, 0, 27.3] in `settings.json` | RobotStudio, real PoWa |
| Heads / 헤드 | `tools/single/3leg_stamp` (triangle), `4leg_stamp` (rhombus), `6leg_stamp` (hexagon); PS tool changer inside the model, tips at z 135, `tool_changer` 0 | In memory (rhino3dm) |
| Job / 작업 | `data/out_stamping_gradient.json`: 104 Press, triangle 46 → rhombus 46 → hexagon 12 | GH export |
| GH inputs now / 현재 GH 입력 | sand Z −25, hover 80 mm, Tilt mode on (centre 5 / outer 35 mm, 0-35°), speed 40 mm/s, wall clearance **2 mm**, min above floor 5 mm | GH snapshot 11 Dec |
| Run options / 실행 옵션 | accel 30 %, `lift` 150, `count` 50 (test values: set to 0 for a real job / 실제 작업 전 0으로) | `settings.json` 11 Dec evening |
| Light ring / 라이트 링 | `lights.enabled` true; red 255, green 65280, orange 20735; colour = 0xBBGGRR, max 8388608 | Real robot |
| Light control / 라이트 제어 | ASI Setting app → Light → **Enabled off** during a job, **on** afterwards | Real robot |

---

## 2. What was done this session / 이번 세션 작업

| # | EN | KO |
|---|---|---|
| 1 | **Open items reviewed** (Handover 6) and cleared where possible: sender comments (C3), `t_Stamp` `_note` deleted (C4), `CLAUDE.md` / `AGENTS.md` name `sand_design_stamping.gh` (C5), `bs` line and Handover section 0 (A1). | **미결 항목 검토**(Handover 6) 및 가능한 것 정리: 송신기 주석(C3), `t_Stamp` `_note` 삭제(C4), `CLAUDE.md` / `AGENTS.md`의 GH 이름(C5), `bs` 줄과 Handover 0장(A1). |
| 2 | **New box frame** (`fc7766e`): taught in RobotStudio, module and `settings.json` identical; the `.rspag` package must never be restored on the real robot (virtual-only RRC address and speed-control settings). Real test worked (user). | **새 박스 좌표계**(`fc7766e`): RobotStudio에서 설정, 모듈과 `settings.json` 동일; `.rspag` 패키지는 실제 로봇에 복원 금지(가상 전용 RRC 주소와 속도 제어 설정). 실제 테스트 성공(사용자). |
| 3 | **JW's tilt file** and library `hover_height` (`a3fe12d`, `9bea49d`); **new heads** `3/4/6leg_stamp` with the PS tool changer; load kept at 1 kg. | **JW의 틸트 파일**과 라이브러리 `hover_height`(`a3fe12d`, `9bea49d`); PS 툴 체인저와 **새 헤드** `3/4/6leg_stamp`; 하중 1 kg 유지. |
| 4 | **Real runs:** two full jobs in the sand (14:50, 16:25) and six light tests at `lift` 150 (day log). | **실제 실행:** 모래에서 전체 작업 2회(14:50, 16:25), `lift` 150 라이트 테스트 6회(일별 기록). |
| 5 | **Laser scanner** (Baumer OADM 13U6475/S35A): questions, datasheet, stage plan; **shelved** (section 4.5). | **레이저 스캐너**(Baumer OADM 13U6475/S35A): 질문, 데이터시트, 단계 계획; **보류**(4.5). |
| 6 | **Light ring:** signals found, colour format and limits tested on the robot, `lights` block, fake robot `SetGroup`, sender fade / orange / blinking / hand-back; all real tests passed with the robot's light control off. | **라이트 링:** 신호 확인, 로봇에서 색 형식과 한계 테스트, `lights` 블록, 가짜 로봇 `SetGroup`, 송신기 페이드 / 주황 / 깜빡임 / 복귀; 로봇 라이트 제어를 끄고 실제 테스트 모두 통과. |
| 7 | **Sender split** in three steps (`abb_lights.py`, `abb_checks.py`, `abb_moves.py`): 246 → 151 lines, same commands. | **송신기 분리** 3단계(`abb_lights.py`, `abb_checks.py`, `abb_moves.py`): 246 → 151줄, 같은 명령. |
| 8 | **`log_metrics.py`** lists the new files; **Handover** has the light ring (4.2) and the helper files (section 2). | **`log_metrics.py`**에 새 파일 추가; **Handover**에 라이트 링(4.2)과 보조 파일(2장). |
| 9 | **Backups** `MY/backups/backup_before_gh_review_2026-12-11/` (`src/sand_operation_abb.py`, `data/settings.json`); **GH review** of the tilt file: unused library parts and `settings.json` entries flagged (section 4.3). | **백업** `MY/backups/backup_before_gh_review_2026-12-11/`; 틸트 파일 **GH 검토**: 쓰지 않는 라이브러리 부분과 `settings.json` 항목 표시(4.3). |
| 10 | **Day log** updated: `MY/log/project_log.md` "10-11 Dec", data files `MY/log/data/2026-12-11_*`, `runs_summary.csv`, `runs_operations.csv`. | **일별 기록** 갱신: `project_log.md` "10-11 Dec", 데이터 파일 `2026-12-11_*`, `runs_summary.csv`, `runs_operations.csv`. |

---

## 3. Tests and how they were done / 테스트와 방법

| Thing / 대상 | Result / 결과 | How / 방법 |
|---|---|---|
| Sender after the comment clean-up / 주석 정리 후 송신기 | same code as before; both jobs run through | parse comparison, Fake robot |
| `settings.json` after deleting `_note` | invalid JSON (trailing comma) → found, fixed | Fake robot |
| New box frame vs 9 Dec / 새 좌표계 vs 12월 9일 | 0.18° turn, corners 4.6-6.2 mm, about 3.4 mm lower | In memory |
| Module file vs `settings.json` / 모듈 vs 설정 | identical | file comparison |
| New heads / 새 헤드 | pads end at z 135, units mm | In memory (rhino3dm) |
| Light ring format / 라이트 링 형식 | 0xFF0000 → RAPID error; 0x7F0000 → blue; 0x0000FF → red; 0 = off; LED 1 right of CUSTOM, clockwise; orange 0x0050FF | Real robot (`MY/models/python/test_light_ring.py`) |
| Ring during moves / 이동 중 링 | robot repaints at every move; with light control off our colours stay | Real robot |
| Light fade, orange, blink, hand-back / 페이드, 주황, 깜빡임, 복귀 | correct sequence per head; `no` / Ctrl+C / cancel end green; colour above the limit stops before connecting | Fake robot |
| Sender split / 송신기 분리 | identical command lists: 20 cases (steps 1-2), 30 cases incl. the carving job (step 3); six safety checks same messages; `log_metrics.py` same table | Fake robot, scratch copies |
| `log_metrics.py` with the new files | 8 files counted, job table unchanged | In memory (copy) |
| Air-test path fix (section 4.1) | finds `data/settings.json` | In memory |
| Not tested / 테스트 안 함 | the split sender on RobotStudio or the real robot; light ring in RobotStudio; the air test after the move | – |

---

## 4. Outstanding: registered / 미결 항목: 등록

### 4.1 Fix first (broken or outdated) / 먼저 고칠 것

| # | Item / 항목 | Fix / 해결 |
|---|---|---|
| F1 | **`MY/log/scripts/log_metrics.py` fails:** its `CODE` list still names `MY/send_to_robot_abb_test.py` (moved). / 옮긴 파일 경로. | **Proposed (12 Dec):** remove the archived air test from the `CODE` list (tested on a copy: 7 files counted, job table unchanged). |
| F2 | ~~The air test cannot start after the move~~ **Archived (user, 12 Dec): ignore** until an archived file becomes a main file again. Fix then: `GROUP = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))`. / 보관 파일: 다시 주 파일이 될 때까지 무시. | – |
| F3 | **Docs name old paths / the old main GH file.** **Decision (user, 12 Dec): main GH file = `sand_design_stamping_tilt.gh`;** `sand_design_stamping.gh` stays in the root as the fallback if the experiments do not work out; carving file `MY/models/gh/sand_design.gh`. / 주 GH 파일 = 틸트 파일; `sand_design_stamping.gh`는 대체용으로 루트에 유지. | **Proposed (12 Dec):** `CLAUDE.md` / `AGENTS.md` (lines 9, 14, 16, 24, 26) and `Handover.md` (sections 1, 2). **Still open:** `Handover.md` section 3 describes the old stamping file (rewrite for the tilt file); `progress_debrief.md` 3.2 and the guide (A7, B7, `MY/robot_setup.md`) name old paths. |
| F4 | `settings.json` `_source` still contains `(HOW)` and the 9 Dec load text. / `_source`에 `(HOW)` 남음. | Fill in how the 11 Dec frame was made; load 1 kg kept on purpose. |

### 4.2 Robot and measurements / 로봇과 측정
| # | Item / 항목 |
|---|---|
| R1 | Short real run **after the sender split**: `lift` 150, a `count` covering one head change, lights on (ASI light control off). / 분리 후 짧은 실제 실행. |
| R2 | **Switch the light control back on** (ASI Setting → Light → Enabled on) after every session that used the ring. / 세션 후 라이트 제어 다시 켜기. |
| R3 | **Corner check** with the new frame on the real PoWa (A3), not reported. Wall clearance is now **2 mm** (was 5). / 새 좌표계 코너 체크; 벽 여유 2 mm. |
| R4 | **Save the real controller's module** (A4, the team). Confirm on the real controller `b_RRC_AutoIPAddress` FALSE, `ISH_b_FunctionalityIsUsed` TRUE (A7). |
| R5 | **Pendant +X check** with the new `3/4/6leg` heads (A5). |
| R6 | **Sand level** measured with the new frame (GH −25). |
| R7 | **Accel test** (C1): slower accel with the same job and `count`, note the accel per run; Claude then fits a time model from the logs. The two full jobs today: 1.24 / 1.27. |
| R8 | Fill in the day log's "To fill in" table (accel and purpose per run, photos, imprint depths, head-change time). |

### 4.3 Waiting on the user's decisions / 사용자 결정 대기
| # | Question / 질문 | Effect / 영향 |
|---|---|---|
| U1 | ~~Carving back or not?~~ **Decision (user, 12 Dec):** carving is not a priority, but it is **kept**: it must be assessed for the presentation, and **`sand_design.gh` will be revived** to take the learnings of the tilt file and become a more complete design file. → Keep `Rock`, `PressShift`, `Twist`, `PlateRock`, the carve stations, `CarvePath`, `t_Carve`, `t_Carve45`, `drag_zone`. Their tool numbers are the GoFa's: redo them on the PoWa when carving comes back. | 카빙은 우선순위가 아니지만 **유지**: 발표용 평가, `sand_design.gh`를 되살려 더 완전한 디자인 파일로. |
| U2 | ~~Old shovel tool data~~ **Retire (user, 12 Dec):** `t_Compaction`, `t_Excavation`. **Proposed:** `settings.json` edit (tested). | 삽 툴 데이터 폐기 |
| U3 | ~~`air_test` block~~ **Retire (user, 12 Dec):** pre-tests are done with `lift` instead. **Proposed:** same edit. | `air_test` 폐기; 사전 테스트는 `lift`로 |
| U4 | **`mass` / `cog`** in every TCP: explained 12 Dec (they are the tool load the robot needs; our code does not use them; the robot's module is the master). **Still to decide:** bring `t_Stamp` to the robot's 1 kg at [0, 0, 48.7], or remove `mass` / `cog` from the file. | 하중 설명 완료; 결정 대기 |
| U5 | ~~Which GH file is the main one~~ **Decided:** see F3. | – |

### 4.4 Proposed edits to apply (12 Dec, tested, the user edits) / 적용할 제안 수정 (12월 12일, 테스트 완료, 사용자가 수정)

| # | File / 파일 | Edit / 수정 | Tested / 테스트 |
|---|---|---|---|
| P1 | `MY/log/scripts/log_metrics.py` (F1) | Replace the three-line `CODE = [...]` with `CODE = ["src/sand_operation_abb.py", "send_to_robot_abb.py", "src/abb_checks.py", "src/abb_moves.py", "src/abb_lights.py",` / `        "tests/run_fake.py", "tests/fake_rrc.py"]` (archived air test removed; the code total drops by 113 lines from 12 Dec: say so in the day log) | copy: 7 files, job table unchanged |
| P2 | `CLAUDE.md` and `AGENTS.md` (F3) | Line 9: `` `sand_design_stamping.gh` (Grasshopper; carving backup `MY/sand_design.gh`) `` → `` `sand_design_stamping_tilt.gh` (Grasshopper; fallback `sand_design_stamping.gh`, carving file `MY/models/gh/sand_design.gh`) ``. Lines 14 and 24: `` `sand_design_stamping.gh`, `MY/sand_design.gh`, `` → `` `sand_design_stamping_tilt.gh`, `sand_design_stamping.gh`, `MY/models/gh/sand_design.gh`, ``. Lines 16 and 26: `` `MY/send_to_robot_abb_test.py` `` → `` `MY/models/python/` scripts `` | text only |
| P3 | `MY/conversations/Handover.md` section 1 (F3) | EN "Main files": `` `sand_design_stamping.gh` (design) `` → `` `sand_design_stamping_tilt.gh` (design; `sand_design_stamping.gh` stays as the fallback) ``. KO "주요 파일": `` `sand_design_stamping.gh`(디자인) `` → `` `sand_design_stamping_tilt.gh`(디자인; `sand_design_stamping.gh`는 대체용) ``. Carving bullets EN and KO: `` `MY/sand_design.gh` `` → `` `MY/models/gh/sand_design.gh` `` | text only |
| P4 | `MY/conversations/Handover.md` section 2 (F3) | Row beginning `` | `sand_design_stamping.gh` | `` → `` | `sand_design_stamping_tilt.gh` | **Design and export** (main since 11 Dec) / **디자인과 내보내기**(12월 11일부터 주 파일) | JW's tilt version: hover height, tilt mode, vertical fallback (`MY/conversations/STAMP_TILT_UPDATE_2026-12-11.md`); `sand_design_stamping.gh` stays as the fallback / JW의 틸트 버전; `sand_design_stamping.gh`는 대체용 | ``. "Reference only" row: `` `MY/sand_design.gh` (carving backup) `` → `` `MY/models/gh/sand_design.gh` (carving; to be revived) `` | text only |
| P5 | `data/settings.json` (U2, U3) | (1) `_about`: `Read by the sand design (GH), send_to_robot_abb.py and MY/send_to_robot_abb_test.py.` → `Read by the sand design (GH) and send_to_robot_abb.py.` (2) `_source`: `t_Carve, t_Carve45 and the shovel TCPs: GoFa numbers (3-8 Dec), not set up on the PoWa.` → `t_Carve, t_Carve45: GoFa numbers (3-8 Dec), not set up on the PoWa (kept for the carving file).` (3) delete the four lines of `t_Compaction` and `t_Excavation`; the `t_Stamp` line then ends with `"blade_angle": 0}` (no comma). (4) delete the blank line, `_air_test` and the whole `air_test` block; the `lights` block then ends with `}` (no comma) | copy: valid JSON, only these changes; fake robot: `out_stamping_gradient`, `out_stamps_3`, `out_operations_3` run, no RAPID errors; GH tool lookup finds `t_Stamp` for `3/4/6leg_stamp`, `tool_changer` 0 |

**Still to decide or write / 결정·작성 대기:**
- **U4 `mass` / `cog`:** (a) set `t_Stamp` to the robot's **1 kg at [0, 0, 48.7]** (recommended: the record matches the master) or (b) remove `mass` / `cog` from all tool entries. Ask the instructor whether **Load Identification** can be run on the PoWa to replace the estimate. / (a) 로봇 값으로 맞추기(추천) 또는 (b) 삭제; 강사에게 Load Identification 가능 여부 문의.
- **Handover section 1:** remove the note that the owner does not touch `sand_design_stamping.gh` until announced? / 1장의 "GH 건드리지 않음" 메모 삭제 여부.
- **Handover section 3:** rewrite for the tilt file (groups, tilt mode, hover, vertical fallback, new heads). / 틸트 파일 기준으로 3장 재작성.
- **`progress_debrief.md` 3.2 and the guide** (A7 command, B7 files, `MY/robot_setup.md`): new paths `MY/models/...`. / 새 경로 반영.

### 4.5 Later / 나중에
- **Laser scanner (shelved):** Baumer OADM 13U6475/S35A, 50-350 mm, 0-10 V, 12-28 VDC, class 2 laser, M8 4-pin: **BN (1) +V, WH (2) teach-in, BU (3) 0 V, BK (4) analog**. On the PoWa: flange connector C1 pin 6 = analog voltage input, signal `ASI_C1_PIN6_Input` (12 bit). Planned: own scan tool, scan script based on `examples/202_sensor_scan.py` (new file, box coordinates, CSV, calibration by robot steps), one GH component for the surface, sand level before / imprint depth after / stamps following the surface. Open questions: `settings.json` scan block, scan CSVs in git, fabric on the sand while scanning.
- Guide for both robots (C6), `.gitignore` backups (C7), GH canvas tidy (C8), fake-robot joint-move pairing (C2).
- Weigh the final heads (after the models are final).

---

## 5. Decisions / 결정

| # | EN | KO |
|---|---|---|
| 1 | Keep `out_stamps_1/2.json` in `data/`. | `out_stamps_1/2.json`은 `data/`에 유지. |
| 2 | Robot items A3-A7 on 11 Dec; head weights only after the final models; load stays **1 kg** (25 % infill). | 로봇 항목 A3-A7은 11일; 헤드 무게는 최종 모델 후; 하중 **1 kg** 유지(채움 25 %). |
| 3 | C2 (fake-robot pairing) later; guide must cover **both** GoFa and PoWa. | C2는 나중에; 가이드는 GoFa와 PoWa **둘 다** 포함. |
| 4 | Scanner: own scan tool, all four uses wanted; **shelved** for the lights. | 스캐너: 별도 스캔 툴, 네 가지 용도; 라이트 때문에 **보류**. |
| 5 | Light ring: option A (the robot's own ring); progress as a **whole-ring hue fade red → green** per head group; orange from the lift until back over the box; hand back = green. | 라이트 링: A안(로봇 링); 헤드 그룹별 **링 전체 색상 페이드 빨강 → 초록**; 들어 올릴 때부터 복귀까지 주황; 끝 = 초록. |
| 6 | The robot's light control is switched **off** during jobs (instructor's OK). | 작업 중 로봇 라이트 제어 **끔**(강사 승인). |
| 7 | Sender = sending only; helpers in **`src/`**; **`Ring` class** for the lights; helpers never read `settings.json` themselves. | 송신기는 송신만; 보조 파일은 **`src/`**; 라이트는 **`Ring` 클래스**; 보조 파일은 `settings.json`을 직접 읽지 않음. |
| 8 | (12 Dec) Main GH file = **`sand_design_stamping_tilt.gh`**; `sand_design_stamping.gh` stays in the root as the fallback. | 주 GH 파일 = 틸트 파일; `sand_design_stamping.gh`는 대체용. |
| 9 | (12 Dec) Archived files (`MY/models/...`) are not fixed until one becomes a main file again. | 보관 파일은 다시 주 파일이 될 때까지 고치지 않음. |
| 10 | (12 Dec) Carving kept for the presentation; `sand_design.gh` to be revived later with the tilt file's learnings. | 카빙은 발표용으로 유지; `sand_design.gh`는 나중에 틸트 파일의 배운 점으로 되살림. |
| 11 | (12 Dec) Retire the shovel tool data and the air test; pre-tests with `lift`. | 삽 툴 데이터와 에어 테스트 폐기; 사전 테스트는 `lift`로. |

---

## 6. Learnings / 배운 점

| EN | KO |
|---|---|
| The PoWa's LED signals are not in the user `EIO.cfg`; they come from the robot software (`%LOCALAPPDATA%/ABB/RobotWare/Robots_2.2.1/options/crb/config/EIO/POWA_ASI_EIO_Internal.cfg`). The same file defines the C1 analog inputs. | PoWa LED 신호는 사용자 `EIO.cfg`가 아니라 로봇 소프트웨어 파일에 정의됨. 같은 파일에 C1 아날로그 입력도 있음. |
| The ring colour is **0xBBGGRR**, not RGB: read a known colour first (all LEDs showed 65280 while green). | 링 색은 RGB가 아니라 **0xBBGGRR**: 먼저 알려진 색을 읽을 것. |
| RRC passes `SetGroup` values as a RAPID `num`: **above 2^23 = 8388608 RAPID stops** the program. | RRC는 `SetGroup` 값을 RAPID `num`으로 보냄: **8388608 초과 시 프로그램 정지**. |
| The robot repaints the ring at **every move start**, not on program stop/start; our colours only stay with its light control off. | 로봇은 **이동 시작마다** 링을 다시 칠함; 라이트 제어를 꺼야 우리 색이 유지됨. |
| Light instructions sent through RRC run **in order with the moves** (good for progress); nothing can change while a move runs, except from a thread while the robot stands still. | RRC 라이트 명령은 **이동과 순서대로** 실행; 이동 중에는 바꿀 수 없음(정지 중 스레드로만). |
| A whole-ring colour fade reads better than a 10-LED bar on this ring. | 이 링에서는 10 LED 막대보다 링 전체 색 페이드가 잘 읽힘. |
| Splitting code is safe when the **full command list** of the fake robot is compared old vs new, in every exit path (go, slow go, no, cancel, Ctrl+C), lights on and off. | 가짜 로봇의 **전체 명령 목록**을 모든 종료 경로에서 비교하면 코드 분리가 안전함. |
| Keep the names other scripts use (`sender.load_operations`, `robot_moves`, `get_speed`, `TCPS` …) and pass settings into helpers, so `run_fake.py` and `log_metrics.py` keep working unchanged. | 다른 스크립트가 쓰는 이름을 유지하고 설정은 인수로 넘기면 테스트 스크립트가 그대로 작동. |
| "CH-8501 Frauenfeld" on a Baumer label is the company address; the type code (OADM …) identifies the sensor. | Baumer 라벨의 "CH-8501 Frauenfeld"는 회사 주소; 형식 코드(OADM …)가 센서를 알려 줌. |
| A full job's actual / planned is 1.24-1.29 on the real PoWa at accel 30 % (9 Dec: 1.37); hover 80 mm makes each press travel about 113 mm at press speed. | 실제 PoWa에서 실제/계획 1.24-1.29; 호버 80 mm로 누를 때마다 약 113 mm를 누르기 속도로 이동. |

---

## 7. Pitfalls / 주의점

| Pitfall / 주의점 | What happened / 상황 | How to avoid / 피하는 법 |
|---|---|---|
| Trailing comma in JSON / JSON 끝 쉼표 | Deleting `_note` left `"blade_angle": 0,}`: sender, GH and fake robot all stop | Run the fake robot after every `settings.json` edit |
| Restoring the `.rspag` on the real robot / `.rspag` 실제 로봇 복원 | It carries `b_RRC_AutoIPAddress` TRUE and the speed control off | Change only the module line on the real controller |
| Colour above 8388608 / 8388608 초과 색 | First ring test (0xFF0000) stopped RAPID, ring red | Keep blue ≤ 127; the sender checks before connecting |
| Robot repaints the ring / 로봇이 링을 다시 칠함 | Fade invisible during a real run | ASI Setting → Light → Enabled off; switch on again afterwards |
| Status light hidden / 상태 표시 숨김 | With light control off the ring shows no robot status (no red for errors) | Tell people in the cell; instructor's OK |
| Empty file after copying / 복사 후 빈 파일 | `src/abb_moves.py` was 0 bytes; the sender could not start (`ImportError`) | Close the file in the editor before copying; check with the fake robot |
| Moving files breaks relative paths / 파일 이동 시 경로 깨짐 | Housekeeping broke `log_metrics.py` and the air test | Search the code and docs for the old path before moving |
| New frame = new sand level / 새 좌표계 = 새 모래 높이 | Same sand reads 3.4 mm higher after the frame change | Measure the sand level again after any frame change |
| Wall clearance 2 mm / 벽 여유 2 mm | Was 5 mm to cover frame errors | Keep 5 mm until the corner check is done |

### Corrections to Claude's own advice this session / 이번 세션 Claude 조언 정정
| Wrong / 틀림 | Right / 맞음 |
|---|---|
| "`ASI_C1_PIN6_Input` does not exist, the scanner is blocked" | It exists in the robot software's internal I/O file; C1 pin 6 is an analog input. |
| First ring test sent 0xFF0000 (assumed RGB, no limit check) | RRC's `num` limit (8388608) and the colour order 0xBBGGRR had to be checked first; the test script now refuses values above the limit. |
| Comparison reported as "40 / 60 cases" | It was 20 cases (steps 1-2) and 30 cases (step 3); all identical. |
| The first light-ring test script's clean-up could time out after a RAPID error before disconnecting | Fixed: the final colour is set inside the normal steps, `finally` only disconnects. |

---

## 8. Files touched this session / 이번 세션 관련 파일

| File / 파일 | Change / 변경 | By / 누가 |
|---|---|---|
| `send_to_robot_abb.py` | comments, `JOB` → `out_stamping_gradient.json`, light ring, split (151 lines) | user (Claude's tested code) |
| `src/abb_lights.py`, `src/abb_checks.py`, `src/abb_moves.py` | new | user (copied from Claude's tested scratch files) |
| `tests/fake_rrc.py`, `tests/run_fake.py` | `SetGroup`, RAPID-limit check, `ring` / `rapid_errors` | user |
| `data/settings.json` | box frame, `_source`, `_note` removed, `lights` block, test options | user |
| `robotstudio/backup/MAS_Sand_Scoop_real_new.modx`, `robotstudio/EIO.cfg`, `robotstudio/images/` | new frame; real I/O config; signal screenshots | user |
| `sand_design_stamping_tilt.gh`, `src/sand_operation_abb.py` (`hover_height`), `data/out_stamping_gradient.json` | tilt file | JW |
| `MY/models/python/test_light_ring.py` | light-ring test (no motion) | user (Claude's code) |
| `MY/log/scripts/log_metrics.py`, `MY/conversations/Handover.md`, `CLAUDE.md`, `AGENTS.md` | new files listed; 4.2 light ring, section 0, files; GH name | user |
| `MY/backups/backup_before_gh_review_2026-12-11/` | backup of library and settings | Claude (on request) |
| `MY/log/project_log.md`, `MY/log/data/2026-12-11_*`, `runs_*.csv` | day log | Claude (on request) |
| `MY/conversations/conversation_03.md` | this file | Claude (on request) |
