# Conversation 02: design_ladybug_v2, merged landscape, textures and section to build

Dates: 2026-12-25 to 2026-12-28. Branch `print-group02`. Nothing from this conversation is committed to git.
Canvas file: `group_2/design_ladybug_v2.gh` (the user saves it).
Main reference: `group_2/design_ladybug_v2_brief.md`. Section 9 holds every stage result and test table. This file records how the conversation went and where it stopped. It follows `conversation_01.md`.

---

## 0. Resume here

**Superseded: the work continues in `conversation_03.md`. Resume from its section 0.**

**State when the conversation closed:**
- Stages 0–7 are done. Stage 8 (textures) is under way. Results are in brief section 9.
- Ceiling and walls are **one merged surface**, cut into closed trays that fit the A3 bed (420 × 297 × 200 mm).
- Textures drops, cells and blades each reach **the same speech absorption everywhere** (`target_level` 0.35). No texture is chosen yet. The `texture` list is set to **cells** with `even_level` ON.
- The user found drops and cells the most distinct.
- **Section to build at full size: the free end of the model corner wall**, where it wraps round and grows into the ceiling. Even-level trays: drops 133, cells 102, blades 102.
- Toggles left ON: `cut_panels`, `even_level`, `services_auto`, `line_full_walls`, `send_to_rhino`, `arctic_view`, `show_landscape`, `show_seams`, `show_section`. All `run_*` toggles and `send_elements` are OFF.
- Wall heights: all meet the ceiling, except the booth divider and the desk screen (1800 mm).
- `lumens` 4000: 37 lights, all targets met.
- The user saved the canvas file at the close (2026-12-28, 15:53). If something is missing, compare the canvas with `src/design_ladybug_v2_scripts/`, which holds the final scripts.

**Out of date until re-run:** annual daylight, glare and pyroomacoustics were calculated with the folds, not with the even-level textures. The lighting reads the bare-room annual results in `~/simulation/office_v2_bare`.

**Review of the even level (section 9):** the same absorption everywhere is not necessary. Designing by need saves about 20 % of the plastic, and the tray design matters more than the texture. The corner section alone is 110–390 hours of extrusion.

**Next steps, in order:**
1. User decisions from the review: design by need or evenly; tray design (printed or bought back plate, shared side walls); which texture(s) go further.
2. Clean seams for the corner section. The seams in the wall-to-ceiling curve are stepped, because they follow the voxels. Needed before printing (Stage 10, with the joints).
3. Full check of the chosen texture: annual daylight, glare, pyroomacoustics.
4. Light effects of the clear geometry (rendered views, direction D). Not started.
5. Drawings and videos, 16:9, Arctic style with edges, extremely clear: plans, axonometrics, fabrication instructions; animations of the assembly, results before and after, and the design process.
6. Stage 9 (scale), Stage 11 (slicing and print JSON), Stage 12 (report).

---

## 1. What was asked

1. Fix the speech tuning (Stage 7c) with a floor and speech weights; close it.
2. Explain why the ceiling looked disjointed and offer more texture; run Stage 7d.
3. Apply the recommended ceiling sliders. Clear excessive checks, code and components.
4. Keep the layout movable: programs can be moved about, and the simulations then show which ceiling and wall system suits the layout.
5. Compute ducts, sprinklers, detectors, air outlets and glare views from the plan, evenly spread per space.
6. Explain the short walls, preview a labelled plan, and set wall heights with sliders.
7. Merge ceiling and walls into one smooth volume that can be subdivided for fabrication.
8. Explain the panel colours; delete old versions; run the full check (7g).
9. Explore folds, zones, scattering and light effects, with baffles only as an extreme texture that is part of the surface.
10. Focus the section on the corner of the wall; show where the textures differ; Arctic previews with a switch per type of item.
11. Develop drops, cells and blades to the same absorption level across all spaces, with adjustable parameters.
12. Record the conversation in this file.
13. Review whether the same absorption everywhere is necessary, with alternatives that consider spatial needs, fabrication and material costs (section 9).

