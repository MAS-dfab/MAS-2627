import logging
import os
import time

import compas_rrc as rrc
import numpy as np
import roslibpy
from compas.geometry import Frame


def remap(value, in_min, in_max, out_min, out_max):
    value = max(in_min, min(value, in_max))
    if in_max == in_min:
        return out_min
    ratio = (value - in_min) / (in_max - in_min)
    return out_min + ratio * (out_max - out_min)


NAMESPACE = "/rob1"
CYCLE_TIME = 0.1
OUTPUT_FILE = os.path.join(
    os.path.dirname(os.path.abspath(__file__)),
    f"scan_{time.strftime('%Y%m%d_%H%M%S')}.txt",
)

P1 = (-30.56, 1219.47, 919.20)
P2 = (-278.19, 999.72, 919.20)

if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(message)s",
        filename=OUTPUT_FILE,
    )
    logger = logging.getLogger(__name__)

    ros = rrc.RosClient()
    ros.run()

    rob = rrc.AbbClient(ros, NAMESPACE)

    # Raw subscription to every reply the driver receives on the send port (30201)
    def callback(msg):
        # Cyclic readings carry the job name; skip all other replies
        if msg["instruction"] == "r_RRC_FlyByScan":
            height = remap(msg["float_values"][-1], 12, 4086, 50, 350)
            pos = msg["float_values"][:3]
            q = msg["float_values"][3:7]
            pos[2] -= height
            frame = Frame.from_quaternion(q, point=pos)

            logger.info(
                f"{frame.point.x},{frame.point.y},{frame.point.z},{frame.xaxis.x},{frame.xaxis.y},{frame.xaxis.z},{frame.yaxis.x},{frame.yaxis.y},{frame.yaxis.z}"
            )

    feedback = roslibpy.Topic(
        ros, NAMESPACE + "/robot_response", "compas_rrc_driver/RobotMessage"
    )
    feedback.subscribe(callback)

    # Start the force cyclic job in T_CTRL (V1 = cycle time, V2 = frame)
    start = rrc.CustomInstruction(
        "r_RRC_InitScanCycle",
        string_values=[
            "r_RRC_FlyByScan",
        ],
        float_values=[CYCLE_TIME],
        feedback_level=rrc.FeedbackLevel.DONE,
        execution_level=rrc.ExecutionLevel.CONTROLLER,
    )
    rob.send_and_wait(start)
    print("Force stream started, Ctrl+C to stop")

    # set tool and wobj
    rob.send_and_wait(rrc.SetTool("tool0"))
    rob.send_and_wait(rrc.SetWorkObject("wobj0"))
    rob.send_and_wait(rrc.SetAcceleration(25, 25))

    # get current robot position
    frame, _ = rob.send_and_wait(rrc.GetRobtarget())

    # move through the scan path
    for i, x in enumerate(np.linspace(P1[0], P2[0], 50)):
        if i % 2 == 0:
            y_range = np.linspace(P1[1], P2[1], 10)
        else:
            y_range = np.linspace(P2[1], P1[1], 10)
        for y in y_range:
            robt = Frame([x, y, P1[2]], frame.xaxis, frame.yaxis)
            rob.send(rrc.MoveToFrame(robt, speed=50, zone=rrc.Zone.Z20))

    # Stop the cyclic job
    stop = rrc.CustomInstruction(
        "r_RRC_CyJobEnd",
        feedback_level=rrc.FeedbackLevel.DONE,
        execution_level=rrc.ExecutionLevel.CONTROLLER,
    )
    rob.send_and_wait(stop)

    feedback.unsubscribe()

    ros.close()
    ros.terminate()
