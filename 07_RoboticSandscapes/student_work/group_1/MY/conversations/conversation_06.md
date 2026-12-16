# Conversation 06: JW's job, run logs, axonometric plan, fabrics / 대화 06: JW 작업, 실행 로그, 액소노메트릭 계획, 패브릭

Session 13, 16 December 2026 / 세션 13, 2026년 12월 16일
Branch / 브랜치: `sand-group01` · last commit when written / 작성 시 마지막 커밋: `4cf364b` (16 Dec 12:44)
Paths start from / 경로 기준: `07_RoboticSandscapes/student_work/group_1/`

Related files / 관련 파일: `MY/conversations/Handover.md` (current state, open items 8A-8E / 현재 상태, 미결 항목), `MY/conversations/conversation_05.md` (previous session / 이전 세션), `MY/log/project_log.md` (day log / 일별 기록), `MY/log/fabrics/` (fabric tables to fill / 채울 패브릭 표), `CLAUDE.md` / `AGENTS.md` (AI rules / AI 규칙).

**Where a statement comes from / 출처:** **Real robot** (PoWa; `data/logs/`) · **Fake robot** (`tests/run_fake.py`) · **In memory** (computed without the robot / 로봇 없이 계산) · **Git** · **GH snapshot** (`MY/log/data/2026-12-16_final_gh_parameters.json`, read from the open `sand_design_final.gh` through the LAMCP bridge) · **User**.

---

## 0. New session: start here / 새 세션: 여기서 시작

**EN**
1. Read this file, sections 1 and 4 first. Then `Handover.md` sections 0, 7 and 8.
2. `git status`, `git log --oneline -8`. Trust the files over this text.
3. Check whether `MY/log/fabrics/fabric_runs.csv` and `fabrics.csv` have been filled (4.2). If yes: check them (every run has a `fabric` + `fixing` that exists in `fabrics.csv`, numbers read), then go on with 4.1 (records) and 4.3 (axonometric, Stage 1).
4. Follow `CLAUDE.md`: propose, the user edits (also in `MY/axonometric.gh`, decision 5.7); test on the fake robot or in memory; say what was tested. Give old / new text **including the punctuation next to it**. Never open a `.gh` from a script: the user opens it, the bridge only reads open documents.

**KO**
1. 이 파일의 1장과 4장을 먼저 읽고, `Handover.md` 0, 7, 8장을 읽습니다.
2. `git status`, `git log --oneline -8`. 이 글보다 실제 파일을 믿습니다.
3. `MY/log/fabrics/fabric_runs.csv`와 `fabrics.csv`가 채워졌는지 확인(4.2). 채워졌으면 검사(모든 실행의 `fabric` + `fixing`이 `fabrics.csv`에 있고 숫자가 읽히는지) 후 4.1(기록)과 4.3(액소노메트릭 1단계) 진행.
4. `CLAUDE.md`를 따릅니다: 제안만 하고 사용자가 수정(`MY/axonometric.gh`도, 결정 5.7); 가짜 로봇이나 메모리에서 테스트; 무엇을 테스트했는지 밝히기. 바꿀 텍스트는 **옆의 문장부호까지 포함**. 스크립트로 `.gh`를 열지 않기: 사용자가 열고, 브리지는 열린 문서만 읽음.

---

## 1. Where things stand / 현재 상태

**EN.** The broken merged job is fixed: `data/out_stamping_gradient.json` is JW's whole export `8812c05` (decision 5.1). The open `sand_design_final.gh` makes exactly this job (129 / 129 operations, difference 0.0); against 14 Dec only seven sliders changed, most importantly the **sand level −25 → −30**. The run logs of the other computer are now in Git (54 logs), and they show more than the records say: **JW's job already ran in full three times on 14 Dec** (13:52, 14:29, 15:30), and **13 Dec was a robot day** (seven runs). The Handover and day log still say otherwise (4.1, A1-A3). New task: **`MY/axonometric.gh`** rebuilds every complete run from its log (points, paths, stamps, pad imprints, sand surface, cast) in an NE-isometric grid with labels and colours; the plan is agreed (4.3), and Stage 1 waits only for the fabric tables (4.2).