---

## 2. Decisions (all confirmed by the user)

**Layout and room**
- The layout must stay movable. Positions come from rules per space, not from fixed coordinates.
- No overhangs or fins. No blinds (earlier decision).
- All walls meet the ceiling, except the divider between the two booths (1800 mm). The user set the desk screen to 1800 mm.

**Landscape**
- Ceiling sliders: `bg_pitch_mm` 600, `contour_mm` 200, `dimple_radius_mm` 1200.
- Ceiling and walls read as one merged, continuous volume that can be subdivided.
- Speech tuning (7c) closed: "tested, no gain with 1.3 mm holes".

**Textures and material**
- No attachments. Baffles only if they read as texture with extreme protrusion.
- All material is clear PETG. No test print of 0.8 mm holes for now.
- No single texture is fixed yet: drops, cells and blades are developed side by side to the same absorption level.

**What gets built and shown**
- One full-size section is built: the corner of the wall that becomes the ceiling. The full model is for drawings and animations.
- Drawings and videos: 16:9, extremely clear, Arctic style with surface edges. Animations show assembly, simulation results before and after, and the design process.

**Working method**
- Keep the file lean: no redundant checks, components or scripts. Fast scripts.
- Lighting uses the corrected bare-room daylight (10 bounces).

---

## 3. Proceedings by stage

Full tables are in brief section 9; this is the summary.

| Stage | Outcome |
|---|---|
| 7c | Closed. The optimiser keeps the ceiling untuned: folds reduce what each tuning really absorbs |
| 7d | Clear PETG in the daylight model. The old baseline used too few light bounces: 10 are needed, not 2 |
| Clean-up | One daylight chain instead of two; ceiling script rewritten (7.8 → 1.7 s); later reduced to the surface only (0.2 s) |
| 7b again | Lighting on the corrected daylight; zones of a space solved together: 46 → 37 lights |
| Services | `services_layout`: sprinklers, outlets, detectors, ducts and glare views from the plan |
| 7e | Glare over 5 % of hours at all four desk seats, with or without PETG. The old front view stood inside the desk screen |
| 7f | `wall_landscape`; then walls raised to the ceiling; plan drawing and height sliders |
| 7f merged | `landscape_merge` (one surface, closed solid) and `landscape_panels` (trays that fit the bed) |
| 7g | Full check with the folds: sound clearly better (open office 500 Hz 3.4 → 0.9–1.5 s, STI 0.36 → 0.45); desks sDA 98.6 → 93.8 %; direct sun unchanged (ASE 50 %); glare at most 2 points lower |
| 8, first look | The fold pattern hardly changes sound or desk daylight. Hole size and surface area do |
| 8, textures | Drops, cells and blades grown out of the ceiling: +21 to +83 % speech absorption. Long blades at the windows do not stop direct sun |
| 8, even level | All three textures at the same level everywhere; about 150 m² at 500 Hz in the open office (DIN asks 145) |
| Section, Arctic view | Corner section on the canvas; `arctic_preview` with a layer and a switch per type of item |

---

## 4. What was learned (technical)

- **Daylight:** 2 light bounces make the back of the room far too dark. The bare room settles at about 6, the PETG ceiling at about 10.
- **Glare and direct sun** cannot be solved by the ceiling or the inner walls: the low sun comes in under them.
- **Sound:** with 1.3 mm holes the absorption follows the surface area. Depth adds area; the pattern itself matters little. Cavity depth only moves absorption between frequencies.
- **Even absorption:** the slope of the surface times the panel model is a good enough estimate to solve the depth inside Grasshopper; the merged surface agrees within a few percent (`TRIM` per texture).
- **Scattering:** a Kirchhoff estimate, checked against a sine surface. Indicative only for deep blades and drops.
- **Merging:** distances in a voxel grid with a smooth minimum join walls, corners and ceiling by themselves, wherever the walls are.
- **Panels:** panel lines must fall between voxel lines, or panels pick up an extra row of faces.
- **Arctic view:** Grasshopper previews are not drawn in Arctic. Real objects on layers are needed.

