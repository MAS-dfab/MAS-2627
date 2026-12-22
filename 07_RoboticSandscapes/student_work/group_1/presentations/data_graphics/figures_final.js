// Figures for the final boards (chosen 16 Dec): B1, C2a, C2b, D1a, D1b, D2, X4, X1 (folder state), X3 (script dependencies).
// Line graphs carry no text: only the grid and the marks; every value, date and name is in the figure's copy tables.
// Loaded after figures.js, figures_more.js and figures_feature.js; the earlier versions stay registered for the tabled section.

// 1. Fixed values (not design values)
const GRID = RULE;                                        // default grid colour
const STATE_ORDER = ["in use", "reference", "generated (can be rebuilt)", "backup / duplicate", "archive candidate", "untracked (new)"];
const RELATIONS = ["imports", "loads", "runs", "reads", "writes"];
const NODE_KINDS = ["GH", "code", "data", "docs", "external"];
const X1_PALETTE = ["#ff5a83", "#fad23c", "#a9d153", "#6f9bd1", "#f0884a", "#9b7fd1", "#4fc3c8", "#e86f6f"];   // vivid hues after the alluvial reference (colour by folder or class)

// keep the first versions for the tabled section before the final ones replace their ids
DRAW.X5 = DRAW.X1;
DRAW.X6 = DRAW.X3;

// DEFINITIONS
function step4(max) {
    // a round step so that 4 steps cover max (shared grid for two axes)
    const raw = (max || 1) / 4, mag = Math.pow(10, Math.floor(Math.log10(raw)));
    return [1, 2, 2.5, 5, 10].map(m => m * mag).find(s => s >= raw);
}

function gridLine(svg, x1, y1, x2, y2, o, width = 1) {
    svg.append(S("line", {x1, y1, x2, y2, stroke: o.grid, "stroke-width": width}));
}

function gridOption() {
    return {key: "grid", label: "Grid", type: "color", default: GRID};
}

function fmt(v, digits = 0) {
    return v === null || v === undefined ? "" : Number(v).toLocaleString("en", {maximumFractionDigits: digits});
}

// 2. B1 Timeline: two lines (a count per day on the left axis, pipeline Python lines on the right axis); phases as shades that can be switched on
function b1Layout(D, o) {
    const first = [D.commits[0].day, ...D.events.map(e => e.date), ...D.tracks.map(t => t.start)].sort()[0];
    const days = dayRange(first, D.lastDay), L = 40, R = 40, top = 40, axisY = H - 40, col = (W - L - R) / days.length;
    const x = d => L + (days.indexOf(d) + 0.5) * col;
    const left = B1_SERIES[o.series] || B1_SERIES.commits, leftVals = left.values(D), rightVals = B1_SERIES.python.values(D);
    const leftPts = days.map(d => [d, leftVals[d] ?? (left.zero ? 0 : null)]).filter(p => p[1] !== null);
    const rightPts = days.filter(d => rightVals[d] !== undefined).map(d => [d, rightVals[d]]);
    const sL = step4(Math.max(...leftPts.map(p => p[1]))), sR = step4(Math.max(...rightPts.map(p => p[1])));
    // a phase shade runs from the middle of its first day to the middle of its last day (to the right edge while it still runs)
    const shadeX = p => [Math.max(L, x(p.start)), p.open ? W - R : x(p.end)];
    return {days, L, R, col, x, top, axisY, left, leftPts, rightPts, sL, sR, shadeX,
            shaded: TRACKS.filter(t => o[`shade_${t}`] && D.tracks.some(p => p.track === t)),
            yL: linear(0, 4 * sL, axisY, top), yR: linear(0, 4 * sR, axisY, top)};
}

function drawB1final(D, o) {
    const svg = frame("Timeline: two measures per day, phases as shades");
    const g = b1Layout(D, o);
    // shades first (behind the grid and the lines); neighbouring phases of one track alternate between full and half strength
    for (const track of g.shaded) {
        D.tracks.filter(p => p.track === track).sort((a, b) => a.start.localeCompare(b.start)).forEach((p, k) => {
            const [x0, x1] = g.shadeX(p);
            svg.append(S("rect", {x: x0, y: g.top, width: Math.max(2, x1 - x0), height: g.axisY - g.top, fill: o[`track_${track}`] || INK2,
                "fill-opacity": num(o.shadeOpacity) * (k % 2 ? 0.5 : 1)}, S("title", {}, `${track}: ${p.label}`)));
        });
    }
    // grid: 4 equal steps (both axes share them) and one column per day
    for (let k = 0; k <= 4; k++) gridLine(svg, g.L, g.yL(k * g.sL), W - g.R, g.yL(k * g.sL), o, k ? 1 : 1.6);
    g.days.forEach((d, i) => gridLine(svg, g.L + i * g.col, g.top, g.L + i * g.col, g.axisY, o));
    gridLine(svg, W - g.R, g.top, W - g.R, g.axisY, o);
    // the two lines
    for (const [pts, y, colour] of [[g.leftPts, g.yL, o.line], [g.rightPts, g.yR, o.line2]]) {
        svg.append(S("polyline", {points: pts.map(([d, v]) => `${g.x(d)},${y(v)}`).join(" "), fill: "none", stroke: colour, "stroke-width": 2.5, "stroke-linejoin": "round"}));
        pts.forEach(([d, v]) => svg.append(S("circle", {cx: g.x(d), cy: y(v), r: 4.5, fill: colour, stroke: SURFACE, "stroke-width": 2}, S("title", {}, `${dayLabel(d)}: ${fmt(v)}`))));
    }
    return svg;
}

