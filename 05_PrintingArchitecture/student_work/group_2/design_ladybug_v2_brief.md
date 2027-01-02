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
- **Housekeeping (user, 2027-01-02): declutter at the start and at the end of every session.**
  - Scripts: rewrite dense or duplicated code in the code style below; the result must be identical to the old script.
  - Files: remove only own superseded studies and generated files. Files from teammates, and anything not clearly superseded, are listed for the user and not deleted.
  - Record what was cleared in the conversation file.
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
- **Layout must stay movable (user, 2026-12-25):** programs can be moved about in the finished file, and the simulations then show which ceiling and wall system suits the layout. New components read zones and partitions from the plan file; no fixed plan coordinates in scripts. Steps are in the room spec guide, section 3b.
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

### 7b. Revised stages from Stage 8 on (2026-12-30, approved by the user)

Replaces rows 8–12 above. Galapagos is dropped as the main tool: the depth is already solved directly from the target.

**User decisions (2026-12-30)**
1. Absorption by need, not evenly. Every design option has to fit the needs.
2. Everything is printed, with an infill designed for structure and optics. Neighbouring trays share side walls. No bought sheets.
3. Drops, cells and blades all go on as design options, each pushed to its fullest extent.
4. Trays are printed standing on an edge, as long as no tray needs supports (the print scripts have no support functions).
5. Lowest point stays 2200 mm everywhere.
6. All three options are developed digitally, **with infill and connections for all segments of all three** (user, 2027-01-02). Which one is built is decided only when the user gives the go-ahead for printing.
7. Plaster walls stay, because they are the backing of the PETG trays. Every similar wall is lined with PETG as well.
8. Steepest overhang without supports: 30° from vertical (confirmed).
9. Drops and cells may be stretched along the build direction.
10. Trays may be higher than 200 mm where the base is wide enough to stay stable. 1.3 mm holes by stopping the extruder: possible according to the user; not measured.
11. A second perforated wall is added as a switch.
12. Trays may be up to 360 mm high, as long as the base is large enough. Base sizes: short side at least a third of the height, tipping only beyond 10°, measured with a brim.
   **Brim (user):** one layer, paths offset outwards from the base outline, at least 10 mm wide: 4 loops of 3 mm = 12 mm. Trimmed off afterwards.
13. **Fully digital until the user says otherwise (2027-01-01):** no test prints; sound, strength and holes stay calculated values.
14. Stage plan changed: connection concept before the infill. Trays are joined with M4 bolts in printed slots: joints line up when trays meet, bolts go in from outside and stay accessible; the user designs how they are concealed (an end cap is enough).
15. **Two M4 bolts per joint** (user; confirmed by the stability check). Trays hang from the slab on M4 threaded rods.
16. Light: **soft glow** (user), from an extra light in the existing fixture troughs; no individual desk lamps (2027-01-02). The infill scatters light and hides bolts and rods.

| Stage | Work | Check |
|---|---|---|
| 8a Needs (**done 2026-12-30**, section 9) | One target per room and zone instead of one `target_level`: open office about 133 m² from the landscape at 500 Hz, meeting room 0.34–0.50 s, booths no target. Furniture, people and floor as a switch | All targets equal gives today's even level; each option meets each room's target; also with rooms moved and on plan A |
| 8b Tray principle (**done 2026-12-30 off the canvas**, section 9) | Print orientation, shared walls and infill path, tried on 3 trays: flat, wall-to-ceiling curve, deepest relief | One continuous path per layer; fits the bed; weight and hours against today's tray |
| 8c Options to the extreme (**done 2026-12-31**, section 9) | Drops, cells and blades: same totals per room, relief concentrated where it works and calm elsewhere, down to `lowest_mm` | Needs met; lowest point respected; trays, weight and hours per option |
| 8d-1 Connection concept (**done 2027-01-01**, section 9) | How trays join each other, the slab and the plaster: M4, accessible from the room | Every tray held by 3 bolts or more; screwdriver reaches them; loads by hand |
| 8d-2 Infill (**done 2027-01-01** for the principle, section 9) | Ribs laid out around the bolt channels. Rib pattern and density per tray, from three demands: acoustic (cavity stays open to the holes, ribs separate cavity depths), structure (own weight, hanging points, handling), optics (scatter and redirect light) | Hand calculation for one tray; optical model against a flat clear sheet; no loss of absorption |
| 8e Full check (**done 2027-01-01**, section 9) | Per option: annual daylight, glare, pyroomacoustics, rendered light effects | Same tables as 7g, against the bare room |
| 9 Scale and printability | Smallest radius, overhang, bead width; optional model scale | At scale 1 nothing changes; every change is listed |
| 10 Corner section | Clean seams, shared walls, joints and hangers in detail, assembly order | Trays tile without gaps; every tray can be put in after its neighbours |
| 11 Slicing and print JSON | Face, infill and back as one path; holes; one test tray, then the section | Path rules; UR5 simulation; dry run; test tray before the rest |
| 12 Drawings, videos, report | 16:9, Arctic with edges; assembly, before and after, design process | The user reviews it |

**Why 8b comes before the shapes are pushed.** `landscape_panels` lays each tray with its back on the bed. The face is then a roof printed over a hollow. Printed standing on an edge, each layer is a section through face, ribs and back, as in the bridge walls, and a hole is one skipped piece of a layer. The bed then limits a tray to about 420 mm along × 200 mm up, with up to 297 mm for its depth, so the panel cutting changes. The plate on the bed closes one end and the next tray closes the other: the shared wall.

**Not met by any option:** DIN at 1000 and 2000 Hz (1.3 mm holes), glare and direct sun (no measures at the windows). "Fits the needs" therefore means 500 Hz, light and clear height, unless 8d shows a gain.

**Weight:** infill adds plastic, so the savings from 8a and the shared walls are not final until 8d.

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

**Stage 7c, speech tuning (2026-12-25): closed, tested, no gain with 1.3 mm holes.** Tested off the canvas only. `ceiling_landscape` v1 stays on the canvas and no tuning is used. The script is kept as `src/design_ladybug_v2_scripts/WIP_ceiling_landscape_v2.py`.

What was tried (user decision: options a and c together):
- **Floor (a):** no speech band may absorb less than the untuned ceiling. "Untuned" is one of the choices.
- **Speech weights (c):** 500 / 1000 / 2000 Hz weighted 0.230 / 0.233 / 0.309 (IEC 60268-16, octave factors).
- **Real cavities:** every mix is scored with the cavities its cells really have (base + fold). The first version used each tuning's nominal α, which the folds (up to 100 mm) do not reach: 2000 Hz tuning 0.26 nominal → 0.15 real; 500 Hz tuning 0.49 → 0.32 (untuned 0.315).
- Booths have no DIN target: same floor and weights on the absorption itself, instead of equal shares.

Result: the optimiser leaves 100 % of the ceiling untuned in all four spaces.

| Open office, Sabine estimate | 500 Hz | 1000 Hz | 2000 Hz |
|---|---|---|---|
| First tuning (weakest band) | 1.86 s | 2.14 s | 2.26 s |
| Floor + speech weights (= untuned) | 1.14 s | 1.99 s | 2.83 s |

| Test (known answer) | Expected | Result |
|---|---|---|
| `tuning_on` off against v1 | identical | report identical; per-cell α, area and cavity difference 0.0 |
| Floor, absorption summed again from the cells | no band below untuned | held in every case |
| Poor untuned settings (15 % open) | the optimiser moves | weighted coverage 21.5 → 30.9 % |
| Independent brute-force search (live, poor and mixed cases) | same absorption | difference 0.0 |
| Resonance of each tuning | inside its octave | 444 / 821 / 1650 Hz |
| One talker pair, flat ceiling | strongest reflection at the midpoint | 53 mm off, on a 75 mm grid |
| Orientation 0° against 90° | identical | identical |

Why tuning can't close the gap:
- With any cavity and open area per cell, all three bands together could rise by at most about 6 %.
- Letting 500 Hz drop by up to 50 % gave no better mix. Flatter folds (0 and 30 mm) also stayed untuned.
- Opening size decides: weighted coverage of the DIN target is 36 % with 1.3 mm holes, 52 % with 0.8 mm and 67 % with 0.5 mm.
- **Open:** more absorbing area (baffles, the 7f walls), a test print of 0.8 mm holes, or a lower target than DIN.

**Stage 7d, daylight with the ceiling and walls as clear PETG (2026-12-25): passed.** New group `v2 S7d · DAYLIGHT WITH PETG CEILING + WALLS`, new copies only; nothing in S2 or S3 was changed.
- `daylight_elements`: `send_elements` ON sends the ceiling and wall meshes (triangulated) as PETG and leaves out the two flat design partitions they replace. OFF gives the empty-room baseline. It must be ON for a PETG run.
- PETG per sheet (sliders, literature values): T 0.85, R 0.09, 50 % of the transmitted light scattered. A closed ceiling tray is 2 sheets, modelled as one surface with T 0.728, R 0.156, 75 % scattered. Perforation and light fittings are not modelled.
- The model has its own name (`office_v2_petg`), so the baseline results in `~/simulation/office_v2` are not overwritten. `daylight_readings PETG` has its own cache.
- **10 light bounces (`-ab 10`)**, see below. The annual and design-day results were run outside Rhino with the same recipe and settings; on the canvas only the daylight factor was run.

