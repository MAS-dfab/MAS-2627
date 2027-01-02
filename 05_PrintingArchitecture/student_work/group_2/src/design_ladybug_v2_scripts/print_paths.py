"""
PRINT PATHS (Stage 11, first version, off the canvas). One open line per layer for standing trays, and its checks.
Runs in the conda environment mas26_t1:

    python print_paths.py <folder with o2_*.npz, walls2.pkl> <output folder> <option> section | room

section = the trays of the corner section, room = 60 random trays of the whole room. The building order has to exist
(assembly.py): the earlier tray carries the tongue, and every tray stands on the end that the order asks for.

Layer: face, side wall, infill, back, side tongue (two beads, 36 mm behind the next tray). Above the top only the end
  tongue goes on. The lowest three layers are solid, with a brim of four loops. Infill: a wave in nearly flat trays, else
  a wall parallel to the face; at two channels it follows the back, where the bolts go.
Seams: every point belongs to the tray whose faces weigh most around it, so seams are smooth and both trays agree. Every
  tray has a level lower end, where it is nearly as wide as in its middle; what lies below goes to the neighbour there.
Openings = the extruder stops: sound holes of 1.3 mm in face and infill, and at every bolt a hole through face (for the
  screwdriver), infill and back. Their tops are pointed, because nothing may hang over by more than 30 degrees.
Bolts: laid out on the printed tray that goes up later; the earlier tray takes the same places for its tongue. The channels
  of the infill follow the sides of the tray, CHANNEL_IN from them, and every bolt, rod and anchor moves into a channel, at
  least APART from the next one. Behind the tongue of the earlier tray sits a pocket for the M4 nut, open at the top;
  its lower side leans 27 degrees. Rods, anchors and bolts over 75 N get a third bead on the seat.
  Where no tongue can be, a loose strip joins the two trays, and the earlier one gets a bolt of its own.
A tray too long for the bed gets a loose strip instead of its side tongue.
A face that curls tighter than the tray is deep gets a shallower tray.
Shallow trays: no infill under 15 mm, face and back side by side under 9 mm.
Writes one print file per option (PrintPath format, tray on the bed, tool straight down) and a table of all trays.
Nothing is sent to the robot. Not in it yet: the loose strips themselves, tool tilt, flow.
"""

import csv
import json
import pickle
import sys
from multiprocessing import Pool

import matplotlib
import numpy as np
from scipy.spatial import cKDTree

from tray_cut import cut_standing
from tray_details import CUT, FLAT_FROM, corner_section, find_joints, place_bolts, repair

matplotlib.use("Agg")
import matplotlib.pyplot as plt

LAYER, BEAD = 1.3, 3.0
SPEED, TRAVEL = 10.0, 50.0  # mm/s
BLEND = 1.5  # mm, at most
TONGUE, STEP_BACK = 36.0, 3.3  # mm: length of a tongue, how far it lies behind the back
BASE_LAYERS, BRIM_LOOPS = 3, 4
LEVEL = 0.85  # width of the lower end, share of the median width
WAVE, CHANNEL, CHANNEL_IN = 80.0, 17.0, 19.0  # mm: wave length, width of a bolt channel, its distance from the side
HOLE = 1.3
NEW_LINE = 6.0  # mm: a longer step is a move without printing
HOLES = {"face": (5, 6.8), "second": (8, 12.8), "open": (2, 5.1)}  # every ... layers, every ... mm: 3 %, 1 %, 10 % open
BOLT_IN, BOLT_R, DRIVER_R = 18.0, 2.5, 5.0  # mm: bolt from the seam, hole for M4, hole for the screwdriver
NUT_WIDE, NUT_DEEP, NUT_LOW = 8.5, 3.8, 3.7  # mm: room for an M4 nut across, along the bolt, and below its middle
SLOPE = 0.5  # sideways per mm up: 27 degrees
APART = 20.0  # mm between two bolts in a channel
KG = 1.27e-6
PARTS = ("face", "side", "infill", "back", "tongue", "pocket", "seat", "base", "brim")


# ===== Lines =====
def length(p):
    return np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]


def resample(p, step):
    s = length(p)
    t = np.linspace(0, s[-1], max(2, int(np.ceil(s[-1] / step)) + 1))
    return np.stack([np.interp(t, s, p[:, k]) for k in range(2)], axis=1)


def smooth(p, k):
    if len(p) < 2 * k + 3:
        return p
    q = np.vstack([2 * p[0] - p[k:0:-1], p, 2 * p[-1] - p[-2 : -k - 2 : -1]])
    w = np.hanning(2 * k + 3)[1:-1] / np.hanning(2 * k + 3)[1:-1].sum()
    return np.stack([np.convolve(q[:, i], w, "valid") for i in range(2)], axis=1)


def normals(p):
    """To the left of the line."""
    t = np.gradient(p, axis=0)
    t /= np.maximum(np.linalg.norm(t, axis=1), 1e-9)[:, None]
    return np.stack([-t[:, 1], t[:, 0]], axis=1)


def offset(p, distance):
    """Parallel line to the right; parts that would come closer to the line than the distance are left out."""
    if distance < 0.1:
        return p
    q = p - normals(p) * distance
    keep = cKDTree(resample(p, 0.5)).query(q)[0] > distance - 0.15
    return resample(q[keep], 1.5) if keep.sum() > 2 else q


def room_behind(p, distance):
    """Share of the parallel line that keeps its distance; the rest would run into itself."""
    return np.mean(cKDTree(resample(p, 0.5)).query(p - normals(p) * distance)[0] > distance - 0.15)


