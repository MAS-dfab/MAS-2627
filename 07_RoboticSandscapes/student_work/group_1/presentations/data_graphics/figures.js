// Figures: each entry in DRAW has draw(DATA, options) -> one SVG in the 16:9 board frame (1600 x 900 units),
// its options (colours, layers), and for some figures parts() (single images to export) and info() (labels to copy).
// No titles inside the images (they go on the board); colours are written as plain values so exported SVGs keep them.

// 1. Frame, inks and fixed drawing values (not design values: they only set the look)
const W = 1600, H = 900;
const NS = "http://www.w3.org/2000/svg";
const FONT = "Arial, Helvetica, sans-serif";   // all text: titles bold (TT), labels and subtitles regular (T, TH), comments italic (TN)
const INK = "#191919", INK2 = "#666666", INK3 = "#a3a3a3", RULE = "#e3e3e3", SURFACE = "#ffffff";
const SIZE = 15;                  // label size in frame units
const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
const BOX = {x: 401, y: 599};     // inside of the sand box [mm] (settings.json box)
const DEPTH_MAX = 35;             // depth shading range [mm]: darkest at and beyond this
const SIDE = 40;                  // triangle side of the heads [mm] when a job file does not give its own
const TURNS = {hexagon: 0, triangle: 90, rhombus: 120};   // head outline turns in the frame [deg], from 9 Dec 15:30 on (fitted by shared corners)
// C1 panels: job versions shown, where each ran (data/log/project_log.md, Handover), and own turns where a version used other ones
const C1_PANELS = [
    {file: "2026-12-02_1221_9b68a86", ran: "fake robot"},
    {file: "2026-12-04_2208_a82e568", ran: "fake robot"},
    {file: "2026-12-05_2156_c58edce", ran: "fake robot"},
    {file: "2026-12-07_1759_1b4810a", ran: "real robot"},
    {file: "2026-12-08_1147_a031a22", ran: "RobotStudio"},
    {file: "2026-12-09_0145_9af8452", ran: "not run", turns: {hexagon: 0, triangle: 30, rhombus: 30}},
    {file: "2026-12-11_2025_1bd0100", ran: "real robot"},
    {file: "2026-12-14_0953_e405dbd", ran: "real robot"},
    {file: "2026-12-14_1559_8812c05", ran: "fake robot"},
];
const FULL_JOB = 60;              // D1: a real run with at least this many operations counts as a full stamping job
const LENSES = ["design", "robot", "tools", "code", "process"];
const TRACKS = ["Robot", "Process", "Master GH", "Sender", "Tools"];

// DEFINITIONS
function polar(r, deg) {
    return [r * Math.cos(deg * Math.PI / 180), r * Math.sin(deg * Math.PI / 180)];
}

function S(tag, attrs = {}, ...children) {
    // one SVG element: S("rect", {x: 0, y: 0, width: 10, height: 10})
    const node = document.createElementNS(NS, tag);
    for (const [k, v] of Object.entries(attrs)) if (v !== undefined && v !== null) node.setAttribute(k, v);
    for (const c of children) node.append(c);
    return node;
}

function T(x, y, str, attrs = {}) {
    // one label in the board font
    return S("text", {x, y, "font-family": FONT, "font-size": SIZE, fill: INK2, ...attrs}, String(str));
}

function TT(x, y, str, attrs = {}) {
    // a title: bold Arial
    return T(x, y, str, {fill: INK, ...attrs, "font-weight": "bold"});
}

function TN(x, y, str, attrs = {}) {
    // a comment (source, note, key): italic Arial
    return T(x, y, str, {...attrs, "font-style": "italic"});
}

function TH(x, y, str, attrs = {}) {
    // a label with a white halo, readable where lines run behind it
    return T(x, y, str, {stroke: SURFACE, "stroke-width": 4, "stroke-linejoin": "round", "paint-order": "stroke", ...attrs});
}

function textWidth(str, size = SIZE) {
    // estimate, good enough to keep labels apart
    return String(str).length * size * 0.53;
}

function frame(label, w = W, h = H) {
    // the root with a white background (exports keep it)
    const svg = S("svg", {xmlns: NS, viewBox: `0 0 ${w} ${h}`, width: w, height: h, role: "img", "aria-label": label});
    svg.append(S("rect", {x: 0, y: 0, width: w, height: h, fill: SURFACE}));
    return svg;
}

function linear(d0, d1, r0, r1) {
    return v => r0 + (v - d0) / (d1 - d0) * (r1 - r0);
}

