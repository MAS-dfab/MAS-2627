import compas_rrc as rrc
from compas.geometry import Frame

# Move the TCP of t_MAS_Shovel_4 to a safe height above the origin of ob_MAS_sandbox.
# Units: mm, mm/s

TOOL = 't_MAS_Sticks'
WOBJ = 'ob_MAS_sandbox'

SAFE_HEIGHT = 100   # [mm] above the work object origin (wobj z-axis)
SPEED = 50          # [mm/s]

# Joint values used to leave the home position: axis 5 = 0 is a wrist singularity
START_JOINTS = [0, 0, 0, 0, 30, 0]

if __name__ == '__main__':

    # Create Ros Client
    ros = rrc.RosClient()
    ros.run()

    # Create ABB Client
    abb = rrc.AbbClient(ros, '/rob1')
    print('Connected.')

    # Set tool and work object (defined in MAS_SAND4 on the controller)
    abb.send(rrc.SetTool(TOOL))
    abb.send(rrc.SetWorkObject(WOBJ))

    # 1. Leave the wrist singularity with a joint move
    done = abb.send_and_wait(rrc.MoveToJoints(START_JOINTS, [], 100, rrc.Zone.FINE))
    print('Start joints reached = ', done)

    # 2. Move above the work object origin, tool z-axis pointing down
    #    xaxis x yaxis = (1,0,0) x (0,-1,0) = (0,0,-1)
    #    [ ] ToDo: rotate xaxis/yaxis if the shovel should face another direction
    target = Frame([0, 0, SAFE_HEIGHT], [1, 0, 0], [0, -1, 0])
    print('Target (in wobj) = ', target)

    done = abb.send_and_wait(rrc.MoveToFrame(target, SPEED, rrc.Zone.FINE, rrc.Motion.JOINT))
    print('Feedback = ', done)

    # Read back where the TCP actually is
    frame = abb.send_and_wait(rrc.GetFrame())
    print('Current frame (in wobj) = ', frame)

    # End of Code
    print('Finished')

    # Close client
    ros.close()
    ros.terminate()
