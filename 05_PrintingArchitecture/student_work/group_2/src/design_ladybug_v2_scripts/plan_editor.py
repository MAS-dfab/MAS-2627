# Archived from design_ladybug_v2.gh on 2027-01-02, component 'plan_editor' (103cb71c-e07d-4b9c-945b-8601b8b71e65)
"""
PLAN EDITOR. Reads the plan file, sets the wall heights from the sliders and writes data/room_spec_live.json, which every
other component reads. Edit zones and wall positions in the plan file, never in the live file: it is overwritten.
Heights in mm from the floor, at most the soffit: a wall at the soffit meets the ceiling. Which slider sets a wall:
  h_booth_divider_mm  a booth wall with a booth on both sides
  h_meeting_mm, h_booths_mm, h_model_mm, h_desk_screen_mm  by the wall's name;  h_other_mm  every other wall
A full or glass wall under the soffit no longer closes its room: acoustics then joins the two spaces.
Keep the outputs: spec_file (name of the live file), report.
"""

import os
import json

folder = os.path.join(os.path.dirname(ghenv.Component.OnPingDocument().FilePath), "data")
with open(plan_file if os.path.isabs(plan_file) else os.path.join(folder, plan_file), encoding="utf-8") as f:
    spec = json.load(f)
booths = [z["rect"] for z in spec["zones"] if "booth" in z["name"]]
heights = {"meeting": h_meeting_mm, "booths": h_booths_mm, "model": h_model_mm, "desk_screen": h_desk_screen_mm}


def in_booth(x, y):
    return any(r[0] < x < r[2] and r[1] < y < r[3] for r in booths)


lines = []
for p in spec["partitions"]:
    (xa, ya), (xb, yb) = p["from"], p["to"]
    length = ((xb - xa) ** 2 + (yb - ya) ** 2) ** 0.5
    mx, my, nx, ny = (xa + xb) / 2, (ya + yb) / 2, -(yb - ya) / length * 300, (xb - xa) / length * 300
    divider = in_booth(mx + nx, my + ny) and in_booth(mx - nx, my - ny)
    if divider:
        p["name"] = "booth_divider"
    p["height"] = min(h_booth_divider_mm if divider else heights.get(p["name"], h_other_mm), soffit_mm)
    lines.append(
        f"{p['name']}: {p['type']}, {length / 1000:.1f} m long, {p['height']:.0f} mm"
        + (" (meets the ceiling)" if p["height"] >= soffit_mm else "")
    )
text = json.dumps(spec, indent=1)
path = os.path.join(folder, "room_spec_live.json")
if not os.path.isfile(path) or open(path, encoding="utf-8").read() != text:
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
spec_file = "room_spec_live.json"
report = f"{os.path.basename(plan_file)} -> {spec_file}\n" + "\n".join(lines)
ghenv.Component.Message = os.path.splitext(os.path.basename(plan_file))[0]
