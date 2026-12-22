// P1 as exploded layers (after the reference 1d96709c…, 18 Dec): one stamp job carried through five isometric planes of the box,
// design -> job -> route -> robot -> sand, threads through the planes for some stamps, a dashed loop from the logs back to the design.
// Three switchable parts bring back the other members of the workflow: inputs as features of the planes, "you" marks where a person acts,
// and a record column of what each layer writes down. The box-and-arrow flowchart is figure P2.
// Loaded after figures_flow.js; uses stampJobs, stampOutline, headPoints, TURNS, SIDE, HEADS, BOX.

// 1. Fixed values (not design values)
DRAW.P2 = DRAW.P1;    // the first P1 (boxes and arrows), kept as figure P2
const ISO = {cos: Math.cos(Math.PI / 6), sin: Math.sin(Math.PI / 6)};   // SE view of the axonometric drawings: X+ to the bottom right, Y+ to the top right
const NAME = id => FLOW_NAMES[id][0];   // the same headers as P2
const LAYERS = [["Design", NAME("gh")], ["Job", `${NAME("job")}, checked`], ["Route", NAME("sender")],
                ["Robot", `${NAME("robot")}, every move logged`], ["Sand", "imprint, then the concrete cast"]];
const LAYER_FILES = [["gh", "snap", "logdata"], ["job", "fake"], ["sender", "helpers"], ["runs", "metrics", "logdata"], ["book", "wb", "fabrics"]];   // for the copy table
const RECORDS = [`${NAME("snap")} → ${NAME("logdata")}`, `${NAME("fake")}: the same job, fake robot`, `${NAME("helpers")}: checks, moves, light ring`,
                 `${NAME("runs")} → ${NAME("metrics")} → ${NAME("logdata")}`, `${NAME("book")} → ${NAME("wb")} → ${NAME("fabrics")}`];
// palettes: layer colours (top to bottom), head colours (hexagon, rhombus, triangle), threads, loop
const LAYER_PALETTES = {
    material: {label: "material (deck photos)", layers: ["#191919", "#8a7d63", "#a8701f", "#1c8c7a", "#6b5232"], heads: ["#191919", "#a8701f", "#1c8c7a"], thread: "#8f8c86", loop: "#6b5232"},
    charts: {label: "deck charts (ochre, magenta, cyan)", layers: ["#b45f06", "#b07d00", "#e6006f", "#0e8f80", "#7b3fe4"], heads: ["#b45f06", "#e6006f", "#0e8f80"], thread: "#a3a3a3", loop: "#7b3fe4"},
    ochre: {label: "black + ochre", layers: ["#191919", "#666666", "#191919", "#b45f06", "#666666"], heads: ["#191919", "#b45f06", "#8c8c8c"], thread: "#a3a3a3", loop: "#b45f06"},
    vivid: {label: "page colours (vivid)", layers: ["#257de0", "#00b894", "#f47230", "#ec4647", "#6a4ce2"], heads: ["#257de0", "#f47230", "#00b894"], thread: "#a3a3a3", loop: "#6a4ce2"},
    grey: {label: "greys (print)", layers: ["#191919", "#4d4d4d", "#666666", "#4d4d4d", "#191919"], heads: ["#191919", "#666666", "#a3a3a3"], thread: "#c8c8c8", loop: "#666666"},
};

// DEFINITIONS
function bgr(n) {
    // a light ring colour of settings.json (0xBBGGRR) as CSS
    return `rgb(${n & 255},${(n >> 8) & 255},${(n >> 16) & 255})`;
}

