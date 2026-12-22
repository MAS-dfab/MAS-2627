# Conversation 08: board graphics, workflow drawings, toolpath lengths, run times / 대화 08: 보드 그래픽, 작업 흐름 도면, 툴패스 길이, 실행 시간

Session 15, 17-19 December 2026 (continues conversation 07 in the same chat) / 세션 15, 2026년 12월 17-19일 (대화 07과 같은 채팅에서 계속)
Branch / 브랜치: `sand-group01` · last commit when written / 작성 시 마지막 커밋: `9c46b2a` ("Edits to history, fabrics, presentation graphics", 18 Dec 00:10)
Paths start from / 경로 기준: `07_RoboticSandscapes/student_work/group_1/`

Related files / 관련 파일: `data/conversations/conversation_07.md` (previous record, its §4 items / 이전 기록), `data/conversations/Handover.md` (current state / 현재 상태), `data/log/project_log.md` (day log / 일별 기록), `presentations/data_graphics/README.md` (the graphics page / 그래픽 페이지), `presentations/261218_Robotic_Sandscapes_Group 01.pdf` (draft deck / 발표 초안), `CLAUDE.md` / `AGENTS.md` (AI rules / AI 규칙).

**Where a statement comes from / 출처:** **Run logs** (`data/log/runs/`) · **Page test** (headless Chrome on a local server: self test, export test, console) · **By eye** (a rendered image was looked at) · **In memory** (computed) · **User**.

**How this session worked / 작업 방식:** the user allowed Claude to make changes after asking (session permission). Changes were proposed first, then applied and tested. Nothing was sent to a robot; no robot code, `settings.json` or `.gh` file was changed by Claude. The user commits.

---

## 0. New session: start here / 새 세션: 여기서 시작

