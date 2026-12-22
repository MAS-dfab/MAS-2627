// D5 toolpath per run (travel and pressing, from the workbook's toolpath columns) and P1 the flowchart of how data moves through group_1.
// Loaded after figures_refs.js; uses its blockStep() and the helpers of figures.js, figures_more.js and figures_final.js.

// 1. Fixed values (not design values)
const NOT_FILLED = "not filled in";
// stage colours from the materials in the deck's photos (18 Dec draft): concrete, black textile, sand, pine, tool-changer ring, dark wood
const FLOW_STAGES = [["input", "1 Inputs", "#8f8c86"], ["design", "2 Design", "#191919"], ["test", "3 Job + test", "#8a7d63"],
                     ["send", "4 Sender", "#a8701f"], ["robot", "5 Robot", "#1c8c7a"], ["after", "6 After the run (reads right to left)", "#6b5232"]];

// headers and files of the workflow's members, used by P1 and P2 (names agreed 18 Dec)
const FLOW_NAMES = {
    settings: ["Configuration JSON", "data/settings.json"], tools: ["Tool 3D Models", "tools/single/*leg_stamp.3dm"], lib: ["Sand Operations", "src/sand_operation_abb.py"],
    you: ["Human Input", ""], gh: ["GH Design File", "sand_design_final.gh"], snap: ["GH Snapshot", "data/log/scripts/gh_snapshot.py (in Rhino)"],
    job: ["Stamp Job JSON", "data/out_stamping_gradient.json"], fake: ["Virtual Run", "tests/run_fake.py"], sender: ["Robot Sender", "send_to_robot_abb.py"],
    robot: ["ABB PoWa CRB 1920", ""], docker: ["Robot Connection", "docker/docker-compose.yml"], helpers: ["Sender Helpers", "src/abb_*.py"],
    runs: ["Run Logs", "data/log/runs/run_*.csv"], metrics: ["Run Metrics", "data/log/scripts/log_metrics.py"], logdata: ["Operation Data", "data/log/data/"],
    book: ["Test Datasheet", "data/for_pasathorn.xlsx"], wb: ["Data Conversion", "data/log/scripts/workbook_to_csv.py"], fabrics: ["Membrane Data", "data/log/fabrics/"],
    axon: ["Overall Visualiser", "MY/axonometric.gh"], extract: ["History Extraction", "extract_history.py, extract_records.py"],
    page: ["Data Visualiser", "presentations/data_graphics/index.html"],
};

// 2. D5 Toolpath per run: travel to the left, pressing (hover -> bottom -> hover) to the right, one block = a round length
function d5Rows(D, o) {
    const fabrics = [...new Set(D.fabricRuns.map(r => r.fabric || NOT_FILLED))];
    const colour = f => (f === NOT_FILLED ? INK3 : PALETTE[fabrics.filter(x => x !== NOT_FILLED).indexOf(f) % PALETTE.length]);   // as F1
    const perStamp = o.per === "stamp", unit = perStamp ? "mm" : "m";
    const rows = D.fabricRuns.filter(r => String(r.toolpath_m ?? "").trim()).map(r => {
        const k = perStamp ? 1000 / num(r.stamps) : 1;   // metres per run, or millimetres per stamp
        return {run: r.run, day: `${r.run.slice(0, 4)}-${r.run.slice(4, 6)}-${r.run.slice(6, 8)}`, start: r.start, stamps: num(r.stamps), heads: r.heads,
                fabric: r.fabric || NOT_FILLED, fixing: r.fixing, minutes: num(r.time_min), metres: num(r.toolpath_m),
                travel: num(r.travel_m) * k, press: num(r.presses_m) * k, total: num(r.toolpath_m) * k};
    });
    const max = Math.max(...rows.flatMap(r => [r.travel, r.press]), 1);
    const step = blockStep(max, {fewer: 15, auto: 30, more: 45}[o.block] || 30);   // one block size for both sides, so they compare
    return {rows, fabrics, colour, unit, step, digits: perStamp ? 0 : 1};
}

