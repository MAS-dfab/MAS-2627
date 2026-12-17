// Figures after the references added on 17 Dec (reference/): A3 as diverging unit blocks (after the AFC / NFC matchup chart) and
// D2r as ridgelines (after "Peak time of day for sports and leisure"). The earlier A3 stays in the tabled section as A3x.
// Loaded after figures_series.js; uses the helpers of figures.js, figures_more.js and figures_final.js (S, T, TT, TN, TH, frame, num, fmt,
// dayLabel, niceTicks, gridLine, gridOption, headOptions, HEADS, ghShort, PALETTE).

// 1. Fixed values (not design values)
const HEAD_OF = {H: "hexagon", R: "rhombus", T: "triangle"};   // letters of the head blocks in fabric_runs.csv
const SCALE_NOTE = {zero: "from 0 s, one scale", low: "from the lowest value of all runs, one scale", own: "each run from its own lowest to highest value"};
DRAW.A3x = DRAW.A3;                                            // the first A3 (two bar panels), kept for the tabled section

// DEFINITIONS
function blockStep(max, most) {
    // a round amount per block (1, 2, 5 x 10^k) so that max needs at most `most` blocks
    const raw = (max || 1) / most, mag = Math.pow(10, Math.floor(Math.log10(raw)));
    return [1, 2, 5, 10].map(m => m * mag).find(s => s >= raw);
}

function snapshotOf(D, key) {
    // the chosen GH snapshot ("last" = the latest) and the one before it
    const k = key === "last" ? D.gh.length - 1 : Math.min(num(key), D.gh.length - 1);
    return [D.gh[k], k > 0 ? D.gh[k - 1] : null];
}

// 2. A3 Lines of code (left) and solve time (right) per GH script component, one block per step, a name column between the two axes
function a3Rows(D, o) {
    const [snap, before] = snapshotOf(D, o.snapshot);
    const comps = [...snap.components].sort((a, b) => a.groups.localeCompare(b.groups) || a.name.localeCompare(b.name));
    const prev = before ? Object.fromEntries(before.components.map(c => [c.name, num(c.lines)])) : {};
    const lineStep = o.lineBlock === "auto" ? blockStep(Math.max(...comps.map(c => num(c.lines))), 28) : num(o.lineBlock);
    const msStep = o.msBlock === "auto" ? blockStep(Math.max(...comps.map(c => num(c.solve_ms))), 40) : num(o.msBlock);
    return {snap, before, comps, prev, lineStep, msStep};
}

