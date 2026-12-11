import time

import compas_rrc as rrc

# Light ring test on the PoWa: sets the ring's LEDs one by one, the robot does not move
# Run in mas26_t1 with Docker up and RRC connected (Auto is fine); answer each prompt with what the ring shows

LEDS = [f"PoWaAsiLed{i}RGB" for i in range(1, 11)]   # the 10 LEDs of the ring, 24-bit colour each
MAX_VALUE = 8388608   # RRC sends the value as a RAPID num: SetGO stops with an error above 2^23
# colour value = 0xBBGGRR (test 1, 11 Dec: 0x7F0000 showed blue), so red and green go to full, blue only to 0x7F
RED = 0x0000FF        # full red
ORANGES = [0x0080FF, 0x0050FF]   # full orange: red 255 with green 128, then green 80
GREEN = 0x00FF00      # 65280, what the robot showed while running
STEP_TIME = 0.5       # s between LEDs in the bar demo


# sets LEDs and waits until RRC confirms; refuses values RAPID would stop on
def set_leds(names, value):
    if not 0 <= value <= MAX_VALUE:
        raise SystemExit(f"{value} is above {MAX_VALUE}: RAPID would stop with 'illegal value'")
    for name in names:
        abb.send_and_wait(rrc.SetGroup(name, value, feedback_level=rrc.FeedbackLevel.DONE), timeout=10)


ros = rrc.RosClient()
ros.run()
abb = rrc.AbbClient(ros, "/rob1")
print("Connected.")
try:
    # 1. all off, then LED 1 red: confirms 0xBBGGRR and shows where LED 1 sits
    set_leds(LEDS, 0)
    set_leds(LEDS[:1], RED)
    input("LED 1 = 0x0000FF. Colour, and where is it (e.g. towards the cable, the flange holes)? ")
    # 2. LED 2 red: which way the numbers run
    set_leds(LEDS[1:2], RED)
    input("LED 2 = 0x0000FF. Clockwise or anticlockwise from LED 1, seen facing the flange? ")
    # 3. two oranges for the head change
    for value in ORANGES:
        set_leds(LEDS, value)
        input(f"All LEDs = {value:#08x}. Orange? Better or worse than the last one? ")
    # 4. bar demo: the ring fills green one LED at a time, as during a head group
    set_leds(LEDS, 0)
    for name in LEDS:
        set_leds([name], GREEN)
        time.sleep(STEP_TIME)
    input("Bar demo done. Readable as a loading bar? ")
    # 5. leave the ring as the robot had it while running
    set_leds(LEDS, GREEN)
    print("All LEDs back to 0x00FF00. Now stop and restart the program on the pendant: does the ring follow the robot's state again?")
finally:
    ros.close()
    ros.terminate()