function infoB1(D, o) {
    const g = b1Layout(D, o), py = B1_SERIES.python.values(D), lv = g.left.values(D);
    const day = xPos => (xPos - g.L) / g.col;   // position in day columns from the left edge (0 = left edge of the first day)
    return [
        {title: "Events for slides (date order)", columns: ["Date", "Event", "What happened"],
         rows: [...D.events].sort((a, b) => a.date.localeCompare(b.date)).map(e => [dayLabel(e.date), e.title, e.detail])},
        {title: "Grid and axes", columns: ["Part", "Meaning"], rows: [
            ["columns", `one per day, ${dayLabel(g.days[0])} to ${dayLabel(g.days[g.days.length - 1])} (${g.days.length} days)`],
            ["left axis (line 1)", `${g.left.label}: 0 at the bottom line, ${fmt(4 * g.sL)} at the top, grid every ${fmt(g.sL)}`],
            ["right axis (line 2)", `pipeline Python lines: 0 at the bottom line, ${fmt(4 * g.sR)} at the top, grid every ${fmt(g.sR)}`],
            ["shades", g.shaded.length ? `phases of ${g.shaded.join(", ")}; neighbouring phases alternate full / half strength (table below)` : "none switched on"]]},
        {title: "Line values per day", columns: ["Day", g.left.label, "Pipeline Python lines"],
         rows: g.days.map(d => [dayLabel(d), fmt(lv[d] ?? (g.left.zero ? 0 : null), 1), fmt(py[d])])},
        {title: "Phases (shades when switched on; from / to in day columns from the left edge)", columns: ["Track", "Phase", "From", "To", "Shade from", "Shade to", "Shown"],
         rows: D.tracks.map(t => { const [x0, x1] = g.shadeX(t);
             return [t.track, t.label, dayLabel(t.start), t.open ? "still running" : dayLabel(t.end), day(x0).toFixed(1), day(x1).toFixed(1), g.shaded.includes(t.track) ? "yes" : "no"]; })},
        {title: "Events (not drawn: dates to place on the slide)", columns: ["Date", "Day column", "Lens", "Event", "Detail", "Source"],
         rows: D.events.map(e => [dayLabel(e.date), g.days.indexOf(e.date) + 1, e.lens, e.title, e.detail, e.source])},
    ];
}


// 3. C2a / C2b Depth and tilt per stamp: one row per stamp job version, a marker per stamp (head shape), grid only
function c2Jobs(D) {
    return stampJobs(D).filter(j => !j.file.includes("stamps_1") && !j.file.includes("stamps_2"));
}

function drawC2measure(D, o, key) {
    const svg = frame(`${key} per stamp, per job version`);
    const jobs = c2Jobs(D), L = 40, R = 40, top = 40, bottom = H - 40, rh = (bottom - top) / jobs.length;
    const [lo, hi] = key === "depth" ? [0, 35] : [-35, 35], x = linear(lo, hi, L, W - R);
    for (let v = lo; v <= hi; v += 5) gridLine(svg, x(v), top, x(v), bottom, o, v === 0 ? 2 : 1);
    for (let k = 0; k <= jobs.length; k++) gridLine(svg, L, top + k * rh, W - R, top + k * rh, o);
    jobs.forEach((j, k) => j.operations.forEach((op, i) => {
        const p = op.params || {};
        if (!p.stamp_shape) return;
        const jitter = ((i * 37) % 23) / 23 - 0.5;
        svg.append(headMark(p.stamp_shape, x(Math.max(lo, Math.min(hi, p[key] || 0))), top + (k + 0.5) * rh + jitter * rh * 0.6, 6, o[`head_${p.stamp_shape}`]));
    }));
    return svg;
}

function infoC2(D, key) {
    const jobs = c2Jobs(D), [lo, hi] = key === "depth" ? [0, 35] : [-35, 35];
    return [
        {title: "Grid", columns: ["Part", "Meaning"], rows: [
            ["vertical lines", `${key} from ${lo} (left) to ${hi} (right) ${key === "depth" ? "mm" : "degrees"}, one line every 5${key === "tilt" ? "; thick line = 0°" : ""}`],
            ["rows", `one per job version, top to bottom as in the table below; markers spread up and down inside the row only to stay visible`],
            ["markers", "hexagon, rhombus, triangle = the stamp head; colours as set above"]]},
        {title: "Rows (top to bottom)", columns: ["Row", "Date", "Time", "Commit", "Job file", "Stamps", "Heads", `${key} range`],
         rows: jobs.map((j, k) => {
             const p = j.operations.map(op => op.params || {}).filter(q => q.stamp_shape), heads = countBy(p, q => q.stamp_shape);
             return [k + 1, dayLabel(j.day), j.time, j.commit, `${j.source}.json`, p.length, HEADS.filter(h => heads[h]).map(h => `${heads[h]} ${h}`).join(", "),
                     `${range(p.map(q => q[key] || 0))} ${key === "depth" ? "mm" : "°"}`];
         })},
    ];
}

// 4. D1a / D1b Time per run as two graphs: minutes (estimated, actual) and their ratio, grid only
function d1Runs(D, o) {
    return D.runs.filter(RUN_FILTER[o.runs] || RUN_FILTER.all).sort((a, b) => a.run.localeCompare(b.run));
}

