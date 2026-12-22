// Sandscape data graphics: reads the log and history files, checks what is there and builds one data model (DATA).
// Files are read in this browser only; nothing is sent anywhere. Figures are added in Stage 3.

// 1. The files the page knows, by name (the date in the name is the log day)
const KINDS = [
    {kind: "code_history", re: /^history_code_metrics\.csv$/, label: "Python size per file and day, from Git (1-8 Dec)", where: "log"},
    {kind: "code_metrics", re: /^(\d{4}-\d{2}-\d{2})_code_metrics\.csv$/, label: "Python size per file, per log day", where: "log"},
    {kind: "gh_components", re: /^(\d{4}-\d{2}-\d{2})_(?:(.+)_)?gh_components\.csv$/, label: "GH script components: lines, solve time", where: "log"},
    {kind: "gh_parameters", re: /^(\d{4}-\d{2}-\d{2})_(?:(.+)_)?gh_parameters\.json$/, label: "GH snapshot: canvas counts, every input, result panels", where: "log"},
    {kind: "settings", re: /^(\d{4}-\d{2}-\d{2})_settings\.json$/, label: "settings.json as it was that day", where: "log"},
    {kind: "job_plan", re: /^(\d{4}-\d{2}-\d{2})_job_(.+)\.csv$/, label: "Job plan per operation: moves, path, planned time", where: "log"},
    {kind: "runs_summary", re: /^runs_summary\.csv$/, label: "Robot runs, one row each", where: "log"},
    {kind: "runs_operations", re: /^runs_operations\.csv$/, label: "Robot runs, one row per operation", where: "log"},
    {kind: "job", re: /^(\d{4}-\d{2}-\d{2})_(\d{2})(\d{2})_([0-9a-f]{7,40})_(.+)\.json$/, label: "Job versions from Git", where: "history"},
    {kind: "jobs_index", re: /^jobs_index\.csv$/, label: "Index of the job versions", where: "history"},
    {kind: "git_commits", re: /^git_commits\.csv$/, label: "Commits, one row each", where: "history"},
    {kind: "git_activity", re: /^git_activity\.csv$/, label: "Changed files per commit", where: "history"},
    {kind: "events", re: /^events\.json$/, label: "Milestones and phases (checked by the team)", where: "history"},
    {kind: "tests", re: /^tests\.csv$/, label: "Tests and where they ran (log, session records)", where: "history"},
    {kind: "requests", re: /^requests\.csv$/, label: "Requests to the team (\"To fill in\") and their status", where: "history"},
    {kind: "items", re: /^items\.csv$/, label: "Handover items, open and closed", where: "history"},
    {kind: "replay", re: /^replay\.csv$/, label: "Every job version replayed on the fake robot", where: "history"},
    {kind: "code_tree", re: /^code_tree\.csv$/, label: "Pipeline Python today: files, classes, functions, lines", where: "history"},
    {kind: "deps", re: /^deps\.csv$/, label: "Dependencies of the current setup's scripts", where: "history"},
    {kind: "folder_state", re: /^folder_state\.csv$/, label: "Every file in group_1: folder, class, cleaning state", where: "history"},
    {kind: "fabric_runs", re: /^fabric_runs\.csv$/, label: "Runs with fabric, fixing, sand level (to fill in)", where: "fabrics"},
    {kind: "fabrics", re: /^fabrics\.csv$/, label: "Fabric types and their settings", where: "fabrics"},
];
const WHERE = {log: "data/log/data", fabrics: "data/log/fabrics", history: "presentations/data_graphics"};
const SERVER_DIRS = ["../../data/log/data/", "../../data/log/fabrics/", "./jobs/"];   // folders read by "Load from this server", relative to this page
const SERVER_FILES = ["git_commits.csv", "git_activity.csv", "events.json", "tests.csv", "requests.csv", "items.csv", "replay.csv", "code_tree.csv", "deps.csv", "folder_state.csv"];   // next to this page (its folder shows index.html, not a list)

// 2. The figures and the data each one needs: the final ones in board order, then the tabled ones (kept, closed, not for the final)
const TABLED = [
    ["A1", "Python lines per day, by part", ["code_history", "code_metrics"]], ["A2", "GH file anatomy per snapshot", ["gh_parameters"]],
    ["A3x", "Solve time and lines per GH script component (first version)", ["gh_components"]], ["A4", "Pipeline: GH groups to JSON to sender to robot", ["gh_components", "code_metrics"]],
    ["B2", "File succession", ["git_activity"]], ["B3", "Code churn per day, by area", ["git_activity"]], ["B4", "Parameter drift between GH snapshots", ["gh_parameters"]],
    ["C1", "Plan views of every job in the box", ["job", "jobs_index"]], ["C2", "Depth and tilt per stamp (one image)", ["job"]],
    ["C3", "Stamp route of one job", ["job"]], ["C4", "Head mix per job", ["jobs_index"]], ["D1", "Time per run (one image, two panels)", ["runs_summary"]],
    ["D3", "Minutes on the robot and stamps per minute", ["runs_operations"]], ["D4", "Time ratio per operation of one run", ["runs_operations"]],
    ["E1", "One stamp unpacked", ["job", "job_plan"]], ["R1", "Tests per day by place", ["tests"]], ["R2", "Every job version replayed on today's sender", ["replay"]],
    ["R3", "Lowest target against the floor", ["replay", "runs_summary"]], ["R4", "Handover items closed", ["items"]], ["R5", "Requests to the team", ["requests"]],
    ["R6", "Code size and tests per day", ["code_metrics", "tests"]], ["F1", "Runs by fabric", ["fabric_runs", "fabrics"]],
    ["X2", "Radial timeline rings", ["git_commits", "tests", "runs_summary", "events"]], ["X5", "Alluvial of runs, job versions or tests", ["runs_summary", "replay", "tests", "job"]],
    ["X6", "Chord of files changed together", ["git_activity"]], ["S5x", "Edge bundling as dots and lines (first S5)", ["deps"]]];
