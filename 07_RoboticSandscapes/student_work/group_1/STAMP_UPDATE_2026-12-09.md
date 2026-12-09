# Fabric Stamping Update — 2026-12-09

Handoff summary for the JW fabric-stamping workflow. The latest ordering and preview changes are embedded in the GH file; the earlier supporting Python changes below must also be included.

## `sand_design_JW.gh`

- **02 Pattern:** Stamp-only, shared-vertex layout based on one equilateral-triangle side length. Progression: hexagon → 2 rhombi + 2 triangles → 1 rhombus + 4 triangles → 6 triangles. X/Y counts, guide curve, Pattern graph, transition centre and transition width control the layout.
- **03 Values:** Depth and speed use the same spatial guide curve, with a separate Motion graph and start/end values.
- **04 Order:** One plane per polygon centre. Hexagon → rhombus → triangle groups, with X/Y traversal and shared-vertex neighbours preferred. The first hexagon starts at the lower-left; disconnected runs require transfers.
- **05 Tools / checks:** Connected the three test models. Retained tool/box checks and approach, press, retreat and travel targets.
- **06 / 08 Preview:** Added a lightweight conceptual cloth/sand surface and 1-based stamp numbers from the final checked job. Order diagram above the box; surface preview to its right. Controls and colour swatches are at the far right of GH. Fixed duplicated title text. Relief display scale changes the preview only.
- **07 Export:** One `data/out_fabric_stamps.json` contains all three shape groups and their ordered operations.

## Supporting files to include

| File | Change |
|---|---|
| `src/sand_operation_abb.py` | Added validated `stamp_shape` metadata to `Stamp` and its JSON serialization. Existing motion calculations remain unchanged. |
| `send_to_robot_abb_JW.py` | New dedicated sender. Reads `out_fabric_stamps.json`, validates shape groups, and lifts/waits for English `go` confirmation when the physical head changes, even when the TCP name is unchanged. |
| `tools/test/stamp_hexagon_test.3dm` | New six-pin test head. |
| `tools/test/stamp_rhombus_test.3dm` | New four-pin test head. |
| `tools/test/stamp_triangle_test.3dm` | New three-pin test head. |

The shared motion-library change remains required and preserves existing jobs without `stamp_shape`. The fabric sender is now a separate file; `send_to_robot_abb.py` is restored to the team version. All test heads use a **30 mm triangle side and 135 mm model height**; they are prototypes, not final production tools.

## Verification and use

- GH and offline sender checks passed for the tested **292 stamps / 1,460 targets**, including two manual head-change prompts. No real robot was run.
- The cloth/sand surface is illustrative; it does not simulate tension, compaction or rebound.
- **Re-export the JSON after changing the design or stamping order.** Keep the GH, supporting Python files and test models together.
- Use **`send_to_robot_abb_JW.py`** for the fabric JSON. The team sender does not distinguish the three heads sharing `t_Stamp`.
- `sand_design.gh`, `send_to_robot_abb.py` and `data/settings.json` are unchanged from the team version. No new runtime helper module is required.
