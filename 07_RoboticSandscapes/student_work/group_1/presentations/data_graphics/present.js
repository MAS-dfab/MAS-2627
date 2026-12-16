// Stage 5: screen mode and batch exports for the final figures.
// Present: the final figures one at a time, full screen, with a build-up animation and hover values (nothing of this goes into exports).
// Export all: every final figure as SVG and PNG 4x, and every figure's copy tables as one text file each, with the options as set.
// Loaded after app.js (uses FIGURES, DRAW, DATA, loadOptions, svgText, toPNG, download, el).

// 1. Fixed values (not design values)
const BUILD_MS = 1400;                       // length of the build-up animation
const FADE_ONLY = ["X3", "X4"];              // radial figures fade in; the others are revealed left to right
const EXPORT_PAUSE_MS = 400;                 // between two downloads (browsers drop downloads that come too fast)

let SHOW = null;                             // the open presentation: {figs, index, build}

// DEFINITIONS
function finalFigures() {
    // the final figures that are drawn, in board order, each followed by its companions
    const drawn = f => DRAW[f.id] && document.querySelector(`#fig-${f.id} > svg`);
    return FIGURES.filter(f => !f.tabled && !f.companion).flatMap(f => [f, ...FIGURES.filter(c => c.companion === f.id)]).filter(drawn);
}

function sleep(ms) {
    return new Promise(resolve => setTimeout(resolve, ms));
}

// 2. Present: one figure per screen; arrows / space / page keys step, Esc leaves, F full screen, A changes the build-up
function openPresent(start = 0) {
    const figs = finalFigures();
    if (!figs.length) return;
    const box = el("div", {id: "present", tabindex: "0"},
        el("div", {class: "stage"}),
        el("div", {class: "tip", hidden: ""}),
        el("div", {class: "bar"},
            el("button", {type: "button", "data-go": "-1"}, "‹"), el("span", {class: "count"}), el("button", {type: "button", "data-go": "1"}, "›"),
            el("span", {class: "name"}), el("span", {class: "keys"}, "← → step · A build-up · F full screen · Esc close"),
            el("button", {type: "button", "data-close": ""}, "Close")));
    document.body.append(box);
    SHOW = {figs, index: start, build: document.getElementById("build-mode").value};
    box.addEventListener("click", e => {
        if (e.target.dataset.go) showSlide(SHOW.index + num(e.target.dataset.go));
        if (e.target.dataset.close !== undefined) closePresent();
    });
    box.addEventListener("keydown", presentKeys);
    box.addEventListener("mousemove", presentTip);
    box.focus();
    showSlide(start);
}

function closePresent() {
    if (document.fullscreenElement) document.exitFullscreen().catch(() => {});
    document.getElementById("present")?.remove();
    SHOW = null;
}

function presentKeys(e) {
    const k = e.key;
    if (["ArrowRight", "PageDown", " ", "Enter"].includes(k)) showSlide(SHOW.index + 1);
    else if (["ArrowLeft", "PageUp", "Backspace"].includes(k)) showSlide(SHOW.index - 1);
    else if (k === "Home") showSlide(0);
    else if (k === "End") showSlide(SHOW.figs.length - 1);
    else if (k === "Escape") closePresent();
    else if (k === "f" || k === "F") document.fullscreenElement ? document.exitFullscreen() : document.getElementById("present").requestFullscreen().catch(() => {});
    else if (k === "a" || k === "A") { SHOW.build = {reveal: "fade", fade: "off", off: "reveal"}[SHOW.build]; showSlide(SHOW.index); }
    else return;
    e.preventDefault();
}

function showSlide(i) {
    // a fresh copy of the figure as drawn on the page (same options), its hover texts moved into data attributes
    SHOW.index = (i + SHOW.figs.length) % SHOW.figs.length;
    const fig = SHOW.figs[SHOW.index], svg = document.querySelector(`#fig-${fig.id} > svg`).cloneNode(true);
    svg.querySelectorAll("title").forEach(t => { t.parentNode.setAttribute("data-tip", t.textContent); t.remove(); });
    // the copy gets its own ids (gradients), so it never points at the figure on the page
    svg.querySelectorAll("[id]").forEach(n => {
        const old = n.id;
        n.id = `${old}-show`;
        for (const attr of ["fill", "stroke"]) svg.querySelectorAll(`[${attr}="url(#${old})"]`).forEach(m => m.setAttribute(attr, `url(#${n.id})`));
    });
    svg.removeAttribute("width");
    svg.removeAttribute("height");
    const box = document.getElementById("present");
    box.querySelector(".stage").replaceChildren(svg);
    box.querySelector(".count").textContent = `${SHOW.index + 1} / ${SHOW.figs.length}`;
    box.querySelector(".name").textContent = `${fig.id}  ${fig.title}`;
    buildUp(svg, FADE_ONLY.includes(fig.id) && SHOW.build === "reveal" ? "fade" : SHOW.build);
}