---

## 5. Open problem: seams of the corner section

- The seam between wall and ceiling trays follows the voxels, so it is stepped where it runs diagonally.
- In the pictures this shows along the wall-to-ceiling curve (`data/v2_section_corner_trays.png`).
- For printing, the surface has to be cut along clean lines. Ideas, not yet decided:
  - (a) cut the faces along a smooth line on the surface;
  - (b) lay the panels of the corner along the flow of the wall ridges;
  - (c) a finer voxel size for the section only.
- Joints between trays are not designed yet (Stage 10). Tray wall thickness and perforation come in slicing (Stage 11).

---

## 6. Pitfalls (keep in force)

Everything in `conversation_01.md` section 6 still applies. New:

**Bridge and canvas**
- Rhino runs Python 3.9: no nested quotes of the same kind inside an f-string. Check scripts in Rhino, not only in a newer Python.
- Bridge calls over about 100 s time out and lose their printout. Work in shorter steps; results stay in Rhino's memory.
- A script component runs even when an input is empty. Test for `None`.
- An empty output of HB Shade is a null that breaks HB Model. Clean Tree removes it.
- Numpy data passes between script components in a `GH_ObjectWrapper`.
- Capture views with the display mode as an argument (`CaptureToBitmap(size, mode)`); setting the viewport's mode first is ignored. Restore the camera afterwards.

**Running simulations**
- Recipes run outside Rhino with `lbt-recipes`, with ladybug_tools `python`, `python/Scripts` and `Radiance/bin` on PATH.
- For glare, use no more processes than there are views; otherwise an empty batch fails at the end.
- The computer going to sleep pauses the runs.
- Every model variant needs its own name, or it overwrites `~/simulation/<name>`.

**Data**
- `data/room_spec_live.json` is written by `plan_editor`. Edit `room_spec.json` or `room_spec_plan_A.json` instead.

---

## 7. Outstanding items

**Stage 8**
- Choice of texture and level; full check with it; rendered light effects.

**Later stages**
- **Stage 9**: scale. At full size the whole room is 8900 to 12200 trays with the even-level textures (4522 with the folds).
- **Stage 10**: clean seams and joints for the corner section.
- **Stage 11**: slicing, perforation, fine ribs, print JSON.
- **Stage 12**: drawings, videos and report.

**Notes already raised with the user (open)**
- Glare and direct sun stay over target without measures at the windows.
- Sprinklers and lights sit between deep relief. The sprinkler designer has to decide on the spray; blocked light is not modelled.
- Service spacings are placeholders, not code values. The duct riser side is an assumption.
- There are no doors in the plan file, so the rooms are drawn closed.
- 1000 and 2000 Hz stay below the DIN target. Finer holes would help most (a 0.8 mm test print is on hold).
- PETG is combustible and needs a fire class.
- Sabine values at 125 Hz are too pessimistic where plaster walls are lined.

---

## 8. File map

**Canvas groups to know**
- `v2 PLAN · START HERE`: labelled plan, wall height sliders.
- `v2 S7 · SERVICES LAYOUT`, `v2 S7a · CEILING LANDSCAPE`, `v2 S7f · WALL LANDSCAPE`.
- `v2 S8 · TEXTURES`: texture list, even level, window and depth parameters.
- `v2 S7f · MERGED LANDSCAPE`: merged surface, solid, panels, section sliders.
- `v2 S3 / S7d · DAYLIGHT`: `send_elements` OFF = bare room, ON = PETG landscape.
- `v2 ARCTIC VIEW`: what is shown in Rhino.

**Documents**
- `design_ladybug_v2_brief.md`: the brief and all results (read it first).
- `design_ladybug_v2_room_spec_guide.md`: how to edit the plan and move programs (section 3b).
- `conversations/conversation_01.md`: Stages 0 to 7c and the earlier decisions.

