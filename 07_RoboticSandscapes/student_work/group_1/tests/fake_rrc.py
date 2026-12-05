# Stand-in for compas_rrc: records every command, tracks the flange so GetFrame returns the current TCP pose
from compas.geometry import Frame, Transformation

LOG = []
TOOLS = {}            # name -> Frame (tool data), filled by the runner
STATE = {"tool": None, "flange": Frame([200, 300, 300], [1, 0, 0], [0, -1, 0])}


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


class _Future:
    done = True

    def __init__(self, value=None):
        self.value = value

    def result(self, timeout=None):
        return self.value


def _tcp():
    tool = TOOLS.get(STATE["tool"], Frame.worldXY())
    return Frame.from_transformation(Transformation.from_frame(STATE["flange"]) * Transformation.from_frame(tool))


class RosClient:
    def run(self): LOG.append(("connect",))
    def close(self): pass
    def terminate(self): pass


class AbbClient:
    def __init__(self, ros, namespace): pass

    def send(self, instr):
        name = type(instr).__name__
        if name == "SetTool":
            STATE["tool"] = instr.args[0]
        if name == "MoveToFrame":
            frame = instr.args[0]
            tool = TOOLS.get(STATE["tool"], Frame.worldXY())
            STATE["flange"] = Frame.from_transformation(Transformation.from_frame(frame) * Transformation.from_frame(tool).inverse())
            LOG.append(("move", STATE["tool"], list(frame.point), list(frame.xaxis), instr.args[1], instr.args[2], instr.args[3]))
        else:
            LOG.append((name, instr.args))
        return _Future()

    def send_and_wait(self, instr, timeout=None):
        if isinstance(instr, GetFrame):
            return _tcp()
        if isinstance(instr, Debug):
            inner = instr.args[0]
            name = inner.args[0]
            f = TOOLS.get(name, Frame.worldXY())
            return {"float_values": list(f.point) + list(f.quaternion)}
        return self.send(instr).result()