function layerJob(D, o) {
    // the chosen stamp job, its stamps in run order, and two lines of numbers per layer
    const jobs = stampJobs(D), job = o.job === "latest" ? jobs[jobs.length - 1] : jobs[num(o.job)] || jobs[jobs.length - 1];
    const ops = job.operations.filter(op => op.params && op.params.stamp_shape);
    const count = h => ops.filter(op => op.params.stamp_shape === h).length, med = v => [...v].sort((a, b) => a - b)[Math.floor(v.length / 2)];
    const changes = ops.filter((op, k) => k && op.params.stamp_shape !== ops[k - 1].params.stamp_shape).length;
    const runs = D.runs.filter(r => r.where === "real" && num(r.operations) === ops.length && r.day >= job.day);
    const sand = D.fabricRuns.filter(r => num(r.stamps) === ops.length && String(r.toolpath_m ?? "").trim());
    const depth = ops.map(op => op.params.depth || 0), tilt = ops.map(op => op.params.tilt || 0);
    const setups = [...new Set(D.fabricRuns.map(r => `${r.fabric}, ${r.fixing}`))];
    const settings = D.settings.length ? D.settings[D.settings.length - 1].settings : {};
    return {job, ops, side: job.side || SIDE, changes, setups, settings, travel: num(ops[0].travel_z), numbers: [
        [`${ops.length} stamps`, HEADS.map(h => `${count(h)} ${h}`).join(", ")],
        [`depth ${fmt(Math.min(...depth), 1)}–${fmt(Math.max(...depth), 1)} mm`, `tilt ${fmt(Math.min(...tilt), 0)}° to ${fmt(Math.max(...tilt), 0)}°`],
        [`${changes} head changes`, sand.length ? `${fmt(med(sand.map(r => num(r.toolpath_m))), 1)} m toolpath` : ""],
        runs.length ? [`${runs.length} real runs of this job`, `${fmt(med(runs.map(r => num(r.actual_min))), 1)} min each`] : ["not run on the real robot", ""],
        [`${D.fabricRuns.length} runs in the sand`, `${setups.length} fabric set-ups`]]};
}