| Test (known answer) | Expected | Result |
|---|---|---|
| Bare room off the canvas, 2 bounces, desk mean DF | 3.620 % (Stage 3 files) | 3.621 % |
| Bare room ASE, desks | 50.3 % | 50.3 % |
| One PETG sheet under a uniform sky | T 0.850 | 0.850 |
| Two sheets against the one-surface equivalent | 0.728 | 0.725 (two real sheets), 0.728 (equivalent) |
| Fully clear ceiling (T 1), front desks, sensor subset | 5.365 % (bare room) | 5.342 % |
| Canvas model against the test model | 8 meshes, 86,292 triangles, same materials | identical |
| Canvas daylight factor against the test run | 4.12 % | 4.12 % |
| `send_elements` OFF | 123 flat shades, no PETG; cached result STALE | model built with the 2 partitions back and no PETG; STALE shown |

**The Stage 3 baseline used too few light bounces.** With 2 bounces the back of the room is too dark. The bare room settles at about 6, the room with PETG at about 10. Both cases below use 10:

| Reading | Bare, 2 bounces (Stage 3) | Bare, 10 | PETG, 10 |
|---|---|---|---|
| Desks mean daylight factor | 3.62 % | 4.35 % | 4.12 % |
| Desks sDA 300/50 | 73.9 % | 99.4 % | 94.3 % |
| Desks ASE 1000 lx / 250 h (target ≤ 10 %) | 50.3 % | 50.3 % | 50.5 % |
| Desks UDI useful / too dark / too bright | 76 / 13 / 10.5 % | 78.5 / 8.6 / 12.8 % | 78.5 / 9.3 / 12.1 % |
| Kitchen mean daylight factor | 0.11 % | 0.50 % | 0.37 % |
| Model corner mean daylight factor | 0.09 % | 0.37 % | 0.33 % |
| Meeting room mean daylight factor | 0.015 % | 0.10 % | 0.07 % |

What it says:
- The desks have enough daylight with or without the PETG. The Stage 3 conclusion that daylight never reaches the back of the desk zones was mostly an effect of the 2 bounces. The meeting room, kitchen and model corner stay dark.
- The PETG costs little at the desks and about a quarter in the kitchen and meeting room. The ceiling does this: light passes through it to the soffit and back.
- **Direct sun is unchanged** (ASE about 50 %). This ceiling and these walls do not block it. It stays the main daylight task (7e, 7f, facade).
- To redo at 10 bounces: Stage 3 annual results, the 7b daylight share and full-load hours, glare (7e).

**Why the ceiling reads as disjointed (measured on the open office, 2026-12-25).** The mesh is continuous in each space. Shares overlap:
- 46 %: fixture craters (78 fixtures in all spaces, one trough each) interrupt the folds.
- 24 %: folds are gone on steep slopes (narrower than `min_fold_mm`), and partly faded on another 20 %.
- 24 %: flat plates, because folds follow height changes and level areas have none.
- 13 %: duct runs override the landscape. Creases form where craters overlap or meet a run.
- Heights on both sides of the partitions are nearly the same.

Options with the existing sliders (tested off the canvas; **the third was applied on 2026-12-25**):

| Setting | Flat | Full folds | A 500 / 1000 / 2000 Hz |
|---|---|---|---|
| Now | 24 % | 38 % | 69 / 32 / 15 m² |
| `bg_pitch_mm` 600 | 2 % | 39 % | 77 / 35 / 13 m² |
| `bg_pitch_mm` 600, `contour_mm` 200, `dimple_radius_mm` 1200 | 5 % | 71 % | 74 / 32 / 12 m² |

Fine ceiling texture (ribs, bead relief) is in no stage yet; proposed for 7f, together with the walls.

**Ceiling shape, clean-up and lighting (2026-12-25, user decisions).**

Ceiling: `bg_pitch_mm` 600, `contour_mm` 200, `dimple_radius_mm` 1200 (the third option above). Image `data/v2_stage7d_landscape_continuous.png` (taken before the lights moved).

Clean-up, canvas 242 → 213 objects:
- **One daylight chain.** The old S3 chain (2 bounces) was removed. In group `v2 S3 / S7d`, `send_elements` OFF is the bare room (`office_v2_bare`) and ON is PETG (`office_v2_petg`). `daylight_readings` keeps the results of each case separately. The Stage 3 notes on the old toggles and readings no longer apply.
- `ceiling_landscape` rewritten with numpy: 7.8 → 1.7 s on the canvas, 414 → 322 lines. Compared with the old script at the old sliders, the new sliders, and rotated 90° with a peak: same report, same mesh vertices; largest cell difference 0.0001 mm.
- Removed: Validate, Visualize, the sky check sensor with its inputs, and `panel_absorber` (the ceiling and wall scripts contain the same model; its sliders stay).
- Script files: `daylight_readings.py` replaces the v2 file; `WIP_patch_tuning.py` deleted (both in git); `REMOVED_panel_absorber.py` archived.

Lighting: `annual_results_folder` now points to the bare room at 10 bounces (`~/simulation/office_v2_bare/annual_daylight_enhanced/results`). Still 46 lights at 4000 lm; 11 moved, and the ceiling troughs with them. All zones meet their targets. `desks_front` is right at its evenness limit (U0 0.60 against 0.60).

| Zone | Daylight meets Em, 2 → 10 bounces | Full-load hours / year, 2 → 10 bounces |
|---|---|---|
| desks_front | 55.9 → 73.2 % | 1148 → 697 |
| desks_left | 47.3 → 65.6 % | 1369 → 895 |
| kitchen | 2.2 → 53.5 % | 2542 → 1208 |
| model | 0.2 → 3.5 % | 2596 → 2510 |
| meeting, booths | 0 → 0 % | about 2600, unchanged |

**Services, lighting search, glare and walls (2026-12-25).**

**Services computed from the plan.** New group `v2 S7 · SERVICES LAYOUT`, component `services_layout`. Sprinklers, air outlets, detectors, ducts and glare views follow the zones and partitions; `services_auto` OFF uses the positions in the plan file.
- Per enclosed space: an even grid whose points settle until each serves an equal share of floor; every space gets at least one of each. Views: per desk zone, facing the nearest window wall, 500 mm clear of tall partitions.
- Ducts: one trunk at the middle of the outlets, clear of the window band, with a branch to each outlet. The riser side (wall farthest from the windows) is an assumption.
- Sliders: sprinklers 3200, outlets 8000, detectors 10000, gap 1000 mm (less in the booths, 707 mm). **Placeholders, not code values.**
- Plan C: 28 sprinklers, 8 outlets, 6 detectors, 4 views.

**Lighting search rewritten.** The zones of a space are now solved together. Before, the first zone was packed with lights to pass on its own (up to 50 lights at 1828 lx when rooms were moved). Now **37 lights instead of 46** at 4000 lm, desks about 550 lx, all targets met; 0.4 s instead of 3 s. The over-lit desks_left noted for Stage 8 is solved.

| Test (known answer) | Expected | Result |
|---|---|---|
| `services_auto` OFF, old light search | lights and ceiling as before | identical |
| 9 × 6 m room, 3000 mm spacing | 3 × 2 grid | exact |
| L-shape, 45 m² | 5 equal areas | 5 × 400 floor points |
| Orientation 0° against 90° (services, walls) | same plan positions, turned | identical |
| Plan C, plan C with rooms moved, plan A | valid ceilings, all light targets met | 37 / 34 / 33 lights, all met |
| Flat wall (no bulge, folds or ribs), desk screen | 4.2 m² per face | 4.2 |

**Stage 7e, glare (annual, 10 bounces): done, target missed.** Share of occupied hours with DGP > 0.35 (target < 5 %):

| Seat | Bare room | PETG ceiling and walls |
|---|---|---|
| desks_front_1 (3150, 3000) | 14.8 % | 12.8 % |
| desks_front_2 (9450, 3000) | 8.2 % | 7.8 % |
| desks_left_1 (2800, 8100) | 20.5 % | 19.2 % |
| desks_left_2 (2800, 12300) | 16.2 % | 16.9 % |

- Repeat runs with three times the rays differ by up to about 1 point, so the PETG effect is small at best.
- The old front view stood inside the desk screen; its earlier values (5.7–6.3 %) are not valid. 800 mm to either side it was 7.9–8.7 % in the bare room.
- The PETG case used the pleated walls, before 7f.
- **Glare and direct sun (ASE 50 %) have to be solved at the windows.**

**Stage 7d with the final ceiling shape** (46 lights, before the services moved): desks daylight factor 4.13 %, sDA 93.4 %, ASE 50.5 %.

**Stage 7f, wall landscape: built.** New group `v2 S7f · WALL LANDSCAPE`, component `wall_landscape`; `pleated_wall` is disabled, not deleted. Image `data/v2_stage7f_wall_landscape.png`.
- Faces bulge where they look at desks, folds are deepest at seated eye height and near windows, fine ribs grow toward the windows. The ridges line up with the ceiling's background folds (three per fold).
- Absorption of both walls at 500 / 1000 / 2000 Hz: 9.2 / 6.5 / 2.2 m², against 7.2 / 6.1 / 2.6 m² for the pleated walls; +11 % weighted for speech. The open office needs about 145 m², so the two walls cannot close the gap.
- Not in the daylight results yet. Rib refraction is not modelled, so privacy and light softening are not proven.
- Fine ceiling ribs are not possible on the 75 mm ceiling mesh; they belong in slicing (Stage 11).