**KO.** 깨진 병합 작업을 고쳤습니다: `data/out_stamping_gradient.json`은 JW의 내보내기 `8812c05` 전체(결정 5.1). 열린 `sand_design_final.gh`는 정확히 이 작업을 만듭니다(129 / 129, 차이 0.0); 14일 대비 슬라이더 7개만 바뀜, 특히 **모래 높이 −25 → −30**. 다른 컴퓨터의 실행 로그가 Git에 들어왔고(로그 54개), 기록보다 많은 것을 보여 줍니다: **JW의 작업은 14일에 이미 세 번 전체 실행**(13:52, 14:29, 15:30), **13일은 로봇 작업일**(7회). Handover와 일별 기록은 아직 다르게 씀(4.1, A1-A3). 새 작업: **`MY/axonometric.gh`**가 완료된 실행을 로그에서 재구성(점, 경로, 스탬프, 패드 자국, 모래 표면, 캐스트)하여 NE 아이소메트릭 그리드에 라벨과 색으로 배치; 계획 합의(4.3), 1단계는 패브릭 표만 기다림(4.2).

### Current numbers / 현재 값
| Item / 항목 | Value / 값 | Source / 출처 |
|---|---|---|
| Job / 작업 | `data/out_stamping_gradient.json` = `8812c05`: 129 Press, H 13 → R 16 → T 100, **sand Z −30**, depth 12.5-25 mm, tilt −30° to +30°, 20 mm/s, hover 80, travel Z 155.4, 7 vertical replacements | Git `e662722`; GH snapshot |
| Job on the robot / 로봇 실행 | ran in full 14 Dec 13:52, 14:29, 15:30 (all targets = job, 0.0 mm), 1.04× planned | Real robot logs; In memory |
| Planned time / 계획 시간 | 28.8 min, travel 46.1 m, in sand 13.9 m | `MY/log/data/2026-12-16_job_out_stamping_gradient.csv` |
| GH snapshot / 스냅숏 | 176 objects, 197 wires, 11 scripts, 1,312 lines | `MY/log/data/2026-12-16_final_gh_*` |
| Code / 코드 | 871 lines in 7 files (unchanged) | `MY/log/data/2026-12-16_code_metrics.csv` |
| Run logs / 실행 로그 | 54 in `data/logs/` (tracked since `13686b7`); `runs_summary.csv` lists all 54 | Git `3577f6e`, `956de02` |
| Settings / 설정 | equal to 14 Dec (`lift` 0, `count` 0, accel 30, `swap_joints` [135, 10, 10, 0, −20, 0]) | `MY/log/data/2026-12-16_settings.json` |

---

## 2. What was done this session / 이번 세션 작업

| # | EN | KO |
|---|---|---|
| 1 | Checked the interrupted session: the 14 Dec session had ended normally; nothing lost. | 이전 세션 확인: 정상 종료, 잃은 것 없음. |
| 2 | Job fix: user took JW's whole export (`git checkout 8812c05 -- data/out_stamping_gradient.json`); the four `late/` drafts revised for this choice and applied (`e662722`). | 작업 수정: JW 내보내기 전체 선택; 초안 4개 수정 후 적용. |
| 3 | Read the updated `sand_design_final.gh` (bridge, read only): canvas = job; seven sliders changed; snapshot `2026-12-16_final_gh_*`; `log_metrics.py` run. | 갱신된 GH 읽기: 캔버스 = 작업; 슬라이더 7개 변경; 스냅숏; 지표. |
| 4 | Handover §0, 2, 4.1, 4.2, 7, 10 updated for the read GH (sand −30, new depth / tilt values, B2 closed in 4.2); day log 16 Dec section (`282c463`). | Handover와 일별 기록 갱신. |
| 5 | Run logs from the other computer added (user un-ignored `data/logs/`, JW pushed them); `log_metrics.py` rerun with 54 runs; every 14 Dec run matched to a job (In memory). | 다른 컴퓨터 로그 추가; 54개로 지표 재실행; 14일 실행을 작업과 대조. |
| 6 | Found: JW's commit `3577f6e` ("logs") also **deleted** `JW/sand_design_JW.gh`, `JW/send_to_robot_abb_JW.py` and `JW/conversations/*` (question Q1). | JW 커밋이 `JW/` 파일도 삭제함(질문 Q1). |
| 7 | Feasibility for rebuilding runs from logs, tested in memory: stamp centre, sand level, tilt, and the shape from the 40 mm triangle grid (section 6). | 로그로 실행 재구성 가능성 확인(6장). |
| 8 | `MY/axonometric.gh` plan agreed with the user's choices (4.3, decisions 5.4-5.8). | 액소노메트릭 계획 합의. |
| 9 | Fabric format worked out; templates `MY/log/fabrics/fabric_runs.csv` (21 runs) and `fabrics.csv` (5 fabric + fixing rows, estimated settings) created on request (`ac9af6d`). | 패브릭 형식 정리; 템플릿 2개 생성(요청에 따라). |