function niceTicks(max, count = 5) {
    // 0 .. a round number at or above max, in 1 / 2 / 5 steps
    const raw = max / count, mag = Math.pow(10, Math.floor(Math.log10(raw || 1)));
    const step = [1, 2, 5, 10].map(m => m * mag).find(s => s >= raw);
    const ticks = [];
    for (let v = 0; v <= max + step * 0.999; v += step) ticks.push(Math.round(v * 1e6) / 1e6);
    return ticks;
}

function dayNumber(day) {
    // "2026-12-07" -> whole days since 1970, for spacing
    return Math.round(Date.UTC(+day.slice(0, 4), +day.slice(5, 7) - 1, +day.slice(8, 10)) / 86400000);
}

function dayOf(n) {
    return new Date(n * 86400000).toISOString().slice(0, 10);
}

function dayLabel(day, withMonth = true) {
    return `${+day.slice(8, 10)}${withMonth ? " " + MONTHS[+day.slice(5, 7) - 1] : ""}`;
}

function mix(a, b, t) {
    // colour between hex a and hex b, t 0..1
    const p = h => [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16));
    const [ca, cb] = [p(a), p(b)];
    return "#" + ca.map((v, i) => Math.round(v + (cb[i] - v) * t).toString(16).padStart(2, "0")).join("");
}

function shade(depth, o) {
    // depth [mm] -> colour between the light and dark depth colours
    return mix(o.light, o.dark, Math.max(0, Math.min(1, depth / DEPTH_MAX)));
}

function centred(x, str, left, right, size = SIZE) {
    // a label centred on x, kept inside [left, right]: returns the x and anchor to use
    const w = textWidth(str, size);
    if (x + w / 2 > right) return {x: right, anchor: "end"};
    if (x - w / 2 < left) return {x: left, anchor: "start"};
    return {x, anchor: "middle"};
}

function rows(items, start, end) {
    // greedy rows: each item goes into the first row where it does not overlap; returns the row per item
    const ends = [];
    return items.map(it => {
        let r = ends.findIndex(e => start(it) >= e);
        if (r < 0) { r = ends.length; ends.push(0); }
        ends[r] = end(it);
        return r;
    });
}

function countBy(list, key, value = () => 1) {
    const out = {};
    for (const r of list) out[key(r)] = (out[key(r)] || 0) + value(r);
    return out;
}

function range(values, digits = 1) {
    // "12.5-25.0", one value, or ""
    if (!values.length) return "";
    const [a, b] = [Math.min(...values), Math.max(...values)];
    return a === b ? a.toFixed(digits) : `${a.toFixed(digits)} to ${b.toFixed(digits)}`;
}

// 2. B1 Timeline: one numeric series as a line, with the events and the phases as layers on the same days
const B1_SERIES = {
    commits: {label: "commits per day", zero: true, values: D => countBy(D.commits, r => r.day)},
    files: {label: "files changed per day", zero: true, values: D => countBy(D.activity, r => r.day)},
    python: {label: "pipeline Python [lines]", zero: false, values: D => {
        // the log's own count where it exists (from 8 Dec), the Git count before
        const logDays = new Set(D.codeMetrics.filter(r => r.source === "log").map(r => r.day));
        return countBy(D.codeMetrics.filter(r => r.source === "log" || !logDays.has(r.day)), r => r.day, r => num(r.lines));
    }},
    runs: {label: "robot runs per day", zero: true, values: D => countBy(D.runs, r => r.day)},
    minutes: {label: "minutes of robot runs per day", zero: true, values: D => countBy(D.runs, r => r.day, r => num(r.actual_min))},
};