const FIGURES = [
    {id: "B1", lens: "Changes", title: "Timeline: commits and pipeline Python lines (phases as optional shades)", needs: ["git_commits", "events", "code_metrics"]},
    {id: "C2a", lens: "Design process", title: "Depth per stamp, per job version", needs: ["job"]},
    {id: "C2b", lens: "Design process", title: "Tilt per stamp, per job version", needs: ["job"]},
    {id: "D1a", lens: "Robot performance", title: "Estimated and actual minutes per run", needs: ["runs_summary"]},
    {id: "D1b", lens: "Robot performance", title: "Actual / planned time per run", needs: ["runs_summary"]},
    {id: "D2", lens: "Robot performance", title: "Seconds per stamp, by head", needs: ["runs_operations"]},
    {id: "D5", lens: "Robot performance", title: "Toolpath per run: travel and pressing, by fabric", needs: ["fabric_runs"]},
    {id: "X4", lens: "Computational bulk", title: "Radial code tree: GH groups and Python, by lines", needs: ["code_tree", "gh_components"]},
    {id: "A3", lens: "Computational bulk", title: "Blocks: lines of code and solve time per GH script component", needs: ["gh_components"]},
    {id: "X1", lens: "Folder state", title: "Alluvial: group_1 folder > rule-based class > cleaning state", needs: ["folder_state"]},
    {id: "X3", lens: "Script dependencies", title: "Chord: scripts of the current setup and what they import, load, run, read, write", needs: ["deps"]},
    {id: "P1", lens: "Data flow", title: "Exploded layers: one stamp job from design to sand", needs: ["job", "runs_summary", "fabric_runs"]},
    {id: "P2", lens: "Data flow", title: "Flowchart: from the GH file to the robot and back into the logs (boxes and arrows)", needs: ["job", "gh_components", "runs_summary"]},
    // companion series: one visual family beside the finals (figures_series.js); companion = the final figure it goes with
    {id: "S2", lens: "Companion to B1", title: "Chord: areas of the project changed together in one commit", needs: ["git_activity"], companion: "B1"},
    {id: "S4a", lens: "Companion to C2a", title: "Chord: stamp heads and the depth of their stamps", needs: ["job"], companion: "C2a"},
    {id: "S7", lens: "Companion to C2a", title: "Small multiples: one stamp network per job version, head mix before → after", needs: ["job"], companion: "C2a"},
    {id: "S4b", lens: "Companion to C2b", title: "Chord: stamp heads and the tilt of their stamps", needs: ["job"], companion: "C2b"},
    {id: "S4c", lens: "Companion to D2", title: "Chord: stamp heads and the seconds per press on the real robot", needs: ["runs_operations", "job"], companion: "D2"},
    {id: "D2r", lens: "Companion to D2", title: "Ridgelines: seconds per stamp through each run, by head", needs: ["runs_operations", "fabric_runs"], companion: "D2"},
    {id: "S3", lens: "Companion to X1", title: "Chord: folders of group_1 and the cleaning state of their files", needs: ["folder_state"], companion: "X1"},
    {id: "S1", lens: "Companion to X3", title: "Chord: parts of the setup and the data flowing between them", needs: ["deps"], companion: "X3"},
    {id: "S5", lens: "Companion to X3", title: "Edge bundling: files of the setup and the links between them, bundled by part", needs: ["deps"], companion: "X3"},
    ...TABLED.map(([id, title, needs]) => ({id, lens: "Tabled", title, needs, tabled: true})),
];

let FILES = new Map();   // name -> {name, kind, match, read()}; a later pick replaces a file of the same name
let DATA = null;         // the data model, also on window.DATA for the console

// DEFINITIONS
function kindOf(name) {
    // the first known pattern that matches the file name
    for (const k of KINDS) {
        const match = name.match(k.re);
        if (match) return {kind: k.kind, match};
    }
    return null;
}

function parseCSV(text) {
    // RFC 4180 CSV (quoted fields, "" inside quotes) -> list of {header: text}; numbers stay text, use num()
    const rows = [];
    let row = [], field = "", quoted = false;
    text = text.replace(/^﻿/, "");
    for (let i = 0; i < text.length; i++) {
        const c = text[i];
        if (quoted) {
            if (c === '"' && text[i + 1] === '"') { field += '"'; i++; }
            else if (c === '"') quoted = false;
            else field += c;
        } else if (c === '"') quoted = true;
        else if (c === ",") { row.push(field); field = ""; }
        else if (c === "\n" || c === "\r") {
            if (c === "\r" && text[i + 1] === "\n") i++;
            row.push(field); rows.push(row); row = []; field = "";
        } else field += c;
    }
    if (field || row.length) { row.push(field); rows.push(row); }
    const head = rows.shift() || [];
    return rows.filter(r => r.length > 1 || r[0]).map(r => Object.fromEntries(head.map((h, k) => [h, r[k] ?? ""])));
}