---

## 3. Tests and how they were done / 테스트와 방법

| Thing / 대상 | Result / 결과 | How / 방법 |
|---|---|---|
| JW's job `8812c05` | 129 operations, 645 targets, 3 head prompts, end park, no RAPID errors, lowest −55.0 | Fake robot (scratch copy, then the committed file) |
| Open GH vs committed job | 129 / 129 equal, difference 0.0 | In memory (bridge, read only) |
| GH 16 Dec vs 14 Dec | 7 sliders changed, scripts same size, loose `Data` param gone | In memory (two snapshots) |
| Drafts (Handover, guide, day log, conversation_05) | each old text found once; tables complete; user copies byte-identical | In memory |
| 14 Dec real runs vs jobs | 09:35 = 09:24 job; 13:52, 14:29, 15:23 (part), 15:30 = JW's job (0.0 mm); 11:25 = JW's job +5.0 mm; 10:17 = neither | In memory (fake runs of both jobs vs logs) |
| 11 / 13 Dec real runs | 11 Dec 12:34, 14:50, 16:25 = 11 Dec job (`1bd0100`); 13 Dec 13:49 = air test of it; 13 Dec full runs = another 104-stamp job (not in Git) | In memory |
| Stamp centre from a log | within 0.006 mm of the job (sand = hover z − 80) | In memory |
| Shape from the grid | all 11 / 13 / 14 Dec runs on the 40 mm grid (≤ 0.01 mm); 9 Dec: H6 R12 T46 (15:11, 16:08, 16:36), H6 R21 (18:39, 18:58, the only head-block order), H18 (16:54, 17:02, user: `stamp_1`) | In memory |
| Head models | `3/4/6leg_stamp`, `stamp_1/4/5`: round feet about 6 mm wide at the cell corners | In memory (`.3dm` read, no GH opened) |
| Fabric templates | 21 rows × 10 columns; 5 rows × 12 columns | In memory (csv module) |
| Not tested / 테스트 안 함 | any `axonometric.gh` component (none written yet); fabric model settings (estimates, no measurements) | – |

---

## 4. Outstanding / 미결 항목

### 4.1 Records to correct (Stage 0) / 고칠 기록(0단계)
Draft these for `Handover.md` and `MY/log/project_log.md`; the user applies them.