function drawB1(D, o) {
    const svg = frame("Timeline: one measure per day, with events and phases");
    const series = B1_SERIES[o.series] || B1_SERIES.commits;
    const days = [...D.commits.map(c => c.day), ...D.events.map(e => e.date), ...D.tracks.map(t => t.start), D.lastDay].filter(Boolean).sort();
    const d0 = dayNumber(days[0]), d1 = dayNumber(D.lastDay);
    const L = 150, R = 40, col = (W - L - R) / (d1 - d0 + 1);
    const x = day => L + (dayNumber(day) - d0 + 0.5) * col;

    // events layer: rows of labels at the top, a line from each down to the axis, one colour per lens
    const events = o.events ? D.events.filter(e => LENSES.includes(e.lens)).sort((a, b) => a.date.localeCompare(b.date)) : [];
    const left = e => x(e.date) + 14 + textWidth(e.title) > W - R;
    const evRow = rows(events, e => (left(e) ? x(e.date) - 14 - textWidth(e.title) : x(e.date) - 6),
                       e => (left(e) ? x(e.date) + 6 : x(e.date) + 14 + textWidth(e.title)) + 12);
    const ROW = 22, evTop = 62;
    const plotTop = events.length ? evTop + (Math.max(...evRow) + 1) * ROW + 16 : 70;

    // phases layer: below the axis or inside the graph; one row per track (more where phases overlap)
    const tracks = o.phases ? TRACKS.filter(t => D.tracks.some(p => p.track === t)) : [];
    const trackRows = tracks.map(t => {
        const phases = D.tracks.filter(p => p.track === t).sort((a, b) => a.start.localeCompare(b.start));
        return {track: t, phases, row: rows(phases, p => x(p.start), p => x(p.end) - 0.1)};
    });
    const BAND = 48;
    const bandH = trackRows.reduce((h, t) => h + (Math.max(...t.row) + 1) * BAND, 0);
    const inside = o.phasePos === "inside";
    const axisY = tracks.length && !inside ? H - 34 - bandH - 26 : H - 60;

    // the line: one measure per day; days without a value are left out (or 0 where the measure counts things)
    const values = series.values(D);
    const points = [];
    for (let n = d0; n <= d1; n++) {
        const day = dayOf(n);
        if (values[day] !== undefined) points.push([day, values[day]]);
        else if (series.zero) points.push([day, 0]);
    }
    const ticks = niceTicks(Math.max(...points.map(p => p[1])));
    const y = linear(0, ticks[ticks.length - 1], axisY, plotTop + 10);
    for (const t of ticks) {
        svg.append(S("line", {x1: L, x2: W - R, y1: y(t), y2: y(t), stroke: t === 0 ? INK2 : RULE}));
        svg.append(T(L - 14, y(t) + 5, t.toLocaleString("en"), {"text-anchor": "end"}));
    }
    svg.append(T(L, plotTop - 2, series.label, {fill: INK}));

    // phases: bar at the bottom of each band, label on the line above it (or one line higher where it would touch the last label)
    const drawPhases = (top, alpha) => {
        let ty = top;
        for (const {track, phases, row} of trackRows) {
            const colour = o[`track_${track}`] || INK2, labelEnd = {};
            if (inside) svg.append(TH(L + 6, ty + BAND - 20, track, {fill: INK2, "font-size": SIZE - 2}));
            else svg.append(T(L - 14, ty + BAND - 8, track, {"text-anchor": "end"}));
            phases.forEach((p, k) => {
                const py = ty + row[k] * BAND + BAND - 15, x0 = x(p.start), x1 = p.open ? x(p.end) + col * 0.5 : x(p.end);
                const op = (k % 2 ? 0.55 : 1) * alpha;
                svg.append(S("rect", {x: x0, y: py, width: Math.max(4, x1 - x0), height: 7, fill: colour, "fill-opacity": op},
                    S("title", {}, `${track}: ${p.label}, ${dayLabel(p.start)} to ${p.open ? "now" : dayLabel(p.end)}`)));
                if (p.open) svg.append(S("path", {d: `M${x1},${py - 4} L${x1 + 9},${py + 3.5} L${x1},${py + 11} Z`, fill: colour, "fill-opacity": op}));
                const key = `${row[k]}`, up = x0 < (labelEnd[key] ?? -Infinity) + 10;
                svg.append(TH(x0, up ? py - 22 : py - 6, p.label, {fill: INK, "font-size": SIZE - 1}));
                labelEnd[key] = up ? labelEnd[key] : x0 + textWidth(p.label, SIZE - 1);
            });
            ty += (Math.max(...row) + 1) * BAND;
        }
    };
    if (tracks.length && inside) drawPhases(axisY - bandH, 0.45);

    // event lines first (under everything), then their dots and labels on top
    const evX = events.map((e, k) => x(e.date) + events.slice(0, k).filter(f => f.date === e.date).length * 4);
    events.forEach((e, k) => svg.append(S("line", {x1: evX[k], x2: evX[k], y1: evTop + evRow[k] * ROW + 4, y2: axisY,
        stroke: o[`lens_${e.lens}`] || INK, "stroke-width": 1.2, "stroke-opacity": 0.75})));
    events.forEach((e, k) => {
        const ex = evX[k], ey = evTop + evRow[k] * ROW;
        svg.append(S("circle", {cx: ex, cy: ey, r: 4.5, fill: o[`lens_${e.lens}`] || INK}, S("title", {}, `${dayLabel(e.date)}: ${e.title}. ${e.detail} (${e.source})`)));
        svg.append(left(e) ? TH(ex - 10, ey + 5, e.title, {fill: INK, "text-anchor": "end"}) : TH(ex + 10, ey + 5, e.title, {fill: INK}));
    });
    if (events.length) {
        // lens key in the top line
        let kx = L;
        for (const lens of LENSES) {
            svg.append(S("rect", {x: kx, y: 16, width: 12, height: 12, rx: 2, fill: o[`lens_${lens}`]}), T(kx + 18, 27, lens));
            kx += 30 + textWidth(lens);
        }
    }

    // the line with dots; the highest value and the last value labelled
    svg.append(S("polyline", {points: points.map(([d, v]) => `${x(d)},${y(v)}`).join(" "), fill: "none", stroke: o.line, "stroke-width": 2.5, "stroke-linejoin": "round"}));
    const most = Math.max(...points.map(p => p[1]));
    points.forEach(([d, v], k) => {
        svg.append(S("circle", {cx: x(d), cy: y(v), r: 4.5, fill: o.line, stroke: SURFACE, "stroke-width": 2}, S("title", {}, `${dayLabel(d)}: ${v.toLocaleString("en")} ${series.label}`)));
        if (o.values && (v === most || k === points.length - 1)) svg.append(TH(x(d), y(v) - 12, v.toLocaleString("en"), {"text-anchor": "middle", fill: INK}));
    });

    // day axis: every day, the month at the first day and where it changes
    for (let n = d0; n <= d1; n++) {
        const day = dayOf(n), first = n === d0 || day.slice(8, 10) === "01";
        svg.append(T(x(day), axisY + 22, dayLabel(day, first), {"text-anchor": "middle", fill: first ? INK : INK2}));
    }
    if (tracks.length && !inside) drawPhases(axisY + 62, 1);
    return svg;
}

