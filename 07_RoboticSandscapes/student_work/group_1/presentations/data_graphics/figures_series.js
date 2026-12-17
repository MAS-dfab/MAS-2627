// Companion series (16 Dec): figures in one visual family beside the finals, after the references in reference/
// (FT ribbon chord, edge bundling, radial dendrogram, small-multiple networks). Vivid colours as the restyled X1.
// S0: shared pieces (ring arcs with tick scales, ribbons, call-out notes, direction cues). Chords: S1 parts → parts (X3), S2 areas changed together (B1),
// S3 folder → cleaning state (X1), S4a/b/c head → depth, tilt or seconds band (C2a, C2b, D2). S5: file-level edge bundling (X3). S6: flare style for X4 (a switch on X4).
// S7: one network per stamp job version (small multiples, C2a).
// Loaded after figures_final.js; uses its helpers (S, T, TT, TN, TH, frame, num, fmt, linkDirection, gridOption, X1_PALETTE).

// 1. Fixed values (not design values)
const SERIES_PARTS = [   // parts of the current setup, in ring order (neighbours on the ring are neighbours in the pipeline)
    ["GH", /\.gh$/], ["motion library", /^src\/sand_operation_abb\.py$/], ["sender", /^send_to_robot_abb\.py$|^src\/abb_/],
    ["fake robot", /^tests\//], ["data", /^data\/(?!log\/|conversations)|^data\/log\/runs|^docker\//], ["logging", /^data\/log\/(scripts|data)/], ["graphics", /^presentations\/data_graphics/],
    ["docs", /\.md$|^data\/conversations/], ["external", /package|Rhino|git/]];
const SERIES_COLOURS = ["#6f9bd1", "#fad23c", "#ff5a83", "#a9d153", "#f0884a", "#9b7fd1", "#4fc3c8", "#e86f6f", "#b5b5b5"];   // one per part, vivid (X1 reference)
const NOTE_SPOTS = [[60, 70, "start"], [W - 60, 70, "end"], [60, H - 120, "start"], [W - 60, H - 120, "end"]];   // where call-out notes sit (corners)

// DEFINITIONS
function ringPoint(r, a) {
    // a point on a circle around the centre; angle a in radians, 0 = top, clockwise
    return [CX + r * Math.sin(a), CY - r * Math.cos(a)];
}

function arcPath(r0, r1, a0, a1) {
    // a ring segment between two radii and two angles
    const big = a1 - a0 > Math.PI ? 1 : 0, [p0, p1, p2, p3] = [ringPoint(r1, a0), ringPoint(r1, a1), ringPoint(r0, a1), ringPoint(r0, a0)];
    return `M${p0} A${r1},${r1} 0 ${big} 1 ${p1} L${p2} A${r0},${r0} 0 ${big} 0 ${p3} Z`;
}

function ribbonPath(r, [s0, s1], [t0, t1], pull = 0) {
    // a ribbon from one stretch of the ring to another, curving through (or, for a loop on one arc, towards) the centre
    const mid = (s0 + t1) / 2, [cx, cy] = pull ? ringPoint(r * pull, mid) : [CX, CY];
    const big = (s, e) => (e - s > Math.PI ? 1 : 0);
    return `M${ringPoint(r, s0)} A${r},${r} 0 ${big(s0, s1)} 1 ${ringPoint(r, s1)} Q${cx},${cy} ${ringPoint(r, t0)} A${r},${r} 0 ${big(t0, t1)} 1 ${ringPoint(r, t1)} Q${cx},${cy} ${ringPoint(r, s0)} Z`;
}

function ribbonArrowPath(r, [s0, s1], [t0, t1], head, pull = 0) {
    // the same ribbon, but its receiving end narrows to an arrow tip on the ring (direction of the flow)
    const mid = (s0 + t1) / 2, [cx, cy] = pull ? ringPoint(r * pull, mid) : [CX, CY];
    const big = (s, e) => (e - s > Math.PI ? 1 : 0);
    return `M${ringPoint(r, s0)} A${r},${r} 0 ${big(s0, s1)} 1 ${ringPoint(r, s1)} Q${cx},${cy} ${ringPoint(r - head, t0)} L${ringPoint(r, (t0 + t1) / 2)} L${ringPoint(r - head, t1)} Q${cx},${cy} ${ringPoint(r, s0)} Z`;
}

function seriesNotes(svg, notes, o) {
    // call-out notes: italic text in the corners with a curved leader line to what they point at (only when switched on)
    if (!o.notes) return;
    // each note takes the free corner nearest to what it points at, so leaders stay short
    const free = [...NOTE_SPOTS.keys()];
    notes.slice(0, NOTE_SPOTS.length).forEach(n => {
        const k = free.sort((p, q) => Math.hypot(NOTE_SPOTS[p][0] - n.at[0], NOTE_SPOTS[p][1] - n.at[1]) - Math.hypot(NOTE_SPOTS[q][0] - n.at[0], NOTE_SPOTS[q][1] - n.at[1])).shift();
        const [x, y, anchor] = NOTE_SPOTS[k], lines = n.text.match(/.{1,34}(\s|$)/g).map(l => l.trim());
        lines.forEach((l, i) => svg.append(TN(x, y + i * 19, l, {fill: INK, "font-size": SIZE, "text-anchor": anchor})));
        // the leader starts at the inner edge of the text block, runs level, then bends once to the target
        const width = Math.max(...lines.map(l => textWidth(l, SIZE))), sx = anchor === "start" ? x + width + 10 : x - width - 10;
        const sy = y + (lines.length - 1) * 19 / 2 - 5, [tx, ty] = n.at;
        svg.append(S("path", {d: `M${sx},${sy} C${(sx + tx) / 2},${sy} ${tx},${(sy + ty) / 2} ${tx},${ty}`, fill: "none", stroke: INK, "stroke-width": 1}),
                   S("circle", {cx: tx, cy: ty, r: 3, fill: INK}));
    });
}

function ribbonMid(r, ribbon, pull = 0) {
    // the middle of a ribbon's centre line: halfway along the curve from the middle of one end to the middle of the other
    const ps = ringPoint(r, (ribbon.s[0] + ribbon.s[1]) / 2), pt = ringPoint(r, (ribbon.t[0] + ribbon.t[1]) / 2);
    const c = pull ? ringPoint(r * pull, (ribbon.s[0] + ribbon.t[1]) / 2) : [CX, CY];
    return [0.25 * ps[0] + 0.5 * c[0] + 0.25 * pt[0], 0.25 * ps[1] + 0.5 * c[1] + 0.25 * pt[1]];
}

function partOf(node) {
    return (SERIES_PARTS.find(([, rx]) => rx.test(node)) || ["external"])[0];
}

// 2. Chord layout: arcs sized by the links that leave and arrive (each part keeps an arc, even with only one direction);
//    per direction: one ribbon from the sender's outgoing stretch to the receiver's incoming stretch (colour = sender),
//    or combined: one ribbon per pair, both directions together (colour = the part that sends more, FT style)
function chordLayout(names, matrix, o) {
    const n = names.length, PAD = num(o.padding) * Math.PI / 180;
    const ends = names.map(() => []);   // per arc: its stretches, in ring order of the other end
    const ribbons = [];
    for (let a = 0; a < n; a++) for (let b = 0; b < n; b++) {
        if (o.mode === "combined") {
            if (b < a) continue;
            const w = matrix[a][b] + (a === b ? 0 : matrix[b][a]);
            if (!w) continue;
            const r = {a, b, w, from: matrix[a][b] >= matrix[b][a] ? a : b, both: [matrix[a][b], matrix[b][a]]};
            ribbons.push(r);
            ends[a].push({r, side: "s", other: b, w});
            if (a !== b) ends[b].push({r, side: "t", other: a, w});   // a loop keeps one stretch; it is split in two below
        } else if (matrix[a][b]) {
            const r = {a, b, w: matrix[a][b], from: a};
            ribbons.push(r);
            ends[a].push({r, side: "s", other: b, w: r.w, out: true});
            ends[b].push({r, side: "t", other: a, w: r.w, out: false});
        }
    }
    const sizes = ends.map(list => list.reduce((s, e) => s + e.w, 0)), total = sizes.reduce((s, v) => s + v, 0) || 1;
    // without a direction (changed together), a ribbon takes the colour of the larger of its two arcs
    if (o.undirected) for (const r of ribbons) r.from = sizes[r.a] >= sizes[r.b] ? r.a : r.b;
    // groups (o.groups: one group name per arc, neighbours together): a larger gap between groups, half of it before the first
    const groups = o.groups, GPAD = groups ? num(o.groupPadding) * Math.PI / 180 : 0, nGroups = groups ? new Set(groups).size : 0;
    const k = (2 * Math.PI - PAD * n - GPAD * nGroups) / total, arcs = [];
    let angle = GPAD / 2;
    names.forEach((name, i) => {
        if (groups && i > 0 && groups[i] !== groups[i - 1]) angle += GPAD;
        const a0 = angle;
        // outgoing stretches first, then incoming; each group in ring order starting after this arc (fewer crossings)
        const ringOrder = e => (e.other - i + n) % n;
        ends[i].sort((x, y) => (x.out === y.out ? 0 : x.out ? -1 : 1) || ringOrder(x) - ringOrder(y));
        for (const e of ends[i]) { e.r[e.side] = [angle, angle + e.w * k]; angle += e.w * k; }
        arcs.push({name, i, a0, a1: angle, size: sizes[i], out: matrix[i].reduce((s, v) => s + v, 0), in: matrix.reduce((s, row) => s + row[i], 0)});
        angle += PAD;
    });
    // a combined loop on one arc: its stretch split in two halves, so the ribbon leaves by one and returns by the other
    for (const r of ribbons) if (!r.t) { const [a0, a1] = r.s, m = (a0 + a1) / 2; r.s = [a0, m]; r.t = [m, a1]; }
    return {arcs, ribbons, k};
}

let GRADIENTS = 0;   // a running number, so every gradient on the page has its own id

function gradientFill(svg, [x0, y0], [x1, y1], c0, c1, a0, a1) {
    // a straight colour and opacity gradient from one point to another, in the figure's own coordinates (exports keep it)
    const defs = svg.querySelector("defs") || svg.insertBefore(S("defs", {}), svg.children[1] || null), id = `grad-${++GRADIENTS}`;
    defs.append(S("linearGradient", {id, gradientUnits: "userSpaceOnUse", x1: x0, y1: y0, x2: x1, y2: y1},
        S("stop", {offset: 0, "stop-color": c0, "stop-opacity": a0}), S("stop", {offset: 1, "stop-color": c1, "stop-opacity": a1})));
    return `url(#${id})`;
}

function borderAttrs(o, scale = 1) {
    // the border drawn around arcs (and, if chosen, ribbons): colour, thickness, line type
    const w = num(o.borderWidth) * scale;
    if (!w) return {stroke: "none"};
    const dash = {dashed: `${4 * w} ${3 * w}`, dotted: `0 ${2.5 * w}`}[o.borderType];
    return {stroke: o.borderColour, "stroke-width": w, ...(dash ? {"stroke-dasharray": dash, "stroke-linecap": "round"} : {}), "stroke-linejoin": "round"};
}

function cueMeaning(o, sender, receiver) {
    // the "direction" row of a copy table, in words
    const parts = {fade: `each ribbon is solid where it leaves the ${sender} and fades towards the ${receiver}`,
                   band: `band inside each arc: solid = outgoing stretch (${sender}), outlined = incoming stretch (${receiver})`,
                   arrow: `arrow tip where a ribbon enters the ${receiver}`};
    const use = {fadeband: ["fade", "band"], fade: ["fade"], both: ["arrow", "band"], arrow: ["arrow"], band: ["band"]}[o.cue] || [];
    return use.length ? use.map(k => parts[k]).join("; ") : "colour only";
}

function drawChord(svg, names, matrix, colours, o) {
    // the ring with tick scales and names, and the ribbons inside it
    const R = num(o.radius), TH_ = num(o.thickness), lay = chordLayout(names, matrix, o);
    // direction cues (only where links have a direction, one ribbon per direction): arrow tips at the receiver, an in/out band inside the arcs
    // fade: solid at the sender, faint at the receiver; colour gradient (o.gradient): sender colour to receiver colour
    const directed = !o.undirected && o.mode !== "combined", arrows = directed && ["arrow", "both"].includes(o.cue);
    const band = directed && ["band", "both", "fadeband"].includes(o.cue), fade = directed && ["fade", "fadeband"].includes(o.cue);
    const op = num(o.ribbonOpacity), ribbonBorder = o.borderOn === "both" ? borderAttrs(o, 0.5) : {stroke: "none"};
    lay.ribR = band ? R - 12 : R - 2;   // ribbons end just inside the band when it is shown
    const placed = [];                    // where arc names went, to keep the next one clear of them
    // muted ribbons (a highlight elsewhere) are light grey and drawn first, under the others;
    // faded ribbons (categories the figure fades out, o.faded) keep their colour at a share of the ribbon strength, drawn under the rest
    const muted = r => Boolean(o.muted && o.muted(r)), faded = r => Boolean(o.faded && o.faded(r));
    for (const r of [...lay.ribbons].sort((x, y) => muted(y) - muted(x) || faded(y) - faded(x))) {
        const self = r.a === r.b, pull = self ? 0.55 : 0, colour = o.ribbonColourOf ? o.ribbonColourOf(r) : colours[r.from];
        // the gradient runs from the middle of the sender's end (or, without a direction, the end of the arc that colours it) to the other end
        const [from, to] = r.from === r.a ? [r.s, r.t] : [r.t, r.s], other = r.from === r.a ? r.b : r.a;
        const p0 = ringPoint(lay.ribR, (from[0] + from[1]) / 2), p1 = ringPoint(lay.ribR, (to[0] + to[1]) / 2), far = Math.hypot(p1[0] - p0[0], p1[1] - p0[1]) > 1;
        const c1 = o.gradient ? colours[other] : colour, graded = far && (fade || c1 !== colour);
        const rop = faded(r) ? op * num(o.fadedStrength) : op, [cA, cB] = o.reverseGradient ? [c1, colour] : [colour, c1];   // reversed: the colours swap ends
        const paint = muted(r) ? {fill: RULE} : graded ? {fill: gradientFill(svg, p0, p1, cA, cB, rop, fade ? rop * num(o.fadeTo) : rop)} : {fill: colour, "fill-opacity": rop};
        // the ribbon's way across: through the centre, or along a route the figure gives (bundled through hubs)
        const d = o.route ? o.route(lay.ribR, r, arrows ? num(o.arrowHead) : 0, lay)
            : arrows ? ribbonArrowPath(lay.ribR, r.s, r.t, num(o.arrowHead), pull) : ribbonPath(lay.ribR, r.s, r.t, pull);
        svg.append(S("path", {d, ...paint, ...ribbonBorder},
            S("title", {}, o.undirected ? (self ? `${names[r.a]} alone: ${r.w} ${o.unit}` : `${names[r.a]} + ${names[r.b]}: ${r.w} ${o.unit}`)
                : o.mode === "combined" ? `${names[r.a]} ↔ ${names[r.b]}: ${r.both[0]} → / ${r.both[1]} ←` : `${names[r.a]} → ${names[r.b]}: ${r.w}`)));
    }
    for (const a of lay.arcs) {
        if (a.a1 <= a.a0) continue;
        svg.append(S("path", {d: arcPath(R, R + TH_, a.a0, a.a1), fill: colours[a.i], ...borderAttrs(o)}, S("title", {}, `${a.name}: ${a.out} out, ${a.in} in`)));
        if (band) {
            // the arc's outgoing stretch comes first (clockwise): solid; its incoming stretch: outlined only
            const split = a.a0 + a.out * lay.k;
            if (a.out) svg.append(S("path", {d: arcPath(R - 9, R - 3, a.a0, split), fill: colours[a.i]}, S("title", {}, `${a.name}: ${a.out} out`)));
            if (a.in) svg.append(S("path", {d: arcPath(R - 9, R - 3, split, a.a1), fill: SURFACE, stroke: colours[a.i], "stroke-width": 1.2}, S("title", {}, `${a.name}: ${a.in} in`)));
        }
        if (!o.labels) continue;
        // tick scale along the arc (every tickStep links), and the name outside it, turned to read from the side it sits on
        const step = num(o.tickStep), short = (a.a1 - a.a0) * R < 30;   // an arc under 30 units long gets no scale (its 0 would sit on the next)
        if (!short && o.ticks !== false) for (let v = 0; v <= a.size + 1e-9; v += step) {
            const t = a.a0 + v * lay.k, [x0, y0] = ringPoint(R + TH_ + 2, t), [x1, y1] = ringPoint(R + TH_ + 8, t), [lx, ly] = ringPoint(R + TH_ + 20, t);
            svg.append(S("line", {x1: x0, y1: y0, x2: x1, y2: y1, stroke: INK2, "stroke-width": 1}),
                       T(lx, ly + 4, v, {"text-anchor": "middle", "font-size": SIZE - 4, fill: INK2}));
        }
        const mid = (a.a0 + a.a1) / 2, right = Math.sin(mid) >= 0;
        if (o.radialNames) {
            // many small arcs: names point away from the centre, one per arc, never upside down
            svg.append(radialText(R + TH_ + (o.ticks !== false ? 30 : 10), mid * 180 / Math.PI - 90, a.name, {"font-size": SIZE - 2, fill: o.nameInk ? o.nameInk(a) : INK}));
            continue;
        }
        // the name outside the arc; where it would land on the last name, it steps further out (up to three rings of names)
        let ring = 0, [nx, ny] = ringPoint(R + TH_ + 48, mid);
        while (ring < 2 && placed.some(([px, py]) => Math.abs(px - nx) < textWidth(a.name, SIZE + 3) && Math.abs(py - ny) < SIZE + 6)) {
            ring += 1;
            [nx, ny] = ringPoint(R + TH_ + 48 + ring * 26, mid);
        }
        placed.push([nx, ny]);
        // names are labels (regular), not titles; where each went is kept (a figure may put a mark beside it)
        const anchor = Math.abs(Math.sin(mid)) < 0.15 ? "middle" : right ? "start" : "end";
        (lay.names = lay.names || [])[a.i] = {x: nx, y: ny, anchor, width: textWidth(a.name, SIZE + 3)};
        svg.append(T(nx, ny + 5, a.name, {"text-anchor": anchor, fill: INK, "font-size": SIZE + 3}));
    }
    return lay;
}

// 3. S1 "Parts depending on parts": the 43 links of X3 summed per part; direction = data flow
function partMatrix(D) {
    const names = SERIES_PARTS.map(p => p[0]), idx = Object.fromEntries(names.map((n, i) => [n, i]));
    const m = names.map(() => names.map(() => 0));
    for (const d of D.deps) {
        const [from, to] = linkDirection(d, "data");
        m[idx[partOf(from)]][idx[partOf(to)]] += 1;
    }
    // parts without any link are left out of the ring
    const keep = names.map((_, i) => m[i].some(v => v) || m.some(row => row[i]));
    const kept = names.filter((_, i) => keep[i]);
    return {names: kept, matrix: m.filter((_, i) => keep[i]).map(row => row.filter((_, j) => keep[j])), colourIndex: kept.map(n => names.indexOf(n))};
}

function drawS1(D, o) {
    const svg = frame("Parts of the current setup and the data flowing between them");
    const {names, matrix, colourIndex} = partMatrix(D), colours = colourIndex.map(i => o[`part_${i}`]);
    const lay = drawChord(svg, names, matrix, colours, {...o, gradient: o.ribbonColour === "gradient"});
    // notes: the largest flow between two parts, the largest flow inside one part, the part that receives the most
    const between = lay.ribbons.filter(r => r.a !== r.b).sort((x, y) => y.w - x.w)[0], inside = lay.ribbons.filter(r => r.a === r.b).sort((x, y) => y.w - x.w)[0];
    const receiver = [...lay.arcs].sort((x, y) => y.in - x.in)[0], R = num(o.radius);
    const notes = [];
    // named in the direction the data mostly flows (in "per pair" mode a ribbon holds both directions)
    if (between) {
        const to = between.from === between.a ? between.b : between.a;
        const count = o.mode === "combined" ? `${matrix[between.from][to]} links, ${matrix[to][between.from]} back` : `${between.w} links`;
        notes.push({text: `${names[between.from]} → ${names[to]}: the largest flow between two parts (${count})`, at: ribbonMid(lay.ribR, between)});
    }
    if (inside) notes.push({text: `Inside the ${names[inside.a]}: ${inside.w} links between its own files`, at: ribbonMid(lay.ribR, inside, 0.55)});
    if (receiver) notes.push({text: `${receiver.name} receives the most data (${receiver.in} links in, ${receiver.out} out)`, at: ringPoint(R + num(o.thickness) / 2, (receiver.a0 + receiver.a1) / 2)});
    seriesNotes(svg, notes, o);
    svg.notes = notes;
    return svg;
}

function infoS1(D, o) {
    const {names, matrix} = partMatrix(D), lay = chordLayout(names, matrix, o), grad = o.ribbonColour === "gradient";
    const svg = drawS1(D, o);
    return [
        {title: "How to read", columns: ["Part", "Meaning"], rows: [
            ["arcs", "one per part of the setup; arc length = links that leave plus links that arrive (data flow, as X3)"],
            ["ribbons", o.mode === "combined" ? `one per pair of parts, both directions together; colour = ${grad ? "the part that sends more, turning into the other part's colour" : "the part that sends more (FT style)"}`
                : `one per direction: from the sender's outgoing stretch (first on its arc, clockwise) to the receiver's incoming stretch; colour = ${grad ? "sender, turning into the receiver's colour" : "sender"}`],
            ["direction", o.mode === "combined" ? "the part that sends more (no other cue: a ribbon holds both directions)" : cueMeaning(o, "sending part", "receiving part")],
            ["borders", `${o.borderType}, ${o.borderWidth} wide, ${o.borderColour}, on ${o.borderOn === "both" ? "arcs and ribbons (ribbons at half)" : "arcs"}`],
            ["loops", "a ribbon that starts and ends on one arc = links between files of the same part"],
            ["ticks", `every ${o.tickStep} links along each arc, from 0 at its clockwise start`]]},
        {title: "Flows between parts (links, data-flow direction)", columns: ["From", "To", "Links"],
         rows: names.flatMap((a, i) => names.map((b, j) => [a, b, matrix[i][j]])).filter(r => r[2])},
        {title: "Arcs (clockwise from the top)", columns: ["Part", "Links out", "Links in", "Arc size"], rows: lay.arcs.map(a => [a.name, a.out, a.in, a.size])},
        {title: "Which files and modules belong to which part", columns: ["File / module", "Part"],
         rows: [...new Set(D.deps.flatMap(d => [d.source, d.target]))].sort().map(n => [n, partOf(n)])},
        {title: `Notes (${o.notes ? "shown" : "switched off"})`, columns: ["Note"], rows: (svg.notes || []).map(n => [n.text])},
    ];
}

// 4. S2 "Areas changed together" (companion to B1): commits that changed two areas (or folders) at once; loops = commits that changed one only
const S2_AREAS = ["python", "gh", "data", "docs", "models", "robot", "images", "setup", "other"];
const S2_PERIODS = {all: ["", "9999"], before: ["", "2026-12-08"], after: ["2026-12-08", "9999"]};   // PoWa and stamping from 8 Dec (events.json)
const S2_MAX_FOLDERS = 10;   // more folders than this share one arc

function coChange(D, o) {
    const [from, until] = S2_PERIODS[o.period] || S2_PERIODS.all;
    const rows = D.activity.filter(r => r.day >= from && r.day < until && (o.copied || !COPIED.test(r.folder)));
    // folders: the most changed ones keep their own arc, the rest share "(other folders)"
    const perFolder = {};
    for (const r of rows) (perFolder[r.folder] = perFolder[r.folder] || new Set()).add(r.commit);
    const topFolders = Object.keys(perFolder).sort((a, b) => perFolder[b].size - perFolder[a].size).slice(0, S2_MAX_FOLDERS);
    const keyOf = r => o.level === "folders" ? (topFolders.includes(r.folder) ? (r.folder === "." ? "(root)" : r.folder) : "(other folders)") : r.area;
    const byCommit = new Map();
    for (const r of rows) { if (!byCommit.has(r.commit)) byCommit.set(r.commit, new Set()); byCommit.get(r.commit).add(keyOf(r)); }
    const touched = {};
    for (const set of byCommit.values()) for (const k of set) touched[k] = (touched[k] || 0) + 1;
    const names = o.level === "folders" ? Object.keys(touched).sort((a, b) => touched[b] - touched[a] || a.localeCompare(b)) : S2_AREAS.filter(a => touched[a]);
    const idx = Object.fromEntries(names.map((n, i) => [n, i])), m = names.map(() => names.map(() => 0));
    // pairs counted once (upper triangle), a commit that changed one area only is a loop on that arc
    for (const set of byCommit.values()) {
        const list = [...set].map(k => idx[k]).sort((a, b) => a - b);
        if (list.length === 1) m[list[0]][list[0]] += 1;
        for (let i = 0; i < list.length; i++) for (let j = i + 1; j < list.length; j++) m[list[i]][list[j]] += 1;
    }
    return {names, matrix: m, touched, commits: byCommit.size};
}

function s2Options(o) {
    return {...o, mode: "combined", undirected: true, unit: "commits", gradient: o.ribbonColour === "gradient"};
}

function drawS2(D, o) {
    const svg = frame("Areas of the project changed together in one commit");
    const {names, matrix} = coChange(D, o), colours = names.map((n, i) => o.level === "folders" ? X1_PALETTE.concat("#b5b5b5")[Math.min(i, X1_PALETTE.length)] : o[`area_${S2_AREAS.indexOf(n)}`]);
    const oo = s2Options(o), lay = drawChord(svg, names, matrix, colours, oo), R = num(o.radius);
    // notes: the pair changed together most, the area most often changed alone, the area in the most commits
    const pair = lay.ribbons.filter(r => r.a !== r.b).sort((x, y) => y.w - x.w)[0], alone = lay.ribbons.filter(r => r.a === r.b).sort((x, y) => y.w - x.w)[0];
    const {touched} = coChange(D, o), most = names.slice().sort((a, b) => touched[b] - touched[a])[0], arc = lay.arcs.find(a => a.name === most);
    const notes = [];
    if (pair) notes.push({text: `${names[pair.a]} and ${names[pair.b]} changed together most often (${pair.w} commits)`, at: ribbonMid(lay.ribR, pair)});
    if (alone) notes.push({text: `${names[alone.a]} changed on its own in ${alone.w} commits`, at: ribbonMid(lay.ribR, alone, 0.55)});
    if (arc) notes.push({text: `${most} changed in ${touched[most]} commits, more than any other`, at: ringPoint(R + num(o.thickness) / 2, (arc.a0 + arc.a1) / 2)});
    seriesNotes(svg, notes, o);
    svg.notes = notes;
    return svg;
}

function infoS2(D, o) {
    const {names, matrix, touched, commits} = coChange(D, o), lay = chordLayout(names, matrix, s2Options(o)), svg = drawS2(D, o);
    return [
        {title: "How to read", columns: ["Part", "Meaning"], rows: [
            ["data", `${commits} commits with changed files, ${{all: "all days", before: "before 8 Dec (GoFa, carving)", after: "from 8 Dec (PoWa, stamping)"}[o.period]}; ${o.level}; copied-in folders ${o.copied ? "included" : "left out"}`],
            ["ribbons", `one per pair: commits that changed both; colour = ${o.ribbonColour === "gradient" ? "the larger of the two arcs, turning into the other's colour" : "the larger of the two arcs"}`],
            ["borders", `${o.borderType}, ${o.borderWidth} wide, ${o.borderColour}, on ${o.borderOn === "both" ? "arcs and ribbons (ribbons at half)" : "arcs"}`],
            ["loops", "a ribbon on one arc = commits that changed only that " + (o.level === "folders" ? "folder" : "area")],
            ["arcs", "arc length = its ribbon ends: shared commits counted once per partner, plus its own loop"],
            ["ticks", `every ${o.tickStep} along each arc, from 0 at its clockwise start`]]},
        {title: "Changed together (commits)", columns: ["A", "B", "Commits"],
         rows: names.flatMap((a, i) => names.map((b, j) => (j >= i ? [a, j === i ? "(alone)" : b, matrix[i][j]] : null))).filter(r => r && r[2])},
        {title: "Arcs (clockwise from the top)", columns: [o.level === "folders" ? "Folder" : "Area", "Commits that changed it", "Arc size"],
         rows: lay.arcs.map(a => [a.name, touched[a.name], a.size])},
        {title: `Notes (${o.notes ? "shown" : "switched off"})`, columns: ["Note"], rows: (svg.notes || []).map(n => [n.text])},
    ];
}

const chordLook = defaults => [   // the ring options shared by the chords
    {key: "labels", label: "Labels", type: "toggle", default: true},
    {key: "notes", label: "Call-out notes", type: "toggle", default: false},
    {key: "ticks", label: "Tick scale", type: "toggle", default: defaults.ticks ?? true, group: "labels"},
    {key: "tickStep", label: "Tick every", type: "range", min: 1, max: defaults.tickStep * 5, step: 1, default: defaults.tickStep, group: "labels"},
    {key: "radius", label: "Ring radius", type: "range", min: 180, max: 380, step: 10, default: defaults.radius ?? 300},
    {key: "thickness", label: "Arc thickness", type: "range", min: 6, max: 50, step: 2, default: defaults.thickness ?? 24},
    {key: "padding", label: "Gap between arcs [°]", type: "range", min: 0, max: 10, step: 0.5, default: defaults.padding ?? 3},
    {key: "ribbonOpacity", label: "Ribbon strength", type: "range", min: 0.2, max: 1, step: 0.05, default: 0.75},
    {key: "borderOn", label: "Borders on", type: "select", default: "both", choices: {both: "arcs and ribbons (ribbons at half thickness)", arcs: "arcs only"}},
    {key: "borderColour", label: "Border colour", type: "color", default: "#ffffff"},
    {key: "borderWidth", label: "Border thickness", type: "range", min: 0, max: 6, step: 0.5, default: 1.5},
    {key: "borderType", label: "Border line", type: "select", default: "solid", choices: {solid: "solid", dashed: "dashed", dotted: "dotted"}}];

const directionLook = () => [   // how a chord with directed links shows the direction (one ribbon per direction only)
    {key: "cue", label: "Direction shown by", type: "select", default: "fadeband", choices: {fadeband: "fade (solid at the sender) + in/out band", fade: "fade (solid at the sender, faint at the receiver)",
        band: "in/out band inside the arcs", both: "arrow tips + in/out band", arrow: "arrow tips at the receiver", none: "colour only"}},
    {key: "fadeTo", label: "Fade at the receiver (share of ribbon strength)", type: "range", min: 0, max: 1, step: 0.05, default: 0.2},
    {key: "arrowHead", label: "Arrow tip length", type: "range", min: 4, max: 40, step: 1, default: 14}];

// 5. S3 "Folder → cleaning state" (companion to X1): folders on one side of the ring, states on the other, ribbons = files (or MB)
function folderStateMatrix(D, o) {
    const groups = folderGroups(D, o), weight = f => groups.filter(g => g.stages[0] === f).reduce((s, g) => s + g.w, 0);
    const folders = [...new Set(groups.map(g => g.stages[0]))].sort((a, b) => weight(b) - weight(a)), states = STATE_ORDER.filter(s => groups.some(g => g.stages[2] === s));
    const names = [...folders, ...states], m = names.map(() => names.map(() => 0));
    for (const g of groups) m[folders.indexOf(g.stages[0])][folders.length + states.indexOf(g.stages[2])] += g.w;
    return {names, matrix: m, folders, states};
}

function drawS3(D, o) {
    const svg = frame("Folders of group_1 and the cleaning state of their files");
    const {names, matrix, folders, states} = folderStateMatrix(D, o);
    const folderColour = i => (o.folderColours === "single" ? o.folderColour : X1_PALETTE.concat("#b5b5b5")[Math.min(i, X1_PALETTE.length)]);
    const colours = [...folders.map((f, i) => folderColour(i)), ...states.map(s => o[`state_${STATE_ORDER.indexOf(s)}`])];
    const unit = o.measure === "size" ? "MB" : "files";
    // ribbons faded out: those into a ticked state, and those of the chosen folder
    const faded = r => o[`fadeState_${STATE_ORDER.indexOf(names[r.b])}`] === true || names[r.a] === o.fadeFolder;
    const look = {...o, mode: "direction", unit, faded, reverseGradient: o.colourBy === "gradient" && o.reverseGradient};
    const oo = o.colourBy === "gradient" ? {...look, gradient: true} : {...look, ribbonColourOf: r => colours[o.colourBy === "folder" ? r.a : r.b]};
    const lay = drawChord(svg, names, matrix, colours, oo), R = num(o.radius);
    // notes: the largest flow, the largest state, where the files in use come from
    const big = [...lay.ribbons].sort((x, y) => y.w - x.w)[0], top = [...lay.arcs].filter(a => a.i >= folders.length).sort((x, y) => y.in - x.in)[0];
    const inUse = names.indexOf("in use"), fromFolders = inUse < 0 ? 0 : folders.filter((f, i) => matrix[i][inUse]).length;
    const notes = [];
    if (big) notes.push({text: `${names[big.a]} → ${names[big.b]}: the largest flow (${fmt(big.w, 1)} ${unit})`, at: ribbonMid(lay.ribR, big)});
    if (top) notes.push({text: `${top.name}: ${fmt(top.in, 1)} ${unit}, the largest state`, at: ringPoint(R + num(o.thickness) / 2, (top.a0 + top.a1) / 2)});
    if (inUse >= 0) { const a = lay.arcs[inUse]; notes.push({text: `in use: ${fmt(a.in, 1)} ${unit} from ${fromFolders} folders`, at: ringPoint(R + num(o.thickness) / 2, (a.a0 + a.a1) / 2)}); }
    seriesNotes(svg, notes, o);
    svg.notes = notes;
    return svg;
}

function infoS3(D, o) {
    const {names, matrix, folders} = folderStateMatrix(D, o), unit = o.measure === "size" ? "MB" : "files", svg = drawS3(D, o);
    const lay = chordLayout(names, matrix, {...o, mode: "direction"});
    return [
        {title: "How to read", columns: ["Part", "Meaning"], rows: [
            ["arcs", `folders (clockwise from the top, largest first) on one side, cleaning states (in use → untracked) on the other; arc length = ${unit}`],
            ["ribbons", `${unit} of a folder in a cleaning state, from the folder to the state; colour = ${{folder: "folder", state: "cleaning state (as X1)", gradient: o.reverseGradient ? "state colour at the folder turning into the folder colour at the state (reversed)" : "folder colour turning into the state colour"}[o.colourBy]}`],
            ["folder colours", o.folderColours === "single" ? `all folders ${o.folderColour}` : "one per folder (as X1)"],
            ["faded out", [...STATE_ORDER.filter((s, k) => o[`fadeState_${k}`]).map(s => `into ${s}`), ...(o.fadeFolder && o.fadeFolder !== "none" ? [`from ${o.fadeFolder}`] : [])].join(", ") + (STATE_ORDER.some((s, k) => o[`fadeState_${k}`]) || (o.fadeFolder && o.fadeFolder !== "none") ? ` (at ${o.fadedStrength} of the ribbon strength)` : "none")],
            ["direction", cueMeaning(o, "folder", "state")],
            ["borders", `${o.borderType}, ${o.borderWidth} wide, ${o.borderColour}, on ${o.borderOn === "both" ? "arcs and ribbons (ribbons at half)" : "arcs"}`],
            ["rules", "folder, class and cleaning state as X1 (its copy table lists every file and the rule it matched); folders under 5 files share \"(small folders)\""]]},
        {title: `Folder → state (${unit})`, columns: ["Folder", "Cleaning state", unit === "MB" ? "MB" : "Files"],
         rows: folders.flatMap((f, i) => names.slice(folders.length).map((s, j) => [f, s, matrix[i][folders.length + j]])).filter(r => r[2]).map(r => [r[0], r[1], fmt(r[2], 2)])},
        {title: "Arcs (clockwise from the top)", columns: ["Folder / state", unit === "MB" ? "MB" : "Files"], rows: lay.arcs.map(a => [a.name, fmt(a.size, 2)])},
        {title: `Notes (${o.notes ? "shown" : "switched off"})`, columns: ["Note"], rows: (svg.notes || []).map(n => [n.text])},
    ];
}

// 6. S4 "Head → band" (companions to C2a, C2b, D2): the three heads on one half of the ring, bands of depth, tilt or seconds per press
//    on the other; ribbons = stamps (or presses) of a head in a band, coloured by head as in C2 and D2
const S4_MEASURES = {
    depth: {title: "Stamp heads and the depth of their stamps", unit: "mm", noun: "stamps", centred: false},
    tilt: {title: "Stamp heads and the tilt of their stamps", unit: "°", noun: "stamps", centred: true},     // bands centred on 0: a flat stamp sits in the middle band
    seconds: {title: "Stamp heads and the seconds per press on the real robot", unit: "s", noun: "presses", centred: false}};

function pressSeconds(D, day) {
    // seconds per press in the real runs in the sand (as D2), for one day or all
    const out = [];
    for (const r of D.runs.filter(r => r.where === "real" && RUN_JOB[r.day] && num(r.lowest_z) < 0 && (!day || r.day === day))) {
        const job = runJob(D, r);
        for (const op of D.runOps.filter(x => x.run === r.run && x.type === "Press")) {
            const jop = job && job.operations[num(op.operation) - 1];
            if (jop && jop.params.stamp_shape) out.push({head: jop.params.stamp_shape, v: num(op.actual_s)});
        }
    }
    return out;
}

function headBandValues(D, key, o) {
    // one {head, v} per stamp of the chosen job version(s), or per press of the chosen day
    if (key === "seconds") return pressSeconds(D, o.day);
    const jobs = c2Jobs(D), chosen = o.job === "all" ? jobs : [o.job === "last" ? jobs[jobs.length - 1] : jobs[num(o.job)]].filter(Boolean);
    return chosen.flatMap(j => j.operations.map(op => op.params || {}).filter(p => p.stamp_shape).map(p => ({head: p.stamp_shape, v: p[key] || 0})));
}

function headBandMatrix(D, key, o) {
    const values = headBandValues(D, key, o), w = num(o.bandWidth), off = S4_MEASURES[key].centred ? w / 2 : 0;
    // band k covers k*w - off up to (k+1)*w - off; with a last band (seconds), everything from its lower edge up shares it
    const last = o.lastBand !== undefined ? Math.floor(num(o.lastBand) / w + 1e-9) : Infinity;
    const bandOf = v => Math.min(last, Math.floor((v + off) / w + 1e-9));
    const ks = [...new Set(values.map(x => bandOf(x.v)))].sort((a, b) => a - b), heads = HEADS.filter(h => values.some(x => x.head === h));
    const u = S4_MEASURES[key].unit === "°" ? "°" : ` ${S4_MEASURES[key].unit}`;   // 5°, but 5 mm and 5 s
    const label = k => (k === last ? `${fmt(k * w - off, 1)}${u} and more` : `${fmt(k * w - off, 1)} to ${fmt((k + 1) * w - off, 1)}${u}`).replace(/-/g, "−");
    const names = [...heads, ...ks.map(label)], m = names.map(() => names.map(() => 0));
    for (const x of values) m[heads.indexOf(x.head)][heads.length + ks.indexOf(bandOf(x.v))] += 1;
    return {names, matrix: m, heads, bands: ks.map(label), values};
}

function bandColour(o, k, n) {
    // bands are an ordered measure: one ramp from the low colour to the high colour
    const t = n > 1 ? k / (n - 1) : 1, [a, b] = [o.lowColour, o.highColour].map(c => [1, 3, 5].map(i => parseInt(c.slice(i, i + 2), 16)));
    return "#" + a.map((v, i) => Math.round(v + (b[i] - v) * t).toString(16).padStart(2, "0")).join("");
}

function s4Source(D, key, o) {
    // what the figure was drawn from, in words
    if (key === "seconds") return o.day ? `real runs in the sand on ${dayLabel(o.day)}` : "all real runs in the sand";
    const jobs = c2Jobs(D), j = o.job === "last" ? jobs[jobs.length - 1] : jobs[num(o.job)];
    return o.job === "all" ? `all ${jobs.length} job versions together` : `job version ${dayLabel(j.day)} ${j.time} ${j.commit}`;
}

function drawS4(D, o, key) {
    const M = S4_MEASURES[key], svg = frame(M.title);
    const {names, matrix, heads, bands} = headBandMatrix(D, key, o);
    const colours = [...heads.map(h => o[`head_${h}`]), ...bands.map((b, k) => bandColour(o, k, bands.length))];
    const lay = drawChord(svg, names, matrix, colours, {...o, mode: "direction", unit: M.noun, gradient: o.ribbonColour === "gradient"}), R = num(o.radius);
    // the head shape in front of each head's name (above it where the name is centred)
    if (o.labels) heads.forEach((h, i) => {
        const p = lay.names && lay.names[i];
        if (!p) return;
        const [x, y] = p.anchor === "middle" ? [p.x, p.y - 20] : [p.anchor === "start" ? p.x - 14 : p.x + 14, p.y];
        svg.append(headMark(h, x, y, 8, colours[i]));
    });
    // notes: the largest head → band flow, the fullest band, the head with the widest spread
    const big = [...lay.ribbons].sort((x, y) => y.w - x.w)[0], full = lay.arcs.filter(a => a.i >= heads.length).sort((x, y) => y.in - x.in)[0];
    const spread = heads.map((h, i) => [h, matrix[i].filter(v => v).length]).sort((x, y) => y[1] - x[1])[0];
    const notes = [];
    if (big) notes.push({text: `${names[big.a]} → ${names[big.b]}: ${big.w} ${M.noun}, the largest flow`, at: ribbonMid(lay.ribR, big)});
    if (full) notes.push({text: `${full.name}: ${full.in} ${M.noun}, the fullest band`, at: ringPoint(R + num(o.thickness) / 2, (full.a0 + full.a1) / 2)});
    if (spread && spread[1] > 1) { const a = lay.arcs[heads.indexOf(spread[0])]; notes.push({text: `${spread[0]}: spread over ${spread[1]} bands, the widest`, at: ringPoint(R + num(o.thickness) / 2, (a.a0 + a.a1) / 2)}); }
    seriesNotes(svg, notes, o);
    svg.notes = notes;
    return svg;
}

function infoS4(D, o, key) {
    const M = S4_MEASURES[key], {names, matrix, heads, bands, values} = headBandMatrix(D, key, o), svg = drawS4(D, o, key);
    const lay = chordLayout(names, matrix, {...o, mode: "direction"});
    return [
        {title: "How to read", columns: ["Part", "Meaning"], rows: [
            ["data", `${values.length} ${M.noun}: ${s4Source(D, key, o)}`],
            ["arcs", `the heads (clockwise from the top) on one half, ${key} bands of ${o.bandWidth} ${M.unit} (low to high, clockwise) on the other; arc length = ${M.noun}`],
            ["ribbons", `${M.noun} of a head in a band, from the head to the band; colour = head (as ${key === "seconds" ? "D2" : "C2"})${o.ribbonColour === "gradient" ? ", turning into the band's colour" : ""}; band colours run from the low colour to the high colour`],
            ["bands", (M.centred ? "centred on 0 (a flat stamp sits in the middle band); a value on an edge goes to the higher band" : "lower edge included, upper edge not")
                + (key === "seconds" ? `; from ${Math.floor(num(o.lastBand) / num(o.bandWidth) + 1e-9) * num(o.bandWidth)} s up one last band (slowest press: ${fmt(Math.max(...values.map(x => x.v)), 1)} s)` : "")],
            ["direction", cueMeaning(o, "head", "band")],
            ["borders", `${o.borderType}, ${o.borderWidth} wide, ${o.borderColour}, on ${o.borderOn === "both" ? "arcs and ribbons (ribbons at half)" : "arcs"}`]]},
        {title: `Head → ${key} band (${M.noun})`, columns: ["Head", `${key} band`, M.noun[0].toUpperCase() + M.noun.slice(1)],
         rows: heads.flatMap((h, i) => bands.map((b, j) => [h, b, matrix[i][heads.length + j]])).filter(r => r[2])},
        {title: "Arcs (clockwise from the top)", columns: ["Head / band", M.noun[0].toUpperCase() + M.noun.slice(1)], rows: lay.arcs.map(a => [a.name, a.size])},
        {title: `Notes (${o.notes ? "shown" : "switched off"})`, columns: ["Note"], rows: (svg.notes || []).map(n => [n.text])},
    ];
}

const s4Options = key => [
    key === "seconds"
        ? {key: "day", label: "Runs", type: "select", default: "", choices: D => ({"": "all real runs in the sand", ...Object.fromEntries([...new Set(D.runs.filter(r => r.where === "real" && RUN_JOB[r.day] && num(r.lowest_z) < 0).map(r => r.day))].sort().map(d => [d, dayLabel(d)]))})}
        : {key: "job", label: "Job version", type: "select", default: "last", choices: D => ({last: "latest", all: "all versions together", ...Object.fromEntries(c2Jobs(D).map((j, k) => [String(k), `${dayLabel(j.day)} ${j.time} ${j.commit}`]))})},
    {key: "bandWidth", label: `Band width [${S4_MEASURES[key].unit}]`, type: "range", min: key === "seconds" ? 0.5 : 1, max: key === "seconds" ? 10 : 20, step: key === "seconds" ? 0.5 : 1,
     default: {depth: 5, tilt: 10, seconds: 2}[key]},
    // seconds have a long tail (a few slow presses): from here up they share one last band
    {key: "ribbonColour", label: "Ribbon colour", type: "select", default: "plain", choices: {plain: "head (as C2 and D2)", gradient: "gradient: head colour → band colour"}},
    ...(key === "seconds" ? [{key: "lastBand", label: "Last band from [s]", type: "range", min: 4, max: 60, step: 1, default: 20}] : []),
    ...directionLook(),
    ...chordLook({tickStep: key === "seconds" ? 200 : 20}),
    ...headOptions(),
    {key: "lowColour", label: "Band colour, low", type: "color", default: "#d4d4d4"},
    {key: "highColour", label: "Band colour, high", type: "color", default: "#3c3c3c"}];

// 7. S5 "File-level edge bundling" (companion to X3, look of X4): every file or module of X3's links is a dot on a circle, grouped by part;
//    each link curves from its sender through the sender's part hub, the centre and the receiver's part hub (hierarchical edge bundling)
function shortName(n) {
    // a file's own name; a folder keeps its parent (data/log/runs), a named source keeps its note (git (history))
    const m = n.replace("presentations/data_graphics", "data_graphics").replace("data/conversations", "conversations");
    if (m.includes(" (")) return m;
    const parts = m.split("/"), last = parts[parts.length - 1];
    return last.includes(".") || parts.length < 2 ? last : parts.slice(-2).join("/");
}

function bundleLayout(D, o) {
    // leaves in part order (as S1), names sorted inside a part; a gap of o.partGap leaf spaces between parts
    const partNames = SERIES_PARTS.map(p => p[0]), nodes = [...new Set(D.deps.flatMap(d => [d.source, d.target]))];
    const byPart = partNames.map(p => nodes.filter(n => partOf(n) === p).sort((a, b) => shortName(a).localeCompare(shortName(b)))).map((list, i) => ({part: partNames[i], i, list})).filter(g => g.list.length);
    const gap = num(o.partGap), slots = nodes.length + gap * byPart.length, step = 2 * Math.PI / slots, R = num(o.radius), hubR = R * num(o.hubRadius);
    const leaf = {}, hubs = [];
    let at = gap / 2;
    for (const g of byPart) {
        const a0 = at * step;
        g.list.forEach(n => { leaf[n] = {name: n, part: g.part, pi: g.i, a: (at + 0.5) * step}; at += 1; });
        const a1 = at * step;
        hubs.push({...g, a0, a1, p: ringPoint(hubR, (a0 + a1) / 2)});
        at += gap;
    }
    const links = D.deps.map(d => {
        const [from, to] = linkDirection(d, o.meaning);
        return {d, from: leaf[from], to: leaf[to], inside: partOf(from) === partOf(to)};
    });
    return {leaf, hubs, links, R, step};
}

function basisPath(pts) {
    // a smooth curve that follows the control points without passing through the middle ones (uniform B-spline, as d3 curveBasis)
    let d = "", x0, y0, x1, y1, k = 0;
    const bez = (x, y) => (d += ` C${(2 * x0 + x1) / 3},${(2 * y0 + y1) / 3} ${(x0 + 2 * x1) / 3},${(y0 + 2 * y1) / 3} ${(x0 + 4 * x1 + x) / 6},${(y0 + 4 * y1 + y) / 6}`);
    for (const [x, y] of pts) {
        if (k === 0) d = `M${x},${y}`;
        else if (k === 2) { d += ` L${(5 * x0 + x1) / 6},${(5 * y0 + y1) / 6}`; bez(x, y); }
        else if (k > 2) bez(x, y);
        k += 1; x0 = x1; y0 = y1; x1 = x; y1 = y;
    }
    if (k >= 3) bez(x1, y1);
    if (k >= 2) d += ` L${x1},${y1}`;
    return d;
}

function bundleRoute(lay, link, beta) {
    // control points: sender, its hub, (the centre and the receiver's hub when the parts differ), receiver;
    // pulled towards the straight line by 1 - beta (beta 1 = fully bundled, 0 = straight)
    const R = lay.R, p0 = ringPoint(R, link.from.a), p1 = ringPoint(R, link.to.a), hub = l => lay.hubs.find(h => h.i === l.pi).p;
    const pts = link.inside ? [p0, hub(link.from), p1] : [p0, hub(link.from), [CX, CY], hub(link.to), p1];
    const n = pts.length - 1;
    return pts.map(([x, y], i) => [beta * x + (1 - beta) * (p0[0] + (i / n) * (p1[0] - p0[0])), beta * y + (1 - beta) * (p0[1] + (i / n) * (p1[1] - p0[1]))]);
}

function drawS5lines(D, o) {
    // the first S5 (16 Dec): dots and lines; tabled after the user asked for arcs as in the other chords
    const svg = frame("Files of the current setup and the links between them, bundled by part");
    const lay = bundleLayout(D, o), colour = l => o[`part_${l.pi}`], op = num(o.linkOpacity), fade = o.cue === "fade", focus = o.focus;
    // the tree (root → part hubs → files), faint, as X4
    if (o.tree) for (const h of lay.hubs) {
        svg.append(S("line", {x1: CX, y1: CY, x2: h.p[0], y2: h.p[1], stroke: INK3, "stroke-width": 1}));
        for (const n of h.list) { const [x, y] = ringPoint(lay.R, lay.leaf[n].a); svg.append(S("line", {x1: h.p[0], y1: h.p[1], x2: x, y2: y, stroke: INK3, "stroke-width": 0.8})); }
    }
    // part arcs just inside the dots
    for (const h of lay.hubs) svg.append(S("path", {d: arcPath(lay.R - 16, lay.R - 9, h.a0 + lay.step * 0.1, h.a1 - lay.step * 0.1), fill: o[`part_${h.i}`]}, S("title", {}, `${h.part}: ${h.list.length} files`)));
    // links; with a file highlighted, the others turn light grey and are drawn first
    const touches = l => !focus || l.from.name === focus || l.to.name === focus;
    for (const l of [...lay.links].sort((x, y) => touches(x) - touches(y))) {
        const pts = bundleRoute(lay, l, num(o.bundling)), p0 = pts[0], p1 = pts[pts.length - 1];
        const c0 = touches(l) ? colour(l.from) : RULE, c1 = touches(l) && o.ribbonColour === "gradient" ? colour(l.to) : c0;
        const graded = touches(l) && (fade || c1 !== c0);
        const paint = graded ? {stroke: gradientFill(svg, p0, p1, c0, c1, op, fade ? op * num(o.fadeTo) : op)} : {stroke: c0, "stroke-opacity": touches(l) ? op : 1};
        svg.append(S("path", {d: basisPath(pts), fill: "none", ...paint, "stroke-width": num(o.linkWidth), "stroke-linecap": "round"},
            S("title", {}, `${l.from.name} → ${l.to.name} (${l.d.relation})`)));
    }
    // the dots and their names, turned to read from outside
    for (const n of Object.values(lay.leaf)) {
        const [x, y] = ringPoint(lay.R, n.a), dim = focus && focus !== n.name && !lay.links.some(l => touches(l) && (l.from === n || l.to === n));
        svg.append(S("circle", {cx: x, cy: y, r: 4.5, fill: dim ? RULE : o[`part_${n.pi}`], stroke: SURFACE, "stroke-width": 1.5}, S("title", {}, `${n.name} (${n.part})`)));
        if (o.labels) svg.append(radialText(lay.R + 12, n.a * 180 / Math.PI - 90, shortName(n.name), {"font-size": SIZE - 2, fill: dim ? INK3 : INK, ...(focus === n.name ? {"font-weight": "bold"} : {})}));
    }
    if (o.labels) legend(svg, lay.hubs.map(h => [o[`part_${h.i}`], h.part]), 40, H - 28);
    // notes: the most connected file, links between parts against links inside one part, the part with the most links leaving it
    const degree = n => lay.links.filter(l => l.from === n || l.to === n).length, top = Object.values(lay.leaf).sort((a, b) => degree(b) - degree(a))[0];
    const between = lay.links.filter(l => !l.inside).length, notes = [];
    if (top) notes.push({text: `${shortName(top.name)}: ${degree(top)} links, the most connected file`, at: ringPoint(lay.R, top.a)});
    notes.push({text: `${between} of ${lay.links.length} links cross between parts (through the centre), ${lay.links.length - between} stay inside one part`, at: [CX, CY]});
    seriesNotes(svg, notes, o);
    svg.notes = notes;
    return svg;
}

function infoS5lines(D, o) {
    const lay = bundleLayout(D, o), svg = drawS5lines(D, o), leaves = Object.values(lay.leaf).sort((a, b) => a.a - b.a);
    const deg = (n, side) => lay.links.filter(l => l[side] === n).length;
    return [
        {title: "How to read", columns: ["Part", "Meaning"], rows: [
            ["dots", `one per file, folder or outside source in X3's links (${leaves.length}), grouped by part (as S1), clockwise from the top; arc inside the dots = the part`],
            ["links", `${lay.links.length} (as X3), ${o.meaning === "use" ? "from the script to what it uses" : "in the direction the data flows"}; colour = ${o.ribbonColour === "gradient" ? "sender's part, turning into the receiver's part" : "sender's part"}`],
            ["direction", o.cue === "fade" ? "each link is solid at its sender and fades towards its receiver" : "colour only"],
            ["bundling", `${o.bundling}: links run through their part's hub and, between parts, the centre (1 = fully bundled, 0 = straight lines)`],
            ["tree", o.tree ? "shown: the centre, a hub per part, a line to every file (the bundling follows it)" : "hidden"],
            ["highlight", o.focus ? `${o.focus}: its links in colour, the rest light grey` : "none"]]},
        {title: "Links (data-flow direction unless set otherwise)", columns: ["From", "To", "Relation", "From part", "To part", "Route"],
         rows: lay.links.map(l => [l.from.name, l.to.name, l.d.relation, l.from.part, l.to.part, l.inside ? "inside one part" : "between parts"])},
        {title: "Dots (clockwise from the top)", columns: ["File / module", "Label", "Part", "Links out", "Links in"],
         rows: leaves.map(n => [n.name, shortName(n.name), n.part, deg(n, "from"), deg(n, "to")])},
        {title: `Notes (${o.notes ? "shown" : "switched off"})`, columns: ["Note"], rows: (svg.notes || []).map(n => [n.text])},
    ];
}

const s5Options = () => [
    {key: "labels", label: "Labels and legend", type: "toggle", default: true},
    {key: "notes", label: "Call-out notes", type: "toggle", default: false},
    {key: "meaning", label: "Links point", type: "select", default: "data", choices: {data: "in the direction data flows (as X3)", use: "from the script to what it uses"}},
    {key: "cue", label: "Direction shown by", type: "select", default: "fade", choices: {fade: "fade (solid at the sender, faint at the receiver)", none: "colour only"}},
    {key: "fadeTo", label: "Fade at the receiver (share of link strength)", type: "range", min: 0, max: 1, step: 0.05, default: 0.2},
    {key: "ribbonColour", label: "Link colour", type: "select", default: "plain", choices: {plain: "sender's part", gradient: "gradient: sender's part → receiver's part"}},
    {key: "focus", label: "Highlight", type: "select", default: "", choices: D => ({"": "none", ...Object.fromEntries([...new Set(D.deps.flatMap(d => [d.source, d.target]))].sort().map(n => [n, shortName(n)]))})},
    {key: "bundling", label: "Bundling strength", type: "range", min: 0, max: 1, step: 0.05, default: 0.85},
    {key: "tree", label: "Show the tree (centre, part hubs)", type: "toggle", default: false},
    {key: "radius", label: "Circle radius", type: "range", min: 180, max: 330, step: 10, default: 250},
    {key: "hubRadius", label: "Part hubs at [share of radius]", type: "range", min: 0.2, max: 0.9, step: 0.05, default: 0.55},
    {key: "partGap", label: "Gap between parts [dots]", type: "range", min: 0, max: 4, step: 0.5, default: 1.5},
    {key: "linkWidth", label: "Link width", type: "range", min: 0.5, max: 6, step: 0.5, default: 2.5},
    {key: "linkOpacity", label: "Link strength", type: "range", min: 0.2, max: 1, step: 0.05, default: 0.85},
    ...SERIES_PARTS.map(([name], i) => ({key: `part_${i}`, label: name, type: "color", default: SERIES_COLOURS[i]}))];

// S5 as a chord (user, 16 Dec): every file is an arc (length = its links), files of a part side by side with a larger gap between parts;
// ribbons are bundled: each edge curves through the sender's part hub, the centre and the receiver's part hub
function fileMatrix(D, o) {
    const partNames = SERIES_PARTS.map(p => p[0]), nodes = [...new Set(D.deps.flatMap(d => [d.source, d.target]))];
    const files = nodes.sort((a, b) => partNames.indexOf(partOf(a)) - partNames.indexOf(partOf(b)) || shortName(a).localeCompare(shortName(b)));
    const m = files.map(() => files.map(() => 0));
    for (const d of D.deps) { const [from, to] = linkDirection(d, o.meaning); m[files.indexOf(from)][files.indexOf(to)] += 1; }
    return {files, names: files.map(shortName), matrix: m, parts: files.map(partOf), partIndex: files.map(f => partNames.indexOf(partOf(f)))};
}

function bundledRibbonPath(r, rb, head, via, beta) {
    // a ribbon whose two edges follow the bundled route (via = hub points between the ends); the receiving end can narrow to a tip
    const big = (s, e) => (e - s > Math.PI ? 1 : 0), [s0, s1] = rb.s, [t0, t1] = rb.t, inner = head ? r - head : r;
    const edge = (p, q, pts) => {
        const all = [p, ...pts, q], n = all.length - 1;
        const straight = all.map(([x, y], i) => [beta * x + (1 - beta) * (p[0] + (i / n) * (q[0] - p[0])), beta * y + (1 - beta) * (p[1] + (i / n) * (q[1] - p[1]))]);
        return basisPath(straight).replace(/^M\S+/, "");   // continues the path from where it stands
    };
    let d = `M${ringPoint(r, s0)} A${r},${r} 0 ${big(s0, s1)} 1 ${ringPoint(r, s1)}`;
    d += edge(ringPoint(r, s1), ringPoint(inner, t0), via);
    d += head ? ` L${ringPoint(r, (t0 + t1) / 2)} L${ringPoint(inner, t1)}` : ` A${r},${r} 0 ${big(t0, t1)} 1 ${ringPoint(r, t1)}`;
    d += edge(ringPoint(inner, t1), ringPoint(r, s0), [...via].reverse());
    return d + " Z";
}

function partHubs(lay, parts, o) {
    // one hub per part, at a share of the radius, in the middle of the part's arcs
    const hubs = {};
    for (const p of new Set(parts)) {
        const arcs = lay.arcs.filter(a => parts[a.i] === p), mid = (arcs[0].a0 + arcs[arcs.length - 1].a1) / 2;
        hubs[p] = {part: p, a0: arcs[0].a0, a1: arcs[arcs.length - 1].a1, p: ringPoint(num(o.radius) * num(o.hubRadius), mid), arcs};
    }
    return hubs;
}

function drawS5(D, o) {
    const svg = frame("Files of the current setup and the links between them, bundled by part");
    const {files, names, matrix, parts, partIndex} = fileMatrix(D, o), colours = partIndex.map(i => o[`part_${i}`]);
    const focus = files.indexOf(o.focus), touches = r => focus < 0 || r.a === focus || r.b === focus;
    let hubs = null;
    const route = (r, rb, head, lay) => {
        hubs = hubs || partHubs(lay, parts, o);
        const ha = hubs[parts[rb.a]].p, hb = hubs[parts[rb.b]].p;
        return bundledRibbonPath(r, rb, head, parts[rb.a] === parts[rb.b] ? [ha] : [ha, [CX, CY], hb], num(o.bundling));
    };
    // the tree under everything (centre → part hubs → files), faint, as X4
    const look = {...o, unit: "links", groups: parts, route, gradient: o.ribbonColour === "gradient", radialNames: true, muted: r => !touches(r),
                  nameInk: a => (focus < 0 || a.i === focus || matrix[a.i][focus] || matrix[focus][a.i] ? INK : INK3)};
    if (o.tree) {
        const lay0 = chordLayout(names, matrix, look), h0 = partHubs(lay0, parts, o);
        for (const h of Object.values(h0)) {
            svg.append(S("line", {x1: CX, y1: CY, x2: h.p[0], y2: h.p[1], stroke: INK3, "stroke-width": 1}));
            for (const a of h.arcs) { const [x, y] = ringPoint(num(o.radius), (a.a0 + a.a1) / 2); svg.append(S("line", {x1: h.p[0], y1: h.p[1], x2: x, y2: y, stroke: INK3, "stroke-width": 0.8})); }
        }
    }
    const lay = drawChord(svg, names, matrix, colours, look);
    if (o.labels) legend(svg, [...new Set(partIndex)].map(i => [o[`part_${i}`], SERIES_PARTS[i][0]]), 40, H - 28);
    // notes: the most connected file, links between parts against links inside one part
    const top = [...lay.arcs].sort((x, y) => y.size - x.size)[0], between = D.deps.filter(d => partOf(d.source) !== partOf(d.target)).length, notes = [];
    if (top) notes.push({text: `${top.name}: ${top.size} links, the most connected file`, at: ringPoint(num(o.radius) + num(o.thickness) / 2, (top.a0 + top.a1) / 2)});
    notes.push({text: `${between} of ${D.deps.length} links cross between parts (through the centre), ${D.deps.length - between} stay inside one part`, at: [CX, CY]});
    seriesNotes(svg, notes, o);
    svg.notes = notes;
    return svg;
}

function infoS5(D, o) {
    const {files, names, matrix, parts} = fileMatrix(D, o), svg = drawS5(D, o);
    const lay = chordLayout(names, matrix, {...o, groups: parts});
    return [
        {title: "How to read", columns: ["Part", "Meaning"], rows: [
            ["arcs", `one per file, folder or outside source in X3's links (${files.length}), grouped by part (as S1), clockwise from the top; arc length = links out + in; a larger gap between parts`],
            ["ribbons", `${o.mode === "combined" ? "one per pair of files, both directions together" : "one per link"} (${D.deps.length} links, as X3), ${o.meaning === "use" ? "from the script to what it uses" : "in the direction the data flows"}; colour = ${o.ribbonColour === "gradient" ? "sender's part, turning into the receiver's part" : "sender's part"}`],
            ["direction", o.mode === "combined" ? "the file that sends more (a ribbon holds both directions)" : cueMeaning(o, "sending file", "receiving file")],
            ["bundling", `${o.bundling}: ribbon edges run through their part's hub and, between parts, the centre (1 = fully bundled, 0 = straight)`],
            ["tree", o.tree ? "shown: the centre, a hub per part, a line to every file (the bundling follows it)" : "hidden"],
            ["highlight", o.focus ? `${o.focus}: its ribbons in colour, the rest light grey` : "none"],
            ["borders", `${o.borderType}, ${o.borderWidth} wide, ${o.borderColour}, on ${o.borderOn === "both" ? "arcs and ribbons (ribbons at half)" : "arcs"}`]]},
        {title: "Links (data-flow direction unless set otherwise)", columns: ["From", "To", "Relation", "From part", "To part", "Route"],
         rows: D.deps.map(d => { const [f, t] = linkDirection(d, o.meaning); return [f, t, d.relation, partOf(f), partOf(t), partOf(f) === partOf(t) ? "inside one part" : "between parts"]; })},
        {title: "Arcs (clockwise from the top)", columns: ["File / module", "Label", "Part", "Links out", "Links in"],
         rows: lay.arcs.map(a => [files[a.i], a.name, parts[a.i], a.out, a.in])},
        {title: `Notes (${o.notes ? "shown" : "switched off"})`, columns: ["Note"], rows: (svg.notes || []).map(n => [n.text])},
    ];
}

const s5BandOptions = () => [
    {key: "mode", label: "Ribbons", type: "select", default: "direction", choices: {direction: "one per link (colour = sender)", combined: "one per pair of files (colour = larger sender)"}},
    {key: "meaning", label: "Links point", type: "select", default: "data", choices: {data: "in the direction data flows (as X3)", use: "from the script to what it uses"}},
    {key: "ribbonColour", label: "Ribbon colour", type: "select", default: "plain", choices: {plain: "sender's part", gradient: "gradient: sender's part → receiver's part"}},
    {key: "focus", label: "Highlight", type: "select", default: "", choices: D => ({"": "none", ...Object.fromEntries([...new Set(D.deps.flatMap(d => [d.source, d.target]))].sort().map(n => [n, shortName(n)]))})},
    {key: "bundling", label: "Bundling strength", type: "range", min: 0, max: 1, step: 0.05, default: 0.85},
    {key: "tree", label: "Show the tree (centre, part hubs)", type: "toggle", default: false},
    {key: "hubRadius", label: "Part hubs at [share of radius]", type: "range", min: 0.2, max: 0.9, step: 0.05, default: 0.55},
    {key: "groupPadding", label: "Gap between parts [°]", type: "range", min: 0, max: 20, step: 1, default: 8},
    ...directionLook(),
    ...chordLook({tickStep: 2, ticks: false, radius: 235, thickness: 16, padding: 1}),
    ...SERIES_PARTS.map(([name], i) => ({key: `part_${i}`, label: name, type: "color", default: SERIES_COLOURS[i]}))];

// 9. S6 X4 in "flare" style (reference/300746d279d77155d84988b976fa336f.jpg): a radial tidy tree with thin curved links, small dots,
//    every leaf named radially and every inner node named on its inner side; switched on in X4's options (the bubble look stays the default)
function innerText(r, deg, str, attrs = {}) {
    // a label on the centre side of a point, along the radius, never upside down
    const [x, y] = P(r, deg), flip = ((deg % 360) + 360) % 360 > 90 && ((deg % 360) + 360) % 360 < 270;
    return T(x, y, str, {transform: `rotate(${flip ? deg + 180 : deg} ${x} ${y})`, "text-anchor": flip ? "start" : "end", "dominant-baseline": "middle", ...attrs});
}

function drawX4flare(D, o) {
    const svg = frame("Radial code tree (flare style)");
    const root = codeTree(D), leaves = [];
    const walk = (n, depth, branch) => { n.depth = depth; n.branch = branch; if (n.children && n.children.length) n.children.forEach(c => walk(c, depth + 1, branch ?? c)); else leaves.push(n); };
    walk(root, 0, null);
    // leaves get equal angles (every leaf is named), a gap between the top-level branches; parents sit at the mean of their children
    const GAP = num(o.branchGap), step = (360 - GAP * root.children.length) / leaves.length;
    let a = -90, last = null;
    for (const l of leaves) { if (l.branch !== last) { a += GAP; last = l.branch; } l.angle = a + step / 2; a += step; }
    const place = n => (n.children && n.children.length ? (n.children.forEach(place), n.angle = n.children.reduce((s, c) => s + c.angle, 0) / n.children.length) : n.angle);
    place(root);
    // radius by depth (tidy tree), or every leaf on the outer ring (cluster)
    const maxDepth = Math.max(...leaves.map(l => l.depth)), R = num(o.flareRadius), isLeaf = n => !(n.children && n.children.length);
    const rOf = n => (o.leavesOut && isLeaf(n) ? R : (n.depth / maxDepth) * R);
    const colour = n => (o.flareColour === "grey" || !n.depth ? null : o[`part_${(n.part || "gh").replace(" ", "_")}`]) || null;   // the root stays neutral
    const dot = n => (o.dotSize === "lines" ? 1.5 + Math.sqrt(n.lines || 1) * 0.3 : isLeaf(n) ? 2.6 : 3.4);
    const nodes = [], collect = n => { nodes.push(n); (n.children || []).forEach(collect); };
    collect(root);
    // links: from the parent out along its own angle, then round to the child's angle (as d3 linkRadial)
    for (const n of nodes) for (const c of n.children || []) {
        const r0 = rOf(n), r1 = rOf(c), m = (r0 + r1) / 2;
        svg.append(S("path", {d: `M${P(r0, n.angle)} C${P(m, n.angle)} ${P(m, c.angle)} ${P(r1, c.angle)}`, fill: "none",
            stroke: colour(c) || o.linkColour, "stroke-width": num(o.linkWidth), "stroke-opacity": num(o.linkOpacity)}));
    }
    for (const n of nodes) {
        const [x, y] = P(rOf(n), n.angle), leaf = isLeaf(n);
        svg.append(S("circle", {cx: x, cy: y, r: dot(n), fill: colour(n) || (leaf ? INK3 : INK2)}, S("title", {}, `${n.name}: ${n.lines} lines`)));
        if (!o.labels) continue;
        if (leaf) svg.append(radialText(rOf(n) + dot(n) + 4, n.angle, n.name, {"font-size": num(o.labelSize), fill: INK}));
        // the parts (depth 1) are named in the legend when they have colours (their names would crowd the centre)
        else if (n.depth > 1 || (n.depth === 1 && o.flareColour === "grey")) svg.append(innerText(rOf(n) - dot(n) - 4, n.angle, n.depth === 2 && n.part === "gh" ? n.name.slice(0, 2) : n.name,
            {"font-size": num(o.labelSize) + 1, fill: INK, stroke: SURFACE, "stroke-width": 3, "paint-order": "stroke"}));
    }
    if (o.labels && o.flareColour !== "grey") legend(svg, root.children.map(c => [colour(c), c.name]), 40, H - 28);
    return svg;
}

// 10. S7 "One network per stamp job version" (companion to C2a, small multiples after reference/b109008594214f79b768b529fd79873b.jpg):
//     each tile is the sand box seen from the top (robot side at the bottom, as C1), the same scale in every tile, so stamps that stay put stay put;
//     nodes = stamps (head shape), links = neighbouring stamps (the shared-vertex mesh) and/or the robot's order; under each tile the head mix before → after
function s7Jobs(D, o) {
    return o.versions === "all" ? stampJobs(D) : c2Jobs(D);
}

function s7Stamps(job) {
    return job.operations.filter(op => op.params && op.params.stamp_shape).map((op, i) => ({i, x: op.frame[0][0], y: op.frame[0][1], head: op.params.stamp_shape,
        depth: op.params.depth || 0, tilt: op.params.tilt || 0}));
}

function s7Links(stamps, factor) {
    // neighbours: closer than factor × the typical spacing (median distance to the nearest stamp) of this version
    const near = stamps.map(p => Math.min(...stamps.filter(q => q !== p).map(q => Math.hypot(p.x - q.x, p.y - q.y))));
    const spacing = [...near].sort((a, b) => a - b)[Math.floor(near.length / 2)] || 0, limit = spacing * factor, links = [];
    for (let a = 0; a < stamps.length; a++) for (let b = a + 1; b < stamps.length; b++)
        if (Math.hypot(stamps[a].x - stamps[b].x, stamps[a].y - stamps[b].y) <= limit) links.push([stamps[a], stamps[b]]);
    return {links, spacing, limit};
}

function s7Changes(stamps, before) {
    // against the previous version: a stamp with no stamp within 2 mm before is new; at the same place, a different head or depth / tilt is a change
    if (!before) return stamps.map(() => "first version");
    return stamps.map(p => {
        let best = null, dist = Infinity;
        for (const q of before) { const d = Math.hypot(p.x - q.x, p.y - q.y); if (d < dist) { dist = d; best = q; } }
        if (dist > 2) return "new place";
        if (best.head !== p.head) return "other head";
        if (Math.abs(best.depth - p.depth) > 0.5 || Math.abs(best.tilt - p.tilt) > 0.5) return "other depth / tilt";
        return "same";
    });
}

function rampColour(lo, hi, t) {
    const [a, b] = [lo, hi].map(c => [1, 3, 5].map(i => parseInt(c.slice(i, i + 2), 16))), u = Math.max(0, Math.min(1, t));
    return "#" + a.map((v, i) => Math.round(v + (b[i] - v) * u).toString(16).padStart(2, "0")).join("");
}

function s7Data(D, o) {
    const jobs = s7Jobs(D, o);
    return jobs.map((job, k) => {
        const stamps = s7Stamps(job), before = k ? s7Stamps(jobs[k - 1]) : null, net = s7Links(stamps, num(o.near));
        return {job, stamps, before, ...net, changes: s7Changes(stamps, before), mix: countBy(stamps, p => p.head), mixBefore: before ? countBy(before, p => p.head) : null};
    });
}

function s7Network(svg, t, ox, oy, s, o, grow = 1) {
    // one tile: the box, then links, then stamps (grow scales marks and lines, for a tile drawn larger than in the figure)
    const to = (bx, by) => [ox + (BOX.y - by) * s, oy + (BOX.x - bx) * s], size = num(o.nodeSize) * grow, width = num(o.linkWidth) * grow;
    const nodeFill = p => (o.nodeColour === "depth" ? rampColour(o.lowColour, o.highColour, p.depth / 35)
        : o.nodeColour === "tilt" ? rampColour(o.lowColour, o.highColour, (p.tilt + 35) / 70) : o[`head_${p.head}`]);
    svg.append(S("rect", {x: ox, y: oy, width: BOX.y * s, height: BOX.x * s, fill: "none", stroke: o.boxColour, "stroke-width": grow}));
    if (o.links !== "order") for (const [p, q] of t.links) { const [x1, y1] = to(p.x, p.y), [x2, y2] = to(q.x, q.y); svg.append(S("line", {x1, y1, x2, y2, stroke: o.linkColour, "stroke-width": width})); }
    if (o.links !== "near") svg.append(S("polyline", {points: t.stamps.map(p => to(p.x, p.y).join(",")).join(" "), fill: "none", stroke: o.orderColour, "stroke-width": width * 1.4, "stroke-linejoin": "round"}));
    t.stamps.forEach((p, i) => {
        const [cx, cy] = to(p.x, p.y), changed = o.changes && !["same", "first version"].includes(t.changes[i]);
        if (changed) svg.append(S("circle", {cx, cy, r: size + 3.5 * grow, fill: "none", stroke: o.changeColour, "stroke-width": 1.6 * grow}));
        svg.append(headMark(p.head, cx, cy, size, nodeFill(p)));
        svg.lastChild.append(S("title", {}, `#${i + 1} ${p.head}, depth ${fmt(p.depth, 1)} mm, tilt ${fmt(p.tilt, 1)}°${o.changes ? `, ${t.changes[i]}` : ""}`));
    });
}

const S7_INSET = {w: 92, h: 40, gap: 28};   // one box of the head-mix inset, and the space for the arrow between the two

function s7Inset(svg, t, ix, iy, o, maxMix, labels) {
    // the head mix before → after: two small boxes with a head mark per head, area = stamps (the same scale in every tile)
    const {w: iw, h: ih, gap} = S7_INSET;
    [[t.mixBefore, ix], [t.mix, ix + iw + gap]].forEach(([mix, x]) => {
        svg.append(S("rect", {x, y: iy, width: iw, height: ih, fill: "none", stroke: INK3, "stroke-width": 1, ...(mix ? {} : {"stroke-dasharray": "3 3"})}));
        if (mix) HEADS.forEach((h, n) => {
            if (!mix[h]) return;
            const r = 2.5 + 11 * Math.sqrt(mix[h] / maxMix), hx = x + iw * (n + 0.5) / 3, hy = iy + (labels ? ih * 0.4 : ih / 2);
            svg.append(headMark(h, hx, hy, r, o[`head_${h}`]));
            svg.lastChild.append(S("title", {}, `${h}: ${mix[h]}`));
            if (labels) svg.append(T(hx, iy + ih - 4, mix[h], {"text-anchor": "middle", "font-size": SIZE - 5, fill: INK2}));
        });
    });
    svg.append(S("path", {d: `M${ix + iw + 6},${iy + ih / 2} h14 m-5,-4 l5,4 l-5,4`, fill: "none", stroke: INK3, "stroke-width": 1.4}));
}

function s7Scale(tiles, o) {
    // the figure's tile scale (units per mm), also used to keep marks in proportion in the single images
    const cols = Math.min(num(o.columns), tiles.length), rows = Math.ceil(tiles.length / cols);
    const cw = (W - 80) / cols, ch = (H - 30 - (o.labels ? 64 : 30)) / rows, capH = o.labels ? 24 : 0, insetH = o.inset ? 58 : 0;
    return {cols, rows, cw, ch, capH, insetH, s: Math.min((cw - 24) / BOX.y, (ch - capH - insetH - 14) / BOX.x)};
}

function partsS7(D, o) {
    // each tile alone and each head-mix inset alone, no labels; a tile at 1 unit per mm, marks and lines grown to keep the figure's proportions
    const tiles = s7Data(D, o), {s} = s7Scale(tiles, o), M = 12, maxMix = Math.max(...tiles.flatMap(t => Object.values(t.mix)));
    return tiles.flatMap((t, k) => {
        const j = t.job, base = `S7_${k + 1}_${j.day}_${j.time.replace(":", "")}_${j.commit}`, label = `${k + 1}  ${dayLabel(j.day)} ${j.time} ${j.commit}`;
        const net = frame(`Stamp network ${j.file}`, BOX.y + 2 * M, BOX.x + 2 * M);
        s7Network(net, t, M, M, 1, o, 1 / s);
        const out = [{name: base, label: `${label}: network`, svg: net}];
        if (o.inset) {
            const inset = frame(`Head mix before and after ${j.file}`, 2 * S7_INSET.w + S7_INSET.gap + 2 * M, S7_INSET.h + 2 * M);
            s7Inset(inset, t, M, M, o, maxMix, false);
            out.push({name: `${base}_headmix`, label: `${label}: head mix before → after`, svg: inset});
        }
        return out;
    });
}

function drawS7(D, o) {
    const svg = frame("One network per stamp job version");
    const tiles = s7Data(D, o), {cols, cw, ch, capH, insetH, s} = s7Scale(tiles, o), L = 40, top = 30;
    const maxMix = Math.max(...tiles.flatMap(t => Object.values(t.mix)));
    tiles.forEach((t, k) => {
        const col = k % cols, row = Math.floor(k / cols), bw = BOX.y * s, bh = BOX.x * s;
        // a short last row sits in the middle; each tile sits in the middle of its cell's height
        const inRow = Math.min(cols, tiles.length - row * cols), shift = (cols - inRow) * cw / 2, spare = (ch - capH - bh - insetH) / 2;
        const ox = L + shift + col * cw + (cw - bw) / 2, oy = top + row * ch + spare + capH, j = t.job;
        s7Network(svg, t, ox, oy, s, o);
        if (o.labels) svg.append(T(ox, oy - 8, `${dayLabel(j.day)} ${j.time}  ${j.commit}`, {fill: INK, "font-size": SIZE - 1}),
                                 T(ox + bw, oy - 8, `${t.stamps.length} stamps`, {fill: INK2, "font-size": SIZE - 2, "text-anchor": "end"}));
        if (o.inset) s7Inset(svg, t, ox + bw / 2 - S7_INSET.w - S7_INSET.gap / 2, oy + bh + 12, o, maxMix, o.labels);
    });
    if (o.labels) {
        const items = o.nodeColour === "head" ? HEADS.map(h => [o[`head_${h}`], h]) : [[o.lowColour, `${o.nodeColour} low`], [o.highColour, `${o.nodeColour} high`]];
        if (o.links !== "order") items.push([o.linkColour, "neighbours"]);
        if (o.links !== "near") items.push([o.orderColour, "robot order"]);
        if (o.changes) items.push([o.changeColour, "new or changed since the version before (ring)"]);
        legend(svg, items, 40, H - 24);
    }
    return svg;
}

function infoS7(D, o) {
    const tiles = s7Data(D, o), mixText = m => (m ? HEADS.filter(h => m[h]).map(h => `${m[h]} ${h}`).join(", ") : "none (first version)");
    const count = (t, c) => t.changes.filter(x => x === c).length;
    return [
        {title: "How to read", columns: ["Part", "Meaning"], rows: [
            ["tiles", `one per stamp job version (${o.versions === "all" ? "all versions with stamps" : "as C2"}), left to right, top to bottom in time order`],
            ["box", `the sand box from the top (${BOX.y} × ${BOX.x} mm inside, robot side at the bottom), the same scale in every tile, so a stamp that stays put stays put`],
            ["nodes", `stamps: head shape, colour = ${o.nodeColour === "head" ? "head (as C2)" : `${o.nodeColour} from the low colour to the high colour (${o.nodeColour === "depth" ? "0 to 35 mm" : "−35 to 35°"})`}`],
            ["links", {near: `neighbours: stamps closer than ${o.near} × the version's typical spacing`, order: "the robot's order, stamp to stamp", both: `neighbours (closer than ${o.near} × typical spacing) and the robot's order`}[o.links]],
            ["rings", o.changes ? "stamps at a new place, or with another head, depth or tilt than the stamp at the same place in the version before" : "off"],
            ["inset", o.inset ? "head mix of the version before → this version; mark area = stamps (same scale in every tile)" : "off"]]},
        {title: "Versions (tile order)", columns: ["Tile", "Date", "Time", "Commit", "Job file", "Stamps", "Head mix", "Head mix before", "Typical spacing [mm]", "Neighbour links", "New place", "Other head", "Other depth / tilt"],
         rows: tiles.map((t, k) => [k + 1, dayLabel(t.job.day), t.job.time, t.job.commit, `${t.job.source}.json`, t.stamps.length, mixText(t.mix), mixText(t.mixBefore),
                                    fmt(t.spacing, 1), t.links.length, count(t, "new place"), count(t, "other head"), count(t, "other depth / tilt")])},
    ];
}

const s7Options = () => [
    {key: "labels", label: "Labels and legend", type: "toggle", default: true},
    {key: "versions", label: "Versions", type: "select", default: "c2", choices: {c2: "as C2 (one per job version used)", all: "all versions with stamps (also stamps_1 and stamps_2)"}},
    {key: "columns", label: "Tiles per row", type: "range", min: 2, max: 7, step: 1, default: 4},
    {key: "links", label: "Links", type: "select", default: "near", choices: {near: "neighbouring stamps (the mesh)", order: "the robot's order", both: "both"}},
    {key: "near", label: "Neighbours closer than [× typical spacing]", type: "range", min: 1, max: 2.5, step: 0.05, default: 1.35},
    {key: "nodeColour", label: "Stamp colour", type: "select", default: "head", choices: {head: "head (as C2)", depth: "depth (low → high colour)", tilt: "tilt (low → high colour)"}},
    {key: "nodeSize", label: "Stamp size", type: "range", min: 1.5, max: 8, step: 0.5, default: 3.5},
    {key: "changes", label: "Ring stamps that are new or changed since the version before", type: "toggle", default: false},
    {key: "inset", label: "Head mix before → after under each tile", type: "toggle", default: true},
    {key: "linkWidth", label: "Link width", type: "range", min: 0.3, max: 3, step: 0.1, default: 1},
    {key: "linkColour", label: "Neighbour links", type: "color", default: "#2d4f8a"},
    {key: "orderColour", label: "Robot order", type: "color", default: "#ff5a83"},
    {key: "changeColour", label: "Change rings", type: "color", default: "#f0884a"},
    {key: "boxColour", label: "Box outline", type: "color", default: "#d0d0d0"},
    ...headOptions(),
    {key: "lowColour", label: "Low colour (depth / tilt)", type: "color", default: "#d4d4d4"},
    {key: "highColour", label: "High colour (depth / tilt)", type: "color", default: "#1d3557"}];

// 8. Register the companion figures with their options
Object.assign(DRAW, {
    S7: {draw: drawS7, parts: partsS7, info: infoS7, options: s7Options()},
    S5: {draw: drawS5, info: infoS5, options: s5BandOptions()},
    S5x: {draw: drawS5lines, info: infoS5lines, options: s5Options()},
    S4a: {draw: (D, o) => drawS4(D, o, "depth"), info: (D, o) => infoS4(D, o, "depth"), options: s4Options("depth")},
    S4b: {draw: (D, o) => drawS4(D, o, "tilt"), info: (D, o) => infoS4(D, o, "tilt"), options: s4Options("tilt")},
    S4c: {draw: (D, o) => drawS4(D, o, "seconds"), info: (D, o) => infoS4(D, o, "seconds"), options: s4Options("seconds")},
    S2: {draw: drawS2, info: infoS2, options: [
        {key: "level", label: "Arcs", type: "select", default: "areas", choices: {areas: "areas (Python, GH, data, docs, …)", folders: `top-level folders (${S2_MAX_FOLDERS} most changed)`}},
        {key: "period", label: "Period", type: "select", default: "all", choices: {all: "all days", before: "before 8 Dec (GoFa, carving)", after: "from 8 Dec (PoWa, stamping)"}},
        {key: "copied", label: "Include copied-in folders (JW, compas_rrc, RobotStudio, …)", type: "toggle", default: true},
        {key: "ribbonColour", label: "Ribbon colour", type: "select", default: "plain", choices: {plain: "the larger of the two arcs", gradient: "gradient: one arc's colour → the other's"}},
        ...chordLook({tickStep: 20}),
        ...S2_AREAS.map((a, i) => ({key: `area_${i}`, label: a, type: "color", default: X1_PALETTE.concat("#b5b5b5")[i]})),
    ]},
    S1: {draw: drawS1, info: infoS1, options: [
        {key: "mode", label: "Ribbons", type: "select", default: "direction", choices: {direction: "one per direction (colour = sender)", combined: "one per pair (colour = larger sender, FT)"}},
        {key: "ribbonColour", label: "Ribbon colour", type: "select", default: "plain", choices: {plain: "sender", gradient: "gradient: sender colour → receiver colour"}},
        ...directionLook(),
        ...chordLook({tickStep: 2}),
        ...SERIES_PARTS.map(([name], i) => ({key: `part_${i}`, label: name, type: "color", default: SERIES_COLOURS[i]})),
    ]},
    S3: {draw: drawS3, info: infoS3, options: [
        {key: "measure", label: "Ribbon width", type: "select", default: "files", choices: {files: "number of files", size: "file size (MB)"}},
        {key: "colourBy", label: "Ribbon colour", type: "select", default: "state", choices: {state: "cleaning state (as X1)", folder: "folder", gradient: "gradient: folder colour → state colour"}},
        {key: "reverseGradient", label: "Reverse the gradient (state colour → folder colour)", type: "toggle", default: false},
        {key: "folderColours", label: "Folder colours", type: "select", default: "palette", choices: {palette: "one per folder (as X1)", single: "all one colour (below)"}},
        {key: "folderColour", label: "Folder colour (all folders)", type: "color", default: "#9a9a9a"},
        ...STATE_ORDER.map((s, k) => ({key: `fadeState_${k}`, label: `Fade out ribbons into: ${s}`, type: "toggle", default: false})),
        {key: "fadeFolder", label: "Fade out ribbons of folder", type: "select", default: "none", choices: D => ({none: "none", ...Object.fromEntries(folderStateMatrix(D, {measure: "files"}).folders.map(f => [f, f]))})},
        {key: "fadedStrength", label: "Faded ribbons (share of ribbon strength)", type: "range", min: 0, max: 0.6, step: 0.05, default: 0.15},
        ...directionLook(),
        ...chordLook({tickStep: 50}),
        ...STATE_ORDER.map((s, k) => ({key: `state_${k}`, label: s, type: "color", default: ["#ff5a83", "#a9d153", "#6f9bd1", "#fad23c", "#f0884a", "#9b7fd1"][k]})),
    ]},
});

// S6: X4 gets the flare style as a switch (its bubble look stays the default and keeps its colours)
const X4_BUBBLE = DRAW.X4.draw;
DRAW.X4 = {...DRAW.X4, draw: (D, o) => (o.flare ? drawX4flare(D, o) : X4_BUBBLE(D, o)), options: [
    {key: "flare", label: "Flare style (radial tree, as the reference)", type: "toggle", default: false},
    {key: "labels", label: "Labels", type: "toggle", default: true, group: "flare"},
    {key: "leavesOut", label: "Every leaf on the outer ring", type: "toggle", default: false, group: "flare"},
    {key: "flareColour", label: "Colour", type: "select", default: "parts", choices: {parts: "by part (colours below)", grey: "grey (as the reference)"}, group: "flare"},
    {key: "dotSize", label: "Dots", type: "select", default: "uniform", choices: {uniform: "all the same size", lines: "area = lines (as the bubble look)"}, group: "flare"},
    {key: "linkColour", label: "Link colour (grey style)", type: "color", default: "#9a9a9a", group: "flare"},
    {key: "linkWidth", label: "Link width", type: "range", min: 0.5, max: 3, step: 0.1, default: 1.2, group: "flare"},
    {key: "linkOpacity", label: "Link strength", type: "range", min: 0.2, max: 1, step: 0.05, default: 0.8, group: "flare"},
    {key: "labelSize", label: "Label size", type: "range", min: 7, max: 16, step: 0.5, default: 10, group: "flare"},
    {key: "flareRadius", label: "Tree radius", type: "range", min: 200, max: 400, step: 10, default: 300, group: "flare"},
    {key: "branchGap", label: "Gap between branches [°]", type: "range", min: 0, max: 20, step: 1, default: 6, group: "flare"},
    ...DRAW.X4.options]};
