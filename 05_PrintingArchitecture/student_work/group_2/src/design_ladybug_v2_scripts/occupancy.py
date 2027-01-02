# Archived from design_ladybug_v2.gh on 2027-01-02, component 'occupancy' (b7832b65-94c4-4ee7-8421-6bb5aadf55de)
"""
OCCUPANCY + DAYLIGHT HOURS (Stage 3). Two 8760-hour schedules of 0 / 1 from the EPW:
- occupancy: weekdays (or every day) from start_hour to end_hour; used for sDA, UDI and glare.
- daylight_hours: the 4380 hours with the most global horizontal illuminance (EN 17037: "the half of
  the year with the largest quantity of daylight"); used for the EN 17037 levels.
Value i is the hour that starts at i % 24 o'clock on day i // 24, the same as Honeybee's default schedule.
"""

# ===== Read the EPW: first weekday from the DATA PERIODS line, illuminance from column 17 (lux) =====
with open(epw_file, encoding="utf-8", errors="ignore") as f:
    lines = f.read().splitlines()
day_names = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"]
first_day = day_names.index(lines[7].split(",")[4].strip())
ghi_lux = [float(line.split(",")[16]) for line in lines[8 : 8 + 8760]]

# ===== Occupancy: weekday check per day (0 = Sunday), hours start_hour <= h < end_hour =====
occupancy = []
for i in range(8760):
    day = (first_day + i // 24) % 7
    open_day = (not weekdays_only) or 1 <= day <= 5
    occupancy.append(1 if open_day and start_hour <= i % 24 < end_hour else 0)

# ===== EN 17037 daylight hours: the brightest half of the year =====
brightest = sorted(range(8760), key=lambda i: -ghi_lux[i])[:4380]
daylight_hours = [0] * 8760
for i in brightest:
    daylight_hours[i] = 1

occupied = sum(occupancy)
report = (
    f"EPW starts on {day_names[first_day]} | occupancy {'weekdays' if weekdays_only else 'all days'} "
    f"{start_hour:.0f}-{end_hour:.0f} h: {occupied} occupied hours\n"
    f"EN 17037 daylight hours: {sum(daylight_hours)} (lowest included {ghi_lux[brightest[-1]]:.0f} lux)"
)
ghenv.Component.Message = f"{occupied} occupied h | {sum(daylight_hours)} daylight h"
