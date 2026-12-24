# design_ladybug_v2 brief (group_2)

This brief covers the work in `design_ladybug_v2.gh`: a Grasshopper file that analyses the conditions inside an interior space (daylight, glare, acoustics) and uses the results to design printable ceiling and wall elements. It is written to be read at the start of a new session.

- Stage 0 of the plan. Started 2026-12-23.
- Items marked **PENDING** still need the user's decision. Nothing in Stage 2 or later is built until they are settled.
- `design_ladybug.gh` is the original and is not changed. `design_weijiun.gh` (the printed bridge) is context only: Stage 11 learns from its print chain.

## 1. Goal

Analyse the environmental conditions in an interior space. Generate a ceiling and wall system computationally. Translate the geometry into printable information (a print JSON).

## 2. Confirmed decisions

**Scope**
- An interior room in a building. The original ladybug file switched between a few exposed elements; this file models interior elements.
- Ceiling elements, and wall elements that are interior screens or partitions. A wall can hold smaller elements set into it where the space needs them. Add a railing only where one applies.
- The old ideas stay: a folded PETG skin, per-facet thickness, and an optimiser.

**Site and scale**
- Zurich (Zurich-Kloten TMYx EPW), open site for now. Context massing comes from the room spec (section 5).
- Orientation is a slider.
- The analysis runs at full size. A step at the end scales the elements down for model prints, or keeps them full size. It rounds thickness and features to what can be printed (one bead = 3 mm) and lists every change.

**Analysis**
- Daylight is the main metric, and glare is a target (G7).
- Acoustics: fast formulas inside the loop (Sabine / Eyring reverberation and a panel-absorber model), with pyroomacoustics as the slower check (G8 a). There are no measured absorption values, so the results are comparative.
- Design on summer and winter (the current analysis periods). The final design is optimised over the whole year.
- Accuracy: Ladybug radiation and other fast stand-ins while designing, full Honeybee Radiance as the check (C5 c).
- PETG optical values come from the literature (no measured samples). Results through printed PETG are indicative.
- Occupied hours for yearly results: 08:00–18:00 on weekdays (G4 a).

**What each element should do**
- Ceiling: spread light evenly, make a dappled light pattern, redirect light deeper into the room (C2 b, c, d).
- Walls: control privacy and views, work with light, and work with acoustics (C3).
- **Ceiling services** (added at the brief's approval): the ceiling design must be able to say where fixtures go: lights, sprinklers, ventilation (diffusers, grilles, ducts), pipes and related items (smoke detectors, speakers, access hatches). They are given in `room_spec` → `ceiling_services` as:
  - keep-clear points, rectangles and lines;
  - repeated grids (sprinklers);
  - runs in the plenum (ducts, pipes).

  The ceiling generator leaves openings around them, limits how deep elements hang under runs, and marks modules that must be removable.

**Design levers**
- a) Folds: depth, count, direction.
- b) Openings, made by stopping extrusion (extruder off). This replaces the speed pattern.
- c) Thickness or bead count.
- e) Rib density (double-skin panels with internal ribs).
- f) Tilt of whole elements (baffles, fins).

**Mapping and optimisation**
- Direct rules first, then the optimiser, with circular checks between them (D2 c).
- Optimiser: Galapagos with one weighted score (G9 a).
- The optimiser runs on fast stand-ins. The best options are re-checked with annual daylight and the slower acoustics.
- Detail: values are assigned per print point (D3 c), interpolated from the analysis grid.
- New generators are written; the facade components are not reused (D4 c).

**Fabrication**
- UR5 with the dbt mini extruder, using the non-planar print chain from the bridge.
- Clear PETG; A3 bed (297 × 420 mm), 200 mm height.
- Each component is sliced to suit its geometry. Joints are chosen at Stage 10.

**Deliverables (all)**
- Before/after analysis maps
- Design options
- Print JSON
- A slide-ready workflow write-up
- `data/out_facets.json`

## 3. Working rules

- New copies only. Existing components are never edited; superseded ones stay, disabled.
- Every new component or copy is tested against a known answer before it is used.
- All `_run` toggles stay OFF by default. `run_radiation` stays OFF for now.
- The user saves the .gh file.
- Code style follows the scripts already in this file (`base_surface`, `placeholder_rooms`, `before_numbers`):
  - a header docstring that says what the component does and which outputs must be kept;
  - `# ===== Section =====` comments;
  - small helper functions only where needed;
  - f-strings and mm units;
  - a status line through `ghenv.Component.Message`.
- Every design value is an outside slider or panel. Wires are set to faint display.

## 4. Default values and Swiss standards (G2)

| Value | Default used | Source | Swiss status |
|---|---|---|---|
| Floor / wall / ceiling reflectance | 0.20 / 0.50 / 0.80 | Honeybee generic modifiers (installed library), the same as IES LM-83 | SN EN 12464-1 gives ranges, not fixed values. Ceiling 0.80 is mid-range; walls 0.50 and floor 0.20 are at the low end, which is conservative. |
| Exterior glazing light transmission | **0.6** (decided) | Honeybee's default is `generic_exterior_window_vis_0.64` | No Swiss standard sets this; it depends on the glass product. 0.6 was chosen as the conservative value. Radiance takes transmissivity, not transmittance: convert it when building the glass modifier and check the result in Stage 2. |
| Context reflectance | 0.20 | Honeybee `generic_context_0.20` | Generic, not a Swiss value |
| Daylight targets | EN 17037 | SN EN 17037, adopted in Switzerland | Daylight provision, glare protection and view out |
| Workplace area | 8–10 m² per screen workplace | SECO guidance to ArGV 3 Art. 24 (2022) | Swiss labour law guidance |

## 5. Room spec

The user doesn't build the room in Rhino. A new component, `room_spec` (Stage 2), reads `data/room_spec.json` and builds the rooms, windows, partitions, zones, views, ceiling services and context. Values that are moved often (orientation, for example) are sliders that override the file. How to edit it: `design_ladybug_v2_room_spec_guide.md`.

- **Office**: a Swiss design office for 15 people, about 225 m², with workplaces at 8–10 m² each (SECO).
- **Height**: underside of the slab at 3.40 m; at least 3.00 m clear under the ceiling elements, which leaves a 400 mm zone for elements and services. The office floor is at 7.40 m (2 storeys × 3.70 m).
- **Plans**:
  - **C**, a corner plan, 15.6 × 14.4 m, with windows on the front and left walls (25 % of the floor area in glass): `data/room_spec.json`;
  - **A**, a deep plan, 24.0 × 9.6 m, with windows on the front wall only (19.5 %): `data/room_spec_plan_A.json`.
- **Context**: on, with an on/off toggle. Generic blocks across 20 m streets; ground reflectance 0.2.
- **Plan C confirmed** as the starting plan (2026-12-23), with sliders on the canvas that override the file:
  - `orientation_deg`, `context_on`;
  - `sill_mm`, `head_mm`, `glass_share`;
  - `soffit_mm`, `clear_min_mm`, `wall_thickness_mm`;
  - `glazing_vt`, `refl_floor`, `refl_walls`, `refl_ceiling`;
  - a `plan` list that switches between C and A.

  Length, depth, partitions, zones, views and services stay in the file, because they depend on each other.
- **No blinds** (decided 2026-12-23). Glare is controlled by architecture, and the study has to work around it:
  - facade: reveal depth (`wall_thickness_mm`), overhangs and fins (`context.overhangs`, `context.fins`);
  - interior: the ceiling and wall elements themselves (baffles, light shelves, tilted fins) in Stages 5–6.

  A glare result without any of these is the worst case.