// 3. C1 Plan views: chosen job versions in the box (robot side at the bottom), shaded by stamp depth
function headPoints(shape, side) {
    // stamp outline in its frame's own x/y [mm], from the head's triangle side
    const h = side * Math.sqrt(3) / 2;
    if (shape === "hexagon") return [0, 60, 120, 180, 240, 300].map(a => polar(side, a));
    if (shape === "triangle") return [0, 120, 240].map(a => polar(side / Math.sqrt(3), a));
    return [[h, 0], [0, side / 2], [-h, 0], [0, -side / 2]];
}

function stampOutline(op, side, turns) {
    // the head outline at its frame: turned by the head's turn plus roll, in the frame's own x/y (z points into the sand)
    const [o, xa, ya] = op.frame, shape = op.params.stamp_shape;
    const t = (op.roll + turns[shape]) * Math.PI / 180;
    return headPoints(shape, side).map(([px, py]) => {
        const u = px * Math.cos(t) - py * Math.sin(t), v = px * Math.sin(t) + py * Math.cos(t);
        return [o[0] + u * xa[0] + v * ya[0], o[1] + u * xa[1] + v * ya[1]];
    });
}

function jobSummary(ops) {
    // "129 stamps", "5 carving curves + 200 stamps", ...
    const carve = ops.filter(o => o.type === "CarvePath").length;
    const stamps = ops.filter(o => o.params && (o.params.stamp_shape || ["Press", "Rock", "MultiToolStamp"].includes(o.type))).length;
    const other = ops.length - carve - stamps;
    return [carve && `${carve} carving curves`, stamps && `${stamps} stamps`, other > 0 && `${other} presses / digs`].filter(Boolean).join(" + ");
}

