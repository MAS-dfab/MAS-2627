# Room spec guide (design_ladybug_v2)

How to edit `data/room_spec.json`, the file that describes the office for `design_ladybug_v2.gh`. You change numbers in the file, never geometry in Rhino. From Stage 2, the `room_spec` component reads the file and builds the rooms, windows, partitions, sensor zones, views, ceiling services and context.

- `data/room_spec.json`: plan C (corner), the current draft.
- `data/room_spec_plan_A.json`: plan A (deep, one window wall), ready to swap in.

## 1. Coordinates

All values are in mm. The plan is seen from above, with the front (window) wall at the bottom.

```
            back wall (y = depth)
        +---------------------------+
        |                           |
  left  |                           |  right
 (x = 0)|          ROOM             | (x = length)
        |                           |
        |                           |
        +---------------------------+
   (0,0)    front wall (y = 0)       ->  x
                 outside: y < 0
```

- **x** runs along the front wall from the left corner. **y** runs from the front wall into the room. **z** is height above the room floor; context boxes use height above the ground.
- **Orientation**: at slider value 0 the front wall faces south, the left wall west and the right wall east. The slider turns everything together, so `left` and `right` keep their names.
- Positions are **inside faces** of walls. The wall thickness is added outside (`context.own_building.wall_thickness`).

## 2. Fields

**`room`**
| Field | Meaning |
|---|---|
| `length`, `depth` | Inside size along x and y |
| `soffit` | Underside of the slab above, from the floor. The ceiling elements and services fit between `clear_min` and `soffit`. |
| `clear_min` | The lowest any ceiling element may hang (clear height for people) |
| `floor_level` | Height of the room floor above the ground. Must equal `floors_below × floor_to_floor`; `room_spec` warns if it doesn't. |

**`windows`**: one entry per window wall:
- `wall`: front, back, left or right;
- `sill` and `head` heights;
- `glass_share`: the share of the wall length that is glass, after frames;
- `bay`: the window module (1500). The wall is split into equal bays as close to this as possible, with the glass centred in each bay. 0 gives one continuous strip.

**`skylights`**: empty for an office below other floors.

**`glazing_vt`** (0.6) and **`reflectance`** (floor, walls, ceiling): see brief section 4. **`interior_glazing_vt`** (0.88, Honeybee's interior glass) is used for `glass` partitions. **`exterior_shade_reflectance`** (0.35, Honeybee's exterior shade default) is used for window reveals, overhangs and fins.

**Sliders on the canvas override the file** when they are wired:
- `orientation_deg`, `context_on`;
- `sill_mm`, `head_mm`, `glass_share` (for every window wall);
- `soffit_mm`, `clear_min_mm`, `wall_thickness_mm`;
- `glazing_vt`, `refl_floor`, `refl_walls`, `refl_ceiling`.

To go back to the file's value, unplug the slider. The `plan` list picks the file (C corner or A deep).

**`partitions`**: one straight wall per entry.
| Field | Meaning |
|---|---|
| `from`, `to` | Plan points [x, y] |
| `height` | From the floor |
| `type` | `full` (splits the room into separate rooms), `glass` (full height, see-through), `screen` (lower than the ceiling), `railing` |
| `design` | `true` means the wall generator (Stage 6) designs this partition as printed elements. `false` means it stays a plain wall. |

**`zones`**: where readings are measured. `rect` = [x_min, y_min, x_max, y_max], `sensor_height` = height of the sensor grid (800 for desks). Zones must not overlap.

**`views`**: camera positions for glare (a target): `at` [x, y], eye `height`, and `dir` [dx, dy], the direction the person faces. Keep a view at least 300 mm from any partition taller than the eye; `room_spec` warns otherwise.

**`ceiling_services`**: what the ceiling has to leave room for.
| Part | Shape | Fields | What the ceiling generator does |
|---|---|---|---|
| `items` | `point` | `at`, `keep_clear` (radius) | No printed element inside the radius |
| | `rect` | `at` (centre), `size` [w, d], `keep_clear` (margin) | Opening of that size plus the margin |
| | `line` | `from`, `to`, `width`, `keep_clear` | A strip kept open, for example for a light line |
| `grids` | repeated points | `spacing` [x, y], `start` [x, y], `keep_clear` | As `point`, at every grid position (for sprinklers) |
| `runs` | strip in the plenum | `from`, `to`, `width`, `height` | Occupies the plenum from the soffit down by `height`. Elements below it can only be as deep as what is left above `clear_min`. |

The `type` names are free (light, sprinkler, diffuser, return_grille, smoke_detector, speaker, access_hatch, duct, pipe, cable_tray). They label the item and colour the preview. An `access_hatch` marks a module that must be removable.

**Every value in `ceiling_services` is a placeholder**, so the generator can be tested. Real positions and spacings come from the lighting, sprinkler and HVAC designs. The sprinkler spacing in particular is not a code value.

**`context`**: see section 4.

## 3. Switching plan C to plan A

**Quick way:** point the `room_spec` component at `data/room_spec_plan_A.json`. Both files are complete and checked.