function buildUp(svg, mode) {
    // reveal: everything after the white background is uncovered left to right; fade: it fades in; off: shown at once
    if (mode === "off") return;
    const NS_SVG = "http://www.w3.org/2000/svg", content = document.createElementNS(NS_SVG, "g");
    [...svg.childNodes].slice(1).forEach(n => content.append(n));
    svg.append(content);
    const start = performance.now(), progress = now => Math.max(0, Math.min(1, (now - start) / BUILD_MS));   // a frame can be stamped before start
    // whatever happens to the frames (background tab, slow machine), the figure is complete shortly after the animation time
    setTimeout(() => { content.removeAttribute("clip-path"); content.removeAttribute("opacity"); }, BUILD_MS + 200);
    if (mode === "fade") {
        const step = now => { const t = progress(now); content.setAttribute("opacity", t); if (t < 1) requestAnimationFrame(step); };
        return requestAnimationFrame(step);
    }
    const id = `reveal-${Date.now()}`, clip = document.createElementNS(NS_SVG, "clipPath"), rect = document.createElementNS(NS_SVG, "rect");
    clip.setAttribute("id", id);
    rect.setAttribute("height", H);
    rect.setAttribute("width", 0);
    clip.append(rect);
    svg.prepend(clip);
    content.setAttribute("clip-path", `url(#${id})`);
    const step = now => {
        const t = progress(now), ease = 1 - Math.pow(1 - t, 3);
        rect.setAttribute("width", W * ease);
        if (t < 1) requestAnimationFrame(step);
        else content.removeAttribute("clip-path");
    };
    requestAnimationFrame(step);
}

function presentTip(e) {
    // the value under the mouse (screen only)
    const tip = document.querySelector("#present .tip"), target = e.target.closest("[data-tip]");
    if (!target) { tip.hidden = true; return; }
    tip.textContent = target.getAttribute("data-tip");
    tip.hidden = false;
    tip.style.left = `${Math.min(e.clientX + 14, window.innerWidth - tip.offsetWidth - 8)}px`;
    tip.style.top = `${e.clientY + 14}px`;
}

// 3. Export all: SVG + PNG 4x per final figure, and one text file of copy tables per figure (dry = only list what would be written)
async function exportAll(what, dry = false) {
    const files = [];
    for (const fig of finalFigures()) {
        const spec = DRAW[fig.id], name = `${fig.id}_${DATA.lastDay}`, svg = document.querySelector(`#fig-${fig.id} > svg`);
        if (what === "figures") {
            files.push({name: `${name}.svg`, blob: new Blob([svgText(svg)], {type: "image/svg+xml"})});
            files.push({name: `${name}@4x.png`, blob: await toPNG(svg, 4)});
        } else if (spec.info) {
            // every table of the figure: its title, then tab-separated rows; one empty line between tables
            const opts = loadOptions(fig.id, spec.options), tables = [].concat(spec.info(DATA, opts));
            const text = tables.map(t => [`${t.title || "Table"}`, t.columns.join("\t"), ...t.rows.map(r => r.join("\t"))].join("\n")).join("\n\n");
            files.push({name: `${name}_tables.tsv`, blob: new Blob([text], {type: "text/tab-separated-values"})});
        }
    }
    if (!dry) for (const f of files) { download(f.blob, f.name); await sleep(EXPORT_PAUSE_MS); }
    return files.map(f => ({name: f.name, size: f.blob.size}));
}

// 4. The toolbar above the final figures
function addToolbar() {
    const bar = el("div", {class: "toolbar"},
        el("button", {type: "button", id: "present-open"}, "Present (full screen)"),
        el("label", {class: "control"}, el("span", {}, "Build-up"),
            el("select", {id: "build-mode"}, el("option", {value: "reveal"}, "reveal left to right"), el("option", {value: "fade"}, "fade in"), el("option", {value: "off"}, "off"))),
        el("button", {type: "button", id: "export-figures"}, "Export all final figures (SVG + PNG 4×)"),
        el("button", {type: "button", id: "export-tables"}, "Export all copy tables (TSV)"),
        el("span", {class: "note", id: "export-status"}, ""));
    document.getElementById("figure-list").before(bar);
    const status = document.getElementById("export-status");
    document.getElementById("present-open").addEventListener("click", () => openPresent(0));
    for (const [id, what] of [["export-figures", "figures"], ["export-tables", "tables"]])
        document.getElementById(id).addEventListener("click", async () => {
            status.textContent = "exporting…";
            const files = await exportAll(what);
            status.textContent = `${files.length} files downloaded (the browser may ask once to allow several downloads)`;
        });
}

addToolbar();