function drawJob(g, ops, to, s, side, turns, o) {
    // every operation of one job, in plan
    for (const op of ops) {
        const p = op.params || {}, f0 = op.frame[0];
        if (p.stamp_shape && turns[p.stamp_shape] !== undefined) {
            const pts = stampOutline(op, side, turns).map(([px, py]) => to(px, py).join(",")).join(" ");
            g.append(S("polygon", {points: pts, fill: shade(p.depth || 0, o), stroke: o.outline, "stroke-width": 0.6, "stroke-linejoin": "round"},
                S("title", {}, `${p.stamp_shape}, depth ${(p.depth || 0).toFixed(1)} mm, tilt ${(p.tilt || 0).toFixed(1)}°`)));
        } else if (op.type === "CarvePath") {
            const pts = (p.stations || []).map(st => to(st.frame[0][0], st.frame[0][1]).join(",")).join(" ");
            g.append(S("polyline", {points: pts, fill: "none", stroke: o.carve, "stroke-width": 1.6, "stroke-linejoin": "round", "stroke-linecap": "round"}));
        } else if (op.type === "MultiToolStamp") {
            for (const st of p.strokes || []) {
                const [cx, cy] = to(st.surface_frame[0][0], st.surface_frame[0][1]);
                g.append(S("circle", {cx, cy, r: 4 * s, fill: o.outline}));
            }
        } else if (op.type === "Rock") {
            // blade stamps: a short line along the blade (frame x)
            const xa = op.frame[1], [ax, ay] = to(f0[0] - 8 * xa[0], f0[1] - 8 * xa[1]), [bx, by] = to(f0[0] + 8 * xa[0], f0[1] + 8 * xa[1]);
            g.append(S("line", {x1: ax, y1: ay, x2: bx, y2: by, stroke: o.carve, "stroke-width": 1.2, "stroke-linecap": "round"}));
        } else {
            const [cx, cy] = to(f0[0], f0[1]);
            g.append(S("circle", {cx, cy, r: 6 * s, fill: shade(p.depth || 0, o), stroke: o.outline, "stroke-width": 0.6}, S("title", {}, `${op.type}, depth ${p.depth} mm`)));
        }
    }
}

function c1Panels(D) {
    // the chosen versions that are loaded, each with its head side and turns
    return C1_PANELS.map(c => ({...c, job: D.jobs.find(j => j.file.startsWith(c.file))})).filter(c => c.job)
        .map(c => ({...c, side: c.job.side || SIDE, turns: c.turns || TURNS}));
}

function boxPanel(g, c, ox, oy, s, o) {
    // one box with its job, top view, robot side at the bottom (box x up, box y to the left)
    const to = (bx, by) => [ox + (BOX.y - by) * s, oy + (BOX.x - bx) * s];
    g.append(S("rect", {x: ox, y: oy, width: BOX.y * s, height: BOX.x * s, fill: "none", stroke: o.box, "stroke-width": 1}));
    drawJob(g, c.job.operations, to, s, c.side, c.turns, o);
}

function drawC1(D, o) {
    const svg = frame("Plan views of the jobs in the sand box");
    const panels = c1Panels(D);
    const cols = 3, KEY = o.key ? 46 : 10, LAB = o.labels ? 66 : 28;
    const cellW = W / cols, cellH = (H - KEY) / Math.ceil(panels.length / cols);
    const s = Math.min((cellW - 60) / BOX.y, (cellH - LAB) / BOX.x);
    panels.forEach((c, k) => {
        const bw = BOX.y * s, bh = BOX.x * s;
        const ox = (k % cols) * cellW + (cellW - bw) / 2, oy = Math.floor(k / cols) * cellH + 14;
        const g = S("g", {});
        boxPanel(g, c, ox, oy, s, o);
        // line 1: when and where it ran; line 2: what is in it
        if (o.labels) g.append(T(ox, oy + bh + 20, `${dayLabel(c.job.day)} ${c.job.time}`, {fill: INK}),
                               T(ox + bw, oy + bh + 20, c.ran, {"text-anchor": "end", fill: c.ran === "real robot" ? o.ran : INK3}),
                               T(ox, oy + bh + 39, jobSummary(c.job.operations), {"font-size": SIZE - 1}));
        g.append(S("title", {}, `${c.job.file} (commit ${c.job.commit})`));
        svg.append(g);
    });
    if (o.key) {
        // depth key along the bottom
        const kx = W - 40 - 300, ky = H - 26;
        for (let i = 0; i < 30; i++) svg.append(S("rect", {x: kx + i * 10, y: ky - 10, width: 10.5, height: 10, fill: shade(i / 30 * DEPTH_MAX, o)}));
        svg.append(T(kx - 10, ky, "stamp depth", {"text-anchor": "end"}));
        for (const d of [0, 10, 20, 30]) svg.append(T(kx + d / DEPTH_MAX * 300, ky + 18, d === 30 ? "30 mm" : d, {"text-anchor": "middle", "font-size": SIZE - 2}));
        svg.append(TN(40, ky, "Top view, robot side at the bottom; box inside 401 × 599 mm", {"font-size": SIZE - 1}));
    }
    return svg;
}