function drawD5(D, o) {
    const svg = frame("Toolpath per run: travel and pressing");
    const {rows, fabrics, colour, unit, step, digits} = d5Rows(D, o);
    if (!rows.length) {
        svg.append(TN(40, 60, "No toolpath columns in fabric_runs.csv: run data/log/scripts/workbook_to_csv.py --write"));
        return svg;
    }
    const labels = o.labels !== false, top = labels ? 130 : 40, bottom = H - (labels ? 50 : 30);
    const days = [...new Set(rows.map(r => r.day))], gap = 0.7;                          // a gap between days, in rows
    const rh = (bottom - top) / (rows.length + gap * (days.length - 1)), bh = Math.min(22, rh * 0.68);
    const mid = W / 2 - (o.totals ? 90 : 0), half = 125, axisL = mid - half, axisR = mid + half, right = W - 40 - (o.totals ? 200 : 0);
    const most = Math.max(...rows.flatMap(r => [Math.ceil(r.travel / step), Math.ceil(r.press / step)]), 1);
    const bw = Math.min(26, (axisL - 40) / most, (right - axisR) / most);
    // the blocks of one value from an axis (dir -1 = to the left), the last block only as full as its share; or one bar
    const blocks = (x0, dir, y, value, fill, tip) => {
        if (o.style === "bars") return svg.append(S("rect", {x: dir > 0 ? x0 : x0 - value / step * bw, y, width: value / step * bw, height: bh, fill}, S("title", {}, tip)));
        const n = Math.ceil(value / step - 1e-9);
        for (let b = 0; b < n; b++) {
            const part = Math.min(1, value / step - b);
            svg.append(S("rect", {x: dir > 0 ? x0 + b * bw : x0 - (b + part) * bw, y, width: bw * part, height: bh, fill, stroke: SURFACE, "stroke-width": 1}, S("title", {}, tip)));
        }
    };
    svg.append(S("line", {x1: axisL, x2: axisL, y1: top - 8, y2: bottom, stroke: o.travel, "stroke-width": 2}),
               S("line", {x1: axisR, x2: axisR, y1: top - 8, y2: bottom, stroke: o.press, "stroke-width": 2}));
    let slot = 0;
    rows.forEach((r, i) => {
        const newDay = i === 0 || r.day !== rows[i - 1].day;
        if (i && newDay) slot += gap;
        const y = top + slot * rh + (rh - bh) / 2, cy = y + bh / 2 + 5;
        slot += 1;
        blocks(axisL, -1, y, r.travel, o.travel, `${dayLabel(r.day)} ${r.start}: travel ${fmt(r.travel, 2)} ${unit}`);
        blocks(axisR, 1, y, r.press, o.press, `${dayLabel(r.day)} ${r.start}: pressing ${fmt(r.press, 2)} ${unit}`);
        if (labels) svg.append(T(mid - 8, cy, newDay ? `${dayLabel(r.day)}  ${r.start}` : r.start, {"text-anchor": "end", fill: INK, "font-size": SIZE - 1}),
                               T(mid + 8, cy, o.fixing && r.fixing ? `${r.fabric}, ${r.fixing}` : r.fabric, {fill: colour(r.fabric), "font-size": SIZE - (o.fixing ? 4 : 2), "font-weight": "bold"}));
        if (o.values) svg.append(T(axisL - r.travel / step * bw - 6, cy, fmt(r.travel, digits), {"text-anchor": "end", "font-size": SIZE - 3}),
                                 T(axisR + r.press / step * bw + 6, cy, fmt(r.press, digits), {"font-size": SIZE - 3}));
        if (o.totals) svg.append(T(right + 24, cy, `${fmt(r.total, digits)} ${unit}`, {fill: INK, "font-size": SIZE - 2}),
                                 T(right + 110, cy, r.minutes ? `${fmt(r.metres / r.minutes, 2)} m/min` : "", {"font-size": SIZE - 3}));
    });
    if (labels) {
        svg.append(TT(mid, 40, `Toolpath per run: ${rows.length} runs in the sand, ${o.per === "stamp" ? "millimetres per stamp" : "metres per run"}`, {"text-anchor": "middle", fill: INK}),
                   TN(mid, 62, "travel = between stamps and down to the hover point; pressing = hover → bottom → hover", {"text-anchor": "middle", "font-size": SIZE - 2}),
                   TT(axisL, top - 24, `< Travel (1 block = ${fmt(step, 2)} ${unit})`, {"text-anchor": "end", fill: o.travel}),
                   TT(axisR, top - 24, `Pressing (1 block = ${fmt(step, 2)} ${unit}) >`, {fill: o.press}),
                   TN(W - 40, H - 14, "Source: data/log/fabrics/fabric_runs.csv (toolpath from the run logs in data/log/runs)", {"text-anchor": "end", "font-size": SIZE - 4}));
        if (o.totals) svg.append(T(right + 24, top - 24, "total", {fill: INK, "font-size": SIZE - 2}), T(right + 110, top - 24, "per minute", {"font-size": SIZE - 3}));
        legend(svg, fabrics.map(f => [colour(f), f]), 40, H - 14);
    }
    return svg;
}

