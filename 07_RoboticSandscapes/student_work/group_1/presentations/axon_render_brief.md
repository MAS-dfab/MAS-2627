# Axonometric render brief: Sandscape Group 01, from Grasshopper to Python to sand

This file is self-contained. A person uses it with Rhino and an image AI (ChatGPT, Gemini or Stable Diffusion). The AI needs only the blocks marked **PASTE TO AI** and the attached base image.

Facts come from `data/conversations/progress_debrief.md` (9 Dec 2026) and the job that ran on the real robot, `data/out_stamps_3.json`. Paths start from `07_RoboticSandscapes/student_work/group_1/`.

---

## 0. How to use this file (for the person)

1. **Make the base images in Rhino** (section 3): the same axonometric camera for all, white background, 2048 × 2048 px.
2. **Open one chat** in ChatGPT or Gemini. Paste **Project context** (section 1) and **Master style** (section 2) once.
3. **For each image** (section 4): attach its base image, paste its **PASTE TO AI** block, and generate. Fix drift one change at a time (section 5).
4. **Check** each result (section 7), then place it on the board and add labels in InDesign or Illustrator (section 6). The AI never draws text.
5. Save the results as `presentations/axon/axon_01_box.png` … `axon_10_overview.png`, plus the base images as `..._base.png`.

---

## 1. Project context: PASTE TO AI (once per chat)

```
You are helping me make a series of architectural axonometric drawings for a university robotics
project (ETH Zurich MAS, "Robotic Sandscapes", Group 01). The drawings explain the computational
process from a Grasshopper design file, through a Python sender, to a robot stamping a pattern into sand.

The physical setup:
- A rectangular wooden box, inside 401 mm x 599 mm, 73 mm deep, walls 26 mm thick, filled with oil sand.
- The sand surface sits 32 mm below the top of the walls. A tensioned fabric covers the sand.
- A robot presses 3D-printed stamp heads through the fabric into the sand. There are three flat heads:
  a hexagon, a rhombus and a triangle, all from one 40 mm triangle grid.
- The design is a "shared-vertex" fabric pattern on that 40 mm triangle grid: 6 hexagons, then 12 rhombi,
  then 46 triangles = 64 presses, each 12 to 28 mm deep. The pattern covers about 300 mm x 210 mm
  near one short end of the box.
- Each press is a sequence of robot targets: travel height (23 mm above the walls), hover (8 mm above
  the sand), then down into the sand and back up. Between head shapes the robot lifts 150 mm above
  the walls and stops beside the box for a manual head change.

For every drawing I will attach a base image exported from Rhino. It shows the exact geometry.
Your job is to restyle it, never to redesign it. I will paste a master style block once, and then
one block per drawing. Wait for the first drawing block before generating anything.
```

---

## 2. Master style: PASTE TO AI (once per chat, after section 1)

```
MASTER STYLE for every drawing in this series:
- Architectural axonometric line drawing, parallel projection, no perspective, no vanishing points.
- Keep every line, edge, proportion, position and count from the attached base image exactly.
  Do not add, remove, move or merge any object. Change only the rendering style.
- Thin, even black lines on pure white (#FFFFFF). Two line weights only: outlines medium, inner
  detail thin. Hidden edges omitted.
- Flat light grey fills only: sand surface 15% grey with a very fine stipple, stamp heads and robot
  flange 5% grey, box walls white with black outline. No gradients, no textures beyond the stipple.
- No shadows, no ambient occlusion, no reflections, no lighting effects, no ground plane, no horizon.
- No text, letters, numbers, labels, arrows with text, logos, watermarks, frames or borders.
- No people, hands, tools other than the ones shown, plants or background objects.
- Square image, 2048 x 2048 px, object centred with generous white margin (about 12% on every side).
- Style references: Swiss minimal architectural diagrams, clean exploded axonometrics in a
  monochrome research presentation.
Confirm you understood, then wait for the first drawing.
```

---

## 3. Base images in Rhino (for the person)

**Camera, the same for all ten images**
1. In the Perspective viewport: viewport title → **Set View → Southeast Isometric** (parallel projection).
2. Zoom so the whole box fits with margin. Run `NamedView`, **Save** as `AXON`. Restore `AXON` before every capture.
3. Do not orbit or zoom after restoring. The series only reads as one set if the camera never changes.

**Display and export**
- Display mode **Pen** (white background, black lines) or **Technical**. For the cleanest lines, bake the geometry and run `Make2D` from the `AXON` view instead.
- Export with `ViewCaptureToFile`: width 2048, height 2048, scale 1, transparent background **off**, grid and axes **off**.