function d1Frame(svg, runs, o) {
    // run positions by day band, a grid column between days
    const L = 40, R = 40, top = 40, bottom = H - 40, b = runBands(runs, L, R, 30);
    b.bands.forEach((band, k) => { if (k < b.bands.length - 1) gridLine(svg, band.x1 + 15, top, band.x1 + 15, bottom, o); });
    gridLine(svg, L, top, L, bottom, o);
    gridLine(svg, W - R, top, W - R, bottom, o);
    return {...b, L, R, top, bottom};
}

function drawD1a(D, o) {
    const svg = frame("Estimated and actual minutes per robot run"), runs = d1Runs(D, o), f = d1Frame(svg, runs, o);
    const s = step4(Math.max(...runs.map(r => Math.max(num(r.actual_min), num(r.planned_min))))), y = linear(0, 4 * s, f.bottom, f.top);
    for (let k = 0; k <= 4; k++) gridLine(svg, f.L, y(k * s), W - f.R, y(k * s), o, k ? 1 : 1.6);
    // the gap between estimated and actual as a line hatch: one band from the estimated line out and back along the actual line
    if (o.hatch && runs.length > 1) {
        const id = "d1a-hatch", gap = num(o.hatchSpacing);
        svg.append(S("defs", {}, S("pattern", {id, width: gap, height: gap, patternUnits: "userSpaceOnUse", patternTransform: `rotate(${-num(o.hatchAngle)})`},
            S("line", {x1: 0, x2: gap, y1: gap / 2, y2: gap / 2, stroke: o.hatchColour, "stroke-width": num(o.hatchWidth)}))));
        const pts = [...runs.map(r => [f.xOf.get(r.run), y(num(r.planned_min))]), ...[...runs].reverse().map(r => [f.xOf.get(r.run), y(num(r.actual_min))])];
        svg.append(S("polygon", {points: pts.map(q => q.join(",")).join(" "), fill: `url(#${id})`, "fill-rule": "evenodd", stroke: "none"}));
    }
    for (const [key, colour] of [["planned_min", o.estimate], ["actual_min", o.actual]]) {
        svg.append(S("polyline", {points: runs.map(r => `${f.xOf.get(r.run)},${y(num(r[key]))}`).join(" "), fill: "none", stroke: colour, "stroke-width": 2.5, "stroke-linejoin": "round"}));
        for (const r of runs) svg.append(S("circle", {cx: f.xOf.get(r.run), cy: y(num(r[key])), r: 4.5, fill: colour, stroke: SURFACE, "stroke-width": 2}, S("title", {}, `${r.run}: ${r[key]} min`)));
    }
    return svg;
}

function drawD1b(D, o) {
    const svg = frame("Actual / planned time per robot run"), runs = d1Runs(D, o), f = d1Frame(svg, runs, o);
    const y = linear(0.75, 2.75, f.bottom, f.top);
    for (let v = 0.75; v <= 2.75 + 1e-9; v += 0.25) gridLine(svg, f.L, y(v), W - f.R, y(v), o, Math.abs(v - 1) < 1e-9 ? 2 : 1);
    const real = r => r.where === "real", full = RUN_FILTER.full, size = r => 3 + Math.sqrt(num(r.planned_min)) * 1.7;
    const joined = o.connect === "all" ? runs : o.connect === "full" ? runs.filter(full) : [];
    if (joined.length > 1) svg.append(S("polyline", {points: joined.map(r => `${f.xOf.get(r.run)},${y(num(r.actual_vs_planned))}`).join(" "), fill: "none",
        stroke: o.connect === "full" ? o.full : o.joinLine, "stroke-width": 2, "stroke-linejoin": "round"}));
    for (const r of runs) svg.append(S("circle", {cx: f.xOf.get(r.run), cy: y(Math.min(2.75, num(r.actual_vs_planned))), r: size(r),
        fill: full(r) ? o.full : real(r) ? o.real : SURFACE, stroke: real(r) ? SURFACE : o.studio, "stroke-width": real(r) ? 2 : 1.5}, S("title", {}, `${r.run}: ${r.actual_vs_planned}×`)));
    return svg;
}

function infoD1(D, o, which) {
    const runs = d1Runs(D, o), f = runBands(runs, 40, 40, 30);
    const s = step4(Math.max(...runs.map(r => Math.max(num(r.actual_min), num(r.planned_min)))));
    const grid = which === "minutes"
        ? [["horizontal lines", `0 (bottom, thick) to ${fmt(4 * s)} minutes (top), one line every ${fmt(s)} min`],
           ["lines", `estimated (sender's plan from the job file) and actual (robot); ${o.hatch ? `hatch (${o.hatchAngle}°) = the gap between them` : "no hatch"}`]]
        : [["horizontal lines", "0.75× (bottom) to 2.75× (top), one line every 0.25×; thick line = 1.0× (as planned)"],
           ["dots", "filled colour 1 = full stamping job on the real robot, filled colour 2 = other real run, open = RobotStudio; area = planned minutes"],
           ["line", o.connect === "off" ? "off" : o.connect === "full" ? "joins the full jobs" : "joins all runs in order"]];
    return [
        {title: "Grid", columns: ["Part", "Meaning"], rows: [["columns", `runs in time order, one band per day, vertical line between days (${f.bands.map(b => `${dayLabel(b.day)}: ${b.n}`).join(", ")})`], ...grid]},
        {title: "Runs (left to right)", columns: ["#", "Run", "Day", "Start", "Where", "Operations", "Estimated [min]", "Actual [min]", "Actual / planned"],
         rows: runs.map((r, k) => [k + 1, r.run, dayLabel(r.day), `${r.run.slice(9, 11)}:${r.run.slice(11, 13)}`, r.where, r.operations, r.planned_min, r.actual_min, r.actual_vs_planned])},
    ];
}