- **PENDING**: real ceiling services positions (the current ones are placeholders).

## 6. Readings

**Decided:** consider all the readings from the C7 list for now, and trim later to the ones that prove useful. Daylight, glare and acoustics are all targets.

- **Daylight:**
  - sDA 300/50 %, ASE 1000/250 h, UDI (too dark / useful / too bright);
  - EN 17037 minimum, medium and high levels;
  - uniformity (minimum ÷ mean) per zone;
  - depth ratio (back third ÷ front third);
  - pattern contrast (definition to be agreed at Stage 5);
  - design-day illuminance (21 June and 21 December, 12:00, sunny and overcast).
- **Glare:** DGP per view on design days; DGP exceeded in under 5 % of occupied hours.
- **View:** EN 17037 view out; see-through share of the wall elements by angle.
- **Acoustics:**
  - reverberation time per octave band against DIN 18041 for the room's volume and use;
  - total absorption area;
  - weighted absorption coefficient and absorber class of each element;
  - C50 and D50 (pyroomacoustics);
  - STI (needs its own calculation from the room response);
  - open-plan values D2,S, distraction distance and speech level at 4 m (need sources and receivers placed along a line);
  - flutter echo check.
- **Fabrication and fit:** weight per m², filament and print time per module, smallest feature, widest hole the print can bridge, clear height, keep-clear zones around the services.

**Cost of "all":** annual daylight, annual glare and pyroomacoustics are the slow readings. They run in the check stages (3, 4, and the circular checks in 7 and 8). The optimiser in Stage 8 uses fast stand-ins. Weights are set at Stage 8, after the readings show which ones respond to the design.

## 7. Stages

| Stage | Work | Check |
|---|---|---|
| 0 | This brief; setup; style | **Done 2026-12-23**: approved, with the ceiling services added |
| 1 | Baseline audit (weather against the EXPECTED READINGS panel) | **Passed 2026-12-23**, see section 9 |
| 2 | `room_spec` → rooms, windows, partitions, zones, context; reflectances; orientation slider | **Passed 2026-12-23**, see section 9 |
| 3 | Daylight and glare baseline for the empty room | **Passed 2026-12-23**, see section 9 |
| 4 | Acoustics baseline; pyroomacoustics install test | **Passed 2026-12-23**, see section 9 |
| 5 | Ceiling generator (full size): 5a absorber model, 5b pleated ceiling | **5a and 5b passed 2026-12-23**, see section 9 |
| 5 (original row) | Ceiling generator (full size) | Valid geometry; one slider moved by hand gives the expected change; the flat setting gives back the baseline |
| 6 | Wall generator | As Stage 5 |
| 7 | Rule mapping + circular check | Each rule moves its reading in the expected direction |
| 8 | Galapagos + circular check | Stand-ins and annual results rank options the same way |
| 9 | Scale and printability | At scale 1 nothing changes; every change is listed |
| 10 | Modules and joints (joints chosen here) | Modules tile; each fits the bed; joints can be printed |
| 11 | Slicing and print JSON (learning from the bridge chain) | Path rules; UR5 simulation; dry run |
| 12 | Report and documentation | The user reviews it |

## 8. Known risks

- **PETG is combustible and drips.** Interior linings need a fire class (VKF/AEAI, EN 13501-1). This is listed as a project limit.
- **Optimising over the year depends on the stand-ins.** If the stand-ins rank options differently from the annual runs, the stand-ins are changed.
- **Openings made by stopping extrusion** leave artefacts where the extruder stops and restarts. The top edge of each opening has to bridge; its maximum span will come from a test print.
- **Scaling to 1:x** can make features too small to print; the scaling step reports them.
- **A railing under load** probably needs posts; printed PETG alone is unlikely to carry it.
- **Sprinklers and smoke detectors** need free space around them. A closed printed ceiling below them blocks the water spray and the smoke. Either the heads sit below the elements, or the elements leave openings around each head (`keep_clear`). The sprinkler designer decides which; the spacing in the draft is a placeholder.
- **Lights**: PETG softens at about 80 °C, so keep a distance from luminaires.

## 9. Stage results

**Stage 1, baseline audit (2026-12-23).** The only canvas change was `run_radiation` set to OFF, as instructed. The weather stage was read without solving anything new. Annual radiation and sun angles were checked against Ladybug's own library and against an independent calculation.

| Reading | Expected (panel) | Result | Pass |
|---|---|---|---|
| Summer period hours | 2208 | 2208 (6/1–8/31) | yes |
| Winter period hours | 2160 | 2160 (12/1–2/28) | yes |
| Sky dome patch sum, summer | ~908 | 908.3 | yes |
| Sky dome patch sum, winter | ~357 | 356.8 | yes |
| Annual global horizontal radiation | 1289 kWh/m² | 1303 kWh/m² (Ladybug and independent EPW parse agree) | yes (+1.1 %) |
| Sun altitude at solar noon, 21 Jun | ~66° | 66.0° (65.3° at 12:00 standard time) | yes |
| Sun altitude at solar noon, 21 Dec | ~19° | 19.1° (18.9° at 12:00) | yes |

- The +1.1 % on annual radiation probably means the panel figure came from a different weather file version. It is well inside the 10 % band.
- The Stage 3 radiation readings were not checked, because `run_radiation` stays OFF. The ceiling and walls are interior, so that stage is only a fast stand-in now.

**Stage 2, room and Honeybee model (2026-12-23).** New groups on the canvas, below the original stages; nothing old was changed:
- `v2 S2 · ROOM SPEC`: the `plan` list, 11 sliders and the `context_on` toggle feed the `room_spec` script, which reads the JSON. `room_report` shows its summary.
- `v2 S2 · HB OFFICE MODEL`: opaque modifiers from the reflectance values, glass modifiers (window 0.6, interior 0.88), a modifier set (exterior and interior subsets), the room, apertures, four shade groups (partitions, glass partitions, facade reveals and exterior shading, context), HB Model `office_v2`, Validate and Visualize.

How Honeybee is used:
- The office is **one Honeybee room**. Partitions are shades with wall or interior-glass modifiers, and sensor zones come from `zones`, not from rooms. This is enough for daylight and glare.
- Stage 4 handles acoustics per enclosed space on its own.
- Honeybee lists the partitions as outdoor shades. Radiance doesn't distinguish, but an energy model would need them as interior faces.

