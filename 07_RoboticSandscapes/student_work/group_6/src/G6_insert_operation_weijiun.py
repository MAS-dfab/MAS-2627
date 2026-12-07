# region ===== IMPORTS =====
import math

from compas.geometry import Point

from G6_sand_operation import SandOperation
from G6_sand_operation import OPERATIONS

# Insert: the tool goes into the sand at an angle (pattern letter "I" in SandOperations), same structure as
# the operations in G6_sand_operation.py. The class is added to OPERATIONS, so Sequence.from_dict can rebuild it from the JSON.

# endregion

# region ===== OPERATIONS =====
class Insert(SandOperation):
    """Tilts the tool, pushes it into the sand along its own axis and pulls it out along the same axis.
    The tip ends depth below the frame for every tilt, so the holes of different tilts are equally deep.
        Attributes:
            depth: float, mm, how far the tip goes below the frame (the sand surface), measured vertically
            tilt: float, degrees, tool axis away from the vertical; the tip goes toward the frame x-axis (direction)
    """
    TCP = None  # set by the tool (G6_tools_weijiun.set_tcps)

    def __init__(self, frame, depth=15.0, tilt=10.0, **kwargs):
        super().__init__(frame, **kwargs)
        self.depth = depth  # mm, vertical, below the frame
        self.tilt = tilt    # degrees from the vertical

    def params(self):
        return {"depth": self.depth, "tilt": self.tilt}

    def get_frames(self):
        tilted = self.frame.rotated(math.radians(self.tilt), self.frame.yaxis, self.frame.point)  # z leans toward the frame x-axis
        length = self.depth / math.cos(math.radians(self.tilt))         # along the tool axis, so the tip ends depth below the frame
        bottom = tilted.translated(tilted.zaxis * length)
        start = tilted.translated(tilted.zaxis * -self.safe_height)    # safe_height back along the tool axis, above the sand
        return [start, bottom, start]

class Hook(Insert):
    """Hook tool test (pattern letter "H"): like Insert, but at the bottom A6 turns the tool about its own axis
    (the flange z-axis, through the flange centre), then the tip comes out along its turned axis.
    With the hook tool the TCP z-axis is the tip direction, so tilt 30 puts the tip 60 deg to the sand surface.
        Attributes:
            depth: float, mm, tip below the frame (the sand surface), measured vertically
            tilt: float, degrees, tip axis away from the vertical; the tip goes toward the frame x-axis (direction)
            turn: float, degrees, A6 turn at the bottom (+ = right hand about the flange z-axis = A6 angle grows)
    """
    TCP = None  # set by the tool (G6_tools_weijiun.set_tcps)

    def __init__(self, frame, depth=20.0, tilt=30.0, turn=10.0, **kwargs):
        super().__init__(frame, depth=depth, tilt=tilt, **kwargs)
        self.turn = turn  # degrees

    def params(self):
        return {"depth": self.depth, "tilt": self.tilt, "turn": self.turn}

    def get_frames(self):
        start, bottom, _ = super().get_frames()
        # flange centre and flange z-axis, from TCP coordinates to the bottom frame
        centre = bottom.to_world_coordinates(self.TCP.to_local_coordinates(Point(0, 0, 0)))
        axis = bottom.to_world_coordinates(self.TCP.to_local_coordinates(Point(0, 0, 1))) - centre
        turned = bottom.rotated(math.radians(self.turn), axis, centre)
        length = self.depth / math.cos(math.radians(self.tilt))
        out = turned.translated(turned.zaxis * -(length + self.safe_height))   # back along the turned tip axis
        return [start, bottom, turned, out]

# endregion

# region ===== FROM_DICT =====
OPERATIONS["Insert"] = Insert
OPERATIONS["Hook"] = Hook

# endregion