// 5. D2 and X4 as they are, with copy tables (D2 also gets a grid colour)
function infoD2(D) {
    const out = [];
    for (const r of D.runs.filter(r => r.where === "real" && RUN_JOB[r.day] && num(r.lowest_z) < 0)) {
        const job = runJob(D, r);
        for (const op of D.runOps.filter(x => x.run === r.run && x.type === "Press")) {
            const jop = job && job.operations[num(op.operation) - 1];
            if (jop && jop.params.stamp_shape) out.push({day: r.day, head: jop.params.stamp_shape, s: num(op.actual_s)});
        }
    }
    const rowsOut = [];
    for (const day of [...new Set(out.map(r => r.day))].sort()) for (const h of HEADS) {
        const v = out.filter(r => r.day === day && r.head === h).map(r => r.s).sort((a, b) => a - b);
        if (v.length) rowsOut.push([dayLabel(day), h, v.length, v[Math.floor(v.length / 2)].toFixed(1), v[0].toFixed(1), v[v.length - 1].toFixed(1), RUN_JOB[day]]);
    }
    const xmax = niceTicks(Math.max(...out.map(r => r.s)), 6).pop();
    return [
        {title: "Grid", columns: ["Part", "Meaning"], rows: [
            ["vertical lines", `0 s (left) to ${xmax} s (right), one line every ${niceTicks(xmax, 6)[1]} s`],
            ["rows", "top to bottom as in the table below (day, then hexagon, rhombus, triangle); dots = one press each, black line = median"]]},
        {title: "Seconds per stamp (rows top to bottom)", columns: ["Day", "Head", "Presses", "Median [s]", "Fastest [s]", "Slowest [s]", "Head order from job"], rows: rowsOut},
    ];
}

function infoX4(D) {
    const root = codeTree(D), rowsOut = [], walk = (n, path) => { rowsOut.push([path.join(" > "), n.name, n.lines]); (n.children || []).forEach(c => walk(c, [...path, n.name])); };
    root.children.forEach(c => walk(c, ["pipeline"]));
    return [{title: "Tree nodes (circle area = lines)", columns: ["Parent path", "Node", "Lines"], rows: rowsOut}];
}

// 6. X1 Folder state as an alluvial: folder -> rule-based class -> cleaning state; files grouped into bands
function folderGroups(D, o) {
    // folders with fewer than SMALL files share one band, so their labels stay readable (the file list keeps the real folder)
    const SMALL = 5, perFolder = countBy(D.folderState, f => f.folder), groups = {};
    for (const f of D.folderState) {
        const folder = perFolder[f.folder] < SMALL ? "(small folders)" : f.folder, key = `${folder}|${f.cls}|${f.state}`;
        const g = groups[key] = groups[key] || {stages: [folder, f.cls, f.state], files: 0, bytes: 0};
        g.files += 1;
        g.bytes += num(f.bytes);
    }
    return Object.values(groups).map(g => ({...g, w: o.measure === "size" ? g.bytes / 1e6 : g.files}));
}