| # | EN | KO |
|---|---|---|
| A1 | **JW's job already ran on the real robot**: in full on 14 Dec 13:52, 14:29, 15:30 (+ 15:23, 19 stamps), 1.04×. Handover §0 and §2 and the day log's 16 Dec section say "not yet run": wrong (written before the logs arrived). | JW 작업은 14일 이미 실제 실행; "아직 실행 안 함"은 틀림. |
| A2 | **13 Dec was a robot day** (day log says "fake robot only"): 13:49 air test of the 11 Dec job; 14:05 partial (50); 14:25, 15:40, 16:14, 16:50, 17:55 full 104-stamp runs from `sand_design_final.gh` (user), photo runs, **fabric tests**, job files not kept. At a glance row too. | 13일 실제 로봇 작업(7회), 패브릭 테스트. |
| A3 | 14 Dec 10:17 (sand −25, an in-between slider setting) and 11:25 (JW's sliders at sand −25): final GH, photo runs / fabric tests, no cast, job files not kept → **the logs are the record** (decision 5.2). Also 9 Dec 16:08-18:58 and 11 Dec 11:52 / 12:34 runs are not in the day log yet. | 작업 파일 없음 → 로그가 기록. |
| A4 | **A8 done**: the afternoon logs are in Git (`data/logs/` tracked since `13686b7`). Handover 8A/8E and the A8 text ("copy by hand", "git-ignored") need updating. | A8 완료: 로그가 Git에 있음. |
| A5 | **C1 note**: the same job ran at different speeds on the same day (13 Dec 1.26× at 14:25 → 1.04× from 15:40; 11 Dec 1.05× at 12:34 → 1.24 / 1.27×). The only settings change in between (`t_Stamp` load 0.8 → 1 kg) is never sent by the sender → the cause is outside the code. | C1: 같은 작업, 같은 날 속도 차이; 원인은 코드 밖. |
| A6 | `JW/` references in Handover §2 and the guide, depending on Q1. | Q1에 따라 `JW/` 참조 수정. |
| A7 | Add `MY/axonometric.gh` and `MY/log/fabrics/` to Handover §2 / §4.4 when Stage 1 is in (with the note that the surface code is a copy, 5.6). | 1단계 후 Handover에 새 파일 추가. |

### 4.2 Waiting for the user / 사용자를 기다림
| # | EN | KO |
|---|---|---|
| W1 | **Fill the fabric tables** (committed empty in `ac9af6d`): `MY/log/fabrics/fabric_runs.csv` → `fabric` (`none` / `elastic` / `mesh` / `plastic`), `fixing` (`pinned` / `loose`), `notes`; `MY/log/fabrics/fabrics.csv` → `thickness_mm`, and change the estimated settings if they look wrong. The user sent `data/for_pasathorn.xlsx` to PS to collect this (`4cf364b`): once filled, either save the two CSVs from it or tell Claude to read it. Save as "CSV UTF-8 (Comma delimited)" (`;` is accepted too); keep `run` values and headers. | 패브릭 표 채우기; PS에게 엑셀 전달함. |
| W2 | **Measure the sand level** before the next real run: the job assumes Z −30 (5 mm lower than on 14 Dec morning). | 다음 실행 전 모래 높이 측정(작업은 −30 가정). |
| W3 | **A4**: save the real controller's `MAS_Sand_Scoop` module under a new name (`MAS_Sand_Scoop_real_new.modx` is the virtual one). | A4: 실제 모듈 저장. |
| W4 | **B1** measurements for the presentation (sand levels, imprint depths, photos, head-change times, corner readings). | B1 측정값. |
| W5 | Do not commit `data/~$for_pasathorn.xlsx` (Excel's lock file while the workbook is open). `MY/axonometric.gh` is still untracked. | 엑셀 잠금 파일은 커밋 금지; `axonometric.gh` 미추적. |

### 4.3 Axonometric file, staged plan (agreed) / 액소노메트릭 파일 단계 계획(합의)
Each stage: Claude drafts one component in the scratchpad and tests it in memory on the real CSVs through the bridge (read only) → gives code, inputs / outputs (access, No Type Hint), sliders / panels, group → the user pastes → Claude checks the live outputs → next stage.

| Stage | Group in `MY/axonometric.gh` | Content | Test |
|---|---|---|---|
| 0 | – | Records 4.1 | texts found once, tables complete |
| 1 | 01 RUNS | **Run logs**: reads `data/logs/*.csv`; Runs panel prefilled with the 21 runs (below), editable; Hover above sand [mm] 80, 9 Dec [mm] 8; reads both fabric CSVs; per run: date, time, stamps, path length, sand level, fabric, fixing, data for later stages | equal to `runs_summary.csv` |
| 2 | 02 STAMPS | **Stamps from log**: centre (hover → bottom line at the sand level), tilt, depth, shape from the grid (Triangle side [mm] 40, grid origin point; 9 Dec own origin per run, head-block order chooses between labellings; 16:54 / 17:02 = hexagon), cell outline, pressed corners | 14 Dec 15:30 and 11 Dec 16:25 equal their job files; 15:30 pressed corners = the final GH's 442 |
| 3 | 03 PADS | **Pad imprints**: head model per shape and day (9 Dec `stamp_1` hexagon / `stamp_5` rhombus / `stamp_4` triangle; later `6leg` / `4leg` / `3leg_stamp`), fitted onto the cell corners, tilted, moved to the bottom point; leg parts below the sand as solids; Show pads toggle; optional rounding by fabric thickness | every pad on its corner (0.00 mm) |
| 4 | 04 SURFACES | **Sand + cast from log**: steps 3-5 of the final GH's `Sand + concrete surfaces` copied word for word (comment `# Copied from sand_design_final.gh, Sand + concrete surfaces, steps 3-5 (16 Dec)`); steps 1-2 replaced by the rebuilt stamps; fixed `1.5 × side` (influence) and `1 × side` (edge) become inputs; plus Depth kept [%] and Thickness [mm]; settings per run from its fabric, sliders as defaults | with defaults, the 15:30 surface equals the final GH's |
| 5 | 05 POINTS + PATHS | point cloud per move type (travel / hover / bottom), path lines per stamp | point count = CSV rows |
| 6 | 06 COLOURS | Colour by: head group / stamp order / depth / time per stamp (optional fabric); user's colours from 3 swatches + a Gradient | one colour per stamp |
| 7 | 07 LAYOUT | grid of runs in Rhino's **NE Isometric** (box frame = world: +X to screen bottom-left, +Y to bottom-right; no rotation); choose (A) grid along X / Y or (B) tiles in screen rows (moved along −X+Y, recommended); labels as bakeable 3D text (Text Tag 3D): date, time taken (sum of logged moves), stamps, path length + optional fields (planned time, actual / planned, sand level, head order and counts, depth range, tilt range, head changes, travel vs in-sand length, time per stamp per head, lowest Z, GH file / job, fabric, fixing); upright or flat labels; box outline toggle; everything stays 3D and bakeable | same counts after moving; visual check by the user |
| 8 | – | Handover §2 / §4.4 and day log for the new file | – |

**The 21 complete runs in sand / 완료된 모래 실행 21개** (also the rows of `fabric_runs.csv`):
9 Dec 15:11, 16:08, 16:36 (64; H6 R12 T46), 16:54, 17:02 (18; H18), 18:39, 18:58 (27; H6 R21) · 11 Dec 12:34, 14:50, 16:25 (104; T46 R46 H12) · 13 Dec 14:25, 15:40, 16:14, 16:50, 17:55 (104; H12 R46 T46) · 14 Dec 09:35, 10:17, 11:25, 13:52, 14:29, 15:30 (129; H13 R16 T100).
Left out: air tests (sand level above the wall top), partial runs (13 Dec 14:05, 14 Dec 15:23), RobotStudio, 7 Dec carving.

### 4.4 Questions for the user / 사용자 질문
| # | EN | KO |
|---|---|---|
| Q1 | Did JW mean to delete `JW/sand_design_JW.gh`, `JW/send_to_robot_abb_JW.py` and her notes in `JW/conversations/` (`3577f6e`)? They are still in Git history (e.g. `e662722`). | JW 파일 삭제가 의도였는지. |
| Q2 | Should "measure the sand level before the next real run" become an item in Handover 8A? | 모래 높이 측정을 8A 항목으로? |
| Q3 | Stage 7: layout A or B, labels upright or flat (can wait until Stage 7). | 7단계: 배치 A/B, 라벨 방향. |

### 4.5 Still open in `Handover.md`, paused or tabled / Handover 미결, 보류
A4 (8A); B1 (8B); C2 (deferred until asked), C8 (8C); D3 ideas (8D). Paused until the user says so: D1 carving; D4 merging the GH files; D5 laser scanner; the render brief; the depth-map generator (outlined 16 Dec in another session, on hold). `presentations/data_graphics/` (untracked) belongs to another session's presentation-graphics work, not to this one.

---

## 5. Decisions / 결정

| # | EN | KO |
|---|---|---|
| 1 | The job is JW's whole export `8812c05` (sand −30, depth 12.5-25 mm). | 작업 = JW의 내보내기 전체. |
| 2 | Runs without a job file (13 Dec, 14 Dec 10:17 / 11:25): `sand_design_final.gh`, same job file name each time, photo runs, no cast, job files gone → **accept the logs as the record**. Air runs are told apart by their frame Z. | 작업 파일 없는 실행은 로그가 기록. |
| 3 | `data/logs/` is tracked in Git (user un-ignored it). | 실행 로그를 Git에서 관리. |
| 4 | `MY/axonometric.gh` shows points, paths, stamps, pad imprints, sand surface and cast (not the old fabric mesh), several runs in a grid, NE isometric, 3D and bakeable, labels date / time taken / stamps / path length + optional fields. | 액소노메트릭 내용과 형식. |
| 5 | Complete runs in sand only; 9 Dec included with its own parameters (hover 8, `stamp_1/5/4`). | 완료된 모래 실행만; 9일 포함. |
| 6 | The surface code is **copied** into the new file (no change to `sand_design_final.gh`); a later change in the original does not follow. | 표면 코드는 복사. |
| 7 | Propose-and-paste also for `MY/axonometric.gh`. | 새 파일도 제안 후 사용자가 붙여 넣기. |
| 8 | Colours by head group, stamp order, depth, time per stamp; the user chooses the colours. Time taken = sum of the logged moves. | 색 옵션; 시간 = 기록된 이동 합. |
| 9 | Fabrics: elastic cloth (pinned + stretched, or loose), mesh (porous), plastic bag, one bare-sand run. Fixing is per run. No on-site calibration (the presses never passed the compressed-sand limit) → model settings are estimates, tuned by eye. Repeats of one job were fabric tests → one tile per run. | 패브릭 3종 + 맨 모래; 보정 없음; 반복 실행은 패브릭 테스트. |

---

## 6. Learnings / 배운 점

| EN | KO |
|---|---|
| A run log holds positions only (x, y, z per move), no orientation. Still, the stamp centre is where the hover → bottom line crosses the sand level, and the sand level is hover z − 80 (9 Dec: − 8). | 로그는 위치만; 중심 = 호버→바닥 선과 모래 높이의 교점. |
| The shape follows from the 40 mm triangle grid: corner = hexagon, edge middle = rhombus, the two triangle centres = up / down triangle. With rhombi in a run the labelling is unique; otherwise the head-block order picks it. | 삼각 그리드 위치로 형태 결정. |
| Matching a real run to a job: run the job on the fake robot and compare every logged target (0.0 mm = proof). A constant offset (11:25: 5.0 mm) points at a changed sand level. | 실제 실행 ↔ 작업 대조 방법. |
| A teammate's "logs" commit can carry other changes: read `git show --name-status` of every pulled commit. | 커밋 내용을 모두 확인. |
| The final GH's surface presses the cell corners (tilted about the centre, moved to the bottom point); two of its settings are fixed numbers (influence 1.5 × side, edge 1 × side). | 최종 GH 표면 계산 방식. |

---

## 7. Pitfalls / 주의점

| Pitfall / 주의점 | What happened / 상황 | How to avoid / 피하는 법 |
|---|---|---|
| Line-ending check / 줄 끝 확인 | `grep -c $'\r'` in Git Bash reported CRLF for LF files | Check with Python (`b.count(b"\r\n")`) |
| Job file line endings / 작업 파일 줄 끝 | After `git checkout` the job is CRLF (autocrlf), `git show` gives LF: not byte-equal, but the same JSON | Compare parsed JSON or use `git diff` |
| Claims before the data / 데이터 전 주장 | "Not yet run on the real robot" was written before the other computer's logs arrived | Say where a "not run" comes from (logs in `data/logs/` only) |
| Excel and CSV / 엑셀과 CSV | Excel may save with `;` and reformat dates / numbers; `~$…xlsx` lock files appear while open | Save as "CSV UTF-8"; the reader accepts `,` and `;`; never commit `~$` files |
| Grid origin / 그리드 원점 | A triangle-only or one-shape run has several valid labellings | Use head-block order or the user's head list (9 Dec 16:54 / 17:02) |

### Corrections to Claude's own advice this session / 이번 세션 Claude 조언 정정
| Wrong / 틀림 | Right / 맞음 |
|---|---|
| "The four docs keep their Windows line endings" | They are LF; the copies were byte-identical anyway |
| "JW's job has not run on the real robot" (Handover §0 / §2, day log 16 Dec) | It ran three times on 14 Dec (A1) |
| First fabric-template script used the hover's x for y (no labelling fitted) | Caught before the files were final; the written files are correct |

---

## 8. Files touched this session / 이번 세션 관련 파일

| File / 파일 | Change / 변경 | By / 누가 |
|---|---|---|
| `data/out_stamping_gradient.json` | = `8812c05` | user (`git checkout`) |
| `MY/conversations/Handover.md` | job fix, A4 open, B3/C1/C6 closed; then §0, 2, 4.1, 4.2, 7, 10 for the read GH | user (Claude's tested drafts) |
| `MY/conversations/abb_robot_guide_and_progress.md`, `conversation_05.md` | A4 open; answers, pitfalls | user (Claude's tested drafts) |
| `MY/log/project_log.md` | 14 Dec evening; 16 Dec section and At a glance row | user (Claude's tested drafts) |
| `MY/log/data/2026-12-16_*` | GH snapshot (bridge), code metrics, settings copy, job plan | Claude (`gh_snapshot.py`, `log_metrics.py`) |
| `MY/log/data/runs_summary.csv`, `runs_operations.csv` | all 54 runs | Claude (`log_metrics.py`), committed by the user |
| `.gitignore`, `data/logs/*.csv` | logs tracked; 46 logs added | user, JW |
| `JW/…` | five files deleted (Q1) | JW (`3577f6e`) |
| `MY/log/fabrics/fabric_runs.csv`, `fabrics.csv` | new templates | Claude (on request) |
| `data/for_pasathorn.xlsx` | workbook for PS to fill | user |
| `MY/axonometric.gh` | new, empty except LAMCP, a toggle and a panel; untracked | user |
| `MY/conversations/conversation_06.md` | this file | Claude (on request) |