function drawLayers(D, o) {
    const svg = frame("Exploded layers: one stamp job from design to sand");
    const pal = LAYER_PALETTES[o.palette] || LAYER_PALETTES.material, head = h => pal.heads[HEADS.indexOf(h)] || INK3;
    const {job, ops, side, setups, settings, travel, numbers} = layerJob(D, o), labels = o.labels !== false;
    const ring = settings.lights ? bgr(num(settings.lights.tool_change)) : INK2;   // the light ring's tool-change colour
    // 1. Placing: five planes of the box, one gap apart, as large as the canvas allows; moved left when the record column is on
    const gap = num(o.gap), top = labels ? 80 : 30, s = Math.min(0.62, (H - top - 30 - 4 * gap) / ((BOX.x + BOX.y) * ISO.sin));
    const w = (BOX.x + BOX.y) * ISO.cos * s, Ox = W / 2 - w / 2 + (o.record ? -60 : 40);
    const Oy = k => top + BOX.y * ISO.sin * s + k * gap;                                  // screen y of the plane's corner at x 0, y 0
    const at = (x, y, k, dz = 0) => [Ox + (x + y) * ISO.cos * s, Oy(k) + (x - y) * ISO.sin * s + dz];
    const pts = list => list.map(p => p.map(v => v.toFixed(1)).join(",")).join(" ");
    const xy = op => [op.frame[0][0], op.frame[0][1]];
    const line = (a, b, attrs) => S("line", {x1: a[0], y1: a[1], x2: b[0], y2: b[1], ...attrs});
    const threads = num(o.threads) ? ops.filter((op, k) => k % num(o.threads) === 0) : [];
    const rings = ops.filter((op, i) => !i || op.params.stamp_shape !== ops[i - 1].params.stamp_shape);
    // 2. Planes from the bottom up, so each plane covers what lies under it; thread pieces between a plane and the one under it first
    for (let k = LAYERS.length - 1; k >= 0; k--) {
        if (k === 2 && o.inputs) {
            // between route and robot: every command passes ROS and RRC (Docker), drawn as a dashed footprint the threads go through
            svg.append(S("polygon", {points: pts([at(0, 0, 2.5), at(BOX.x, 0, 2.5), at(BOX.x, BOX.y, 2.5), at(0, BOX.y, 2.5)]), fill: "none", stroke: INK3, "stroke-width": 1, "stroke-dasharray": "3 4"}));
            const [gx, gy] = at(BOX.x, BOX.y, 2.5);
            if (labels) svg.append(TH(gx + 10, gy + 4, `${NAME("docker")} (ROS · RRC)`, {"font-size": SIZE - 4, "font-style": "italic"}));
        }
        if (k < LAYERS.length - 1) for (const op of threads) svg.append(line(at(...xy(op), k), at(...xy(op), k + 1), {stroke: pal.thread, "stroke-width": 0.8, "stroke-opacity": 0.8}));
        const c = pal.layers[k], g = S("g", {}, S("title", {}, `${LAYERS[k][0]}: ${numbers[k].filter(Boolean).join(", ")}`));
        g.append(S("polygon", {points: pts([at(0, 0, k), at(BOX.x, 0, k), at(BOX.x, BOX.y, k), at(0, BOX.y, k)]), fill: SURFACE, "fill-opacity": num(o.planeFill), stroke: c, "stroke-width": 1.4}));
        if (o.planeGrid) for (let v = 50; v < Math.max(BOX.x, BOX.y); v += 50) {
            if (v < BOX.x) g.append(line(at(v, 0, k), at(v, BOX.y, k), {stroke: RULE, "stroke-width": 0.6}));
            if (v < BOX.y) g.append(line(at(0, v, k), at(BOX.x, v, k), {stroke: RULE, "stroke-width": 0.6}));
        }
        // what each layer shows of the same stamps
        if (k === 0) for (const op of ops) { const [x, y] = at(...xy(op), k); g.append(S("circle", {cx: x, cy: y, r: 2.6, fill: head(op.params.stamp_shape)})); }
        if (k === 1) for (const op of ops) {
            // depth as dot size, tilt as a stroke along the hex diagonal (30° to +X), longer = more tilt
            const [x, y] = xy(op), t = (op.params.tilt || 0) / 45 * 22, [p, q] = [at(x, y, k), at(x + t * ISO.cos, y + t * ISO.sin, k)];
            g.append(line(p, q, {stroke: head(op.params.stamp_shape), "stroke-width": 1.3}),
                     S("circle", {cx: p[0], cy: p[1], r: 1 + (op.params.depth || 0) / 25 * 2.2, fill: head(op.params.stamp_shape)}));
        }
        if (k === 2) {
            // the route in run order, in the colour of the head; a ring where a head is mounted (in the light ring's colour when the inputs are on)
            ops.forEach((op, i) => { if (i) g.append(line(at(...xy(ops[i - 1]), k), at(...xy(op), k), {stroke: head(op.params.stamp_shape), "stroke-width": 1.2})); });
            for (const op of rings) { const [x, y] = at(...xy(op), k); g.append(S("circle", {cx: x, cy: y, r: 5, fill: "none", stroke: o.inputs ? ring : c, "stroke-width": 2})); }
            if (o.inputs) {
                // travel height above the walls (from the job), as a dimension at the plane's bottom corner, true to the plane's scale
                const [bx, by] = at(0, 0, k), up = travel * s;
                g.append(line([bx, by], [bx, by - up], {stroke: INK2, "stroke-width": 1}), line([bx - 4, by - up], [bx + 4, by - up], {stroke: INK2}), line([bx - 4, by], [bx + 4, by], {stroke: INK2}));
                if (labels) g.append(TH(bx - 6, by - up / 2 + 4, `travel ${fmt(travel, 0)} mm`, {"font-size": SIZE - 4, "text-anchor": "end"}));
            }
        }
        if (k === 3) for (const op of ops) {
            // each press as a pin going down by its depth (z drawn 1.3 times the plane scale)
            const [x, y] = at(...xy(op), k), d = (op.params.depth || 0) * s * 1.3;
            g.append(line([x, y - 4], [x, y + d], {stroke: head(op.params.stamp_shape), "stroke-width": 1.2}), S("circle", {cx: x, cy: y + d, r: 1.4, fill: head(op.params.stamp_shape)}));
        }
        if (k === 4) for (const op of ops) {
            const outline = stampOutline(op, side, TURNS).map(([x, y]) => at(x, y, k));
            g.append(S("polygon", {points: pts(outline), fill: head(op.params.stamp_shape), "fill-opacity": 0.3, stroke: head(op.params.stamp_shape), "stroke-width": 0.7}));
        }
        svg.append(g);
    }
    // 3. Inputs as features: the box size from settings.json as dimensions along the top plane
    if (o.inputs) {
        const dim = (a, b, off, text, angle) => {
            const [p, q] = [at(...a, 0), at(...b, 0)], [lx, ly] = at((a[0] + b[0]) / 2 + off[0], (a[1] + b[1]) / 2 + off[1], 0);
            svg.append(line(p, q, {stroke: INK2, "stroke-width": 1}), S("circle", {cx: p[0], cy: p[1], r: 2, fill: INK2}), S("circle", {cx: q[0], cy: q[1], r: 2, fill: INK2}));
            if (labels) svg.append(T(0, 0, text, {"font-size": SIZE - 4, fill: INK2, "text-anchor": "middle", transform: `translate(${lx},${ly}) rotate(${angle})`}));
        };
        dim([-28, 0], [-28, BOX.y], [-16, 0], `${fmt(BOX.y, 0)} mm (${NAME("settings")})`, -30);
        dim([0, BOX.y + 28], [BOX.x, BOX.y + 28], [0, 16], `${fmt(BOX.x, 0)} mm`, 30);
    }
    // 4. The loop: dashed, from the sand (logs) back up to the design, left of the planes
    if (o.loop) {
        const [x0, y0] = [Ox - 14, Oy(LAYERS.length - 1)], [x1, y1] = [Ox - 14, Oy(0)], bend = Ox - 120;
        svg.append(S("path", {d: `M${x0},${y0} C${bend},${y0} ${bend},${y1} ${x1},${y1}`, fill: "none", stroke: pal.loop, "stroke-width": 1.6, "stroke-dasharray": "6 5"}),
                   S("polygon", {points: `${x1 + 2},${y1} ${x1 - 8},${y1 - 5} ${x1 - 8},${y1 + 5}`, fill: pal.loop}));
        if (labels) svg.append(TN(0, 0, `${NAME("runs")} → ${NAME("logdata")} → next design`, {fill: pal.loop, "font-size": SIZE - 3, "text-anchor": "middle",
                                  transform: `translate(${bend + 14},${(y0 + y1) / 2}) rotate(-90)`}));
    }
    // 5. Record column: a small plane per layer with what it writes down, joined by a dashed line; the numbers beside it
    const mx = Ox + w + 62, ms = 0.17, mw = (BOX.x + BOX.y) * ISO.cos * ms, tx = o.record ? mx + mw + 16 : W - 410;
    const corner = k => at(BOX.x, BOX.y, k);                                                        // the plane's right corner
    const mini = k => (x, y) => [mx + (x + y) * ISO.cos * ms, corner(k)[1] + (x - y) * ISO.sin * ms];
    if (o.record) {
        const snap = D.gh[D.gh.length - 1], comps = snap ? [...snap.components].sort((a, b) => num(b.lines) - num(a.lines)) : [];
        const real = D.runs.filter(r => r.where === "real").sort((a, b) => a.run.localeCompare(b.run)), most = Math.max(...real.map(r => num(r.actual_min)), 1);
        for (let k = 0; k < LAYERS.length; k++) {
            const m = mini(k), c = pal.layers[k], plane = [m(0, 0), m(BOX.x, 0), m(BOX.x, BOX.y), m(0, BOX.y)];
            svg.append(line([corner(k)[0] + 8, corner(k)[1]], k === 2 ? [tx - 8, corner(k)[1]] : m(0, 0), {stroke: c, "stroke-width": 1, "stroke-dasharray": "3 3"}));
            if (k === 2) continue;   // the route writes nothing of its own: its helpers are named instead
            svg.append(S("polygon", {points: pts(plane), fill: SURFACE, stroke: c, "stroke-width": 1, "stroke-dasharray": k === 1 ? "4 3" : null}));
            if (k === 0) comps.forEach((cp, i) => {
                // GH snapshot: lines per script component, longest first
                const y0 = (i + 0.15) * BOX.y / comps.length, y1 = (i + 0.85) * BOX.y / comps.length, L = num(cp.lines) / num(comps[0].lines) * BOX.x;
                svg.append(S("polygon", {points: pts([m(0, y0), m(L, y0), m(L, y1), m(0, y1)]), fill: c}, S("title", {}, `${cp.name}: ${cp.lines} lines`)));
            });
            if (k === 1) for (const op of ops) { const [x, y] = m(...xy(op)); svg.append(S("circle", {cx: x, cy: y, r: 1, fill: head(op.params.stamp_shape)})); }
            if (k === 3 && real.length > 1) svg.append(S("polyline", {points: pts(real.map((r, i) => m(num(r.actual_min) / most * BOX.x, i / (real.length - 1) * BOX.y))), fill: "none", stroke: c, "stroke-width": 1.2},
                                                    S("title", {}, `${real.length} real runs, minutes per run`)));
            if (k === 4) setups.forEach((f, i) => {
                // one swatch per fabric set-up, in the order they were first used
                const y0 = (i + 0.1) * BOX.y / setups.length, y1 = (i + 0.9) * BOX.y / setups.length;
                svg.append(S("polygon", {points: pts([m(60, y0), m(340, y0), m(340, y1), m(60, y1)]), fill: c, "fill-opacity": 0.25 + 0.75 * i / Math.max(1, setups.length - 1)}, S("title", {}, f)));
            });
        }
        if (labels) svg.append(TN(mx, H - 14, `all records + ${NAME("extract")} → ${NAME("page")} · ${NAME("axon")}`, {fill: pal.loop, "font-size": SIZE - 3}));
    }
    let kx = 40, keyRow = 0;   // key position, shared by the key and the "you" mark
    const rowY = [H - 62, H - 40, H - 18];
    const key = (r, draw, text) => { if (r !== keyRow) { keyRow = r; kx = 40; } draw(kx, rowY[r]); svg.append(T(kx + 18, rowY[r] + 4, text, {"font-size": SIZE - 4})); kx += 32 + textWidth(text, SIZE - 4); };
    // 6. Words: a name and one line per layer on the left, the record and numbers on the right, a key under the title
    if (labels) {
        svg.append(TT(40, 36, "From design to sand: one stamp job through every layer", {fill: INK}),
                   TN(40, 56, `the same ${ops.length} stamps on every plane; ${NAME("job")} of ${dayLabel(job.day)} ${job.time} (${job.commit})`, {"font-size": SIZE - 3}));
        LAYERS.forEach(([name, text], k) => {
            const lx = Ox - (o.loop ? 150 : 30);   // right-aligned against the loop, at the height of the plane's left corner
            svg.append(TT(lx, Oy(k) - 4, `${k + 1}  ${name}`, {fill: pal.layers[k], "font-size": SIZE, "text-anchor": "end"}), TN(lx, Oy(k) + 16, text, {"font-size": SIZE - 3, "text-anchor": "end"}));
            if (!o.numbers && !o.record) return;
            const y = corner(k)[1];
            if (!o.record) svg.append(line([corner(k)[0] + 8, y], [tx - 10, y], {stroke: RULE}), S("circle", {cx: corner(k)[0] + 8, cy: y, r: 2.5, fill: pal.layers[k]}));
            if (o.record) svg.append(TN(tx, y - 16, k === 4 && o.hands ? `${NAME("book")} (${NAME("you")}) → ${NAME("wb")} → ${NAME("fabrics")}` : RECORDS[k], {"font-size": SIZE - 4, fill: pal.layers[k]}));
            if (o.numbers) svg.append(T(tx, y + (o.record ? 2 : 5), o.record ? numbers[k][0] : numbers[k].filter(Boolean).join(", "), {fill: INK, "font-size": SIZE - 2}),
                                      ...(o.record && numbers[k][1] ? [T(tx, y + 19, numbers[k][1], {"font-size": SIZE - 3})] : []));
        });
        // key, three short rows in the bottom-left corner: heads as their real outlines (tools/single); thread and pin; ring and "you"
        HEADS.forEach(h => key(0, (x, y) => svg.append(S("polygon", {points: pts(headPoints(h, 6).map(([u, v]) => [x + 6 + u, y + v])), fill: head(h)})), h));
        if (o.inputs) svg.append(TN(kx - 8, rowY[0] + 4, `(${NAME("tools")})`, {"font-size": SIZE - 5}));
        if (threads.length) key(1, (x, y) => svg.append(line([x + 6, y - 8], [x + 6, y + 8], {stroke: pal.thread, "stroke-width": 1.2})), `thread = one stamp (every ${o.threads}th)`);
        key(1, (x, y) => svg.append(line([x + 6, y - 7], [x + 6, y + 7], {stroke: INK2, "stroke-width": 1.2}), S("circle", {cx: x + 6, cy: y + 7, r: 1.6, fill: INK2})), o.inputs ? `pin = one Press (${NAME("lib")})` : "pin = one press");
        key(2, (x, y) => svg.append(S("circle", {cx: x + 6, cy: y, r: 5, fill: "none", stroke: o.inputs ? ring : pal.layers[2], "stroke-width": 2})), o.inputs ? "ring = head mounted (light ring colour)" : "ring = head mounted");
    }
    // 7. "You": where a person acts; a mark on the plane (drawn last, so nothing covers it), the words under the layer's name
    if (o.hands) {
        const mark = ([x, y]) => svg.append(S("circle", {cx: x, cy: y, r: 7, fill: "none", stroke: INK, "stroke-width": 1.5}), S("circle", {cx: x, cy: y, r: 2, fill: INK}));
        mark(at(BOX.x * 0.15, 0, 0));      // the sand level is measured first: the GH file writes it into the job
        mark(at(BOX.x, BOX.y * 0.12, 0));   // then Export
        rings.forEach(op => mark(at(...xy(op), 2)));
        if (o.record) mark(mini(4)(BOX.x * 0.5, BOX.y * 0.5));
        if (labels) {
            const lx = Ox - (o.loop ? 150 : 30);
            for (const [k, row, text] of [[0, 0, "measure the sand level Z"], [0, 1, "Export"], [2, 0, `mount each head, type go (×${rings.length})`]]) {
                svg.append(T(lx - 14, Oy(k) + 36 + row * 20, text, {fill: INK, "font-size": SIZE - 3, "text-anchor": "end"}));
                mark([lx - 3, Oy(k) + 31 + row * 20]);
            }
            key(2, (x, y) => mark([x + 6, y]), NAME("you"));
        }
    }
    return svg;
}

