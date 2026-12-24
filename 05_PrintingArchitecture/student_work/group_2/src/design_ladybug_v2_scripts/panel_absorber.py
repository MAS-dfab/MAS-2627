# Archived from design_ladybug_v2.gh on 2026-12-24, component 'panel_absorber' (46b2daf7-ac49-4812-a4df-4bbdfde271d9)
"""
PANEL ABSORBER (Stage 5a). Sound absorption of a rigid printed PETG panel with holes or slits and an air cavity behind it,
nothing else (no porous layer): the only loss is air friction in the openings, so it only works when they are small.
- holes: Maa's micro-perforated panel formula (Maa 1998), end corrections included.
- slits: exact slit impedance (viscous flow between plates, tanh form) + mass end correction of a slit array
  (Kristiansen & Vigran 1994) + the hole-style resistive end correction (approximation).
Cavity: air layer of depth D, locally reacting (divided behind the panel, e.g. by printed ribs).
Random incidence: Paris integral 0-90 deg. Octave values: mean over 24 log-spaced points inside each octave.
Panel assumed rigid (no panel vibration), air at 20 C. Untested against printed samples: indicative only.
Keep the outputs: alpha_normal, alpha_random (one value per band of data/acoustic_materials.json), report.
"""
import math
import cmath

RHO, ETA = 1.204, 1.81e-5  # air density (kg/m3) and dynamic viscosity (Pa s) at 20 C


def panel_z(f, kind, a, t, sigma, c):
    """Normalised impedance r + j x of the perforated panel alone (opening size a, thickness t in m)."""
    w = 2 * math.pi * f
    s = (a / 2) * math.sqrt(w * RHO / ETA)  # perforate constant
    if kind == "hole":  # Maa 1998
        r = 32 * ETA * t / (sigma * RHO * c * a ** 2) * (math.sqrt(1 + s ** 2 / 32) + math.sqrt(2) / 32 * s * a / t)
        x = w * t / (sigma * c) * (1 + 1 / math.sqrt(9 + s ** 2 / 2) + 0.85 * a / t)
        return complex(r, x)
    # slit: exact viscous impedance of one slit, then per open area
    q = s * cmath.sqrt(1j)
    z_slit = 1j * w * RHO * t / (1 - cmath.tanh(q) / q)
    z = z_slit / (sigma * RHO * c)
    end_mass = -(2 * a / math.pi) * math.log(math.sin(math.pi * sigma / 2))
    end_res = math.sqrt(2) * s * ETA / (sigma * RHO * c * a)
    return z + complex(end_res, w * end_mass / (sigma * c))


def alpha(f, kind, a, t, sigma, D, c, theta=0.0):
    z = panel_z(f, kind, a, t, sigma, c) - 1j / math.tan(2 * math.pi * f * D / c)
    k = math.cos(theta)
    return 4 * z.real * k / ((1 + z.real * k) ** 2 + (z.imag * k) ** 2)


def alpha_random(f, kind, a, t, sigma, D, c, n=45):
    """Paris: integral of alpha(theta) sin(2 theta) from 0 to 90 deg (midpoint rule)."""
    h = (math.pi / 2) / n
    return sum(alpha(f, kind, a, t, sigma, D, c, (i + 0.5) * h) * math.sin(2 * (i + 0.5) * h) * h for i in range(n))


def octave(fc, fn, pts=24):
    freqs = [fc / math.sqrt(2) * 2 ** (i / (pts - 1)) for i in range(pts)]
    return sum(fn(f) for f in freqs) / pts


def run(kind, opening_mm, thickness_mm, open_pct, cavity_mm, bands, c):
    a, t, sigma, D = opening_mm / 1000, thickness_mm / 1000, open_pct / 100, cavity_mm / 1000
    a_n = [octave(fc, lambda f: alpha(f, kind, a, t, sigma, D, c)) for fc in bands]
    a_r = [octave(fc, lambda f: alpha_random(f, kind, a, t, sigma, D, c)) for fc in bands]
    fine = [50 * 2 ** (i / 96) for i in range(96 * 7)]
    peak = max(fine, key=lambda f: alpha(f, kind, a, t, sigma, D, c))
    react = [(panel_z(f, kind, a, t, sigma, c) - 1j / math.tan(2 * math.pi * f * D / c)).imag for f in fine]
    first = next((fine[i] for i in range(1, len(fine)) if react[i - 1] < 0 <= react[i]), None)  # first resonance
    return a_n, a_r, peak, alpha(peak, kind, a, t, sigma, D, c), first

# ===== Inputs: bands and sound speed from the materials file (the same as acoustic_spaces) =====
import os
import json
folder = os.path.join(os.path.dirname(ghenv.Component.OnPingDocument().FilePath), "data")
with open(os.path.join(folder, "acoustic_materials.json"), encoding="utf-8") as f:
    lib = json.load(f)
bands, c = lib["bands_hz"], lib["air"]["sound_speed_m_s"]
kind = str(opening_type)

# ===== Absorption per octave band =====
alpha_normal, alpha_random, peak, peak_alpha, first = run(kind, opening_mm, thickness_mm, open_pct, cavity_mm, bands, c)
mid = [bands.index(f) for f in (250, 500, 1000, 2000)]
mean_mid = sum(alpha_random[i] for i in mid) / len(mid)
report = "\n".join([
    f"{kind}s {opening_mm:.2f} mm in {thickness_mm:.1f} mm PETG, {open_pct:.1f} % open, cavity {cavity_mm:.0f} mm",
    "alpha random " + " | ".join(f"{b}: {a:.2f}" for b, a in zip(bands, alpha_random)),
    "alpha normal " + " | ".join(f"{b}: {a:.2f}" for b, a in zip(bands, alpha_normal)),
    f"mean 250-2000 Hz (random) {mean_mid:.2f} | first resonance {first:.0f} Hz | highest normal alpha {peak_alpha:.2f} at {peak:.0f} Hz"
    if first else f"mean 250-2000 Hz (random) {mean_mid:.2f} | no resonance found 50-6400 Hz",
    "model only (rigid panel, locally reacting cavity); untested against printed samples",
])
ghenv.Component.Message = f"mean 250-2k {mean_mid:.2f}"
