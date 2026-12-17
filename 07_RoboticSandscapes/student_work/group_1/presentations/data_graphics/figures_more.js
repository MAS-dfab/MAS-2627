// More figures in the same frame and style: backend robustness (R), code (A), changes (B), design (C), robot (D), one stamp (E), fabric (F).
// Uses the helpers and constants of figures.js (loaded first) and adds its entries to DRAW.

// 1. Fixed values for these figures (not design values)
const PLACES = ["memory", "fake", "robotstudio", "real", "not tested", "unclear"];   // tests: least to most physical, then the rest
const PLACE_NAMES = {memory: "in memory", fake: "fake robot", robotstudio: "RobotStudio", real: "real robot", "not tested": "not tested", unclear: "file comparison"};
const HEADS = ["hexagon", "rhombus", "triangle"];
const RUN_JOB = {"2026-12-09": "936e912_out_stamps_3", "2026-12-11": "1bd0100", "2026-12-13": "1bd0100", "2026-12-14": "e405dbd"};   // job each day's stamp runs came from (Handover, log)
const CODE_GROUPS = [["motion library", /sand_operation/], ["sender", /send_to_robot|abb_(checks|moves|lights)/], ["fake robot", /^tests\//],
                     ["GH helper modules", /ref_python/], ["other", /./]];
const KEY_FILES = [["gh", "sand_design.gh"], ["gh", "sand_design_stamping.gh"], ["gh", "sand_design_stamping_tilt.gh"], ["gh", "sand_design_final.gh"],
                   ["python", "send_to_robot.py"], ["python", "send_to_robot_abb.py"], ["python", "sand_operation.py"], ["python", "sand_operation_abb.py"],
                   ["python", "abb_checks.py"], ["python", "abb_moves.py"], ["python", "abb_lights.py"], ["python", "run_fake.py"], ["python", "fake_rrc.py"],
                   ["data", "settings.json"], ["data", "out_operations.json"], ["data", "out_stamps_3.json"], ["data", "out_stamping_gradient.json"],
                   ["docs", "Handover.md"], ["docs", "abb_robot_guide_and_progress.md"], ["docs", "project_log.md"], ["docs", "CLAUDE.md"]];
const COPIED = /^(JW|compas_rrc_python|examples|robotstudio|robot|PS|Python)$/;   // folders copied in from others or tools, not written here

// DEFINITIONS
function stackedBars(svg, cats, values, keys, colour, [L, top, R, bottom], catLabel = c => c) {
    // one stacked bar per category; 2-unit gaps between segments; returns x per category and the y scale
    const totals = cats.map(c => keys.reduce((s, k) => s + ((values[c] || {})[k] || 0), 0));
    const ticks = niceTicks(Math.max(1, ...totals), 4), y = linear(0, ticks[ticks.length - 1], bottom, top);
    grid(svg, ticks, y, L, R);
    const bw = (W - L - R) / cats.length;
    cats.forEach((c, i) => {
        let acc = 0;
        const x0 = L + i * bw + bw * 0.2, w = bw * 0.6;
        for (const k of keys) {
            const v = (values[c] || {})[k] || 0;
            if (!v) continue;
            svg.append(S("rect", {x: x0, y: y(acc + v), width: w, height: Math.max(1, y(acc) - y(acc + v) - 2), fill: colour(k)}, S("title", {}, `${catLabel(c)}: ${v} ${k}`)));
            acc += v;
        }
        svg.append(T(x0 + w / 2, bottom + 22, catLabel(c), {"text-anchor": "middle", fill: INK}));
    });
    return {x: i => L + (i + 0.5) * bw, y, totals, bw};
}

function legend(svg, items, x, y) {
    // a row of colour squares with names
    for (const [colour, name] of items) {
        svg.append(S("rect", {x, y: y - 11, width: 12, height: 12, rx: 2, fill: colour}), T(x + 18, y, name));
        x += 36 + textWidth(name);
    }
}

function runJob(D, run) {
    // the job version a stamp run came from (by day), or null
    const key = RUN_JOB[run.day];
    return key ? D.jobs.find(j => key.split("_").every(part => j.file.includes(part))) || null : null;
}

function ghShort(s) {
    // a GH snapshot as "9 Dec stamping"
    return `${dayLabel(s.day)} ${ghLabel(s)}`;
}

function ghLabel(s) {
    // short name of the GH file of a snapshot
    return {"": "carving", stamping: "stamping", stamping_tilt: "tilt", final: "final"}[s.label] ?? s.label;
}

function stampJobs(D) {
    // job versions with stamp shapes, oldest first
    return D.jobs.filter(j => j.operations.some(op => op.params && op.params.stamp_shape));
}

// 2. R1 Tests per day, by where they ran
function drawR1(D, o) {
    const svg = frame("Tests per day by where they ran");
    const days = [...new Set(D.tests.map(t => t.day))].sort();
    const values = {};
    for (const t of D.tests) {
        const place = PLACES.find(p => t.where.split("+").includes(p)) || "unclear";
        // a test that names several places counts once, at its most physical place
        const best = ["real", "robotstudio", "fake", "memory"].find(p => t.where.split("+").includes(p)) || place;
        values[t.day] = values[t.day] || {};
        values[t.day][best] = (values[t.day][best] || 0) + 1;
    }
    const keys = PLACES.filter(p => o.untested || !["not tested", "unclear"].includes(p));
    const {x, y, totals} = stackedBars(svg, days, values, keys, k => o[`place_${k.replace(" ", "_")}`], [110, 90, 60, H - 90], d => dayLabel(d));
    totals.forEach((t, i) => t && svg.append(T(x(i), y(t) - 8, t, {"text-anchor": "middle", fill: INK})));
    svg.append(TT(96, 62, "tests per day", {fill: INK}));
    legend(svg, keys.map(k => [o[`place_${k.replace(" ", "_")}`], PLACE_NAMES[k]]), 600, 62);
    svg.append(TN(W - 60, H - 30, `${D.tests.length} tests from data/log/project_log.md and the session records`, {"text-anchor": "end", "font-size": SIZE - 2}));
    return svg;
}

// 3. R2 Replay: every job version through today's sender on the fake robot
function drawR2(D, o) {
    const svg = frame("Every job version replayed on today's sender (fake robot)");
    const rows = D.replay, top = 120, rh = Math.min(34, (H - top - 50) / rows.length);
    const COLS = [["loads in today's library", r => r.readable === "yes"], ["runs to the end", r => r.readable === "yes" && !r.stopped],
                  ["0 RAPID errors", r => r.readable === "yes" && r.rapid_errors === "0"], ["lowest target ≥ floor + 5 mm", r => num(r.floor_margin_mm) >= 5]];
    const NUMS = [["operations", "operations"], ["moves", "moves"], ["head / tool prompts", "prompts"]];
    const cx = k => 560 + k * 150, nx = k => 1180 + k * 130;
    COLS.forEach(([name], k) => svg.append(T(cx(k), top - 28, name, {"text-anchor": "middle", fill: INK, "font-size": SIZE - 2})));
    NUMS.forEach(([name], k) => svg.append(T(nx(k), top - 28, name, {"text-anchor": "end", fill: INK, "font-size": SIZE - 2})));
    rows.forEach((r, i) => {
        const ry = top + i * rh;
        if (i % 2 === 0) svg.append(S("rect", {x: 40, y: ry - rh / 2, width: W - 80, height: rh, fill: "#f6f6f6"}));
        svg.append(T(50, ry + 5, `${dayLabel(r.day)} ${r.file.slice(11, 13)}:${r.file.slice(13, 15)}`, {fill: INK}),
                   T(180, ry + 5, `${r.commit}  ${r.file.replace(/^.*?_[0-9a-f]{7}_/, "").replace(".json", "")}`));
        COLS.forEach(([, test], k) => {
            const ok = test(r);
            svg.append(S("circle", {cx: cx(k), cy: ry, r: 8, fill: ok ? o.pass : SURFACE, stroke: ok ? o.pass : o.fail, "stroke-width": 2},
                S("title", {}, ok ? "yes" : r.error || r.stopped || "no")));
            // the reason goes where the numbers would be (an unreadable job has none)
            if (!ok && k === 0) svg.append(T(cx(COLS.length - 1) + 40, ry + 5, r.error.replace("KeyError: ", "retired motion type "), {fill: o.fail, "font-size": SIZE - 2}));
        });
        if (r.readable === "yes") NUMS.forEach(([, key], k) => svg.append(T(nx(k), ry + 5, num(r[key]).toLocaleString("en"), {"text-anchor": "end", fill: INK})));
    });
    const ok = rows.filter(r => r.readable === "yes" && r.rapid_errors === "0").length;
    svg.append(TT(50, 50, `${ok} of ${rows.length} job versions run on today's sender without RAPID errors (fake robot, tests/run_fake.py)`, {fill: INK}));
    return svg;
}

// 4. R3 Safety margin: the lowest target of every job version (fake robot) and every robot run, against the floor
function drawR3(D, o) {
    const svg = frame("Lowest target per job version and per run, against the floor");
    const floor = -BOX_DEPTH, versions = D.replay.filter(r => r.readable === "yes"), runs = [...D.runs].sort((a, b) => a.run.localeCompare(b.run));
    const L = 110, R = 60, n = versions.length + runs.length, gap = 60, slot = (W - L - R - gap) / n;
    const y = linear(floor - 5, 160, H - 100, 70);
    grid(svg, [-70, -50, -25, 0, 50, 100, 150], y, L, R, t => `${t} mm`);
    for (const [v, name, colour] of [[floor, "floor of the box", o.limit], [floor + 5, "floor + 5 mm (GH Min above floor)", o.limit], [0, "wall top", INK2]]) {
        svg.append(S("line", {x1: L, x2: W - R, y1: y(v), y2: y(v), stroke: colour, "stroke-width": v === floor ? 2 : 1, "stroke-dasharray": v === floor + 5 ? "6 4" : null}));
        svg.append(TH(W - R, v === floor ? y(v) + 16 : y(v) - 6, name, {"text-anchor": "end", fill: colour, "font-size": SIZE - 2}));
    }
    versions.forEach((r, i) => svg.append(S("circle", {cx: L + (i + 0.5) * slot, cy: y(num(r.lowest_target_mm)), r: 6, fill: o.version},
        S("title", {}, `${r.file}: lowest ${r.lowest_target_mm} mm, ${r.floor_margin_mm} mm above the floor`))));
    runs.forEach((r, i) => svg.append(S("circle", {cx: L + gap + (versions.length + i + 0.5) * slot, cy: y(num(r.lowest_z)), r: 6,
        fill: r.where === "real" ? o.run : SURFACE, stroke: o.run, "stroke-width": 1.5}, S("title", {}, `${r.run}: lowest ${r.lowest_z} mm`))));
    svg.append(T(L + versions.length * slot / 2, H - 70, `${versions.length} job versions (fake robot replay)`, {"text-anchor": "middle", fill: INK}),
               T(L + gap + (versions.length + runs.length / 2) * slot, H - 70, `${runs.length} robot runs (filled = real, open = RobotStudio; above 0 = test in the air)`, {"text-anchor": "middle", fill: INK}));
    const lowest = Math.min(...versions.map(r => num(r.lowest_target_mm)), ...runs.map(r => num(r.lowest_z)));
    svg.append(TT(96, 44, `lowest target [mm, box z]; lowest of all: ${lowest.toFixed(1)} mm, ${(lowest - floor).toFixed(1)} mm above the floor`, {fill: INK}));
    return svg;
}

// 5. R4 Handover items: closed per day, and what is still open
function drawR4(D, o) {
    const svg = frame("Handover items closed per day, and still open");
    const closed = D.items.filter(i => i.status === "closed" && i.closed_day), open = D.items.filter(i => i.status === "open");
    const days = [...new Set(closed.map(i => i.closed_day))].sort();
    const values = Object.fromEntries(days.map(d => [d, {closed: closed.filter(i => i.closed_day === d).length}]));
    const {x, y} = stackedBars(svg, days, values, ["closed"], () => o.closed, [110, 200, 520, H - 90], d => dayLabel(d));
    // the item ids stacked above each bar
    days.forEach((d, i) => closed.filter(c => c.closed_day === d).forEach((c, k) =>
        svg.append(TH(x(i), y(values[d].closed) - 12 - k * 18, c.id === "–" ? "(unnamed)" : c.id, {"text-anchor": "middle", fill: INK, "font-size": SIZE - 2}))));
    svg.append(TT(96, 60, `items closed per day (${closed.length} closed)`, {fill: INK}));
    svg.append(TT(W - 480, 60, `still open (${open.length})`, {fill: o.open}));
    open.forEach((it, k) => svg.append(T(W - 480, 92 + k * 24, `${it.id}  ${it.item.slice(0, 52)}${it.item.length > 52 ? "…" : ""}`, {fill: INK, "font-size": SIZE - 1})));
    svg.append(TN(W - 480, H - 30, "Source: data/conversations/Handover.md, section 8", {"font-size": SIZE - 2}));
    return svg;
}

// 6. R5 Requests to the team ("To fill in"), per day and status
function drawR5(D, o) {
    const svg = frame("Requests to the team per day, by status");
    const days = [...new Set(D.requests.map(r => r.day))].sort(), keys = ["answered", "not done", "outstanding"];
    const values = {};
    for (const r of D.requests) { values[r.day] = values[r.day] || {}; values[r.day][r.status] = (values[r.day][r.status] || 0) + 1; }
    const colour = k => ({answered: o.answered, "not done": INK3, outstanding: o.outstanding})[k];
    const {x, y, totals} = stackedBars(svg, days, values, keys, colour, [110, 100, 60, H - 90], d => dayLabel(d));
    totals.forEach((t, i) => svg.append(T(x(i), y(t) - 8, t, {"text-anchor": "middle", fill: INK})));
    svg.append(TT(96, 62, "requests to the team (\"To fill in\" in the log)", {fill: INK}));
    legend(svg, keys.map(k => [colour(k), k]), 700, 62);
    svg.append(TN(W - 60, H - 30, "Status as written in the log on that day; some were done later without the log being updated.", {"text-anchor": "end", "font-size": SIZE - 2}));
    return svg;
}

// 7. R6 Code size and tests on the same days: pipeline Python lines (top), tests by place (bottom)
function drawR6(D, o) {
    const svg = frame("Pipeline Python lines and tests per day");
    const lines = B1_SERIES.python.values(D), tests = countBy(D.tests, t => t.day);
    const days = dayRange([...Object.keys(lines), ...Object.keys(tests)].sort()[0], D.lastDay);
    const L = 110, R = 60, col = (W - L - R) / days.length, x = d => L + (days.indexOf(d) + 0.5) * col;
    const lt = niceTicks(Math.max(...Object.values(lines)), 4), ly = linear(0, lt[lt.length - 1], 420, 80);
    grid(svg, lt, ly, L, R);
    const pts = days.filter(d => lines[d] !== undefined);
    svg.append(S("polyline", {points: pts.map(d => `${x(d)},${ly(lines[d])}`).join(" "), fill: "none", stroke: o.code, "stroke-width": 2.5}));
    pts.forEach(d => svg.append(S("circle", {cx: x(d), cy: ly(lines[d]), r: 4.5, fill: o.code, stroke: SURFACE, "stroke-width": 2}, S("title", {}, `${dayLabel(d)}: ${lines[d]} lines`))));
    for (const d of [pts[0], pts.find(p => lines[p] === Math.max(...Object.values(lines))), pts[pts.length - 1]])
        svg.append(TH(x(d), ly(lines[d]) - 12, lines[d].toLocaleString("en"), {"text-anchor": "middle", fill: INK}));
    svg.append(TT(96, 56, "pipeline Python [lines]", {fill: INK}));
    const tt = niceTicks(Math.max(...Object.values(tests)), 3), ty = linear(0, tt[tt.length - 1], H - 90, 520);
    grid(svg, tt, ty, L, R);
    days.forEach(d => tests[d] && svg.append(S("rect", {x: x(d) - col * 0.3, y: ty(tests[d]), width: col * 0.6, height: ty(0) - ty(tests[d]), fill: o.tests},
        S("title", {}, `${dayLabel(d)}: ${tests[d]} tests`))));
    svg.append(TT(96, 496, "tests per day (all places)", {fill: INK}));
    days.forEach((d, i) => svg.append(T(x(d), H - 66, dayLabel(d, i === 0 || d.endsWith("-01")), {"text-anchor": "middle"})));
    return svg;
}

// 8. F1 Runs with fabric: time per run, coloured by fabric (grey until filled in), sand level underneath
function drawF1(D, o) {
    const svg = frame("Runs by fabric and fixing");
    const runs = D.fabricRuns, fabrics = [...new Set(runs.map(r => r.fabric || "not filled in"))];
    const colour = f => (f === "not filled in" ? INK3 : PALETTE[fabrics.filter(x => x !== "not filled in").indexOf(f) % PALETTE.length]);
    const values = Object.fromEntries(runs.map(r => [r.run, {[r.fabric || "not filled in"]: num(r.time_min)}]));
    const {x} = stackedBars(svg, runs.map(r => r.run), values, fabrics, colour, [110, 100, 60, H - 140], run => `${run.slice(6, 8)}.${run.slice(4, 6)}`);
    runs.forEach((r, i) => svg.append(T(x(i), H - 92, r.sand_z_mm, {"text-anchor": "middle", "font-size": SIZE - 3}),
                                      T(x(i), H - 74, r.stamps, {"text-anchor": "middle", "font-size": SIZE - 3})));
    svg.append(T(100, H - 92, "sand Z", {"text-anchor": "end", "font-size": SIZE - 3}), T(100, H - 74, "stamps", {"text-anchor": "end", "font-size": SIZE - 3}));
    svg.append(TT(96, 62, "minutes per run", {fill: INK}));
    legend(svg, fabrics.map(f => [colour(f), f]), 600, 62);
    svg.append(TN(W - 60, H - 30, "Source: data/log/fabrics/fabric_runs.csv (fabric and fixing to be filled in)", {"text-anchor": "end", "font-size": SIZE - 2}));
    return svg;
}

// 9. A1 Pipeline Python lines per day, by part (Git before 8 Dec, the log from 8 Dec)
function drawA1(D, o) {
    const svg = frame("Pipeline Python lines per day, by part");
    const logDays = new Set(D.codeMetrics.filter(r => r.source === "log").map(r => r.day));
    const rows = D.codeMetrics.filter(r => r.source === "log" || !logDays.has(r.day));
    const days = [...new Set(rows.map(r => r.day))].sort(), keys = CODE_GROUPS.map(g => g[0]);
    const values = {};
    for (const r of rows) {
        const part = CODE_GROUPS.find(([, rx]) => rx.test(r.file))[0];
        values[r.day] = values[r.day] || {};
        values[r.day][part] = (values[r.day][part] || 0) + num(r.lines);
    }
    const colour = k => o[`part_${keys.indexOf(k)}`];
    const {x, y, totals} = stackedBars(svg, days, values, keys, colour, [110, 100, 60, H - 90], d => dayLabel(d));
    totals.forEach((t, i) => (i === 0 || i === totals.length - 1 || t === Math.max(...totals) || (i > 0 && totals[i - 1] === Math.max(...totals)))
        && svg.append(TH(x(i), y(t) - 8, t.toLocaleString("en"), {"text-anchor": "middle", fill: INK})));
    svg.append(TT(96, 62, "pipeline Python [lines]", {fill: INK}));
    legend(svg, keys.map(k => [colour(k), k]), 520, 62);
    return svg;
}

// 10. A2 GH file anatomy per snapshot: small multiples, one measure each
function drawA2(D, o) {
    const svg = frame("GH canvas per snapshot");
    const snaps = D.gh.filter(s => s.summary);
    const M = [["objects", s => s.summary.objects], ["wires", s => s.summary.wires], ["sliders", s => s.summary.object_types.GH_NumberSlider || 0],
               ["panels", s => s.summary.object_types.GH_Panel || 0], ["toggles + value lists", s => (s.summary.object_types.GH_BooleanToggle || 0) + (s.summary.object_types.GH_ValueList || 0)],
               ["graph mappers", s => s.summary.object_types.GH_GraphMapper || 0], ["script components", s => s.summary.script_components],
               ["script lines", s => s.summary.script_lines], ["inputs recorded", s => s.inputs.length], ["script solve [s]", s => Math.round(s.summary.solve_ms_scripts / 100) / 10]];
    const cols = 5, cw = (W - 80) / cols, ch = (H - 60) / 2;
    M.forEach(([name, get], k) => {
        const ox = 40 + (k % cols) * cw, oy = 40 + Math.floor(k / cols) * ch, vals = snaps.map(get), max = Math.max(...vals) || 1;
        const bw = (cw - 40) / snaps.length, base = oy + ch - 70;
        svg.append(TT(ox, oy + 10, name, {fill: INK}));
        snaps.forEach((s, i) => {
            const h = (base - oy - 50) * vals[i] / max, bx = ox + i * bw;
            svg.append(S("rect", {x: bx + 4, y: base - h, width: bw - 10, height: h, fill: i === snaps.length - 1 ? o.latest : o.bars}, S("title", {}, `${ghShort(s)}: ${vals[i]}`)));
            svg.append(T(bx + bw / 2 - 1, base - h - 6, vals[i].toLocaleString("en"), {"text-anchor": "middle", "font-size": SIZE - 3, fill: INK}));
            svg.append(T(bx + bw / 2 - 1, base + 16, dayLabel(s.day), {"text-anchor": "middle", "font-size": SIZE - 3}),
                       T(bx + bw / 2 - 1, base + 32, ghLabel(s), {"text-anchor": "middle", "font-size": SIZE - 4}));
        });
    });
    return svg;
}

// 11. A3 Lines and solve time per GH script component, for one snapshot
function drawA3(D, o) {
    const svg = frame("Lines and solve time per GH script component");
    const snap = D.gh[o.snapshot === "last" ? D.gh.length - 1 : num(o.snapshot)] || D.gh[D.gh.length - 1];
    const comps = [...snap.components].sort((a, b) => a.groups.localeCompare(b.groups) || a.name.localeCompare(b.name));
    const top = 110, rh = (H - top - 40) / comps.length, L1 = 520, w1 = 420, L2 = 1060, w2 = 400;
    const maxL = Math.max(...comps.map(c => num(c.lines))), maxS = Math.max(...comps.map(c => num(c.solve_ms)));
    svg.append(TT(40, 50, `${ghShort(snap)} (${snap.file}): ${comps.length} script components`, {fill: INK}),
               T(L1, top - 24, "lines (dark = code, light = comments)", {fill: INK}), T(L2, top - 24, "solve time in the last solve [ms]", {fill: INK}));
    comps.forEach((c, i) => {
        const ry = top + i * rh, bh = Math.min(22, rh * 0.6), code = num(c.code_lines), comm = num(c.comment_lines);
        svg.append(T(40, ry + bh / 2 + 5, c.groups.slice(0, 2), {fill: INK2}), T(80, ry + bh / 2 + 5, c.name, {fill: INK}));
        svg.append(S("rect", {x: L1, y: ry, width: w1 * code / maxL, height: bh, fill: o.code}),
                   S("rect", {x: L1 + w1 * code / maxL + 2, y: ry, width: w1 * comm / maxL, height: bh, fill: o.comments}),
                   T(L1 + w1 * num(c.lines) / maxL + 10, ry + bh / 2 + 5, c.lines, {"font-size": SIZE - 2}));
        svg.append(S("rect", {x: L2, y: ry, width: w2 * num(c.solve_ms) / maxS, height: bh, fill: o.solve}),
                   T(L2 + w2 * num(c.solve_ms) / maxS + 10, ry + bh / 2 + 5, num(c.solve_ms).toLocaleString("en"), {"font-size": SIZE - 2}));
    });
    svg.append(TN(W - 40, H - 14, "Solve times depend on what triggered the solve: compare like with like.", {"text-anchor": "end", "font-size": SIZE - 3}));
    return svg;
}

// 12. A4 Pipeline: GH groups -> job file -> Python -> robot, block heights by lines (one scale for all code)
function drawA4(D, o) {
    const svg = frame("The pipeline, sized by lines of code");
    const snap = D.gh[D.gh.length - 1], groups = {};
    for (const c of snap.components) groups[c.groups.slice(0, 2)] = (groups[c.groups.slice(0, 2)] || 0) + num(c.lines);
    const files = (D.codeTree.length ? D.codeTree.filter(r => r.kind === "file") : []).map(r => ({name: r.file, lines: num(r.lines), part: r.part}));
    const job = D.jobs[D.jobs.length - 1], run = [...D.runs].filter(r => r.where === "real").pop();
    const total = Object.values(groups).reduce((a, b) => a + b, 0) + files.reduce((a, f) => a + f.lines, 0);
    const scale = (H - 220) / Math.max(Object.values(groups).reduce((a, b) => a + b, 0), files.reduce((a, f) => a + f.lines, 0));
    const column = (x, w, blocks, colour) => {
        let y = 110;
        return blocks.map(([name, lines, note]) => {
            const h = Math.max(3, lines * scale);
            svg.append(S("rect", {x, y, width: w, height: h - 3, fill: colour}, S("title", {}, `${name}: ${lines} lines`)));
            if (h > 14) svg.append(T(x + w + 10, y + Math.min(h / 2, 12) + 4, `${name}  ${lines}${note || ""}`, {"font-size": SIZE - 2, fill: INK}));
            const out = [y, y + h - 3];
            y += h;
            return out;
        });
    };
    const g = column(80, 60, Object.entries(groups).sort().map(([k, v]) => [`GH group ${k}`, v]), o.gh);
    const p = column(860, 60, files.map(f => [f.name, f.lines, ` (${f.part})`]), o.python);
    // the job file and the robot run as boxes with their numbers
    const box = (x, y, w, h, lines) => {
        svg.append(S("rect", {x, y, width: w, height: h, fill: "none", stroke: INK, "stroke-width": 1.2}));
        lines.forEach((l, k) => svg.append(T(x + 14, y + 28 + k * 22, l, {fill: k ? INK2 : INK, "font-size": SIZE - (k ? 2 : 0)})));
    };
    const jy = 300, ry = 300;
    box(470, jy, 290, 130, [`job file: ${job.source}.json`, `${job.operations.length} operations`, `commit ${job.commit}, ${dayLabel(job.day)}`, "compas Data (to_dict / from_dict)"]);
    box(1300, ry, 260, 130, ["robot (RRC on the PoWa)", run ? `last real run ${run.run.slice(0, 8)}` : "", run ? `${run.moves} moves, ${run.actual_min} min` : "", run ? `${run.actual_vs_planned}× planned` : ""]);
    // flows: every GH group into the job file, the job file into the Python, the Python into the robot
    const flow = (x0, [a0, a1], x1, [b0, b1]) => svg.append(S("path", {d: `M${x0},${a0} C${(x0 + x1) / 2},${a0} ${(x0 + x1) / 2},${b0} ${x1},${b0} L${x1},${b1} C${(x0 + x1) / 2},${b1} ${(x0 + x1) / 2},${a1} ${x0},${a1} Z`, fill: o.flow, "fill-opacity": 0.35}));
    const gTot = g[g.length - 1][1] - g[0][0];
    let acc = jy + 10;
    g.forEach(([a, b]) => { const share = (b - a) / gTot * 110; flow(140, [a, b], 470, [acc, acc + share]); acc += share; });
    acc = jy + 10;
    const pTot = p[p.length - 1][1] - p[0][0];
    p.forEach(([a, b]) => { const share = (b - a) / pTot * 110; flow(760, [acc, acc + share], 860, [a, b]); acc += share; });
    flow(920, [p[0][0], p[p.length - 1][1]], 1300, [ry + 10, ry + 120]);
    svg.append(TT(80, 80, `Grasshopper: ${snap.file}`, {fill: INK}), TT(860, 80, "Python: sender, motion library, fake robot", {fill: INK}));
    svg.append(TN(W - 40, H - 20, `${total.toLocaleString("en")} lines in all; GH from the ${dayLabel(snap.day)} snapshot, Python today`, {"text-anchor": "end", "font-size": SIZE - 2}));
    return svg;
}

// 13. B2 File succession: when each key file changed (one row per file, a dot per day sized by commits)
function drawB2(D, o) {
    const svg = frame("When each key file changed");
    const days = dayRange(D.commits[0].day, D.lastDay), L = 330, R = 60, col = (W - L - R) / days.length;
    const x = d => L + (days.indexOf(d) + 0.5) * col, top = 90, rh = (H - top - 60) / KEY_FILES.length;
    days.forEach((d, i) => svg.append(T(x(d), top - 30, dayLabel(d, i === 0 || d.endsWith("-01")), {"text-anchor": "middle"})));
    KEY_FILES.forEach(([area, name], k) => {
        const ry = top + k * rh, rows = D.activity.filter(r => r.path.split("/").pop() === name), per = countBy(rows, r => r.day);
        const ds = Object.keys(per).sort(), colour = o[`area_${area}`];
        svg.append(T(L - 16, ry + 5, name, {"text-anchor": "end", fill: INK}));
        if (!ds.length) return;
        svg.append(S("line", {x1: x(ds[0]), x2: x(ds[ds.length - 1]), y1: ry, y2: ry, stroke: colour, "stroke-width": 2, "stroke-opacity": 0.5}));
        for (const d of ds) svg.append(S("circle", {cx: x(d), cy: ry, r: 3 + Math.sqrt(per[d]) * 2.5, fill: colour}, S("title", {}, `${name}, ${dayLabel(d)}: ${per[d]} commits`)));
    });
    legend(svg, ["gh", "python", "data", "docs"].map(a => [o[`area_${a}`], a]), L, 30);
    svg.append(TN(W - R, 30, "dot area = commits that changed the file that day (any folder)", {"text-anchor": "end", "font-size": SIZE - 2}));
    return svg;
}

// 14. B3 Code churn per day: lines added (up) and removed (down), by area
function drawB3(D, o) {
    const svg = frame("Lines added and removed per day, by area");
    // moves (same name and size removed in one place, added in another, one commit) and copied-in folders can be left out
    const rows = D.activity.filter(r => r.binary === "no" && !(o.copied && COPIED.test(r.folder)));
    const moved = new Set();
    if (o.moves) for (const [, list] of Object.entries(Object.groupBy ? Object.groupBy(rows, r => r.commit) : rows.reduce((g, r) => ((g[r.commit] = g[r.commit] || []).push(r), g), {}))) {
        for (const a of list) for (const b of list)
            if (a !== b && a.path.split("/").pop() === b.path.split("/").pop() && a.added === b.removed && a.removed === "0" && b.added === "0") { moved.add(a); moved.add(b); }
    }
    const keep = rows.filter(r => !moved.has(r)), areas = ["python", "docs", ...(o.data ? ["data"] : [])];
    const days = [...new Set(D.activity.map(r => r.day))].sort();
    const add = {}, rem = {};
    for (const r of keep) if (areas.includes(r.area)) {
        (add[r.day] = add[r.day] || {})[r.area] = ((add[r.day] || {})[r.area] || 0) + num(r.added);
        (rem[r.day] = rem[r.day] || {})[r.area] = ((rem[r.day] || {})[r.area] || 0) + num(r.removed);
    }
    const sum = v => Object.values(v || {}).reduce((a, b) => a + b, 0);
    const max = Math.max(...days.map(d => Math.max(sum(add[d]), sum(rem[d]))));
    const t = niceTicks(max, 3), L = 120, R = 60, mid = H / 2 + 10, y = linear(0, t[t.length - 1], 0, (H - 200) / 2);
    for (const v of t) {
        svg.append(S("line", {x1: L, x2: W - R, y1: mid - y(v), y2: mid - y(v), stroke: v ? RULE : INK2}), T(L - 14, mid - y(v) + 5, `+${v.toLocaleString("en")}`, {"text-anchor": "end"}));
        if (v) svg.append(S("line", {x1: L, x2: W - R, y1: mid + y(v), y2: mid + y(v), stroke: RULE}), T(L - 14, mid + y(v) + 5, `−${v.toLocaleString("en")}`, {"text-anchor": "end"}));
    }
    const bw = (W - L - R) / days.length;
    days.forEach((d, i) => {
        let up = 0, down = 0;
        for (const a of areas) {
            const p = (add[d] || {})[a] || 0, m = (rem[d] || {})[a] || 0, x0 = L + i * bw + bw * 0.2;
            if (p) svg.append(S("rect", {x: x0, y: mid - y(up + p), width: bw * 0.6, height: Math.max(1, y(p) - 1), fill: o[`area_${a}`]}, S("title", {}, `${dayLabel(d)}: +${p} ${a}`)));
            if (m) svg.append(S("rect", {x: x0, y: mid + y(down) + 1, width: bw * 0.6, height: Math.max(1, y(m) - 1), fill: o[`area_${a}`], "fill-opacity": 0.55}, S("title", {}, `${dayLabel(d)}: −${m} ${a}`)));
            up += p; down += m;
        }
        svg.append(T(L + (i + 0.5) * bw, H - 40, dayLabel(d, i === 0 || d.endsWith("-01")), {"text-anchor": "middle"}));
    });
    svg.append(TT(L - 14, 50, `lines added (up) and removed (down) per day${o.copied ? ", without copied-in folders" : ""}${o.moves ? ", without moved files" : ""}`, {fill: INK}));
    legend(svg, areas.map(a => [o[`area_${a}`], a]), W - 420, 50);
    return svg;
}

// 15. B4 Parameter drift: GH inputs across snapshots; changed values highlighted
function drawB4(D, o) {
    const svg = frame("GH inputs across snapshots");
    const snaps = D.gh.filter(s => s.inputs.length), TYPES = /Slider|ValueList|Toggle|GraphMapper/;
    const names = [...new Set(snaps.flatMap(s => s.inputs.filter(i => TYPES.test(i.type)).map(i => i.name)))];
    const value = (s, n) => { const i = s.inputs.find(x => x.name === n); return i ? String(typeof i.value === "object" ? JSON.stringify(i.value) : i.value) : null; };
    let rows = names.filter(n => snaps.filter(s => value(s, n) !== null).length >= 2);
    if (o.changed) rows = rows.filter(n => snaps.some((s, k) => k && value(s, n) !== null && value(snaps[k - 1], n) !== null && value(s, n) !== value(snaps[k - 1], n)));
    rows = rows.slice(0, 40);
    const top = 120, rh = Math.min(26, (H - top - 30) / Math.max(1, rows.length)), L = 420, cw = (W - L - 40) / snaps.length;
    snaps.forEach((s, k) => svg.append(T(L + k * cw + 8, top - 30, ghShort(s), {fill: INK})));
    rows.forEach((n, r) => {
        const ry = top + r * rh;
        svg.append(T(L - 14, ry + rh / 2 + 4, n.length > 46 ? n.slice(0, 45) + "…" : n, {"text-anchor": "end", fill: INK, "font-size": SIZE - 3}));
        snaps.forEach((s, k) => {
            const v = value(s, n), prev = k ? value(snaps[k - 1], n) : null;
            if (v === null) return;
            const changed = prev !== null && v !== prev;
            svg.append(S("rect", {x: L + k * cw + 2, y: ry + 1, width: cw - 4, height: rh - 3, fill: changed ? o.changedColour : "#f2f2f2"}),
                       T(L + k * cw + 8, ry + rh / 2 + 4, v.length > 26 ? v.slice(0, 25) + "…" : v, {fill: changed ? SURFACE : INK2, "font-size": SIZE - 4}));
        });
    });
    svg.append(TT(40, 50, `${rows.length} inputs ${o.changed ? "that changed between snapshots" : "found in two or more snapshots"} (sliders, value lists, toggles, graphs)`, {fill: INK}));
    return svg;
}

// 16. C2 Depth and tilt per stamp, per stamp job version (markers = head shapes)
function headMark(shape, cx, cy, r, fill) {
    // a small hexagon, rhombus or triangle
    const pts = {hexagon: [0, 60, 120, 180, 240, 300].map(a => polar(r, a + 30)), rhombus: [[0, -r], [r * 0.62, 0], [0, r], [-r * 0.62, 0]],
                 triangle: [-90, 30, 150].map(a => polar(r * 1.15, a))}[shape];
    return S("polygon", {points: pts.map(([px, py]) => `${cx + px},${cy + py}`).join(" "), fill, stroke: SURFACE, "stroke-width": 0.8});
}

function drawC2(D, o) {
    const svg = frame("Depth and tilt per stamp, per job version");
    const jobs = stampJobs(D).filter(j => !j.file.includes("stamps_1") && !j.file.includes("stamps_2"));
    const top = 110, rh = (H - top - 70) / jobs.length, panels = [["depth", "depth [mm]", 0, 35, 330], ["tilt", "tilt [deg]", -35, 35, 980]];
    jobs.forEach((j, k) => svg.append(T(40, top + k * rh + rh / 2 + 5, `${dayLabel(j.day)} ${j.time}  ${j.operations.length}`, {fill: INK}),
                                      T(40, top + k * rh + rh / 2 + 22, j.commit, {"font-size": SIZE - 3})));
    for (const [key, name, lo, hi, x0] of panels) {
        const x = linear(lo, hi, x0, x0 + 560);
        for (let v = lo; v <= hi; v += key === "depth" ? 5 : 10) {
            svg.append(S("line", {x1: x(v), x2: x(v), y1: top - 10, y2: H - 60, stroke: v === 0 ? INK2 : RULE}), T(x(v), H - 36, v, {"text-anchor": "middle"}));
        }
        svg.append(T(x0, top - 30, name, {fill: INK}));
        jobs.forEach((j, k) => j.operations.forEach((op, i) => {
            const p = op.params || {};
            if (!p.stamp_shape) return;
            const jitter = ((i * 37) % 23) / 23 - 0.5;
            svg.append(headMark(p.stamp_shape, x(Math.max(lo, Math.min(hi, p[key] || 0))), top + k * rh + rh / 2 + jitter * rh * 0.6, 5, o[`head_${p.stamp_shape}`]));
        }));
    }
    legend(svg, HEADS.map(h => [o[`head_${h}`], h]), 1100, 50);
    return svg;
}

// 17. C3 Stamp route: the order the robot presses one job, with the head changes
function drawC3(D, o) {
    const svg = frame("Stamp route of one job");
    const jobs = stampJobs(D), job = jobs[o.job === "last" ? jobs.length - 1 : num(o.job)] || jobs[jobs.length - 1];
    const s = Math.min((W - 360) / BOX.y, (H - 80) / BOX.x), ox = 40, oy = 40;
    const to = (bx, by) => [ox + (BOX.y - by) * s, oy + (BOX.x - bx) * s];
    svg.append(S("rect", {x: ox, y: oy, width: BOX.y * s, height: BOX.x * s, fill: "none", stroke: INK2}));
    const side = job.side || SIDE, panel = C1_PANELS.find(c => job.file.startsWith(c.file)), turns = (panel && panel.turns) || TURNS;
    const ops = job.operations.filter(op => op.params && op.params.stamp_shape);
    for (const op of ops) svg.append(S("polygon", {points: stampOutline(op, side, turns).map(([px, py]) => to(px, py).join(",")).join(" "), fill: "#f2f2f2", stroke: INK3, "stroke-width": 0.6}));
    svg.append(S("polyline", {points: ops.map(op => to(op.frame[0][0], op.frame[0][1]).join(",")).join(" "), fill: "none", stroke: o.route, "stroke-width": 1.6, "stroke-linejoin": "round"}));
    ops.forEach((op, i) => {
        const [cx, cy] = to(op.frame[0][0], op.frame[0][1]), first = i === 0 || op.params.stamp_shape !== ops[i - 1].params.stamp_shape;
        svg.append(S("circle", {cx, cy, r: first ? 9 : 3, fill: first ? o.change : o.route}, S("title", {}, `${i + 1}: ${op.params.stamp_shape}`)));
        if (first) svg.append(TH(cx + 12, cy - 10, `#${i + 1}: ${i ? "head change → " : "start, "}${op.params.stamp_shape}`, {fill: INK}));
    });
    const kx = ox + BOX.y * s + 40;
    svg.append(TT(kx, 70, `${dayLabel(job.day)} ${job.time}, ${job.commit}`, {fill: INK}), T(kx, 94, `${ops.length} stamps in order`),
               T(kx, 118, `${new Set(ops.map(op => op.params.stamp_shape)).size - 1} head changes`), TN(kx, 142, "robot side at the bottom", {"font-size": SIZE - 2}));
    return svg;
}

// 18. C4 Head mix per stamp job version: stacked horizontal bars
function drawC4(D, o) {
    const svg = frame("Head mix per job version");
    const jobs = stampJobs(D), top = 110, rh = (H - top - 60) / jobs.length, L = 330;
    const max = Math.max(...jobs.map(j => j.operations.length)), x = v => (W - L - 80) * v / max;
    jobs.forEach((j, k) => {
        const ry = top + k * rh, count = countBy(j.operations.filter(op => op.params && op.params.stamp_shape), op => op.params.stamp_shape);
        svg.append(T(L - 16, ry + rh * 0.4 + 5, `${dayLabel(j.day)} ${j.time}  ${j.source}`, {"text-anchor": "end", fill: INK}));
        let acc = 0;
        for (const h of HEADS) {
            const n = count[h] || 0;
            if (!n) continue;
            svg.append(S("rect", {x: L + x(acc), y: ry, width: x(n) - 2, height: rh * 0.8, fill: o[`head_${h}`]}, S("title", {}, `${n} ${h}`)));
            if (x(n) > 30) svg.append(T(L + x(acc) + 6, ry + rh * 0.4 + 5, n, {fill: SURFACE, "font-size": SIZE - 2}));
            acc += n;
        }
        svg.append(T(L + x(acc) + 8, ry + rh * 0.4 + 5, acc, {fill: INK}));
    });
    legend(svg, HEADS.map(h => [o[`head_${h}`], h]), L, 60);
    return svg;
}

// 19. D2 Seconds per stamp by head, per day (real full jobs; head from the job version of that day)
function drawD2(D, o) {
    const svg = frame("Seconds per stamp by head");
    const rows = [];
    // real runs in the sand only (tests in the air have their lowest target above the wall top)
    for (const r of D.runs.filter(r => r.where === "real" && RUN_JOB[r.day] && num(r.lowest_z) < 0)) {
        const job = runJob(D, r);
        if (!job) continue;
        for (const op of D.runOps.filter(x => x.run === r.run && x.type === "Press")) {
            const jop = job.operations[num(op.operation) - 1];
            if (jop && jop.params.stamp_shape) rows.push({day: r.day, head: jop.params.stamp_shape, s: num(op.actual_s)});
        }
    }
    const days = [...new Set(rows.map(r => r.day))].sort(), groups = days.flatMap(d => HEADS.map(h => [d, h])).filter(([d, h]) => rows.some(r => r.day === d && r.head === h));
    // without labels the plot takes the whole frame (the copy table holds what the labels said)
    const labels = o.labels !== false, top = labels ? 90 : 40, bottom = labels ? H - 60 : H - 40;
    const rh = (bottom - top - (labels ? 10 : 0)) / groups.length, ticks = niceTicks(Math.max(...rows.map(r => r.s)), 6), xmax = ticks[ticks.length - 1];
    const x = linear(0, xmax, labels ? 330 : 40, labels ? W - 240 : W - 40);
    for (const v of ticks) svg.append(S("line", {x1: x(v), x2: x(v), y1: top - (labels ? 10 : 0), y2: bottom, stroke: o.grid || RULE}), T(x(v), H - 36, `${v} s`, {"text-anchor": "middle"}));
    groups.forEach(([d, h], k) => {
        const ry = top + k * rh + rh / 2, vals = rows.filter(r => r.day === d && r.head === h).map(r => r.s).sort((a, b) => a - b);
        const med = vals[Math.floor(vals.length / 2)];
        if (k === 0 || groups[k - 1][0] !== d) svg.append(T(40, ry + 5, dayLabel(d), {fill: INK}));
        svg.append(T(310, ry + 5, h, {"text-anchor": "end"}));
        vals.forEach((v, i) => svg.append(S("circle", {cx: x(v), cy: ry + ((i * 37) % 17 / 17 - 0.5) * rh * 0.5, r: 2.6, fill: o[`head_${h}`], "fill-opacity": 0.6})));
        svg.append(S("line", {x1: x(med), x2: x(med), y1: ry - rh * 0.4, y2: ry + rh * 0.4, stroke: INK, "stroke-width": 2.5}),
                   TH(W - 220, ry + 5, `median ${med.toFixed(1)} s (${vals.length})`, {fill: INK, "font-size": SIZE - 2}));
    });
    // title bold, explanation as an italic comment beside it
    svg.append(TT(40, 50, "Seconds per stamp on the real robot"),
               TN(345, 50, "runs in the sand; one dot per press, line = median (press speed and hover height differ by day)"));
    if (!labels) {
        // labels off: no text at all; the rows get the grid colour as separators instead
        svg.querySelectorAll("text").forEach(t => t.remove());
        for (let k = 0; k <= groups.length; k++) svg.append(S("line", {x1: x(0), x2: x(xmax), y1: top + k * rh, y2: top + k * rh, stroke: o.grid || RULE}));
    }
    return svg;
}

// 20. D3 Per day on the robot: minutes of runs (real, RobotStudio) and stamps per minute
function drawD3(D, o) {
    const svg = frame("Minutes on the robot and stamps per minute, per day");
    const days = [...new Set(D.runs.map(r => r.day))].sort();
    const values = {};
    for (const r of D.runs) { values[r.day] = values[r.day] || {}; values[r.day][r.where] = (values[r.day][r.where] || 0) + num(r.actual_min); }
    const {x, y, totals} = stackedBars(svg, days, values, ["real", "robotstudio"], k => (k === "real" ? o.real : o.studio), [110, 90, 60, 450], d => dayLabel(d));
    totals.forEach((t, i) => svg.append(T(x(i), y(t) - 8, t.toFixed(0), {"text-anchor": "middle", fill: INK})));
    svg.append(TT(96, 60, "minutes of robot runs per day", {fill: INK}));
    legend(svg, [[o.real, "real robot"], [o.studio, "RobotStudio"]], 600, 60);
    // stamps per minute: real Press operations over their own minutes
    const rate = days.map(d => {
        const inSand = new Set(D.runs.filter(r => num(r.lowest_z) < 0).map(r => r.run));
        const ops = D.runOps.filter(r => r.day === d && r.where === "real" && r.type === "Press" && inSand.has(r.run));
        return ops.length ? ops.length / (ops.reduce((s, r) => s + num(r.actual_s), 0) / 60) : null;
    });
    const t = niceTicks(Math.max(...rate.filter(v => v !== null)), 3), ry = linear(0, t[t.length - 1], H - 70, 560);
    grid(svg, t, ry, 110, 60, v => v.toFixed(1));
    const pts = days.map((d, i) => [x(i), rate[i]]).filter(p => p[1] !== null);
    svg.append(S("polyline", {points: pts.map(([px, v]) => `${px},${ry(v)}`).join(" "), fill: "none", stroke: o.rate, "stroke-width": 2.5}));
    pts.forEach(([px, v]) => svg.append(S("circle", {cx: px, cy: ry(v), r: 5, fill: o.rate, stroke: SURFACE, "stroke-width": 2}), TH(px, ry(v) - 12, v.toFixed(1), {"text-anchor": "middle", fill: INK})));
    svg.append(TT(96, 530, "stamps per minute on the real robot, runs in the sand (press operations / their minutes)", {fill: INK}));
    return svg;
}

// 21. D4 Time ratio per operation of one run, coloured by head
function drawD4(D, o) {
    const svg = frame("Actual / planned time per operation of one run");
    const full = D.runs.filter(RUN_FILTER.full).sort((a, b) => a.run.localeCompare(b.run));
    const run = full.find(r => r.run === o.run) || full.filter(r => r.day === "2026-12-14")[0] || full[full.length - 1];
    const ops = D.runOps.filter(r => r.run === run.run), job = runJob(D, run);
    const L = 110, R = 60, x = linear(1, ops.length, L + 10, W - R - 10), y = linear(0.5, 2, H - 90, 90);
    grid(svg, [0.5, 1, 1.5, 2], y, L, R, v => `${v.toFixed(1)}×`);
    const shape = op => job && job.operations[num(op.operation) - 1] ? job.operations[num(op.operation) - 1].params.stamp_shape : null;
    ops.forEach((op, i) => { if (i && shape(op) !== shape(ops[i - 1])) svg.append(S("line", {x1: x(num(op.operation)) - 3, x2: x(num(op.operation)) - 3, y1: 80, y2: H - 90, stroke: INK3, "stroke-dasharray": "5 4"}), TH(x(num(op.operation)), 80, `head change → ${shape(op)}`, {fill: INK})); });
    svg.append(S("polyline", {points: ops.map(op => `${x(num(op.operation))},${y(Math.min(2, num(op.actual_vs_planned)))}`).join(" "), fill: "none", stroke: INK3, "stroke-width": 1.2}));
    ops.forEach(op => svg.append(S("circle", {cx: x(num(op.operation)), cy: y(Math.min(2, num(op.actual_vs_planned))), r: 4, fill: o[`head_${shape(op)}`] || INK2},
        S("title", {}, `operation ${op.operation} (${shape(op)}): ${op.planned_s} s planned, ${op.actual_s} s actual`))));
    svg.append(TT(96, 50, `${run.run} (${run.where}): ${ops.length} operations, ${run.actual_vs_planned}× overall`, {fill: INK}), T(W - R, H - 50, "operation", {"text-anchor": "end"}));
    legend(svg, HEADS.map(h => [o[`head_${h}`], h]), W - 420, 50);
    return svg;
}

// 22. E1 One stamp unpacked: its targets in side view, with distances, speeds and times
function drawE1(D, o) {
    const svg = frame("One stamp: targets, speeds and time");
    const job = D.jobs.find(j => j.file.includes("e405dbd")) || D.jobs[D.jobs.length - 1];
    const i = Math.max(1, Math.min(job.operations.length, num(o.op) || 1)), op = job.operations[i - 1], p = op.params;
    const sand = op.frame[0][2], hover = sand + (p.hover_height || 8), work = sand - p.depth, travel = op.travel_z, press = op.speed;
    const tv = (D.settings.length ? num(D.settings[D.settings.length - 1].settings.travel_speed) : 150);
    const y = linear(-80, 170, H - 80, 80), xs = [250, 520, 800, 1080, 1350];
    const pts = [[xs[0], travel], [xs[1], hover], [xs[2], work], [xs[3], hover], [xs[4], travel]];
    // the sand, the box floor and the wall top
    svg.append(S("rect", {x: 150, y: y(sand), width: 1300, height: y(-73) - y(sand), fill: "#eeeeee"}),
               S("line", {x1: 150, x2: 1450, y1: y(-73), y2: y(-73), stroke: INK2, "stroke-width": 2}), S("line", {x1: 150, x2: 1450, y1: y(0), y2: y(0), stroke: RULE}));
    for (const [v, name] of [[travel, `travel Z ${travel.toFixed(1)}`], [hover, `hover: sand + ${p.hover_height || 8}`], [0, "wall top 0"], [sand, `sand Z ${sand}`], [work, `depth ${p.depth.toFixed(1)} mm`], [-73, "floor −73"]])
        svg.append(T(140, y(v) + 5, name, {"text-anchor": "end", "font-size": SIZE - 2}));
    // legs with distance, speed and the time it implies (distance / speed, without acceleration)
    const legs = [[0, 1, tv, "travel speed"], [1, 2, press, "press speed"], [2, 3, press, "press speed"], [3, 4, tv, "travel speed"]];
    let total = 0;
    legs.forEach(([a, b, v, name]) => {
        const dist = Math.abs(pts[a][1] - pts[b][1]), t = dist / v;
        total += t;
        svg.append(S("line", {x1: pts[a][0], y1: y(pts[a][1]), x2: pts[b][0], y2: y(pts[b][1]), stroke: name === "press speed" ? o.press : o.travel, "stroke-width": 3}));
        svg.append(TH((pts[a][0] + pts[b][0]) / 2 + 10, (y(pts[a][1]) + y(pts[b][1])) / 2, `${dist.toFixed(0)} mm at ${v} mm/s = ${t.toFixed(1)} s`, {fill: INK, "font-size": SIZE - 1}));
    });
    pts.forEach(([px, pz], k) => svg.append(S("circle", {cx: px, cy: y(pz), r: 7, fill: SURFACE, stroke: INK, "stroke-width": 2}),
                                            TH(px, y(pz) - 14, ["travel", "hover", "press", "hover", "travel"][k], {"text-anchor": "middle", fill: INK})));
    // the planned time of this operation (sender, includes the travel from the last stamp) and what the robot took
    const plan = D.jobPlans.filter(j => j.job === "out_stamping_gradient" && j.day === "2026-12-14").pop();
    const run = D.runs.filter(r => r.day === "2026-12-14" && num(r.operations) === job.operations.length && r.where === "real")[0];
    const act = run ? D.runOps.find(r => r.run === run.run && num(r.operation) === i) : null;
    svg.append(TT(40, 44, `stamp ${i} of ${job.operations.length}: ${p.stamp_shape}, depth ${p.depth.toFixed(1)} mm, tilt ${p.tilt.toFixed(1)}° (job ${job.commit}, ${dayLabel(job.day)})`, {fill: INK}));
    svg.append(T(W - 60, 44, `these legs: ${total.toFixed(1)} s` + (plan ? ` · sender's plan: ${plan.operations[i - 1].planned_s} s` : "") + (act ? ` · robot: ${act.actual_s} s` : ""), {"text-anchor": "end", fill: INK}));
    svg.append(TN(W - 60, H - 30, "Side view, not to scale in x. The plan and the robot time include the travel from the previous stamp.", {"text-anchor": "end", "font-size": SIZE - 3}));
    return svg;
}

// 23. Register the figures with their options
const BOX_DEPTH = 73;   // box depth [mm] (settings.json box.depth)
const headOptions = () => HEADS.map((h, k) => ({key: `head_${h}`, label: h, type: "color", default: PALETTE[k]}));
Object.assign(DRAW, {
    R1: {draw: drawR1, options: [...PLACES.map((p, k) => ({key: `place_${p.replace(" ", "_")}`, label: PLACE_NAMES[p], type: "color", default: ["#cfcfcf", "#8c8c8c", "#4d4d4d", "#257de0", "#f47230", "#e9e9e9"][k]})),
                                 {key: "untested", label: "Show not tested / comparisons", type: "toggle", default: true}]},
    R2: {draw: drawR2, options: [{key: "pass", label: "Yes", type: "color", default: INK}, {key: "fail", label: "No", type: "color", default: "#ec4647"}]},
    R3: {draw: drawR3, options: [{key: "version", label: "Job versions", type: "color", default: "#257de0"}, {key: "run", label: "Runs", type: "color", default: INK2},
                                 {key: "limit", label: "Floor lines", type: "color", default: "#ec4647"}]},
    R4: {draw: drawR4, options: [{key: "closed", label: "Closed", type: "color", default: INK2}, {key: "open", label: "Open", type: "color", default: "#f47230"}]},
    R5: {draw: drawR5, options: [{key: "answered", label: "Answered", type: "color", default: "#257de0"}, {key: "outstanding", label: "Outstanding", type: "color", default: "#d0d0d0"}]},
    R6: {draw: drawR6, options: [{key: "code", label: "Code line", type: "color", default: INK}, {key: "tests", label: "Test bars", type: "color", default: "#257de0"}]},
    F1: {draw: drawF1, options: []},
    A1: {draw: drawA1, options: CODE_GROUPS.map(([name], k) => ({key: `part_${k}`, label: name, type: "color", default: [INK, "#257de0", "#00b894", "#d0d0d0", "#8c8c8c"][k]}))},
    A2: {draw: drawA2, options: [{key: "bars", label: "Snapshots", type: "color", default: "#b5b5b5"}, {key: "latest", label: "Latest", type: "color", default: INK}]},
    A3: {draw: drawA3, options: [{key: "snapshot", label: "Snapshot", type: "select", default: "last", choices: D => ({last: "latest", ...Object.fromEntries(D.gh.map((s, k) => [String(k), ghShort(s)]))})},
                                 {key: "code", label: "Code lines", type: "color", default: INK}, {key: "comments", label: "Comment lines", type: "color", default: "#b5b5b5"},
                                 {key: "solve", label: "Solve time", type: "color", default: "#257de0"}]},
    A4: {draw: drawA4, options: [{key: "gh", label: "GH", type: "color", default: "#257de0"}, {key: "python", label: "Python", type: "color", default: INK}, {key: "flow", label: "Flows", type: "color", default: "#b5b5b5"}]},
    B2: {draw: drawB2, options: ["gh", "python", "data", "docs"].map((a, k) => ({key: `area_${a}`, label: a, type: "color", default: ["#257de0", INK, "#00b894", "#f47230"][k]}))},
    B3: {draw: drawB3, options: [{key: "copied", label: "Leave out copied-in folders", type: "toggle", default: true}, {key: "moves", label: "Leave out moved files", type: "toggle", default: true},
                                 {key: "data", label: "Include data files (job JSON, CSV: very large)", type: "toggle", default: false},
                                 ...["python", "docs", "data"].map((a, k) => ({key: `area_${a}`, label: a, type: "color", default: [INK, "#f47230", "#00b894"][k]}))]},
    B4: {draw: drawB4, options: [{key: "changed", label: "Only inputs that changed", type: "toggle", default: true}, {key: "changedColour", label: "Changed", type: "color", default: "#257de0"}]},
    C2: {draw: drawC2, options: headOptions()},
    C3: {draw: drawC3, options: [{key: "job", label: "Job", type: "select", default: "last", choices: D => ({last: "latest", ...Object.fromEntries(stampJobs(D).map((j, k) => [String(k), `${dayLabel(j.day)} ${j.time} ${j.commit}`]))})},
                                 {key: "route", label: "Route", type: "color", default: INK}, {key: "change", label: "Head change", type: "color", default: "#f47230"}]},
    C4: {draw: drawC4, options: headOptions()},
    D2: {draw: drawD2, options: headOptions()},
    D3: {draw: drawD3, options: [{key: "real", label: "Real robot", type: "color", default: INK}, {key: "studio", label: "RobotStudio", type: "color", default: "#b5b5b5"},
                                 {key: "rate", label: "Stamps per minute", type: "color", default: "#257de0"}]},
    D4: {draw: drawD4, options: [{key: "run", label: "Run", type: "select", default: "", choices: D => ({"": "first full run of 14 Dec", ...Object.fromEntries(D.runs.filter(RUN_FILTER.full).map(r => [r.run, r.run]))})},
                                 ...headOptions()]},
    E1: {draw: drawE1, options: [{key: "op", label: "Stamp number", type: "select", default: "1", choices: D => Object.fromEntries([1, 2, 14, 15, 30, 60, 100, 129].map(n => [String(n), `stamp ${n}`]))},
                                 {key: "travel", label: "Travel legs", type: "color", default: INK2}, {key: "press", label: "Press legs", type: "color", default: "#257de0"}]},
});