function partsC1(D, o) {
    // each panel alone, no labels: the box at 2 units per mm plus a small margin
    const M = 12, s = 2;
    return c1Panels(D).map((c, k) => {
        const svg = frame(`Job ${c.job.file}`, BOX.y * s + 2 * M, BOX.x * s + 2 * M);
        const g = S("g", {});
        boxPanel(g, c, M, M, s, o);
        svg.append(g);
        return {name: `C1_${k + 1}_${c.job.day}_${c.job.time.replace(":", "")}_${c.job.commit}`, label: `${k + 1}  ${dayLabel(c.job.day)} ${c.job.time}`, svg};
    });
}

function infoC1(D) {
    // the facts behind each panel, ready to copy into slide texts
    const columns = ["Panel", "Date", "Time", "Commit", "Job file", "Contents", "Heads", "Depth [mm]", "Tilt [deg]", "Sand Z [mm]", "Ran on"];
    const rowsOut = c1Panels(D).map((c, k) => {
        const ops = c.job.operations, p = ops.map(op => op.params || {});
        const heads = countBy(p.filter(q => q.stamp_shape), q => q.stamp_shape);
        const press = ops.filter(op => op.type === "Press").map(op => op.frame[0][2]);
        return [k + 1, dayLabel(c.job.day), c.job.time, c.job.commit, `${c.job.source}.json`, jobSummary(ops),
                Object.entries(heads).map(([h, n]) => `${n} ${n > 1 ? {hexagon: "hexagons", rhombus: "rhombi", triangle: "triangles"}[h] : h}`).join(", "),
                range(p.filter(q => q.depth !== undefined && !q.stations).map(q => q.depth)),
                range(p.filter(q => q.tilt !== undefined).map(q => q.tilt)), range(press), c.ran];
    });
    return {columns, rows: rowsOut};
}

// 4. Shared pieces for the run and day charts
const PALETTE = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"];   // validated categorical order, never cycled
const RUN_FILTER = {full: r => r.where === "real" && num(r.operations) >= FULL_JOB, real: r => r.where === "real", all: () => true};

function runBands(runs, L, R, GAP) {
    // x per run: runs in order, one band per day with a gap between days
    const days = [...new Set(runs.map(r => r.day))];
    const slot = (W - L - R - GAP * (days.length - 1)) / Math.max(1, runs.length);
    const xOf = new Map(), bands = [];
    let cursor = L;
    for (const day of days) {
        const own = runs.filter(r => r.day === day), x0 = cursor;
        own.forEach((r, k) => xOf.set(r.run, x0 + (k + 0.5) * slot));
        cursor += own.length * slot;
        bands.push({day, x0, x1: cursor, n: own.length});
        cursor += GAP;
    }
    return {xOf, bands, slot};
}

function grid(svg, ticks, y, L, R, fmt = t => t.toLocaleString("en")) {
    // horizontal grid lines with their values at the left; the zero line darker
    for (const t of ticks) {
        svg.append(S("line", {x1: L, x2: W - R, y1: y(t), y2: y(t), stroke: t === 0 ? INK2 : RULE}));
        svg.append(T(L - 14, y(t) + 5, fmt(t), {"text-anchor": "end"}));
    }
}

function dayRange(first, last) {
    const out = [];
    for (let n = dayNumber(first); n <= dayNumber(last); n++) out.push(dayOf(n));
    return out;
}