**Data**
- `data/room_spec.json` (plan C), `data/room_spec_plan_A.json`, `data/room_spec_live.json` (written by the canvas).
- Pictures: `data/v2_stage8_even_level.png`, `data/v2_stage8_textures.png`, `data/v2_stage8_differences.png`, `data/v2_section_corner.png`, `data/v2_section_corner_trays.png`, `data/v2_plan_drawing.png`. The section and texture pictures show the textures before the even level.
- Simulation results: `~/simulation/office_v2_bare`, `~/simulation/office_v2_petg` (folds).

**Code**
- `src/design_ladybug_v2_scripts/`: every canvas script. `WIP_ceiling_landscape_v2.py` = the closed 7c tuning, not on the canvas. Scripts taken off the canvas are in git history.
- `src/acoustics_pra.py`: the acoustics back end (conda env `mas26_t1`).

---

## 9. Review: is the same absorption everywhere necessary?

Calculated on 2026-12-28, off the canvas. Nothing here is decided. Texts in brackets say where a number comes from.

### 9.1 Finding

**No. Each room needs enough absorption in total; it does not have to be the same in every place.** The even level is useful as a design tool (it reaches a target without guessing), but as a goal it puts material where it is not needed.

- **Echo depends on the total.** Reverberation in one room follows its total absorption, and DIN 18041 sets targets per room, not per square metre. Very uneven rooms do not follow this exactly, so some spread is still good.
- **The rooms need different amounts** (500 Hz, Sabine estimate, cells):

| Room | What it needs | Even level gives | Judgement |
|---|---|---|---|
| Open office | 145 m² in total. The room itself has about 17, so the landscape needs about 128 | 149 m² | about 20 m² too much |
| Meeting room | 0.42 s, 0.34–0.50 allowed | 0.48 s | right at 500 Hz; 0.76 s at 1000 Hz is too long |
| Booths | no target (under 30 m³) | 0.23 s | far more than needed, mostly from the lined walls |

- **Inside the open office, position matters for speech between desks.** The first ceiling reflection between desk seats up to 8 m apart lands within 2 m of the windows in 37 % of cases (28 % of the floor), over the other desk areas in 63 % (37 % of the floor), and never in the rest of the room (35 % of the floor). So the window request was right; the middle of the room can be plainer.
- **High frequencies stay short with every option.** At 2000 Hz the landscape gives 21–25 m² whatever the texture, because of the 1.3 mm holes. More depth does not fix this.

### 9.2 What the design costs

