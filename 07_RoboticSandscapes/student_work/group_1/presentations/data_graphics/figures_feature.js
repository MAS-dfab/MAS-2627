// Feature images after the references in reference/: alluvial flow (X1), radial timeline rings (X2), chord of co-changes (X3),
// radial code tree (X4). Same frame, inks and options as the standard charts; uses figures.js and figures_more.js (loaded first).

// 1. Fixed values for these images (not design values)
const CX = W / 2, CY = H / 2;
const NODE_GROUPS = [[/^tools\//, "tools (models)"], [/^robotstudio\//, "robotstudio"], [/^robot\//, "robot backups"], [/^compas_rrc_python\//, "compas_rrc"],
                     [/^JW\//, "JW/"], [/^PS\//, "PS/"], [/^data\/log\/data\//, "data/log/data"], [/^data\/backups\//, "data/backups"], [/^MY\/models\//, "MY/models"],
                     [/^MY\/ref_scripts\//, "MY/ref_scripts"], [/^data\/log\/runs\//, "data/log/runs"], [/^data\/out_.*\.json$/, "data/out_*.json (jobs)"],
                     [/^presentations\//, "presentations"], [/^examples\//, "examples"], [/^Python\//, "Python/"]];   // folders shown as one node
const AREAS = ["gh", "python", "data", "docs", "models", "robot", "images", "setup", "other"];

// DEFINITIONS
function P(r, deg) {
    // a point at radius r and angle deg (0 = right, clockwise in screen space) around the centre
    return [CX + r * Math.cos(deg * Math.PI / 180), CY + r * Math.sin(deg * Math.PI / 180)];
}

function wedge(r0, r1, a0, a1) {
    // a ring segment between two radii and two angles
    const [p0, p1, p2, p3] = [P(r0, a0), P(r1, a0), P(r1, a1), P(r0, a1)], big = a1 - a0 > 180 ? 1 : 0;
    return `M${p0} L${p1} A${r1},${r1} 0 ${big} 1 ${p2} L${p3} A${r0},${r0} 0 ${big} 0 ${p0} Z`;
}

function radialText(r, deg, str, attrs = {}) {
    // a label pointing away from the centre, turned so it never reads upside down
    const [x, y] = P(r, deg), flip = ((deg % 360) + 360) % 360 > 90 && ((deg % 360) + 360) % 360 < 270;
    return T(x, y, str, {transform: `rotate(${flip ? deg + 180 : deg} ${x} ${y})`, "text-anchor": flip ? "end" : "start", "dominant-baseline": "middle", ...attrs});
}

// 2. X1 Alluvial: each item is one thread from its row through its category in every stage (Image-05 style)
function alluvialItems(D, which) {
    if (which === "jobs") return D.replay.map(r => {
        const job = D.jobs.find(j => j.file === r.file), ops = job ? job.operations : [];
        const margin = num(r.floor_margin_mm);
        return {label: `${dayLabel(r.day)} ${r.file.slice(11, 13)}:${r.file.slice(13, 15)} ${r.commit}`, size: num(r.operations) || ops.length,
                when: r.day, stages: [jobSummary(ops).replace(/\d+ /g, "").replace("presses / digs", "presses + digs") || "other",
                                      r.readable === "yes" ? (r.rapid_errors === "0" ? "runs, 0 RAPID errors" : "runs with errors") : "retired motion type",
                                      r.readable !== "yes" ? "not replayed" : margin >= 15 ? "≥ 15 mm above the floor" : margin >= 10 ? "10-15 mm above the floor" : "< 10 mm above the floor"]};
    });
    if (which === "tests") return D.tests.map(t => ({label: t.thing.slice(0, 34), size: 1, when: t.day,
        stages: [dayLabel(t.day), t.source === "project_log" ? "project log" : "session record",
                 PLACE_NAMES[["real", "robotstudio", "fake", "memory", "not tested", "unclear"].find(p => t.where.split("+").includes(p)) || "unclear"]]}));
    return [...D.runs].sort((a, b) => a.run.localeCompare(b.run)).map(r => {
        const ops = num(r.operations), ratio = num(r.actual_vs_planned);
        const what = r.tcps.includes("Carve") ? (r.tcps.includes("Stamp") ? "carving + stamps" : "carving") : num(r.lowest_z) > 0 ? "stamps in the air (test)" : ops >= FULL_JOB ? "full stamping job" : "stamps, part of a job";
        return {label: `${dayLabel(r.day)} ${r.run.slice(9, 11)}:${r.run.slice(11, 13)}`, size: num(r.planned_min), when: r.day,
                stages: [r.where === "real" ? "real robot" : "RobotStudio", what, ratio <= 1.1 ? "≤ 1.1× planned" : ratio <= 1.3 ? "1.1-1.3× planned" : "> 1.3× planned"]};
    });
}

const ALLUVIAL_STAGES = {runs: ["where", "what", "time"], jobs: ["content", "today's sender", "floor margin"], tests: ["day", "recorded in", "place"]};

function drawX1(D, o) {
    const svg = frame("Alluvial: every item flowing to its categories");
    const items = alluvialItems(D, o.data), n = items.length, stages = ALLUVIAL_STAGES[o.data];
    const top = 70, bottom = H - 30, rowH = (bottom - top) / n, xs = [620, 960, 1300], GAP = 14;
    // categories per stage, in order of first appearance, stacked with gaps
    const cats = stages.map((_, s) => [...new Set(items.map(it => it.stages[s]))]);
    const unit = (bottom - top - GAP * Math.max(...cats.map(c => c.length - 1))) / n;
    let prevY = items.map((_, i) => top + (i + 0.5) * rowH);
    const ys = [];
    cats.forEach((list, s) => {
        let y = top + (bottom - top - n * unit - GAP * (list.length - 1)) / 2;
        const slot = new Array(n);
        for (const c of list) {
            const members = items.map((it, i) => i).filter(i => items[i].stages[s] === c).sort((a, b) => prevY[a] - prevY[b]);
            members.forEach((i, k) => (slot[i] = y + (k + 0.5) * unit));
            svg.append(S("rect", {x: xs[s] - 4, y, width: 8, height: members.length * unit, fill: INK}),
                       TH(xs[s] + 14, y + members.length * unit / 2 + 5, `${c} (${members.length})`, {fill: INK, "font-size": SIZE - 1}));
            y += members.length * unit + GAP;
        }
        ys.push(slot);
        prevY = slot;
        svg.append(T(xs[s], top - 26, stages[s], {"text-anchor": "middle", fill: INK}));
    });
    // threads: row -> stage 1 -> stage 2 -> stage 3, coloured by the chosen stage
    const by = Math.min(stages.length - 1, num(o.colourBy));
    const colour = c => { const k = cats[by].indexOf(c); return k < PALETTE.length ? o[`c${k}`] || PALETTE[k] : INK3; };
    const curve = (x0, y0, x1, y1) => `M${x0},${y0} C${(x0 + x1) / 2},${y0} ${(x0 + x1) / 2},${y1} ${x1},${y1}`;
    items.forEach((it, i) => {
        const y0 = top + (i + 0.5) * rowH, pts = [[430, y0], ...xs.map((x, s) => [x, ys[s][i]])];
        const d = pts.slice(1).map((p, k) => curve(pts[k][0] + (k ? 4 : 0), pts[k][1], p[0] - 4, p[1])).join(" ");
        svg.append(S("path", {d, fill: "none", stroke: colour(it.stages[by]), "stroke-width": Math.max(1, unit * 0.8), "stroke-opacity": 0.5},
            S("title", {}, `${it.label}: ${it.stages.join(" → ")}`)));
    });
    // rows: label and a bubble sized by the item's size (planned minutes, operations)
    const maxSize = Math.max(...items.map(it => it.size || 0)) || 1;
    items.forEach((it, i) => {
        const y0 = top + (i + 0.5) * rowH;
        if (rowH >= 9) svg.append(T(40, y0 + 4, it.label, {fill: INK, "font-size": Math.min(SIZE - 2, rowH * 0.9)}));
        svg.append(S("circle", {cx: 400, cy: y0, r: 1.5 + Math.sqrt((it.size || 0) / maxSize) * Math.min(12, rowH * 1.2), fill: INK2, "fill-opacity": 0.6}));
    });
    svg.append(TT(40, top - 26, {runs: "robot runs (bubble = planned minutes)", jobs: "job versions (bubble = operations)", tests: "tests"}[o.data], {fill: INK}));
    return svg;
}

// 3. X2 Radial timeline: angle = day, one ring per dataset (05.jpg style)
function drawX2(D, o) {
    const svg = frame("Radial timeline: one ring per dataset");
    const days = dayRange([D.commits[0].day, ...D.events.map(e => e.date)].sort()[0], D.lastDay), GAPDEG = 40;
    const ang = t => -90 + GAPDEG / 2 + t * (360 - GAPDEG) / days.length;   // t = day index + fraction of the day
    const at = (day, frac = 0.5) => ang(days.indexOf(day) + frac);
    // ring guides, then day spokes and labels
    for (const r of [150, 245, 340, 395]) svg.append(S("path", {d: `M${P(r, ang(0))} A${r},${r} 0 1 1 ${P(r, ang(days.length))}`, fill: "none", stroke: RULE}));
    days.forEach((d, i) => {
        svg.append(S("line", {x1: P(60, ang(i))[0], y1: P(60, ang(i))[1], x2: P(425, ang(i))[0], y2: P(425, ang(i))[1], stroke: RULE}));
        svg.append(radialText(432, at(d), dayLabel(d, i === 0 || d.endsWith("-01")), {"font-size": SIZE - 2, fill: INK}));
    });
    // ring 1, events by lens
    D.events.forEach((e, k) => {
        const same = D.events.slice(0, k).filter(f => f.date === e.date).length, [x, y] = P(78 + same * 12, at(e.date));
        svg.append(S("circle", {cx: x, cy: y, r: 5, fill: (DRAW.B1.options.find(op => op.key === `lens_${e.lens}`) || {}).default || INK}, S("title", {}, `${dayLabel(e.date)}: ${e.title}`)));
    });
    // ring 2, commits per day as radial bars
    const commits = countBy(D.commits, c => c.day), maxC = Math.max(...Object.values(commits)), half = (360 - GAPDEG) / days.length * 0.32;
    for (const [d, c] of Object.entries(commits)) if (days.includes(d))
        svg.append(S("path", {d: wedge(150, 150 + 80 * c / maxC, at(d) - half, at(d) + half), fill: o.commits}, S("title", {}, `${dayLabel(d)}: ${c} commits`)));
    // ring 3, tests as dots stacked outwards, coloured by place
    const perDay = {};
    for (const t of D.tests) {
        const k = perDay[t.day] = (perDay[t.day] || 0) + 1, place = ["real", "robotstudio", "fake", "memory"].find(p => t.where.split("+").includes(p)) || t.where;
        const [x, y] = P(245 + k * 6.5, at(t.day));
        svg.append(S("circle", {cx: x, cy: y, r: 3, fill: (DRAW.R1.options.find(op => op.key === `place_${place.replace(" ", "_")}`) || {}).default || INK3}, S("title", {}, `${t.thing} (${t.where})`)));
    }
    // ring 4, robot runs at their time of day; radius = actual / planned, bubble = planned minutes
    for (const r of D.runs) {
        const frac = (num(r.run.slice(9, 11)) + num(r.run.slice(11, 13)) / 60) / 24, [x, y] = P(340 + Math.min(0.75, num(r.actual_vs_planned) - 1) * 60, at(r.day, frac));
        svg.append(S("circle", {cx: x, cy: y, r: 2 + Math.sqrt(num(r.planned_min)) * 1.4, fill: r.where === "real" ? o.real : SURFACE, stroke: r.where === "real" ? SURFACE : o.real, "fill-opacity": 0.85},
            S("title", {}, `${r.run}: ${r.actual_min} min, ${r.actual_vs_planned}×`)));
    }
    // ring 5, pipeline Python lines as a radial line
    const lines = B1_SERIES.python.values(D), maxL = Math.max(...Object.values(lines));
    const pts = days.filter(d => lines[d] !== undefined).map(d => P(395 + 28 * lines[d] / maxL, at(d)));
    svg.append(S("polyline", {points: pts.map(p => p.join(",")).join(" "), fill: "none", stroke: o.code, "stroke-width": 2}));
    // ring names in the gap at the top
    for (const [r, name] of [[80, "events"], [190, "commits"], [270, "tests"], [345, "runs (out = slower)"], [405, "Python lines"]])
        svg.append(TH(CX, CY - r + 4, name, {"text-anchor": "middle", fill: INK, "font-size": SIZE - 2}));
    svg.append(TT(40, 40, `${dayLabel(days[0])} – ${dayLabel(days[days.length - 1])}`, {fill: INK}));
    // key in the free top-right corner: what the colours and sizes mean
    ["runs: filled = real robot, open = RobotStudio,", "area = planned minutes, further out = slower", "than planned (capped at 1.75×)",
     "tests: colour = place (as in R1)", "events: colour = lens (as in B1)", "commits: bar length = commits per day",
     "Python lines: outer line (peak 6,099 on 4 Dec)"].forEach((text, k) => svg.append(TN(W - 330, 40 + k * 19, text, {"font-size": SIZE - 3})));
    return svg;
}

// 4. X3 Chord: files (or folders) around a circle, a curve for each pair changed in the same commit (fig_011 style)
function chordData(D, count) {
    const key = path => (NODE_GROUPS.find(([rx]) => rx.test(path)) || [null, path])[1];
    const byCommit = {}, area = {}, commits = {};
    for (const r of D.activity) {
        const k = key(r.path);
        (byCommit[r.commit] = byCommit[r.commit] || new Set()).add(k);
        area[k] = area[k] || r.area;
    }
    for (const set of Object.values(byCommit)) for (const k of set) commits[k] = (commits[k] || 0) + 1;
    const nodes = Object.keys(commits).sort((a, b) => commits[b] - commits[a]).slice(0, count)
        .sort((a, b) => AREAS.indexOf(area[a]) - AREAS.indexOf(area[b]) || a.localeCompare(b));
    const pairs = {};
    for (const set of Object.values(byCommit)) {
        const list = [...set].filter(k => nodes.includes(k));
        for (let i = 0; i < list.length; i++) for (let j = i + 1; j < list.length; j++) {
            const p = [list[i], list[j]].sort().join("|");
            pairs[p] = (pairs[p] || 0) + 1;
        }
    }
    return {nodes, pairs, area, commits};
}

function drawX3(D, o) {
    const svg = frame("Files changed together in one commit");
    const {nodes, pairs, area, commits} = chordData(D, num(o.count));
    const R = 300, angle = k => -90 + k * 360 / nodes.length, pos = Object.fromEntries(nodes.map((n, k) => [n, angle(k)]));
    const maxP = Math.max(...Object.values(pairs));
    // curves first, thinnest under thickest
    for (const [p, c] of Object.entries(pairs).sort((a, b) => a[1] - b[1])) {
        const [a, b] = p.split("|"), [x0, y0] = P(R, pos[a]), [x1, y1] = P(R, pos[b]);
        const lit = o.focus === "" || a === o.focus || b === o.focus;
        svg.append(S("path", {d: `M${x0},${y0} Q${CX},${CY} ${x1},${y1}`, fill: "none", stroke: o[`area_${area[a]}`] || INK3, "stroke-width": 0.6 + 7 * c / maxP,
            "stroke-opacity": lit ? 0.45 : 0.06}, S("title", {}, `${a} + ${b}: ${c} commits`)));
    }
    for (const n of nodes) {
        const [x, y] = P(R, pos[n]);
        svg.append(S("circle", {cx: x, cy: y, r: 2 + Math.sqrt(commits[n]) * 1.1, fill: o[`area_${area[n]}`] || INK3}, S("title", {}, `${n}: ${commits[n]} commits`)));
        svg.append(radialText(R + 16, pos[n], n.length > 34 ? "…" + n.slice(-33) : n, {"font-size": SIZE - 3, fill: n === o.focus ? INK : INK2}));
    }
    legend(svg, AREAS.filter(a => nodes.some(n => area[n] === a)).map(a => [o[`area_${a}`] || INK3, a]), 40, 40);
    svg.append(TN(40, H - 30, `${nodes.length} most changed files and folders; line width = commits that changed both`, {"font-size": SIZE - 2}));
    return svg;
}

// 5. X4 Radial code tree: pipeline > part > GH group or file > component, class or function > method (fig_003 style)
function codeTree(D) {
    const snap = D.gh[D.gh.length - 1], root = {name: "pipeline", children: []};
    const gh = {name: snap.file, part: "gh", children: []};
    const groups = {};
    for (const c of snap.components) {
        const g = groups[c.groups] = groups[c.groups] || {name: c.groups.split("/")[0].trim(), part: "gh", children: []};
        g.children.push({name: c.name, part: "gh", lines: num(c.lines)});
    }
    gh.children = Object.values(groups).sort((a, b) => a.name.localeCompare(b.name));
    root.children.push(gh);
    for (const part of [...new Set(D.codeTree.map(r => r.part))]) {
        const p = {name: part, part, children: []};
        for (const f of D.codeTree.filter(r => r.part === part && r.kind === "file")) {
            const file = {name: f.name, part, lines: num(f.lines), children: []};
            for (const top of D.codeTree.filter(r => r.file === f.file && !r.parent && r.kind !== "file")) {
                file.children.push({name: top.name, part, lines: num(top.lines),
                                    children: D.codeTree.filter(r => r.file === f.file && r.parent === top.name).map(m => ({name: m.name, part, lines: num(m.lines)}))});
            }
            p.children.push(file);
        }
        root.children.push(p);
    }
    // lines of inner nodes = sum of their children where not given
    const total = n => (n.lines = n.lines || (n.children || []).reduce((s, c) => s + total(c), 0));
    total(root);
    return root;
}

function drawX4(D, o) {
    const svg = frame("Radial code tree");
    const root = codeTree(D), RADII = [0, 95, 175, 255, 325];
    // leaves get equal angles, a small gap between the top-level branches; parents sit at the mean of their children
    const leaves = [], walk = (n, depth, branch) => { n.depth = depth; n.branch = branch; if (n.children && n.children.length) n.children.forEach(c => walk(c, depth + 1, branch ?? c)); else leaves.push(n); };
    walk(root, 0, null);
    // GH leaves get more room: their group labels sit between them
    const weight = l => (l.part === "gh" ? 3 : 1), branches = root.children.length, GAPS = 6;
    const step = (360 - GAPS * branches) / leaves.reduce((s, l) => s + weight(l), 0);
    let a = -90, last = null;
    for (const l of leaves) { if (l.branch !== last) { a += GAPS; last = l.branch; } l.angle = a + step * weight(l) / 2; a += step * weight(l); }
    const place = n => (n.children && n.children.length ? (n.children.forEach(place), n.angle = n.children.reduce((s, c) => s + c.angle, 0) / n.children.length) : n.angle);
    place(root);
    const colour = n => o[`part_${(n.part || "gh").replace(" ", "_")}`] || INK2, size = n => 2 + Math.sqrt(n.lines || 1) * 0.42;
    const draw = n => {
        for (const c of n.children || []) {
            const [x0, y0] = P(RADII[n.depth], n.angle), [x1, y1] = P(RADII[c.depth], c.angle), [m0x, m0y] = P((RADII[n.depth] + RADII[c.depth]) / 2, n.angle), [m1x, m1y] = P((RADII[n.depth] + RADII[c.depth]) / 2, c.angle);
            svg.append(S("path", {d: `M${x0},${y0} C${m0x},${m0y} ${m1x},${m1y} ${x1},${y1}`, fill: "none", stroke: colour(c), "stroke-width": 0.6 + Math.sqrt(c.lines || 1) * 0.12, "stroke-opacity": 0.6}));
            draw(c);
        }
    };
    draw(root);
    const nodes = [], collect = n => { nodes.push(n); (n.children || []).forEach(collect); };
    collect(root);
    for (const n of nodes) {
        const [x, y] = P(RADII[n.depth], n.angle);
        svg.append(S("circle", {cx: x, cy: y, r: n.depth ? size(n) : 26, fill: n.depth ? colour(n) : INK, stroke: SURFACE, "stroke-width": 1.2}, S("title", {}, `${n.name}: ${n.lines} lines`)));
        const leaf = !(n.children && n.children.length);
        if (leaf) svg.append(radialText(RADII[n.depth] + size(n) + 5, n.angle, n.name, {"font-size": SIZE - 5, fill: INK2}));
        // GH groups by their number only (the components name them); files and parts by name and lines
        else if (n.depth === 2 && n.part === "gh") svg.append(TH(x, y - size(n) - 4, n.name.slice(0, 2), {"text-anchor": "middle", fill: INK, "font-size": SIZE - 3}));
        else if (n.depth === 1 || n.depth === 2) svg.append(TH(x, y - size(n) - 5, `${n.name} ${n.lines}`, {"text-anchor": "middle", fill: INK, "font-size": SIZE - (n.depth === 1 ? 0 : 3)}));
    }
    svg.append(T(CX, CY + 5, root.lines.toLocaleString("en"), {"text-anchor": "middle", fill: SURFACE, "font-size": SIZE - 1}));
    svg.append(TT(40, 40, `${root.lines.toLocaleString("en")} lines: GH scripts of the ${dayLabel(D.gh[D.gh.length - 1].day)} snapshot and the pipeline Python today`, {fill: INK}),
               TN(40, H - 30, "circle area = lines; leaves = GH script components, functions and methods", {"font-size": SIZE - 2}));
    return svg;
}

// 6. Register the feature images with their options
Object.assign(DRAW, {
    X1: {draw: drawX1, options: [
        {key: "data", label: "Items", type: "select", default: "runs", choices: {runs: "robot runs", jobs: "job versions", tests: "tests"}},
        {key: "colourBy", label: "Colour by stage", type: "select", default: "2", choices: {0: "first", 1: "second", 2: "third"}},
        ...PALETTE.slice(0, 6).map((c, k) => ({key: `c${k}`, label: `category ${k + 1}`, type: "color", default: c})),
    ]},
    X2: {draw: drawX2, options: [{key: "commits", label: "Commits", type: "color", default: "#b5b5b5"}, {key: "real", label: "Runs", type: "color", default: "#f47230"},
                                 {key: "code", label: "Python lines", type: "color", default: INK}]},
    X3: {draw: drawX3, options: [
        {key: "count", label: "Nodes", type: "select", default: "36", choices: {24: "24 most changed", 36: "36 most changed", 48: "48 most changed"}},
        {key: "focus", label: "Highlight", type: "select", default: "", choices: D => ({"": "none", ...Object.fromEntries(chordData(D, 48).nodes.map(n => [n, n]))})},
        ...AREAS.slice(0, 6).map((a, k) => ({key: `area_${a}`, label: a, type: "color", default: ["#257de0", INK, "#00b894", "#f47230", "#8c8c8c", "#6a4ce2"][k]})),
    ]},
    X4: {draw: drawX4, options: [{key: "part_gh", label: "GH", type: "color", default: "#257de0"}, {key: "part_motion_library", label: "motion library", type: "color", default: INK},
                                 {key: "part_sender", label: "sender", type: "color", default: "#f47230"}, {key: "part_fake_robot", label: "fake robot", type: "color", default: "#00b894"}]},
});