function drawX1final(D, o) {
    // look after reference/1_hLU7jwLfETI7FloUxcoW3Q.png: white outlined node boxes over vivid strands split by fine white lines,
    // names on the boxes, columns spread over the full height, column titles along the bottom
    const svg = frame("State of the group_1 folder: folder, class, cleaning state");
    const groups = folderGroups(D, o), total = groups.reduce((s, g) => s + g.w, 0);
    const xs = [num(o.x1), num(o.x2), num(o.x3)], BAR = num(o.barWidth), GAP = num(o.barGap);
    const titles = o.labels && o.titles, top = 40, bottom = titles ? H - 64 : H - 40;
    const weight = (s, c) => groups.filter(g => g.stages[s] === c).reduce((a, g) => a + g.w, 0);
    const order = (s, list) => o.order === "name" ? list.sort((a, b) => a.localeCompare(b))
        : list.sort((a, b) => (o.order === "small" ? 1 : -1) * (weight(s, a) - weight(s, b)));
    const cats = [0, 1].map(s => order(s, [...new Set(groups.map(g => g.stages[s]))]))
        .concat([o.stateOrder === "fixed" ? STATE_ORDER.filter(c => groups.some(g => g.stages[2] === c)) : order(2, [...new Set(groups.map(g => g.stages[2]))])]);
    const unit = (bottom - top - GAP * (Math.max(...cats.map(c => c.length)) - 1)) / total;

    // 1. layout: each group's band inside its category (ordered by where it comes from), one node box per category
    const slots = cats.map(() => new Map()), nodes = [], gaps = [];
    let prev = new Map(groups.map((g, i) => [g, i]));
    cats.forEach((list, s) => {
        // spread: the column's spare height becomes its gaps; else the fixed gap, the column aligned top / middle / bottom
        const free = bottom - top - total * unit, gap = o.spread && list.length > 1 ? free / (list.length - 1) : GAP;
        const rest = free - gap * (list.length - 1);
        let y = top + (o.spread ? 0 : o.align === "top" ? 0 : o.align === "bottom" ? rest : rest / 2);
        gaps.push(gap);
        for (const c of list) {
            const members = groups.filter(g => g.stages[s] === c).sort((a, b) => prev.get(a) - prev.get(b)), y0 = y;
            for (const g of members) { slots[s].set(g, [y, y + g.w * unit]); y += g.w * unit; }
            nodes.push({s, c, y0, y1: y});
            y += gap;
        }
        prev = new Map(groups.map(g => [g, slots[s].get(g)[0]]));
    });

    // 2. flows first, coloured by the chosen column; a fine white outline splits them into strands
    const by = num(o.colourBy), colourOf = g => {
        if (by === 2) return o[`state_${STATE_ORDER.indexOf(g.stages[2])}`] || INK3;
        const k = cats[by].indexOf(g.stages[by]);
        return k < X1_PALETTE.length ? X1_PALETTE[k] : INK3;
    };
    for (const g of groups) for (let s = 0; s < 2; s++) {
        const [a0, a1] = slots[s].get(g), [b0, b1] = slots[s + 1].get(g), x0 = xs[s] + BAR / 2, x1 = xs[s + 1] - BAR / 2, m = (x0 + x1) / 2;
        svg.append(S("path", {d: `M${x0},${a0} C${m},${a0} ${m},${b0} ${x1},${b0} L${x1},${b1} C${m},${b1} ${m},${a1} ${x0},${a1} Z`, fill: colourOf(g),
            "fill-opacity": num(o.flowOpacity), stroke: num(o.strand) ? SURFACE : "none", "stroke-width": num(o.strand)},
            S("title", {}, `${g.stages.join(" → ")}: ${g.files} files, ${(g.bytes / 1e6).toFixed(1)} MB`)));
    }

    // 3. node boxes on top; the fillet grows outwards into the gap (straight sides stay flush with the flows)
    for (const n of nodes) {
        const h = Math.max(1, n.y1 - n.y0), rx = BAR / 2 * num(o.fillet) / 100, ry = Math.min(rx, Math.max(0, gaps[n.s] / 2 - 1));
        svg.append(S("rect", {x: xs[n.s] - BAR / 2, y: n.y0 - ry, width: BAR, height: h + 2 * ry, rx: ry ? rx : 0, ry, fill: o.nodeFill,
            stroke: o.bars, "stroke-width": num(o.outline)}, S("title", {}, `${n.c}: ${fmt(weight(n.s, n.c), 1)}`)));
    }

    // 4. names: on the box (upright where the box is long enough, else across it) or beside the box;
    //    as in the reference, a name that would run into the one above it in the same column is left out (the copy table has all)
    const lastEnd = {};
    if (o.labels) for (const n of nodes) {
        const name = o.counts ? `${n.c} (${fmt(weight(n.s, n.c), o.measure === "size" ? 1 : 0)}${o.measure === "size" ? " MB" : ""})` : n.c;
        const size = num(o.labelSize), w = textWidth(name, size), mid = (n.y0 + n.y1) / 2, x = xs[n.s], text = o.halo ? TH : T;
        const upright = o.labelPos === "inside" && n.y1 - n.y0 >= w + 10, extent = upright ? w : size + 2;
        if (o.skipOverlap && mid - extent / 2 < (lastEnd[n.s] ?? -Infinity)) continue;
        lastEnd[n.s] = mid + extent / 2;
        if (o.labelPos === "inside") {
            svg.append(upright
                ? text(x, mid, name, {fill: INK, "font-size": size, "text-anchor": "middle", "dominant-baseline": "central", transform: `rotate(-90 ${x} ${mid})`})
                : text(x, mid, name, {fill: INK, "font-size": size, "text-anchor": "middle", "dominant-baseline": "central"}));
        } else {
            // beside: left of the first column, right of the others, switched where it would leave the frame
            let leftSide = n.s === 0;
            if (leftSide && x - BAR / 2 - 14 - w < 10) leftSide = false;
            if (!leftSide && x + BAR / 2 + 14 + w > W - 10) leftSide = true;
            svg.append(text(leftSide ? x - BAR / 2 - 8 : x + BAR / 2 + 8, mid, name, {fill: INK, "font-size": size, "dominant-baseline": "central", "text-anchor": leftSide ? "end" : "start"}));
        }
    }

    // 5. column titles along the bottom (subtitles: regular)
    if (titles) ["Folder", "Class", "Cleaning state"].forEach((t, s) => svg.append(T(xs[s], H - 28, t, {fill: INK, "font-size": SIZE + 5, "text-anchor": "middle"})));
    return svg;
}