function drawA3blocks(D, o) {
    const svg = frame("Lines of code and solve time per GH script component");
    const {snap, before, comps, prev, lineStep, msStep} = a3Rows(D, o);
    const labels = o.labels !== false, top = labels ? 130 : 40, bottom = H - 40, room = labels && o.notes ? 170 : 60;   // room = space left for the notes
    const mid = W / 2, half = 150, axisL = mid - half, axisR = mid + half;       // the name column between the two axes
    const rh = (bottom - top) / comps.length, bh = Math.min(24, rh * 0.72);
    const leftMost = Math.max(...comps.map(c => Math.ceil(num(c.lines) / lineStep)), 1), rightMost = Math.max(...comps.map(c => Math.ceil(num(c.solve_ms) / msStep)), 1);
    const bwL = Math.min(26, (axisL - room) / leftMost), bwR = Math.min(26, (W - room - axisR) / rightMost);
    // the two axes, as in the reference (a coloured line on each side of the names)
    svg.append(S("line", {x1: axisL, x2: axisL, y1: top - 8, y2: bottom, stroke: o.lines, "stroke-width": 2}),
               S("line", {x1: axisR, x2: axisR, y1: top - 8, y2: bottom, stroke: o.solve, "stroke-width": 2}));
    comps.forEach((c, i) => {
        const y = top + i * rh + (rh - bh) / 2, code = num(c.code_lines), lines = num(c.lines);
        // left: one block per step of lines, code blocks first (dark), then comment and blank lines (light)
        const nL = Math.ceil(lines / lineStep), nCode = Math.round(code / lineStep);
        for (let b = 0; b < nL; b++) {
            const part = b === nL - 1 && lines % lineStep ? (lines % lineStep) / lineStep : 1;   // the last block only as full as its share
            svg.append(S("rect", {x: axisL - (b + part) * bwL, y, width: bwL * part, height: bh, fill: b < nCode ? o.lines : o.comments,
                                  stroke: SURFACE, "stroke-width": 1, "stroke-dasharray": o.dotted ? "2 2" : null}, S("title", {}, `${c.name}: ${lines} lines (${code} code)`)));
        }
        // the previous snapshot's lines as a tick (what grew or shrank)
        if (o.compare && prev[c.name] !== undefined) {
            const px = axisL - prev[c.name] / lineStep * bwL;
            svg.append(S("line", {x1: px, x2: px, y1: y - 3, y2: y + bh + 3, stroke: INK, "stroke-width": 2}, S("title", {}, `${ghShort(before)}: ${prev[c.name]} lines`)));
        }
        // right: one block per step of solve time
        const ms = num(c.solve_ms), nR = Math.ceil(ms / msStep);
        for (let b = 0; b < nR; b++) {
            const part = b === nR - 1 && ms % msStep ? (ms % msStep) / msStep : 1;
            svg.append(S("rect", {x: axisR + b * bwR, y, width: bwR * part, height: bh, fill: o.solve, stroke: SURFACE, "stroke-width": 1,
                                  "stroke-dasharray": o.dotted ? "2 2" : null}, S("title", {}, `${c.name}: ${fmt(ms, 1)} ms`)));
        }
        if (labels) svg.append(T(mid, y + bh / 2 + 5, c.name, {"text-anchor": "middle", fill: INK, "font-size": SIZE - 1}));
    });
    if (labels) {
        // headers in the two colours, a key and notes for the extremes (grey, with a leader line and a dot, as the reference)
        svg.append(TT(axisL, top - 24, `< Lines of code (1 block = ${lineStep})`, {"text-anchor": "end", fill: o.lines}),
                   TT(axisR, top - 24, `Solve time (1 block = ${fmt(msStep)} ms) >`, {fill: o.solve}),
                   TT(mid, 40, `${ghShort(snap)}: ${comps.length} script components`, {"text-anchor": "middle", fill: INK}),
                   TN(mid, 62, `dark = code lines, light = comments and blank lines${o.compare && before ? `; black tick = lines on ${ghShort(before)}` : ""}`,
                      {"text-anchor": "middle", "font-size": SIZE - 2}));
        if (o.notes) {
            const slow = comps.reduce((a, c) => num(c.solve_ms) > num(a.solve_ms) ? c : a), big = comps.reduce((a, c) => num(c.lines) > num(a.lines) ? c : a);
            const note = (c, right, text) => {
                const i = comps.indexOf(c), y = top + i * rh + rh / 2, x = right ? axisR + Math.ceil(num(c.solve_ms) / msStep) * bwR + 10 : axisL - Math.ceil(num(c.lines) / lineStep) * bwL - 10;
                const tx = right ? x + 30 : x - 30;
                svg.append(S("line", {x1: x, x2: tx, y1: y, y2: y, stroke: INK3}), S("circle", {cx: x, cy: y, r: 3, fill: INK3}),
                           TN(tx + (right ? 6 : -6), y + 5, text, {"text-anchor": right ? "start" : "end", "font-size": SIZE - 3}));
            };
            note(slow, true, `slowest: ${fmt(num(slow.solve_ms) / 1000, 1)} s`);
            note(big, false, `most lines: ${big.lines}`);
        }
        svg.append(TN(W - 40, H - 14, "Solve times depend on what triggered the solve: compare within one snapshot.", {"text-anchor": "end", "font-size": SIZE - 4}));
    }
    return svg;
}

function infoA3blocks(D, o) {
    const {snap, before, comps, prev, lineStep, msStep} = a3Rows(D, o);
    return [
        {title: "How to read", columns: ["Part", "Meaning"], rows: [
            ["snapshot", `${ghShort(snap)} (${snap.file}), ${comps.length} script components, top to bottom by group then name`],
            ["left blocks", `lines of code, 1 block = ${lineStep} lines; dark = code lines, light = comments and blank lines; the last block only as full as its share`],
            ["right blocks", `solve time in the snapshot's last solve, 1 block = ${fmt(msStep)} ms`],
            ["tick", before ? `lines on ${ghShort(before)} (shown when Compare is on)` : "no earlier snapshot"]]},
        {title: "Components (top to bottom)", columns: ["Group", "Component", "Lines", "Code lines", "Comment lines", "Solve [ms]", `Lines on ${before ? ghShort(before) : "-"}`],
         rows: comps.map(c => [c.groups, c.name, c.lines, c.code_lines, c.comment_lines, fmt(num(c.solve_ms), 1), prev[c.name] ?? ""])},
    ];
}