function infoD5(D, o) {
    const {rows, unit, step} = d5Rows(D, o);
    return [
        {title: "How to read", columns: ["Part", "Meaning"], rows: [
            ["rows", "one per run in the sand (fabric_runs.csv), top to bottom by date and time, a gap between days"],
            ["left", `travel: every logged move that does not go down to the bottom of a stamp (1 block = ${fmt(step, 2)} ${unit})`],
            ["right", `pressing: hover → bottom → hover of every stamp (same block size)`],
            ["name colour", "the fabric, in the colours of F1"],
            ["source", "data/for_pasathorn.xlsx columns M-O, computed from data/log/runs/run_*_real.csv; written to the CSV by data/log/scripts/workbook_to_csv.py"]]},
        {title: "Runs (top to bottom)", columns: ["Day", "Start", "Stamps", "Heads", "Fabric", "Fixing", "Minutes", "Travel [m]", "Pressing [m]", "Toolpath [m]",
                                                  "Pressing [%]", "Toolpath per stamp [mm]", "Toolpath per minute [m/min]"],
         rows: rows.map(r => {
             const k = o.per === "stamp" ? r.stamps / 1000 : 1;   // back to metres
             return [dayLabel(r.day), r.start, r.stamps, r.heads, r.fabric, r.fixing, fmt(r.minutes, 1), fmt(r.travel * k, 2), fmt(r.press * k, 2), fmt(r.metres, 2),
                     fmt(r.press * k / r.metres * 100, 0), fmt(r.metres * 1000 / r.stamps, 0), r.minutes ? fmt(r.metres / r.minutes, 2) : ""];
         })},
    ];
}

