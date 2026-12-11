import colorsys
import itertools
import math
import threading

import compas_rrc as rrc

# PoWa light ring for send_to_robot_abb.py: each head's progress as a colour fade, orange at a head change, a fixed colour at the end
# Colours are whole numbers 0xBBGGRR. The robot's own light control must be off (ASI Setting app -> Light -> Enabled off),
# else the robot repaints the ring at every move. lights = the "lights" block of data/settings.json, passed in by the sender

MAX_COLOUR = 8388608   # RRC sends the colour as a RAPID num: SetGO stops the program above 2^23


# DEFINITIONS -------------------------------------------------------------------------------------------------------
# the colour after `done` of `total` operations of one head: start -> end by hue, in lights["steps"] equal steps
def progress_colour(lights, done, total):
    step = math.floor(lights["steps"] * done / total) / lights["steps"]
    start, end = (colorsys.rgb_to_hsv(*[(colour >> shift & 255) / 255 for shift in (0, 8, 16)]) for colour in (lights["start"], lights["end"]))
    r, g, b = colorsys.hsv_to_rgb(*[a + (e - a) * step for a, e in zip(start, end)])
    return round(r * 255) | round(g * 255) << 8 | round(b * 255) << 16

# before connecting: every colour the ring can show must stay under the RAPID limit
def check_colours(lights):
    colours = [progress_colour(lights, k, lights["steps"]) for k in range(lights["steps"] + 1)] + [lights["tool_change"], lights["hand_back"]]
    if lights["enabled"] and max(colours) > MAX_COLOUR:
        raise SystemExit(f"a light colour is above {MAX_COLOUR} (blue over 127): RAPID would stop the program; change lights in data/settings.json")


class Ring:
    def __init__(self, abb, lights, operations, label):
        # label(operation) = the head or tool an operation needs; each run of equal labels is one head
        self.abb, self.lights = abb, lights
        self.sizes = iter([len(list(group)) for _, group in itertools.groupby(operations, label)])   # operations per head, in job order
        self.total, self.done = 0, 0

    # the whole ring in one colour; queued with the moves, so it changes when the robot gets there
    def show(self, colour):
        if self.lights["enabled"]:
            for name in self.lights["signals"]:
                self.abb.send(rrc.SetGroup(name, colour))

    # a head starts: ring at the start colour
    def next_head(self):
        self.total, self.done = next(self.sizes), 0
        self.show(progress_colour(self.lights, 0, self.total))

    # an operation is done: one step closer to the end colour when the head's progress reaches the next step
    def operation_done(self):
        self.done += 1
        if progress_colour(self.lights, self.done, self.total) != progress_colour(self.lights, self.done - 1, self.total):
            self.show(progress_colour(self.lights, self.done, self.total))

    # a head change starts: orange from the lift on
    def tool_change(self):
        self.show(self.lights["tool_change"])

    # asks the person while the ring blinks orange / off; the robot stands still, so each blink shows at once
    def blink_while_waiting(self, prompt):
        stop = threading.Event()
        blinker = threading.Thread(target=self.blink, args=(stop,), daemon=True)
        blinker.start()
        try:
            return input(prompt)
        finally:
            stop.set()
            blinker.join()
            self.show(self.lights["tool_change"])

    # blinks until stop is set (runs in its own thread)
    def blink(self, stop):
        on = True
        while not stop.wait(self.lights["blink"]):
            on = not on
            self.show(self.lights["tool_change"] if on else 0)

    # the end of the job, or a stop: the colour left on the ring
    def hand_back(self):
        self.show(self.lights["hand_back"])
