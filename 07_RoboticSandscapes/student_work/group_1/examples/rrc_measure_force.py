import time

import compas_rrc as rrc

# Prints the force the robot feels. The robot does not move.

MEASURE_TIME = 30.0     # s
INTERVAL = 0.1          # s between readings
CONTROLLER = rrc.ExecutionLevel.CONTROLLER

latest = {}             # the newest reading, and when it arrived



# MEASURE_TIME = 10.0     # s
# INTERVAL = 0.1          # s between readings
# CONTROLLER = rrc.ExecutionLevel.CONTROLLER

# latest = {}             # the newest reading, and when it arrived


def on_force(reply):
    latest["force"] = reply["float_values"][:3]     # Fx, Fy, Fz in N, along the robot's world axes
    latest["time"] = time.time()

def read_force():
    if time.time() - latest.get("time", 0) > 1.0:
        raise SystemExit("no force readings: see the event log on the pendant")
    return latest["force"]

if __name__ == "__main__":
    ros = rrc.RosClient()
    try:
        ros.run()
        abb = rrc.AbbClient(ros, "/rob1")
        start = rrc.CustomInstruction("r_RRC_GetForceStart", [], [INTERVAL, 0], execution_level=CONTROLLER)
        abb.send_and_subscribe(rrc.Debug(start), on_force)
        time.sleep(2.0)
        zero = read_force()     # touching nothing: this removes the weight of the tool
        t0 = time.time()
        while time.time() - t0 < MEASURE_TIME:
            fx, fy, fz = [new - old for new, old in zip(read_force(), zero)]
            print(f"{time.time() - t0:5.1f} s   Fx {fx:6.1f}   Fy {fy:6.1f}   Fz {fz:6.1f} N")
            time.sleep(INTERVAL)
    finally:
        if ros.is_connected:
            abb.send(rrc.CustomInstruction("r_RRC_CyJobEnd", execution_level=CONTROLLER))
            time.sleep(0.5)
        ros.close()
        ros.terminate()