// 3. P1 Flowchart: the boxes (files and steps) and the arrows between them; numbers from the loaded data where they exist
function flowNodes(D, o) {
    const job = D.jobs[D.jobs.length - 1], snap = D.gh[D.gh.length - 1], real = D.runs.filter(r => r.where === "real").length;
    const n = o.numbers, ghLines = snap ? snap.components.reduce((a, c) => a + num(c.lines), 0) : 0;
    return [
        {id: "settings", stage: "input", x: 40, y: 105, w: 250, h: 72, lines: ["box size, TCPs + model folders", "speeds, lift, count, change pose"]},
        {id: "tools", stage: "input", x: 40, y: 195, w: 250, h: 72, lines: ["the pads of the three heads:", "hexagon, rhombus, triangle"]},
        {id: "lib", stage: "input", x: 40, y: 285, w: 250, h: 72, lines: ["Press: frame, depth, tilt,", "speed, hover, head"]},
        {id: "you", stage: "input", x: 40, y: 375, w: 250, h: 72, lines: ["measured sand level Z", "shape curve, sliders, Export"]},
        {id: "gh", stage: "design", x: 330, y: 105, w: 290, h: 342, lines: [
            "01 BOX", "02 PATTERN", "03 DEPTH + TILT", "04 STAMP PLANES + OPERATIONS", "05 STAMP TOOL + TRAVEL CHECK", "07 STAMP JOB + EXPORT",
            "06, 08 previews only", "", "checks before Export:", "pads fit 6/6, 4/4, 3/3", "whole tool vs walls and floor", "floor + 5 mm, tilt within ±45°", "status Ready",
            ...(n && snap ? [`${snap.components.length} script components, ${ghLines.toLocaleString("en")} lines`] : [])]},
        {id: "snap", stage: "design", x: 330, y: 465, w: 290, h: 72, lines: ["every input, viewer panels,", "lines and solve time per script"]},
        {id: "job", stage: "test", x: 660, y: 105, w: 260, h: 90,
         lines: [n && job ? `the job: ${job.operations.length} Press operations` : "the job: Press operations", "head order, route, hover"]},
        {id: "fake", stage: "test", x: 660, y: 245, w: 260, h: 72, lines: ["the sender on a fake robot:", "no hardware, prints the plan"]},
        {id: "sender", stage: "send", x: 960, y: 105, w: 330, h: 290, lines: [
            "a. load the job, check_job: targets", "    in the box, above the floor", "b. connect, check_stored: tool and box", "    frame on the robot within 1 mm / 1°",
            "c. mount the first head, type go", "d. work object, acceleration, open log", "e. per operation:", "    new head: lift, change pose, go, back",
            "    moves: travel, hover, press", "    tool turn at most 45°/s", "    log planned and actual seconds", "f. park at the change pose"]},
        {id: "robot", stage: "robot", x: 1330, y: 105, w: 230, h: 90, lines: ["RRC on the controller,", "or RobotStudio"]},
        {id: "docker", stage: "send", x: 1330, y: 215, w: 230, h: 72, lines: ["robot_ip: real or RobotStudio", "ros-master, bridge, driver"]},
        {id: "helpers", stage: "send", x: 1330, y: 305, w: 230, h: 72, lines: ["checks, moves, light ring"]},
        {id: "runs", stage: "after", x: 1330, y: 600, w: 230, h: 72, lines: [n ? `one row per move; ${real} real runs` : "one row per move"]},
        {id: "metrics", stage: "after", x: 1040, y: 600, w: 250, h: 72, lines: ["data/log/scripts/; plans each job", "on the fake robot, sums the runs"]},
        {id: "logdata", stage: "after", x: 750, y: 600, w: 250, h: 72, lines: ["runs_operations, runs_summary,", "job plans, code metrics, GH"]},
        {id: "book", stage: "after", x: 1330, y: 690, w: 230, h: 72, lines: ["fabric, fixing, notes,", "toolpath lengths (by hand)"]},
        {id: "wb", stage: "after", x: 1040, y: 690, w: 250, h: 72, lines: ["data/log/scripts/; checks,", "then writes with --write"]},
        {id: "fabrics", stage: "after", x: 750, y: 690, w: 250, h: 72, lines: ["fabric_runs.csv, fabrics.csv"]},
        {id: "axon", stage: "after", x: 750, y: 780, w: 250, h: 72, lines: ["axonometric drawings", "of the runs for the boards"]},
        {id: "extract", stage: "after", x: 460, y: 780, w: 250, h: 72, lines: ["git history, docs,", "jobs replayed on the fake robot"]},
        {id: "page", stage: "after", x: 40, y: 600, w: 250, h: 252, lines: ["this page", "", "reads data/log/data,", "data/log/fabrics and", "its own CSVs", "", "figures, SVG / PNG,", "copy tables, Present"]},
    ].map(node => ({...node, title: FLOW_NAMES[node.id][0], file: FLOW_NAMES[node.id][1]}));
}

// arrows: from, to, label; side "h" = left/right edges, "v" = bottom to top, "p" = fixed corner points (path); dy = height on the source box;
// at = label position along its piece; quiet = label only in the table
const FLOW_EDGES = [
    ["settings", "gh", "box, TCPs", "h"], ["tools", "gh", "pads", "h", {quiet: true}], ["lib", "gh", "Press", "h"], ["you", "gh", "", "h"],
    ["gh", "job", "Export", "h", {dy: 45}], ["job", "fake", "test first", "v"], ["job", "sender", "the job", "h", {dy: 45}],
    ["settings", "sender", "robot numbers, run options", "p", {path: [[165, 105], [165, 92], [1125, 92], [1125, 105]], at: 0.375}],
    ["sender", "robot", "moves", "h", {dy: 30}], ["robot", "sender", "done, frames", "h", {dy: 66}],
    ["docker", "sender", "where to", "h"], ["helpers", "sender", "", "h"],
    ["sender", "runs", "one CSV per run", "p", {path: [[1270, 395], [1270, 565], [1445, 565], [1445, 600]]}],
    ["snap", "logdata", "GH snapshot", "p", {path: [[475, 537], [475, 580], [875, 580], [875, 600]]}],
    ["runs", "metrics", "", "h"], ["metrics", "logdata", "", "h"], ["logdata", "page", "", "h"],
    ["book", "wb", "", "h"], ["wb", "fabrics", "", "h"], ["fabrics", "page", "", "h"], ["extract", "page", "", "h"],
    ["runs", "axon", "run logs", "p", {path: [[1560, 636], [1582, 636], [1582, 816], [1000, 816]], dashed: true}],
];