**Plan drawing, wall heights, walls to the ceiling (2026-12-25, user decisions).**
- **No overhangs or fins.** Glare and direct sun can only be reduced by the ceiling and walls.
- New group `v2 PLAN · START HERE`, left of `v2 S2 · ROOM SPEC`:
  - `plan_drawing`: labelled plan beside the model (rooms and areas, wall names and heights, windows, lights, services, ducts, glare views). Image `data/v2_plan_drawing.png`.
  - `plan_editor`: wall height sliders. It writes `data/room_spec_live.json`, which every component now reads. Edit the plan files, never the live file.
- **All walls reach the ceiling except the divider between the two booths** (1800 mm, assumed). A wall under the soffit no longer closes its room, so the two booths are one acoustic space.
- `wall_landscape`: top edges follow the ceiling surface (typically within 20 mm). With `line_full_walls` ON, the meeting and booth plaster walls are lined with the folded PETG on both sides; the glass wall stays glass. Doors are not in the plan file and not modelled. Image `data/v2_stage7f_walls_full_height.png`.
- Wall absorption at 500 Hz, all six shaped walls: 42.9 m² (two low walls before: 9.2 m²). In the open office the walls alone take the Sabine estimate at 500 Hz from 4.50 to 2.64 s. The 125 Hz estimates are too pessimistic: the lining is assumed to cancel the plaster behind it.
- Tested off the canvas on plan C, plan C with rooms moved, and plan A: valid geometry, all light targets met (37 / 34 / 32 lights); and with lower walls.
- **Daylight, glare and the lighting's daylight input were computed with the low walls: all are out of date until 7g.**

**Merged landscape: ceiling and walls as one surface (2026-12-25, user decision; built before 7g because it changes the surfaces 7g measures).**
- User confirmed: booth divider 1800 mm, desk screen 1800 mm (free-standing, rounded top); every other wall meets the ceiling.
- `ceiling_landscape` and `wall_landscape` now only describe shapes (`field` outputs). `landscape_merge` makes one surface from them: a rounded transition of `blend_radius_mm` (500, tighter beside fixtures), corners and wall ends joined automatically, round openings stitched in. `volume_on` also gives the closed solid.
- `landscape_panels` (`cut_panels` ON) cuts it into closed trays that fit the bed (420 × 297 × 200 mm). `panel_index` shows one tray, also lying on the bed.
- `daylight_elements` now takes the merged surface; every face is a tray of 2 sheets.
- Services and lights keep `wall_clear_mm` (500) from walls that reach the ceiling. Before, an air outlet sat on the model wall. Fixture rims now follow the trough they are in; before, some sprinklers hung as small spikes.
- Fine wall ribs were dropped: too small for the 60 mm voxels, they belong in slicing (Stage 11).

| Test | Plan C | C with rooms moved | Plan A |
|---|---|---|---|
| Surface | 352 m², valid | 338 m², valid | 346 m², valid |
| Solid | closed | closed | closed |
| Lights, all targets met | 37 | 34 | 32 |
| Panels, all fit the bed (measured before the last fixture-rim fix) | 4528 | 4378 | 4468 |

- After that fix plan C has 4522 panels. Eleven trays sampled from the first version were all closed solids.
- Voxels of 50 and 60 mm agree within 1 % on area and absorption. Neighbouring faces in the transition meet at a median angle of 7°, no sharper than in the folds.
- Open office: landscape A 92 m² at 500 Hz, Sabine estimate 0.95 s at 500, 1.66 s at 1000, 3.12 s at 2000 Hz. The 125 Hz values are too pessimistic (the plaster behind the lining is taken as gone).
- **Fabrication: about 4500 trays at full size for plan C.** Stage 9 (scale) and Stage 10 (joints) have to deal with that. About 40 slivers under 0.02 m² remain; one sprinkler rim still hangs about 60 mm when the rooms are moved.
- Images: `data/v2_stage7f_merged_landscape.png`, `data/v2_stage7f_merged_landscape_wide.png`, `data/v2_stage7f_panels.png`.

**Second clean-up (2026-12-25, user request).** Canvas 280 → 253 objects.
- Removed: `pleated_wall` with its sliders, the old mesh previews, and the ceiling's tray and margin sliders. `ceiling_landscape` only describes the surface now (324 → 182 lines, 1.7 → 0.2 s); the merged surface is identical, vertex by vertex.
- Script files deleted: `pleated_wall.py` and every `REMOVED_*` file. All are in git history (`REMOVED_panel_absorber.py` as `panel_absorber.py`). `WIP_ceiling_landscape_v2.py` stays, because its final 7c version is not in git.
- New previews: the single tray in place and on the bed (`panel_index`), and the closed solid (`volume_on`).
- Panel colours only tell neighbours apart. They carry no meaning.

**Stage 7g, full check (2026-12-25).** Today's walls: all to the ceiling, desk screen and booth divider 1800 mm.

Acoustics (pyroomacoustics 0.10.1, `mas26_t1`). The landscape's absorption is spread evenly over the ceiling and the lined walls, and the room volume is reduced. The free-standing walls are not in the simulated geometry. Range: scattering 0.1 to 0.5.

| Space | T30 at 500 / 1000 / 2000 Hz, bare | With the landscape | STI bare → landscape |
|---|---|---|---|
| Open office | 3.4 / 3.4 / 3.3 s | 0.9–1.5 / 1.6–1.8 / 2.1–2.4 s | 0.36 → 0.45 |
| Meeting room | 3.3 / 3.4 / 3.1 s | 1.1–1.2 / 1.6–1.7 / 2.2–2.3 s | 0.39 → 0.46–0.48 |
| Booths (joined) | 1.2 / 1.6 / 1.5 s | 0.5 / 0.8–0.9 / 1.2–1.3 s | 0.56 → 0.59–0.63 |

- A clear improvement, most of all at 500 Hz. The DIN targets are still missed: the open office has 92 m² at 500 Hz of the 145 m² needed, and only 16 m² at 2000 Hz.
- Compare options with these numbers; do not use them as proof of compliance.

Daylight and glare, annual, 10 bounces, run outside Rhino with today's walls in both cases; the landscape is clear PETG:

| Reading | Target | Bare room | With the landscape |
|---|---|---|---|
| Desks sDA 300/50 | ≥ 55 %, preferably 75 % | 98.6 % | 93.8 % |
| Desks mean daylight factor | — | 4.32 % | 4.14 % |
| Desks ASE 1000 lx / 250 h | ≤ 10 % | 50.3 % | 50.3 % |
| Desks UDI useful / too dark / too bright | — | 78.7 / 8.6 / 12.7 % | 78.7 / 9.3 / 12.1 % |
| Kitchen, mean DA 300 lx | — | 26.8 % | 11.4 % |
| Model corner, mean DA 300 lx | — | 10.2 % | 12.0 % |
| Glare, DGP > 0.35, desks_front_1 / _2 | < 5 % of hours | 13.8 / 7.6 % | 12.5 / 7.3 % |
| Glare, DGP > 0.35, desks_left_1 / _2 | < 5 % of hours | 20.4 / 16.8 % | 18.5 / 16.5 % |

**7g result: done.** What each part of the design moves:
- **Sound: clearly**, but short of the DIN targets.
- **Desk daylight: almost nothing lost.** The kitchen loses more than half of its hours above 300 lx.
- **Direct sun: not at all. Glare: at most 2 points** (repeat runs differ by about 1). Without overhangs, fins or blinds both targets stay missed; they are not useful goals for the Stage 8 optimiser.
- Panels: slivers down from 43 to 1; 4522 trays, none in loose parts.

**Stage 8, first look: do the folds matter? (2026-12-25, off the canvas, nothing changed).** Open office, landscape absorption in m²; speech = 500 / 1000 / 2000 Hz weighted by the STI factors.

| Variant | 500 | 1000 | 2000 | Speech | Panels |
|---|---|---|---|---|---|
| Now (folds 100 deep, 600 pitch) | 92.0 | 45.7 | 15.7 | 47.5 | 4522 |
| No folds | 74.1 | 61.4 | 17.4 | 47.6 | 4362 |
| Folds 50 / 150 deep | 93.6 / 90.1 | 48.4 / 44.9 | 14.7 / 16.2 | 48.4 / 46.9 | 4410 / 4695 |
| Pitch 300 / 900 | 94.1 / 91.1 | 45.5 / 45.1 | 16.0 / 15.6 | 48.2 / 47.0 | 4540 / 4528 |
| Sharp creases / turned 90° | 93.2 / 91.9 | 44.1 / 45.5 | 15.5 / 15.7 | 47.3 / 47.4 | 4506 / 4496 |
| Egg-crate / weave | 93.5 / 93.6 | 49.4 / 45.5 | 15.2 / 16.1 | 48.8 / 48.1 | 4457 / 4514 |
| Dunes / facets | 92.2 / 93.7 | 45.5 / 45.0 | 15.9 / 15.3 | 47.6 / 47.6 | 4608 / 4595 |
| Base cavity 15 / 80 mm | 71.3 / 83.5 | 64.9 / 38.7 | 17.3 / 17.0 | 47.8 / 43.4 | — |
| Holes 1.0 / 0.8 / 0.5 mm | 117 / 143 / 201 | 62 / 78 / 122 | 22 / 28 / 47 | 62 / 77 / 115 | — |

