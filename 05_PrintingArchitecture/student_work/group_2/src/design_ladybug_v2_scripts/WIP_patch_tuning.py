"""Adds the 7c speech tuning block to ceiling_landscape_v2.py (run once)."""
import os
HERE = os.path.dirname(os.path.abspath(__file__))
p = os.path.join(HERE, "ceiling_landscape_v2.py")
s = open(p, encoding="utf-8").read()

block = '''    # ===== Absorption per face: the panel's open area, or the tray cell's speech tuning (7c) =====
    cell_tune, cell_base, tune_lines = {}, {}, []
    if tuning_on and faces_rec:
        lib = tuning_library()
        speech = [bands.index(f) for f in TUNE_BANDS]
        A0, V0 = sp["absorption"], sp["volume"]
        P = sum(f_[1] for f_ in faces_rec)
        A_other = [A0[b] - alpha_concrete[b] * kept_plan for b in range(nb)]
        A_req = required_absorption(sp, V0)
        # mix: shares of the three tunings, closest to the target in the weakest speech band
        best_x, best_s = (1 / 3, 1 / 3, 1 / 3), None
        if A_req:
            for i2 in range(21):
                for i1 in range(21 - i2):
                    x = (1 - (i2 + i1) / 20, i1 / 20, i2 / 20)       # 500, 1000, 2000
                    cov = [(A_other[b] + P * sum(x[t] * lib[TUNE_BANDS[t]][2][b] for t in range(3))) / A_req[k_]
                           for k_, b in enumerate(speech)]
                    sc_ = (min(cov), sum(cov))
                    if best_s is None or sc_ > best_s:
                        best_x, best_s = x, sc_
        # speech reflections between talker / listener pairs, per face
        pts_t = talkers_in(sp)
        C = np.array([f_[7] for f_ in faces_rec]); Nn = np.array([f_[8] for f_ in faces_rec])
        w = np.zeros(len(faces_rec))
        cos_tol = math.cos(math.radians(reflect_tol_deg))
        n_pairs = 0
        for a_ in range(len(pts_t)):
            U = pts_t[a_][None, :] - C
            dU = np.sqrt((U * U).sum(1)); Uh = U / dU[:, None]
            for b_ in range(a_ + 1, len(pts_t)):
                if np.linalg.norm(pts_t[a_] - pts_t[b_]) > pair_max_mm:
                    continue
                n_pairs += 1
                Vv = pts_t[b_][None, :] - C
                dV = np.sqrt((Vv * Vv).sum(1)); Vh = Vv / dV[:, None]
                Bi = Uh + Vh
                Bi /= np.sqrt((Bi * Bi).sum(1))[:, None]
                hit = (Bi * Nn).sum(1) >= cos_tol
                w[hit] += 2.0 / ((dU[hit] + dV[hit]) / 1000.0) ** 2
        face_w.append(w)
        cell_w, cell_a, cell_f = {}, {}, {}
        for f_, wf in zip(faces_rec, w):
            ck = f_[0]
            cell_w[ck] = cell_w.get(ck, 0.0) + wf * f_[1]
            cell_a[ck] = cell_a.get(ck, 0.0) + f_[1]
            cell_f[ck] = cell_f.get(ck, 0.0) + f_[5] * f_[1]
        order = sorted(cell_a, key=lambda k_: (-cell_w[k_], k_))
        total_a = sum(cell_a.values())
        limits = [best_x[2], best_x[2] + best_x[1]]                # 2000 first, then 1000, then 500
        acc = 0.0
        for ck in order:
            share = acc / total_a
            fb = 2000 if share < limits[0] else (1000 if share < limits[1] else 500)
            D_t, sg_t, _al = lib[fb]
            cell_tune[ck] = (fb, D_t, sg_t)
            cell_base[ck] = max(2.0, D_t - cell_f[ck] / cell_a[ck])
            acc += cell_a[ck]
        reflective = sum(1 for ck in cell_a if cell_w[ck] > 0)
        tune_lines.append(f"    tuning mix 500 / 1000 / 2000 Hz: {best_x[0]:.0%} / {best_x[1]:.0%} / {best_x[2]:.0%} of the ceiling"
                          + (f" (weakest speech band reaches {best_s[0]:.0%} of its DIN target)" if best_s else " (no target: equal shares)")
                          + f" | {len(pts_t)} talker points, {n_pairs} pairs, {reflective} of {len(cell_a)} cells carry speech reflections")
    cells = {}
    A_faces = [0.0] * nb
    for (ck, area, plan, cav, hh, fold, room_up, cen, nrm) in faces_rec:
        if ck in cell_tune:
            fb, D_t, sg_t = cell_tune[ck]
            cav = min(max_cavity_mm, min(cell_base[ck], room_up) + fold)
            al = alpha_at(cav, sg_t)
        else:
            al = alpha_at(cav)
        A_faces = [A_faces[b] + al[b] * area for b in range(nb)]
        cl = cells.setdefault(ck, [0.0, [0.0] * nb, 0.0, 0.0])
        cl[0] += area
        cl[1] = [cl[1][b] + al[b] * area for b in range(nb)]
        cl[2] += cav * area
        cl[3] += hh * area
    # tuning map: one coloured quad per tray cell at its mean height
    tmap = rg.Mesh()
    colours = {2000: sd.Color.FromArgb(220, 60, 60), 1000: sd.Color.FromArgb(240, 170, 40), 500: sd.Color.FromArgb(60, 110, 220)}
    for ck, (area_, _al, _cv, h_sum) in cells.items():
        zc = z_top - h_sum / area_ - 5
        xa, ya = x0 + ck[0] * tray_x_mm, y0 + ck[1] * tray_y_mm
        k0 = tmap.Vertices.Count
        for px, py in ((xa, ya), (xa + tray_x_mm, ya), (xa + tray_x_mm, ya + tray_y_mm), (xa, ya + tray_y_mm)):
            tmap.Vertices.Add(px, py, zc)
            tmap.VertexColors.Add(colours.get(cell_tune.get(ck, (0,))[0], sd.Color.FromArgb(160, 160, 160)))
        tmap.Faces.AddFace(k0, k0 + 1, k0 + 2, k0 + 3)
    tmap.Transform(to_world)
    tuning_maps.append(tmap)
    bands_out.append([cell_tune.get(ck, (0,))[0] for ck in sorted(cells)])
    space_faces.append(faces_rec)
'''
anchor = "    mesh.Flip(True, True, True)  # faces point down into the room\n"
assert anchor in s
s = s.replace(anchor, block + anchor, 1)