function infoLayers(D, o) {
    const {job, ops, numbers, setups, travel} = layerJob(D, o);
    return [
        {title: "How to read", columns: ["Part", "Meaning"], rows: [
            ["planes", "the sand box (401 × 599 mm) five times, in the SE view of the axonometric drawings (X+ to the bottom right, Y+ to the top right)"],
            ["marks", `the same ${ops.length} stamps of ${job.source}.json on every plane, in the colour of their head`],
            ["threads", num(o.threads) ? `every ${o.threads}th stamp, straight down through the planes` : "off"],
            ["loop", "dashed: the run logs go back into data/log and into the next design"],
            ["inputs", o.inputs ? `box size from settings.json as dimensions; travel height ${fmt(travel, 0)} mm; head outlines from tools/single in the key; pin = one Press of the motion library; rings in the light ring's tool-change colour; dashed footprint = ROS and RRC (Docker) between route and robot` : "off"],
            ["Human Input", o.hands ? "ring with a dot = a person acts, in this order: measure the sand level (the GH file writes it into the job), Export, mount each head and type go, fill in the workbook" : "off"],
            ["record column", o.record ? "a small plane per layer with what it writes down (GH snapshot, fake-robot test, run logs, fabric workbook), joined by a dashed line; everything goes to the extract scripts, this page and the axonometric file" : "off"]]},
        {title: "Layers (top to bottom)", columns: ["#", "Layer", "Step", "What the plane shows", "Record", "Numbers", "Files"], rows: LAYERS.map(([name, text], k) => [k + 1, name, text,
            ["stamp centres, coloured by head", "depth (dot size) and tilt (stroke along the hex diagonal)", "the route in run order; rings = head mounted",
             "each press as a pin, length = depth", "the head outlines as pressed"][k], RECORDS[k], numbers[k].filter(Boolean).join(", "), LAYER_FILES[k].map(id => `${NAME(id)} = ${FLOW_NAMES[id][1]}`).join("; ")])},
        {title: "Fabric set-ups (record column, sand)", columns: ["#", "Fabric, fixing"], rows: setups.map((f, i) => [i + 1, f])},
    ];
}