**Grasshopper file**
- Use `sand_design_stamping.gh`. It is frozen: you may turn previews on and off and **Bake** for a capture, but **do not save the GH file** afterwards. Bake into a separate Rhino file or layer (`AXON_BASE`).
- The geometry is in box coordinates (origin at the top inside corner of the box, z up, wall top z = 0). Do not move anything for the single images; the overview uses copies (image 10).

---

## 4. The ten images

Each card has: **Capture** (what to show in Rhino), **PASTE TO AI** (the prompt), **Labels** (added later in layout, section 6).

### Image 01: Box (`01 BOX`)
**Capture:** box walls and the sand plane at z −32 only. Add a small x / y / z axis tripod (three lines, 60 mm) at the origin corner. All other previews off.

```
DRAWING 01 of 10: THE BOX.
Attached: the base image. Restyle it in the master style.
Show the open wooden box as a clean outline volume and the flat sand plane inside it with the fine
stipple fill. The three short lines at one top inside corner are the coordinate axes; draw them as
thin black lines with small solid arrowheads, no letters.
Emphasise: the box proportion and the sand plane sitting below the wall top.
Do not add: fabric, stamps, robot, text.
```
**Labels:** `01 Box` · `401 × 599 mm` · `depth 73 mm` · `sand level −32 mm` · `origin, x / y / z`

### Image 02: Shared-vertex pattern (`02 SHARED-VERTEX PATTERN`)
**Capture:** box outline + the pattern outlines from group 02 on the sand plane (hexagons, rhombi, triangles).

```
DRAWING 02 of 10: THE PATTERN.
Attached: the base image. Restyle it in the master style.
On the sand plane lies a flat line pattern on a 40 mm triangle grid: hexagons at one end, rhombi in
the middle, triangles at the other end. Keep every polygon, its count and position exactly.
Draw the pattern lines in medium black, the box in thin black, the sand in the stipple grey.
Give the three shape zones a subtle difference using fill only: hexagons 20% grey, rhombi 10% grey,
triangles white.
Do not add: depth, robot, text.
```
**Labels:** `02 Shared-vertex pattern` · `40 mm triangle grid` · `6 hexagons → 12 rhombi → 46 triangles`

### Image 03: Stamp values (`03 STAMP VALUES`)
**Capture:** the pattern from 02, plus a vertical line at every stamp centre pointing **down** from the sand, length = press depth (12–28 mm). If GH has no such preview, draw them in Rhino from the 64 centres (or ask Claude for a small read-only script that draws them from `data/out_stamps_3.json`).

```
DRAWING 03 of 10: PRESS DEPTH.
Attached: the base image. Restyle it in the master style.
At the centre of every pattern cell a short vertical bar hangs down below the sand plane; the bar
length is the press depth, from short (12 mm) to long (28 mm). Keep every bar's length exactly as
in the base image so the depth gradient stays readable.
Draw the bars as medium black lines ending in a small solid dot. Draw the sand plane as a thin
transparent-looking outline so the bars below it are visible.
Do not add: robot, fabric, text.
```
**Labels:** `03 Stamp values` · `press depth 12–28 mm` · `Motion graph`

### Image 04: Stamp planes + order (`04 STAMP PLANES + OPERATIONS`, `08 PREVIEW` → Stamp order diagram)
**Capture:** the pattern, a small frame (three short axes, z pointing **into** the sand) at every stamp centre, and the order line from the Stamp order diagram, with the order numbers **off**.

```
DRAWING 04 of 10: STAMP FRAMES AND ORDER.
Attached: the base image. Restyle it in the master style.
At every stamp centre sits a tiny three-axis frame; its vertical axis points down into the sand.
A single continuous thin line links the stamps in the order the robot visits them: all hexagons,
then all rhombi, then all triangles.
Draw the frames in thin black with tiny arrowheads, the order line as a thin dashed black line with
a small open circle at its start and a small solid circle at its end.
Do not add: numbers, text, robot.
```
**Labels:** `04 Stamp planes + order` · `z into the sand` · `hexagons → rhombi → triangles` · `start` / `end`

### Image 05: Stamp tools + travel check (`05 STAMP TOOL + TRAVEL CHECK`)
**Capture:** the box, the pattern, and one head model of each shape (hexagon `stamp_1`, rhombus `stamp_5`, triangle `stamp_4`) hovering above one cell of its own zone at its turn (0° / −90° / 60°). Add a thin outline box 23 mm above the wall top for the travel height.