function infoX1(D, o) {
    const groups = folderGroups(D, o).sort((a, b) => b.w - a.w);
    return [
        {title: "Columns and bands", columns: ["Part", "Meaning"], rows: [
            ["columns, left to right", "top-level folder → rule-based class → cleaning state"],
            ["band width", o.measure === "size" ? "file size [MB]" : "number of files"],
            ["look", "after reference/1_hLU7jwLfETI7FloUxcoW3Q.png: outlined node boxes on top of the flows, fine white lines between strands, names on the boxes, column titles along the bottom"],
            ["boxes", `columns at x ${o.x1}, ${o.x2}, ${o.x3} of 1600; box width ${o.barWidth}; ${o.spread ? `spread over the full height (gaps at least ${o.barGap})` : `gap ${o.barGap}, aligned ${o.align}`}; order ${o.order === "name" ? "A to Z" : o.order === "small" ? "smallest first" : "largest first"}`],
            ["fillet", `${o.fillet} %: round caps grow out of the box ends into the gap (straight sides stay flush with the flows), at most half the gap less 1`],
            ["flows", `strength ${o.flowOpacity}; white strand lines ${o.strand} wide; colour = ${["folder", "class", "cleaning state"][num(o.colourBy)]}`],
            ["class rules", "first match of: cache, pipeline code, design GH, job data, run logs, settings / setup, log & metrics, presentation, tool models, robot backup / station, teammate reference, copied library, backup / archive, docs, other scripts, other"],
            ["state rules", "in use (named by the current setup's code or documented) → backup / duplicate (*bak, .rhl, backups) → generated (caches, data/log/data, graphics outputs) → reference (teammates, copied library, records, presentations, fallback GH) → untracked (new) → archive candidate (the rest)"]]},
        {title: "Bands", columns: ["Folder", "Class", "State", "Files", "MB"], rows: groups.map(g => [...g.stages, g.files, (g.bytes / 1e6).toFixed(2)])},
        {title: "Every file", textOnly: true, columns: ["Path", "Folder", "Class", "State", "Rule", "Git", "KB"],
         rows: D.folderState.map(f => [f.path, f.folder, f.cls, f.state, f.rule, f.git, (num(f.bytes) / 1024).toFixed(1)])},
    ];
}

// 7. X3 Script dependencies of the current setup: who imports, loads, runs, reads or writes what
function depNodes(D) {
    const kind = n => (/\.gh$/.test(n) ? "GH" : /\.py$/.test(n) ? "code" : /package|Rhino|git/.test(n) ? "external" : /\.md$|conversations/.test(n) ? "docs" : "data");
    const names = [...new Set(D.deps.flatMap(d => [d.source, d.target]))];
    return names.map(n => ({name: n, kind: kind(n), short: n.replace("presentations/data_graphics", "data_graphics").replace("data/log/scripts/", "")}))
        .sort((a, b) => NODE_KINDS.indexOf(a.kind) - NODE_KINDS.indexOf(b.kind) || a.name.localeCompare(b.name));
}

function bezierLength(p, c, q, steps = 60) {
    // a quadratic curve's length, and the curve parameter t at a given fraction of that length (arrowheads evenly along the curve)
    const pt = t => [(1 - t) * (1 - t) * p.x + 2 * (1 - t) * t * c.x + t * t * q.x, (1 - t) * (1 - t) * p.y + 2 * (1 - t) * t * c.y + t * t * q.y];
    const acc = [0];
    for (let i = 1; i <= steps; i++) { const [a, b] = [pt((i - 1) / steps), pt(i / steps)]; acc.push(acc[i - 1] + Math.hypot(b[0] - a[0], b[1] - a[1])); }
    const total = acc[steps] || 1;
    const tAt = f => {
        const goal = Math.max(0, Math.min(1, f)) * total, i = Math.max(1, acc.findIndex(v => v >= goal));
        return (i - 1 + (goal - acc[i - 1]) / ((acc[i] - acc[i - 1]) || 1)) / steps;
    };
    return {total, tAt};
}

function linkDirection(d, meaning) {
    // data flow: what is imported, loaded or read flows into the script; what is written or started flows out of it
    // dependency: always from the script to what it uses
    if (meaning === "use") return [d.source, d.target];
    return ["imports", "loads", "reads"].includes(d.relation) ? [d.target, d.source] : [d.source, d.target];
}

function drawX3final(D, o) {
    const svg = frame("Dependencies between the scripts of the current setup");
    const nodes = depNodes(D), RX = 360, RY = 300, at = {};
    nodes.forEach((n, k) => {
        const a = (-90 + k * 360 / nodes.length) * Math.PI / 180;
        at[n.name] = {x: CX + RX * Math.cos(a), y: CY + RY * Math.sin(a), a};
    });
    // links: a curve through the middle, coloured by relation; arrowheads show the direction (data flow or dependency)
    const radius = n => 5 + Math.sqrt(D.deps.filter(d => d.source === n || d.target === n).length) * 2;
    for (const d of D.deps) {
        const [from, to] = linkDirection(d, o.arrowMeaning), p = at[from], q = at[to], colour = o[`rel_${d.relation}`] || INK3;
        const cx = CX + (p.x + q.x - 2 * CX) * 0.15, cy = CY + (p.y + q.y - 2 * CY) * 0.15;
        svg.append(S("path", {d: `M${p.x},${p.y} Q${cx},${cy} ${q.x},${q.y}`, fill: "none", stroke: colour, "stroke-width": 2, "stroke-opacity": 0.75},
            S("title", {}, `${d.source} ${d.relation} ${d.target} (${d.evidence})`)));
        // two arrowheads at set fractions of the curve's length (0 % = at the start node, 100 % = just before the node it points to)
        const size = num(o.arrowSize), curve = bezierLength(p, {x: cx, y: cy}, q), stop = 1 - (radius(to) + 3) / curve.total;
        const ats = o.arrows ? [num(o.arrow1), num(o.arrow2)].map(pct => curve.tAt(stop * pct / 100)) : [];
        for (const t of ats) {
            const px = (1 - t) * (1 - t) * p.x + 2 * (1 - t) * t * cx + t * t * q.x, py = (1 - t) * (1 - t) * p.y + 2 * (1 - t) * t * cy + t * t * q.y;
            const ang = Math.atan2(2 * (1 - t) * (cy - p.y) + 2 * t * (q.y - cy), 2 * (1 - t) * (cx - p.x) + 2 * t * (q.x - cx));
            const tip = [px, py], back = a => [px - size * Math.cos(ang + a), py - size * Math.sin(ang + a)];
            svg.append(S("polygon", {points: [tip, back(0.45), back(-0.45)].map(v => v.join(",")).join(" "), fill: colour}));
        }
    }
    for (const n of nodes) {
        const {x, y, a} = at[n.name], links = D.deps.filter(d => d.source === n.name || d.target === n.name).length;
        svg.append(S("circle", {cx: x, cy: y, r: radius(n.name), fill: o[`kind_${n.kind}`] || INK2, stroke: SURFACE, "stroke-width": 2}, S("title", {}, `${n.name}: ${links} links`)));
        if (o.labels) {
            const right = Math.cos(a) >= -0.01, dx = (5 + Math.sqrt(links) * 2 + 8) * (right ? 1 : -1);
            svg.append(TH(x + dx, y + 5 + (Math.abs(Math.cos(a)) < 0.2 ? (Math.sin(a) < 0 ? -12 : 12) : 0), n.short, {"text-anchor": right ? "start" : "end", fill: INK, "font-size": SIZE - 2}));
        }
    }
    return svg;
}