- **The fold pattern changes total absorption by about 3 % at most.** It moves absorption between 500 and 1000 Hz through the cavity depth. Hole size is what counts.
- Desk daylight factor for now / flat / egg-crate / deep / weave: 4.37–4.39 %. Milky or white material: 4.45 / 4.60 %.
- **Not covered by these models:** refraction and glitter in the folds, and how much a pattern scatters sound. In 7g, scattering 0.1 → 0.5 took the open office from 1.5 to 0.9 s at 500 Hz, so scattering may be the real effect of the folds.
- Section to build (user decision: a full-size section, with the full model for drawings and animations). Proposed: model corner wall and ceiling, x 11.7–13.5 m, y 6.2–7.4 m, from 1.7 m up: 73 trays, 5.6 m², with both wall faces, both transitions and an air outlet. To the floor: 123 trays, 10.3 m². To be confirmed.

**Stage 8, textures grown out of the ceiling (2026-12-28, off the canvas, nothing changed).**

User decisions: explore zones (B), scattering (C) and light effects (D); baffles only as an extreme texture that is part of the surface, no attachments. All material stays clear. No test print of 0.8 mm holes for now. Drawings and videos: 16:9, extremely clear; animations show assembly, simulation results before and after, and the design process.

Section to build: replaced the same day by the corner of the wall, see below.

Scattering: Kirchhoff estimate, the share of sound leaving the mirror direction, patches of 1.5 m. Checked against the textbook case of a 30 mm sine surface: 0.07 / 0.25 / 0.67 against 0.07 / 0.26 / 0.68 at 500 / 1000 / 2000 Hz. For deep blades it is only indicative.

| Texture (picture `data/v2_stage8_textures.png`) | A 500 / 1000 / 2000 Hz | Speech | Scattering | Trays | Desks DF |
|---|---|---|---|---|---|
| Today's folds | 92 / 46 / 16 | 47.5 | 0.37 / 0.70 / 0.91 | 4522 | 4.37 % |
| No folds in the ceiling | 89 / 53 / 16 | 48.9 | 0.26 / 0.51 / 0.75 | 4373 | — |
| Drops, 400 mm | 105 / 63 / 18 | 57.6 | 0.46 / 0.67 / 0.84 | 6231 | — |
| Cells, 300 mm | 112 / 66 / 19 | 61.0 | 0.61 / 0.79 / 0.91 | 6664 | — |
| Blades, 120–400 mm, deepest over desks | 113 / 67 / 19 | 61.7 | 0.53 / 0.75 / 0.90 | 5890 | — |
| Blades, 400 mm | 125 / 73 / 21 | 67.4 | 0.59 / 0.78 / 0.91 | 6829 | 4.33 % |
| Blades, 400 mm, two cavity depths (18 / 40) | 92 / 95 / 24 | 65.6 | 0.59 / 0.78 / 0.91 | 6829 | — |
| Blades, up to 1000 mm at the windows | 161 / 95 / 26 | 86.9 | 0.75 / 0.89 / 0.96 | 9227 | 4.18 % |

