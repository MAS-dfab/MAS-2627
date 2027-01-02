"""
CHECK GLOW (after Stage 8e, off the canvas). Evening pictures with the lamps in the fixture troughs, no daylight.

    python check_glow.py <output folder> <lights.txt: "x y z" per line, mm, from lighting_layout> <view> <glow lumens> [...]

Lamps, all at the rim of the trough: the downlight of lighting_layout (4000 lm, 90 degree beam) at full output, and with it
an extra light that shines sideways into the cavity between surface and slab (glow lumens per trough, 0 = none).
Also the light on the work plane (0.8 m) of the front desks, mean of a 2 x 1 m grid, with new lamps (no maintenance factor).
Radiance (Ladybug Tools) with the models of the 8e glare runs. The PETG is one surface with the values of three layers.
"""

import glob
import math
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

RADIANCE = os.path.expanduser("~/ladybug_tools/Radiance")
MODEL = os.path.expanduser("~/simulation/office_v2_8e_{}/gl/imageless_annual_glare/model")
OPTIONS = ["drops", "cells", "blades"]
LUMENS, BEAM_DEG = 4000, 90
DISC_R, SIDE_H = 90, 45  # mm: lamp radius, height of its glowing side
LUMENS_PER_WATT = 179  # Radiance's own constant
VIEWS = {"corner": "-vp 8600 1900 9000 -vd 0.72 0.66 0.10", "desks": "-vp 14600 2200 9000 -vd -0.93 0.33 0.10"}
FRAME = "-vtv -vu 0 0 1 -vh 84 -vv 54 -x 632 -y 356"
LAMP_SAMPLING = "-ds 0 -dj 0 -dt .15 -dc .25"  # one ray per lamp, weak lamps estimated
QUALITY = f"-ab 1 -ad 128 -as 0 -aa .3 -ar 32 -ps 6 -pt .1 {LAMP_SAMPLING}"
DESK_LEVEL = 7400 + 800

env = dict(os.environ, RAYPATH=RADIANCE + "/lib", PATH=RADIANCE + "/bin;" + os.environ["PATH"])


def tool(command, target=None, feed=None):
    """Runs one Radiance program; its output goes to a file or is returned."""
    out = open(target, "wb") if target else subprocess.PIPE
    program, *values = command.split()
    done = subprocess.run(
        [f"{RADIANCE}/bin/{program}.exe"] + values, stdout=out, stderr=subprocess.PIPE, input=feed, env=env
    )
    if target:
        out.close()
    if done.returncode:
        raise RuntimeError(f"{command[:80]}: {done.stderr.decode()[-400:]}")
    return done.stdout


def lamps(lights, glow):
    """Radiance text of all lamps: a disc facing down, and with glow (lumens) a glowing ring above it."""
    n = math.log(0.5) / math.log(math.cos(math.radians(BEAM_DEG / 2)))
    disc_m2 = math.pi * (DISC_R / 1000) ** 2
    ring_m2 = 2 * math.pi * DISC_R * SIDE_H / 1e6
    disc = LUMENS * (n + 1) / (2 * math.pi) / disc_m2 / LUMENS_PER_WATT  # intensity I0 cos^n -> radiance x cos^(n-1)
    ring = glow / (math.pi * ring_m2) / LUMENS_PER_WATT
    text = [
        f"void brightfunc beam\n2 abs(Rdot)^{n - 1:.4f} .\n0\n0",
        f"beam light disc_light\n0\n0\n3 {disc} {disc} {disc}",
        f"void light ring_light\n0\n0\n3 {ring} {ring} {ring}",
    ]
    for i, (x, y, z) in enumerate(lights):
        text.append(f"disc_light ring disc_{i}\n0\n0\n8 {x} {y} {z + 3} 0 0 -1 0 {DISC_R}")
        if glow:
            text.append(f"ring_light cylinder side_{i}\n0\n0\n7 {x} {y} {z + 12} {x} {y} {z + 12 + SIDE_H} {DISC_R}")
    return "\n".join(text) + "\n"


def picture(task):
    option, glow, folder, view = task
    name = os.path.join(folder, f"{option}_glow{glow}").replace("\\", "/")
    model = MODEL.format(option).replace("\\", "/")
    files = []
    for ending in ("mat", "rad"):
        for part in ("scene", "aperture"):
            files += sorted(glob.glob(f"{model}/{part}/*.{ending}"))
    files = " ".join(f.replace("\\", "/") for f in files)
    tool(f"oconv -r 4096 {files} {folder}/lamps_{glow}.rad", name + ".oct")

    points = [(x, y) for x in range(1500, 12500, 2000) for y in range(1000, 6000, 1000)]
    feed = "\n".join(f"{x} {y} {DESK_LEVEL} 0 0 1" for x, y in points).encode()
    rows = (
        tool(f"rtrace -h -I -ab 2 -ad 256 -as 0 -aa .2 -ar 64 {LAMP_SAMPLING} {name}.oct", feed=feed)
        .decode()
        .split("\n")
    )
    lux = [LUMENS_PER_WATT * float(r.split()[1]) for r in rows if r.strip()]
    tool(f"rpict {VIEWS[view]} {FRAME} {QUALITY} {name}.oct", f"{name}_{view}.hdr")
    tool(f"pcond -h {name}_{view}.hdr", f"{name}_{view}_c.hdr")
    tool(f"ra_bmp {name}_{view}_c.hdr", f"{name}_{view}.bmp")
    return f"{option:7s}glow {glow:5d} lm | front desks: mean {sum(lux) / len(lux):.0f} lx, min {min(lux):.0f}"


if __name__ == "__main__":
    folder = sys.argv[1].replace("\\", "/")
    view, levels = sys.argv[3], [int(v) for v in sys.argv[4:]]
    os.makedirs(folder, exist_ok=True)
    with open(sys.argv[2]) as f:
        lights = [tuple(map(float, row.split())) for row in f if row.strip()]
    for glow in levels:
        with open(f"{folder}/lamps_{glow}.rad", "w") as f:
            f.write(lamps(lights, glow))
    tasks = [(option, glow, folder, view) for option in OPTIONS for glow in levels]
    with ThreadPoolExecutor(6) as pool:
        for line in pool.map(picture, tasks):
            print(line, flush=True)
