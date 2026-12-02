"""RRC 2.0 position adapter. No imports or connections at module import time.

The caller must pass the execution gate. This adapter is not a safety controller.
"""
import math


def _frame_data(frame):
    return [list(frame.point), list(frame.xaxis), list(frame.yaxis)]


def _distance(a, b):
    return math.sqrt(sum((x - y) ** 2 for x, y in zip(a, b)))


def _check_current(current, target, limits, require_start=False):
    if len(current) != 3 or any(len(part) != 3 for part in current):
        raise ValueError("Invalid controller frame shape; no further commands allowed.")
    values = [value for part in current for value in part]
    if len(values) != 9 or not all(math.isfinite(x) for x in values):
        raise ValueError("Invalid controller frame feedback; no further commands allowed.")
    if any(abs(_distance(axis, [0, 0, 0]) - 1) > 1e-6 for axis in current[1:]):
        raise ValueError("Controller frame axes must be unit length.")
    if abs(sum(a * b for a, b in zip(current[1], current[2]))) > 1e-6:
        raise ValueError("Controller frame axes must be orthogonal.")
    point = current[0]
    if any(v < lo or v > hi for v, lo, hi in zip(point, limits["workspace_min_mm"], limits["workspace_max_mm"])):
        raise ValueError("Current TCP is outside configured review bounds; no automatic approach.")
    gap = _distance(point, target[0])
    if gap > limits["max_step_mm"]:
        raise ValueError("Current-to-next target exceeds max_step_mm; no automatic approach.")
    if require_start:
        # This kit intentionally does not generate an unverified home/approach move.
        if gap > 1.0:
            raise ValueError("Jog to the reviewed FIRST target first (within 1 mm); no approach move was sent.")
        for actual, expected in zip(current[1:], target[1:]):
            dot = sum(a * b for a, b in zip(actual, expected))
            if dot < math.cos(math.radians(2.0)):
                raise ValueError("First-target orientation differs by more than 2 degrees; no motion sent.")


def run_sequence(config, plan, abb, rrc, Frame):
    """Single outstanding instruction at a time. Injectable for network-free tests."""
    if not plan.get("operations") or any(not op.get("frames") for op in plan["operations"]):
        raise ValueError("A validated nonempty plan is required before selecting controller data.")
    timeout = config["execution"]["command_timeout_s"]
    def send(command):
        result = abb.send_and_wait(command, timeout=timeout)
        if isinstance(result, Exception):
            raise result
        return result

    send(rrc.SetWorkObject(plan["workobject"], feedback_level=rrc.FeedbackLevel.DONE))
    tool = None
    for index, operation in enumerate(plan["operations"]):
        if tool != operation["tool"]:
            send(rrc.SetTool(operation["tool"], feedback_level=rrc.FeedbackLevel.DONE))
            tool = operation["tool"]
        # GetFrame is a real controller instruction, NEVER used by offline diagnostics.
        current = _frame_data(send(rrc.GetFrame()))
        _check_current(current, operation["frames"][0], config["limits"], require_start=(index == 0))
        for target in operation["frames"]:
            send(rrc.MoveToFrame(Frame(*target), operation["speed_mm_s"], rrc.Zone.FINE,
                                 motion_type=rrc.Motion.LINEAR, feedback_level=rrc.FeedbackLevel.DONE))
        print("Completed operation {} / {} ({})".format(index + 1, len(plan["operations"]), operation["type"]))


def execute_live(config, plan):
    from sand_abb.connection import validate_connection, require_driver
    connection = validate_connection(config)
    from importlib.metadata import version
    if version("compas_rrc") != "2.0.0":
        raise RuntimeError("This adapter is reviewed for compas_rrc==2.0.0; check dependencies before execution.")
    import compas_rrc as rrc
    import roslibpy
    from compas.geometry import Frame

    roslibpy.set_rosapi_timeout(connection["timeout_s"])
    ros = rrc.RosClient(host=connection["rosbridge_host"], port=connection["rosbridge_port"])
    try:
        ros.run(timeout=connection["timeout_s"])
        if not ros.is_connected:
            raise RuntimeError("rosbridge not connected")
        require_driver(ros, config, roslibpy)
        abb = rrc.AbbClient(ros, connection["robot_namespace"])
        run_sequence(config, plan, abb, rrc, Frame)
    finally:
        # Closing transport does not cancel a command already accepted by the controller.
        # Do not send queued Stop as if it were an immediate stop; do not auto-retry/retract.
        try:
            ros.close(timeout=connection["timeout_s"])
        finally:
            ros.terminate()
