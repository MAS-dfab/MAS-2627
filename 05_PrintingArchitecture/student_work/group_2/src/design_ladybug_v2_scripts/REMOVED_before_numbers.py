# Archived from design_ladybug_v2.gh on 2026-12-24, component 'before_numbers' (9936892c-6bdf-44d1-bd06-1c69deb32797) - removed from the canvas (superseded / original placeholder)
"""
Before numbers (flat surface): total and area-weighted mean radiation per season.
mean = total / area, so it stays correct later when facets have different sizes.
"""
area_m2 = srf.GetArea() / 1e6  # mm2 -> m2

mean_s = total_s / area_m2
mean_w = total_w / area_m2

report = (
    f"FLAT SURFACE (before), area {area_m2:.1f} m2\n"
    f"summer: {total_s:,.0f} kWh | mean {mean_s:.0f} kWh/m2 | max point {max(results_s):.0f}\n"
    f"winter: {total_w:,.0f} kWh | mean {mean_w:.0f} kWh/m2 | max point {max(results_w):.0f}\n"
    f"winter / summer = {total_w / total_s:.2f}"
)
ghenv.Component.Message = f"S {mean_s:.0f} | W {mean_w:.0f} kWh/m2"
