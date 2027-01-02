# Archived from design_ladybug_v2.gh on 2027-01-02, component 'daylight_elements' (7b69a4f8-3046-4aca-a06c-7b120748202f)
"""
DAYLIGHT ELEMENTS (Stage 7d). Hands the merged landscape (ceiling and walls) to the Honeybee model as clear PETG.
send_elements ON : the landscape goes to HB Shade; the flat design partitions it replaces are left out. Plaster walls
                   behind a lining stay in the model as they are.
send_elements OFF: no PETG, the flat design partitions go back in, so the model is the bare room.
The landscape is made of closed trays: tray_sheets sheets (face + back plate) close together, modelled as one surface,
the face, with the transmittance and reflectance of the whole stack (reflections between the sheets included):
  T12 = T1 T2 / (1 - R1 R2),  R12 = R1 + T1^2 R2 / (1 - R1 R2);  light stays unscattered only if no sheet scatters it.
petg_T / petg_R: transmittance and reflectance of one printed sheet; petg_diffuse: scattered share of the transmitted
light. Values are from the literature, not measured. Perforation (about 2 %) and light fittings are not modelled.
Quads are split into triangles, because folded quads are not flat. Run with 10 light bounces or more (-ab 10): light
through the ceiling to the soffit and back is lost with fewer.
Keep the outputs: elements, partitions, model_name, c_ref / c_diff / c_spec (for HB Translucent Modifier: reflected,
transmitted diffuse, transmitted straight), report.
"""

import Rhino.Geometry as rg

if petg_T + petg_R >= 1:
    raise ValueError(f"petg_T + petg_R = {petg_T + petg_R:.2f}: must be under 1")
t, r = petg_T, petg_R
for _ in range(int(tray_sheets) - 1):
    k = 1 - r * petg_R
    t, r = t * petg_T / k, r + t * t * petg_R / k
scattered = 1 - (1 - petg_diffuse) ** int(tray_sheets)
c_ref, c_diff, c_spec = r, t * scattered, t * (1 - scattered)

elements = landscape.DuplicateMesh() if send_elements and landscape else []
if elements:
    elements.Faces.ConvertQuadsToTriangles()
partitions = [] if elements else part_design
model_name = "office_v2_petg" if elements else "office_v2_bare"
report = "\n".join([
    f"elements {'ON: PETG ceiling and walls' if elements else 'OFF: bare room'} | model {model_name}",
    f"tray of {int(tray_sheets)} sheets: T {t:.3f}, R {r:.3f}, scattered {scattered:.0%}",
    # the area is here so that a changed shape marks the cached results STALE
    (
        f"{elements.Faces.Count} triangles, {rg.AreaMassProperties.Compute(elements).Area / 1e6:.4f} m2"
        if elements
        else "no triangles"
    ),
])
ghenv.Component.Message = "PETG on" if elements else "bare room"