**By hand**, in this order:
1. `room`: set `length` 15600 → 24000 and `depth` 14400 → 9600.
2. `windows`: delete the `left` entry. Plan A has one window wall.
3. `partitions`, `zones`, `views`, `ceiling_services`: every point must lie inside 0 ≤ x ≤ length and 0 ≤ y ≤ depth. With the deeper plan C values, anything with y > 9600 is now outside. `room_spec` lists what is outside, but you still have to move it.
4. `context.own_building.extend`: the side that had windows (`left`) now has the building continuing, so set `left` to 10000. Window walls must keep `extend` 0.
5. `context.blocks`: the side block (`opposite_left`) faced the left window and is no longer needed. Re-centre the front block on the new length: x = length / 2 − 20000 → -8000.

Going from A back to C is the same steps in reverse.

**Quick checks while editing**
- Every point is inside the room.
- Zones don't overlap.
- Window walls have `extend` 0.
- `floor_level` = `floors_below × floor_to_floor`.
- The file must stay valid JSON: no trailing commas, double quotes, no comments.

`room_spec` will also print these checks. The current drafts pass all of them.

## 3b. Moving programs about (zones, rooms, partitions)

See the layout in the group `v2 PLAN · START HERE`: `plan_drawing` shows it beside the model. Wall heights are the `h_*_mm` sliders there and override the `height` in the plan file (3400 = meets the ceiling). `data/room_spec_live.json` is written by `plan_editor`; do not edit it.

1. Edit `zones` and the matching `partitions` in the plan file. Keep the zone names: `desk`, `meeting`, `booths`, `kitchen`, `model` in a name set the lighting and acoustic targets, and `desk` zones get the lower ceiling.
2. Sprinklers, detectors, air outlets, ducts and glare views follow by themselves (`services_layout`, `services_auto` ON). Only with `services_auto` OFF are the `views` and `ceiling_services` of the plan file used; then move them yourself.
3. Recompute (F5). Room, spaces, sensors, lights, ceiling and walls follow in a few seconds. Check `room_report` and `services_layout_report` for warnings.
4. `lighting_layout` warns when a zone has moved since the annual run, and then takes that zone's daylight as zero. With `send_elements` OFF, switch `run_annual` on once and off again. The lights and the ceiling then settle.
5. Switch `send_elements` ON and run the PETG daylight, one recipe at a time.

Tested on 2026-12-25 with temporary copies: plan C with the meeting room widened, booths, desk screen, kitchen and model corner moved; and plan A. Both gave valid ceilings, walls and lights.

## 4. Context: what to include

| Field | What to give | Why it matters |
|---|---|---|
| `ground_reflectance` | 0.2 (grass or asphalt mix); up to 0.3 for light paving | Ground-reflected light into the room; the same value goes to the sky matrix |
| `own_building.floors_below`, `floors_above`, `floor_to_floor` | Storeys and storey height | Sets `floor_level`. The rest of the building is modelled as context. |
| `own_building.wall_thickness` | Outer wall thickness, which becomes the window reveal depth | Deep reveals cut daylight noticeably. 400 mm is a typical insulated Swiss wall. |
| `own_building.extend` | How far the building continues past the room on each side; 0 on window walls | The rest of the building as boxes: floors below and above, and wings on the non-window sides. They sit flush with the facade, so they don't shade the windows directly. They matter for reflections, and if you later make the building L- or U-shaped. |
| `own_building.reflectance` | 0.35 | Facade colour of the own building |
| `blocks` | One box per neighbouring building: `box` = [x_min, y_min, z_min, length (x), depth (y), height], plus `reflectance` (0.2–0.35 for facades) | The main obstruction to sky and sun |
| `overhangs` | Balconies or canopies above a window wall, the full wall length: `wall`, `depth`, `height_above_head` | Cut high summer sun; a glare control (there are no blinds) |
| `fins` | Vertical fins at the window bay edges: `wall`, `depth`, `every_n_bays` (1 = at every edge) | Cut low east and west sun; a glare control |
| `trees` | Optional: position, crown size and height, summer and winter transmittance | Seasonal shading; leave empty at first |
| `blinds` | `use` false | **Decided: no blinds.** Glare is controlled by architecture: reveal depth, `overhangs`, `fins`, and the interior ceiling and wall elements. |

For a real site, the City of Zurich publishes a 3D block model of its buildings, which gives real `blocks` heights. The drafts use generic blocks: a 21 m high block across a 20 m street in front, and for plan C an 18 m block across a 20 m street on the left.

## 5. Acoustics block

`acoustics` says which material each surface uses. The names are keys in `data/acoustic_materials.json`: 90 entries from the pyroomacoustics database, with α per octave band 125–4000 Hz and a description each.

| Field | Baseline | Used for |
|---|---|---|
| `floor` | `linoleum_on_concrete` | floor of every space |
| `ceiling` | `unpainted_concrete` | soffit, until the ceiling elements replace it |
| `walls` | `hard_surface` | outer and core walls (the opaque part) |
| `windows` | `double_glazing_30mm` | the glass part of the window walls |
| `partitions_full` / `partitions_glass` | `plasterboard` / `glass_window` | partitions of type `full` / `glass` (they also split the spaces) |
| `screens` | `wood_16mm` | `screen` and `railing` partitions, both faces, as objects in their space |
| `default_target`, `targets` | `B4`; meeting `A3`, booths `none` | DIN 18041 group per space. Matched by name: a space whose name contains the key gets that target. |

To try another material, change its name here and run `run_acoustics` once. The Sabine and Eyring values update without running.
