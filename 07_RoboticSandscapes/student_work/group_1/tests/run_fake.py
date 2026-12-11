import builtins
import importlib.util
import json
import os
import sys
import tempfile

# Runs send_to_robot_abb.py against a fake robot (tests/fake_rrc.py) instead of the real one. Nothing is sent anywhere.
# Run from group_1 in the mas26_t1 environment:
#   python tests/run_fake.py                      -> data/out_operations.json, as if the TCPs were already on the robot
#   python tests/run_fake.py <job.json>           -> another job file
#   python tests/run_fake.py <job.json> real      -> with the real settings (must stop before connecting while on_robot is false)

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)   # group_1
sys.path.insert(0, HERE)
import fake_rrc
sys.modules["compas_rrc"] = fake_rrc   # the sender imports this instead of the real compas_rrc
from compas.geometry import Frame

# 1. Load the sender as it is, then point it at the job and at a temporary log folder
spec = importlib.util.spec_from_file_location("sender", os.path.join(ROOT, "send_to_robot_abb.py"))
sender = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sender)
sender.JOB = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.join(ROOT, "data", "out_stamping_gradient.json")
sender.LOGS = os.path.join(tempfile.gettempdir(), "sand_fake_robot_logs")
if not (len(sys.argv) > 2 and sys.argv[2] == "real"):
    sender.TCPS = {name: dict(entry, on_robot=True) for name, entry in sender.TCPS.items()}
for name, entry in sender.TCPS.items():
    fake_rrc.TOOLS[name] = Frame.from_quaternion(entry["quaternion"], point=entry["point"])
    fake_rrc.WOBJS[sender.WOBJ] = Frame.from_quaternion(sender.SETTINGS["wobj"]["quaternion"], point=sender.SETTINGS["wobj"]["point"])

# 2. Answer every prompt with "go", and run
prompts = []
builtins.input = lambda text: prompts.append(text.strip()) or "go"
try:
    sender.main()
except SystemExit as stop:
    print("STOPPED:", stop)

# 3. Checks: every move goes to its planned target, no move into the sand at travel speed
moves = [c for c in fake_rrc.LOG if c[0] == "move"]
# the light ring after each SetGroup, kept only when all LEDs share one colour that differs from the last one
leds, ring = {}, []
for c in fake_rrc.LOG:
    if c[0] == "SetGroup":
        leds[c[1][0]] = c[1][1]
        if len(set(leds.values())) == 1 and len(leds) == len(sender.SETTINGS["lights"]["signals"]) and (not ring or ring[-1] != c[1][1]):
            ring.append(c[1][1])
operations = sender.Sequence.from_dict(json.load(open(sender.JOB))).operations
targets = [t for op in operations for t in op.get_targets()]
print(json.dumps(dict(
    connected=any(c[0] == "connect" for c in fake_rrc.LOG),
    operations=len(operations),
    targets=len(targets),
    moves=len(moves),
    tools_set=[c[1][0] for c in fake_rrc.LOG if c[0] == "SetTool"],
    prompts=prompts,
    zones=sorted(set(m[5] for m in moves)),
    first_motion=moves[0][6] if moves else None,
    travel_speed_into_sand=sum(1 for m, t in zip(moves, targets) if t[2] == "work" and abs(m[4] - sender.TRAVEL_SPEED) < 1e-9),
    largest_gap_to_target_mm=max((sum((a - b) ** 2 for a, b in zip(m[2], t[0].point)) ** 0.5 for m, t in zip(moves, targets)), default=None),
    lowest_target=min((m[2][2] for m in moves), default=None),
    ring=ring,
    rapid_errors=[c[1:] for c in fake_rrc.LOG if c[0] == "RAPID error"],
    log_folder=sender.LOGS,
), indent=1))