// 5. D1 Time per run: estimated and actual minutes (top) and their ratio (bottom), on the same runs
function minutesPanel(svg, runs, xOf, [top, bottom], o, R) {
    const ticks = niceTicks(Math.max(...runs.map(r => Math.max(num(r.actual_min), num(r.planned_min)))), 4);
    const y = linear(0, ticks[ticks.length - 1], bottom, top);
    grid(svg, ticks, y, 110, R);
    svg.append(TT(96, top - 22, "minutes per run", {fill: INK}));
    if (o.gaps) for (const r of runs) svg.append(S("line", {x1: xOf.get(r.run), x2: xOf.get(r.run), y1: y(num(r.planned_min)), y2: y(num(r.actual_min)), stroke: RULE, "stroke-width": 6}));
    const ends = [];
    for (const [key, colour, name] of [["planned_min", o.estimate, "estimated (job file)"], ["actual_min", o.actual, "actual (robot)"]]) {
        svg.append(S("polyline", {points: runs.map(r => `${xOf.get(r.run)},${y(num(r[key]))}`).join(" "), fill: "none", stroke: colour, "stroke-width": 2.5, "stroke-linejoin": "round"}));
        for (const r of runs) svg.append(S("circle", {cx: xOf.get(r.run), cy: y(num(r[key])), r: 4.5, fill: colour, stroke: SURFACE, "stroke-width": 2},
            S("title", {}, `${r.run} (${r.where}, ${r.operations} operations): estimated ${r.planned_min} min, actual ${r.actual_min} min`)));
        ends.push([y(num(runs[runs.length - 1][key])), name, colour]);
    }
    // line names at the right end, pushed apart when close
    ends.sort((a, b) => a[0] - b[0]);
    if (ends[1][0] - ends[0][0] < 22) { ends[0][0] -= 11; ends[1][0] += 11; }
    for (const [ly, name, colour] of ends) svg.append(S("rect", {x: W - R + 14, y: ly - 6, width: 12, height: 12, rx: 2, fill: colour}), T(W - R + 32, ly + 5, name, {fill: INK}));
    const plan = runs.reduce((s, r) => s + num(r.planned_min), 0), act = runs.reduce((s, r) => s + num(r.actual_min), 0);
    svg.append(T(W - R, top - 22, `${runs.length} runs: ${plan.toFixed(0)} min estimated, ${act.toFixed(0)} min actual (${(act / plan).toFixed(2)}×)`, {"text-anchor": "end", fill: INK}));
}

function ratioPanel(svg, runs, xOf, [top, bottom], o, R) {
    const max = Math.max(1.6, ...runs.map(r => num(r.actual_vs_planned)));
    const y = linear(0.9, Math.ceil(max * 2) / 2, bottom, top);
    const ticks = [];
    for (let v = 1; v <= Math.ceil(max * 2) / 2 + 1e-9; v += 0.5) ticks.push(v);
    grid(svg, ticks, y, 110, R, t => `${t.toFixed(1)}×`);
    svg.append(TT(96, top - 22, "actual / planned time", {fill: INK}), T(W - R, y(1) + 18, "as planned", {"text-anchor": "end"}));
    const real = r => r.where === "real", full = RUN_FILTER.full;
    const size = r => 3 + Math.sqrt(num(r.planned_min)) * 1.7;
    const joined = o.connect === "all" ? runs : o.connect === "full" ? runs.filter(full) : [];
    if (joined.length > 1) svg.append(S("polyline", {points: joined.map(r => `${xOf.get(r.run)},${y(num(r.actual_vs_planned))}`).join(" "), fill: "none",
        stroke: o.connect === "full" ? o.full : o.joinLine, "stroke-width": 2, "stroke-linejoin": "round"}));
    for (const r of runs) svg.append(S("circle", {cx: xOf.get(r.run), cy: y(num(r.actual_vs_planned)), r: size(r), fill: full(r) ? o.full : real(r) ? o.real : SURFACE,
        stroke: real(r) ? SURFACE : o.studio, "stroke-width": real(r) ? 2 : 1.5},
        S("title", {}, `${r.run}: ${r.operations} operations, ${r.planned_min} min planned, ${r.actual_min} min actual (${r.actual_vs_planned}×)`)));
    // one direct label per day: the last full job
    if (o.labels) for (const day of new Set(runs.map(r => r.day))) {
        const last = runs.filter(r => r.day === day && full(r)).pop();
        if (!last) continue;
        const label = `${last.operations} stamps ${num(last.actual_vs_planned).toFixed(2)}×`, at = centred(xOf.get(last.run), label, 110, W - R);
        svg.append(TH(at.x, y(num(last.actual_vs_planned)) - size(last) - 9, label, {"text-anchor": at.anchor, fill: INK}));
    }
    // key in the right margin
    const kx = W - R + 20;
    [[o.full, SURFACE, "full job, real"], [o.real, SURFACE, "real robot"], [SURFACE, o.studio, "RobotStudio"]].forEach(([fill, stroke, name], k) =>
        svg.append(S("circle", {cx: kx, cy: top + 8 + k * 24, r: 7, fill, stroke, "stroke-width": 1.5}), T(kx + 14, top + 13 + k * 24, name)));
    svg.append(TN(kx - 7, top + 84, "dot area =", {"font-size": SIZE - 2}), TN(kx - 7, top + 100, "planned minutes", {"font-size": SIZE - 2}));
}