function flowPath(a, b, side, extra) {
    // the corner points of one arrow: straight where the boxes overlap, otherwise one step half way
    if (side === "p") return extra.path;
    if (side === "v") { const x = a.x + a.w / 2; return [[x, a.y + a.h], [x, b.y]]; }
    const toRight = b.x > a.x, x1 = toRight ? a.x + a.w : a.x, x2 = toRight ? b.x : b.x + b.w;
    const y1 = a.y + (extra.dy ?? a.h / 2), y2 = Math.min(Math.max(y1, b.y + 12), b.y + b.h - 12);
    return y1 === y2 ? [[x1, y1], [x2, y2]] : [[x1, y1], [(x1 + x2) / 2, y1], [(x1 + x2) / 2, y2], [x2, y2]];
}

function drawP1(D, o) {
    const svg = frame("Flowchart: from the GH file to the robot and back into the logs");
    const nodes = flowNodes(D, o), byId = Object.fromEntries(nodes.map(n => [n.id, n])), colour = s => o[`stage_${s}`];
    // stage headings, in the stage colours
    const heads = {input: [40, 84], design: [330, 84], test: [660, 84], send: [960, 84], robot: [1330, 84], after: [40, 588]};
    if (o.labels !== false) {
        svg.append(TT(40, 40, "From the GH file to the robot and back into the logs", {fill: INK}),
                   TN(40, 62, "boxes = files and steps of group_1; arrows = what moves between them (data flow)", {"font-size": SIZE - 2}));
        for (const [key, name] of FLOW_STAGES) svg.append(TT(heads[key][0], heads[key][1] - (key === "after" ? 0 : 2), name, {fill: colour(key), "font-size": SIZE - 1}));
    }
    // arrows first, so the boxes sit on top of their ends
    for (const [from, to, label, side, extra = {}] of FLOW_EDGES) {
        const pts = flowPath(byId[from], byId[to], side, extra), [px, py] = pts[pts.length - 2], [ex, ey] = pts[pts.length - 1];
        const len = Math.hypot(ex - px, ey - py) || 1, ux = (ex - px) / len, uy = (ey - py) / len, s = 8;
        svg.append(S("polyline", {points: pts.map(p => p.join(",")).join(" "), fill: "none", stroke: o.arrows, "stroke-width": 1.5, "stroke-dasharray": extra.dashed ? "5 4" : null}),
                   S("polygon", {points: [[ex, ey], [ex - ux * s - uy * s * 0.5, ey - uy * s + ux * s * 0.5], [ex - ux * s + uy * s * 0.5, ey - uy * s - ux * s * 0.5]].map(p => p.join(",")).join(" "), fill: o.arrows}));
        if (o.arrowLabels && label && !extra.quiet) {
            // the label on the longest straight piece, with a white halo
            let best = 0;
            for (let k = 1; k < pts.length; k++) if (Math.hypot(pts[k][0] - pts[k - 1][0], pts[k][1] - pts[k - 1][1]) > Math.hypot(pts[best + 1][0] - pts[best][0], pts[best + 1][1] - pts[best][1])) best = k - 1;
            const [[x1, y1], [x2, y2]] = [pts[best], pts[best + 1]], flat = Math.abs(y2 - y1) < 1, at = extra.at ?? 0.5;
            // only where it fits: the gaps between columns are narrow (the arrow is listed in the table below either way)
            if (!flat || Math.abs(x2 - x1) >= textWidth(label, SIZE - 4) + 14)
                svg.append(TH(x1 + (x2 - x1) * at + (flat ? 0 : 6), y1 + (y2 - y1) * at + (flat ? -5 : 4), label, {"text-anchor": flat ? "middle" : "start", "font-size": SIZE - 4, "font-style": "italic"}));
        }
    }
    // boxes: a coloured header band with the file or step, then its lines
    for (const n of nodes) {
        const c = colour(n.stage), band = o.style === "band";
        svg.append(S("rect", {x: n.x, y: n.y, width: n.w, height: n.h, rx: 4, fill: SURFACE, stroke: c, "stroke-width": 1.5}, S("title", {}, `${n.title}: ${n.lines.filter(Boolean).join("; ")}`)));
        if (band) svg.append(S("path", {d: `M${n.x},${n.y + 26} v-22 a4,4 0 0 1 4,-4 h${n.w - 8} a4,4 0 0 1 4,4 v22 z`, fill: c}));
        svg.append(TT(n.x + 10, n.y + 18, n.title, {fill: band ? SURFACE : c, "font-size": SIZE - 1}));
        // with the file names on, the file sits under the header and the lines move closer together
        const file = o.files && n.file, y0 = file ? 52 : 44, dy = file ? 14 : 17;
        if (file) svg.append(TN(n.x + 10, n.y + 38, n.file, {"font-size": SIZE - 4, fill: c}));
        if (o.details !== false) n.lines.forEach((line, k) => line && svg.append(T(n.x + 10 + (line.length - line.trimStart().length) * 4, n.y + y0 + k * dy, line.trim(), {"font-size": SIZE - 3})));
    }
    return svg;
}

