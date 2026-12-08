import compas_rrc as rrc
import numpy as np
from compas.geometry import Frame

NAMESPACE = "/rob1"

if __name__ == "__main__":
    ros = rrc.RosClient()
    ros.run()

    rob = rrc.AbbClient(ros, NAMESPACE)
    print("RRC connected")

    # set tool and wobj
    rob.send_and_wait(rrc.SetTool("tool0"))
    rob.send_and_wait(rrc.SetWorkObject("wobj0"))
    rob.send_and_wait(rrc.SetAcceleration(25, 25))

    # get current robot position
    frame, _ = rob.send_and_wait(rrc.GetRobtarget())

    # move through the scan path
    for i, x in enumerate(np.linspace(0, 300, 10)):
        for y in np.linspace(0, 300, 10) if i % 2 == 0 else np.linspace(300, 0, 10):
            robt = Frame(
                [frame.point.x + x, frame.point.y + y, frame.point.z],
                frame.xaxis,
                frame.yaxis,
            )
            rob.send(rrc.MoveToFrame(robt, speed=50, zone=rrc.Zone.Z20))

    ros.close()
    ros.terminate()
