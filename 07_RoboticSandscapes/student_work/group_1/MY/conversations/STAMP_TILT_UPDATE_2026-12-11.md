# Tilt Stamping Update — 2026-12-11

Changes in the four files selected for this commit. Paths are relative to `group_1/`.

## `sand_design_stamping_tilt.gh` — new design file

- Adds Curve / Attractors modes for the hexagon–rhombus–triangle pattern, with multiple points supported for each attractor type.
- Adds Tilt mode. ON uses centre/outer depth and angle values with the Motion graph; OFF uses the selected curve/attractor field and the original depth range for vertical stamping.
- Adds adjustable hover height above sand; approach and retreat follow the tilted tool axis.
- Adds outside-in / inside-out contour ordering within each tool group, preferring nearby neighbours to reduce travel. Tool groups can run Hexagon → Rhombus → Triangle or Triangle → Rhombus → Hexagon.
- Adds optional vertical fallback: rejected tilted stamps borrow only the depth of an originally accepted stamp at the nearest radius, then retry at zero tilt. Replacements must pass the full-tool wall/floor and target checks.
- Updates numbered order and continuous cloth/sand previews. Successful vertical replacements have bold dashed outlines and a `V` label. The surface is a visual estimate, not a physical simulation.

## `send_to_robot_abb.py` — selected job

- Changes `JOB` from `data/out_stamps_3.json` to `data/out_stamping_gradient.json`.
- Connection, execution and manual head-change logic are unchanged.

## `data/out_stamping_gradient.json` — exported job

- Stores ordered stamping frames, depth, tilt, speed, hover height, tool shape and fallback metadata.
- Current export: **104 Press operations / 520 targets**, ordered **46 triangles → 46 rhombi → 12 hexagons**, with two head changes and **37 checked vertical replacements**. Sand level is **Z = -30 mm**; hover height is **80 mm above sand**.
- The JSON keeps its existing `gradient` filename after the GH file was renamed to `tilt`. The sender points to this exact filename. Re-export after changing the design.

## `src/sand_operation_abb.py` — hover support

- Adds optional per-stamp `hover_height`, validates that it is finite and nonnegative, and saves nondefault values to JSON.
- Calculates the approach point along the tool axis while maintaining the requested vertical height above sand. Older jobs without this field retain the **8 mm** default.

## Verification

The current JSON matches the job previously tested offline with a fake robot: 104 operations, 520 targets and two head changes passed. The new tilted job has not been validated on the real robot; the preview does not verify robot-arm reach or material behaviour.
