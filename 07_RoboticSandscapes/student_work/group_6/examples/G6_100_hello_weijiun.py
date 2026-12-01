import math

import compas_urc as urc

# First connection test: connect, read where the robot is, disconnect. Nothing moves.
# Run in the conda env with compas_urc:  python G6_100_hello_weijiun.py
# The robot must be in Remote control mode (pendant, top right). connect() uploads the compas_urc driver.

IP_ADDRESS = "169.254.10.10"  # pendant: Settings > System > Network


if __name__ == "__main__":
    ur = urc.URClient(IP_ADDRESS)
    ur.connect()
    print("Connected to controller {}.{}".format(*ur.controller_version[:2]))

    try:
        # immediate = read the live robot state, no waiting in the queue
        joints = ur.send(urc.GetJoints(immediate=True)).result()
        frame = ur.send(urc.GetFrame(immediate=True)).result()
        print("joints (deg):", [round(math.degrees(j), 2) for j in joints])
        print("TCP point (mm, robot base):", frame.point)
        print("TCP x-axis:", frame.xaxis)
        print("TCP y-axis:", frame.yaxis)
        ur.close()
        print("done, compare the joints with the pendant (Move tab)")

    except KeyboardInterrupt:
        ur.abort()
        print("aborted")