function drawD1(D, o) {
    const svg = frame("Time per robot run: estimated and actual minutes, and their ratio");
    const runs = D.runs.filter(RUN_FILTER[o.runs] || RUN_FILTER.all).sort((a, b) => a.run.localeCompare(b.run));
    const R = 190, top = 70, bottom = H - 100;
    const {xOf, bands} = runBands(runs, 110, R, 40);
    bands.forEach((b, k) => {
        svg.append(T((b.x0 + b.x1) / 2, bottom + 32, dayLabel(b.day), {"text-anchor": "middle", fill: INK}),
                   T((b.x0 + b.x1) / 2, bottom + 52, `${b.n} run${b.n > 1 ? "s" : ""}`, {"text-anchor": "middle", "font-size": SIZE - 2}));
        if (k < bands.length - 1) svg.append(S("line", {x1: b.x1 + 20, x2: b.x1 + 20, y1: top - 10, y2: bottom + 12, stroke: RULE}));
    });
    const split = top + (bottom - top) * 0.5;
    if (o.panels !== "ratio") minutesPanel(svg, runs, xOf, o.panels === "both" ? [top, split - 34] : [top, bottom], o, R);
    if (o.panels !== "minutes") ratioPanel(svg, runs, xOf, o.panels === "both" ? [split + 44, bottom] : [top, bottom], o, R);
    return svg;
}

function partsD1(D, o) {
    // each panel alone
    return [["minutes", "Minutes: estimated and actual"], ["ratio", "Ratio: actual / planned"]].map(([p, label]) =>
        ({name: `D1_${p}_${D.lastDay}`, label, svg: drawD1(D, {...o, panels: p})}));
}

// 6. The figures with their options (defaults; changes are kept in this browser). More figures: figures_more.js, figures_feature.js
const DRAW = {
    B1: {draw: drawB1, options: [
        {key: "series", label: "Line", type: "select", default: "commits", choices: Object.fromEntries(Object.entries(B1_SERIES).map(([k, v]) => [k, v.label]))},
        {key: "line", label: "Line colour", type: "color", default: INK},
        {key: "values", label: "Peak and last value", type: "toggle", default: true},
        {key: "events", label: "Events layer", type: "toggle", default: true},
        ...LENSES.map((lens, k) => ({key: `lens_${lens}`, label: lens, type: "color", default: ["#257de0", "#f47230", "#00b894", "#6a4ce2", INK2][k], group: "events"})),
        {key: "phases", label: "Phases layer", type: "toggle", default: true},
        {key: "phasePos", label: "Phases", type: "select", default: "below", choices: {below: "below the axis", inside: "inside the graph"}, group: "phases"},
        ...TRACKS.map(t => ({key: `track_${t}`, label: t, type: "color", default: INK2, group: "phases"})),
    ]},
    C1: {draw: drawC1, parts: partsC1, info: infoC1, options: [
        {key: "outline", label: "Stamp outline", type: "color", default: INK},
        {key: "light", label: "Shallow", type: "color", default: "#e9e9e9"},
        {key: "dark", label: "Deep", type: "color", default: INK},
        {key: "carve", label: "Carving lines", type: "color", default: INK},
        {key: "box", label: "Box", type: "color", default: INK2},
        {key: "ran", label: "Real robot label", type: "color", default: "#257de0"},
        {key: "labels", label: "Labels", type: "toggle", default: true},
        {key: "key", label: "Depth key", type: "toggle", default: true},
    ]},
    D1: {draw: drawD1, parts: partsD1, options: [
        {key: "panels", label: "Panels", type: "select", default: "both", choices: {both: "minutes + ratio", minutes: "minutes only", ratio: "ratio only"}},
        {key: "runs", label: "Runs", type: "select", default: "all", choices: {all: "all runs (real + RobotStudio)", real: "all real runs", full: "full stamping jobs (real)"}},
        {key: "actual", label: "Actual", type: "color", default: INK},
        {key: "estimate", label: "Estimated", type: "color", default: "#257de0"},
        {key: "gaps", label: "Gap bars", type: "toggle", default: true},
        {key: "full", label: "Full job, real", type: "color", default: "#f47230"},
        {key: "real", label: "Real robot", type: "color", default: INK2},
        {key: "studio", label: "RobotStudio", type: "color", default: INK2},
        {key: "connect", label: "Ratio line", type: "select", default: "all", choices: {all: "all runs in order", full: "full jobs only", off: "off"}},
        {key: "joinLine", label: "Ratio line colour", type: "color", default: INK3},
        {key: "labels", label: "Labels", type: "toggle", default: true},
    ]},
};
