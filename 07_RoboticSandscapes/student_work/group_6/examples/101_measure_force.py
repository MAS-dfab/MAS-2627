# region ===== IMPORTS =====
import time
import compas_urc as urc

# endregion

# region ===== PARAMETERS =====
IP_ADDRESS = "169.254.10.10"

MEASURE_TIME = 10.0  # s
INTERVAL = 0.1       # s between readings

# endregion

# region ===== MAIN =====
if __name__ == "__main__":
    ur = urc.URClient(IP_ADDRESS)
    ur.connect()
    print("Connected to controller {}.{}".format(*ur.controller_version[:2]))

    try:
        # zero the sensor while the tool touches nothing, so the tool weight is not counted
        ur.send_and_wait(urc.ZeroForceSensor())

        # read the live force (immediate = from the robot state, no waiting in the queue)
        print("Measuring the force for {:.0f} s".format(MEASURE_TIME))
        t0 = time.time()

        while time.time() - t0 < MEASURE_TIME:
            fx, fy, fz, tx, ty, tz = ur.send(urc.GetForce(immediate=True)).result()
            size = (fx * fx + fy * fy + fz * fz) ** 0.5
            print("{:5.1f} s   Fx {:6.1f}  Fy {:6.1f}  Fz {:6.1f} N   |F| {:5.1f} N".format(time.time() - t0, fx, fy, fz, size))
            time.sleep(INTERVAL)

        ur.close()
        print("done")

    except KeyboardInterrupt:
        ur.abort()
        print("aborted")

# endregion