function num(value) {
    // text -> number, empty or text -> null
    const n = parseFloat(value);
    return Number.isFinite(n) ? n : null;
}

function runDay(run) {
    // run name 20261207_090725_real -> 2026-12-07
    return `${run.slice(0, 4)}-${run.slice(4, 6)}-${run.slice(6, 8)}`;
}

function ghName(label, summary) {
    // GH file of a snapshot: from the snapshot itself, else from the label in the file name
    if (summary && summary.file) return summary.file.split(/[\\/]/).pop();
    return `sand_design${label ? "_" + label : ""}.gh`;
}

function el(tag, attrs = {}, ...children) {
    // small DOM helper: el("td", {class: "num"}, "12")
    const node = document.createElement(tag);
    for (const [k, v] of Object.entries(attrs)) node.setAttribute(k, v);
    for (const c of children) node.append(c);
    return node;
}

// 3. Collect files from a folder pick or from the local server's folder listings
function addFiles(entries) {
    let known = 0;
    for (const e of entries) {
        const k = kindOf(e.name);
        if (!k) continue;
        FILES.set(e.name, {...e, ...k});
        known++;
    }
    return known;
}

async function pickFolder(input) {
    const known = addFiles([...input.files].map(f => ({name: f.name, path: f.webkitRelativePath, read: () => f.text()})));
    input.closest(".pick").classList.toggle("loaded", known > 0);
    await load(`${input.files.length} files picked, ${known} known`);
}