def upright(faces, k=12):
    """Smooths the face from layer to layer (about 15 mm), as smooth does along it: the coarse facets are not the design."""
    count = int(max(length(f)[-1] for f in faces)) + 1
    grid = np.stack([
        np.stack([np.interp(np.linspace(0, 1, count), length(f) / length(f)[-1], f[:, i]) for i in (0, 1)])
        for f in faces
    ])
    flat = grid.reshape(len(faces), -1)
    if len(flat) < 2 * k + 3:
        return faces
    q = np.vstack([2 * flat[0] - flat[k:0:-1], flat, 2 * flat[-1] - flat[-2 : -k - 2 : -1]])
    w = np.hanning(2 * k + 3)[1:-1] / np.hanning(2 * k + 3)[1:-1].sum()
    flat = sum(w[j] * q[j : j + len(flat)] for j in range(len(w)))
    return [resample(f.T, 2.0) for f in flat.reshape(grid.shape)]


def chain(segments):
    """Joins the segments of a slice into lines."""
    key = np.round(segments * 20).astype(np.int64).reshape(-1, 2)
    _, number = np.unique(key, axis=0, return_inverse=True)
    number, points = number.reshape(-1, 2), segments.reshape(-1, 2)
    place = np.zeros((number.max() + 1, 2))
    place[number.reshape(-1)] = points
    near = [[] for _ in place]
    for a, b in number.tolist():
        if a != b:
            near[a].append(b)
            near[b].append(a)
    used, lines = np.zeros(len(place), bool), []
    starts = [i for i, n in enumerate(near) if len(n) == 1] + list(range(len(near)))
    for start in starts:
        if used[start]:
            continue
        line, now = [], start
        while now is not None:
            used[now] = True
            line.append(now)
            now = next((q for q in near[now] if not used[q]), None)
        if len(line) > 2:
            lines.append(place[line])
    return lines