function infoX3(D, o) {
    const nodes = depNodes(D);
    return [
        {title: "Arrows", columns: ["Part", "Meaning"], rows: [
            ["arrow direction", o.arrowMeaning === "use" ? "dependency: from the script to what it imports, loads, runs, reads or writes"
                : "data flow: imported, loaded and read files flow into the script; written files and started scripts flow out of it"],
            ["arrowheads", o.arrows ? `two per link, at ${o.arrow1} % and ${o.arrow2} % of its length (0 % = start node, 100 % = just before the node it points to)` : "off"],
            ["link colour", "relation (imports, loads, runs, reads, writes); node colour = kind (GH, code, data, docs, external)"]]},
        {title: "Links (from the code; GH links from the Handover)", columns: ["Script", "Relation", "File / module", "Data flows from", "Data flows to", "Evidence"],
         rows: D.deps.map(d => { const [f, t] = linkDirection(d, "data"); return [d.source, d.relation, d.target, f, t, d.evidence]; })},
        {title: "Nodes (clockwise from the top)", columns: ["Node", "Kind", "Links out", "Links in"],
         rows: nodes.map(n => [n.name, n.kind, D.deps.filter(d => d.source === n.name).length, D.deps.filter(d => d.target === n.name).length])},
    ];
}

// 8. Register: the final figures (same option style everywhere, grid colour on all graphs with a grid)
Object.assign(DRAW, {
    B1: {draw: drawB1final, info: infoB1, options: [gridOption(), {key: "line", label: "Line 1 colour", type: "color", default: INK},
        {key: "line2", label: "Line 2 (Python lines) colour", type: "color", default: "#257de0"},
        {key: "series", label: "Line 1", type: "select", default: "commits", choices: Object.fromEntries(Object.entries(B1_SERIES).filter(([k]) => k !== "python").map(([k, v]) => [k, v.label]))},
        // one shade switch and colour per phase track; all off = only the two lines (for export)
        ...TRACKS.flatMap(t => [{key: `shade_${t}`, label: `${t} shades`, type: "toggle", default: false},
                                {key: `track_${t}`, label: `${t} colour`, type: "color", default: {Robot: "#257de0", Process: "#f47230", "Master GH": "#00b894", Sender: "#6a4ce2", Tools: "#f2a600"}[t]}]),
        {key: "shadeOpacity", label: "Shade strength", type: "range", min: 0.05, max: 0.6, step: 0.05, default: 0.2}]},
    C2a: {draw: (D, o) => drawC2measure(D, o, "depth"), info: D => infoC2(D, "depth"), options: [gridOption(), ...headOptions()]},
    C2b: {draw: (D, o) => drawC2measure(D, o, "tilt"), info: D => infoC2(D, "tilt"), options: [gridOption(), ...headOptions()]},
    D1a: {draw: drawD1a, info: (D, o) => infoD1(D, o, "minutes"), options: [gridOption(),
        {key: "runs", label: "Runs", type: "select", default: "all", choices: {all: "all runs (real + RobotStudio)", real: "all real runs", full: "full stamping jobs (real)"}},
        {key: "actual", label: "Actual", type: "color", default: INK}, {key: "estimate", label: "Estimated", type: "color", default: "#257de0"},
        {key: "hatch", label: "Hatch between the lines", type: "toggle", default: true}, {key: "hatchColour", label: "Hatch colour", type: "color", default: "#a3a3a3"},
        {key: "hatchAngle", label: "Hatch angle [°]", type: "range", min: 0, max: 180, step: 5, default: 45},
        {key: "hatchSpacing", label: "Hatch spacing", type: "range", min: 3, max: 20, step: 1, default: 7},
        {key: "hatchWidth", label: "Hatch line width", type: "range", min: 0.5, max: 4, step: 0.25, default: 1.25}]},
    D1b: {draw: drawD1b, info: (D, o) => infoD1(D, o, "ratio"), options: [gridOption(),
        {key: "runs", label: "Runs", type: "select", default: "all", choices: {all: "all runs (real + RobotStudio)", real: "all real runs", full: "full stamping jobs (real)"}},
        {key: "full", label: "Full job, real", type: "color", default: "#f47230"}, {key: "real", label: "Real robot", type: "color", default: INK2},
        {key: "studio", label: "RobotStudio", type: "color", default: INK2},
        {key: "connect", label: "Line", type: "select", default: "all", choices: {all: "all runs in order", full: "full jobs only", off: "off"}},
        {key: "joinLine", label: "Line colour", type: "color", default: INK3}]},
    D2: {...DRAW.D2, info: infoD2, options: [gridOption(), {key: "labels", label: "Labels", type: "toggle", default: true}, ...DRAW.D2.options]},
    X4: {...DRAW.X4, info: infoX4},
    X1: {draw: drawX1final, info: infoX1, options: [
        {key: "measure", label: "Band width", type: "select", default: "files", choices: {files: "number of files", size: "file size (MB)"}},
        {key: "colourBy", label: "Colour by", type: "select", default: "2", choices: {0: "folder", 1: "class", 2: "cleaning state"}},
        // labels: on the boxes (as the reference) or beside them; counts; size; white halo; column titles along the bottom
        {key: "labels", label: "Labels", type: "toggle", default: true},
        {key: "labelPos", label: "Labels", type: "select", default: "inside", choices: {inside: "on the boxes", beside: "beside the boxes"}, group: "labels"},
        {key: "counts", label: "Counts in labels", type: "toggle", default: false, group: "labels"},
        {key: "labelSize", label: "Label size", type: "range", min: 9, max: 22, step: 1, default: 14, group: "labels"},
        {key: "halo", label: "Label halo", type: "toggle", default: false, group: "labels"},
        {key: "skipOverlap", label: "Hide labels that would overlap", type: "toggle", default: true, group: "labels"},
        {key: "titles", label: "Column titles", type: "toggle", default: true, group: "labels"},
        // node boxes: white with a thin outline (reference), width, fillet
        {key: "nodeFill", label: "Box fill", type: "color", default: SURFACE}, {key: "bars", label: "Box outline", type: "color", default: INK},
        {key: "outline", label: "Outline width", type: "range", min: 0, max: 4, step: 0.5, default: 1.5},
        // where the boxes sit: three column positions, box width, gaps (spread over the height, or fixed), order and alignment
        {key: "x1", label: "Folder column x", type: "range", min: 40, max: 1560, step: 10, default: 110},
        {key: "x2", label: "Class column x", type: "range", min: 40, max: 1560, step: 10, default: 800},
        {key: "x3", label: "State column x", type: "range", min: 40, max: 1560, step: 10, default: 1490},
        {key: "barWidth", label: "Box width", type: "range", min: 2, max: 60, step: 1, default: 30},
        {key: "spread", label: "Spread boxes over the full height", type: "toggle", default: true},
        {key: "barGap", label: "Gap between boxes (smallest)", type: "range", min: 0, max: 30, step: 1, default: 10},
        {key: "fillet", label: "Box fillet [%]", type: "range", min: 0, max: 100, step: 5, default: 0},
        {key: "order", label: "Box order (folder, class)", type: "select", default: "large", choices: {large: "largest first", small: "smallest first", name: "A to Z"}},
        {key: "stateOrder", label: "State order", type: "select", default: "fixed", choices: {fixed: "in use → archive", size: "as the box order"}},
        {key: "align", label: "Align boxes (when not spread)", type: "select", default: "middle", choices: {top: "top", middle: "middle", bottom: "bottom"}},
        // flows: strength and the fine white lines between strands
        {key: "flowOpacity", label: "Flow strength", type: "range", min: 0.2, max: 1, step: 0.05, default: 0.85},
        {key: "strand", label: "Strand lines", type: "range", min: 0, max: 2, step: 0.1, default: 0.6},
        ...STATE_ORDER.map((s, k) => ({key: `state_${k}`, label: s, type: "color", default: ["#ff5a83", "#a9d153", "#6f9bd1", "#fad23c", "#f0884a", "#9b7fd1"][k]}))]},
    X3: {draw: drawX3final, info: infoX3, options: [
        {key: "labels", label: "Labels", type: "toggle", default: true},
        {key: "arrowMeaning", label: "Arrows show", type: "select", default: "data", choices: {data: "direction of data flow", use: "dependency (script → what it uses)"}},
        {key: "arrows", label: "Arrowheads", type: "toggle", default: true},
        {key: "arrow1", label: "Arrowhead 1 at [% of the link]", type: "range", min: 0, max: 100, step: 1, default: 50, group: "arrows"},
        {key: "arrow2", label: "Arrowhead 2 at [% of the link]", type: "range", min: 0, max: 100, step: 1, default: 100, group: "arrows"},
        {key: "arrowSize", label: "Arrow size", type: "range", min: 4, max: 24, step: 1, default: 11},
        ...RELATIONS.map((r, k) => ({key: `rel_${r}`, label: r, type: "color", default: [INK, "#257de0", "#6a4ce2", "#00b894", "#f47230"][k]})),
        ...NODE_KINDS.map((n, k) => ({key: `kind_${n}`, label: n, type: "color", default: ["#257de0", INK, "#00b894", "#f2a600", "#8c8c8c"][k]}))]},
});
