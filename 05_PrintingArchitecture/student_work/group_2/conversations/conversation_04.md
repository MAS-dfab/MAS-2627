# Conversation 04: meeting room, lamps, details of every tray, declutter

Date: 2027-01-02. Branch `print-group02`. Canvas file: `group_2/design_ladybug_v2.gh`, **changed and not saved yet by Claude (the user saves it)**.
Results and tables: `design_ladybug_v2_brief.md`, end of section 9. It follows `conversation_03.md`.

## 0. Resume here

- No option has to be chosen: infill and connections are developed for all segments of drops, cells and blades. Which one is built is decided with the go-ahead for printing. Still fully digital.
- The meeting room meets its target; its design stays as it is.
- Lamps sit in the existing fixture troughs.
- Stage 9 on the 53 mm surface and the calculated part of Stage 10 are done for all three options. Stage 11: a first version of the print paths works for 96-99 % of the trays in the corner sections.
- The wedges at slanted tray ends are closed (1.5-2.2 % of the face still open, small patches). No tray sags over 20 mm.
- Bolts, channels, tongue holes, nut pockets, third beads and holes for rods and anchors are in the print paths of all three corner sections.
- **Next, for all three options:** fewer loose strips (two thirds of the bolts need one); places for the lost bolts; the strips as printed parts; the trays held by fewer than 3 (6 / 1 / 3) and without a valid path (5 / 1 / 0); then a check of all trays of the room, not only samples.
- Seen in the picture, not caught by the checks: nut pockets cut short at the ends of some end tongues, a kink in an infill line, an infill loop where the face curls tightly. A check for lines that cross themselves and for complete pockets is missing.
- Three trays in drops hang on rods only and need a fourth rod or a safety wire.
- Robot reach at 360 mm: confirmed by the user. `config.json` still holds placeholder points; they are needed before any real print, not now.
- Extra glow light is in: 2000 lm per trough, sideways into the cavity, slider `glow_lumens`. Open: heat of the lamps in the 75 mm cavity (PETG softens at about 80 C).

## 1. Decisions (user)

- All three options get infill and connections for all segments.
- Meeting room: test the second wall, and people with carpet, separately.
- Lights go where the troughs for fixtures already are, with an extra light for the glow. Ceiling lights above the desks only, no desk lamps.
- Housekeeping: declutter at the start and at the end of every session (brief section 3).

## 2. What was learned

- **Read T30 band by band.** Octave filters overlap; next to a band that decays slowly, a fast one reads far too long. Simulate each band with its own absorption in all bands.
- Swapping canvas scripts: `SetSource` with the solver paused, then access and GooConverter again; compare a fingerprint of all outputs. The canvas keeps solving for a while after the first `SolutionEnd` events: wait for the state `PostProcess`.
- Radiance with many lamps behind PETG: `-ds 0 -dt .15 -dc .25`, one bounce for quick pictures.

- The helper modules stay loaded in Rhino: after editing one, unload it (`sys.modules.pop`) or restart Rhino, then recompute.
- Test geometric checks on simple shapes first: the old screwdriver test failed beside convex corners.
- To prove a tidy-up, run old and new scripts on the canvas in several settings, not only the current one (brief, end of section 9).
- Measure where a fault sits before changing the code: the leaning infill was not facet noise, as first assumed, but channels drifting along the curve.
- Check every bolt against the finished path: the totals looked right while half of the bolts missed their tongue.

## 3. Declutter

- Canvas: 19 scripts tidied, 4 helper modules (`panel_absorber`, `surface_tools`, `mesh_tools`, `tray_cut`), `acoustic_iso`, two note panels and 12 unused outputs removed. Every slider is used.
- Scripts deleted (all still in git): `WIP_standing_cut`, `WIP_tray_paths`, `WIP_ceiling_landscape_v2`, `WIP_joint_seams`, `WIP_joint_joint`, `WIP_joint_assembly`, `WIP_infill_core_light`, `WIP_infill_layer_light`, `WIP_check_evala`, `WIP_check_render.sh`, `acoustic_iso`.
- Also replaced: `WIP_infill_paths2` by `print_paths`. Kept because they are still needed: `WIP_check_*` (repeat the full check).
- Files of conversation 03, section 7 (teammates' files, old simulations): nothing deleted, the user decides.