Weight: every tray closed (face, back, side walls), 3 mm PETG, 1.27 g/cm³. Hours: extrusion only, at 10–20 mm/s with a 3 × 1.3 mm bead (the speeds in the group's own print files), which is 0.18–0.36 kg per hour. Price: 9–14 EUR per kg of PETG pellets (web listings found on 2026-12-28; to be checked with a supplier). Travel, failed prints, joints and labour are not included.

| Whole room | Open office, 500 Hz | Trays | Weight | Print hours | Material |
|---|---|---|---|---|---|
| Folds | 92 m² | 4522 | 3.4 t | 9 500–19 000 | 30 000–47 000 EUR |
| Even drops | 150 m² | 12178 | 6.4 t | 18 000–36 000 | 58 000–90 000 EUR |
| Even cells | 149 m² | 10766 | 6.1 t | 17 000–34 000 | 55 000–85 000 EUR |
| Even blades | 150 m² | 8861 | 5.7 t | 16 000–32 000 | 52 000–80 000 EUR |
| **By need, blades, plain booth and meeting walls** | 133 m² | 7231 | 4.6 t | 13 000–26 000 | 42 000–65 000 EUR |

| Corner section | Trays | Weight | Print hours | Material |
|---|---|---|---|---|
| Folds | 55 | 39 kg | 110–220 | 350–540 EUR |
| Even cells | 102 | 63 kg | 180–350 | 570–880 EUR |
| Even blades | 102 | 65 kg | 180–370 | 590–910 EUR |
| Even drops | 133 | 69 kg | 190–390 | 620–970 EUR |

- **Only about a third of the plastic is the visible face.** With the textures, back plates take about 30 % and side walls 33–42 %.
- **Weight per absorption is nearly the same for every texture** (55–65 kg per m² of speech absorption). A cleverer pattern does not save material; asking for less in the right places does.
- **The section alone is 110–390 hours of extrusion.** This is the limit that matters first.

### 9.3 Alternative proposals

Ordered by effect for the effort. "Kept" = agrees with the decisions in section 2.

1. **Design by need instead of evenly** (kept). Full depth over desks and at the windows, a plain ceiling in the middle, the meeting room to its own target. Tested as "by need": still passes the open office at 500 Hz (133 + 17 = 150 m²), with 19 % less plastic than even blades and 24 % less than even cells. The meeting room comes out at 0.53 s, just above the allowed 0.50 s, so it needs a little more than in this test.
2. **Leave the booth walls, and the wall between booths and meeting room, unlined** (changes the 7f lining, `line_full_walls` OFF). Part of the saving above. The booths go from 0.23 to 0.64 s, with no target to miss.
3. **Rethink the tray.** The largest lever, because two thirds of the plastic is hidden:
   - flat clear PETG sheet, cut to size, as back plate instead of a printed one: about 30 % less printing;
   - neighbours share one side wall, or have open edges closed by the next tray: up to a further 15–20 %.
   - Both need a joint design (Stage 10). A bought sheet would be a second product in the assembly, so the user has to agree.
4. **Choose blades if cost decides.** Fewest trays (8861 against 10766 and 12178) and the least plastic for the same sound. Drops are the most expensive. Cells sit between.
5. **Print faster or wider.** Hours fall in step with speed and bead size. A 5 mm bead with the same layer height and speed takes about 40 % fewer hours for the same weight, but it changes the 3 mm sheet and the 1.3 mm holes, so it needs a test.
6. **Count the furniture, people and floor.** The model is an empty room with linoleum. Chairs, 15 people and a carpet absorb most at 1000–2000 Hz, exactly where the landscape is weak. Adding them to the calculation costs nothing and may lower the target for the ceiling.
7. **Smaller section.** One side of the wall end instead of both, or starting higher up (`section_from_mm`). Decide after 3, because the tray design changes the weight most.

**For comparison only:** 50 mm mineral wool or fabric-covered panels absorb about 0.9–1.0 at 500–2000 Hz (material table). About 130–145 m² of flat panel would do the job of 430–530 m² of printed face, and would also fix 2000 Hz. This contradicts "all clear PETG, no added materials". It shows that the printed landscape has to be justified by its form, light and continuity, not by absorption per euro.

### 9.4 Recommendation

- Use the even level to compare textures fairly, then switch to **design by need** for the final room. This needs a small addition: a target per room and per zone instead of one `target_level`. Not on the canvas yet; until then `even_level` OFF with the window, desk and other factors comes close.
- Settle the **tray design (3)** before printing the section. It decides the hours more than the texture does.
- Do not chase 2000 Hz with depth. Count furniture and people first (6), then decide about a 0.8 mm test print.

### 9.5 Limits of this review

- Sabine estimates and first reflections only. Annual daylight, glare and pyroomacoustics have not been run with the textures.
- Absorption values come from the panel model, not from measured samples.
- Weights assume a full 3 mm sheet everywhere, without perforation.
- Print hours are extrusion time at the speeds in the files, not measured print times.

**Price sources (seen 2026-12-28):** Prusament PETG pellets, 14 kg at about 9.64 USD per kg (https://3dprintingindustry.com/news/no-more-buying-by-the-ton-prusa-launches-small-batch-polymer-pellets-255814/); PolyCore PETG-1013, 25 kg at about 9.25 EUR per kg before tax, glass-filled and therefore not clear (https://filament2print.com/en/pet-petg-cpe/2369-polycore-petg-pellets.html); Spectrum FGF PETG, 1 kg at about 13.95 GBP (https://3djake.uk/spectrum/fgf-pellet-petg-premium-natural).
