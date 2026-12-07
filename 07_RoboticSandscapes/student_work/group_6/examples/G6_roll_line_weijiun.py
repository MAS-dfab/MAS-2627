import math
import os
import sys

from compas.geometry import Frame
from compas.geometry import Point
from compas.geometry import Vector

import compas_urc as urc

# One straight line with the roller tool: down to the sand, roll along a line, up again.
# The line is set in the sand-box frame of the right compartment (same box frame as G6_send_test_weijiun.py),
# the heights come from the calibrated sand surface. It prints every target and waits for Enter before anything moves.
# First run with LIFT = 50 (the roller stays 5 cm above the sand), check height and roller direction, then LIFT = 0.
# Run:  & "C:\ProgramData\miniconda3\envs\mas26_t1\python.exe" G6_roll_line_weijiun.py

IP_ADDRESS = "169.254.10.10"
SPEED = 20.0          # mm/s
ACCEL = 100.0         # mm/s2

# roller tool, TCP = bottom of the roller, in the middle of its width, in flange coordinates (mm)
ROLLER_TCP_Z = 120.0  # mm, flange face to the bottom of the roller - MEASURE THIS (placeholder)
ROLLER_TURN_DEG = -45.0 # degrees about the flange z-axis: 0 = the axle along flange y (rolls along flange x), 90 = turned

# box frame (robot base, mm): the measured wobj in G6_config.json (read in main)
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from G6_config_weijiun import load_config, wobj_frame
SAND_Z = -55.0        # mm, sand surface in the box frame (calibrated 2026-12-01: 55 mm below the box top)

# the line in the box frame (x, y in mm): right compartment is x 327..600, y 0..400
LINE_START = [463.5, 325.0]   # middle of the compartment, near y = 400
LINE_END = [463.5, 75.0]      # 250 mm along -y (the long side of the compartment)
PRESS = 0.0           # mm, how far the roller goes below the sand surface
LIFT = -10.0           # mm, test lift above the sand (0 = roll on the sand)
SAFE_HEIGHT = 50.0    # mm, approach and leave this much above the line


def box_point(wobj, x, y, z):
    # a point in the box frame -> robot base
    return wobj.to_world_coordinates(Point(x, y, z))


def main():
    config = load_config()
    wobj = wobj_frame(config)      # measured wobj from G6_config.json
    print("wobj from G6_config.json:", wobj)
    z_line = SAND_Z - PRESS + LIFT
    start = box_point(wobj, LINE_START[0], LINE_START[1], z_line)
    end = box_point(wobj, LINE_END[0], LINE_END[1], z_line)

    # TCP frame on the line: x-axis = rolling direction, z-axis down into the sand
    direction = Vector(*(end - start)).unitized()
    down = Vector(0, 0, -1)
    yaxis = down.cross(direction)
    lift = Vector(0, 0, SAFE_HEIGHT)
    targets = [
        Frame(start + lift, direction, yaxis),   # above the start
        Frame(start, direction, yaxis),          # down to the sand
        Frame(end, direction, yaxis),            # roll along the line
        Frame(end + lift, direction, yaxis),     # up again
    ]
    tcp = Frame([0, 0, ROLLER_TCP_Z], [1, 0, 0], [0, 1, 0]).rotated(math.radians(ROLLER_TURN_DEG), [0, 0, 1], [0, 0, 0])

    print("roller TCP z {:.0f} mm, turn {:.0f} deg, press {:.0f} mm, lift {:.0f} mm".format(ROLLER_TCP_Z, ROLLER_TURN_DEG, PRESS, LIFT))
    for name, frame in zip(["above start", "start", "end", "above end"], targets):
        print("  {:<12} {}".format(name, [round(v, 1) for v in frame.point]))
    print("line length {:.0f} mm, lowest z {:.1f} mm (sand surface z {:.1f} mm)".format(
        start.distance_to_point(end), z_line + wobj.point.z, SAND_Z + wobj.point.z))

    ur = urc.URClient(config["robot_ip"], frequency=125)
    ur.connect()
    try:
        input("Hand on the E-stop. Press Enter to send, Ctrl+C to stop ")
        ur.send(urc.SetTool(urc.Tool(tcp, name="roller")))
        for frame in targets:
            ur.send(urc.MoveToFrame(frame, SPEED, ACCEL, 0.0, urc.Motion.LINEAR))

        # wait in 1 s steps: a wait without timeout cannot be stopped with Ctrl+C on Windows
        while True:
            try:
                ur.wait_all(timeout=1.0)
                break
            except urc.TimeoutException:
                print("{:.0f}%".format(100.0 * ur.executed / ur.counter))
        print("line done")
        ur.close()
    except KeyboardInterrupt:
        ur.abort()
        print("aborted")


if __name__ == "__main__":
    main()
