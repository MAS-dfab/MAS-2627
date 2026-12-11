# Stand-in for compas_rrc: records every command, tracks the flange so GetFrame returns the current TCP pose in the active work object
from compas.geometry import Frame, Transformation

LOG = []
TOOLS = {}            # name -> Frame (tool data), filled by the runner
WOBJS = {}            # name -> Frame (work object in the robot base), filled by the runner
STATE = {"tool": None, "wobj": None, "flange": Frame([200, 300, 300], [1, 0, 0], [0, -1, 0]), "joints": [0.0] * 6}


class TimeoutException(Exception):
    pass

class Zone:
    FINE, Z0, Z1, Z5, Z10, Z15, Z20, Z30, Z40, Z50, Z60, Z80, Z100 = -1, 0, 1, 5, 10, 15, 20, 30, 40, 50, 60, 80, 100

class Motion:
    JOINT, LINEAR = "J", "L"

class FeedbackLevel:
    NONE, DONE = 0, 1

class _Instr:
    def __init__(self, *args, **kwargs):
        self.args, self.kwargs = args, kwargs

class SetTool(_Instr): pass
class SetWorkObject(_Instr): pass
class SetAcceleration(_Instr): pass
class SetMaxSpeed(_Instr): pass
class MoveToFrame(_Instr): pass
class GetFrame(_Instr): pass
class Debug(_Instr): pass
class MoveToJoints(_Instr): pass
class GetJoints(_Instr): pass
class SetGroup(_Instr): pass

class RobotJoints:
    def __init__(self, *values):
        self.values = list(values)

class ExternalAxes(RobotJoints): pass

class _Future:
    done = True

    def __init__(self, value=None):
        self.value = value

    def result(self, timeout=None):
        return self.value

def _frames():
    # active tool and work object (unknown names = tool0 / wobj0)
    return TOOLS.get(STATE["tool"], Frame.worldXY()), WOBJS.get(STATE["wobj"], Frame.worldXY())

def _tcp():
    tool, wobj = _frames()
    return Frame.from_transformation(Transformation.from_frame(wobj).inverse() * Transformation.from_frame(STATE["flange"]) * Transformation.from_frame(tool))

def _rejected(instr):
    # the ROS bridge drops a message whose feedback level does not fit in 0..255 (field width uint8), so the robot never answers
    inner = [instr] + [a for a in instr.args if isinstance(a, _Instr)]
    levels = [i.kwargs.get("feedback_level", i.args[-1] if isinstance(i, MoveToFrame) and len(i.args) > 4 else 0) for i in inner]
    return any(not 0 <= int(level) <= 255 for level in levels)


class RosClient:
    def run(self): LOG.append(("connect",))
    def close(self): pass
    def terminate(self): pass


class AbbClient:
    def __init__(self, ros, namespace): pass

    def send(self, instr):
        name = type(instr).__name__
        if _rejected(instr):
            LOG.append(("rejected by the ROS bridge", name))
            return _Future()
        if name == "SetTool":
            STATE["tool"] = instr.args[0]
        if name == "SetWorkObject":
            STATE["wobj"] = instr.args[0]
        if name == "MoveToFrame":
            # target in the active work object -> flange in the robot base
            frame = instr.args[0]
            tool, wobj = _frames()
            STATE["flange"] = Frame.from_transformation(Transformation.from_frame(wobj) * Transformation.from_frame(frame) * Transformation.from_frame(tool).inverse())
            LOG.append(("move", STATE["tool"], list(frame.point), list(frame.xaxis), instr.args[1], instr.args[2], instr.args[3]))
        elif name == "MoveToJoints":
            # no kinematics here: the joints are only recorded (the sender comes back to where it left, so the flange stays)
            STATE["joints"] = list(instr.args[0].values)
            LOG.append(("joints", STATE["joints"], instr.args[2], instr.args[3]))
        elif name == "SetGroup" and not 0 <= instr.args[1] <= 8388608:
            # RAPID passes the value as a num: SetGO stops the program above 2^23 ("illegal value")
            LOG.append(("RAPID error", name, instr.args))
        else:
            LOG.append((name, instr.args))
        return _Future()

    def send_and_wait(self, instr, timeout=None):
        if _rejected(instr):
            LOG.append(("rejected by the ROS bridge", type(instr).__name__))
            raise TimeoutException("no reply")
        if isinstance(instr, GetFrame):
            return _tcp()
        if isinstance(instr, GetJoints):
            return RobotJoints(*STATE["joints"]), ExternalAxes()
        if isinstance(instr, Debug):
            inner = instr.args[0]
            f = TOOLS.get(inner.args[0], Frame.worldXY())
            return {"float_values": list(f.point) + list(f.quaternion)}
        return self.send(instr).result()
