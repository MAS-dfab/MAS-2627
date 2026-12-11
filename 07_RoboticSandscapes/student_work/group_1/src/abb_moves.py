import math

import compas_rrc as rrc
from sand_operation_abb import CarvePath

# Robot moves for send_to_robot_abb.py: turns each operation's targets into (frame, speed, zone) and keeps the tool's turning slow enough
# settings = data/settings.json, passed in by the sender (this file never reads it itself)

RRC_TURN_SPEED = 500   # degrees/s, fixed in RRC on the robot


class Moves:
    def __init__(self, settings):
        self.travel_speed = settings["travel_speed"]                     # mm/s, every move to or from the travel height
        self.travel_zone = getattr(rrc.Zone, settings["travel_zone"])    # rounds off targets at the travel height instead of stopping
        self.drag_zone = getattr(rrc.Zone, settings["drag_zone"])        # rounds off carving targets that stay in the sand
        self.lift = settings["lift"]                                     # mm added to every target's z: 150 = a test run in the air
        self.turn_speed = settings["turn_speed"]                         # degrees/s, the tool never turns faster than this

    # (frame, speed, zone) for every target; the robot moves straight between them
    def robot_moves(self, operation):
        targets = operation.get_targets()
        moves = []
        for k, (frame, speed, kind) in enumerate(targets):
            before = targets[k - 1][2] if k else "travel"
            after = targets[k + 1][2] if k + 1 < len(targets) else "travel"
            if "travel" in (kind, before):
                speed = self.travel_speed      # up at the travel height, or on the way down to / up from the hover point
            if kind == "travel":
                zone = self.travel_zone
            elif kind == after == "work" and isinstance(operation, CarvePath):
                zone = self.drag_zone          # the blade carries on through the sand to the next target
            else:
                zone = rrc.Zone.FINE           # stop exactly: hover points, presses
            moves.append((frame.translated([0, 0, self.lift]), speed, zone))
        return moves

    # slows a move down so the tool never turns faster than turn_speed; returns (speed, override %)
    def get_speed(self, start, end, speed):
        distance = start.point.distance_to_point(end.point)
        dot = abs(sum(a * b for a, b in zip(start.quaternion, end.quaternion)))
        turn_time = 2 * math.degrees(math.acos(min(1.0, dot))) / self.turn_speed
        if turn_time < 0.01 or distance / speed >= turn_time:
            return speed, 100
        if distance < 0.1:
            return speed, 100.0 * self.turn_speed / RRC_TURN_SPEED   # turning on the spot: slow the robot's own turn speed
        return max(0.1, distance / turn_time), 100