async function loadServer() {
    // python -m http.server lists each folder as links; read the known files from those lists
    const entries = SERVER_FILES.map(name => ({name, path: name, read: () => fetch(name).then(r => {
        if (!r.ok) throw new Error(`not found (${r.status})`);
        return r.text();
    })}));
    for (const dir of SERVER_DIRS) {
        const res = await fetch(dir);
        if (!res.ok) continue;
        const html = await res.text();
        for (const [, href] of html.matchAll(/href="([^"?#]+)"/g)) {
            const name = decodeURIComponent(href.split("/").pop());
            const url = new URL(href, new URL(dir, location.href)).href;
            entries.push({name, path: dir + name, read: () => fetch(url).then(r => r.text())});
        }
    }
    const known = addFiles(entries);
    await load(`${entries.length} files listed by the server, ${known} known`);
}

// 4. Read every known file and build the data model
async function load(message) {
    const status = document.getElementById("status");
    status.className = "";
    status.textContent = `${message}. Reading...`;
    const read = [], failed = [];
    for (const f of FILES.values()) {
        try {
            const text = await f.read();
            read.push({...f, data: f.name.endsWith(".json") ? JSON.parse(text) : parseCSV(text)});
        } catch (err) {
            failed.push(`${f.name}: ${err.message}`);
        }
    }
    DATA = window.DATA = build(read);
    status.textContent = `${message}. ${read.length} files read` + (failed.length ? `, ${failed.length} failed: ${failed.join("; ")}` : ".");
    if (failed.length) status.className = "error";
    renderInventory();
    renderFigures();
}

function build(files) {
    const D = {files, codeMetrics: [], gh: [], settings: [], jobPlans: [], runs: [], runOps: [], jobs: [], jobsIndex: [],
               commits: [], activity: [], events: [], tracks: [], tests: [], requests: [], items: [], replay: [], fabricRuns: [], fabrics: [], codeTree: [], deps: [], folderState: [], lastDay: null};
    const gh = new Map();
    for (const f of files) {
        const m = f.match;
        if (f.kind === "code_history") D.codeMetrics.push(...f.data.map(r => ({...r, source: "git"})));
        if (f.kind === "code_metrics") D.codeMetrics.push(...f.data.map(r => ({...r, day: m[1], source: "log"})));
        if (f.kind === "gh_components" || f.kind === "gh_parameters") {
            // one snapshot per day and GH file, from its two files
            const key = `${m[1]}|${m[2] || ""}`;
            if (!gh.has(key)) gh.set(key, {day: m[1], label: m[2] || "", components: [], summary: null, inputs: [], results: []});
            const s = gh.get(key);
            if (f.kind === "gh_components") s.components = f.data;
            else Object.assign(s, {summary: f.data.summary, inputs: f.data.inputs || [], results: f.data.results || []});
        }
        if (f.kind === "settings") D.settings.push({day: m[1], settings: f.data});
        if (f.kind === "job_plan") D.jobPlans.push({day: m[1], job: m[2], operations: f.data});
        if (f.kind === "runs_summary") D.runs = f.data.map(r => ({...r, day: runDay(r.run)}));
        if (f.kind === "runs_operations") D.runOps = f.data.map(r => ({...r, day: runDay(r.run)}));
        if (f.kind === "job") {
            const ops = Array.isArray(f.data) ? f.data : f.data.operations || [];
            const fabric = Array.isArray(f.data) ? null : f.data.fabric_stamp;
            D.jobs.push({file: f.name, day: m[1], time: `${m[2]}:${m[3]}`, commit: m[4], source: m[5], operations: ops,
                         side: fabric && typeof fabric === "object" ? num(fabric.triangle_side_mm) : null});
        }
        if (f.kind === "jobs_index") D.jobsIndex = f.data;
        if (f.kind === "git_commits") D.commits = f.data;
        if (f.kind === "git_activity") D.activity = f.data;
        if (f.kind === "events") { D.events = f.data.events || []; D.tracks = f.data.tracks || []; }
        if (["tests", "requests", "items", "replay", "fabrics"].includes(f.kind)) D[f.kind] = f.data;
        if (f.kind === "code_tree") D.codeTree = f.data;
        if (f.kind === "deps") D.deps = f.data;
        if (f.kind === "folder_state") D.folderState = f.data;
        if (f.kind === "fabric_runs") D.fabricRuns = f.data;
    }
    D.gh = [...gh.values()].map(s => ({...s, file: ghName(s.label, s.summary)})).sort((a, b) => a.day.localeCompare(b.day));
    D.jobs.sort((a, b) => (a.day + a.time).localeCompare(b.day + b.time));
    D.codeMetrics.sort((a, b) => a.day.localeCompare(b.day));

    // the last day anything happened: phases without an end run up to it (open end)
    const days = [...D.commits.map(r => r.day), ...D.runs.map(r => r.day), ...D.gh.map(s => s.day), ...D.jobs.map(j => j.day),
                  ...D.codeMetrics.map(r => r.day), ...D.events.map(e => e.date), ...D.settings.map(s => s.day)].filter(Boolean);
    D.lastDay = days.length ? days.reduce((a, b) => (a > b ? a : b)) : null;
    D.tracks = D.tracks.map(t => ({...t, open: t.end == null, end: t.end ?? D.lastDay}));
    return D;
}

// 5. What was found: headline numbers and one row per file kind
function renderInventory() {
    const counts = {};
    for (const f of DATA.files) counts[f.kind] = (counts[f.kind] || []).concat(f.match[1] && /^\d{4}-/.test(f.match[1]) ? [f.match[1]] : []);
    document.getElementById("last-day").textContent = DATA.lastDay ? `data up to ${DATA.lastDay}` : "no data";

    const real = DATA.runs.filter(r => r.where === "real");
    const headline = [
        [DATA.commits.length, "commits"], [DATA.runs.length, `robot runs (${real.length} real)`],
        [DATA.jobs.length, "job versions"], [DATA.gh.length, "GH snapshots"], [DATA.events.length, "milestones"],
    ];
    document.getElementById("headline").replaceChildren(...headline.map(([n, t]) => el("div", {}, el("b", {}, String(n)), el("span", {}, t))));

    const table = document.getElementById("inventory");
    table.replaceChildren(el("tr", {}, el("th", {}, "Data"), el("th", {}, "Folder"), el("th", {}, "Files"), el("th", {}, "Days")));
    for (const k of KINDS) {
        const found = counts[k.kind];
        const days = found && found.length ? [...new Set(found)].sort() : [];
        table.append(el("tr", {class: found ? "" : "missing"},
            el("td", {class: found ? "ok" : "missing"}, k.label),
            el("td", {}, WHERE[k.where]),
            el("td", {class: "num"}, found ? String(DATA.files.filter(f => f.kind === k.kind).length) : "0"),
            el("td", {}, days.length ? (days.length > 1 ? `${days[0]} to ${days[days.length - 1]} (${days.length})` : days[0]) : "")));
    }
}

// 6. Figure cards: drawn when the data is complete and the figure exists (figures.js), else what is missing
function renderFigures() {
    const have = new Set(DATA ? DATA.files.map(f => f.kind) : []);
    const card = fig => {
        const missing = fig.needs.filter(k => !have.has(k));
        const state = missing.length === 0 ? "ok" : missing.length < fig.needs.length ? "partial" : "missing";
        const c = el("div", {class: "figure", id: `fig-${fig.id}`, "data-state": state});
        const spec = typeof DRAW !== "undefined" && DRAW[fig.id];
        if (state === "ok" && spec && !fig.tabled) drawCard(c, fig, spec);
        else c.append(el("h3", {class: state}, `${fig.id}  ${fig.title}`), el("div", {class: "lens"}, fig.lens),
                      el("div", {class: "needs"}, missing.length ? `missing: ${missing.join(", ")}` : spec ? "" : "data complete, figure not built yet"));
        return [c, Boolean(state === "ok" && spec)];
    };
    document.getElementById("figure-list").replaceChildren(...FIGURES.filter(f => !f.tabled && !f.companion).map(f => card(f)[0]));
    document.getElementById("companion-list").replaceChildren(...FIGURES.filter(f => f.companion).map(f => card(f)[0]));
    // tabled figures: drawn once, when the section is opened (keeps the page fast)
    const tabled = FIGURES.filter(f => f.tabled).map(f => [f, ...card(f)]);
    document.getElementById("tabled-list").replaceChildren(...tabled.map(t => t[1]));
    const details = document.getElementById("tabled");
    details.ontoggle = () => {
        if (details.open) for (const [fig, c, ready] of tabled) if (ready && !c.classList.contains("drawn")) drawCard(c, fig, DRAW[fig.id]);
    };
    if (details.open || new URLSearchParams(location.search).has("tabled")) { details.open = true; details.ontoggle(); }
}

function drawCard(card, fig, spec) {
    // heading, options, the figure, its exports, then single parts and copyable labels where the figure has them
    const opts = loadOptions(fig.id, spec.options);
    card.replaceChildren(el("h3", {class: "ok"}, `${fig.id}  ${fig.title}`), el("div", {class: "lens"}, fig.lens));
    card.classList.add("drawn");
    card.append(controls(fig, spec, opts));
    // a figure that fails shows its error instead of stopping the page
    let svg;
    try {
        svg = spec.draw(DATA, opts);
    } catch (err) {
        card.append(el("div", {class: "needs error"}, `could not draw: ${err.message}`));
        console.error(fig.id, err);
        return;
    }
    card.append(svg, exportBar(svg, `${fig.id}_${DATA.lastDay}`));
    if (spec.parts) {
        const list = el("div", {class: "parts"});
        for (const part of spec.parts(DATA, opts)) {
            const thumb = part.svg.cloneNode(true);
            list.append(el("div", {class: "part"}, thumb, el("div", {}, part.label), exportBar(part.svg, part.name)));
        }
        card.append(el("h4", {}, "Single images, no labels"), list);
    }
    if (spec.info) card.append(infoTable(spec.info(DATA, opts)));
}

// 7. Options: colours, layers and choices per figure, kept in this browser (localStorage)
function loadOptions(id, defs) {
    // default < saved in this browser < in the address (?o.phasePos=inside, colours without #: ?o.line=257de0)
    const saved = JSON.parse(localStorage.getItem(`sandscape.${id}`) || "{}"), query = new URLSearchParams(location.search);
    return Object.fromEntries(defs.map(d => {
        let v = query.get(`o.${d.key}`);
        if (v !== null) v = d.type === "toggle" ? v === "1" || v === "true" : d.type === "color" ? `#${v.replace("#", "")}` : v;
        return [d.key, v ?? saved[d.key] ?? d.default];
    }));
}

function controls(fig, spec, opts) {
    // one row of inputs; a change redraws only this figure
    const box = el("div", {class: "controls"});
    const save = (key, value) => {
        const saved = JSON.parse(localStorage.getItem(`sandscape.${fig.id}`) || "{}");
        saved[key] = value;
        localStorage.setItem(`sandscape.${fig.id}`, JSON.stringify(saved));
        drawCard(document.getElementById(`fig-${fig.id}`), fig, spec);
    };
    for (const d of spec.options) {
        let input;
        if (d.type === "color") input = el("input", {type: "color", value: opts[d.key]});
        if (d.type === "toggle") { input = el("input", {type: "checkbox"}); input.checked = opts[d.key]; }
        if (d.type === "select") {
            input = el("select", {});
            // choices can depend on the data (e.g. one entry per GH snapshot)
            const choices = typeof d.choices === "function" ? d.choices(DATA) : d.choices;
            for (const [value, text] of Object.entries(choices)) input.append(el("option", {value}, text));
            input.value = opts[d.key];
        }
        let shown = null;
        if (d.type === "range") {
            // a slider with its value beside it; the figure redraws when the slider is let go
            input = el("input", {type: "range", min: d.min, max: d.max, step: d.step, value: opts[d.key]});
            shown = el("span", {class: "value"}, String(opts[d.key]));
            input.addEventListener("input", () => (shown.textContent = input.value));
        }
        input.addEventListener("change", () => save(d.key, d.type === "toggle" ? input.checked : d.type === "range" ? num(input.value) : input.value));
        const off = d.group && opts[d.group] === false;
        box.append(el("label", {class: `control ${d.type}${off ? " off" : ""}`}, input, el("span", {}, d.label), ...(shown ? [shown] : [])));
    }
    const reset = el("button", {type: "button", class: "small"}, "Reset");
    reset.addEventListener("click", () => { localStorage.removeItem(`sandscape.${fig.id}`); drawCard(document.getElementById(`fig-${fig.id}`), fig, spec); });
    box.append(reset);
    return box;
}

// 8. Exports: SVG as drawn, PNG at 2x / 4x (rendered from the same SVG)
function svgText(svg) {
    return new XMLSerializer().serializeToString(svg);
}

function download(blob, name) {
    const url = URL.createObjectURL(blob), a = el("a", {href: url, download: name});
    document.body.append(a);
    a.click();
    a.remove();
    setTimeout(() => URL.revokeObjectURL(url), 2000);
}

function toPNG(svg, scale) {
    // the SVG drawn onto a canvas -> PNG blob
    const w = +svg.getAttribute("width"), h = +svg.getAttribute("height");
    return new Promise((resolve, reject) => {
        const img = new Image();
        img.onload = () => {
            const canvas = el("canvas", {width: w * scale, height: h * scale});
            canvas.getContext("2d").drawImage(img, 0, 0, w * scale, h * scale);
            canvas.toBlob(resolve, "image/png");
        };
        img.onerror = () => reject(new Error("the SVG could not be drawn"));
        img.src = "data:image/svg+xml;charset=utf-8," + encodeURIComponent(svgText(svg));
    });
}

function exportBar(svg, name) {
    const bar = el("div", {class: "exports"});
    const add = (text, run) => {
        const b = el("button", {type: "button", class: "small"}, text);
        b.addEventListener("click", run);
        bar.append(b);
    };
    add("SVG", () => download(new Blob([svgText(svg)], {type: "image/svg+xml"}), `${name}.svg`));
    add("PNG 2×", () => toPNG(svg, 2).then(b => download(b, `${name}.png`)));
    add("PNG 4×", () => toPNG(svg, 4).then(b => download(b, `${name}@4x.png`)));
    return bar;
}

// 9. Labels to copy: a table to read and tab-separated text that pastes into slides or a spreadsheet
function infoTable(tables) {
    // one part per table: its title, a copy button, a readable table (unless text only) and the tab-separated text
    const block = el("div", {class: "info-block"}, el("h4", {}, "Information to copy"));
    for (const {title, columns, rows, textOnly} of Array.isArray(tables) ? tables : [tables]) {
        const text = [columns, ...rows].map(r => r.join("\t")).join("\n");
        const area = el("textarea", {class: "copy", readonly: "", rows: String(Math.min(rows.length + 1, textOnly ? 12 : 30))});
        area.value = text;
        const copy = el("button", {type: "button", class: "small"}, "Copy");
        copy.addEventListener("click", async () => {
            // the clipboard API where the browser allows it (given 0.8 s: it can hang without answering), else select the text and copy
            let ok = true;
            try { await Promise.race([navigator.clipboard.writeText(text), new Promise((_, no) => setTimeout(() => no(new Error("no answer")), 800))]); }
            catch { area.select(); ok = document.execCommand("copy"); }
            copy.textContent = ok ? "Copied" : "Select the text below, then Ctrl+C";
            setTimeout(() => (copy.textContent = "Copy"), ok ? 1500 : 4000);
        });
        const part = el("div", {class: "info-part"}, el("h5", {}, `${title || "Table"} (${rows.length} rows) `), copy);
        if (!textOnly) {
            const table = el("table", {class: "info"}, el("tr", {}, ...columns.map(c => el("th", {}, c))));
            for (const r of rows) table.append(el("tr", {}, ...r.map(v => el("td", {}, String(v)))));
            part.append(table);
        }
        part.append(area);
        block.append(part);
    }
    return block;
}

// 10. Start: pickers always; the server button when the page is served over http (?autoload reads at once)
document.getElementById("pick-log").addEventListener("change", e => pickFolder(e.target));
document.getElementById("pick-history").addEventListener("change", e => pickFolder(e.target));
if (location.protocol.startsWith("http")) {
    const button = document.getElementById("load-server");
    button.hidden = false;
    button.addEventListener("click", loadServer);
    const query = new URLSearchParams(location.search);
    if (query.has("autoload")) loadServer().then(() => {
        if (query.has("debug")) debugSummary();
        if (query.has("selftest")) selfTest();
        if (query.has("exporttest")) exportTest().catch(err => document.getElementById("exporttest").append(`ERROR ${err.stack}\n`));
        if (query.has("present")) openPresent(Math.max(0, num(query.get("slide") || 1) - 1));
        if (query.has("fig")) showOnly(query.get("fig"));
    });
}

async function selfTest() {
    // ?autoload&selftest: every control of every final figure is changed through the page (as a click would), the figure redraws,
    // its SVG must parse and turn into a PNG, its copy tables must be there; then Reset. Results at the end of the page (testing)
    const out = el("pre", {id: "selftest"}, "self test\n");
    document.body.append(out);
    let changes = 0, failures = 0;
    for (const fig of FIGURES.filter(f => !f.tabled)) {
        const card = () => document.getElementById(`fig-${fig.id}`);
        const check = async what => {
            const c = card(), svg = c.querySelector(":scope > svg"), error = c.querySelector(".needs.error");
            const parsed = svg && new DOMParser().parseFromString(svgText(svg), "image/svg+xml").querySelector("parsererror") === null;
            const png = svg ? await toPNG(svg, 1).then(b => b.size > 0).catch(() => false) : false;
            const info = !DRAW[fig.id].info || c.querySelectorAll(".info-part textarea").length > 0;
            if (error || !parsed || !png || !info) { failures++; out.append(`FAIL ${fig.id} ${what}: ${error ? error.textContent : !parsed ? "svg" : !png ? "png" : "copy table"}\n`); }
        };
        await check("as loaded");
        const count = card().querySelectorAll(".controls input, .controls select").length;
        for (let k = 0; k < count; k++) {
            const input = card().querySelectorAll(".controls input, .controls select")[k];
            if (input.type === "checkbox") input.checked = !input.checked;
            else if (input.type === "color") input.value = "#123456";
            else if (input.type === "range") input.value = String((num(input.min) + num(input.max)) / 2);
            else if (input.tagName === "SELECT") input.selectedIndex = (input.selectedIndex + 1) % input.options.length;
            input.dispatchEvent(new Event("change"));
            changes++;
            await check(`control ${k + 1} (${input.closest("label").textContent.trim()})`);
        }
        card().querySelector(".controls button").click();
        await check("after Reset");
        const saved = localStorage.getItem(`sandscape.${fig.id}`);
        if (saved) { failures++; out.append(`FAIL ${fig.id}: Reset left saved options\n`); }
        out.append(`${fig.id}: ${count} controls changed and checked\n`);
    }
    // present mode: open it, step through every slide with the keys, check each slide has its figure, close with Esc
    const figs = finalFigures();
    openPresent(0);
    const box = document.getElementById("present"), key = k => box.dispatchEvent(new KeyboardEvent("keydown", {key: k, bubbles: true}));
    const seen = [], names = [];
    for (let k = 0; k < figs.length; k++) {
        seen.push(box.querySelector(".count").textContent);
        names.push(box.querySelector(".name").textContent.split(" ")[0]);   // the figure id each slide shows, in order
        if (!box.querySelector(".stage svg")) { failures++; out.append(`FAIL present slide ${k + 1}: no figure\n`); }
        key("ArrowRight");
    }
    key("ArrowLeft");
    const back = box.querySelector(".count").textContent;
    // build-up: each mode (A cycles reveal -> fade -> off -> reveal) leaves the whole figure visible once its time is up
    const modes = [];
    for (let k = 0; k < 3; k++) {
        await sleep(BUILD_MS + 400);
        const g = box.querySelector(".stage svg > g");
        const done = !g || (!g.getAttribute("clip-path") && !g.getAttribute("opacity"));
        modes.push(`${SHOW.build} ${done ? "complete" : "NOT complete"}`);
        if (!done) { failures++; out.append(`FAIL present: build-up ${SHOW.build} not complete\n`); }
        key("a");
    }
    // hover: the value of the element under the mouse appears in the tip
    const target = box.querySelector(".stage [data-tip]");
    target.dispatchEvent(new MouseEvent("mousemove", {bubbles: true, clientX: 200, clientY: 200}));
    const tip = box.querySelector(".tip"), tipOk = !tip.hidden && tip.textContent === target.getAttribute("data-tip");
    if (!tipOk) { failures++; out.append("FAIL present: hover tip\n"); }
    out.append(`present build-up: ${modes.join("; ")}; hover tip ${tipOk ? `shows "${tip.textContent.slice(0, 40)}"` : "missing"}\n`);
    key("Escape");
    if (document.getElementById("present")) { failures++; out.append("FAIL present: Esc did not close\n"); }
    out.append(`present: slides ${seen.join(", ")}; after the last → and one ←: ${back}; Esc closed it\n`);
    out.append(`present order: ${names.join(" ")}\n`);
    // export all, dry run: every file is made (not downloaded)
    const files = [...await exportAll("figures", true), ...await exportAll("tables", true)];
    const empty = files.filter(f => !f.size);
    failures += empty.length;
    out.append(`export all (dry run): ${files.length} files, ${empty.length} empty; ${files.map(f => `${f.name} ${Math.round(f.size / 1024)} KB`).join(", ")}\n`);
    out.append(`done: ${changes} changes, ${failures} failures\n`);
}

async function exportTest() {
    // ?autoload&exporttest (Stage 4 check): for every final figure, the exported SVG stands alone (namespace, size, white background,
    // Arial only, no page styles), the PNGs have the exact 2x / 4x pixel size and are not blank, a changed option reaches the export,
    // the copy buttons work and every copy table is a clean tab-separated block; two SVGs are handed out for opening outside the page
    const out = el("pre", {id: "exporttest"}, "export test\n");
    document.body.append(out);
    let failures = 0;
    const answers = {};
    const fail = text => { failures++; out.append(`FAIL ${text}\n`); };
    const pixels = async (blob, scale, w, h) => {
        // the PNG read back as an image: its pixel size, and how many colours a 40x40 sample holds (a blank image has one)
        const url = URL.createObjectURL(blob), img = new Image();
        await new Promise((resolve, reject) => { img.onload = resolve; img.onerror = reject; img.src = url; });
        URL.revokeObjectURL(url);
        const c = el("canvas", {width: 40, height: 40}), g = c.getContext("2d");
        g.drawImage(img, 0, 0, 40, 40);
        const d = g.getImageData(0, 0, 40, 40).data, set = new Set();
        for (let i = 0; i < d.length; i += 4) set.add(`${d[i]},${d[i + 1]},${d[i + 2]}`);
        return {ok: img.width === w * scale && img.height === h * scale, size: `${img.width}x${img.height}`, colours: set.size};
    };
    for (const fig of FIGURES.filter(f => !f.tabled)) {
        const card = document.getElementById(`fig-${fig.id}`), svg = card.querySelector(":scope > svg"), text = svgText(svg);
        const doc = new DOMParser().parseFromString(text, "image/svg+xml"), root = doc.documentElement;
        const w = +root.getAttribute("width"), h = +root.getAttribute("height");
        if (doc.querySelector("parsererror")) fail(`${fig.id}: SVG does not parse`);
        if (root.getAttribute("xmlns") !== "http://www.w3.org/2000/svg" || !root.getAttribute("viewBox") || !w || !h) fail(`${fig.id}: SVG root lacks namespace or size`);
        if (root.firstElementChild.tagName !== "rect" || root.firstElementChild.getAttribute("fill") !== "#ffffff") fail(`${fig.id}: no white background`);
        if (/var\(--|class="/.test(text)) fail(`${fig.id}: SVG depends on page styles`);
        const fonts = new Set([...doc.querySelectorAll("text")].map(t => t.getAttribute("font-family")));
        if ([...fonts].some(f => f !== "Arial, Helvetica, sans-serif")) fail(`${fig.id}: font other than Arial`);
        const p2 = await pixels(await toPNG(svg, 2), 2, w, h), p4 = await pixels(await toPNG(svg, 4), 4, w, h);
        if (!p2.ok || !p4.ok) fail(`${fig.id}: PNG size ${p2.size} / ${p4.size}`);
        if (p4.colours < 3) fail(`${fig.id}: PNG looks blank`);
        // the buttons under the figure: SVG, PNG 2x, PNG 4x
        const buttons = [...card.querySelectorAll(":scope > .exports button")].map(b => b.textContent);
        if (buttons.join("|") !== "SVG|PNG 2×|PNG 4×") fail(`${fig.id}: export buttons ${buttons.join(", ")}`);
        // copy tables: every block is a title-less header row plus rows with the same number of tabs; the Copy button answers
        let tables = 0;
        for (const part of card.querySelectorAll(".info-part")) {
            const lines = part.querySelector("textarea").value.split("\n"), cols = lines[0].split("\t").length;
            if (lines.some(l => l.split("\t").length !== cols)) fail(`${fig.id}: copy table "${part.querySelector("h5").textContent}" has ragged rows`);
            // the button must answer within 1.5 s ("Copied", or the hint to copy by hand); "Copy" means it is still waiting
            const btn = part.querySelector("button");
            btn.click();
            for (let k = 0; k < 15 && btn.textContent === "Copy"; k++) await sleep(100);
            if (btn.textContent === "Copy") fail(`${fig.id}: Copy button did not answer`);
            else answers[btn.textContent] = (answers[btn.textContent] || 0) + 1;
            tables++;
        }
        out.append(`${fig.id}: SVG ${w}x${h} ${Math.round(text.length / 1024)} KB, fonts ${[...fonts].join(", ") || "none (no text)"}; PNG ${p2.size} and ${p4.size}, ${p4.colours} colours in a 40x40 sample; ${tables} copy tables\n`);
    }
    // a changed option reaches the export: B1 grid colour set to #ff0000 through its control
    const gridInput = document.querySelector("#fig-B1 .controls input[type=color]");
    gridInput.value = "#ff0000";
    gridInput.dispatchEvent(new Event("change"));
    const changed = svgText(document.querySelector("#fig-B1 > svg")).includes("#ff0000");
    if (!changed) fail("B1: changed grid colour not in the SVG");
    document.querySelector("#fig-B1 .controls button").click();
    out.append(`option reaches export: B1 grid #ff0000 ${changed ? "found in the SVG" : "MISSING"}; reset after\n`);
    out.append(`copy buttons answered: ${Object.entries(answers).map(([a, n]) => `${n}× "${a}"`).join(", ")}\n`);
    // export all (dry run) and the TSV files it would write
    const files = [...await exportAll("figures", true), ...await exportAll("tables", true)];
    if (files.length !== 3 * finalFigures().length || files.some(f => !f.size)) fail(`export all: ${files.length} files for ${finalFigures().length} figures`);   // SVG, PNG, TSV each
    out.append(`export all (dry run): ${files.length} files (${files.filter(f => f.name.endsWith(".svg")).length} SVG, ${files.filter(f => f.name.endsWith(".png")).length} PNG, ${files.filter(f => f.name.endsWith(".tsv")).length} TSV)\n`);
    // two SVGs for opening outside the page
    for (const id of ["B1", "X1"]) document.body.append(el("textarea", {id: `export-${id}`}, svgText(document.querySelector(`#fig-${id} > svg`))));
    out.append(`done: ${failures} failures\n`);
}

function showOnly(id) {
    // ?autoload&fig=B1: only that figure, at its own 1600 x 900 size (testing, screen view)
    const svg = document.querySelector(`#fig-${id} svg`);
    document.body.replaceChildren(svg || el("p", {}, `figure ${id} not drawn`));
    document.body.style.margin = "0";
}

function debugSummary() {
    // ?autoload&debug: a short text check of the data model at the end of the page (for testing)
    const D = DATA, comma = D.commits.filter(c => c.subject.includes(","));
    document.body.append(el("pre", {id: "debug"}, JSON.stringify({
        lastDay: D.lastDay,
        openTracks: D.tracks.filter(t => t.open).map(t => `${t.track}: ${t.label} ${t.start}..${t.end}`),
        commits: [D.commits.length, D.commits[0].day, D.commits.at(-1).day, `${comma.length} subjects with commas`, comma[0] && comma[0].subject.slice(0, 60)],
        activityRows: D.activity.length, activityBinary: D.activity.filter(r => r.binary === "yes").length,
        codeMetricDays: [...new Set(D.codeMetrics.map(r => r.day))],
        gh: D.gh.map(s => `${s.day} ${s.file}: ${s.components.length} comps, ${s.inputs.length} inputs, ${s.summary && s.summary.script_lines} lines`),
        runs: [D.runs.length, D.runOps.length, D.runs.at(-1).run, D.runs.at(-1).actual_vs_planned],
        jobs: D.jobs.map(j => `${j.day} ${j.commit} ${j.source} ${j.operations.length}`),
        jobPlans: D.jobPlans.map(p => `${p.day} ${p.job} ${p.operations.length}`),
        jobSides: D.jobs.filter(j => j.side).map(j => `${j.commit} ${j.side}`),
    }, null, 1)));
    // every drawn image: does its SVG parse again, and does it render to a PNG of the right size
    const svgs = [...document.querySelectorAll(".figure svg")];
    const out = el("pre", {id: "debug-export"}, `${svgs.length} images to check\n`);
    document.body.append(out);
    (async () => {
        for (const s of svgs) {
            const parsed = new DOMParser().parseFromString(svgText(s), "image/svg+xml").querySelector("parsererror") === null;
            const png = await toPNG(s, 2).then(b => `${b.type} ${Math.round(b.size / 1024)} KB`).catch(e => e.message);
            out.append(`${s.closest(".figure").id} ${s.getAttribute("width")}x${s.getAttribute("height")} ${s.getAttribute("aria-label").slice(0, 28)}: parse ${parsed ? "ok" : "FAILED"}, png ${png}\n`);
        }
        out.append("done\n");
    })();
}
renderFigures();
