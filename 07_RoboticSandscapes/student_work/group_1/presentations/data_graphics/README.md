# Data graphics for the final boards / 최종 보드용 데이터 그래픽

A local web page that reads the project's own logs and history and draws the figures for the boards. Nothing is uploaded and nothing is sent to a robot.
프로젝트 자체 로그와 기록을 읽어 보드용 그림을 그리는 로컬 웹 페이지입니다. 아무것도 업로드하거나 로봇으로 보내지 않습니다.

## 1. Open it / 열기

- **With a local server (easiest):** in `group_1`, run `python -m http.server 18765 --bind 127.0.0.1`, then open `http://127.0.0.1:18765/presentations/data_graphics/index.html?autoload`. Never use port 8765 (Rhino's bridge).
- **Without a server:** open `index.html` in Edge or Chrome and pick two folders: **Log** = `data/log`, **History** = `presentations/data_graphics`.
- After a change to the files, reload with **Ctrl+Shift+R** (a plain reload can keep old scripts).

## 2. The final figures / 최종 그림

| ID | Figure |
|---|---|
| B1 | Commits per day (left axis) and pipeline Python lines (right axis); phases as optional shades |
| C2a, C2b | Depth and tilt per stamp, one row per job version |
| D1a, D1b | Estimated and actual minutes per run; actual / planned ratio |
| D2 | Seconds per stamp by head (labels can be switched off) |
| D5 | Toolpath per run (`figures_flow.js`): travel to the left, pressing (hover → bottom → hover) to the right, as unit blocks or bars, metres per run or millimetres per stamp; run names in the fabric colours of F1; total and metres per minute on the right |
| X4 | Radial code tree (GH groups and Python, sized by lines) |
| A3 | Diverging unit blocks (after the AFC / NFC reference, `figures_refs.js`): per GH script component, lines of code to the left (dark = code, light = comments and blanks; tick = the snapshot before) and solve time to the right; block size auto or set; the first bar version is tabled as A3x |
| X1 | Alluvial: group_1 folder → rule-based class → cleaning state |
| X3 | Chord: dependencies of the current setup's scripts, arrows = data flow |
| P1 | Exploded layers (`figures_layers.js`, after reference `1d96709c…`): one stamp job through five isometric planes of the box in the SE view of the axonometric drawings: 1 design (stamp centres by head), 2 job (depth as dot size, tilt as a stroke), 3 route (run order, rings at head changes), 4 robot (each press as a pin, length = depth), 5 sand (head outlines); threads through the planes for every n-th stamp, a dashed loop from the logs back to the design, one number per layer; palette (material, deck charts, black + ochre, page colours, greys) and job version selectable. Three switchable parts bring back the other members: **inputs** as features of the planes (box size from settings.json as dimensions, travel height, head outlines from tools/single in the key, pin = one Press of the motion library, rings in the light ring's tool-change colour, a dashed ROS · RRC footprint between route and robot), **Human Input marks** where a person acts (measure the sand level for the GH file, Export, mount each head and type go, fill in the workbook) and a **record column** (a small plane per layer: GH snapshot, fake-robot test, run logs, fabric workbook, then the extract scripts, this page and the axonometric file). The box-and-arrow flowchart is P2 |
| P2 | Flowchart (`figures_flow.js`): inputs → GH → job and fake-robot test → sender → robot, then the run logs back into `data/log/` and this page, as boxes and arrows; stage colours, box style, arrow labels, live numbers and the file names in the boxes can be switched. P1 and P2 take their headers from one list, `FLOW_NAMES` in `figures_flow.js` |

**Companion series** (section 3 of the page, `figures_series.js`): one visual family beside the finals, after the references in `reference/` (ribbon chords, edge bundling, radial tree, small-multiple networks), vivid colours as X1; each card names its final figure and follows it in Present and Export all.

| ID | Companion | Figure |
|---|---|---|
| S2 | B1 | Ribbon chord: areas (or top-level folders) changed together in one commit; loops = commits that changed one area only; period all / before 8 Dec / from 8 Dec |
| S4a | C2a | Ribbon chord: the three heads and bands of stamp depth (5 mm, adjustable); job version latest, any one, or all together |
| S7 | C2a | Small multiples: one tile per stamp job version (as C2, or all), the sand box from the top at the same scale in every tile; stamps = head marks (or coloured by depth / tilt), links = neighbouring stamps (mesh) and/or the robot's order; optional rings on stamps new or changed since the version before; head mix before → after under each tile |
| S4b | C2b | Same for tilt (10° bands centred on 0, so flat stamps sit in the middle band) |
| S4c | D2 | Same for seconds per press in the real runs in the sand (2 s bands; from 20 s up one last band); all days or one day |
| D2r | D2 | Ridgelines (after the "peak time of day" reference, `figures_refs.js`): one ridge per complete run of `fabric_runs.csv`, height = seconds per stamp (smoothed), filled in the colour of the head pressing (from the run's head blocks, checked against the presses); height from 0 s, from the lowest value, or each run on its own scale (default); median on the right |
| S3 | X1 | Ribbon chord: folders of group_1 (largest first) and the cleaning state of their files (files or MB); ribbon colour by state, folder or gradient (gradient can be reversed); folders in X1's colours or all one colour; ribbons into chosen states, or of one folder, can be faded out (strength slider) |
| S1 | X3 | Ribbon chord: parts of the setup (GH, motion library, sender, fake robot, data, logging, graphics, docs, external) and the data flowing between them; optional call-out notes |
| S5 | X3 | Edge bundling as a chord: each of the 26 files and modules of X3's 43 links is an arc (length = links), grouped by part with a larger gap between parts; ribbons bundled through part hubs and the centre (bundling strength slider); all chord features (fade, in/out band, arrow tips, gradient colour, borders, ticks, notes), optional faint tree and highlight of one file. The first dots-and-lines version is tabled as S5x |
| S6 | X4 | Not a separate figure: X4's option "Flare style" redraws it as a radial tree after the flare reference (thin curved links, small dots, every leaf named; part colours with a legend, or grey) |

Direction (S1, S3, S4, S5): by default each ribbon or link is solid at its sender and fades towards its receiver, plus (chords) a thin band inside each arc (solid = outgoing, outlined = incoming); option "Direction shown by" also offers arrow tips or colour only. "Ribbon colour: gradient" runs from the sender's colour to the receiver's (shows the pair, not the direction). Chords have borders around arcs and ribbons: colour (white), thickness, line (solid, dashed, dotted). S2 has no direction (changed together).

Other figures are in the closed **Tabled** section at the bottom (drawn when opened). Line graphs carry no text: the grid only; every value, date and name is in **Information to copy** under each figure.

## 3. Options, export, present / 옵션, 내보내기, 발표

- Each figure has its own colours, layers and sliders; they are kept in this browser. **Reset** goes back to the defaults.
- Per figure: **SVG**, **PNG 2×**, **PNG 4×**. Above the figures: **Export all final figures** (SVG + PNG 4×) and **Export all copy tables** (TSV, pastes into slides or Excel).
- **Present (full screen):** one figure per screen; ← → step, A changes the build-up (reveal / fade / off), F full screen, Esc closes; hover shows values. None of this goes into the exports.
- Options can also be set in the address, e.g. `&o.shade_Robot=1`, colours without `#`: `&o.line=257de0`.

## 4. Update the data / 데이터 갱신

Run from `group_1` after new commits, runs or file changes, then reload:

| Script | Environment | Writes |
|---|---|---|
| `python presentations/data_graphics/extract_history.py` | any Python 3 | `jobs/`, `git_commits.csv`, `git_activity.csv` |
| `python presentations/data_graphics/extract_records.py` | `mas26_t1` (replays jobs on the **fake** robot) | `tests.csv`, `requests.csv`, `items.csv`, `replay.csv`, `code_tree.csv`, `deps.csv`, `folder_state.csv` |
| `data/log/scripts/log_metrics.py`, `gh_snapshot.py` | as in `data/log/project_log.md` | `data/log/data/` |
| `python data/log/scripts/add_toolpaths.py --write` (without `--write`: prints only), after new runs | needs `openpyxl`; workbook closed in Excel | columns `travel_m`, `presses_m`, `toolpath_m` of the workbook's `fabric_runs` sheet, from `data/log/runs/` |
| `python data/log/scripts/workbook_to_csv.py --write` (without `--write`: check only) | any Python 3, workbook closed in Excel | `data/log/fabrics/fabric_runs.csv`, `fabrics.csv` from `data/for_pasathorn.xlsx` |

`events.json` (milestones and phases) is edited by hand. Both extract scripts only read the project; they never commit or change other files.

## 5. Check it / 확인

- `index.html?autoload&selftest`: changes every control of every final figure, checks redraw, SVG, PNG, copy tables, Reset, present mode and export-all (results at the bottom of the page).
- `index.html?autoload&exporttest`: Stage 4 check of every final figure's export: SVG stands alone (size, white background, Arial only), PNG exactly 2× / 4× and not blank, a changed option reaches the export, copy buttons answer, copy tables are clean, export-all makes 27 files.
- `index.html?autoload&debug&tabled`: checks that every image (final and tabled) exports.
- `index.html?autoload&fig=B1`: one figure alone at 1600 × 900.