helpers = '''TUNE_BANDS = (500, 1000, 2000)


def tuning_library():
    """Best (cavity D, open area sigma) for each speech band, from the panel model (cached)."""
    key = ("lib", kind, round(opening_mm, 3), round(thickness_mm, 3), tune_cav_min_mm, max_cavity_mm, tune_open_min_pct,
           tune_open_max_pct, tuple(bands), round(c, 3))
    if key in tables:
        return tables[key]
    sigmas = [x for x in (0.5, 0.75, 1, 1.5, 2, 3, 4, 5, 7, 10, 15, 20) if tune_open_min_pct <= x <= tune_open_max_pct] or [open_pct]
    depths = list(range(int(tune_cav_min_mm), int(max_cavity_mm) + 1, 5))
    lib_ = {}
    for fb in TUNE_BANDS:
        b = bands.index(fb)
        best = max((alpha_at(D, sg)[b], -D, sg) for D in depths for sg in sigmas)
        lib_[fb] = (-best[1], best[2], alpha_at(-best[1], best[2]))
    tables[key] = lib_
    return lib_


def required_absorption(sp, V0):
    """DIN 18041 absorption needed per speech band for this space (None: no target)."""
    t = None
    for key_, v in spec["acoustics"].get("targets", {}).items():
        if key_ in sp["name"]:
            t = v
            break
    if t is None:
        t = spec["acoustics"].get("default_target", "none")
    H = soffit_mm / 1000
    if t in ("B3", "B4", "B5"):
        kb = {"B3": 3.13, "B4": 2.13, "B5": 1.47}[t]
        need = 1 / (kb + 4.69 * math.log10(H)) if H > 2.5 else {"B3": 0.20, "B4": 0.25, "B5": 0.30}[t]
        return [need * V0 for _ in TUNE_BANDS]
    if t == "A3":
        T = 0.32 * math.log10(V0) - 0.17
        return [k_sab * V0 / T - 4 * air[bands.index(f)] * V0 for f in TUNE_BANDS]
    return None


def talkers_in(sp):
    """Talker / listener points (local mm, at talker_height_mm) inside the space: given points, or a grid over its zones."""
    xs_, ys_ = [x * 1000 for x in sp["corners"][0]], [y * 1000 for y in sp["corners"][1]]
    edges_ = list(zip(list(zip(xs_, ys_)), list(zip(xs_[1:] + xs_[:1], ys_[1:] + ys_[:1]))))

    def in_poly(x, y):
        odd = False
        for (ax_, ay_), (bx_, by_) in edges_:
            if (ay_ > y) != (by_ > y) and x < ax_ + (y - ay_) * (bx_ - ax_) / (by_ - ay_):
                odd = not odd
        return odd
    pts_ = []
    given = [str(s_) for s_ in (talker_points or []) if s_ is not None and str(s_).strip() and not str(s_).strip().startswith("#")]
    if given:
        for s_ in given:
            v = [float(x) for x in s_.replace(";", ",").split(",")]
            if in_poly(v[0], v[1]):
                pts_.append((v[0], v[1]))
    else:
        for z in spec["zones"]:
            x0_, y0_, x1_, y1_ = z["rect"]
            if not in_poly((x0_ + x1_) / 2, (y0_ + y1_) / 2):
                continue
            nx_ = max(1, int((x1_ - x0_) // talker_spacing_mm)); ny_ = max(1, int((y1_ - y0_) // talker_spacing_mm))
            for i in range(nx_):
                for j in range(ny_):
                    pts_.append((x0_ + (i + 0.5) * (x1_ - x0_) / nx_, y0_ + (j + 0.5) * (y1_ - y0_) / ny_))
    return [np.array([x, y, z0 + talker_height_mm]) for x, y in pts_]


tuning_maps, bands_out, face_w, space_faces = [], [], [], []

'''
anchor2 = "# ===== Mesh every space =====\n"
assert anchor2 in s
s = s.replace(anchor2, helpers + anchor2, 1)

