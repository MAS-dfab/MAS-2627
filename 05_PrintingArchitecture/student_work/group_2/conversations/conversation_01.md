# Conversation 01: design_ladybug_v2, interior ceiling and wall landscape

Dates: 2026-12-23 to 2026-12-25. Branch `print-group02`.
Canvas file: `group_2/design_ladybug_v2.gh` (the user's Save As copy of `design_ladybug.gh`; the user saves it).
Main reference: `group_2/design_ladybug_v2_brief.md`. Section 9 holds every stage result and test table. This file records how the conversation went and where it stopped.

---

## 0. Resume here

**Superseded: the work continues in `conversation_02.md`. Resume from its section 0.**

**State when the conversation closed:**
- Stages 0–7 are done. Glare and direct sun miss their targets; no overhangs or fins (user decision). Results are in brief section 9.
- Stage **7c (speech tuning)** was **closed on 2026-12-25: tested, no gain with 1.3 mm holes**. Nothing from it is on the canvas. Results are in brief section 9.
- The `lumens` slider (group `v2 S7b · LIGHTING`, left column, just below the `annual_results_folder` panel, at about canvas (62, 5145)) is set to **4000 lm**. Since 2026-12-25 that gives 37 lights (zones solved together), all targets met. The brief's 7b table still shows the 2000 lm run (72 lights).
- All `run_*` toggles and `send_elements` are OFF.
- **Daylight now uses 10 light bounces.** The Stage 3 baseline (2 bounces) is too dark at the back: desks sDA 74 % → 99 %. See brief section 9, Stage 7d.

**7c scripts (kept, not on the canvas):**
- `src/design_ladybug_v2_scripts/WIP_ceiling_landscape_v2.py` is the final 7c script (floor + speech weights, real cavities).
- Test T1 passed: with `tuning_on=False`, the result is identical to v1 (report identical; per-cell α and area difference 0.0).
- With tuning on, the optimiser leaves the whole ceiling untuned. See section 5.

**Next steps, in order:**
1. Decided: build one full-size section; the full model is for drawings (plans, axonometrics, fabrication instructions) and animations. The section is the free end of the model corner wall, where it grows into the ceiling (user decision 2026-12-28).
2. Stage 8: textures grown out of the ceiling (no attachments, all clear). Blades give +42 % speech absorption, +83 % when longest at the windows (brief section 9). All six are on the canvas behind the `texture` list. The user finds drops and cells the most distinct. Next: user picks one; the light effects of clear geometry (rendered views) are still to do.
3. Drawings and videos, 16:9, in Arctic style with edges (group `v2 ARCTIC VIEW`): plans, axonometrics, fabrication instructions; animations of assembly, results before and after, design process.
4. Stage 10: clean seams for the corner section, joints; the panel seams are a first cut.
5. Absorption gap (section 5): more absorbing area, a 0.8 mm test print, or a lower target.

---

## 1. What was asked

1. Read all the .md and .txt files in group_2. Develop the ladybug file in a new direction, designing ceiling and wall elements. Ask multiple-choice and open questions, then give a staged plan with a check after each stage. Be critical and constructive, and make no assumptions until the user confirms them.
2. Purpose: analyse environmental conditions, generate a computationally designed interior ceiling and wall system, and later turn the geometry into printable JSON. The bridge print chain (`design_weijiun.gh`) is context only.
3. Working rules (F4):
   - new copies only;
   - test each copy against a known answer;
   - run toggles OFF;
   - the user saves the .gh;
   - follow the style of the existing scripts (G5 a: header docstring, `# =====` sections, small helpers, f-strings, `ghenv.Component.Message`).

---

## 2. Decisions (all confirmed by the user)

**Brief and site**
- Indoor and full scale; scaling down and printability come at the end (Stage 9).
- The room is a Swiss design office for 15 people. Plan C (corner, 15.6 × 14.4 m) is the main plan; plan A (24 × 9.6 m) is the alternative.
- The site is Zurich, open, with a context toggle. Orientation is a slider.
- Glazing VT is 0.6, a conservative value.
- There are no blinds. Glare is handled by architecture: reveals, overhangs, fins and the interior elements.
- Readings are daylight, glare (as a target) and acoustics. All readings are kept for now and trimmed later.
- Occupancy is annual, weekdays 8–18.
- The ceiling must be able to place services: lights, sprinklers, ventilation and piping.

**Acoustics**
- Back end: pyroomacoustics 0.10.1, because compas_acoustics pins `<0.11`. The 0.10.1 Eyring bug is worked around.
- Partitions run to the soffit at 3400.
- The baseline room stays empty.
- Absorption comes only from perforation plus an air cavity. Everything is clear printed PETG with no added material.
- Cavities are closed hanging trays (option A), ≤ 190 mm deep.
- Speech frequencies take priority.

**Ceiling geometry**
- The lowest point is 2200 mm above the floor (800 mm of drop).
- The ceiling can rise and fall in different areas, with smooth transitions, and it meets the walls at any height.
- Pleat pitch can vary sinusoidally.

**Landscape direction (Stage 7)**
- The ceiling and walls read as one continuous landscape surface, not a set of fixtures.
- **Terms: TROUGH = rises toward the soffit. PEAK = hangs toward the floor.**
- There are no cutouts. Fixtures sit in troughs, and each has a round opening swept to the fixture's profile.
- Peaks deflect daylight and sound. Ducts are hidden by the surface.
- The ceiling rises near the windows. Drops over desks are shaped to absorb, not to reflect.
- For aesthetics, there are more folds and rounder folds, and they follow contour lines around the peaks and troughs.
- Sprinkler trough limits are sliders.

**Lighting**
- EN 12464-1 targets are sliders, using a generic luminaire.
- Lights are placed in Stage 7 (7b), and they feed the landscape's troughs.

**Walls**
- Walls follow the same logic as the ceiling.
- Walls respond to views and privacy, absorb toward the desks, and use more texture to reduce light (Stage 7f).

**Housekeeping**
- Components that are no longer relevant were removed from the canvas, and their scripts are archived with a `REMOVED_` prefix.
- Booth zones were added, and the simulations were re-run.

---

## 3. Proceedings by stage

Full tables are in brief section 9; this is the summary.

| Stage | Outcome |
|---|---|
| 0 | Brief written and approved; ceiling services added |
| 1 | Zurich TMYx weather audit matches the EXPECTED READINGS panel |
| 2 | `room_spec` → HB model (one room, partitions as shades); hand checks matched |
| 3 | Daylight and glare baseline: point-in-time, DF, annual, imageless glare. Sky check within 0.7 %; recompute from the raw files identical |
| 4 | Acoustics baseline: open office RT about 5 s, STI 0.35; needs about 145 m² of absorption (B4) |
| BRAS CR2 | Validation: our pyroomacoustics settings give 18 % mean T20 deviation (the paper's own run: 27 %) |
| 5a | `panel_absorber`: Maa holes and exact slits, passes against Crandall within 7.1 %. Printable openings ≥ 1.3 mm give α of about 0.2–0.3 |
| 5b | `pleated_ceiling` v1, then v2 (closed hanging trays, height points, sinusoidal pitch); v2 identical to v1 |
| 6 | `pleated_wall`: trays on both faces of a PETG septum |
| 7a | `ceiling_landscape`: fixture troughs with stitched round openings (rim error 0.0004 mm), contour folds, hidden runs |
| Clean-up | About 116 obsolete objects removed; every v2 script archived |
| Booths | Booth zones added to both plans; all four daylight recipes and the acoustics re-run; `daylight_readings v2` (its cache now stores the grid names) |
| 7b | `lighting_layout`: photometry tests all pass. 2000 lm gives 72 lights; **4000 lm (current) gives 46** |
| 7c | Closed 2026-12-25: tested, no gain with 1.3 mm holes; the ceiling stays untuned |
| 7e | Glare over 5 % at all four desk seats, with or without PETG |
| 7f | `wall_landscape` replaces the pleated walls (disabled); +11 % speech-weighted absorption |
| 7d | Clear PETG ceiling and walls in the daylight model: desks sDA 99 → 94 %, ASE unchanged at 50 %; the baseline needed 10 bounces instead of 2 |

---

## 4. What was learned (technical)

- **pyroomacoustics vs measurement** (Dijkman et al., FA2025): it is optimistic (T20 and EDT low, D50 high). Use it to compare options. For absolute values, use the BRAS validation or I-Simpa.
- **Printable perforation is weak.** α ≥ 0.5 needs openings of 0.3 mm or less, which can't be printed. The alternatives are more area (deep folds and baffles), cavity tuning per band, or a relaxed target.
- **Single-band tunings are narrow.** At 500 Hz, D 25 mm and σ 0.75 % give α 0.49 / 0.09 / 0.02 across 500 / 1000 / 2000 Hz. They don't add up into broadband absorption on their own.
- **Radiance:** zero-thickness partitions leak light at low quality settings, so the booths show 1–67 lx in the point-in-time run where the true value is 0 (DF and annual are exactly 0). Honeybee reports zero-illuminance grids as UDI 0/0/0.
- **EN 17037 metrics**, when fed as a list, merge their branches. Use one component per threshold.
- **Lighting:** the intensity is I(θ) = I0 cos^n θ, where n comes from the beam angle and I0 = Φ(n+1)/(2π). The interreflection term is uniform: NΦρ / (S(1−ρ)). Uniformity is checked on the task area with a 0.5 m border band.

---

## 5. Stage 7c: the tuning problem (closed 2026-12-25)

**Outcome:** options (a) and (c) were combined, and every mix is scored with the real cavities. The optimiser then keeps the ceiling untuned in all four spaces, so tuning gives no gain with 1.3 mm holes. All tests in 5.2 passed. Numbers are in brief section 9. Sections 5.1 and 5.2 below are the record from 2026-12-24.

### 5.1 Tuning trade-off (as found on 2026-12-24)

**Library and result with tuning on:**
- 500 Hz: D 25 mm, σ 0.75 %.
- 1000 Hz: D 10 mm, σ 1 %.
- 2000 Hz: D 10 mm, σ 4 %.
- The open-office mix is 25 / 20 / 55 %, and the weakest band reaches 34 % of the DIN target.

**Sabine estimate:** at 500 Hz, the untuned ceiling gives 1.14 s, but the **tuned one gives 1.86 s, so tuning made it worse**. 1000 Hz gives 2.14 s and 2000 Hz gives 2.26 s.

**Cause:** the optimiser maximises the weakest band's coverage, so it moves area to 2000 Hz and gives up 500 Hz absorption.

**Options to propose to the user (not yet decided):**
- (a) Maximise mean coverage, with the condition that no band falls below its untuned value.
- (b) Add two-band or broadband (D, σ) entries to the library.
- (c) Weight bands by speech importance (STI weights).

**Booths:** the talker grid (1600 mm) gives one point per booth, so there are no talker pairs there and the shares are equal. Either add booth talker points or record that equal shares apply.

### 5.2 Tests (all passed on 2026-12-25)

- Each library tuning's first resonance falls within its target octave.
- Per-band absorption A in the report equals the sum of face area × α.
- Known answer: a single talker–listener pair under a flat ceiling puts its peak reflection weight near the midpoint.
- Rotating the plan by 90° gives the same result.

---

## 6. Pitfalls (keep in force)

**Bridge and canvas**
- Never load another .gh from the bridge (it crashed Rhino).
- Port 8765 is the Rhino bridge; never serve anything on it.
- Don't run bridge tests during a solve.
- Copy script components with `GH_Archive` on the UI thread.
- New components' inputs default to the ghdoc type hint; set a GooConverter.
- `DataMapping` (flatten and similar) set from code does not take effect on Rhino 8 script inputs or HB list inputs. Use tree access, or one component per value.
- Honeybee components rename themselves on solve, so refer to them by GUID or object.
- `rg.Polyline(list)` picks the wrong constructor in CPython; add points one by one.

**Running simulations**
- Run one recipe at a time and switch its toggle OFF afterwards. A DF run failed when it ran at the same time as a point-in-time re-run.
- The subprocess into `mas26_t1` needs an environment without `PYTHON*` variables, otherwise it fails with "SRE module mismatch".
- `measure_rt60` returns a microphone × source array, so index it with `[0, 0]`. Image sources without ray tracing underestimate.

**Code**
- pyroomacoustics 0.10.1 has no `per_band`, and its Eyring air term has the wrong sign. Use `theory_per_band` in `src/acoustics_pra.py`.
- Readings caches live in `scriptcontext.sticky` with a STALE flag through `model_key`. After any room-file change, check that the cache isn't stale (`spec_fingerprint`).
- Open JSON with UTF-8 in test harnesses.
- A tray-mesh preview overlaying the heatmap tints it (the "purple" areas). Keep that preview hidden.

**Data handling**
- Downloaded data, such as the Zenodo BRAS set, goes in its own folder and is only read as data, never run.

---

## 7. Outstanding items

**Stage 7 remainder**
- **7c**: closed (section 5). Open from it: the absorption gap.
- **7d**: done (brief section 9). Open from it: Stage 3 annual results and the 7b daylight share at 10 bounces.
- **7e**: done; target missed, needs measures at the windows.
- **7f**: built; privacy and light softening not proven by simulation.
- **7g**: done (brief section 9).

**Later stages**
- **Stage 8**: Galapagos optimisation, including the desks_left over-lighting at 4000 lm (fewer lights, or zone dimming).
- **Stage 9**: scaling and printability.
- **Stage 10**: modules and joints (the joints are chosen here; A3 trays are 400 × 290).
- **Stage 11**: slicing and print JSON, learning from the bridge chain.
- **Stage 12**: report.

**Notes already raised with the user (open)**
- Sprinklers under hanging trays need the fire designer's decision.
- Dropping the ceiling near the windows cuts daylight.
- PETG is combustible and needs a fire class.
- Honeybee reports zero-illuminance grids as UDI 0/0/0.

---

## 8. File map

**Documents**
- `design_ladybug_v2_brief.md`: the brief and all results (read it first).
- `design_ladybug_v2_room_spec_guide.md`: how to edit the room JSON and switch between plans C and A.

**Data**
- `data/room_spec.json` (plan C) and `data/room_spec_plan_A.json`.
- `data/acoustic_materials.json`, `data/acoustic_job.json` and `data/acoustic_results.json`.
- Stage images: `data/v2_stage*.png`.

**Code**
- `src/acoustics_pra.py`: the acoustics back end, run in conda env `mas26_t1` (`C:\Users\micha\miniconda3\envs\mas26_t1\python.exe`).
- `src/design_ladybug_v2_scripts/`: every canvas script. `WIP_ceiling_landscape_v2.py` = the closed 7c tuning, not on the canvas. Scripts taken off the canvas are in git history.