**EN**
1. Read this file, sections 1, 4 and 7. Open items from conversation 07 are carried over in section 4.
2. `git status`, `git log --oneline -8`. Trust the files over this text. When this was written, part of the page work was not committed (O1).
3. To see the graphics: in `group_1` run `python -m http.server 18765 --bind 127.0.0.1`, then open `http://127.0.0.1:18765/presentations/data_graphics/index.html?autoload` (one figure: `&fig=P1`; a tabled figure also needs `&tabled`). Never use port 8765 (Rhino's bridge).
4. After changing a figure: reload with Ctrl+Shift+R and press **Reset** on its card (the browser remembers old options).
5. Follow `CLAUDE.md`: propose, ask before changing anything, test, say how it was tested. The session permission above ended with this session.

**KO**
1. 이 파일 1, 4, 7장을 읽습니다. 대화 07의 미결 항목은 4장으로 옮겼습니다.
2. `git status`, `git log --oneline -8`. 이 글보다 실제 파일을 믿습니다. 작성 시 페이지 작업 일부가 커밋되지 않았습니다(O1).
3. 그래픽 보기: `group_1`에서 위의 서버 명령을 실행하고 주소를 엽니다(한 그림: `&fig=P1`, 보류 그림은 `&tabled`도 필요). 포트 8765는 사용 금지(Rhino 브리지).
4. 그림을 바꾼 뒤: Ctrl+Shift+R로 새로고침하고 카드의 **Reset**을 누릅니다(브라우저가 이전 옵션을 기억함).
5. `CLAUDE.md` 따르기: 제안, 변경 전 질문, 테스트, 테스트 방법 밝히기. 위의 세션 허가는 이 세션으로 끝났습니다.

---

## 1. Where things stand / 현재 상태

**EN.** The graphics page has 22 figures in Present order: `B1 S2 C2a S4a S7 C2b S4b D1a D1b D2 S4c D2r D5 X4 A3 X1 S3 X3 S1 S5 P1 P2`. New since conversation 07: **A3** (unit blocks), **D2r** (ridgelines), **D5** (toolpath per run), **P1** (the workflow as exploded layers) and **P2** (the workflow as boxes and arrows); **D1a** has a line hatch between its two lines. The workbook and `fabric_runs.csv` hold toolpath lengths for all 21 runs in the sand, and the two scripts that make them are in `data/log/scripts/`. All page tests passed at the end (366 changes, 0 failures). The run times were analysed (2.6): full jobs run close to the estimate (median 1.04×), short tests do not (1.28×); why some runs were about 1.25× slower is still open.

**KO.** 그래픽 페이지는 발표 순서로 22개 그림입니다. 대화 07 이후 새 그림: **A3**(단위 블록), **D2r**(능선 그래프), **D5**(실행별 툴패스), **P1**(작업 흐름, 분해 레이어), **P2**(작업 흐름, 상자와 화살표); **D1a**는 두 선 사이에 빗금이 있습니다. 엑셀과 `fabric_runs.csv`에 모래 실행 21개의 툴패스 길이가 있고, 두 스크립트는 `data/log/scripts/`에 있습니다. 마지막 페이지 테스트 모두 통과(변경 366, 실패 0). 실행 시간 분석(2.6): 전체 작업은 예상에 가깝고(중앙값 1.04×) 짧은 테스트는 아님(1.28×); 일부 실행이 약 1.25× 느린 이유는 아직 미결입니다.

---

## 2. What was done / 작업 내용

### 2.1 Toolpath lengths and the two scripts / 툴패스 길이와 두 스크립트
- `data/for_pasathorn.xlsx`, sheet `fabric_runs`, columns M-O: `travel_m`, `presses_m`, `toolpath_m` for the 21 runs, from the run logs (presses = hover → bottom → hover, travel = every other move). Full jobs: about 51 m (11 and 13 Dec), 59-60 m (14 Dec).
- `data/log/scripts/add_toolpaths.py`: run logs → workbook. Needs `openpyxl` (the user installed 3.1.5 in `mas26_t1`).
- `data/log/scripts/workbook_to_csv.py`: workbook → `data/log/fabrics/fabric_runs.csv`, `fabrics.csv`. Standard library only.
- Both only check or print without `--write`. After new runs: `add_toolpaths.py --write`, then `workbook_to_csv.py --write`, with Excel closed.

### 2.2 New and changed figures / 새 그림과 변경
| Figure / 그림 | What it shows / 내용 | File / 파일 |
|---|---|---|
| A3 | lines of code (left) and solve time (right) per GH script component, as unit blocks; the first version is tabled as A3x | `figures_refs.js` |
| D2r | one ridge per run: seconds per stamp, coloured by head; each run on its own scale by default | `figures_refs.js` |
| D5 | travel and pressing length per run, total and metres per minute, fabric colours as F1 | `figures_flow.js` |
| D1a | the grey gap bars replaced by a hatch (colour, angle, spacing, line width) | `figures_final.js` |
| P1 | five isometric planes of the sand box carry the same 129 stamps: design, job, route, robot, sand. Switchable: inputs, Human Input marks, record column, threads, loop, numbers, words; five palettes; any stamp job version | `figures_layers.js` |
| P2 | flowchart in boxes and arrows; optional file names in the boxes | `figures_flow.js` |

### 2.3 Names of the workflow's members / 작업 흐름 구성 요소 이름
P1 and P2 read their headers from one list, `FLOW_NAMES` in `figures_flow.js` (approved by the user, 18 Dec).

| Header / 이름 | File / 파일 | Header / 이름 | File / 파일 |
|---|---|---|---|
| Configuration JSON | `data/settings.json` | Sender Helpers | `src/abb_*.py` |
| Tool 3D Models | `tools/single/*leg_stamp.3dm` | Run Logs | `data/log/runs/run_*.csv` |
| Sand Operations | `src/sand_operation_abb.py` | Run Metrics | `data/log/scripts/log_metrics.py` |
| Human Input | - | Operation Data | `data/log/data/` |
| GH Design File | `sand_design_final.gh` | Test Datasheet | `data/for_pasathorn.xlsx` |
| GH Snapshot | `data/log/scripts/gh_snapshot.py` | Data Conversion | `data/log/scripts/workbook_to_csv.py` |
| Stamp Job JSON | `data/out_stamping_gradient.json` | Membrane Data | `data/log/fabrics/` |
| Virtual Run | `tests/run_fake.py` | Overall Visualiser | `MY/axonometric.gh` |
| Robot Sender | `send_to_robot_abb.py` | History Extraction | `extract_history.py`, `extract_records.py` |
| Robot Connection | `docker/docker-compose.yml` | Data Visualiser | `presentations/data_graphics/index.html` |
| ABB PoWa CRB 1920 | - | | |

### 2.4 How data moves / 데이터 흐름
Measured sand level Z, sliders, `settings.json`, head models and the motion library → GH (checks, then Export) → job JSON → fake robot → sender (checks the job, then the stored tool and box frame, then `go`; changes heads; logs every move) → `data/log/runs/` → `log_metrics.py` → `data/log/data/` → graphics page. The workbook goes through `workbook_to_csv.py` to `data/log/fabrics/`; `MY/axonometric.gh` reads the run logs.

### 2.5 Answers given / 답변
- **S1 "external"** = compas, compas_rrc, Grasshopper and git (12 links); **"docs"** = `project_log.md`, `Handover.md` and the session records, read only by `extract_records.py` (3 links).
- **Commits per day (B1):** peaks on 4 Dec (13), **7 Dec (20, of which 5 merges; the first day on the real robot)**, 9 Dec (11), 11 Dec (10), 14 Dec (9), 16 Dec (9); none on 12 and 15 Dec.
- **B1 was checked and is correct.** Run series start at 0 because run logging began on 7 Dec.
- **Deck look (18 Dec draft):** white pages, black Arial, bold capital captions; colour comes from the photos. The "material" palettes are based on it.

### 2.6 Run times: actual against estimated / 실행 시간: 실제와 예상
"Estimated" is the sender's own plan (distance / speed, no acceleration or stops), **not** a simulation; head changes are in neither time. All numbers: **Run logs**.

| Runs / 실행 | Number / 수 | Median / 중앙값 |
|---|---|---|
| All | 54 | 1.22× |
| Real robot | 45 | 1.22× |
| RobotStudio | 9 | 1.09× |
| Real, under 60 operations | 27 | 1.28× |
| Real, 60 or more (full jobs) | 18 | **1.04×** |
| The 21 runs in the sand | 21 | 1.05× |

Same kind of job, 64 stamps on 9 Dec: RobotStudio 5.2 min, real robot 6.8 min (1.31×).

Why runs differ / 차이의 원인:
1. **Starting and stopping** is not in the estimate: about 1.7 s per stamp on 9 Dec (short presses, 1.37×), about 0.5 s on 14 Dec (long presses, 1.04×).
2. **Slow runs, cause open:** the identical 13 Dec job took 1.26× at 14:25 and 1.04× from 15:40; on 11 Dec the same job took 1.05× at 12:34 and 1.24× at 14:50. The presses were a steady 1.24-1.26× of the estimate through the whole run. Compared with the fast run of the same job, presses took 1.23× as long, but travel moves only 1.14× (13 Dec) and 1.02× (11 Dec). **This corrects the chat,** where Claude said it looked like a robot speed of about 80 %: that should slow travel just as clearly. The scanner-zone explanation in Handover C1 does not fit well either, because the slowdown is so steady.
3. **Single pauses** of 6-48 s on one move (9 Dec 14:55 and 18:10; 11 Dec 11:52, 12:34 and 16:25; 14 Dec 10:17). Without its 48 s pause, the 9 Dec 14:55 run is 1.27× instead of 1.64×.
4. **Turning on the spot** is estimated as 0 s: the RobotStudio run of 8 Dec took 66 min instead of 27 (2.47×, the tallest peak in D1a), and the GoFa carving runs of 7 Dec 1.12-1.50×.

---

## 3. Tests and how they were done / 테스트와 방법
| Thing / 대상 | Result / 결과 | How / 방법 |
|---|---|---|
| Graphics page, final state | self test 366 changes, 0 failures; export test 0 failures; no console messages | Page test |
| Every figure, each option alone (48 figures, 816 drawings) and P1 in 1,508 combinations | no errors; P1 without overlapping or cut-off words; two old faults in tabled figures (O4) | test script in the scratchpad |
| D2r, D5 input | head blocks = presses = `stamps` for all 21 runs | In memory |
| Toolpath lengths | totals equal `runs_summary.csv` | In memory |
| `workbook_to_csv.py` | same output as the first (openpyxl) version, apart from two fixed decimals; after the user's own run 0 lines differ | In memory, then run by the user |
| `add_toolpaths.py` | all 21 runs match the CSV; after the user's `--write` no cell changed | In memory, then run by the user |
| A3, D2r, D5, D1a, P1, P2 | looked right | By eye (not every palette) |
| Not tested / 테스트 안 함 | loading the page by picking folders (needs a person); a workbook last saved by Excel itself with `add_toolpaths.py`; exported PNGs were not opened after the last changes | - |

---

## 4. Outstanding / 미결 항목
| # | EN | KO |
|---|---|---|
| O1 | **Commit** (user). Changed or new after `9c46b2a`: `presentations/data_graphics/` (`README.md`, `app.js`, `index.html`, `figures_final.js`, `figures_flow.js`, `figures_layers.js`, exports, references), `MY/axonometric.gh`, `MY/axonometric.3dm`, `MY/Overall Axons.ai`, this file. Some were staged before later edits: stage them again. | 커밋(사용자). 일부는 스테이지 후 다시 수정됨: 다시 스테이지. |
| O2 | **Export P1 and P2 again** (user): the PNGs in `exports/` are from before the new names and the sand-level fix. | P1, P2 다시 내보내기. |
| O3 | **Handover C1 (slow runs):** add the findings of 2.6 point 2 and mark the cause as open. For the next robot day: note the pendant speed and who is in the scanner zone for each run. Can anyone recall a change on 13 Dec between 14:25 and 15:40? | Handover C1에 2.6의 2번 추가, 원인은 미결로; 다음 실행 때 펜던트 속도와 스캐너 구역 기록. |
| O4 | **Two faults in tabled figures:** B4 shows "undefined" for inputs without a value when "Only inputs that changed" is off; in X6 five long file names run off the drawing. Offered, not answered. | 보류 그림 B4, X6의 작은 오류. |
| O5 | **Data refresh:** run `extract_history.py` and `extract_records.py` with Excel closed (new commits, the two new scripts in S1 / X3). Carried over as G1. | 데이터 갱신. |
| O6 | **Deck wording:** the D1a slide calls the second line simulated; "estimated" is correct. | 슬라이드 문구: "estimated"가 맞음. |
| O7 | **Records (07 O1 / A7):** `MY/axonometric.gh`, `data/log/fabrics/` and the two new scripts are not in `Handover.md`; `project_log.md` has no sections for 17 and 18 Dec. | 기록: Handover와 일별 기록에 추가. |
| O8 | Workbook cell L9 holds a stray backtick (harmless). New runs need a row in the workbook before the two scripts are run. | 엑셀 L9의 불필요한 문자(무해). |
| O9 | **Carried over from 07, unchanged:** O3 copies of the axonometric scripts (only in the GH file and the scratchpad), O4 guide wording "ignored by git", O5 graphics G2 / G4 and the 13 Dec `RUN_JOB`, O6 axonometric polish, O7 robot items (A9 sand level, A4 module, B1 measurements), O8 paused items. | 대화 07에서 그대로 넘어온 항목. |

---

## 5. Decisions / 결정
| # | EN | KO |
|---|---|---|
| 1 | A3 is a board figure again, as unit blocks; D2r joins D2; D5 shows the toolpath lengths. | A3, D2r, D5 추가. |
| 2 | The workflow is shown twice: P1 (exploded layers, little text) and P2 (boxes and arrows, full detail). | 작업 흐름 그림 두 개: P1, P2. |
| 3 | Colours: the "material" palette from the deck's photos (concrete, black textile, sand, pine, teal ring, dark wood); other palettes selectable in P1. | 색: 발표 사진의 재료 색. |
| 4 | P1: inputs, Human Input marks and the record column are each switchable. | P1의 세 부분은 각각 켜고 끔. |
| 5 | **The sand level Z is measured first**, before the GH file writes the job (P1: layer 1 Design, above Export). | **모래 높이는 GH가 작업을 쓰기 전에 먼저 측정.** |
| 6 | Headers as in 2.3. | 이름은 2.3과 같음. |
| 7 | P2b (the flowchart as circles) was built and **scrapped** by the user. | P2b(원형 흐름도)는 폐기. |
| 8 | B1 stays as it is. | B1은 그대로. |

---

## 6. Learnings / 배운 점
| EN | KO |
|---|---|
| One median for all runs hides two groups (short tests 1.28×, full jobs 1.04×): quote the group that fits the sentence. | 전체 중앙값 하나는 두 그룹을 숨김. |
| Comparing two runs of the **same** job move by move says more about speed than the totals; split presses and travel. | 같은 작업의 두 실행을 이동별로 비교. |
| A workflow reads faster when one real thing (the same stamps) is followed through every stage than as boxes with text. | 같은 스탬프를 단계마다 따라가면 이해가 빠름. |
| Ridgelines with one scale go flat when a few runs are much slower; give each run its own scale and write the median beside it. | 능선 그래프는 실행별 스케일 + 중앙값. |
| Shared names in one list (`FLOW_NAMES`) keep several figures the same. | 이름은 한 목록에서. |
| Drawing every option and combination, and checking for `NaN`, overlapping and cut-off text, finds faults that a click test misses. | 모든 조합을 그려 보면 숨은 오류를 찾음. |

---

## 7. Pitfalls / 주의점
| Pitfall / 주의점 | What happened / 상황 | How to avoid / 피하는 법 |
|---|---|---|
| `needs: []` on a figure | P2 (then P1) was drawn before the data had loaded and logged an error | list the data a figure uses in `app.js` |
| `&fig=` with a tabled figure | "figure … not drawn" | add `&tabled` |
| Saved options in the browser | an old colour or switch stays after a default changed | Reset on the card, then Ctrl+Shift+R |
| Workbook saved by openpyxl | no `sharedStrings.xml`, so a simple zip reader failed | `workbook_to_csv.py` reads both kinds |
| Excel open while a script writes | the save fails or is overwritten | close Excel first |
| Estimated text widths | capitals are wider than the estimate and left their shape | measure with a canvas `measureText` |
| Very long shell command on Windows | refused before it ran | save it as a script file, run that |
| A cause stated too early | the "80 % speed" explanation did not survive the check of the travel moves | test an explanation against every kind of move first |

---

## 8. Files touched this session / 이번 세션 관련 파일
| File / 파일 | Change / 변경 | By / 누가 |
|---|---|---|
| `data/for_pasathorn.xlsx` | columns M-O | Claude, then the user's own run |
| `data/log/fabrics/fabric_runs.csv` | three toolpath columns | Claude, then the user's own run |
| `data/log/scripts/workbook_to_csv.py`, `add_toolpaths.py` | new | Claude (on request) |
| `presentations/data_graphics/figures_refs.js`, `figures_flow.js`, `figures_layers.js` | new: A3, D2r; D5, P2, `FLOW_NAMES`; P1 | Claude (on request) |
| `presentations/data_graphics/figures_final.js` | D1a hatch | Claude (on request) |
| `presentations/data_graphics/app.js`, `index.html`, `README.md` | figure list, script lines, descriptions | Claude (user's OK) |
| `presentations/data_graphics/exports/`, `reference/` | exports and new references | user |
| `MY/axonometric.gh`, `MY/axonometric.3dm`, `MY/Overall Axons.ai` | drawings for the boards | user |
| `data/conversations/conversation_08.md` | this file | Claude (on request) |
| scratchpad `862479145472/scratchpad/` (temporary) | `axon/stage*.py` (script copies), `figures_bubbles_scrapped.js` (P2b), `sweep_server.py`, `page_test.py`, `ratio.py`, `xlsx_backup/`, test images | Claude |