old = '''    lines.append("    ceiling A m2 " + " | ".join(f"{bands[b]}: {A_faces[b]:5.1f}" for b in range(nb)))'''
assert old in s
s = s.replace(old, '''    lines += tune_lines
''' + old)
old = '''lines.insert(0, f"tray base cavity {base_cavity_mm:.0f} mm |'''
assert old in s
s = s.replace(old, '''if tuning_on:
    lib_ = tuning_library()
    lines.insert(0, "speech tunings (cavity D, open area -> alpha 500 / 1000 / 2000 Hz): " + " | ".join(
        f"{fb} Hz: D {lib_[fb][0]:.0f} mm, {lib_[fb][1]:g} % -> {lib_[fb][2][bands.index(500)]:.2f} / {lib_[fb][2][bands.index(1000)]:.2f} / {lib_[fb][2][bands.index(2000)]:.2f}"
        for fb in TUNE_BANDS))
lines.insert(0, f"tray base cavity {base_cavity_mm:.0f} mm{' (set per cell by the speech tuning)' if tuning_on else ''} |''')
old = '''cell_alpha, cell_cavity, cell_drop = th.list_to_tree(c_alpha), th.list_to_tree(c_cav), th.list_to_tree(c_drop)'''
assert old in s
s = s.replace(old, old + '''
cell_band, tuning_map = th.list_to_tree(bands_out), tuning_maps''')
open(p, "w", encoding="utf-8").write(s)
print("ok", s.count("faces_rec"), "tuning_library()" in s)
