# region ===== IMPORTS =====
import math

from compas.geometry import Frame
from compas.geometry import Vector

from G6_sand_operation import SandOperation
from G6_sand_operation import OPERATIONS

# Orbit for the cone tool, same structure as the operations in G6_sand_operation.py (pattern letter "O" in SandOperations).
# The class is added to OPERATIONS of G6_sand_operation, so Sequence.from_dict can rebuild it from the JSON.

# endregion

# region ===== OPERATIONS =====
class Orbit(SandOperation):
    """Pushes the tip down, tilts the tool and circles the tilt around the tip (a cone), then up again.
    The tip stays on its point. Each frame is tilted about a horizontal axis that turns around,
    so the tool does not spin: A4 / A5 do the circle and A6 stays about the same.
        Attributes:
            depth: float, mm, how far the tip goes below the frame (the sand surface)
            tilt: float, degrees, tool axis away from the vertical
            angle: float, degrees, how far the tilt circles around, + = clockwise seen from above
            step: float, degrees between two frames of the circle
    """
    TCP = Frame([-0.34, -1.92, 131.08], [1, 0, 0], [0, 1, 0])  # cone tool, TCP Sand_01 on the pendant (2026-12-01)

    def __init__(self, frame, depth=10.0, tilt=20.0, angle=360.0, step=30.0, **kwargs):
        super().__init__(frame, **kwargs)
        self.depth = depth  # mm below the frame
        self.tilt = tilt    # degrees from the vertical
        self.angle = angle  # degrees, + = clockwise seen from above
        self.step = step    # degrees per frame, small so the tip stays on its point and the cone is round

    def params(self):
        return {"depth": self.depth, "tilt": self.tilt, "angle": self.angle, "step": self.step}

    def get_frames(self):
        bottom = self.frame.translated(self.frame.zaxis * self.depth)
        count = max(1, int(math.ceil(abs(self.angle) / self.step)))
        circle = []
        for k in range(count + 1):
            a = -math.radians(self.angle * k / count)                  # minus = clockwise about the box z-axis (up)
            axis = Vector(math.cos(a), math.sin(a), 0)                  # horizontal axis, turning around
            circle.append(bottom.rotated(math.radians(self.tilt), axis, bottom.point))
        return [self.above(self.frame), bottom] + circle + [bottom, self.above(bottom)]

# endregion

# region ===== FROM_DICT =====
OPERATIONS["Orbit"] = Orbit

# endregion