# ===== One tray =====
class Tray:
    """Slices and lines of one tray. Axes: w along the face, d towards the room, u up on the bed."""

    def __init__(self, room, k):
        label, faces = room["label"], np.flatnonzero(room["label"] == k)
        self.k, self.u = k, room["up"][k] * room["top"][k]
        total = (room["normal"][faces] * room["area"][faces, None]).sum(axis=0)
        self.centre = (room["mid"][faces] * room["area"][faces, None]).sum(axis=0) / room["area"][faces].sum()
        d = total - self.u * (total @ self.u)
        self.d = d / np.linalg.norm(d)
        self.w = np.cross(self.d, self.u)
        self.deep = float(np.average(room["cavity"][faces], weights=room["area"][faces]))
        self.waved = np.linalg.norm(total) / room["area"][faces].sum() >= FLAT_FROM
        self.second = room["second"][faces].mean() > 0.5
        near = np.linalg.norm(room["mid"] - self.centre, axis=1) < 620
        self.corners = self.local(room["V"][room["Q"][near]].reshape(-1, 3)).reshape(-1, 4, 3)
        self.mid, self.label = self.local(room["mid"][near]), label[near]
        self.normal = room["normal"][near] @ np.array([self.w, self.d, self.u]).T
        self.tree = cKDTree(self.mid)
        self.room = room
        own = self.corners[self.label == k]
        self.low, self.high = own[:, :, 2].min(), own[:, :, 2].max()
        # bolts: place, whether this tray carries the tongue, third bead on the seat
        mine = np.flatnonzero((room["bolt_trays"] == k).any(axis=1))
        pair = room["bolt_trays"][mine]
        first = room["bolt_first"][mine] == k
        at, out = self.local(room["bolt_at"][mine]), self.local(
            room["centre"][np.where(pair[:, 0] == k, pair[:, 1], pair[:, 0])]
        )
        sideways = np.abs(out[:, 0]) > np.abs(out[:, 2])
        # the side tongue goes to the side with more bolts to later trays
        self.flip = (np.sign(out[:, 0]) * np.where(first, 1, -1) * sideways).sum() < 0
        tongue_side = np.sign(out[:, 0]) == (-1 if self.flip else 1)
        self.on_side = first & sideways & tongue_side
        self.on_end = first & ~sideways & (out[:, 2] > 0)
        self.tongue, self.end_tongue = bool(self.on_side.any()), bool(self.on_end.any())
        self.final = self.local(room["bolt_final"][mine]) if "bolt_final" in room else at * np.nan
        self.bolts, self.first, self.strong, self.out = at, first, room["beads"][mine] > 2, out
        self.bolt_id, self.sideways = room["bolt_id"][mine], sideways
        # an end tongue needs the next tray to stand on it, the same way up
        other = np.where(pair[:, 0] == k, pair[:, 1], pair[:, 0])
        same_way = (room["up"][other] * room["top"][other][:, None]) @ self.u > 0.5
        self.on_end &= same_way
        self.strip = first & (room["turned"][mine] | ~(self.on_side | self.on_end))
        self.on_side, self.on_end = self.on_side & ~self.strip, self.on_end & ~self.strip
        self.supports = self.local(room["support_at"][room["support_tray"] == k])

    def local(self, points):
        return (points - self.centre) @ np.array([self.w, self.d, self.u]).T

    def owner(self, points):
        """True where this tray weighs most. Trays do not count below their lower end."""
        distance, near = self.tree.query(points, k=min(24, len(self.mid)))
        weight = np.exp(-((distance / 30) ** 2) / 2)
        same, place = self.label[near], points @ np.array([self.w, self.d, self.u]) + self.centre
        names = np.unique(same)
        total = np.stack([(weight * (same == q)).sum(axis=1) for q in names], axis=1)
        if "begin" in self.room:
            up = self.room["up"][names] * self.room["top"][names][:, None]
            high = (place[:, None] - self.room["centre"][names]) * up
            stands = high.sum(axis=2) >= self.room["begin"][names] - 1e-6
            total = np.where(stands.any(axis=1)[:, None], total * stands, total)
        mine = total[:, names == self.k]
        return (
            (mine[:, 0] >= total.max(axis=1) - 1e-12) & (mine[:, 0] > 0)
            if mine.shape[1]
            else np.zeros(len(points), bool)
        )

    def begin(self):
        """Height of the lower end: where the tray is nearly as wide as in its middle."""
        heights = np.arange(self.low + LAYER / 2, self.high, 3 * LAYER)
        wide = np.array([0 if f is None else length(f)[-1] for f in map(self.face, heights)])
        if not wide.any():
            return -1e9
        enough = np.flatnonzero(wide > LEVEL * np.median(wide[wide > 0]))
        return heights[enough[0]] if heights[enough[0]] < (self.low + self.high) / 2 else -1e9

    def face(self, h, top=None):
        """The line of the face at a height, from the open side to the closed side; None outside the tray.
        top: the tray ends there, and the line above it is wanted."""
        triangles = np.concatenate([self.corners[:, [0, 1, 2]], self.corners[:, [0, 2, 3]]])
        above = triangles[:, :, 2] - h
        above = np.where(np.abs(above) < 1e-6, 1e-6, above)
        hit = (above.min(axis=1) < 0) & (above.max(axis=1) > 0)
        triangles, above = triangles[hit], above[hit]
        crossing, ends = [], []
        for i, j in ((0, 1), (1, 2), (2, 0)):
            crossing.append((above[:, i] < 0) != (above[:, j] < 0))
            t = (above[:, i] / np.where(crossing[-1], above[:, i] - above[:, j], 1))[:, None]
            ends.append(triangles[:, i, :2] * (1 - t) + triangles[:, j, :2] * t)
        segments = np.stack(ends, axis=1)[np.stack(crossing, axis=1)].reshape(-1, 2, 2)
        best = None
        for line in chain(segments) if len(segments) else []:
            line = smooth(resample(line, 2.0), 11)
            level = h if top is None else min(h, top)
            points = np.column_stack([line, np.full(len(line), level)])
            own = np.r_[0, self.owner(points).astype(int), 0]
            runs = np.flatnonzero(np.diff(own)).reshape(-1, 2)
            for a, b in runs:
                if best is None or b - a > len(best):
                    best = line[a:b]
        if best is None or len(best) < 8:
            return None
        # the room is on the left
        near = self.tree.query(np.column_stack([best, np.full(len(best), h)]))[1]
        if (normals(best) * self.normal[near][:, :2]).sum() < 0:
            best = best[::-1]
        return best

    def infill(self, face, plan, h):
        """Wave or parallel wall between face and back, with the bolt channels; from the open to the closed side.
        plan: places (w) of the channels and waves, the same in every layer, so that the infill stands upright."""
        middle = offset(face, self.deep / 2)
        s = length(middle)
        sign = 1 if middle[-1, 0] > middle[0, 0] else -1
        across = np.maximum.accumulate(sign * middle[:, 0]) + 1e-6 * np.arange(len(s))
        at = lambda w: np.interp(sign * w, across, s, left=sign * w - across[0], right=s[-1] + sign * w - across[-1])
        half, base = CHANNEL / 2, plan["base"]
        knots = [(-1e4, base), (1e4, base)]
        channels = [at(np.interp(h, *track)) for track in self.tracks]
        knots += [(c + q * (half + e), v) for c in channels for q in (-1, 1) for e, v in ((1.5, base), (-1.5, 0))]
        for w, level in plan["waves"]:
            if min(abs(at(w) - c) for c in channels) > half + 6:
                knots.append((at(w), level))
        x, y = np.array(sorted(knots)).T
        level = np.interp(s, x, y)
        window = np.hanning(9)[1:-1] / np.hanning(9)[1:-1].sum()
        level = np.convolve(np.pad(level, 3, mode="edge"), window, "valid")
        return resample(middle + normals(middle) * ((level - 0.5) * (self.deep - 2 * BEAD))[:, None], 1.5)

    def plan(self):
        """Waves of about WAVE between the channels, at the same places in every layer."""
        ends = np.array([[f[:, 0].min(), f[:, 0].max()] for f in self.faces])
        low, high = np.percentile(ends[:, 0], 80), np.percentile(ends[:, 1], 20)
        waves, places = [], sorted(float(np.median(w)) for _h, w in self.tracks)
        for a, b in zip([low - CHANNEL] + places, places + [high + CHANNEL]) if self.waved else []:
            a, b = a + CHANNEL / 2 + 1.5, b - CHANNEL / 2 - 1.5
            count = int(round((b - a) / WAVE))
            waves += [(a + (b - a) * (i + 0.5) / count, 0) for i in range(count)]
            waves += [(a + (b - a) * i / count, 1) for i in range(1, count)]
        return dict(waves=waves, base=1 if self.waved else 0.625)

    def holes(self, line, part, index, h, bolts):
        """False where the extruder stops. bolts: places (w, d, height) of the holes in this part."""
        on, s = np.ones(len(line), bool), length(line)
        if part in ("face", "infill"):
            every, pitch = HOLES["face" if part == "face" else "second" if self.second else "open"]
            if index % every == 0 and index > BASE_LAYERS:
                place = (s - pitch / 2 * (index // every % 2)) % pitch
                on &= ~((place < HOLE) & (s > 8) & (s < s[-1] - 8))
        radius = DRIVER_R if part == "face" else BOLT_R
        for w, d, height in bolts:
            up = h - height
            if not -radius < up < 2 * radius:
                continue
            # round below, pointed above
            half = np.sqrt(radius**2 - up**2) if up <= radius / 2 else (2 * radius - up) * 0.577
            away = line - [w, d]
            near = np.linalg.norm(away, axis=1)
            i = near.argmin()
            t = line[min(i + 3, len(line) - 1)] - line[max(i - 3, 0)]
            t = t / max(np.linalg.norm(t), 1e-9)
            on &= (np.abs(away @ t) > half) | (near > self.deep + 20)
        return on

    def bump(self, line, side, place, total, half, slant):
        """A short line beside another one at a bolt: up to a bead away, and further (total) over half its width."""
        s = length(line)
        centre = s[np.linalg.norm(line - place, axis=1).argmin()]
        x = np.arange(centre - half - slant - 4, centre + half + slant + 4.1, 1.0)
        x = x[(x >= 0) & (x <= s[-1])]
        if len(x) < 6:
            return None
        p = np.stack([np.interp(x, s, line[:, k]) for k in (0, 1)], axis=1)
        rise = np.clip((half + slant - np.abs(x - centre)) / max(slant, 0.1), 0, 1)
        return p + side * normals(p) * (min(total, BEAD) + rise * max(total - BEAD, 0))[:, None]

    def pockets(self, line, bolts, h, side=None):
        """The cup for the nut behind a tongue: grows out of it, and is open at the top."""
        out = []
        if side is None:  # the second bead of a side tongue is the second half of its line
            line = line[len(line) // 2 + 1 :]
            side = 1 if self.flip else -1
            side = -side  # it runs back towards the tray
        for w, d, height in bolts:
            total = (h - (height - NUT_LOW - (BEAD + NUT_DEEP) / SLOPE)) * SLOPE
            if total > 1 and h < height + NUT_LOW:
                cup = self.bump(line, side, np.array([w, d]), min(total, BEAD + NUT_DEEP), NUT_WIDE / 2 + BEAD / 2, 2)
                if cup is not None:
                    out.append(("pocket", cup, np.ones(len(cup), bool)))
        return out

    def meets(self):
        """For every bolt of this tray: does it meet the tongue it is meant for?"""
        low, high, ok = self.heights[0], self.heights[-1], np.zeros(len(self.final), bool)
        for i, (w, d, h) in enumerate(self.final):
            if self.on_side[i] and low + 4 < h < min(high - 2, self.root - 5 if self.on_end.any() else 1e9):
                face = self.faces[min(int(round((h - low) / LAYER)), len(self.faces) - 1)]
                away = np.linalg.norm(face[0 if self.flip else -1] - [w, d])
                ok[i] = 9 < away < TONGUE - 5
            elif self.on_end[i] and np.isfinite(h):
                j = int((h - self.root) / LAYER)
                line = self.above[j][10:-10] if 3 <= j < len(self.above) - 3 else []
                ok[i] = len(line) > 0 and np.linalg.norm(line - [w, d], axis=1).min() < 6
        return ok

    def layout(self):
        """Slices the tray, lays the channels along its sides and moves all bolts into them. False if it cannot be sliced."""
        heights = np.arange(self.low + LAYER / 2, self.high + 80, LAYER)
        faces = [self.face(h) for h in heights]
        wide = np.array([0 if f is None else length(f)[-1] for f in faces])
        if not wide.any():
            return False
        full = np.median(wide[wide > 0])
        enough = np.flatnonzero((wide > 0.6 * full) & (heights < self.high))
        middle = enough[np.abs(enough - np.median(enough)).argmin()]

        def follow(way, least):
            """The last layer that still lies on its neighbour and is wide enough."""
            last = middle
            while 0 <= last + way < len(faces) and wide[last + way] > least:
                if np.median(cKDTree(faces[last]).query(faces[last + way])[0]) > 3:
                    break
                last += way
            return last

        start, stop = follow(-1, 0.5 * full), follow(1, 16)
        self.wedge = heights[start] - heights[np.flatnonzero(wide > 0)[0]]
        # the end tongue starts where the tray is still wide, and goes on behind the next tray
        root = start + np.flatnonzero(wide[start : stop + 1] > 0.6 * full)[-1]
        above, self.root = [], heights[root]
        while self.on_end.any() and len(above) * LAYER < TONGUE:
            line = self.face(self.root + (len(above) + 1) * LAYER, top=self.root - 1)
            last = (above or [faces[root]])[-1]
            if line is None or length(line)[-1] < 50 or np.median(cKDTree(last).query(line)[0]) > 3:
                break
            above.append(line)
        lead = max(start, root - 15)
        self.above = upright(faces[lead : root + 1] + above)[root + 1 - lead :]
        self.faces = upright(faces[start : stop + 1])
        self.heights = heights[start : stop + 1]
        # where the face curls tighter than the tray is deep, there is no room for the back: a shallower tray
        while self.deep > 5 * BEAD and min(room_behind(f, self.deep) for f in self.faces[::4]) < 0.2:
            self.deep *= 0.85

        # channels: along both sides, leaning no more than everything else
        middles = [offset(f, self.deep / 2) for f in self.faces]
        ends = [length(m)[-1] for m in middles]
        places = [CHANNEL_IN, -CHANNEL_IN] if np.median(ends) > 2 * CHANNEL_IN + CHANNEL + 4 else [None]
        self.tracks = []
        for place in places:
            w = []
            for m, end in zip(middles, ends):
                at = end / 2 if place is None else np.clip(place % end if place < 0 else place, 0, end)
                w.append(np.interp(at, length(m), m[:, 0]))
            w = np.convolve(np.pad(w, 15, mode="edge"), np.hanning(33)[1:-1] / np.hanning(33)[1:-1].sum(), "valid")
            for order in (range(1, len(w)), range(len(w) - 2, -1, -1)):
                for i in order:
                    before = i - 1 if order.step > 0 else i + 1
                    w[i] = np.clip(w[i], w[before] - SLOPE * LAYER, w[before] + SLOPE * LAYER)
            self.tracks.append((self.heights, w))

        # further channels at the lower end, where it stands on more than one tray
        foot = ~self.first & ~self.sideways & (self.out[:, 2] < 0)
        for w in np.sort(self.bolts[foot, 0]):
            inside = self.faces[10][:, 0].min() + CHANNEL_IN < w < self.faces[10][:, 0].max() - CHANNEL_IN
            if inside and all(np.abs(t[1] - w).min() > CHANNEL + 5 for t in self.tracks):
                self.tracks.append((self.heights, np.full(len(self.heights), w)))

        # bolts of this tray: those it covers, those of loose strips, and its own supports
        low, high = self.heights[0], self.heights[-1]
        mine = np.flatnonzero(~self.first | self.strip)
        wanted = []
        for i in mine:
            w, _d, h = self.bolts[i]
            if not self.sideways[i]:
                h = low + BOLT_IN if self.out[i, 2] < 0 else high - BOLT_IN
            side = np.sign(self.out[i, 0]) if self.sideways[i] else 0
            reach = 60 if self.sideways[i] else 6  # a bolt at an end has to stay within the tongue
            wanted.append((w + side * 1e3, h, self.strong[i], self.bolt_id[i], self.strip[i], reach))
        wanted += [(w, h, True, -1, False, 60) for w, _d, h in self.supports]
        self.seats, self.lost = [], 0
        taken = [[] for _ in self.tracks]
        for w, h, strong, number, strip, reach in sorted(wanted, key=lambda b: (b[5], not b[2], b[1])):
            h = np.clip(h, low + 10, high - 8)
            away = np.array([abs(np.interp(h, *t) - w) for t in self.tracks])
            order = np.argsort(away)
            order = order[:1] if abs(w) > 500 else order[away[order] < 25] if reach < 60 else order  # near its place
            tries = [
                (abs(move) + 30 * rank, t, h + move)
                for rank, t in enumerate(order)
                for move in np.arange(-reach, reach + 1, 3.0)
            ]
            for _cost, t, at in sorted(tries):
                if low + 10 <= at <= high - 8 and all(abs(at - other) >= APART for other in taken[t]):
                    taken[t].append(at)
                    face = self.faces[int(round((at - low) / LAYER))]
                    w_ = np.interp(at, *self.tracks[t])
                    near = offset(face, self.deep / 2)
                    near = near[np.abs(near[:, 0] - w_).argmin()]
                    self.seats.append((*face[np.linalg.norm(face - near, axis=1).argmin()], at, strong, number, strip))
                    break
            else:
                self.lost += 1
        return True

    def places(self):
        """Number and place in the building of every bolt that goes through this tray as the later one."""
        rows = [(b[4], *(np.array(b[:3]) @ np.array([self.w, self.d, self.u]) + self.centre)) for b in self.seats]
        return [row for row, b in zip(rows, self.seats) if b[4] >= 0 and not b[5]]

    def layers(self):
        """[(height, [(part, line, on)])] on the bed."""
        if not self.layout():
            return []
        ok = self.meets()
        missed = (self.on_side | self.on_end) & np.isfinite(self.final[:, 0]) & ~ok
        if missed.any():  # no tongue there: a loose strip, which needs a bolt in this tray too
            self.strip, self.on_side, self.on_end = self.strip | missed, self.on_side & ~missed, self.on_end & ~missed
            self.layout()
            ok = self.meets()
        side_top = self.root if self.on_end.any() else 1e9  # above it the end tongue takes the room
        faces, heights, above, plan = self.faces, self.heights, self.above, self.plan()
        seats, strong = np.array([b[:3] for b in self.seats]).reshape(-1, 3), np.array([b[3] for b in self.seats], bool)
        on_side, on_end = self.final[self.on_side & ok], self.final[self.on_end & ok]
        placed = np.isfinite(self.final[:, 0]) | ~self.first
        self.bolt_count = dict(
            seats=len(self.seats) + self.lost, seats_ok=len(self.seats), tongues=int(ok.sum()),
            strips=int((self.strip & placed).sum()), missing=int((~placed).sum()),
            held=len(self.seats) + int(ok.sum()))  # fmt: skip
        out = []
        for index, (face, h) in enumerate(zip(faces, heights)):
            deep = max(self.deep, BEAD)
            back = offset(face, deep)
            forward = (lambda line: line[::-1]) if self.flip else (lambda line: line)
            face_, back_ = forward(face), forward(back)
            parts = [("face", face_)]
            if index < BASE_LAYERS and deep > 2 * BEAD:
                count = max(
                    1, 2 * int(round((deep / BEAD - 1) / 2 + 0.01)) - 1
                )  # odd: the back ends on the closed side
                inner = [forward(offset(face, deep * j / (count + 1))) for j in range(1, count + 1)]
                parts += [("base", line if j % 2 else line[::-1]) for j, line in enumerate(inner)]
                parts.append(("back", back_))
            elif self.deep >= 5 * BEAD:
                parts += [("infill", forward(self.infill(face, plan, h))[::-1]), ("back", back_)]
            else:
                parts.append(("back", back_[::-1]))
            last = parts[-1][1]
            closed = back_[-1]
            if self.on_side.any() and h <= side_top and np.linalg.norm(last[-1] - closed) < 1:
                ahead = last[-1] - last[-min(8, len(last))]
                ahead = ahead / max(np.linalg.norm(ahead), 1e-9)
                behind = np.array([ahead[1], -ahead[0]]) * (-1 if self.flip else 1)
                a = last[-1] + behind * STEP_BACK + ahead * STEP_BACK
                b = last[-1] + behind * STEP_BACK + ahead * TONGUE
                more = behind * BEAD
                parts.append(("tongue", resample(np.array([a, b, b + more, a + more]), 2.0)))
            line = []
            for j, (part, p) in enumerate(parts):
                if j:
                    line.append(("side", resample(np.array([parts[j - 1][1][-1], p[0]]), 2.0), None))
                line.append((part, p, self.holes(p, part, index, h, on_side if part == "tongue" else seats)))
            layer = [(a, p, np.ones(len(p), bool) if on is None else on) for a, p, on in line]
            under = self.root - h
            if len(above) and index >= BASE_LAYERS and 0 <= under < 4 * BEAD:  # the back gets a second bead
                thick = offset(face, deep + BEAD - under / 4)[10:-10]
                layer += [("tongue", thick, np.ones(len(thick), bool))] if len(thick) > 4 else []
            if index >= BASE_LAYERS:
                layer += self.pockets(parts[-1][1], on_side, h) if parts[-1][0] == "tongue" else []
                for place in seats[strong] if self.deep >= 5 * BEAD else []:
                    grow = np.clip((h - place[2] + 2 * BEAD / SLOPE + 1) * SLOPE, 0, BEAD)
                    if grow > 1 and h < place[2] + 7:
                        third = self.bump(offset(face, self.deep - BEAD), 1, place[:2], grow, 5, 0)
                        if third is not None:
                            layer.append(("seat", third, self.holes(third, "seat", index, h, [place])))
            out.append((h, layer))
        for i, face in enumerate(above if out else []):
            up = (i + 1) * LAYER
            behind = max(self.deep, BEAD) + min(STEP_BACK, up * 0.25)
            a, b = [offset(face, behind + more)[10:-10] for more in (0, BEAD)]
            if len(a) > 4 and len(b) > 4:
                h, both = self.root + up, np.vstack([a, b[::-1]])
                layer = [("tongue", both, self.holes(both, "tongue", 0, h, on_end))]
                layer += self.pockets(b, on_end, h, side=-1)
                i = int(round((h - heights[0]) / LAYER))
                if i < len(heights):
                    out[i][1].extend(layer)  # beside the last layers of the tray
                else:
                    out.append((h, layer))
        brim = []
        outline = np.vstack([p for part, p, _ in out[0][1] if part != "side"]) if out else None
        if outline is not None:
            brim = loops(outline)
            out[0] = (out[0][0], brim + out[0][1])
        return out


def loops(points):
    """The brim: closed lines around the base, from outside to inside."""
    low, high = points.min(axis=0) - 20, points.max(axis=0) + 20
    X, Y = np.meshgrid(np.arange(low[0], high[0], 1.5), np.arange(low[1], high[1], 1.5))
    distance = cKDTree(points).query(np.stack([X.ravel(), Y.ravel()], axis=1))[0].reshape(X.shape)
    figure = plt.figure()
    lines = plt.contour(X, Y, distance, [BEAD * (i + 1) for i in range(BRIM_LOOPS)]).allsegs
    plt.close(figure)
    out = []
    for level in lines[::-1]:
        line = resample(max(level, key=len), 2.0)
        out.append(("brim", line, np.ones(len(line), bool)))
    return out


# ===== Checks =====
def check(tray, layers, wedge):
    """One line of the table."""
    if len(layers) < 8:
        return dict(tray=tray.k, ok=0, why="too low or not sliced")
    path, off, jump, travels, sharp, before, lean = (
        0.0,
        0.0,
        0.0,
        0,
        0.0,
        None,
        {"face": [], "infill": [], "back": [], "tongue": [], "pocket": []},
    )
    for _h, parts in layers:
        solid = [p for part, p, _ in parts if part != "brim"]
        for (part, p, on), q in zip(parts, parts[1:] + [None]):
            gaps = np.linalg.norm(np.diff(p, axis=0), axis=1)
            path += gaps.sum()
            off += gaps[~(on[1:] & on[:-1])].sum()
            jump = max(jump, gaps.max())
            if q is not None and part != "brim" and np.linalg.norm(q[1][0] - p[-1]) > NEW_LINE:
                travels += 1
            if before is not None and part in lean:
                lean[part].append(before.query(p[2:-2])[0] if len(p) > 6 else np.zeros(0))
        before = cKDTree(np.vstack([resample(p, 0.5) for p in solid]))
        t = np.diff(
            resample(np.vstack([p for part, p, _ in parts if part not in ("brim", "tongue")] or solid), 3.0), axis=0
        )
        angle = np.abs(np.diff(np.unwrap(np.arctan2(t[:, 1], t[:, 0]))))
        sharp = max(sharp, np.degrees(angle.max()))
    over = {}
    for part, values in lean.items():
        v = np.concatenate(values) if values else np.zeros(1)
        over[part] = float(np.mean(np.degrees(np.arctan(v / LAYER)) > 32)) if len(v) else 0.0
    points = np.vstack([p for _h, parts in layers for _part, p, _ in parts])
    turn = np.linspace(0, np.pi, 36, endpoint=False)
    spans = np.stack(
        [np.ptp(points @ np.array([[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]]), axis=0) for a in turn]
    )
    fits = bool(((spans.max(axis=1) <= 420) & (spans.min(axis=1) <= 297)).any())
    high = layers[-1][0] - layers[0][0] + LAYER
    return dict(tray=tray.k, ok=int(fits and high <= 361 and jump < NEW_LINE), layers=len(layers), high=round(high),
                fits=int(fits), waved=int(tray.waved), path_m=round(path / 1000, 1),
                kg=round((path - off) * BEAD * LAYER * KG, 3), hours=round(path / SPEED / 3600, 2),
                holes_m=round(off / 1000, 2), jump=round(jump, 1), travels=travels, sharp=round(sharp), wedge=round(wedge),
                **{f"lean_{k}": round(v, 4) for k, v in over.items()}, why="")  # fmt: skip


# ===== Print file =====
def print_file(layers):
    """The tray in PrintPath format: on the bed, tool straight down, extruder off on the way to a layer."""
    points = np.vstack([p for _h, parts in layers for _part, p, _ in parts])
    low, h0, out = points.min(axis=0) - 20, layers[0][0], []

    def add(p, h, index, on, speed, blend=0.0):
        frame = [
            [round(float(p[0] - low[0]), 2), round(float(p[1] - low[1]), 2), round(float(h), 2)],
            [-1, 0, 0],
            [0, 1, 0],
        ]
        out.append(
            dict(frame=frame, layer_index=index, speed=speed, blend_radius=round(float(blend), 2), is_extruder_on=on)
        )

    for index, (h, parts) in enumerate(layers):
        z = h - h0 + LAYER
        groups = []
        for q in parts:
            if not groups or q[0] == "brim" or np.linalg.norm(q[1][0] - groups[-1][-1][1][-1]) > NEW_LINE:
                groups.append([])
            groups[-1].append(q)
        for group in groups:
            line, on = np.vstack([p for _, p, _ in group]), np.concatenate([o for _, _, o in group])
            add(line[0], z + 5, index, False, TRAVEL)
            turned = np.r_[True, np.abs(np.cross(line[1:-1] - line[:-2], line[2:] - line[1:-1])) > 0.15, True]
            turned |= np.r_[True, on[1:] != on[:-1]] | np.r_[on[1:] != on[:-1], True] | (np.arange(len(line)) % 8 == 0)
            kept = line[turned]
            step = np.linalg.norm(np.diff(kept, axis=0), axis=1)
            blend = np.minimum(np.minimum(np.r_[0, step], np.r_[step, 0]) * 0.45, BLEND)  # the robot rounds the turns
            for p, flow, radius in zip(kept, on[turned], blend):
                add(p, z, index, bool(flow), SPEED, radius)
            add(line[-1], z + 5, index, False, TRAVEL)
    for at, where in ((out[0], 0), (out[-1], len(out))):
        lifted = json.loads(json.dumps(at))
        lifted["frame"][0][2] += 100
        out.insert(where, lifted)
    return {"printpoints": out}


def work(task):
    room, k = task
    tray = Tray(room, k)
    try:
        layers = tray.layers()
        row = check(tray, layers, tray.wedge)
        if (
            not row["ok"] and not row.get("fits", 1) and tray.on_side.any()
        ):  # too long for the bed: a loose strip instead
            tray.strip, tray.on_side = tray.strip | tray.on_side, tray.on_side & False
            layers = tray.layers()
            row = check(tray, layers, tray.wedge)
        row.update(tray.bolt_count)
        line = [
            np.column_stack([q, np.full(len(q), h)]) for h, parts in layers for part, q, _ in parts if part == "face"
        ]
        row["line"] = (np.vstack(line) @ np.array([tray.w, tray.d, tray.u]) + tray.centre).astype(np.float32)
        row["covers"] = sum(length(q)[-1] for q in line) * LAYER / 1e6
        return row
    except (ValueError, IndexError) as error:
        return dict(tray=k, ok=0, why=f"{type(error).__name__}: {error}"[:80])


def begin(task):
    try:
        return Tray(*task).begin()
    except (ValueError, IndexError):
        return -1e9


def places(task):
    try:
        tray = Tray(*task)
        return tray.places() if tray.layout() else []
    except (ValueError, IndexError):
        return []


def gaps(room, trays, rows):
    """Share of the face that no tray prints, and that is printed twice, where all neighbours were calculated too."""
    done = np.zeros(len(room["centre"]), bool)
    done[trays] = True
    pair = room["pair"]
    inner = done.copy()
    inner[pair[~done[pair[:, 1]], 0]] = inner[pair[~done[pair[:, 0]], 1]] = False
    faces = np.flatnonzero(inner[room["label"]])
    if not len(faces):
        return None
    corners = room["V"][room["Q"][faces]]
    at = [(i, j) for i in (0.25, 0.75) for j in (0.25, 0.75)]
    points = [
        (1 - i) * (1 - j) * corners[:, 0]
        + i * (1 - j) * corners[:, 1]
        + i * j * corners[:, 2]
        + (1 - i) * j * corners[:, 3]
        for i, j in at
    ]
    lines = [r["line"] for r in rows if "line" in r]
    name = np.repeat(np.arange(len(lines)), [len(v) for v in lines])
    distance, near = cKDTree(np.vstack(lines)).query(np.vstack(points), k=40)
    weight = np.tile(room["area"][faces], 4) / 4
    missing = distance[:, 0] > 6
    inside = np.stack(
        [(distance < 4) & (name[near] == name[near[:, :1]]), (distance < 2.5) & (name[near] != name[near[:, :1]])]
    )
    double = (inside[0].sum(axis=1) > 6) & (inside[1].sum(axis=1) > 6)
    return weight[missing].sum() / weight.sum(), weight[double].sum() / weight.sum(), np.vstack(points)[missing]


def prepare(source, target, option):
    d = dict(np.load(f"{source}/o2_{option}.npz"))
    with open(f"{source}/walls2.pkl", "rb") as f:
        walls = pickle.load(f)
    surface = [d[k] for k in ("V", "Q", "normal", "mid", "area", "is_wall", "cavity", "size", "panel")]
    label, axis, _fit, _lean, A, _sizes, up, _ = cut_standing(*surface, walls, **CUT)
    n = len(A)
    joints = find_joints(d, label, axis, up)
    chosen = place_bolts(joints)
    repair(joints, chosen, n)
    spot = np.array([e for c in chosen for e in c])
    with open(f"{target}/{option}_assembly.csv") as f:
        order = list(csv.DictReader(f))
    centre = np.stack([np.bincount(label, d["mid"][:, k] * d["area"], n) for k in range(3)], axis=1) / A[:, None]
    room = {k: d[k] for k in ("V", "Q", "normal", "mid", "area", "cavity", "second")}
    room.update(label=label, up=up, centre=centre, pair=joints["pair"], step=np.array([int(r["step"]) for r in order]))
    room.update(top=np.array([int(r["top_end"]) for r in order]))
    trays = joints["pair"][np.repeat(np.arange(len(chosen)), [len(c) for c in chosen])]
    earlier = room["step"][trays].argmin(axis=1)
    first = trays[np.arange(len(trays)), earlier]
    turned = axis[trays[:, 0]] != axis[trays[:, 1]]  # built in different directions: a loose strip
    with open(f"{target}/{option}_seats.csv") as f:
        beads = np.array([int(r["beads"]) for r in csv.DictReader(f)])
    with open(f"{target}/{option}_supports.csv") as f:
        supports = list(csv.DictReader(f))
    room.update(bolt_trays=trays, bolt_first=first, bolt_at=joints["at"][spot], beads=beads, turned=turned)
    room.update(bolt_id=np.arange(len(trays)))
    room.update(support_tray=np.array([int(r["tray"]) for r in supports]))
    room.update(support_at=np.array([[float(r[k]) for k in "xyz"] for r in supports]))
    return room, np.flatnonzero(corner_section(centre, walls)), n


def part_of_room(room, k):
    """Only what one tray needs, so that the processes stay small."""
    near = np.linalg.norm(room["mid"] - room["centre"][k], axis=1) < 900
    used, number = np.unique(room["Q"][near], return_inverse=True)
    small = {key: room[key][near] for key in ("normal", "mid", "area", "cavity", "second", "label")}
    mine, held = (room["bolt_trays"] == k).any(axis=1), room["support_tray"] == k
    small.update(V=room["V"][used], Q=number.reshape(-1, 4))
    small.update({
        key: room[key][mine]
        for key in ("bolt_at", "bolt_trays", "bolt_first", "beads", "turned", "bolt_id", "bolt_final")
        if key in room
    })
    small.update({key: room[key][held] for key in ("support_at", "support_tray")})
    small.update({key: room[key] for key in ("up", "centre", "step", "top", "begin") if key in room})
    return small


if __name__ == "__main__":
    source, target, option, which = sys.argv[1:5]
    room, section, n = prepare(source, target, option)
    trays = section if which == "section" else np.sort(np.random.default_rng(2).choice(n, 60, replace=False))
    with Pool(5) as pool:
        # the lower ends first, also of all neighbours and their neighbours
        around = trays
        for _ in range(2):
            around = np.unique(np.r_[around, room["pair"][np.isin(room["pair"], around).any(axis=1)].ravel()])
        ends = np.full(n, -1e9)
        ends[around] = pool.map(begin, [(part_of_room(room, k), k) for k in around.tolist()], chunksize=4)
        room["begin"] = ends
        # then the bolts of all trays and their neighbours, on the printed shape
        around = np.unique(np.r_[trays, room["pair"][np.isin(room["pair"], trays).any(axis=1)].ravel()])
        found = pool.map(places, [(part_of_room(room, k), k) for k in around.tolist()], chunksize=4)
        final = np.full(room["bolt_at"].shape, np.nan)
        for number, *at in (row for rows in found for row in rows):
            final[int(number)] = at
        room["bolt_final"] = final
        rows = pool.map(work, [(part_of_room(room, k), k) for k in trays.tolist()], chunksize=4)
    good = [r for r in rows if r["ok"]]
    open_ = gaps(room, trays, rows)
    with open(f"{target}/{option}_paths_{which}.csv", "w", newline="") as f:
        table = csv.DictWriter(f, [k for k in max(rows, key=len) if k != "line"], extrasaction="ignore")
        table.writeheader()
        table.writerows(rows)
    total = lambda key: sum(r[key] for r in good)
    print(f"{option}, {which}: {len(good)} of {len(rows)} trays have a path that passes")
    print(
        "   failed:",
        [(r["tray"], r["why"] or {k: r[k] for k in ("high", "fits", "jump")}) for r in rows if not r["ok"]][:8],
    )
    if open_:
        print(f"   inside the section: {open_[0]:.1%} of the face not printed, {open_[1]:.1%} printed twice")
    print(f"   {total('kg'):.0f} kg, {total('hours'):.0f} h at {SPEED:g} mm/s, {total('path_m') / 1000:.0f} km")
    some = [r for r in rows if "seats" in r]
    total_ = lambda key: sum(r[key] for r in some)
    print(f"   {total_('seats_ok')} of {total_('seats')} bolts, rods and anchors have a place in a channel")
    print(
        f"   joints: {total_('tongues')} bolts into a tongue, {total_('strips')} into a loose strip,"
        f" {total_('missing')} lost"
    )
    print(f"   trays held by fewer than 3 bolts, rods or anchors: {[r['tray'] for r in some if r['held'] < 3]}")
    for part in ("face", "infill", "back", "tongue", "pocket"):
        v = np.array([r[f"lean_{part}"] for r in good])
        print(f"   {part}: over 32 degrees {v.mean():.1%} of the line; {(v > 0.05).sum()} trays over 5 %")
    for key in ("jump", "travels", "sharp", "wedge"):
        v = np.array([r[key] for r in good])
        print(f"   {key}: median {np.median(v):.0f}, 95 % {np.percentile(v, 95):.0f}, most {v.max():.0f}")
    if which == "section":
        best = sorted(good, key=lambda r: abs(r["kg"] - np.median([q["kg"] for q in good])))[0]["tray"]
        layers = Tray(part_of_room(room, best), best).layers()
        with open(f"{target}/{option}_tray_{best}_printpoints.json", "w") as f:
            json.dump(print_file(layers), f)
        print("   print file of tray", best)