```
DRAWING 05 of 10: HEADS AND CLEARANCE.
Attached: the base image. Restyle it in the master style.
Three 3D-printed stamp heads float above the pattern, each over a cell of its own shape: a hexagonal
head, a rhombus head, a triangular head. Each head is a short solid prism with a flat pressing face.
Keep each head's shape, size and rotation exactly as in the base image.
Above the box a thin flat rectangle shows the travel height the robot keeps above the walls; draw it
as a thin dashed outline.
Heads in 5% grey with medium black outline. Box and pattern thin black.
Do not add: robot arm, text, shadows.
```
**Labels:** `05 Stamp tools + travel check` · `hexagon 0°` · `rhombus −90°` · `triangle 60°` · `travel height +23 mm`

### Image 06: Export JSON (`07 STAMP JOB + EXPORT` → `data/out_stamps_3.json`)
**Capture:** the box outline, and the 64 stamp centres copied to three levels: **travel** (z +23), **hover** (8 mm above the sand, z −24), **work** (pressed depth). Beside the box, a stack of 64 thin flat rectangles (cards, 60 × 40 mm, 2 mm apart) standing for the JSON operations.

```
DRAWING 06 of 10: THE EXPORTED JOB.
Attached: the base image. Restyle it in the master style.
The design is now data. Above and in the box, the stamp points sit on three horizontal levels:
a high travel level, a hover level just above the sand, and the pressed points inside the sand.
Draw each level's points as small solid black dots; draw each level as a very thin outline plane
so the three layers read clearly.
Beside the box stands a neat stack of thin flat cards, one card per stamp operation; draw it as a
crisp stacked block of thin outlined rectangles.
Do not add: text on the cards, code, robot, shadows.
```
**Labels:** `06 Job + export` · `out_stamps_3.json` · `64 operations` · `travel +23 mm` · `hover 8 mm` · `work`

### Image 07: Sender (`send_to_robot_abb.py`)
**Capture:** the card stack from 06, the box, the robot flange with one head at the first hover point, and a thin polyline from the stack to the flange. Add a ghosted copy of the flange and head at the head-change stop (lifted to 150 mm above the wall top, beside the left wall of the box as seen from the robot).

```
DRAWING 07 of 10: THE SENDER.
Attached: the base image. Restyle it in the master style.
A thin continuous line leaves the card stack and runs to the robot flange above the box: the
Python sender streaming the targets to the robot. The flange is a short cylinder with the stamp head
below it.
A second, lighter copy of the flange and head floats high beside the box: the stop where the robot
waits for a manual head change. Draw that copy in very thin grey lines only, as a ghost.
Do not draw the robot arm. Do not add text, code, screens or computers.
```
**Labels:** `07 send_to_robot_abb.py` · `targets streamed to the robot` · `head change: lift 150 mm, wait for "go"`

### Image 08: Robot stamping
**Capture:** box, sand, fabric surface (from `06 FABRIC CONTACT PREVIEW` before pressing, or a flat plane), the flange and head pressed into one cell, and short vertical lines above three or four cells showing the down–up press path.

```
DRAWING 08 of 10: STAMPING.
Attached: the base image. Restyle it in the master style.
The robot flange with a stamp head presses vertically down through a tensioned fabric into the sand.
Draw the fabric as a very thin line surface just above the sand that dips into the pressed cell.
Above a few neighbouring cells, short vertical double-headed lines show the press path down and up.
Flange and head 5% grey with medium outline; fabric thin black; sand stipple grey.
Do not draw the robot arm, people, text or shadows.
```
**Labels:** `08 Robot stamping` · `ABB CRB 1920` · `press 20 mm/s` · `fabric over sand`

### Image 09: Result (`06 FABRIC CONTACT PREVIEW`)
**Capture:** box and the fabric contact preview after all 64 presses (the dented surface), previews of tools and paths off.

```
DRAWING 09 of 10: THE RESULT.
Attached: the base image. Restyle it in the master style.
The finished sand surface under the tensioned fabric: 64 crisp polygonal dents in the hexagon,
rhombus and triangle pattern, deeper or shallower as in the base image.
Draw the surface with thin contour-like lines and the stipple grey; give each dent's sloped faces a
slightly darker flat grey (25%) so the depth reads without shadows.
Do not add: robot, tools, text, shadows.
```
**Labels:** `09 Result` · `64 imprints` · `tensioned fabric` · `depth 12–28 mm`

### Image 10: Exploded overview
**Capture:** copies of the base geometry of images 01–09, stacked from bottom to top in this order, each layer moved up 120 mm from the last, all in the same `AXON` view: 01 box + sand → 02 pattern → 03 depth bars → 04 frames + order → 05 heads → 06 three target levels → 07 flange + line → 08 fabric + press → 09 result at the top. Thin vertical dashed lines at two box corners link the layers. Image size may need 2048 × 3072 (portrait) if the stack is tall.