- Blades: a rounded ridge every 400 mm, about 220 mm wide at the root, slightly wavy, hollow with a 40 mm cavity on each side; they fade out at fixtures. Lowest point 2200 mm (window version), 2300 mm (others).
- The window version is the first to pass the 145 m² that DIN asks of the open office at 500 Hz. 1000 and 2000 Hz still miss it.
- In the "no folds" row only the ceiling is flat; the walls keep their folds (the earlier table had flat walls too).
- Direct sun, window version: desks ASE 49.5 % (bare room and today's folds 50.3 %). No real effect: the sun comes in under the blades.
- Glare, DGP > 0.35, window version: 11.7 / 6.0 / 17.3 / 14.7 % of hours (front_1, front_2, left_1, left_2), against 12.5 / 7.3 / 18.5 / 16.5 % with today's folds and 13.8 / 7.6 / 20.4 / 16.8 % in the bare room. Lower at every seat, but by 1–2 points; repeat runs differ by about 1. The target (< 5 %) is still missed everywhere.

**Texture selector, corner section, Arctic view (2026-12-28, user request).**
- **Section to build (user decision): the free end of the model corner wall**, where it wraps round and grows into the ceiling. It replaces the earlier 73-tray piece. It follows the wall when the plan changes (`section_wall` and the `section_*` sliders in `v2 S7f · MERGED LANDSCAPE`). From 1.9 m up: folds 55, drops 88, cells 90, blades desks 83, blades 88, blades windows 88 trays; all closed solids. Pictures `data/v2_section_corner.png` and `data/v2_section_corner_trays.png`.
- **Textures on the canvas:** value list `texture` in `v2 S7a`, with `texture_depth_x`, `texture_pitch_x` and `texture_cavity_mm`. All six give the study's numbers. Set to `folds` until the user decides.
- **Arctic view:** group `v2 ARCTIC VIEW`, component `arctic_preview`. Grasshopper previews are not drawn in Arctic, so it puts real objects on Rhino layers under `v2 PREVIEW`, one layer per item type, with a `show_*` switch each, and makes the display mode "Arctic + Edges". `send_to_rhino` OFF removes the objects.
- **Where the textures differ** (`data/v2_stage8_differences.png`, `data/v2_stage8_textures.png`). Speech absorption per m² of floor (`folds` 0.18 / 0.23 / 0.17):

| Texture | Within 1.5 m of the windows | Desks behind that | Middle of the room |
|---|---|---|---|
| Drops | 0.18 | 0.29 | 0.28 |
| Cells | 0.18 | 0.31 | 0.31 |
| Blades, deepest over desks | 0.19 | 0.34 | 0.26 |
| Blades everywhere | 0.19 | 0.34 | 0.36 |
| Blades, longest at the windows | 0.66 | 0.35 | 0.36 |

- The three blade versions are the same over the desks. They differ in the middle of the room and at the windows. Sound maps show this more clearly than the form; daylight does not show it.
- Open: the panel seams in the wall-to-ceiling curve are stepped (they follow the voxels). They need clean cuts before the section is built (Stage 10).

**Same absorption everywhere: drops, cells and blades (2026-12-28, user request).** New group `v2 S8 · TEXTURES`. Picture `data/v2_stage8_even_level.png`.
- `even_level` ON: `ceiling_landscape` solves the texture depth place by place until the ceiling absorbs `target_level` (0.35 m² of speech absorption per m² of floor), between 0 and `max_depth_mm`, never below `lowest_mm`. `landscape_merge` measures the result by zone.
- `even_level` OFF: depth by hand with `window_depth_x`, `desk_depth_x` and `other_depth_x`.
- `window_pitch_x` (0.75) tightens the pattern beside the glass, so drops and cells distort there.
- The list is now folds, drops, cells, blades. The former "deepest over desks" and "longest at the windows" are set with the by-hand factors.

| Speech level per m² of floor, ceiling only | Windows | Desks | Rest | Meeting | Booths | Open office, speech / 500 Hz | Trays | Desks DF |
|---|---|---|---|---|---|---|---|---|
| Folds | 0.18 | 0.19 | 0.17 | 0.17 | 0.15 | 47.5 / 92 m² | 4522 | 4.37 % |
| Drops | 0.34 | 0.36 | 0.35 | 0.33 | 0.23 | 80.6 / 150 m² | 12177 | 4.27 % |
| Cells | 0.35 | 0.36 | 0.34 | 0.33 | 0.27 | 79.6 / 149 m² | 10766 | 4.27 % |
| Blades | 0.35 | 0.36 | 0.34 | 0.34 | 0.26 | 80.4 / 150 m² | 8861 | 4.28 % |

- All three pass the 145 m² DIN asks of the open office at 500 Hz. 1000 and 2000 Hz still miss it.
- The booth ceilings stay lower (fixtures fill a 2 × 4 m ceiling), but their lined walls make them the most absorbing space: 1.06 with walls.
- With rooms moved and on plan A every zone except the booths stays between 0.33 and 0.37; all surfaces valid.
- Which parameters matter: `target_level` and depth do nearly everything. A smaller pitch or root width gives about 4 % more. `texture_cavity_mm` moves absorption between bands: 25 / 40 / 60 mm gives 99 / 149 / 168 m² at 500 Hz with the same speech level. `window_pitch_x` changes the look more than the sound.
- Not checked: annual daylight and glare, and pyroomacoustics, with these textures. The 37 lights and the sprinklers now sit between deep relief; blocked light and spray are not modelled.

**Review (2026-12-28):** the same level everywhere is a design tool, not a need. Weights, print hours, costs and alternatives are in `conversations/conversation_02.md` section 9.

Fixes made on the way: a sealed one-voxel air bubble inside a wall is now filled; rim points of an opening could coincide and made the surface invalid (also with folds, when rooms were moved or on plan A); panel cutting is about three times faster (cells 56 → 11 s on the canvas), with identical panels.

**Stage 8a, absorption by need (2026-12-30): done, one open point.** New group `v2 S8a · NEEDS`, component `space_needs`; `ceiling_landscape` and `landscape_merge` got one input, `needs`.
- `by_need` ON: for every space the DIN target at 500 Hz, minus what the room and the shaped walls bring, is what its ceiling has to absorb. The texture depth is solved until the total fits. `window_depth_x`, `desk_depth_x`, `other_depth_x` share it out (now 1 / 1 / 0.4). No target = plain ceiling.
- `need_margin` 1.05 covers the error of the estimate. `people_on` (OFF) adds seated people: 15 + 6 people lower the open office need by 8 m². Another floor is set in the plan file.
- The landscape has to bring 133 m² to the open office. The 128 m² in the review was slightly low: the lined walls also cover plaster that absorbed a little.
- `by_need` OFF gives the earlier surface, identical vertex by vertex.

| Plan C, 500 Hz | Open office (needs 133 m²) | Meeting (at most 0.50 s) | Area | Trays (even level) | Section trays |
|---|---|---|---|---|---|
| Drops | 140.6 m² | 0.47 s | 510 m² | 10849 (12177) | 116 |
| Cells | 140.2 m² | 0.43 s | 509 m² | 9769 (10766) | 91 |
| Blades | 141.7 m² | 0.43 s | 517 m² | 8495 (8861) | 113 |
| Cells, plaster walls not lined | 139.0 m² (needs 131.8) | 0.41 s | 467 m² | 9591 | 98 |
| Folds | 92.0 m², not met | 0.70 s, not met | 352 m² | 4522 | 55 |

- Rooms moved (meeting and booths 500 mm to the right, meeting 500 mm deeper): all three meet both needs. Plan A: all meet the open office need; **drops miss the meeting room by 0.01 s (0.51 s)**, because they are already at full depth. A tighter pitch gives about 0.4 m² more. To be solved in 8c.
- **The saving is small with the walls lined:** cells 4 % less surface and 9 % fewer trays than the even level. Without the plaster lining (`line_full_walls` OFF) it is 12 % less surface. The 19–24 % of the review also counted plain booth and meeting walls. Weights are not recalculated: the tray design changes in 8b.
- Tray counts still assume trays lying on their backs.

**Plaster walls and lining (2026-12-30, user decision).**
- Why they exist: the draft plan needed walls that close off the meeting room and the booths (type `full`, `plasterboard` in the material list: double 13 mm board, 50 mm frame with mineral wool). They split the acoustic spaces and are the core the trays back onto. The PETG faces are perforated, so they do not replace the plaster as a sound barrier.
- `plaster_core_mm` 100 (new): the model gave these walls a 60 mm core, too thin for that build-up.
- `line_room_walls` ON (new, `wall_landscape`): the room's own walls without windows are lined on their room side (plan C: back and right). Not lined: the glass wall of the meeting room and the solid strips of the window walls.
- Both off / 60 mm: walls identical to before.

| 500 Hz | Plan C open office (needs 134.9) / meeting (max 0.50 s) | Plan A open office (needs 139.7) / meeting | Area C | Trays C | Section trays |
|---|---|---|---|---|---|
| Drops | 140.9 m² / 0.44 s | 145.4 m² / 0.44 s | 533 m² | 9333 | 99 |
| Cells | 139.2 m² / 0.44 s | 143.3 m² / 0.45 s | 525 m² | 8171 | 74 |
| Blades | 140.3 m² / 0.44 s | 143.4 m² / 0.44 s | 529 m² | 7739 | 98 |

- All needs are met on both plans; the 8a miss of the drops on plan A is solved. The walls take over part of the ceiling's work, so the area grows by only 2–4 % and the trays get fewer. The price: the ceilings get calmer, the meeting room's nearly plain. With the rooms moved all needs are met too.

**Stage 8b, first check: can the trays stand on an edge without supports? (2026-12-30, off the canvas).** Per tray, the best build direction within 30° of its face plane; share of trays whose whole face (99 %) leans at most 30° from the build direction:

| | All trays | Ceiling | Corner section | Face area over 30° |
|---|---|---|---|---|
| Blades | 97 % | 96 % | 93 % | 0.1 % |
| Cells | 85 % | 79 % | 85 % | 1.0 % |
| Drops | 83 % | 77 % | 87 % | 1.2 % |

- At 45°: 97–100 % of the trays. Blades suit standing best: their ridges run along the build direction.
- **The trays have to be re-cut:** only 22–27 % also stay under 200 mm height in that direction. `landscape_panels` still cuts for trays on their backs.
- Limits of the check: faces of about 60 mm, so finer creases are not seen. Side walls, ribs and stability on the bed are not checked yet.

**Stage 8b, tray principle (2026-12-30): works; nothing on the canvas yet.** Scripts: the cut is now in `landscape_panels`; paths in `WIP_tray_paths.py`; picture `data/v2_stage8b_tray_sections.png`.
- **Principle:** a tray stands on one end, at most 200 mm high. Every layer is one open path: face, one side wall, back with U ribs (as in `facade infill (v3)`). The next tray closes the open side and the open end. The back follows the face at the cavity depth, as the acoustic model assumes; the old flat backs did not. Layers follow the slope of the tray, so the ends are not parallel: this needs the non-planar chain of the bridge.
- **Cut of the whole room** (blocks of about 355 mm, two trays each). Every tray fits. It replaces the lying trays; the earlier overhang check allowed any build direction and tall trays, so its numbers were too good.

| Option | Trays | Face leaning over 30° | Side walls that can be shared |
|---|---|---|---|
| Blades | 9858 | 1.3 % | 94 % |
| Cells / stretched 2 × / 3 × | 10886 / 10640 / 10220 | 3.9 / 2.8 / 2.1 % | 76 / 82 / 88 % |
| Drops / stretched 2 × / 3 × | 11803 / 11622 / 11392 | 5.5 / 3.8 / 3.2 % | 72 / 79 / 85 % |

- **Relief may be steep across the build direction, but at most 30° along it.** Blades do this by nature. Cells and drops need stretching along it (`texture_stretch_x`, tested off the canvas, all needs still met). The rest that leans has to be solved locally before printing.
- **Test trays** (six of nine; three were not sliced completely and are left out). Ribs every 110 mm, 40 mm cavity, 3 solid layers at the closed end:

| Tray | Path per layer | Leaning over 30° | Weight | Same tray lying, no infill | Hours at 20–10 mm/s |
|---|---|---|---|---|---|
| Flat (blades / cells, drops) | 731 / 967 mm | 0 % | 0.55 / 0.72 kg | 0.50 / 0.57 kg | 1.5–3.1 / 2.0–4.0 |
| Wall-to-ceiling curve (cells / drops) | 725 / 1001 mm | 2.7 / 0 % | 0.60 / 0.78 kg | 0.64 / 0.83 kg | 1.7–3.4 / 2.2–4.4 |
| Deepest relief (blades) | 1742 mm | 1.5 % | 1.30 kg | 1.02 kg | 3.7–7.3 |

- **No weight is saved overall:** sharing walls and the closer back save plastic, the ribs use it again (a quarter of the path in the flat tray). About 11–13 kg per m² of face, so roughly 6–7 t for the room and 50–65 kg for the corner section. Fewer or lighter ribs are the lever: Stage 8d.
- Turns up to 107° at rib corners (limit 104°; one tray 162° at a crease): to be rounded in slicing.
- Not checked: stability on the bed, robot reach, bonding of the open side, finer geometry than 60 mm faces.

**Stage 8c, first part: what can be done to each line of cells? (2026-12-31)** On the canvas: `texture_stretch_x` (3) in `v2 S8`; needs met, surface identical to the test. The rest was tested off the canvas (cells, plan C, by need).

| Operation on a line | Surface needed | Open office 500 / 1000 / 2000 Hz | Verdict |
|---|---|---|---|
| None (stretched 3 ×) | 526 m² | 140 / 83 / 23 m² | reference |
| Every other line shifted, lower, skewed or waved | 523–524 m² | 139 / 82 / 23 m² | look only; shifted and lower lines lean more |
| Holes 1 % instead of 2 % | 446 m² | 139 / 35 / 10 m² | less plastic, but speech bands get much worse |
| Lines with different holes or cavities | — | no pair beats today's in all three bands | moves absorption, adds none |
| **Second perforated wall in the cavity**, plain ceiling | 441 m² | 150 / 108 / 67 m² | better in every band |
| **Second perforated wall, relief kept** | 526 m² | 193 / 136 / 84 m² | meets about 135 m² at 500 and, for the first time, at 1000 Hz; 2000 Hz still misses |

- Second wall: face with 3 % holes, 15 mm air, inner wall with 1 % holes, 25 mm air, all holes 1.3 mm. Panel model per m² at 500 / 1000 / 2000 Hz: 0.50 / 0.34 / 0.20 against 0.37 / 0.19 / 0.05. Fully open inner wall = today's values (check). Blades and drops give the same picture.
- Reverberation, relief kept: open office 0.48 / 0.66 / 1.00 s (now 0.64 / 1.0 / 2.6 s). Meeting room 0.32 / 0.44 / 0.68 s; 0.32 s is just under the DIN range (0.34–0.50 s), so it needs less there.
- It is one more pass of the same line (face, inner wall, back), about 4 kg per m² of face more (about a third), before savings on ribs.
- Not measured. Needs true 1.3 mm holes, also in the hidden wall, and closed cavities. Test piece before it is relied on.
- Stability: standing trays are 1.5 times as high as their base is deep (median); 5 % exceed 3 times. At 300 mm height about a third would exceed 3.

**Stage 8c, second wall, standing trays on the canvas, options at full extent (2026-12-31): done.** In `v2 S7f · MERGED LANDSCAPE`.
- `second_wall` (ON): inner perforated wall everywhere in the open office, only in the ceiling of the meeting room (it would get too dry), none in the booths. The relief stays as solved for one wall. OFF = surface and report identical to before.
- `landscape_panels` rewritten: standing trays (8b) replace the lying ones. New: `max_lean_deg` 30, `slender_x` 3 (height at most 3 x the shorter side of the base), `stack_trays` ON (two trays become one where the base allows), `rib_mm` 110. `bed_z_mm` is now the greatest tray height, **360 mm: an assumption, robot reach not checked**. `panel_x_mm`, `panel_y_mm` 360. `back_gap_mm` removed. The report gives weight, hours, leaning and shared walls. About 25 s per solve; `cut_panels` OFF while designing.

| Plan C, second wall ON | Open office 500 / 1000 / 2000 Hz | Meeting 500 Hz | Trays | Face leaning over 30° | Side walls shared | Weight |
|---|---|---|---|---|---|---|
| Drops | 191 / 143 / 79 m² | 0.39 s | 9032 | 3.3 % | 75 % | 8.6 t |
| Cells | 188 / 140 / 77 m² | 0.40 s | 8260 | 2.3 % | 81 % | 8.4 t |
| Blades | 187 / 140 / 77 m² | 0.40 s | 7870 | 1.8 % | 89 % | 8.3 t |

- Needs: 135 m² in the open office (met at 500 and 1000 Hz, not at 2000), 0.34–0.50 s in the meeting room. Also met with rooms moved (8341 trays) and on plan A (8371), cells. Every tray fits and is within the stability rule.
- **The relief is at its full extent:** 1175–1200 mm below the slab, the 2200 mm limit. Setting the middle of the room to 0 changes nothing. 30 % more depth overall was tried and rejected: 10–11 t, and the meeting room falls to 0.29 s (cells, blades). Picture `data/v2_stage8c_relief_plans.png`.
- The second wall is about 1.5 t of the 8.4 t (cells).
- Corner section (cells): 78 trays, 4.5 m², 73 kg, 204–409 h of extrusion; 22 trays still lean somewhere.
- Open: the leaning spots (about 2–3 % of the face, 1592 trays with cells), mostly to be solved with the finer surface of Stage 10.

**Base sizes and brim (2027-01-01, user decision): on the canvas.** The stability rule of 8c (`slender_x`) uses the outline of the whole tray. Measured on the end that stands on the bed, it is too generous: of the cell trays over 200 mm, about 70 % are higher than 3 times their real base, and for about a fifth the weight is not above the base.
- Proposed rule: short side of the real base at least a third of the height (200 mm: 67, 300 mm: 100, 360 mm: 120), and the weight far enough inside it that the tray tips only beyond 10 degrees. Largest base 420 x 297. A tray that fails is cut lower.
- 3:1 and 10 degrees are assumptions, not test results.
- `landscape_panels` measures the end on the bed (face and back, from 8 directions) with its brim; new sliders `brim_mm` 12 and `tip_deg` 10. The bed is 12 mm smaller on every side. The brim is in the weight; its loops are drawn in slicing (Stage 11).

| With brim | Trays (8c) | Face leaning over 30° (8c) | Over 200 mm high | Trays that also pass a stricter check of the exact base outline |
|---|---|---|---|---|
| Drops | 9504 (9032) | 1.8 % (3.3 %) | 3065 | 95 %, of the tall ones 88 % |
| Cells | 8574 (8260) | 1.3 % (2.3 %) | 2778 | 95 %, of the tall ones 88 % |
| Blades | 8190 (7870) | 1.1 % (1.8 %) | 2536 | 96 %, of the tall ones 90 % |

- The rest misses the stricter check by 5 mm (median), less than the 60 mm faces can show; to be settled on the fine surface (Stage 10). Cells with rooms moved 8597 trays, plan A 8517. The table was calculated outside Rhino; the canvas (older numpy) gives 8568 trays for cells, 2813 of them tall, 5 of which do not pass the rule (shown in the report). Corner section: 79 trays, 74 kg.

**Stage 8d-1, connection concept (2027-01-01): worked out, nothing on the canvas.** Drawing `data/v2_stage8d_joint.png`; now in `tray_details.py`.
- **Tongue joint:** the back line of a tray runs on about 35 mm behind its neighbour (two beads). One M4 x 16 goes from the room through the neighbour's back into a nut in a printed pocket. Two ribs around the bolt make a channel that guides it and keeps the cavity closed. Slots are longer than the bolt, for play.
- Side seams: the tongue is part of the layer line. End seams: it is the last part of the print and leans under 30°, so no supports. Access holes need a pointed top (sides within 30°), or they have to bridge about 12 mm.
- "From outside" is read as from the room: behind the trays are slab and plaster.
- Rejected: separate plates at the corners. Trays meet there at more than 10° at three quarters of the corners, so nearly every plate would be different.

| | Bolts (per tray counted once) | Seams with a tongue / loose printed strip | Seam length a screwdriver reaches | Trays with fewer than 3 bolts |
|---|---|---|---|---|
| Blades | 32 120 (3.9) | 15 616 / 2593 | 86 % | 92 (1.1 %) |
| Cells | 33 851 (3.9) | 14 747 / 4257 | 91 % | 52 (0.6 %) |
| Drops | 36 147 (3.8) | 14 662 / 6513 | 88 % | 126 (1.3 %) |

- Loose strips: where neighbours are printed in different directions. Corner section (cells): 79 trays, 274 bolts, 70 strips, no tray under 3 bolts.
- Loads (own weight x 1.35, long-term limit for PETG 5 MPa, an assumption): a 3 kg tray on 2 bolts gives 20 N per bolt, 1.3 MPa in a two-bead back. One bead is too weak (5.3 MPa). The bolts themselves are hardly used.
- Hanging (proposed, not decided): M4 threaded rods from the slab into tongues, about every 500 mm, about 900, 73 N each; three beads there (2.2 MPa; two beads 4.9 MPa is the limit). Plaster walls: the same bolt into anchors or a rail.
- **Consequences for the cut (to do):** the trays need about 15 mm behind their backs (`ridge_gap_mm` is 0 now); the end tongue adds 36 mm to the print height, so 360 mm means about 320 mm of face; the side tongue takes about 35 mm of the bed. Trays go on in order, each over the tongues of the last; taking one out means removing those put on after it.

**Is one bolt per joint safe? No (2027-01-01).** Script `WIP_joint_assembly.py`. All trays as rigid bodies, bolts as ball joints with springs (they do not stop turning: the unfavourable assumption), M4 rods every 500 mm (937), plaster walls anchored every 500 mm, free walls standing on the floor. Own weight x 1.35.

| | One bolt per joint | Two where the joint is 90 mm or longer |
|---|---|---|
| Sag, 99 % of trays (cells) | over 1 m: not stable | 2.8 mm |
| Bolt force, median / 99 % | 31 / 910 N | 8 / 51 N (limit about 75 N, two-bead back) |
| Bolts (cells / blades / drops) | 23 695 / 22 727 / 26 241 | 44 538 / 42 410 / 48 315 |
| Trays that can still move by themselves | 112 / 169 / 251 | 62 / 81 / 131 |

- About 90 % of the joints are long enough for two bolts. Shorter ones get one bolt, allowed only where the tray has other joints.
- One rod fails (about 30 cases per option): 3 mm more sag at most, bolts up to 175 N for a while. One bolt fails (30 cases each): no effect with cells; with blades 1 and with drops 5 cases in which a tray with a single neighbour came loose.
- **Rule for the details:** every tray needs at least 3 bolts to at least 2 neighbours; the 62–131 trays that do not have them (mostly slivers) are merged or get a strip. 55–62 bolts over 75 N need a thicker seat or a rod beside them.
- A design check, not a structural proof: stiffnesses and the 5 MPa limit are assumptions, no creep, fire or dynamic loads. People stand below, so a structural engineer has to check it before it is built.

**Re-cut with the joint (on the canvas, 2027-01-01).** `ridge_gap_mm` 15 and `joint_gap_mm` 15 (new, `wall_landscape`): room behind the trays. `tongue_mm` 36 (new, `landscape_panels`): sizes and the 360 mm limit include the tongue. `voxel_mm` 54, blocks 324 mm, so that two trays still stack.

| | Needs | Trays (before) | Leaning | Weight |
|---|---|---|---|---|
| Drops | 191.6 m² / 0.39 s | 11478 (9504) | 2.7 % | 8.9 t |
| Cells | 187.2 m² / 0.40 s | 10499 (8568) | 1.7 % | 8.6 t |
| Blades | 187.9 m² / 0.40 s | 10091 (8190) | 1.3 % | 8.6 t |

- More trays because the tongue takes 36 of the 360 mm and about 35 mm of the bed. Tongues, bolt seats and channels are not in the weight yet (8d-2).
- Drops: one drop runs into the model wall down to about 2070 mm (9 small faces, within 260 mm of the wall centre).

**Stage 8d-2, infill (2027-01-01): on the canvas in `landscape_panels`.** Picture `data/v2_stage8d_infill.png`; now in `print_paths.py`.
- **One extra pass of the same line** is second acoustic wall, rib and bolt channel together: face, side wall, infill, back. Nearly flat trays (`flat_from` 0.9; 7414 cell trays, 60 % of the face): a wave of `wave_mm` 80 between face and back. Folded trays (3093): a wall parallel to the face, because the wave leaned too much there (4–41 % over 30°); they are stiff by their shape. `rib_mm` removed.
- Two bolt channels per tray, 17 mm wide. There the line follows the back, which gives the two beads under the bolts.
- **Sound** (panel model, per m² at 500 / 1000 / 2000 Hz): wave 0.48 / 0.42 / 0.15, parallel wall 0.50 / 0.34 / 0.20. The canvas still uses the second for all trays. Where no second wall is wanted (meeting room walls, booths) the infill gets about 10 % holes and acts like a single wall.
- **Light** (ray tracing, clear PETG, checked against the formula for flat sheets): smooth walls let about 75 % straight through, a smooth wave still 35–72 %. **Layer lines make the glow:** grooves of 0.1 mm or more mostly leave 0–20 % straight through three walls, with single peaks up to 50 % because the model's grooves are perfectly regular; straight on, the total stays about 75 %. They spread light along the build direction, the wave across it. The real groove depth is not known.
- **Strength by hand:** own weight between bolts 0.03 MPa. 50 N finger push on a flat face: 5.6 MPa with the wave, 7.6 MPa with ribs every 110 mm.
- **Lean of the wave:** 20 random nearly flat trays: 0–4.5 % over 30°, mostly at ragged tray edges (Stage 10). U-turns at the tray ends are to be rounded in slicing.
- **Weight (cells): 10.5 t (8.7 t).** The infill is about 5 % heavier than flat wall plus ribs; most of the rest are the tongues, which were not counted before (about 2 t). Corner section 105 trays, 95 kg, 266–531 h. To save: tongues only where bolts are (Stage 10).
- With this weight the bolt check scales to about 62 N (99 %, limit 75 N) and rods to about 90 N (median).
- **Open:** the rule of 3 bolts to 2 neighbours and the bolt positions are not applied to the trays yet; they come with the joints in Stage 10.

**Stage 8e, full check of the three options (2027-01-01).** Run outside Rhino, 10 light bounces, same settings as 7g, bare room run again. PETG trays as three layers (face, infill, back: T 0.63, R 0.20, 88 % scattered); surface at 81 mm voxels for light, 54 mm for sound. Results in `~/simulation/office_v2_8e_*`, scripts `WIP_check_*`. The evaluation reproduces the 7g daylight values from the old files exactly.

| Reading | Target | Bare room | Drops | Cells | Blades |
|---|---|---|---|---|---|
| Desks sDA 300/50 | ≥ 55 %, preferably 75 % | 99.0 % | 86.7 % | 87.9 % | 87.3 % |
| Desks ASE 1000 lx / 250 h | ≤ 10 % | 50.3 % | 50.1 % | 50.3 % | 50.3 % |
| Desks UDI useful / too dark / too bright | — | 78.6 / 8.6 / 12.8 % | 78.3 / 10.2 / 11.5 % | 78.4 / 10.1 / 11.6 % | 78.4 / 10.0 / 11.6 % |
| Kitchen, mean DA 300 lx | — | 27.4 % | 3.6 % | 4.2 % | 4.7 % |
| Model corner, mean DA 300 lx | — | 10.1 % | 5.4 % | 5.7 % | 6.2 % |
| Glare, DGP > 0.35, desks_front_1 / _2 | < 5 % of hours | 12.6 / 8.0 % | 12.4 / 7.7 % | 12.6 / 8.2 % | 12.2 / 8.5 % |
| Glare, DGP > 0.35, desks_left_1 / _2 | < 5 % of hours | 19.3 / 17.2 % | 18.7 / 16.0 % | 18.4 / 15.5 % | 19.6 / 16.4 % |

Room acoustics (pyroomacoustics 0.10.1, scattering 0.1 / 0.5 / 0.7, range of T30 in s). Absorption on the ceiling and on the wall it hangs on; free-standing walls added to the ceiling; volume reduced; alpha of the parallel inner wall for all trays:

| Space | Reading | Bare room | Drops | Cells | Blades |
|---|---|---|---|---|---|
| Open office | 500 / 1000 / 2000 Hz | 3.4–4.1 / 3.4–4.1 / 3.2–3.8 | 0.6–1.0 / 0.5–1.0 / 1.7–2.3 | 0.7–1.0 / 0.6–1.0 / 1.7–2.3 | 0.6–1.0 / 0.6–1.1 / 1.7–2.3 |
| | STI | 0.32–0.36 | 0.55–0.56 | 0.53–0.56 | 0.54–0.57 |
| Meeting room | 500 / 1000 / 2000 Hz | 3.0–3.3 / 3.2–3.4 / 2.8–3.1 | 0.8–0.9 / 0.9–1.0 / 2.1–2.3 | 0.9 / 1.0 / 2.1–2.3 | 0.9 / 1.0 / 2.1–2.3 |
| | STI | 0.37–0.40 | 0.52–0.54 | 0.52–0.54 | 0.52–0.54 |
| Booths | 500 Hz, STI | 1.2–1.3, 0.51–0.56 | 0.5, 0.60–0.63 | 0.5, 0.60–0.63 | 0.5, 0.59–0.63 |

- **The three options perform the same** within the accuracy of the models. The choice can rest on look, printing and assembly.
- **Open office: clearly better** than with the folds (7g: 0.9–1.5 s at 500 Hz, STI 0.45). 2000 Hz stays long.
- **Meeting room: target missed in the simulation (corrected on 2027-01-02, see below: a reading error, the target is met).** About 0.9 s at 500 Hz against the 0.40 s of the Sabine estimate and the allowed 0.34–0.50 s. Probable reason, not tested: the absorption is uneven and the glass wall, floor and plain surfaces keep reflecting; Sabine assumes an even sound field. "Needs met" in 8a–8d is therefore only the Sabine estimate for this room. The second wall is switched off on its walls.
- **Daylight:** desks still pass; the kitchen and the model corner lose most of theirs and need electric light.
- **Sun and glare:** unchanged, differences of 1–2 points are noise (see 7e).
- **Rendered look** (`data/v2_stage8e_render_*.png`): overcast sky, lamps off, evenly diffusing PETG. The landscape reads matt and grey, not glowing: nothing lights it from behind. Layer lines and sparkle are not in the model.

**Check of the meeting room, lamps, tray details (2027-01-02).** Off the canvas; scripts `check_meeting_room.py`, `check_reverberation.py`, `check_glow.py`, `tray_details.py`.
- **The meeting room meets its target.** The 0.8-0.9 s of 8e was a reading error: the octave filters overlap, and the slow decay at 250 Hz (about 3 s as read) leaked into the T30 at 500 Hz. With every band simulated on its own (scattering 0.1 / 0.5 / 0.7), T30 in s:

| | 500 Hz | 1000 Hz | 2000 Hz |
|---|---|---|---|
| Meeting room as designed: drops / cells / blades (allowed 0.34-0.50) | 0.36-0.47 / 0.35-0.48 / 0.35-0.47 | 0.51-0.61 / 0.53-0.61 / 0.51-0.62 | 1.14-1.37 / 1.18-1.37 / 1.18-1.40 |
| with a second wall on its walls | 0.29-0.34 / 0.28-0.36 / 0.27-0.33: mostly too dry | 0.41-0.48 / 0.41-0.49 / 0.42-0.50 | 0.67-0.74 / 0.69-0.74 / 0.68-0.73 |
| with carpet and six people (assumed) | 0.28-0.47 / 0.30-0.47 / 0.28-0.44 | 0.34-0.55 / 0.34-0.58 / 0.33-0.55 | 0.50-1.03 / 0.51-1.07 / 0.51-1.05 |
| Open office: drops / cells / blades | 0.33-0.91 / 0.33-0.86 / 0.32-0.90 | 0.43-1.03 / 0.49-0.90 / 0.45-0.94 | 0.72-1.41 / 0.76-1.35 / 0.71-1.35 |
| Booths | 0.23-0.27 | 0.31-0.37 | 0.97-1.03 |

  These values replace the T30 table of 8e for the three options; the bare room stays as it was. STI was not recalculated. The design of the meeting room stays as it is: 1000 and 2000 Hz are still too long, which a second wall would improve at the price of 500 Hz.
- **Lamps in the troughs** (`data/v2_glow_lamps_desks.png`): the 37 lights of `lighting_layout` sit in their troughs, 75 mm under the slab. Evening, no daylight. Planned downlights light the relief around each trough; the surface between them stays dark. With half of the light leaving sideways into the cavity, the surface around the troughs glows from behind, but the front desks get about 305 lx instead of 544 lx (new lamps, 500 lx wanted after ageing). So the glow needs extra light, not a share of the desk light.
  **Added (user, 2027-01-02):** every trough gets an extra light sideways into the cavity, on top of the downlights, for all three options. New slider `glow_lumens` (2000, 0 = off) in `v2 S7b · LIGHTING`; it is reported and not counted in the targets. Front desks with new lamps: 574-579 lx at 2000 lm, 607-614 lx at 4000 lm, which looks almost the same, so 2000 is used. 37 x 2000 = 74 klm extra. The downlights are ceiling lights above the desks; **no individual desk lamps** (user). Quick pictures (one light bounce); infill, backs and layer lines are not modelled. PETG softens at about 80 C: heat at the lamps is not checked.
- **Bolts and infill for every tray of all three options** (surface and cut of the re-cut of 2027-01-01; picture `data/v2_tray_details_sections.png`, lists in `~/simulation/office_v2_8e_joints`):

| | Trays | Infill: wave / parallel | Bolts | Joints with a tongue / loose strip | Fail 3 bolts to 2 neighbours | Corner section: trays, bolts, failing |
|---|---|---|---|---|---|---|
| Drops | 11 458 | 8058 / 3400 | 49 928 | 18 609 / 8184 | 56 | 117, 458, 0 |
| Cells | 10 485 | 7399 / 3086 | 45 700 | 18 798 / 5299 | 19 | 105, 432, 0 |
| Blades | 10 063 | 6380 / 3683 | 43 855 | 19 958 / 3272 | 20 | 107, 437, 0 |

  Two changes made this table (before: 129 / 61 / 79 failing trays): trays that cannot be bolted well enough join a neighbour where the two fit (`tray_cut.py`, on the canvas), and the screwdriver test was corrected. It called joints beside a convex corner unreachable, such as the rounded free wall ends; it now checks whether the path of the screwdriver comes near a face, so the reach in 8d-1 (86-91 %) is too low. With cells and blades nearly all that still fail are under 0.02 m2; with drops half are. Not done yet: infill and channels as print paths for all trays (Stage 11), seats, rods, assembly order (Stage 10).
- **Stage 9, first pass** (`printability.py`, 53 mm surface; the fine surface is still to be checked):

| | Face leaning over 30 / 45 degrees | Trays with more than 5 % leaning | Too shallow for face, infill and back (under 15 mm) | Trays that do not fit or tip over | Slivers under 0.005 m2 | Sharpest fold |
|---|---|---|---|---|---|---|
| Drops | 2.7 / 1.9 % | 1115 | 1.5 % of the face, 478 trays | 16 | 53 | 94 degrees |
| Cells | 1.7 / 1.1 % | 788 | 1.1 %, 323 trays | 20 | 41 | 93 degrees |
| Blades | 1.4 / 1.0 % | 468 | 1.3 %, 418 trays | 13 | 41 | 96 degrees |

  Most of the leaning face is over 45 degrees, so it needs another cut or another shape, not a looser limit. Half of it is in 137-234 trays per option. Robot reach at 360 mm: no problem (user, 2027-01-02).
- **Declutter:** the canvas scripts are reformatted; shared helpers are in `panel_absorber.py`, `surface_tools.py`, `mesh_tools.py` and `tray_cut.py`. `landscape_panels` has about 230 lines (594), `landscape_merge` about 310 (417). Removed from the canvas: `acoustic_iso` (its speech index is now in `acoustic_check`), two note panels, 12 outputs that nothing received. All other outputs were identical before the new cut.
- **Stage 9, leaning and tipping trays (on the canvas, `tray_cut.py`).** The cut now also tries build directions turned 15 degrees to either side, and halves a leaning tray where both halves fit and lean less than half as much. Trays that tip over join a neighbour.

| | Trays (before) | Leaning over 30 degrees (before) | Trays over 5 % (before) | Tip over (before) | Corner section: trays, bolts |
|---|---|---|---|---|---|
| Drops | 12 286 (11 458) | 1.0 % (2.7 %) | 339 (1115) | 11 (16) | 128, 504 |
| Cells | 11 048 (10 485) | 0.4 % (1.7 %) | 150 (788) | 12 (20) | 108, 443 |
| Blades | 10 316 (10 063) | 0.5 % (1.4 %) | 121 (468) | 9 (13) | 115, 460 |

  Calculated outside Rhino; the canvas (older numpy) gives 11 040 trays and 10.6 t for cells. The cut takes about a minute longer. A tray turned 15 degrees needs its lower end cut square, so a wedge of about 30 mm goes to its neighbour in slicing. Places under 15 mm deep lie at the slab and at thin wall ends, where there is no room behind: proposed rule for slicing, no infill there, and solid under 9 mm.
- **Stage 10, loads, seats and building order of all trays** (`assembly.py`, replaces `WIP_joint_assembly`; lists in `~/simulation/office_v2_8e_joints`). Rule: a tray gets a rod, an anchor or (free walls) a tie of its own when it has no 3 bolts to 2 neighbours, sags over 20 mm, or drops over 10 mm after one of its bolts fails; up to three where that is not enough. Three trays in drops (at the windows, in slots between deep drops) have no reachable bolt and hang on three rods only: if one of these fails they tip, so they need a fourth rod or a safety wire.

| | Rods / anchors (held on their own) | Sag 99 % | Bolts median / 99 % | Seats with 3 beads (the rest 2) | End joints with a loose strip for the order | One bolt fails: worst | One rod fails: worst |
|---|---|---|---|---|---|---|---|
| Drops | 1079 / 890 (109) | 3.5 mm | 9 / 62 N | 220 | 1699 of 10 028 | 219 N, 1.5 mm | 312 N; three trays at the windows tip |
| Cells | 963 / 884 (30) | 3.3 mm | 9 / 62 N | 190 | 1776 of 9832 | 180 N, 1.4 mm | 295 N, 1.7 mm |
| Blades | 972 / 882 (38) | 3.0 mm | 9 / 62 N | 169 | 1973 of 10 152 | 171 N, 1.2 mm | 313 N, 3.5 mm |

  Every tray can go up with its own support or two bolts to trays that hang already (checked separately). Not checked: loads while only part of it hangs, whether each tray also stands on the end the order asks for, and the face a rod passes through. First round of failures: every bolt of trays with four bolts or fewer (500 to 1100), the 40 highest and 10 random ones; after the supports were added, those that had failed and the 40 highest again. A design check with assumed stiffness; a structural engineer has to verify it.
- **Stage 11, print paths, first version** (`print_paths.py`, replaces `WIP_infill_paths2`; picture `data/v2_print_paths_layers.png`). One line per layer: face, side wall, infill, back, side tongue; end tongue above the top; three solid layers and a brim below; the extruder stops for sound holes and for bolt and screwdriver holes with pointed tops. Seams are smooth and both trays agree on them. Tested for the corner section and for 60 random trays of the whole room:

| | Corner section: trays with a valid path | Random trays of the room | Face not printed / printed twice (corner section) | Line leaning over 32 degrees: face / infill / back / tongue | Corner section: weight, time at 10 mm/s |
|---|---|---|---|---|---|
| Drops | 123 of 128 | 58 of 60 | 2.2 / 0.0 % | 2.1 / 3.3 / 2.0 / 3.0 % | 68 kg, 394 h |
| Cells | 107 of 108 | 60 of 60 | 1.5 / 0.0 % | 2.1 / 2.8 / 2.0 / 2.9 % | 67 kg, 392 h |
| Blades | 115 of 115 | 57 of 60 | 2.2 / 0.0 % | 2.5 / 3.3 / 2.3 / 3.7 % | 69 kg, 399 h |

  - **Level lower ends:** every tray starts where it is at least 85 % as wide as in its middle; what lies below goes to the neighbour there, by a rule all trays share. The missing wedges (up to 80 mm high) are gone. The rest (1.5-2.2 %, measured on the surface, over 6 mm from any printed line) are small corner patches and the trays without a valid path. An earlier figure of 8-10 % missing was too high: it did not count that leaning faces have more area per layer.
  - A tray too long for the bed gets a loose strip instead of its side tongue.
  - Weight per m2 of face is about 14 kg against 20 in the canvas estimate. The canvas weight is on the safe side.
  - Infill stands upright when channels and waves keep their place across the tray; placed along the curved line, they drifted (8 % leaning).
  - The random trays were run before the joints below were added.
  - Not in it yet: the loose strips themselves, tool tilt, flow. Sharp turns are rounded by the robot's blend radius (at most 1.5 mm).
- **Joints in the print paths (2027-01-02).** As in the drawing of 8d-1: the nut lies in a cup behind the tongue, open at the top; its lower side leans 27 degrees. Bolts are laid out on the printed tray, not on the rough cut: channels follow the sides of the tray, every bolt, rod and anchor moves into a channel, at least 20 mm from the next one, and the earlier tray makes its tongue hole and pocket at the same point. Rods, anchors and bolts over 75 N get a third bead on the seat. The first check showed that half of the bolts missed their tongue, because seams had moved since the bolts were set.

| Corner section | Into a tongue | Into a loose strip | No place found | Trays held by fewer than 3 |
|---|---|---|---|---|
| Drops | 158 | 316 | 98 | 6 |
| Cells | 149 | 308 | 56 | 1 (a sliver) |
| Blades | 158 | 288 | 83 | 3 |

  - **Two thirds of the bolts need a loose strip**, and each of these needs a second bolt in the earlier tray. Strips are needed where trays are built in different directions, stand head to head, or where the tongue does not reach. This is more work on site than the concept of 8d-1 assumed (about one joint in five).
  - Hanging calculated again with the lost bolts missing, and the same share missing in the rest of the room: no tray sags over 20 mm in any option, with more rods: drops 1476 (1079 before), cells 1051 (963), blades 1198 (972). Bolts 99 %: 75 / 72 / 79 N. Failure of one bolt: at most 31 / 9 / 4 mm more sag; of one rod: drops up to 265 mm (few trays that hang on rods only), cells 11, blades 2 mm. In drops 2 of 12 286 trays find no step in the building order. Drops is the most demanding option to hang.
  - The cups lean over 32 degrees on about 14-16 % of their line (short pieces, 20-30 mm long).
  - One sample file per option in PrintPath format in `~/simulation/office_v2_8e_joints`, readable by `src/print_class.py`. **Nothing was written to `data/out_printpoints*.json` and nothing was sent to the robot.**
- **The workflow after the tidying was tested against the original scripts** on the canvas: drops with closed solid; blades with slits and one wall; folds by hand with PETG in the model; plan A without lining. 99 outputs each, all identical except the two report lines added on purpose. Room acoustics (43 s) and daylight factor (41 s) were run from the canvas and work: desks 4.34 %. Annual daylight and glare were not run again; their scripts were only reformatted.
- **Orange components** (9): they wait for a run that is switched off. Daylight, glare and the heatmap need them; they stay.

**Before Stage 7:**
- The booths have no sensor zone yet, which lighting needs. Adding one changes the room file, so Stage 3 has to be re-run.
- The daylight model doesn't contain the ceiling yet; the Stage 7 circular check adds it.

Canvas note: the original Stage 1 and Stage 4 placeholders still preview in Rhino (a 12 × 6 m surface at 10 m and its rooms), overlapping the office. Their preview can be switched off; they were not changed.
