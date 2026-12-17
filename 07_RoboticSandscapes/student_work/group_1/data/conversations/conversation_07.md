# Conversation 07: folder moves, records, fabric tables, axonometric file / 대화 07: 폴더 이동, 기록, 패브릭 표, 액소노메트릭 파일

Session 14, 17 December 2026 / 세션 14, 2026년 12월 17일
Branch / 브랜치: `sand-group01` · last commit when written / 작성 시 마지막 커밋: `5d2e4b3` ("Changes to file structure after housekeeping")
Paths start from / 경로 기준: `07_RoboticSandscapes/student_work/group_1/`

Related files / 관련 파일: `data/conversations/conversation_06.md` (previous session, its §4 items / 이전 세션), `data/conversations/Handover.md` (current state / 현재 상태), `data/log/project_log.md` (day log / 일별 기록), `MY/axonometric.gh` (the new drawing file / 새 도면 파일), `CLAUDE.md` / `AGENTS.md` (AI rules / AI 규칙).

**Where a statement comes from / 출처:** **Real robot** (logs in `data/log/runs/`) · **Fake robot** · **In memory** (computed, also through the LAMCP bridge, read only) · **Live** (read from the open `MY/axonometric.gh` through the bridge) · **Test document** (a hidden Rhino document, nothing baked into the user's file) · **User**.

**How this session worked / 작업 방식:** the user allowed Claude to make changes after asking (session permission, also for canvas edits in `MY/axonometric.gh`). Code was always drafted in the scratchpad, tested in memory, then pasted by the user or placed by Claude through the bridge on request. Nothing was sent to a robot.

---

## 0. New session: start here / 새 세션: 여기서 시작

**EN**
1. Read this file, sections 1, 4 and 7. Then `Handover.md` sections 0, 7, 8 (8A now has A9, the sand-level step).
2. `git status`, `git log --oneline -8`. Trust the files over this text.
3. To work on the drawing: ask the user to open `MY/axonometric.gh` in Rhino (never open a `.gh` from a script). The bridge only reads open documents.
4. The axonometric scripts live **inside the GH components** of `MY/axonometric.gh`. Their scratchpad copies (section 8) can be cleared at any time; read the live code with `TryGetSource()` through the bridge.
5. Follow `CLAUDE.md`: propose, ask before changing anything, test in memory or on the fake robot, say how it was tested.

**KO**
1. 이 파일 1, 4, 7장, 그다음 `Handover.md` 0, 7, 8장(8A에 모래 높이 측정 A9 추가)을 읽습니다.
2. `git status`, `git log --oneline -8`. 이 글보다 실제 파일을 믿습니다.
3. 도면 작업: 사용자에게 Rhino에서 `MY/axonometric.gh`를 열어 달라고 요청(스크립트로 `.gh`를 열지 않기).
4. 액소노메트릭 스크립트는 `MY/axonometric.gh`의 GH 컴포넌트 **안에** 있습니다. 임시 폴더 사본은 언제든 지워질 수 있습니다.
5. `CLAUDE.md` 따르기: 제안, 변경 전 질문, 테스트, 테스트 방법 밝히기.

---

## 1. Where things stand / 현재 상태

**EN.** The folders were reorganised by the user (section 2.1) and every living path was updated; the code that reads and writes run logs now uses `data/log/runs/`. The record corrections A1-A6 and the new 8A item A9 are in `Handover.md` and `project_log.md`. The fabric tables are filled (21 runs, 7 fabric rows incl. two combined rows). `MY/axonometric.gh` is built end to end (stages 1-8): it rebuilds every complete run from its log (stamps, heads, sand + cast surfaces with contours, fabric weave, robot paths), colours it by depth / head / order through a Gradient, lays the 21 runs out on a grid that reads regular in any isometric view (NE, NW, SE, SW, or the current viewport), adds each tile's reports, circled stamp numbers and legends, captures the sheet as one PNG, and bakes what is in view to Rhino layers with the preview colours. The user tested the bake: it works. Current view setting: **SE** (X+ bottom right, Y+ top right of the screen).

**KO.** 사용자가 폴더를 재구성했고(2.1장) 모든 현행 경로를 고쳤습니다; 실행 로그는 이제 `data/log/runs/`. 기록 수정 A1-A6과 새 8A 항목 A9가 Handover와 일별 기록에 들어갔습니다. 패브릭 표 완료(실행 21개, 패브릭 행 7개). `MY/axonometric.gh` 1-8단계 완성: 로그로 모든 실행을 재구성하고, 색, 그리드 배치(모든 아이소메트릭 뷰), 타일 보고, 스탬프 번호, 범례, PNG 캡처, 보이는 것 베이크(미리보기 색). 사용자가 베이크 확인. 현재 뷰: **SE**.

---

## 2. What was done / 작업 내용

### 2.1 Folder moves (user) and path updates / 폴더 이동(사용자)과 경로 수정
| Old / 이전 | New / 새 |
|---|---|
| `MY/conversations/` | `data/conversations/` |
| `MY/log/` (data, fabrics, scripts, `project_log.md`) | `data/log/` |
| `MY/backups/` | `data/backups/` |
| `data/logs/` (run logs) | `data/log/runs/` |
| `compas_rrc_python/` | `examples/compas_rrc_python/` |
| `MY/abb_send_trial/` | `examples/compas_rrc_python/abb_send_trial/` |

Updated (Claude, with the user's OK; paths only, code unchanged by AST where Python): `send_to_robot_abb.py` (`LOGS` → `data/log/runs`), `data/log/scripts/log_metrics.py` (glob + comments), `gh_snapshot.py` (comment), `Handover.md`, the guide, `project_log.md`, `progress_debrief.md` (`git log --follow`), `conversation_06.md`, `presentations/axon_render_brief.md`, and the graphics page (`extract_records.py`, `app.js`, `index.html`, `README.md`, `events.json`, `figures*.js`). `CLAUDE.md`, `AGENTS.md`, `code-style.md`: user. Left as history: `conversation_01-05`, `MY/models/python/robot_setup.md`, `project_log.md` line on the 11 Dec move.

### 2.2 Records (Phase 1) / 기록(1단계)
A1-A5 applied to `Handover.md` and `project_log.md` (JW's job ran three times on 14 Dec; 13 Dec was a robot day with seven runs; run tables for 9 Dec afternoon, 11 Dec morning, 13 and 14 Dec; logs in Git; C1 speed note). A6: JW deleted her files on purpose (Q1); references marked "deleted, in Git at `3577f6e^`". A9 (Q2): "measure the sand level before the next real run" in Handover 8A. **A7 is open** (section 4).

### 2.3 Fabric tables (Phase 2) / 패브릭 표(2단계)
PS and the user filled `data/for_pasathorn.xlsx`; Claude's converter wrote `data/log/fabrics/fabric_runs.csv` (21 runs) and `fabrics.csv` (7 rows: none/none, elastic pinned, elastic loose, mesh, plastic, elastic+plastic, elastic+mesh). Combined rows follow the layer that touches the sand (user's notes). Pinned elastic keeps 0 % depth (it springs back).

### 2.4 Presentation graphics / 발표 그래픽
S3 chord: folder colours (palette / one colour), reverse gradient, fade ribbons by state and by folder, faded strength. B1: "Events for slides" copy table first; four events corrected to the new records (11, 13, 14, 16 Dec). Tests: page self test 308 changes / 0 failures, export test 0 failures (headless Chrome).

### 2.5 `MY/axonometric.gh` (stages 1-8) / 액소노메트릭 파일
| Group | Component | What it does |
|---|---|---|
| 01 RUNS | Run logs | reads the runs listed in the Runs panel from `..\data\log\runs` and the fabric CSVs; points and move kinds `{run; stamp}`; `run_data` |
| 02 STAMPS | Stamps | per stamp: centre at sand level, bottom, depth, tilt, cell shape on the 40 mm grid, cell outline, pressed corners, plane; head blocks per run |
| 03 HEADS | Heads (was Py3) | one head per run at a share of the run, pads on the pressed corners (`6leg/4leg/3leg_stamp`) |
| 04 SAND + CAST | Sand + cast | steps 3-5 copied from `sand_design_final.gh` (influence, edge, kept as inputs; settings per run from its fabric), contours (fast mesh or exact), cast as mirror |
| 05 FABRIC | Fabric | layers from the fabric name (top first), each scaled by its depth kept against the run's; weave: elastic diagrid, mesh square, plastic lines in Y; spacing and layer gap sliders |
| 06 PATHS | Paths | travel stretches, presses (hover → bottom along the axis), dots (mesh spheres) |
| 07 COLOUR | Colour + Gradients | t per stamp and per contour (depth / head / order) for Gradient components |
| 08 LAYOUT | Layout | stacks (layer gap, now 0), layer toggles (cast, sand, fabric, paths), box, connectors, grid regular in the chosen view, data block with the run's reports in a fixed number of rows |
| 08 LAYOUT | Key tile (disabled by the user) | one run enlarged right of the grid with circled numbers, table, legend |
| 08 LAYOUT | Key info | every run's circled stamp numbers, legend strip, optional tables, on its own tile |
| 08 CAPTURE | Capture | one PNG of the sheet in the chosen view; the user's view restored exactly |
| 08 BAKE | Bake key / Bake info copies, Bake view | per-layer bakes; **Bake view** bakes every enabled, shown Custom Preview to `Axonometric view::<preview name>` in its colours; dots → point + circle facing the camera (+ hatch), flat meshes → outline + hatch |

View list: NE, NW, SW, SE, CURRENT (all four isometrics and the active viewport).

---

## 3. Tests and how they were done / 테스트와 방법
| Thing / 대상 | Result / 결과 | How / 방법 |
|---|---|---|
| Sender after the `data/log/runs` move | `LOGS` resolves to the folder with 54 logs; fake robot 129 done, end park, lowest −55.0 | In memory + Fake robot |
| `log_metrics.py` after the move | runs tables identical (54 runs, 2,589 rows) | scratch copy of the folders |
| Phase 1 drafts | each old text found once, tables complete, project files = reviewed drafts | In memory |
| Fabric converter | 21 runs, every fabric + fixing in `fabrics.csv`, template columns unchanged | In memory |
| Stage 1 | stamps, moves, time, lowest z = `runs_summary.csv`; path within 1.5 mm (summary rounds per stamp) | In memory + Live |
| Stage 2 | 15:30 vs `8812c05` and 16:25 vs `1bd0100`: centres 0.006 mm, depth 0.005 mm, tilt 0.007°, shapes 129/129 and 104/104; head blocks = `fabric_runs.csv` | In memory + Live |
| Stage 3 | every pad within 0.02 mm of its pressed corner (1,888 stamps) | In memory + Live |
| Stage 4 | with the final GH's own corners the copy reproduces its surface to 0.009 mm; from the logs up to 1.55 mm at 4 % of the grid (log noise at shared corners) | In memory |
| Stage 5 | weave directions and 10 mm spacing, lines on their mesh, pinned elastic flat | In memory + Live |
| Stage 6 | travel + presses = logged path length (0.000 mm) | In memory + Live |
| Stage 7 | Gradient colours = swatch version when the gradient is linear | In memory |
| Layout, Key tile, Key info | NE, NW, SE, SW, CURRENT: regular grid, first tile top left, text faces the view, no overlaps; NE / SW unchanged | In memory with the live inputs |
| Capture | sheet fills 92 % of the height; user's view restored exactly (camera, target, frustum) | on the user's view, images in the scratchpad |
| Bake layer, Bake view | colours by preview pairing (245 dot colours, 20 legend colours), circles face the camera, re-bake replaces | Test document; then the user baked: works |
| Not tested / 테스트 안 함 | CURRENT with a freely rotated view; Make2D keeping object colours; the stamp tables per tile on a board | – |

---

## 4. Outstanding / 미결 항목
| # | EN | KO |
|---|---|---|
| O1 | **A7 / Stage 9:** add `MY/axonometric.gh` and `data/log/fabrics/` to Handover §2 / §4.4 (the surface code is a copy, decision 5.6 of conversation 06) and a 17 Dec section + At a glance row to `data/log/project_log.md`. | A7: Handover와 일별 기록에 새 파일 추가. |
| O2 | **Save and commit** (user): `MY/axonometric.gh`, `data/log/fabrics/*.csv`, `data/for_pasathorn.xlsx`, `presentations/data_graphics/*`, this file. Never commit `data/~$*.xlsx`. | 저장과 커밋(사용자). |
| O3 | **Script copies:** the stage scripts exist only inside `MY/axonometric.gh` and in the scratchpad (`…/scratchpad/axon/stage*.py`, can be cleared). If wanted, ask Claude to copy them into a new folder (e.g. `MY/axon_scripts/`). | 스크립트 사본 보관 여부. |
| O4 | **Guide wording:** `abb_robot_guide_and_progress.md` file table and setup table still say run logs are "ignored by git / not committed" (only the path was changed). | 가이드 문구 수정. |
| O5 | **Graphics:** G1 rerun `extract_records.py` with Excel closed; G2 human checks; G3 commit; G4 audit scripts in scratchpad `442152724080`; decide whether `examples/compas_rrc_python/abb_send_trial` should count as "archive" (now "copied library / reference"); `figures_feature.js` groups compas_rrc under "examples" now (one-line fix); `RUN_JOB` in `figures_more.js` maps 13 Dec to `1bd0100`, but the 13 Dec full runs were another job (not in Git). | 그래픽 남은 일. |
| O6 | **Axonometric polish:** run picker: multiply by List Length − 1 (1.0 wraps to the first run); sheet ratio vs 16:9 (`report`; with layer gap 0 about 6 columns); the surface line in the data block is wider than a tile (shorter line, smaller text or fewer Data rows); CURRENT untested with a rotated view; Make2D colours untested (print from the SE view keeps colours). | 액소노메트릭 마무리. |
| O7 | **Robot (team):** W2/A9 measure the sand level (the job assumes Z −30); W3/A4 save the real `MAS_Sand_Scoop` module; W4/B1 measurements for the presentation. | 로봇 관련(팀). |
| O8 | **Paused until the user says so:** D1 carving, D4 merging GH files, D5 laser scanner, the render brief, the depth-map generator. | 보류. |

---

## 5. Decisions / 결정
| # | EN | KO |
|---|---|---|
| 1 | Folder structure as in 2.1 (user). Old session records keep their old paths. | 폴더 구조; 옛 기록은 그대로. |
| 2 | JW deleted her files on purpose (Q1). Sand-level measurement is Handover 8A A9 (Q2). | Q1, Q2 답. |
| 3 | Fabric: two-fabric runs as combined rows (`elastic+plastic` / `pinned+loose`); combined settings follow the layer on the sand; textiles are removed before casting, so the model surface is the sand. | 패브릭 결정. |
| 4 | Axonometric: fabric layer drawn; only axonometrics; exploded stack (now layer gap 0 with layer toggles); cast at the bottom; head built in, off by default, one per tile at a share of the run; box outline toggle; contours 1-5 mm; weave patterns as in 2.5 with spacing 2-20 mm; paths: travel dashed, presses, dots, each with a toggle; colour by depth / head / order through a Gradient; key information per run on its own tile; tables off by default; reports in a fixed number of rows. | 액소노메트릭 결정. |
| 5 | View: **SE** (X+ bottom right, Y+ top right); all four isometrics and CURRENT available. | 뷰: SE. |
| 6 | Capture: one PNG of the whole sheet. Bake: on each run's tile; final bake through **Bake view** (what is in view, preview colours); dots become circles only at bake time (option 1). | 캡처와 베이크. |
| 7 | S3 controls and B1 events table as in 2.4. | 그래픽 결정. |

---

## 6. Learnings / 배운 점
| EN | KO |
|---|---|
| A run log is enough to rebuild a stamp: centre = where hover → bottom crosses the sand level, depth = sand − bottom z, tilt = that line's angle, shape from the 40 mm triangle grid (labelling with the fewest head blocks). | 로그만으로 스탬프 재구성 가능. |
| Tilted heads press their low pads deeper by side × sin(tilt) (up to ~20 mm for hexagons at 30°). | 기울어진 헤드는 낮은 쪽 패드가 더 깊음. |
| A Custom Preview (and any component) pairs trees **by branch index**, not by path: every run needs its branch, empty ones too, or colours shift to other runs. | 트리는 경로가 아니라 순서로 짝지어짐. |
| A list input fed a tree with many branches runs the component once per branch: Flatten it. | 리스트 입력 + 여러 가지 트리 → Flatten. |
| A Python dict on a GH output is split into its keys. | dict 출력은 키로 나뉨. |
| Text placed in a view plane through the origin is right on screen but far away in 3D; move it along the line of sight to its tile (same screen position). | 텍스트는 시선 방향으로 타일 깊이로 이동. |
| Screen axes of a view: right = forward × Z, up = right × forward; grid steps on the ground from a 2 × 2 solve (one unit right / up on screen). | 뷰의 화면 축과 그리드 단계. |
| Speed: contours on a NURBS surface are slow (1.6 s per run) → mesh contours (0.2 s); many plane cuts are slow → one `Curve.ProjectToMesh` call; numpy is available in Rhino 8 CPython; per-run caches in `scriptcontext.sticky`. | 속도 개선 방법. |

---

## 7. Pitfalls / 주의점
| Pitfall / 주의점 | What happened / 상황 | How to avoid / 피하는 법 |
|---|---|---|
| Contour preview 75 s | stamp colours (1,888 branches) wired to contours (21 branches) | wire `contour_t` to the contour Gradient; keep empty branches |
| Cloned previews hidden | copies of a hidden Custom Preview were hidden too | check `Hidden` after cloning |
| `SetSource` | resets every input to "ghdoc Object" | re-apply GooConverter (No Type Hint) and access right after |
| New objects by GUID | `FindObject(guid)` returned None just after adding | find them by NickName |
| `AllData(True)[0]`, `Paths[k]` out of range | "SystemError: error return without exception set" | `next(iter(...))`, check counts first |
| `ViewCapture.CaptureToBitmap(settings)` | Python.NET picked the wrong overload | `.Overloads[ViewCaptureSettings](st)`; the window capture still framed wrongly → capture at the viewport's shape and crop |
| `PushViewProjection` / `PopViewProjection` | did not restore the view | save `ViewportInfo` + `CameraTarget`, restore both |
| Layer settings | changes on `doc.Layers[i]` did not stick | `doc.Layers.Modify(layer, i, True)` |
| Built-in "Dashed" linetype | found by name but index −1, cannot be assigned | own "Axon dashed" linetype |
| Hatch patterns | the table is empty | add `HatchPattern.Defaults.Solid` |
| Unions of bounding boxes | text far in depth inflated the frame | frame from each item's own box |
| Headless Edge | returned nothing on 17 Dec | headless Chrome through Python `subprocess` |
| Excel lock file | `data/~$for_pasathorn.xlsx` while the workbook is open | close Excel before reading or extracting; never commit it |
| Moved folders | code that writes (sender `LOGS`) is easy to miss | grep for the old path in code first, then docs |

---

## 8. Files touched this session / 이번 세션 관련 파일
| File / 파일 | Change / 변경 | By / 누가 |
|---|---|---|
| folders (2.1) | moved | user (`5d2e4b3`) |
| `send_to_robot_abb.py`, `data/log/scripts/log_metrics.py`, `gh_snapshot.py` | paths (code and comments) | Claude (user's OK) |
| `Handover.md`, `project_log.md` | paths; A1-A6, A9 | Claude (reviewed drafts, user's OK) |
| guide, `progress_debrief.md`, `conversation_06.md`, `axon_render_brief.md` | paths; conversation_06 §4 marks | Claude (user's OK) |
| `CLAUDE.md`, `AGENTS.md`, `.claude/rules/code-style.md` | paths | user |
| `data/log/fabrics/fabric_runs.csv`, `fabrics.csv` | written from the workbook | Claude (on request) |
| `data/for_pasathorn.xlsx` | filled | PS, user |
| `presentations/data_graphics/*` | paths, S3 controls, B1 events table, events corrected | Claude (on request) |
| `MY/axonometric.gh` | stages 1-8 (pasted by the user; Key tile, Key info, Capture, Bake copies, Bake view and previews placed by Claude on request) | user + Claude |
| `data/conversations/conversation_07.md` | this file | Claude (on request) |
| scratchpad `862479145472/scratchpad/` | `axon/stage*.py` (code copies), `phase1/`, `phase2/workbook_to_csv.py`, test images | Claude (temporary) |