// 8. Register: P1 is now the layers (the box-and-arrow flowchart is P2)
DRAW.P1 = {draw: drawLayers, info: infoLayers, options: [
    {key: "palette", label: "Palette", type: "select", default: "material", choices: Object.fromEntries(Object.entries(LAYER_PALETTES).map(([k, p]) => [k, p.label]))},
    {key: "job", label: "Job version", type: "select", default: "latest", choices: D => ({latest: "latest", ...Object.fromEntries(stampJobs(D).map((j, k) => [String(k), `${dayLabel(j.day)} ${j.time} ${j.commit} (${j.source})`]))})},
    {key: "inputs", label: "Inputs on the planes", type: "toggle", default: true},
    {key: "hands", label: "Human Input marks", type: "toggle", default: true},
    {key: "record", label: "Record column", type: "toggle", default: true},
    {key: "threads", label: "Threads", type: "select", default: "8", choices: {0: "off", 4: "every 4th stamp", 8: "every 8th stamp", 16: "every 16th stamp"}},
    {key: "gap", label: "Gap between planes", type: "range", min: 110, max: 170, step: 5, default: 140},
    {key: "planeFill", label: "Plane cover", type: "range", min: 0.4, max: 1, step: 0.05, default: 0.85},
    {key: "planeGrid", label: "50 mm grid on the planes", type: "toggle", default: true},
    {key: "loop", label: "Loop back to the design", type: "toggle", default: true},
    {key: "numbers", label: "Numbers", type: "toggle", default: true},
    {key: "labels", label: "Words (names, title, key)", type: "toggle", default: true}]};