```
DRAWING 10 of 10: EXPLODED OVERVIEW.
Attached: the base image. Restyle it in the master style.
An exploded axonometric: the same box footprint repeated in nine stacked layers, each layer one step
of the process, from the empty box at the bottom to the finished imprinted surface at the top.
Thin vertical dashed lines at two corners link the layers.
Keep each layer exactly as in the base image, with the same styles used in drawings 01-09.
Do not add: text, numbers, arrows with labels, shadows.
```
**Labels:** one label per layer on the right, aligned on one vertical line: `01 Box` … `09 Result`; on the left, a bracket `Grasshopper` (01–06) and `Python` (07–08).

---

## 5. Running it, per tool

| Tool | Steps | Notes |
|---|---|---|
| **ChatGPT** (image generation with an uploaded image) | Paste sections 1 and 2. For each image: attach `axon_XX_base.png`, paste its block, generate. | If it drifts: "Keep the attached geometry exactly; only fix X". From image 02 on, also attach your finished image 01 and say "match the style of this image". |
| **Gemini** (image editing in the Gemini app) | Same as ChatGPT. | Gemini edits the attached image directly; ask for "the same image, restyled". Re-attach image 01 as the style reference each time. |
| **Stable Diffusion** (ComfyUI or Automatic1111, SDXL model) | ControlNet **Lineart** or **Canny** on the base image, strength 0.85–0.95; optional second ControlNet **Depth**, strength 0.4–0.6. Prompt = section 2 + the image block (shortened). Fixed seed, 30–40 steps, CFG 5–7. | Negative prompt: `perspective, shadow, text, letters, numbers, logo, watermark, colour, gradient, photo, people, extra objects, blurry`. Most exact route, but needs a local install with a GPU. |
| Optional clay variant | D5 Render, Enscape or Twinmotion from the same Rhino model and `AXON` view, white clay material. | Only if a rendered version is wanted; not part of the line series. |

**If the AI keeps changing geometry:** lower its freedom. In ChatGPT or Gemini, say "trace the attached image line for line". In Stable Diffusion, raise the ControlNet strength. As a last resort, use the Rhino `Make2D` drawing itself and only ask the AI for the grey fills.

---

## 6. Board layout and labels (for the person)

- Boards are 16:9 (1500 × 844 at preview size), white. Header: `Sandscape` left, `Group 01` bold centre, date right. Footer: logos, placed in the layout file, never by the AI.
- Caption under the images, centred: a bold title (e.g. `Computational Process`) and two or three lines of plain text.
- Labels: Arial (or Helvetica), black, small (the same size as the existing image captions, about 7–8 pt in print), thin 0.25 pt leader lines ending in a small dot, never crossing the drawing more than needed.
- Suggested boards: one board for images 01–05 (Grasshopper design), one for 06–09 (Python and robot), one full board for image 10.

---

## 7. Check before use

For every image, compare with its base image:
- [ ] Count: the right number of cells, dents or points (64 stamps: 6 hexagons, 12 rhombi, 46 triangles).
- [ ] Box proportion still 401 : 599; the pattern at the same end of the box.
- [ ] Head shapes and turns as in the base image (hexagon 0°, rhombus −90°, triangle 60°).
- [ ] No invented text, numbers, logos or objects; no shadows; no perspective.
- [ ] Same camera, line weights and greys as image 01.
- [ ] Pure white background (place it on a white board to see any off-white edge).

---

## 8. Facts used, and where they come from

| Fact | Value | Source |
|---|---|---|
| Box inside | 401 × 599 mm, 73 mm deep, walls 26 mm | `data/settings.json` (`box`) |
| Sand level | z −32 (wall top z = 0) | `data/out_stamps_3.json` (frames) |
| Pattern | 40 mm triangle grid, 6 hexagons → 12 rhombi → 46 triangles = 64 Press | `out_stamps_3.json` (`fabric_stamp`, operations) |
| Pattern area | x 50–350 mm, y 42–250 mm | `out_stamps_3.json` (stamp centres) |
| Press depth | 12.1–27.9 mm | `out_stamps_3.json` (`params.depth`) |
| Travel height | z +23 mm | `out_stamps_3.json` (`travel_z`) |
| Hover | 8 mm above the sand | `src/sand_operation_abb.py` (`HOVER`) |
| Head change | lift to 150 mm above the wall top, joint pose [135, 10, 10, 0, −20, 0], wait for `go` | `data/settings.json` (`swap_z`, `swap_joints`), `progress_debrief.md` 2.5 |
| Head turns | hexagon 0°, rhombus −90°, triangle 60° | `progress_debrief.md` 2.2 |
| Robot | ABB PoWa CRB 1920-20/1.67; press 20 mm/s | `progress_debrief.md` 1 (8–9 Dec) |