// 3. D2r Seconds per stamp through each complete run, as ridgelines: one ridge per run, filled in the colour of the head pressing
function d2rRuns(D) {
    // the complete runs of fabric_runs.csv with the seconds of each press, in run order, and the head from the run's head blocks
    return D.fabricRuns.map(fr => {
        const ops = D.runOps.filter(x => x.run.startsWith(fr.run) && x.where === "real" && x.type === "Press").sort((a, b) => num(a.operation) - num(b.operation));
        const heads = String(fr.heads).trim().split(/\s+/).flatMap(b => Array(num(b.slice(1))).fill(HEAD_OF[b[0]]));
        return {run: fr.run, day: `${fr.run.slice(0, 4)}-${fr.run.slice(4, 6)}-${fr.run.slice(6, 8)}`, start: fr.start, heads: fr.heads, fabric: fr.fabric,
                stamps: ops.map((op, k) => ({k, s: num(op.actual_s), head: heads[k] || "?"})), matches: heads.length === ops.length};
    }).filter(r => r.stamps.length);
}

function smooth(values, window) {
    // a centred moving average over `window` stamps (1 = as logged)
    const h = Math.floor(Math.max(1, window) / 2);
    return values.map((_, i) => { const part = values.slice(Math.max(0, i - h), i + h + 1); return part.reduce((a, b) => a + b, 0) / part.length; });
}

function drawD2r(D, o) {
    const svg = frame("Seconds per stamp through each run, by head");
    const runs = d2rRuns(D), labels = o.labels !== false;
    const left = labels ? 300 : 40, right = W - (labels ? 120 : 40), top = labels ? 80 : 40, bottom = H - (labels ? 70 : 40);
    const step = (bottom - top) / runs.length, all = runs.map(r => smooth(r.stamps.map(s => s.s), num(o.smooth)));
    const peak = Math.max(...all.flat()), low = o.scale === "zero" ? 0 : Math.min(...all.flat());
    const height = step * num(o.overlap), most = Math.max(...runs.map(r => r.stamps.length));
    const xOf = (r, k) => o.x === "share" ? left + (r.stamps.length > 1 ? k / (r.stamps.length - 1) : 0) * (right - left) : left + k / (most - 1) * (right - left);
    // grid: vertical lines every quarter of the run (or every 20 stamps)
    const ticks = o.x === "share" ? [0, 0.25, 0.5, 0.75, 1] : niceTicks(most - 1, 6).filter(v => v <= most - 1);
    for (const t of ticks) {
        const x = o.x === "share" ? left + t * (right - left) : left + t / (most - 1) * (right - left);
        gridLine(svg, x, top - step, x, bottom, o);
        if (labels) svg.append(T(x, bottom + 26, o.x === "share" ? `${t * 100}%` : `stamp ${t + 1}`, {"text-anchor": "middle", "font-size": SIZE - 2}));
    }
    // ridges from the top (back) to the bottom (front), so a lower ridge covers the one above it, as in the reference
    runs.forEach((r, i) => {
        const base = top + (i + 1) * step, ys = all[i];
        // height from 0 s or from the lowest value (one scale for all runs), or each run from its own lowest to its own highest value
        const [lo, hi] = o.scale === "own" ? [Math.min(...ys), Math.max(...ys)] : [low, peak];
        const pt = k => `${xOf(r, k).toFixed(1)},${(base - (hi > lo ? (ys[k] - lo) / (hi - lo) : 0.5) * height).toFixed(1)}`;
        // one filled piece per head block (shares its edge stamp with the next block, so the ridge stays closed)
        let k0 = 0;
        while (k0 < r.stamps.length) {
            let k1 = k0;
            while (k1 + 1 < r.stamps.length && r.stamps[k1 + 1].head === r.stamps[k0].head) k1++;
            const end = Math.min(k1 + 1, r.stamps.length - 1), idx = Array.from({length: end - k0 + 1}, (_, j) => k0 + j);
            svg.append(S("polygon", {points: [`${xOf(r, k0).toFixed(1)},${base}`, ...idx.map(pt), `${xOf(r, end).toFixed(1)},${base}`].join(" "),
                                     fill: o[`head_${r.stamps[k0].head}`] || INK3, "fill-opacity": num(o.strength)},
                                   S("title", {}, `${dayLabel(r.day)} ${r.start}: ${r.stamps[k0].head}, stamps ${k0 + 1}-${k1 + 1}`)));
            k0 = k1 + 1;
        }
        svg.append(S("polyline", {points: r.stamps.map((_, k) => pt(k)).join(" "), fill: "none", stroke: o.outline, "stroke-width": 1.5, "stroke-linejoin": "round"}));
        if (labels) svg.append(T(left - 14, base - 3, `${dayLabel(r.day)} ${r.start}`, {"text-anchor": "end", fill: i % 2 ? INK2 : INK, "font-size": SIZE - 2}),
                               TN(right + 10, base - 3, `${fmt([...r.stamps.map(s => s.s)].sort((a, b) => a - b)[Math.floor(r.stamps.length / 2)], 1)} s`, {"font-size": SIZE - 4}));
    });
    if (labels) svg.append(TT(left, 44, "Seconds per stamp through each run"),
                           TN(left + 330, 44, `ridge height = seconds per stamp (${num(o.smooth) > 1 ? `average of ${o.smooth} stamps` : "as logged"}), ${SCALE_NOTE[o.scale]}; colour = head; right: median`, {"font-size": SIZE - 2}));
    return svg;
}