| Test (known answer) | Expected | Result |
|---|---|---|
| Room closed, volume | 763.776 m³ | closed, 763.776 m³ |
| Glass area | 15.6 × 0.85 × 2.2 + 14.4 × 0.85 × 2.2 = 56.100 m² | 56.100 m² (20 windows) |
| Windows on a wall face and facing out | 20 / 20 | 20 / 20; Add Subface left 0 unmatched |
| Window share of wall | 55.0 % (front and left) | 55.0 % |
| Orientation 0 / 90 | front glass faces -Y / +X | (0,-1,0) / (1,0,0) |
| `sill_mm` 1000 | 56.1 × 2000 / 2200 = 51.000 m² | 51.000 m² |
| Overhang 800 mm, 200 above head (temporary spec) | z 10600, y -1200 to -400, 12.48 m² | the same |
| Fins at bay edges, left wall | 11, x -700 to -400, z 8200 to 10400 | the same |
| Context off | 0 boxes; reveals stay | 0; 80 reveals |
| Context boxes touching the room | none | none |
| Glass transmissivity for 0.6 / 0.88 (hand formula) | 0.654047 / 0.958415 | 0.654047 / 0.958415 |
| Face modifiers | walls 0.5, floor 0.2, ceiling 0.8, glass 0.6 | the same (read from the room's faces) |
| Live slider `refl_walls` 0.6 → modifier | 0.6 | 0.6, model still valid; set back to 0.5 |
| HB Validate | valid | "Congratulations! Your Model is valid!" |
| Plan A | 230.4 m², 44.9 m² glass (19.5 %) | the same, all checks passed |

**Stage 3, daylight and glare baseline of the empty room (2026-12-23).** New group `v2 S3 · DAYLIGHT + GLARE BASELINE`:
- `sensor_prep` builds the sensor grids:
  - one grid per zone (500 mm, sensors at the zone height, pointing up): 691 sensors;
  - one sensor per glare view;
  - a sky check sensor at 60 m. Its preview is hidden.
- `occupancy` builds the schedules from the EPW:
  - weekdays 08–18: 2600 h;
  - EN 17037 daylight hours: the 4380 brightest hours.
- `HB Fixed Interval Schedule` ×2, HB Sensor Grid, HB Assign Grids and Views.
- Four CIE skies (21 Jun / 21 Dec, 12:00, sunny with sun and overcast) → Point-In-Time at low quality.
- Daylight Factor, Wea from EPW, and Annual Daylight (Honeybee runs the "enhanced" recipe when `enhanced_` is empty).
- ASE (LM-83 schedule), EN 17037 at 100 / 300 / 500 / 750 lx (one component per threshold), imageless annual glare, glare levels at DGP 0.35 / 0.40 (one component per threshold).
- `daylight_readings` writes the report. A `heat_metric` list, LB Legend Parameters and LB Spatial Heatmap show any reading on one mesh with one fixed range.

How to run: all `run_*` toggles are OFF. Switch **one** on, wait for it to finish, then switch it off.
- `daylight_readings` keeps the last result of every run, with its time. It marks the result STALE when the room or grid report has changed since.
- Two recipes running at once in `~/simulation/office_v2` made Daylight Factor fail. Leaving a toggle on also re-ran Point-In-Time once without being asked.

| Run | Time |
|---|---|
| Point-In-Time, 4 skies, low quality | about 110 s; run-to-run noise about ±2 % |
| Daylight Factor | about 70 s |
| Annual Daylight (enhanced) | about 60 s |
| Imageless annual glare | about 35 s |

Checks (known answers):

| Test | Expected | Result |
|---|---|---|
| Occupied hours, weekdays 08–18 (EPW starts on a Sunday) | 260 × 10 = 2600 | 2600; daylight hours 4380 |
| Sensors per zone | 300 + 187 + 80 + 64 + 60 = 691 | 691; mesh face centres on the sensors (0.000 mm) |
| Sky check sensor, 4 skies | 78,000 / 17,000 / 23,000 / 6,300 lx (EXPECTED READINGS panel) | 77,986 / 17,127 / 23,028 / 6,285 (≤ 0.7 %) |
| Readings component against a direct recompute (desks_front, 21 Jun sunny) | mean 3155, min 146, max 33,873 | the same |
| Daylight factor = overcast indoor / outdoor | desks 653 / 17,127 = 3.81 % (Point-In-Time) | 3.62 % (Daylight Factor run); within low-quality noise |
| BRE average daylight factor estimate | about 4 % for the bare room (T 0.6, glass 56.1 m², θ ≈ 63°, R ≈ 0.42) | desks 3.6 %, which fits with reveals and partitions added |
| EN 17037 shares fall as the threshold rises, for every sensor | 100 ≥ 300 ≥ 500 ≥ 750 lx | true. A first layout was caught failing this test and fixed. |
| Glare: recipe's own GA at 0.40 against the readings | 95.54 / 85.92 / 97.58 % | the same (4.5 / 14.1 / 2.4 % of hours above 0.40) |

Baseline readings (plan C, empty room, no blinds, context on):

| Reading | Desks (all) | Internal zones (meeting / kitchen / model) | Target |
|---|---|---|---|
| Mean daylight factor | 3.6 % (54 % of area ≥ 2 %) | 0.01–0.11 % | — |
| sDA 300 lx / 50 % (weekdays 08–18) | 74 % (front 76, left 72) | 0 % | ≥ 55 %, preferably ≥ 75 % |
| ASE 1000 lx / 250 h | **50 % of area** (front 54, left 44) | 0 % | ≤ 10 % |
| UDI useful / too dark / too bright | 76 / 13 / 10.5 % | 0–13 / 87–100 / 0 % | — |
| EN 17037 | minimum level (300 lx over 70 %, 100 lx over 98 %); medium fails on 300 lx over 95 % | below minimum | — |
| Uniformity (min ÷ mean), overcast | 0.03–0.04 | 0.16–0.58 (all very dark) | ≥ 0.4 |
| Back third ÷ front third, overcast | 0.06–0.08 | — | — |
| Glare, DGP > 0.35 | front 6.0 %, **left (west) 17.3 %**, deep 3.7 % of hours | — | < 5 % |

What the baseline says for the ceiling and wall design:
1. **Too much direct sun at the desks.** ASE is 50 % against a 10 % target, and the west view fails glare by a wide margin. Without blinds, the elements near the windows (and any overhangs or fins) have to block low and west sun first.
2. **The daylight never reaches the back.** The desk zones fall to 6–8 % of their window-side level at the back; the meeting room, kitchen and model corner get almost nothing. This is the task for redirecting light (ceiling) and borrowing light (walls).
3. **The meeting room and booths are enclosed.** Daylight there can only come through glass partitions or openings in the wall elements.

**Stage 3 re-check (2026-12-23).**
- Every reading was recomputed outside Grasshopper from the raw result files, with numpy and a weekday schedule from Python's calendar: annual (sDA, DA, UDI, ASE, EN 17037), glare, daylight factor and the last point-in-time sky. All agree with the canvas report to 0.1.
- The grids appear in the model order in every result folder, and the glare views are front / left / deep.
- Every heatmap value sits on its own sensor (0.005 % difference, cell centres within 0.001 mm).
- **Note:** the HB metrics post-processing writes into the annual recipe's `results/metrics` folder, so after the EN 17037 components run, `metrics/da/*.da` holds the last EN threshold (750 lx over daylight hours). The canvas reads component outputs, not these files.
- **Heatmap colours:** purple patches were the low (blue) values tinted by the semi-transparent red Grasshopper preview of `daylight_readings`' joined mesh, which lies on the same plane. That preview is now hidden, as is `sensor_prep`'s.

**Stage 4, acoustics baseline (2026-12-23).** New group `v2 S4 · ACOUSTICS BASELINE`, plus three files:
- `data/acoustic_materials.json`: 90 materials from the pyroomacoustics 0.11.1 database, 125–4000 Hz, and air absorption at 20 °C / 50 % RH.
- `room_spec` → `acoustics`: which material each surface uses, and the targets. Baseline: linoleum floor, exposed (unpainted) concrete soffit, hard plaster walls, double glazing, plasterboard partitions, glass partitions, wood screens; people and furniture not included (empty room, like the daylight baseline).
- `src/acoustics_pra.py`: runs in the conda environment `mas26_t1` (Python 3.12, pyroomacoustics 0.11.1, installed by the user).

The components:
- `acoustic_spaces` splits the plan at the full and glass partitions with `Curve.CreateBooleanRegions` and names each space by the zones inside it, or else by the partitions around it.
- For each space it collects the floor, the soffit, every wall segment (with the windows' share on it) and the screens (both faces, as objects).
- It computes Sabine and Eyring per octave band (pyroomacoustics' formula, c = 344.02 m/s, its air absorption) and applies the DIN 18041 target from the spec. It writes `data/acoustic_job.json` on every solve.
- `acoustic_check` (toggle `run_acoustics`, OFF) runs the script as a separate process and reads `data/acoustic_results.json`. It flags STALE when the job's fingerprint has changed.

| Test | Expected | Result |
|---|---|---|
| pyroomacoustics test room, 6 × 4 × 3 m, α 0.2 | Sabine 0.535–0.508 s, Eyring 0.479–0.458 s per band (hand) | identical to 3 decimals; simulated T30 0.49–0.54 s |
| The user's step 4 test | — | wrong test (mine): `measure_rt60()` returns a microphone × source table, so `[0, 0]` is needed. Image sources alone (order 17) also cut off the tail (0.28 s); hybrid with ray tracing gives 0.52 s. |
| Space areas | 196.64 + 20 + 4 + 4 = 224.64 m² | 224.64 m² |
| Main space by hand at 500 Hz | A = 19.44 m², Sabine 5.10 s | 19.4 m², 5.10 s |
| Rotation 0° against 90° | identical | identical |
| `soffit_mm` 3000 | V = 196.64 × 3.0 = 589.92 m³ | 589.92 m³ |
| Grasshopper against pyroomacoustics Sabine / Eyring, every band and space | identical | max difference 0.0000 s |
| Simulated T30 against Eyring | close to 1 for diffuse rooms | main 1.01–1.11, meeting 1.00–1.04; booths up to 1.4 at 125 Hz (small room, below the diffuse-field range) |
| STALE flag | `soffit_mm` 3300 → acoustic and daylight results STALE; back to 3400 → current | yes |

Pitfall found: starting the `mas26_t1` Python from a Rhino script inherits Rhino's Python 3.9 paths at the process level (not visible in `os.environ`), and `import json` fails with "SRE module mismatch". The fix is to pass an explicit environment without `PYTHON*` variables.

Baseline acoustics (plan C, empty and hard):

| Space | V (m³) | T 500 / 1000 Hz, Eyring (simulated T30) | Target | Result |
|---|---|---|---|---|
| Open office (desks, kitchen, model) | 669 | 5.0 / 5.0 s (5.3 / 5.1) | B4: A/V ≥ 0.216 (145 m² at 250–2000 Hz) | **fail**: 19 m², 7.6 × too little; C50 about −8 dB, D50 12–15 % |
| Meeting room | 68 | 3.0 / 3.3 s (3.0 / 3.3) | A3: 0.42 s (±20 %) | **fail**: about 7 × too long; it needs about 26 m² of absorption, against 3.5 m² now |
| Booths ×2 | 14 each | 1.2–1.3 / 1.6–1.7 s | none set (below DIN's 30 m³) | — |

What this means for the ceiling and wall elements:
1. **Acoustics is the larger task.** The open office needs about 125 m² more absorption. The ceiling is 197 m², so almost all of it would have to absorb at about α 0.65 or more on average, minus the service openings. Furniture and people will add some, but not this much.
2. **PETG on its own reflects sound.** Absorption needs perforation or micro-perforation with a cavity behind (the 400 mm ceiling zone helps at low frequencies), or a porous layer such as felt or mineral wool behind the printed face. The panel-absorber model planned for Stages 5–6 has to decide this.
3. **The meeting room** needs about 26 m² of absorption, while its ceiling is only 20 m², so its walls have to absorb too.

Open points:
- The draft partitions are 3.00 m high, but the soffit is at 3.40 m. Acoustically they are treated as enclosing; the daylight model has a 400 mm gap above them. Should full and glass partitions run to the soffit?
- The plan A draft has only one enclosed booth: the second booth has no east partition.
- The DIN 18041 group for the open office (B4 now) and the furniture and people absorption need confirming.

**Decisions after Stage 4 (2026-12-23).**
- The baseline stays empty: no furniture, no people.
- **Absorption comes from perforation with an air cavity, and every element is clear printed PETG with no added material** (no felt, no mineral wool). Consequences:
  - Without a porous layer, the only losses are viscous friction in the holes or slits, which only works when they are **sub-millimetre**: micro-perforated or micro-slit panels (Maa). Holes of a few millimetre, which is what stopping the extruder gives with a 3 mm bead and 1.3 mm layers, make an ordinary perforated panel: one narrow resonance, modest peak absorption.
  - The cavity depth (up to the 400 mm ceiling zone) sets the frequency; a range of depths, or two layers, widens the band.
  - The panel absorber model in Stage 5 has to predict α(f) from slit or hole size, open area, panel thickness and cavity depth. Its numbers are untested until printed samples are measured, so treat them as indicative.
  - Whether the DIN targets can be reached with PETG alone is an open question for Stage 5.
- **Plan A fixed:** added the second booth's east partition (`[4000, 9600] → [4000, 7600]`, full). Plan A now has 4 spaces: open office 202.4 m², meeting 20 m², booths 2 × 4 m²; all checks pass.

**Why seven post-processing components in v2 S3 show "Input parameter _results failed to collect data!"** They are `HB Annual Daylight Metrics` ×4 (EN 17037), `HB Annual Glare Metrics` ×2 and `HB Annual Sunlight Exposure`. Their `_results` input comes from the recipe's `results` output, which is empty while the recipe's `run_*` toggle is off. This is by design: `daylight_readings` keeps the last values. The warning goes away during a run. Feeding them the results folder path instead would silence it, but they would then read files that may belong to an older model, without a STALE flag.

**Acoustic tools compared (2026-12-23, user request).**
- **pyroomacoustics** (in use): the fast inner check.
- **compas_acoustics 0.2.2** (installed in `mas26_t1`; uses pyroomacoustics' image sources and ray tracer for its `Mono` method). It adds:
  - an ISO 3382-1 / IEC 60268-16 Analyser: EDT, T20, T30, C50, C80, D50, Ts, STI, G and DRR;
  - energy maps over grids;
  - edge diffraction and binaural / ambisonic auralisation;
  - a scattering lab (BEM via NumCalc, or physical optics) for sample surfaces;
  - a Grasshopper plugin with a Python 3.12 worker.
- **I-Simpa** (GPL-3, Université Gustave Eiffel): a GUI for SPPS particle tracing and classical reverberation theory. It models wall transmission (coupled spaces), fitting zones for furniture, and surface maps. It has no documented headless command line, and it needs clean meshes.
- **None of the three models perforated or micro-perforated absorbers.** Our own panel model is needed in every case.

**Partitions to the soffit (done 2026-12-23).**
- All `full` and `glass` partitions in both plan files are now 3400 mm (5 per file).
- New component `spec_fingerprint` (in v2 S3): an md5 of the room file, wired into `daylight_readings.model_key`. Edits to the file (partitions, zones, windows) now mark cached results STALE; before, only the room report's values did. Grasshopper doesn't watch the file, so after editing it, recompute (F5).
- All four Stage 3 runs repeated, one at a time and switched off after. The changes are within noise:

| Reading | Before | After |
|---|---|---|
| Desks sDA 300/50 | 74.1 % | 73.9 % |
| Desks ASE | 50.3 % | 50.3 % |
| Desks mean daylight factor | 3.62 % | 3.62 % |
| Desks EN 17037 300 lx area | 70.4 % | 69.8 % |
| Glare, DGP > 0.35, front / left / deep | 6.0 / 17.3 / 3.7 % | 5.7 / 18.1 / 3.4 % |

The meeting room, kitchen and model corner stay below 0.15 % daylight factor.

**pyroomacoustics against measurements (Dijkman, Hoekstra & Hornikx, Forum Acusticum 2025, doi 10.61782/fa.2025.0229).**
- The study compared pyroomacoustics, I-Simpa, dg-acoustics and Image2Reverb with measured impulse responses in BRAS "Complex room 2": a small, hard room.
- pyroomacoustics **underestimated** reverberation (T20 roughly 1.2–1.55 s against 1.35–2.0 s measured), **strongly underestimated** EDT (about 1.0 s against 1.35–2.0 s), and **overestimated** D50 (about 0.5–0.75 against 0.3–0.55).
- I-Simpa was closest to the measurements in all bands.
- Their settings differ from ours: 5000 rays (ours 20,000), receiver radius 0.1 m (ours 0.5 m), no air absorption, image-source order 3. The paper gives no causes. It is one room.
- Consequence for this project: pyroomacoustics tends to be **optimistic** (shorter, clearer). Use it to compare design options; don't take its absolute numbers as proof that a target is met.
- Planned: validate our settings against the same BRAS room (geometry, materials and measurements are public: github.com/Building-acoustics-TU-Eindhoven/OSS_RoomAcoustics), or do the absolute check in I-Simpa (Stage 8). The Sabine / Eyring values stay on the canvas beside it.

**BRAS CR2 validation of our pyroomacoustics settings (2026-12-23).**
- Data: the paper's Zenodo dataset (doi 10.5281/zenodo.15396531, CC-BY-4.0), with geometry, fitted materials, positions, their pyroomacoustics impulse responses and the I-Simpa and Treble results. The measured values are not in it, so the measurement is read off the paper's Figures 2–4 (±0.05).
- The validation ran with **pyroomacoustics 0.10.1**: installing compas_acoustics at 20:47 downgraded 0.11.1 to 0.10.1, because compas_acoustics requires `pyroomacoustics<0.11`.
- Analysis with `compas_acoustics.Analyser`.

| T20 (s) | 125 | 250 | 500 | 1000 | 2000 | 4000 | mean abs. dev. vs measured |
|---|---|---|---|---|---|---|---|
| Measured (from figure) | ≈1.35 | ≈1.7 | ≈2.0 | ≈1.95 | ≈1.75 | ≈1.55 | — |
| Paper's pyroomacoustics (their csv) | 1.11 | 1.18 | 1.35 | 1.55 | 1.36 | 0.96 | 27 % |
| Their wavs, re-analysed here | 1.11 | 1.18 | 1.36 | 1.55 | 1.37 | 0.96 | (matches their csv within 0.01) |
| Their settings, re-run here (raw coefficient lists) | 1.77 | 1.42 | 1.37 | 1.86 | 1.88 | 1.90 | — |
| Their settings, band-aligned materials | 1.92 | 1.49 | 1.43 | 1.85 | 1.89 | 1.93 | — |
| **Our settings** (20,000 rays, r 0.5 m, air on) | 1.90 | 1.41 | 1.37 | 1.74 | 1.70 | 1.46 | **18 %** |
| I-Simpa (their csv) | 1.62 | 1.97 | 2.34 | 2.20 | 1.93 | 1.67 | 14 % |
| Treble (their csv) | 1.89 | 1.69 | 1.73 | 1.76 | 1.63 | 1.58 | 12 % |

- D50 with our settings: 0.33–0.41, against about 0.31–0.42 measured, within the 0.05 just-noticeable difference except at 500 Hz (+0.08). The paper's pyroomacoustics D50 was 0.51–0.66.
- EDT with our settings: 1.31–1.85 s, against about 1.37–1.95 s measured. The paper's was about 1.0 s.
- **Their published pyroomacoustics numbers do not reproduce** with their own settings in pyroomacoustics 0.10.1; the re-run lands near Treble and I-Simpa. The cause (version or workflow) is not settled.
- Their script passes raw coefficient lists given at 63–4000 Hz into bands starting at 125 Hz, so they shift by an octave. The effect here is small.
- **Our settings: about 18 % mean deviation on T20** (−32 % at 500 Hz, +41 % at 125 Hz). Use pyroomacoustics for comparing options, not for compliance.

**pyroomacoustics version matters.** Same office job: open office T30 at 500 Hz was 5.27 s with 0.11.1 and 3.88 s with 0.10.1 (Eyring 5.03 s); meeting room 2.97 against 3.24 s.
- pyroomacoustics 0.10.1's `rt60_eyring` adds the air term with the wrong sign. `acoustics_pra.py` now writes both formulas out (identical to 0.11) and passes again: Grasshopper and the script differ by 0.0000 s, and the test room matches the hand values.
- **Open:** keep 0.10.1 (needed by compas_acoustics) or run 0.11.1 in a separate environment. One version must be fixed for all comparisons.

**ISO analysis added (Stage 4b).**
- `acoustics_pra.py` writes an `iso` block per receiver: compas_acoustics Analyser EDT, T20, T30, C50, C80, D50, Ts, STI.
- New component `acoustic_iso` in v2 S4 reads it; `acoustic_check` is unchanged.
- Office baseline (pyroomacoustics 0.10.1): STI 0.35 open office (poor), 0.39 meeting room (poor), 0.55 booths (fair). The ISO T30 agrees with our own T30 within 0.05 s.

**Stage 5b decisions (2026-12-23).**
- Absorption: different cavity depths across the ceiling, each tuned to a band (1c only: no sub-mm openings, no baffles, target not relaxed).
- The ceiling and walls are **surfaces**: one continuous folded skin, dissected into printable panels. Not a collection of fixtures.
- The daylight results tell where the room needs more light, and that informs the lighting fixture positions in the ceiling.
- The BRAS validation was approved (done, above).
- **pyroomacoustics stays at 0.10.1** (compas_acoustics needs it). The Eyring bug is worked around in `acoustics_pra.py`. All acoustic comparisons from now on use 0.10.1.
- **Form: straight pleats** (ridges and valleys; count, depth and direction as sliders), cut into printable panels.
- **Designed ceilings in every enclosed space:** open office, meeting room and both booths.
- **Lighting: aim for a lighting target** (values to confirm, below). Fixture positions come from where the daylight falls short.
- **Cavities (decided 2026-12-23): printed trays mounted against the soffit, cavity ≤ about 190 mm** (200 mm print height). Each tray closes its cavity cells: side walls and ribs up to the soffit, sealed edges.
- **Lighting targets confirmed, as sliders** (EN 12464-1 values, check against the standard): desks 500 lx / U0 0.60, technical drawing 750 / 0.70, meeting 500 / 0.60, booths 500 / 0.60, model corner 500 / 0.60, kitchen 200 / 0.40.
- **Generic luminaire type** with adjustable lumen output and beam.
- **Light fixtures are placed in Stage 7 (mapping)**, from the daylight shortfall and the pleat geometry. Stage 5b only builds the pleated surfaces.

**Stage 5 is split** into 5a (absorber physics, no design decisions) and 5b (ceiling geometry, needs the user's design decisions).

**Stage 5a, panel absorber model (2026-12-23).** New group `v2 S5a · PANEL ABSORBER MODEL`:
- `panel_absorber` with `opening_type` (hole / slit), `opening_mm`, `thickness_mm`, `open_pct` and `cavity_mm`.
- It gives α per octave band at normal and random incidence (Paris integral), the first resonance and the peak.
- Holes: Maa 1998, the micro-perforated panel formula. Slits: the exact viscous slit impedance plus slit-array end corrections (Kristiansen & Vigran). Locally reacting cavity, rigid panel, air at 20 °C.

| Test (known answer) | Expected | Result |
|---|---|---|
| Maa against Crandall's exact Bessel solution, holes 0.2–3 mm, 125–4000 Hz | within about 6 % (Maa's own claim) | worst 7.1 % |
| Low-frequency limit (Poiseuille) | holes 32ηt/(σρcd²) = 0.2098; slits 12ηt/(σρcb²) = 0.0787 | 0.2111 (incl. end correction) / 0.0787 |
| First resonance against Helmholtz (kD ≪ 1), 3 cases | 511 / 591 / 508 Hz | 511 / 582 / 504 Hz (≤ 1.4 %) |
| α between 0 and 1, 648 cases | 0 to 1 | 0.000 to 0.973 |
| Canvas against the tested module (1.3 mm holes, 3 mm, 2 %, 100 mm) | identical | identical; first resonance 339 Hz |

Best mean random-incidence α at 250–2000 Hz over t 3 / 6 mm, 0.5–20 % open, cavity 50–380 mm (single cavity):

| Opening (mm) | 0.2 | 0.3 | 0.5 | 0.8 | 1.0 | 1.3 | 2.0 | 3.0 |
|---|---|---|---|---|---|---|---|---|
| Holes | 0.75 | 0.67 | 0.50 | 0.35 | 0.29 | 0.23 | 0.16 | 0.11 |
| Slits | 0.60 | 0.48 | 0.31 | 0.19 | 0.15 | 0.11 | 0.07 | 0.05 |

Open office at 500 Hz, if 177 m² of the ceiling (90 %, the rest left for services) uses the best panel of each size:

| Openings | α | Sabine T | B4 (needs 145 m²) |
|---|---|---|---|
| 1.3 mm holes | 0.23 | about 1.7 s | fail |
| 0.5 mm holes | 0.50 | about 1.0 s | fail |
| 0.2 mm holes | 0.75 | about 0.7 s | pass |

The baseline is 5.1 s.

**What this means:**
- Stopping the extruder with a 3 mm bead and 1.3 mm layers gives openings of about 1.3 mm or more, which caps clear PETG at α ≈ 0.2–0.3.
- Reaching the target needs either sub-0.5 mm openings (a printing question for test prints), much more absorbing area than the flat ceiling (hollow baffles or fins, where both faces count, and wall elements), cavities tuned to different bands, or a relaxed target.
- **These decisions belong to the user, before Stage 5b.**

**Stage 5b, pleated ceiling (2026-12-23).** New group `v2 S5b · PLEATED CEILING`, plus `v2 S7 prep · LIGHTING TARGETS` (nine sliders, used in Stage 7).

`pleated_ceiling` builds one continuous V-pleated PETG surface per space: the open office, the meeting room and both booths, with the spaces taken from the acoustic job.
- Ridges sit against the soffit (`ridge_gap_mm`); valleys hang down by the pleat's cavity depth.
- `depth_start_mm` → `depth_end_mm` grade the depth across the pleats. `pleat_depths` (list, empty for now) lets Stage 7 set every pleat.
- `max_cavity_mm` = 190 (trays against the soffit). Lowest possible point 3210 mm, above `clear_min`.
- Pleats are cut into `segment_mm` facets (the tray cells, closed by ribs up to the soffit). Facet edges at walls are stepped at segment resolution; exact cutting comes in Stage 10.
- Facets under keep-clear zones and service runs are left open. Placeholder lights are not kept clear (`ignore_types` = light), because Stage 7 places the lights.
- Every facet gets α per band from the Stage 5a model, averaged over its wedge cavity (8 strips). It uses the same panel sliders as 5a.
- Per space: a Sabine estimate, with the concrete under the trays replaced by the facets and the cavity volume taken out of the room. This is for comparing options; the acoustic model gets the ceiling in Stage 7.
- Outputs `facets`, `centroids`, `normals`, `areas_m2`, `cavity_mm`, `alpha`, `open_facets`, as trees {space; pleat × 2 + side}, plus `report`. The facets are drawn through `ceiling_preview`; the component's own preview is hidden.

| Test (known answer) | Expected | Result |
|---|---|---|
| No facets (margin 1e6) | estimate = baseline; baseline = the job's Sabine | both exactly |
| Facet area | 0.4 × √(0.2² + 0.06²) = 0.083522 m² | 0.083522 m² |
| Depth gradient | first / last pleat mean cavity 30 / 90 mm (60 / 180 ÷ 2) | 30.0 / 90.0 |
| Clamp | depth_end 300 → clamped to 190, with a warning | 17 pleats clamped, warning |
| Lowest point | 3400 − 180 = 3220 mm | 3220.0 mm |
| Orientation 0° against 90° | identical | identical |
| Meeting room open facets, counted by hand: 2 sprinklers × 4 + air outlet zone 2 × 5 | 18 | 18 |
| Fast α sampling (12 points, 15 angles) against the full 5a model | small difference | 0.009 max |
| Canvas against the bridge test | identical | identical (2,477 facets) |
| Slider by hand: depth 60→180 to 20→40 | absorption moves to higher bands | 250 Hz 29.0 → 2.2 m²; 1000 Hz 35.7 → 44.3; 2000 Hz 15.9 → 22.6 |

First estimate with the uniform panel (1.3 mm holes, 3 mm, 2 %, depth 60 → 180 mm, pitch 400):

| Space | Sabine 500 Hz | Sabine 1000 Hz |
|---|---|---|
| Open office | 5.10 → about 1.46 s | 5.06 → about 1.98 s |
| Meeting room | 3.00 → about 1.17 s | 3.33 → about 1.59 s |

Mean ceiling α at 250–2000 Hz is about 0.20 per plan m². 2000–4000 Hz stays weak. Sabine is optimistic for flat, non-diffuse rooms.

**Stage 5b v2, height field and curved pleats (2026-12-23).**

Decisions:
- **Closed trays that hang (A):** perforated face, side walls and a printed PETG back plate; hangers from the soffit. The cavity (≤ 190 mm) is inside the tray, so ceiling height and tuning are independent.
- **Lowest point 2200 mm** above the floor (800 mm below the old 3.0 m clear height).
- **Peaks and troughs are set by Stage 7** from the analysis. Transitions are smooth.
- **Pleats:** the cross-section blends from V to sine, ridge lines snake in plan, and the pitch varies sinusoidally.
- The ceiling may meet walls at any height.

`pleated_ceiling v2` is a new copy. v1 and its preview are disabled (kept). v2 shares v1's sliders and adds:
- `blend`;
- `line_amp`, `line_waves`, `line_phase` (as in the facade fold; a warning when 2π·amp·phase ≥ 1);
- `pitch_amp`, `pitch_waves`, `pitch_phase`;
- `base_drop_mm`, `lowest_mm` (2200), `across_res` (16), `along_mm` (400);
- `height_points` (list of `x,y,drop,radius`, local plan mm, cosine falloff; a manual panel, empty by default, plus Stage 7 later).

How it works:
- The surface is a mesh grouped into tray cells (segment × pleat side).
- Each face gets α at its own cavity depth.
- The height field is clamped so the whole pleat stays ≥ `lowest_mm`.
- A service run only blocks a tray whose top would be above the run's underside.
- Outputs `ceiling_mesh` (previewed through `ceiling_v2_preview`), `cells`, `centroids`, `areas_m2`, `cavity_mm`, `height_mm`, `alpha`, `open_cells`, `report`.

| Test (known answer) | Expected | Result |
|---|---|---|
| Match against v1 (flat field, blend 0, no waves, across_res 16, along 400) | identical | 2,477 cells and 331 open in both; area diff 1e-7 m², cavity 8e-5 mm, α 4e-7; report numbers identical |
| Sine cross-section length (D 150, pitch 400) | ∫ = 1.2873 × plan | 1.2869 (report rounding) |
| V cross-section | √(200² + 150²) / 200 = 1.2500 | 1.2497 |
| Ridge displacement at the sine peak, line_amp 0.25 | 100 mm | 100.000 mm |
| Pleat count with pitch ±30 % over one period (open office, W 14.4 m) | ⌈W / (p₀√(1 − A²))⌉ = 38 | 38 |
| Bump 300 mm, radius 2500 | 300 / 150 / 0 at 0 / 1250 / 2500 mm | 300 / 150 / 0 |
| Huge bump (2000 mm) | lowest point stops at 2200 | 2200, 1382 vertices clamped |
| Orientation 0° against 90°, with waves, varying pitch and a bump | identical | identical |
| Base drop 400 (> duct height 300) | duct strip no longer blocked | open cells 306 → 181 |

- Speed: about 4 s per solve at the defaults.
- Demo (blend 0.6, line_amp 0.2 × 2 waves, pitch ±25 %, troughs 400 mm over the desks and 300 mm in the meeting room): image `data/v2_stage5b_v2_demo.png`. Defaults restored afterwards.

- A second demo shows the full drop range: base drop 300, troughs 800 mm (desks) and 700 mm (meeting), one area raised −300 mm, lowest point 2224 mm. Image `data/v2_stage5b_v2_demo_drops.png`. Defaults restored.

**Stage 6, pleated walls (2026-12-23).** The user asked for the same logic as the ceiling. New group `v2 S6 · PLEATED WALLS`.

`pleated_wall` turns every partition with `design: true` into a pleated wall: today the `model` screen (5.0 × 1.8 m) and the `desk_screen` (3.0 × 1.4 m).
- Closed tray cells on both faces of a central PETG septum (`septum_mm` 3). Faces are mirrored.
- Cavity (face to back plate) ≤ `max_cavity_mm`.
- An offset field (`offset_points`: `wall,s,t,offset,radius`, `*` = all walls, cosine falloff; `base_offset_mm`) pushes the trays outward, capped by `max_thickness_mm`.
- Same pleat controls as the ceiling, on its own `wall_*` sliders. Starting values: axis 90° (vertical pleats), pitch 300, depth 40 → 100, max cavity 100, max thickness 300.
- The panel sliders (`opening_*`, `thickness_mm`, `open_pct`) are shared with the ceiling. `pleat_depths` and `offset_points` take Stage 7 lists. The meshes are drawn through `walls_preview`.
- Sabine estimate (walls only): the screens' baseline wood absorption (both faces) is replaced by the PETG faces.

| Test (known answer) | Expected | Result |
|---|---|---|
| Face + against the ceiling engine on the same 5.0 × 1.8 m rectangle | identical | 165 / 165 cells; area and α differences 0 |
| Mirror symmetry of the faces | identical | 165 / 165, area difference 0 |
| Offset bump 60 mm, r 600 | 60 at the centre, 0 at r | 60.0 / 0.0 |
| Huge bump, max thickness 300 | ≤ 150 mm from the centre plane | 150.0 mm, 2206 vertices clamped |
| No cells | estimate = baseline − wood screens (2 × 12.0 m² + 2 × 4.2 m²), by hand | identical |
| Orientation 0° against 90° (blend, waves, pitch variation, bump) | identical | identical |
| Canvas against the bridge test | identical | identical (header number formatting only) |

First result: the walls alone take the open office at 500 Hz from 5.10 to about 4.20 s. At 125–250 Hz they make it slightly longer (4.06 → 4.86 s), because the wood screens absorbed more bass than 100 mm cavities do. Deeper wall cavities or a lower open area fix that. Image `data/v2_stage6_pleated_walls.png`.

**Design direction for Stage 7: the landscape (user, 2026-12-24).**
- Ceiling and walls are read as one **landscape** of peaks, troughs and folds, placed where each part of it works best.
- **No cutouts for fixtures.** Openings arise from the surface itself, or the surface follows the fixture positions. Troughs are where lights and sprinklers sit.
- Folds and pleats are optimised as parameters for acoustics and aesthetics.
- Peaks give the most deflection.
- Pipes and ducts are hidden by the ceiling itself (no cutouts for runs).

Answers:
1. The ceiling **rises near the windows**. Where it drops over desks, the shape is chosen to **absorb, not reflect**.
2. Acoustic priority: **speech frequencies** (500–2000 Hz).
3. Daylight model: **clear PETG**.
4. Use the ceiling and walls against **glare where possible**.

Open (sent to the user): how fixture troughs are grouped, what the peaks deflect, the opening rule, the default clear PETG values, the walls' troughs and set-in elements, and how aesthetics is judged.

**Landscape answers (2026-12-24).** Terms: **trough = rises toward the soffit; peak = hangs toward the floor.**
1. Every fixture gets its own trough.
2. Peaks deflect both daylight and sound.
3. At every fixture the surface is shaped to that point, and the opening is swept to the fixture's round profile (radius set by type).
4. Clear PETG with the proposed defaults.
5. Walls respond to views/privacy and to absorption facing the desks, with more texture to reduce light.
6. Aesthetics = more and rounder folds, with the folds following the contours around the peaks and troughs.
7. Sprinkler trough limits as sliders.

**Stage 7a, ceiling landscape (2026-12-24).** New group `v2 S7a · CEILING LANDSCAPE`; `pleated_ceiling v2` and its preview are disabled (kept).

`ceiling_landscape` builds the drop H(x, y) of the hanging closed trays:
1. Peaks: `base_drop_mm` + `desk_drop_mm` over the desk zones (smooth over `desk_falloff_mm`) + `peak_points`.
2. Troughs near the windows: × smoothstep(distance to a window wall / `window_band_mm`).
3. Fixture troughs at every sprinkler, smoke detector, air outlet and light (`light_points`, filled by 7b). Each has a flat `collar_mm` at `fixture_drop_mm`, a round opening of radius r per type (light 100, sprinkler 40, detector 60, air outlet 200 mm), and a cosine blend out to `dimple_radius_mm`. Sprinklers keep at least `sprinkler_min_radius_mm` (600) and at most `sprinkler_max_depth_mm` (200) of trough depth. Only fixtures of the same space shape it.
4. Concealed runs, applied last: H ≥ run height + `run_clear_mm` along every run.

The rest:
- **Folds** follow the contour lines (phase = H / `contour_mm`, optional background folds). Profile blend V → round. Folds narrower than `min_fold_mm` fade out.
- **Tray cavity** = min(`base_cavity_mm`, space to the soffit) + fold ≤ `max_cavity_mm`; `base_cavity_mm` is the speech-tuning lever. Clamp at `lowest_mm`.
- **Mesh:** `grid_mm` plan grid. The faces near each fixture are replaced by a ring stitched to an exact circle at the rim height. Faces point down into the room. Tray cells are `tray_x_mm` × `tray_y_mm` (≤ A3).
- **Outputs:** `ceiling_mesh` (opaque light-grey Custom Preview), `fixtures`, `openings`, cell data, and `report` with a Sabine estimate per space.

| Test (known answer) | Expected | Result |
|---|---|---|
| Open office surface range (base 250 + desks 450 + fold 80) | 3400 − 780 = 2620 .. 3400 | 2620..3400 |
| Openings are true circles at the rim height (27 fixtures in the open office) | radius r, rim height exact | 706 rim vertices, error 0.0004 mm / 0.0004 mm |
| Mesh topology | 1 outer + 27 opening boundary loops; valid | 28 loops; valid |
| Runs concealed | tray-top drop ≥ 300 + 50 in the duct strip | min 350.0 |
| Huge peak point | lowest point 2200 | 2200, clamped |
| Fixtures | 25 sprinklers + 2 detectors + 5 air outlets | 32 |
| Drop at (6300, 5000) | 250 + 450 × smoothstep(1000 / 1500) = 583.33 | 583.33 |
| Orientation 0° against 90° | identical | identical |
| Tray cavity | ≤ 190 | max mean 120 |

Two bugs were caught by tests and fixed:
- Snapping vertices onto rims left the 40 mm sprinkler openings pinched shut on the 75 mm grid; now there are stitched rings.
- Folds narrower than the grid aliased; they now fade out below `min_fold_mm`.

Current settings (sliders):
- contour 100 mm, desk falloff 3000, fold depth 100, `min_fold_mm` 250, blend 0.8;
- base cavity 40, base drop 250, desk drop 450, window band 2500.

Sabine estimate, open office: 250 Hz 5.39 → about 1.47 s, 500 Hz 5.10 → about 1.19 s, 1000 Hz 5.06 → about 2.10 s, 2000 Hz 4.59 → about 2.77 s. 1–2 kHz is still the gap; 7c tunes for it.

Speed: about 7 s per solve. Image `data/v2_stage7a_landscape.png`.

**Canvas clean-up (2026-12-24, user request).** 116 objects removed:
- the original placeholder stages 0–8 (base surface, summer/winter radiation and sky domes, analysis periods, placeholder rooms and HB model, PETG modifier, note panels, mesh-resolution group);
- the superseded `pleated_ceiling` v1 and v2 with their own sliders, panels and previews.

Checked first that no remaining object read from any of them. Kept:
- `epw_url`, `DownloadEPW`, `ImportEPW` (new group `v2 S0 · WEATHER`);
- EXPECTED READINGS;
- the LAMCP bridge;
- the three sliders the landscape uses (`ridge_gap_mm`, `max_cavity_mm`, `lowest_mm`, moved into S7a).

**Every v2 script is archived** in `src/design_ladybug_v2_scripts/` (removed ones prefixed `REMOVED_`), so no code lives only in the .gh. The canvas went from about 316 to 200 objects, with no errors.

**Booth zones (2026-12-24).**
- Added `booths_1` [9600, 12400, 11600, 14400] and `booths_2` [9600, 10400, 11600, 12400] to plan C; `booths_1` [0, 7600, 2000, 9600] and `booths_2` [2000, 7600, 4000, 9600] to plan A; sensor height 800. The "booths" acoustic target still matches. No overlaps.
- 727 sensors (16 per booth).
- `daylight_readings` failed on the old cache (9 grids against the now 11). It was replaced by the copy `daylight_readings v2`, whose cache stores the grid names and refuses a cache from other grids.
- All four daylight simulations re-run (point-in-time about 250 s, daylight factor about 130 s, annual about 180 s, glare about 85 s), one at a time and switched off after. The acoustics were re-run too.
- The enclosed booths get no daylight: the annual and daylight factor results are 0. The point-in-time runs show 1–67 lx there, which is Radiance leaking light through the zero-thickness partitions at the low-quality settings; the real value is about 0. Honeybee reports grids that are dark all year as UDI 0 / 0 / 0, so "too dark" reads 0 instead of 100 % there.

**Stage 7b, lighting layout (2026-12-24).** Group `v2 S7b · LIGHTING` (the targets plus the new component).

`lighting_layout` places generic round downlights (sliders: `lumens` 2000, `beam_deg` 90, `light_mf` 0.8, `light_shr` 1.5, `min_gap_mm` 400, `border_mm` 500).
- **Photometry:** I(θ) = I0 cos^n θ with n = ln 0.5 / ln cos(beam/2). Direct I0 cos^(n+1)θ / d². Uniform interreflection N·Φ·ρ / (S(1 − ρ)), with ρ area-weighted from the reflectance sliders and S the space's surfaces from the acoustic job. Mounted at the trough rim (3340 mm).
- **Rule:** the target is met at night, on the task area (sensors ≥ `border_mm` from the walls of the space, the EN 12464-1 border band). Daylight cannot remove lights. It decides which layout is chosen among the ones with the fewest lights (the most daylight shortfall at the lights), and gives each zone's yearly full-load hours for daylight-linked dimming.
- **Search:** grids of lights, spacing ≤ shr × mounting height, offsets ±¼. Lights closer than `min_gap_mm` to a sprinkler, detector or air outlet are nudged out radially. Pass 1 is conservative (own lights only); pass 2, twice round, re-searches each zone with its neighbours counted and keeps a smaller layout only if the whole space still passes.
- **Daylight shortfall per sensor** is read from the annual results (`.npy`, numpy in Rhino) with the weekday occupancy schedule.
- `light_points` feed `ceiling_landscape.light_points` directly (the manual panel was removed), so every light becomes a trough with a round opening.

| Test (known answer) | Expected | Result |
|---|---|---|
| Flux of I0 cos^n θ over the hemisphere | = lumens | 1.000000 |
| Directly below, h = 2.54 m | I0 / h² = 148.014 lx | 148.014 |
| Flux landing on a 60 m floor disc | ≈ lumens | 0.99992 |
| Intensity at beam / 2 | 0.5 I0 | 0.500000 |
| Sensor value against a hand sum (all lights of the space + interreflection) | identical | 284.464 / 284.464 lx |
| Gap to other fixtures | ≥ 400 mm | 401 mm |
| Orientation 0° against 90° (rotated sensors) | identical | identical |
| Booth shortfall (no daylight) | 1.0 everywhere | 1.0 |
| Landscape with the lights: openings | 1 outer + 82 opening loops (open office); valid | 83; valid; light rims exact (0.0005 mm) |

Three problems were found while building and fixed:
- Rejecting whole layouts near sprinklers left the desk zones without a solution; lights are now nudged.
- Uniformity measured right up to the walls was too strict; the EN border band is now applied.
- The first, optimistic interreflection share made zones fail the final check; the search is now conservative, with a refinement pass.

Result (2000 lm, 90°): **72 lights** (the conservative first pass gave 102). All zones meet their targets on the task area:

| Zone | Lights | Night mean | Night U0 | Daylight meets Em | Full-load hours / year |
|---|---|---|---|---|---|
| desks_front | 20 | 511 lx | 0.63 | 55.9 % | about 1148 |
| desks_left | 21 | 657 lx | 0.62 | 47.3 % | about 1369 |
| meeting | 9 | 529 lx | 0.75 | 0 % | about 2599 |
| kitchen (200 lx target) | 4 | 490 lx | 0.76 | 2.2 % | about 2542 |
| model | 10 | 693 lx | 0.73 | 0.2 % | about 2596 |
| booths_1 / booths_2 | 4 / 4 | 549 / 550 lx | 0.96 | 0 % | 2600 |

- With 4000 lm fittings it would be 46 lights.
- The ceiling then has 104 fixture troughs (55 lights in the open office), and the open office's Sabine estimate at 500 Hz is about 1.12 s.
- Image `data/v2_stage7b_lights_landscape.png`.

**Before Stage 7:**
- The booths have no sensor zone yet, which lighting needs. Adding one changes the room file, so Stage 3 has to be re-run.
- The daylight model doesn't contain the ceiling yet; the Stage 7 circular check adds it.

Canvas note: the original Stage 1 and Stage 4 placeholders still preview in Rhino (a 12 × 6 m surface at 10 m and its rooms), overlapping the office. Their preview can be switched off; they were not changed.
