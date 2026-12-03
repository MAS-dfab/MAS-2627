import time

from compas.geometry import Frame
from compas.geometry import Point

import compas_urc as urc

IP_ADDRESS = "169.168.10.10"  

START = Point(822, -39, -334)  # Example location

FORCE = 1.0         # N, how hard force mode pushes down
SPEED_LIMIT = 3.0   # mm/s, how fast it may move down to reach the force
SPEED = 20.0         # mm/s, for the moves to and back up to START
ACCEL = 20.0        # mm/s2

PROBE_THRESHOLD = 0.8   # stop when Fz reaches this share of FORCE (force mode slows down close to FORCE): 20 N
MAX_PROBE_TIME = 3.0    # s, stop probing after this time even without contact


if __name__ == "__main__":
    ur = urc.URClient(IP_ADDRESS)
    ur.connect()
    print("Connected to controller {}.{}".format(*ur.controller_version[:2]))

    try:
        probe_start = Frame(START, [1, 0, 0], [0, -1, 0])  # fixed point, the tool keeps its orientation
        print("Probe start at", probe_start.point)

        # probe: force mode until the tool touches. The robot waits at WaitForResume
        # with force mode on; the PC calls resume() as soon as Fz is high enough (or too much time passed)
        print("Probing until Fz reaches {:.0f} N".format(PROBE_THRESHOLD * FORCE))
        TCP = Frame(Point(1.55, 57.17, 121.51), [1, 0, 0], [0, 0.707, -0.707])  # Compaction/Traction from config.json
        ur.send(urc.SetTool(urc.Tool(TCP, name="Compaction")))
        ur.send(urc.MoveToFrame(probe_start, SPEED, ACCEL))
        ur.send(urc.ZeroForceSensor())      # standing still, touching nothing
        ur.send(urc.ForceMode(Frame(probe_start.point, [1, 0, 0], [0, 1, 0]), "z", -FORCE, SPEED_LIMIT))
        ur.send(urc.WaitForResume())        # the robot keeps going down until the PC says go on
        ur.send(urc.EndForceMode())
        ur.send(urc.MoveToFrame(probe_start, SPEED, ACCEL))  # back up

        while not ur.waiting:               # wait until force mode is on and the robot waits at WaitForResume
            time.sleep(0.01)
        t0 = time.time()
        touched = False
        while time.time() - t0 < MAX_PROBE_TIME:
            force = ur.send(urc.GetForce(immediate=True)).result()
            if force[2] >= PROBE_THRESHOLD * FORCE:   # the surface pushes back up: +Fz
                touched = True
                break
            time.sleep(0.01)
        elapsed = time.time() - t0
        contact = ur.send(urc.GetFrame(immediate=True)).result()
        ur.resume()                         # end force mode, go back up
        ur.wait_all()

        if touched:
            print("Touched after {:.2f} s at height {:.1f} mm ({:.1f} mm below the probe start), Fz {:.1f} N".format(
                elapsed, contact.point.z, probe_start.point.z - contact.point.z, force[2]))
        else:
            print("Nothing touched within {:.0f} s (went down to {:.1f} mm)".format(MAX_PROBE_TIME, contact.point.z))
        ur.close()
        print("done")

    except KeyboardInterrupt:
        ur.abort()
        print("aborted")