function infoP1(D, o) {
    const nodes = flowNodes(D, o), title = Object.fromEntries(nodes.map(n => [n.id, n.title])), stage = Object.fromEntries(FLOW_STAGES.map(([k, name]) => [k, name]));
    return [
        {title: "Boxes", columns: ["Stage", "Box", "File", "What it holds or does"], rows: nodes.map(n => [stage[n.stage], n.title, n.file, n.lines.filter(Boolean).map(l => l.trim()).join("; ")])},
        {title: "Arrows (data flow)", columns: ["From", "To", "What moves"], rows: FLOW_EDGES.map(([from, to, label, , extra = {}]) => [title[from], title[to], (label || "") + (extra.dashed ? " (read later)" : "")])},
    ];
}

// 4. Register: D5 (Robot performance) and P1 (Data flow)
Object.assign(DRAW, {
    D5: {draw: drawD5, info: infoD5, options: [
        {key: "per", label: "Length", type: "select", default: "run", choices: {run: "metres per run", stamp: "millimetres per stamp"}},
        {key: "style", label: "Style", type: "select", default: "blocks", choices: {blocks: "unit blocks", bars: "bars"}},
        {key: "block", label: "Blocks", type: "select", default: "auto", choices: {fewer: "fewer (about 15)", auto: "auto (about 30)", more: "more (about 45)"}},
        {key: "totals", label: "Total and per minute", type: "toggle", default: true},
        {key: "values", label: "Values at the ends", type: "toggle", default: false},
        {key: "fixing", label: "Fixing beside the fabric", type: "toggle", default: false},
        {key: "labels", label: "Labels", type: "toggle", default: true},
        {key: "travel", label: "Travel", type: "color", default: "#b5b5b5"}, {key: "press", label: "Pressing", type: "color", default: "#3d3d3d"}]},
    P1: {draw: drawP1, info: infoP1, options: [
        {key: "style", label: "Boxes", type: "select", default: "band", choices: {band: "coloured header", outline: "coloured outline only"}},
        {key: "details", label: "Lines inside the boxes", type: "toggle", default: true},
        {key: "files", label: "File names in the boxes", type: "toggle", default: false},
        {key: "numbers", label: "Numbers from the data", type: "toggle", default: true},
        {key: "arrowLabels", label: "Arrow labels", type: "toggle", default: true},
        {key: "labels", label: "Title and stage names", type: "toggle", default: true},
        {key: "arrows", label: "Arrows", type: "color", default: INK2},
        ...FLOW_STAGES.map(([k, name, c]) => ({key: `stage_${k}`, label: name.replace(/^\d /, "").replace(/ \(.*\)$/, ""), type: "color", default: c}))]},
});