function infoD2r(D, o) {
    const runs = d2rRuns(D);
    return [
        {title: "How to read", columns: ["Part", "Meaning"], rows: [
            ["ridges", "one per complete run in the sand (fabric_runs.csv), top to bottom by date and time; height = seconds per stamp from the run log (runs_operations.csv)"],
            ["across", o.x === "share" ? "the run from its first to its last stamp (0-100 %)" : "stamp number, the same scale for every run"],
            ["colour", "the head pressing, from the run's head blocks (fabric_runs.csv, e.g. H13 R16 T100)"],
            ["smoothing", num(o.smooth) > 1 ? `centred average over ${o.smooth} stamps` : "none"],
            ["height", SCALE_NOTE[o.scale]]]},
        {title: "Runs (top to bottom)", columns: ["Day", "Start", "Head blocks", "Stamps", "Median [s]", "Hexagon median [s]", "Rhombus median [s]", "Triangle median [s]", "Fabric", "Heads match presses"],
         rows: runs.map(r => {
             const med = v => { const s = [...v].sort((a, b) => a - b); return s.length ? fmt(s[Math.floor(s.length / 2)], 1) : ""; };
             return [dayLabel(r.day), r.start, r.heads, r.stamps.length, med(r.stamps.map(s => s.s)), ...HEADS.map(h => med(r.stamps.filter(s => s.head === h).map(s => s.s))), r.fabric, r.matches ? "yes" : "no"];
         })},
    ];
}

// 4. Register: A3 (now a board figure) and D2r (companion to D2)
Object.assign(DRAW, {
    A3: {draw: drawA3blocks, info: infoA3blocks, options: [
        {key: "snapshot", label: "Snapshot", type: "select", default: "last", choices: D => ({last: "latest", ...Object.fromEntries(D.gh.map((s, k) => [String(k), ghShort(s)]))})},
        {key: "lineBlock", label: "Lines per block", type: "select", default: "auto", choices: {auto: "auto", 5: "5", 10: "10", 20: "20", 50: "50"}},
        {key: "msBlock", label: "Milliseconds per block", type: "select", default: "auto", choices: {auto: "auto", 50: "50", 100: "100", 200: "200", 500: "500", 1000: "1000"}},
        {key: "compare", label: "Tick for the previous snapshot", type: "toggle", default: true},
        {key: "labels", label: "Labels", type: "toggle", default: true},
        {key: "notes", label: "Notes for the extremes", type: "toggle", default: true},
        {key: "dotted", label: "Dotted block edges", type: "toggle", default: false},
        {key: "lines", label: "Code lines", type: "color", default: "#ec4647"}, {key: "comments", label: "Comment lines", type: "color", default: "#f5a3a4"},
        {key: "solve", label: "Solve time", type: "color", default: "#2f5f7f"}]},
    D2r: {draw: drawD2r, info: infoD2r, options: [
        {key: "x", label: "Across", type: "select", default: "share", choices: {share: "share of the run (0-100 %)", stamp: "stamp number"}},
        {key: "scale", label: "Ridge height", type: "select", default: "own", choices: {zero: "from 0 s (one scale)", low: "from the lowest value (one scale)", own: "each run on its own scale"}},
        {key: "smooth", label: "Smoothing [stamps]", type: "range", min: 1, max: 15, step: 2, default: 5},
        {key: "overlap", label: "Highest ridge [rows]", type: "range", min: 0.5, max: 4, step: 0.25, default: 1.5},
        {key: "strength", label: "Fill strength", type: "range", min: 0.3, max: 1, step: 0.05, default: 0.9},
        {key: "labels", label: "Labels", type: "toggle", default: true},
        gridOption(), {key: "outline", label: "Ridge line", type: "color", default: SURFACE},
        ...headOptions()]},
});
