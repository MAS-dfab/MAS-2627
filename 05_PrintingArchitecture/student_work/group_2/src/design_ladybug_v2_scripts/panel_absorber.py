"""
PANEL ABSORBER (Stage 5a formulas). Sound absorption of a perforated wall in front of an air cavity, in one place.
  kind: "hole" round holes | "double" two perforated walls: 3/8 of the cavity between them, 5/8 behind, with 1.5 x and
  0.5 x the hole share | anything else: slits
  a opening (m), t wall thickness (m), sigma open share (0-1), D cavity (m), c speed of sound (m/s)
"""

import cmath
import math

RHO, ETA = 1.204, 1.81e-5  # air: density, viscosity


def panel_z(f, kind, a, t, sigma, c):
    """Impedance of one perforated wall, relative to air."""
    w = 2 * math.pi * f
    s = (a / 2) * math.sqrt(w * RHO / ETA)
    if kind == "hole":
        r = 32 * ETA * t / (sigma * RHO * c * a**2) * (math.sqrt(1 + s**2 / 32) + math.sqrt(2) / 32 * s * a / t)
        x = w * t / (sigma * c) * (1 + 1 / math.sqrt(9 + s**2 / 2) + 0.85 * a / t)
        return complex(r, x)
    q = s * cmath.sqrt(1j)
    z = 1j * w * RHO * t / (1 - cmath.tanh(q) / q) / (sigma * RHO * c)
    end_mass = -(2 * a / math.pi) * math.log(math.sin(math.pi * sigma / 2))
    return z + complex(math.sqrt(2) * s * ETA / (sigma * RHO * c * a), w * end_mass / (sigma * c))


def wall_z(f, kind, a, t, sigma, D, c):
    """Impedance of the whole build-up: the wall or walls with their cavity."""
    if kind != "double":
        return panel_z(f, kind, a, t, sigma, c) - 1j / math.tan(2 * math.pi * f * D / c)
    g = 2 * math.pi * f * 0.375 * D / c
    inner = panel_z(f, "hole", a, t, sigma * 0.5, c) - 1j / math.tan(2 * math.pi * f * 0.625 * D / c)
    outer = panel_z(f, "hole", a, t, sigma * 1.5, c)
    return outer + (inner + 1j * math.tan(g)) / (1 + 1j * inner * math.tan(g))


def alpha_random(f, kind, a, t, sigma, D, c, n=15):
    """Absorption at one frequency, averaged over all directions of incidence."""
    z = wall_z(f, kind, a, t, sigma, D, c)
    h = (math.pi / 2) / n
    total = 0.0
    for i in range(n):
        k = math.cos((i + 0.5) * h)
        total += 4 * z.real * k / ((1 + z.real * k) ** 2 + (z.imag * k) ** 2) * math.sin(2 * (i + 0.5) * h) * h
    return total


def band_alpha(fc, kind, a, t, sigma, D, c, pts=12):
    """Absorption of an octave band."""
    return (
        sum(alpha_random(fc / math.sqrt(2) * 2 ** (i / (pts - 1)), kind, a, t, sigma, D, c) for i in range(pts)) / pts
    )
