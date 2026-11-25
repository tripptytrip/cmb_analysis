// Wiring: the file index, the bench (sky or chart plus inspector), and the cards underneath.
(() => {
  "use strict";
  const $ = (id) => document.getElementById(id);
  const D = DATA, C = CONTENT, LAY = D.layers, D2R = Math.PI / 180, R2D = 180 / Math.PI;
  const state = { item: null, col: null, layerId: null, contrast: 0, veil: false, area: null, areaMeasure: "mean",
    spec: { logx: true, full: true, binned: true, fit: true, est: false }, cut: "cut.smica_I" };
  let loadToken = 0, redrawers = [];

  // Text with `names` set as code.
  function rich(text) {
    const frag = document.createDocumentFragment();
    String(text).split("`").forEach((part, i) => frag.append(i % 2 ? el("code", { text: part }) : part));
    return frag;
  }
  function fatal(err) {
    console.error(err);
    const box = $("fatal");
    box.textContent = `Something on this page failed: ${err && err.message ? err.message : err}`;
    box.hidden = false;
  }
  const seg = (options, current, onPick) => el("div", { class: "seg", role: "group" }, options.map(([label, value]) =>
    el("button", { type: "button", "aria-pressed": String(value === current), text: label, onclick: () => onPick(value) })));
  const tool = (label, ...kids) => el("div", { class: "tool" }, el("span", { text: label }), kids);
  const FORMS = { E: "4-byte decimal number", J: "4-byte whole number", D: "8-byte decimal number", I: "2-byte whole number" };
  const formOf = (fmt) => FORMS[String(fmt).replace(/^1/, "")] || fmt;
  const findCol = (it, name) => it.tables.flatMap((t) => t.columns.map((c) => ({ ...c, table: t }))).find((c) => c.name === name);
  const hduOf = (it, table) => D.files[it.files[table.file || 0]].hdus.find((h) => h.index === table.hdu);
  const headerCol = (it, table, name) => (hduOf(it, table).columns || []).find((c) => c.name.toUpperCase() === name.toUpperCase());
  const nativeNside = (it) => { const h = D.files[it.files[0]].hdus.find((x) => x.keys && x.keys.NSIDE); return h ? h.keys.NSIDE : null; };
  const inv = (layer) => (layer.stretch === "asinh" ? (u) => layer.a * Math.sinh(u) : (u) => u);

  // ------------------------------------------------------------ top
  $("lede").textContent = `${D.facts.n_files} files, ${F.bytes(D.facts.total_bytes)}, from the Planck 2018 release. Pick a file to see how it is laid out, what each column holds, and what the sky looks like in it.`;
  put($("top-facts"), ...[["Files", String(D.facts.n_files)], ["On disk", F.bytes(D.facts.total_bytes)], ["Pixels in a full map", F.int(HP.npix(2048))], ["Pixel width", `${F.num(HP.pixelArcmin(2048), 3)}′`]]
    .map(([k, v]) => el("div", {}, el("dt", { text: k }), el("dd", { text: v }))));

  // ------------------------------------------------------------ file index
  const thumbs = [];
  function buildRail() {
    const rail = $("rail"), sel = $("file-select");
    for (const g of C.groups) {
      rail.append(el("h2", { text: g.title }));
      const og = el("optgroup", { label: g.title });
      for (const id of g.items) {
        const it = C.items[id], cv = el("canvas", { width: 92, height: 46, "aria-hidden": "true" });
        rail.append(el("button", { type: "button", dataset: { item: id }, onclick: () => go(id) }, cv,
          el("span", {}, el("span", { class: "rail-name", text: it.label }), el("span", { class: "rail-sub", text: it.sub }))));
        og.append(el("option", { value: id, text: it.label }));
        thumbs.push([cv, it.thumb]);
      }
      sel.append(og);
    }
    sel.addEventListener("change", () => go(sel.value));
  }
  function drawThumbs() {
    const ink = getComputedStyle(document.body).getPropertyValue("--ink-2").trim();
    for (const [cv, t] of thumbs) {
      if (LAY[t]) { Store.get(t).then((v) => Sky.thumbnail(cv, LAY[t], v)).catch(fatal); continue; }
      const ctx = cv.getContext("2d");
      ctx.clearRect(0, 0, 92, 46); ctx.strokeStyle = ink; ctx.lineWidth = 2; ctx.lineJoin = "round"; ctx.beginPath();
      if (t.startsWith("spark:")) {
        const k = t.slice(6), s = D.spectra, ys = k === "bb" ? s.bb.d : k === "theory" ? s.theory.tt.filter((_, i) => i % 30 === 0) : s[k].binned.d;
        const lo = Math.min(...ys), hi = Math.max(...ys);
        ys.forEach((y, i) => { const X = 6 + (80 * i) / (ys.length - 1), Y = 40 - (34 * (y - lo)) / (hi - lo || 1); if (i) ctx.lineTo(X, Y); else ctx.moveTo(X, Y); });
      } else for (const y of [12, 23, 34]) { ctx.moveTo(12, y); ctx.lineTo(80, y); }
      ctx.stroke();
    }
  }

  // ------------------------------------------------------------ sky view
  let lastToolbar = null;
  const sky = new Sky.View($("sky"), $("sky-map"), $("sky-over"), { hover: showReadout, pick: (lb) => setPin(lb), view: () => showReadout(null),
    area: (a, done) => { setArea(a, done); if (!done) showDrawing(a); },
    mode: () => { if (lastToolbar) renderToolbar(...lastToolbar); showReadout(null); } });
  $("zoom-in").addEventListener("click", () => sky.zoomBy(1.5));
  $("zoom-out").addEventListener("click", () => sky.zoomBy(1 / 1.5));
  $("zoom-reset").addEventListener("click", () => sky.setView({ l0: 0, b0: 0, zoom: 1 }));
  // Full screen for the whole stage (map, controls, readout). Not every browser or frame allows it.
  const stage = document.querySelector(".stage"), fullBtn = $("zoom-full");
  if (stage.requestFullscreen && document.fullscreenEnabled !== false) {
    fullBtn.hidden = false;
    fullBtn.addEventListener("click", () => {
      const going = document.fullscreenElement ? document.exitFullscreen() : stage.requestFullscreen();
      if (going && going.catch) going.catch(() => { fullBtn.hidden = true; });
    });
    document.addEventListener("fullscreenchange", () => { fullBtn.textContent = document.fullscreenElement ? "Exit full screen" : "Full screen"; sky.draw(); });
  }
  const VIEW_NOTE = "You are at the centre of the sphere, looking out, as in a planetarium. Drag to look around; zooming changes how much of the sky you take in. A circle on the sky is drawn as a circle everywhere in this view, though larger towards the edges.";
  function viewNote() { if (C.items[state.item] && C.items[state.item].kind === "map") $("stage-note").textContent = sky.view.proj === "inside" ? VIEW_NOTE : ""; }
  $("contrast").addEventListener("input", (e) => { state.contrast = Number(e.target.value); applyRange(); });
  $("contrast-reset").addEventListener("click", () => { state.contrast = 0; $("contrast").value = 0; applyRange(); });
  let maskInt = null;
  Store.get("mask_int.TMASK").then((v) => { maskInt = v; }).catch(fatal);

  const veilFor = (lid) => (/\.(Q|U)_|PMASK|\.(IQ|IU|QQ|QU|UU)_COV/.test(lid) ? "mask_pol.PMASK" : "mask_int.TMASK");
  async function applyVeil() {
    if (!state.veil || !state.layerId) return sky.setVeil(null);
    const id = veilFor(state.layerId), values = await Store.get(id);
    if (state.veil && veilFor(state.layerId) === id) sky.setVeil({ values, nside: LAY[id].nside });
  }
  function rangeNow() {
    const layer = LAY[state.layerId], m = Math.pow(10, -state.contrast / 20);
    if (layer.kind === "mask") return [0, 1];
    if (layer.kind === "div") return [layer.lo * m, layer.hi * m];
    return [layer.lo, Math.max(layer.lo + (layer.hi - layer.lo) * m, layer.lo + Math.abs(layer.hi) * 1e-3)];
  }
  function applyRange() {
    if (!state.layerId) return;
    const [lo, hi] = rangeNow();
    sky.setRange(lo, hi, true);            // quick draft while the slider moves, sharpened when it stops
    renderScale();
  }
  function renderScale() {
    const layer = LAY[state.layerId];
    if (!layer || !sky.range) return;
    const { lo, hi } = sky.range, sp = Sky.span(layer, lo, hi), table = Colors.table(layer.kind);
    $("scale-bar").style.background = table.gradient(sp.t0 / 255, sp.t1 / 255);
    const unit = layer.unit ? ` ${layer.unit}` : "";
    const ticks = layer.kind === "mask" ? [{ v: 0, pos: 0, end: "l", label: "0 · leave out" }, { v: 1, pos: 1, end: "r", label: "1 · use" }]
      : Sky.ticks(layer, lo, hi, 7).map((t) => ({ ...t, label: F.num(t.v, 3) + (t.end === "r" ? unit : "") }));
    put($("scale-ticks"), ...fitTicks(ticks, $("scale-bar").clientWidth || 320).map((t) => el("span", { class: t.end ? `end-${t.end}` : "", style: `left:${(t.pos * 100).toFixed(2)}%`, text: t.label })));
    $("contrast").disabled = layer.kind === "mask";
  }
  function showDrawing(a) {
    put($("readout"), el("span", {}, "Area: l ", el("b", { text: `${a.l.toFixed(2)}°` }), "  b ", el("b", { text: F.deg(a.b, 2) }), "  radius ", el("b", { text: `${F.num(a.r, 3)}°` })), el("span", { text: "Release to set it." }));
  }
  function showReadout(info) {
    const box = $("readout");
    if ($("sky").hidden) return;
    if (!info && sky.mode === "draw") { put(box, el("span", { text: "Drawing an area: press at its centre and drag outwards to its edge. A plain click only moves the centre." })); return; }
    if (!info || !state.layerId) {
      const v = sky.view;
      const inside = v.proj === "inside";
      put(box, el("span", { text: inside ? `Looking towards l ${v.l0.toFixed(1)}°, b ${F.deg(v.b0)} · ${F.num(Sky.fieldOfView(v), 2)}° across` : `Centre l ${v.l0.toFixed(1)}°, b ${F.deg(v.b0)} · zoom ${F.num(v.zoom, 2)}×` }),
        el("span", { text: `Drag to ${inside ? "look around" : "turn the sky"}. Double-click or Ctrl + scroll to zoom. Click to pin a point.` }));
      return;
    }
    const layer = LAY[state.layerId], it = C.items[state.item], nn = nativeNside(it);
    const parts = [el("span", {}, "l ", el("b", { text: `${info.l.toFixed(2)}°` }), "  b ", el("b", { text: F.deg(info.b, 2) })),
      el("span", {}, el("b", { text: F.stored(info.value, layer) }))];
    if (maskInt && layer.kind !== "mask") parts.push(el("span", { text: maskInt[HP.zphi2nest(256, info.z, info.phi)] < 0.5 ? "inside the common mask" : "clear of the common mask" }));
    parts.push(el("span", { text: `shown pixel ${F.int(info.pix)} of ${F.int(HP.npix(layer.nside))}` }));
    if (nn) parts.push(el("span", { text: `file row ${F.int(HP.zphi2nest(nn, info.z, info.phi))}` }));
    put(box, ...parts);
  }

  // ------------------------------------------------------------ choosing a file
  function go(id, colName) {
    const name = id.replace(/_/g, "-");       // link names use letters, digits and hyphens only
    try { if (location.hash !== `#${name}`) location.hash = name; } catch (e) { /* the frame may refuse; the page still works */ }
    select(id, colName);
  }
  function select(id, colName) {
    const it = C.items[id];
    if (!it) return;
    state.item = id;
    document.querySelectorAll("#rail button").forEach((b) => b.setAttribute("aria-current", String(b.dataset.item === id)));
    $("file-select").value = id;
    Tip.hide();
    renderHead(it);
    const isMap = it.kind === "map", isSpec = it.kind === "spectrum";
    $("sky").hidden = $("readout").hidden = $("scale").hidden = !isMap;
    $("plot").hidden = !isSpec;
    document.querySelector(".bench").hidden = it.kind === "params";
    $("stage-note").textContent = "";
    if (isMap) {
      viewNote();
      const cols = it.tables.flatMap((t) => t.columns);
      chooseColumn((cols.find((c) => c.name === colName && c.layer) || cols.find((c) => c.name === it.first)).name);
    } else if (isSpec) { state.col = it.columns[1].name; renderSpectrum(it); renderSpecInspect(it); }
    else { loadToken++; put($("toolbar")); put($("inspect")); put($("colinfo")); }
    if (!isMap) { loadToken++; state.layerId = null; }
    renderExtras(it);
  }
  function renderHead(it) {
    const facts = [];
    if (it.kind === "map") {
      const h = hduOf(it, it.tables[0]), ns = h.keys.NSIDE;
      facts.push(["Rows", F.int(h.rows), "one per sky pixel"], ["Grid", `Nside ${ns}`, `pixels ${F.num(HP.pixelArcmin(ns), 3)}′ wide`],
        ["Order", String(h.keys.ORDERING || "").toLowerCase() === "nested" ? "NESTED" : h.keys.ORDERING, ""], ["Frame", "Galactic", ""]);
    } else facts.push(["Lines", it.files.map((n) => F.int(D.files[n].lines)).join(" + "), "plain text"]);
    facts.push(...(it.facts || []));
    put($("filehead"), 
      el("h2", { text: it.title }),
      el("div", { class: "filenames" }, it.files.map((n) => el("span", {}, n, el("b", { text: F.bytes(D.files[n].bytes) })))),
      it.what.map((p) => el("p", { class: "what" }, rich(p))),
      el("dl", { class: "facts" }, facts.map(([k, v, small]) => el("div", {}, el("dt", { text: k }), el("dd", {}, v, small ? el("small", { text: `  ${small}` }) : null)))),
      it.factsSource ? el("p", { class: "stage-note", text: it.factsSource }) : null,
      it.search ? el("p", { class: "note" }, rich(it.search)) : null);
  }

  // ------------------------------------------------------------ maps: columns, toolbar, inspector
  function chooseColumn(name) {
    const it = C.items[state.item], col = findCol(it, name);
    if (!col.layer && col.see) return go(col.see[0], col.see[1]);
    state.col = name;
    if (col.layer) { state.contrast = 0; $("contrast").value = 0; showLayer(col.layer); }
    else { renderInspect(it); }
  }
  // Colour-bar labels: the two ends always, then whichever inner ticks fit without touching.
  function fitTicks(ticks, width) {
    const w = (t) => t.label.length * 6.7 + 8, taken = [];
    const span = (t) => (t.end === "l" ? [0, w(t)] : t.end === "r" ? [width - w(t), width] : [t.pos * width - w(t) / 2, t.pos * width + w(t) / 2]);
    const free = (s) => taken.every((q) => s[1] < q[0] || s[0] > q[1]);
    const out = [];
    for (const t of [...ticks.filter((t) => t.end), ...ticks.filter((t) => !t.end && t.v === 0), ...ticks.filter((t) => !t.end && t.v !== 0)]) {
      const s = span(t);
      if (t.end || free(s)) { taken.push(s); out.push(t); }
    }
    return out;
  }
  async function showLayer(lid) {
    const token = ++loadToken;
    state.layerId = lid;
    try {
      const values = await Store.get(lid);
      if (token !== loadToken) return;
      const it = C.items[state.item];
      const [lo, hi] = rangeNow();
      sky.setLayer(LAY[lid], values, { lo, hi });
      renderScale(); applyVeil().catch(fatal); showReadout(null);
      renderToolbar(it, findCol(it, state.col));
      renderInspect(it);
    } catch (e) { fatal(e); }
  }
  function renderToolbar(it, col) {
    const tb = $("toolbar");
    lastToolbar = [it, col];
    const kids = [tool("View", seg([["Whole sky", "mollweide"], ["Globe", "globe"], ["From inside", "inside"]], sky.view.proj, (v) => { sky.setView({ proj: v }); renderToolbar(it, col); viewNote(); }))];
    if (it.channel) kids.push(tool("GHz", seg(C.FREQS.map((q) => [String(Number(q)), `f${q}`]), state.item, (v) => go(v, state.col))));
    if (col && col.variants) kids.push(tool(col.variantLabel || "Smoothing", seg(col.variants.map(([label, id]) => [label, id]), state.layerId, (v) => showLayer(v))));
    const draw = el("button", { type: "button", id: "draw-area", class: sky.mode === "draw" ? "ghost on" : "ghost", "aria-pressed": String(sky.mode === "draw"), text: sky.mode === "draw" ? "Drawing…" : "Draw",
      onclick: () => sky.setMode(sky.mode === "draw" ? "turn" : "draw") });
    kids.push(tool("Area", draw));
    const boxes = [["Dim masked sky", "veil"], ["Grid", "grid"], ["Landmarks", "marks"], ["2011 features", "cands"], ["Saved areas", "saved"]].map(([label, key]) => {
      const input = el("input", { type: "checkbox", id: `show-${key}` });
      input.checked = key === "veil" ? state.veil : sky.show[key];
      input.addEventListener("change", () => { if (key === "veil") { state.veil = input.checked; applyVeil().catch(fatal); } else { sky.show[key] = input.checked; sky.drawOver(); } });
      return el("label", {}, input, label);
    });
    kids.push(tool("Show", el("div", { class: "checks" }, boxes)));
    put(tb, ...kids);
  }
  function renderInspect(it) {
    const box = $("inspect"), parts = [];
    for (const t of it.tables) {
      const h = hduOf(it, t);
      parts.push(el("div", { class: "tbl-head" }, el("h3", { text: t.title }), el("p", { text: `${F.int(h.rows)} rows × ${h.columns.length} columns · ${t.rowIs}` })));
      parts.push(el("div", { class: "cols" }, t.columns.map((c) => el("button", { type: "button", "aria-pressed": String(c.name === state.col && t === findCol(it, state.col).table), onclick: () => { state.col = c.name; chooseColumn(c.name); } },
        el("span", { class: "col-name", text: c.name }), el("span", { class: "col-short" }, c.short, c.see ? el("em", { text: " · shown in the 143 GHz file" }) : null)))));
    }
    put(box, ...parts);
    renderColInfo(it);
  }
  function statsTable(layer) {
    const s = layer.stats, cols = [];
    if (s.native && s.native.all) cols.push(["File, all sky", s.native.all]);
    if (s.native && s.native.keep) cols.push(["File, unmasked", s.native.keep]);
    cols.push([s.shown.keep ? "Shown, unmasked" : "Shown", s.shown.keep || s.shown.all]);
    const show = (v, o) => (Math.abs(v) < 5e-4 * (o.std || 1) ? "0" : F.num(v, 4));      // a mean of 1e-7 uK is zero
    const row = (label, key) => el("tr", {}, el("td", { text: label }), cols.map(([, o]) => el("td", { text: show(o[key], o) })));
    return el("table", { class: "stats" }, el("thead", {}, el("tr", {}, el("th", { text: layer.unit || "" }), cols.map(([n]) => el("th", { text: n })))),
      el("tbody", {}, row("Smallest", "min"), row("Largest", "max"), row("Mean", "mean"), row("Spread (std)", "std")));
  }
  function histogram(host, layer) {
    const h = layer.hist, main = h.keep || h.all, f = Sky.stretchOf(layer), g = inv(layer), n = main.c.length, u0 = f(layer.lo), u1 = f(layer.hi);
    const edges = Array.from({ length: n + 1 }, (_, i) => g(u0 + ((u1 - u0) * i) / n)), xs = edges.slice(0, n).map((e, i) => g(u0 + ((u1 - u0) * (i + 0.5)) / n));
    const top = Math.max(...main.c, ...(h.keep ? h.all.c : [0]));
    const series = [{ name: h.keep ? "Unmasked sky" : "", kind: "bars", x: xs, y: main.c, color: "s1" }];
    if (h.keep) series.push({ name: "Whole sky", kind: "steps", x: xs, y: h.all.c, color: "mute", size: 1.5 });
    return new Chart(host, {
      height: 170, aria: "Histogram of the pixel values shown on the map",
      x: { min: layer.lo, max: layer.hi, tr: f, ticks: Sky.ticks(layer, layer.lo, layer.hi, 4).map((t) => t.v), fmt: (v) => F.num(v, 3) },
      y: { min: 0, max: top * 1.08 || 1, fmt: (v) => (v >= 1000 ? `${F.num(v / 1000, 3)}k` : F.num(v, 3)) },
      series, snap: xs,
      tip: (x, i) => ({ title: `${F.num(edges[i], 3)} to ${F.withUnit(edges[i + 1], layer.unit, 3)}`,
        rows: [["s1", "bar", F.int(main.c[i]), h.keep ? "unmasked pixels" : "pixels"], ...(h.keep ? [["mute", "", F.int(h.all.c[i]), "whole sky"]] : [])] }),
    });
  }
  function renderColInfo(it) {
    const box = $("colinfo");
    if (!box) return;
    const col = findCol(it, state.col), hc = headerCol(it, col.table, col.name), layer = col.layer ? LAY[state.layerId] : null;
    const variant = col.variants ? col.variants.find(([, id]) => id === state.layerId) : null, smoothed = variant && !variant[2] && variant[1] !== col.layer;
    const kids = [el("h3", {}, el("code", { text: col.name }), ` · ${col.short}`)], side = [];
    if (layer && layer.origin === "made") kids.push(el("div", {}, el("span", { class: "made", text: "Made for this page" }),
      el("span", { class: "col-short", text: variant && variant[2] ? `  ${variant[2]}` : smoothed ? `  smoothed to ${variant[0]}` : col.viewNote ? `  ${col.viewNote}` : "" })));
    for (const p of col.long || []) kids.push(el("p", {}, rich(p)));
    const kv = [];
    if (hc) kv.push(["Stored as", formOf(hc.format)], ["Unit in the file", hc.unit && hc.unit !== "none" ? hc.unit : "none"]);
    if (layer) {
      const nn = nativeNside(it), ns = layer.nside, wide = F.angle(HP.pixelArcmin(ns) / 60);
      kv.push(["Shown here", smoothed ? `smoothed to ${variant[0]}, on ${F.int(HP.npix(ns))} points` : layer.native === "rms" ? `the spread inside blocks of ${F.int((nn / ns) ** 2)} file pixels, each ${wide} wide`
        : nn && ns < nn ? `averaged in blocks of ${F.int((nn / ns) ** 2)} file pixels, each ${wide} wide` : "every pixel"]);
    }
    if (kv.length) kids.push(el("dl", { class: "kv" }, kv.map(([k, v]) => [el("dt", { text: k }), el("dd", { text: v })])));
    if (layer && layer.kind === "mask") side.push(el("dl", { class: "kv" }, el("dt", { text: "Pixels set to 1" }), el("dd", { text: layer.stats.n_kept ? `${F.int(layer.stats.n_kept)} of ${F.int(layer.stats.n)} (${F.pct(layer.stats.kept, 2)})` : F.pct(layer.stats.kept, 2) })));
    let histHost = null;
    if (layer && layer.kind !== "mask") {
      side.push(statsTable(layer));
      histHost = el("div", {});
      const out = (layer.hist.keep || layer.hist.all), beyond = out.under + out.over;
      side.push(el("div", {}, el("span", { class: "label", text: "Values on the map as shown" }), histHost,
        beyond ? el("p", { class: "col-short", text: `${F.int(beyond)} shown pixels fall outside this range.` }) : null));
    }
    if (col.table.chart === "beam") kids.push(el("p", { class: "aside", text: "The curve is drawn in the card below the map." }));
    box.classList.toggle("solo", !side.length);
    put(box, el("div", {}, kids), side.length ? el("div", {}, side) : null);
    if (histHost) histogram(histHost, layer);
  }

  // ------------------------------------------------------------ spectra
  const ANGLES = [90, 30, 10, 3, 1, 1 / 3, 1 / 6, 1 / 12];
  function renderSpectrum(it) {
    const id = state.item, S = D.spectra, o = state.spec, tb = $("toolbar"), host = $("plot");
    const kids = [];
    const check = (label, key) => { const input = el("input", { type: "checkbox", id: `spec-${key}` }); input.checked = o[key]; input.addEventListener("change", () => { o[key] = input.checked; renderSpectrum(it); }); return el("label", {}, input, label); };
    const topAxis = { label: "Angular size", ticks: ANGLES.map((a) => ({ at: 180 / a, text: F.angle(a) })) };
    const xLog = { min: 1.8, max: 2700, log: true, label: "Multipole ℓ", ticks: [2, 5, 10, 20, 50, 100, 200, 500, 1000, 2000], fmt: (v) => String(v), top: topAxis };
    if (id !== "bb") kids.push(tool("Multipole axis", seg([["Stretched (log)", true], ["Even (linear)", false]], o.logx, (v) => { o.logx = v; renderSpectrum(it); })));
    if (id === "theory") {
      const th = { ...S.theory, pp: S.theory.pp.map((v) => v * 1e7) }, parts = [["tt", "TT, temperature (µK²)"], ["te", "TE, temperature × E-mode (µK²)"], ["ee", "EE, E-mode (µK²)"], ["bb", "BB, B-mode (µK²)"], ["pp", "PP, lensing (× 10⁻⁷, no unit)"]];
      const lastNonZero = (k) => th.l[th[k].reduce((b, v, i) => (v !== 0 ? i : b), 0)];
      const hosts = parts.map(() => el("div", {}));
      put(host, el("div", { class: "pair" }, parts.map(([k, label], i) => el("div", {}, el("span", { class: "sublabel", text: label }), hosts[i]))));
      parts.forEach(([k], i) => {
        const ys = th[k], lo = Math.min(...ys), hi = Math.max(...ys), pad = (hi - lo) * 0.06;
        new Chart(hosts[i], { height: 190, aria: `Best-fit ${k.toUpperCase()} spectrum`,
          x: o.logx ? { ...xLog, top: null, label: i > 2 ? "Multipole ℓ" : "" } : { min: 0, max: 2550, label: i > 2 ? "Multipole ℓ" : "" },
          y: { min: lo < 0 ? lo - pad : 0, max: hi + pad, fmt: (v) => F.num(v, 2) },
          series: [{ kind: "line", x: th.l, y: ys, color: "s2" }], snap: th.l,
          tip: (x, j) => ({ title: `ℓ = ${x} · about ${F.angle(180 / x)}`, rows: [["s2", "", F.num(ys[j], 4), k.toUpperCase()]] }) });
      });
      put(tb, ...kids);
      $("stage-note").textContent = `Five curves on five axes, because their sizes differ by many orders of magnitude. In the file the BB column is zero above ℓ = ${lastNonZero("bb")} and the PP column above ℓ = ${lastNonZero("pp")}: those were not computed further.`;
      return;
    }
    const th = S.theory, series = [], snap = [];
    let ymin = 1e9, ymax = -1e9;
    const grow = (v) => { if (v < ymin) ymin = v; if (v > ymax) ymax = v; };
    if (id === "bb") {
      const b = S.bb;
      series.push({ name: "Best-fit model", kind: "line", x: th.l.slice(0, 29), y: th.bb.slice(0, 29), color: "s2" },
        { name: "Measured", kind: "dots", x: b.l, y: b.d, lo: b.e, hi: b.e, color: "s1", size: 3 });
      b.d.forEach((v, i) => { grow(v - b.e[i]); grow(v + b.e[i]); });
      put(host, el("div", {}));
      new Chart(host.firstChild, { height: 340, aria: "B-mode power spectrum at multipoles 2 to 29",
        x: { min: 1, max: 30, label: "Multipole ℓ", ticks: [2, 5, 10, 15, 20, 25, 29], fmt: (v) => String(v), top: { label: "Angular size", ticks: [90, 30, 18, 9, 6.2].map((a) => ({ at: 180 / a, text: F.angle(a) })) } },
        y: { min: ymin - 0.01, max: ymax + 0.01, label: "Dℓ (µK²)", fmt: (v) => F.num(v, 2) }, series, snap: b.l,
        tip: (x, i) => ({ title: `ℓ = ${x} · about ${F.angle(180 / x)}`, rows: [["s1", "dot", `${F.num(b.d[i], 3)} ± ${F.num(b.e[i], 2)} µK²`, "measured"], ["s2", "", `${F.num(th.bb[th.l.indexOf(x)], 2)} µK²`, "model"]] }) });
      put(tb, ...kids);
      return;
    }
    const sp = S[id], est = S.estimate, hasEst = id !== "te";
    const lowN = sp.full.l.findIndex((l) => l >= 30), low = { l: sp.full.l.slice(0, lowN), d: sp.full.d.slice(0, lowN), lo: sp.full.lo.slice(0, lowN), hi: sp.full.hi.slice(0, lowN) };
    kids.push(tool("Show", el("div", { class: "checks" }, check("Single multipoles", "full"), check("Binned", "binned"), check("Best-fit model", "fit"), hasEst ? check("This page's estimate from the map file", "est") : null)));
    if (o.full) series.push({ name: "One multipole each, ℓ ≥ 30", kind: "dots", x: sp.full.l.slice(lowN), y: sp.full.d.slice(lowN), color: "mute", size: 1.1 });
    if (o.fit) { series.push({ name: "Best-fit model", kind: "line", x: th.l, y: th[id], color: "s2" }); th[id].forEach(grow); }
    if (o.binned) {
      series.push({ name: "Measured, binned", kind: "dots", x: sp.binned.l, y: sp.binned.d, lo: sp.binned.lo, hi: sp.binned.hi, color: "s1", size: 2.6 });
      sp.binned.d.forEach((v, i) => { grow(v - sp.binned.lo[i]); grow(v + sp.binned.hi[i]); });
    }
    series.push({ name: "Measured, ℓ below 30", kind: "dots", x: low.l, y: low.d, lo: low.lo, hi: low.hi, color: "s1", size: 2.2 });
    low.d.forEach((v, i) => { grow(v - low.lo[i]); grow(v + low.hi[i]); });
    const estOn = o.est && hasEst;
    if (estOn) { const ys = est[id]; series.push({ name: "Estimated here from the map file", kind: "dots", hollow: true, x: est.l.filter((_, i) => ys[i] !== null), y: ys.filter((v) => v !== null), color: "s3", size: 3.4 }); ys.forEach((v) => v !== null && grow(v)); }
    snap.push(...low.l, ...sp.binned.l);
    const pad = (ymax - ymin) * 0.05;
    put(host, el("div", {}));
    new Chart(host.firstChild, { height: 400, aria: `${id.toUpperCase()} power spectrum`,
      x: o.logx ? xLog : { min: 0, max: id === "tt" ? 2550 : 2030, label: "Multipole ℓ", top: { label: "Angular size", ticks: [1, 1 / 3, 1 / 6, 1 / 10, 1 / 12].map((a) => ({ at: 180 / a, text: F.angle(a) })) } },
      y: { min: id === "tt" ? Math.min(0, ymin - pad) : ymin - pad, max: ymax + pad, label: "Dℓ (µK²)", fmt: (v) => F.num(v, 3) },
      series, snap, marks: o.logx ? [{ x: 29.5, text: "ℓ = 30: method changes" }] : [],
      tip: (x, i) => {
        const title = `ℓ ${i < low.l.length ? "= " + x : "≈ " + F.num(x, 4)} · about ${F.angle(180 / x)}`;
        if (i < low.l.length) return { title, rows: [["s1", "dot", `${F.num(low.d[i], 4)} µK²`, `+${F.num(low.hi[i], 3)} / −${F.num(low.lo[i], 3)}`], ["s2", "", `${F.num(th[id][th.l.indexOf(x)], 4)} µK²`, "model"]] };
        const j = i - low.l.length, rows = [["s1", "dot", `${F.num(sp.binned.d[j], 4)} ± ${F.num(sp.binned.hi[j], 2)} µK²`, "measured"], ["s2", "", `${F.num(sp.binned.fit[j], 4)} µK²`, "model"]];
        if (estOn) { const k = est.l.reduce((b, l, q) => (Math.abs(l - x) < Math.abs(est.l[b] - x) ? q : b), 0); if (est[id][k] !== null) rows.push(["s3", "ring", `${F.num(est[id][k], 4)} µK²`, `from the map, ℓ ${est.lo[k]}–${est.hi[k]}`]); }
        return { title, rows };
      } });
    put(tb, ...kids);
    $("stage-note").textContent = estOn
      ? `The hollow points were worked out on this page from the SMICA map file: the map's own power outside the common mask, less the noise seen in the half-mission difference, corrected for the blur. A rough method. It runs high above about ℓ = 1000, where faint point sources left in the map add power.`
      : "Grey points beyond the edges of the plot are not drawn. Hover or use the arrow keys to read values.";
  }
  function renderSpecInspect(it) {
    const parts = [el("div", { class: "tbl-head" }, el("h3", { text: "Columns in the file" }), el("p", { text: (D.spectra.first_lines[state.item === "theory" ? "theory" : state.item === "bb" ? "bb_lowl" : `${state.item}_binned`] || "").trim() }))];
    parts.push(el("div", { class: "cols" }, it.columns.map((c) => el("button", { type: "button", "aria-pressed": String(c.name === state.col), onclick: () => { state.col = c.name; renderSpecInspect(it); } },
      el("span", { class: "col-name", text: c.name }), el("span", { class: "col-short", text: c.short })))));
    const col = it.columns.find((c) => c.name === state.col) || it.columns[0];
    $("colinfo").classList.add("solo");
    put($("colinfo"), el("div", {}, el("h3", {}, el("code", { text: col.name }), ` · ${col.short}`), col.long.map((p) => el("p", {}, rich(p)))));
    put($("inspect"), ...parts);
  }

  // ------------------------------------------------------------ saved areas
  // Kept with the page when it is open on claude.ai, so they can be read back and analysed at full
  // resolution; kept in this browser only when the page is opened as a plain file.
  const Saved = (() => {
    const KEY = "planck-explorer-areas", FULL = ["n_total", "n_unmasked", "mean_uK", "std_uK", "noise_uK", "min_uK", "max_uK"];
    let db = null, list = [], note = "", readOnly = false;
    const subs = new Set(), tell = () => subs.forEach((fn) => fn());
    const num = (v, lo, hi) => (typeof v === "number" && isFinite(v) ? Math.max(lo, Math.min(hi, v)) : null);
    // Whatever is stored is treated as untrusted: only known fields of the right type are kept.
    function clean(d, id) {
      if (!d || typeof d !== "object") return null;
      const l = num(d.l, 0, 360), b = num(d.b, -90, 90), r = num(d.r, 1, 90);
      if (l === null || b === null || r === null) return null;
      const out = { id: String(id), name: String(d.name || "Unnamed").slice(0, 60), l, b, r, created: num(d.created, 0, 1e15) || 0 };
      if (d.full && typeof d.full === "object") {
        out.full = {};
        for (const k of FULL) if (typeof d.full[k] === "number" && isFinite(d.full[k])) out.full[k] = d.full[k];
        if (typeof d.full.date === "string") out.full.date = d.full.date.slice(0, 20);
      }
      return out;
    }
    const sort = () => list.sort((p, q) => p.created - q.created || (p.id < q.id ? -1 : 1));
    function local() {
      try { return (JSON.parse(localStorage.getItem(KEY) || "[]") || []).map((d, i) => clean(d, d && d.id ? d.id : `local-${i}`)).filter(Boolean); } catch (e) { return []; }
    }
    function keep() { try { localStorage.setItem(KEY, JSON.stringify(list)); } catch (e) { /* storage may be off; the list still works for this visit */ } }
    async function start() {
      list = local(); sort(); tell();
      if (!(window.claude && typeof window.claude.use === "function")) return;
      let store = null;
      try { store = await window.claude.use("db"); } catch (e) { store = null; }
      if (!store) return;
      db = store; list = []; note = "Loading the saved list…"; tell();
      const slow = setTimeout(() => { note = "The saved list cannot be reached yet."; tell(); }, 10000);
      db.collection("areas").onSnapshot((snap) => {
        if (!snap.metadata || !snap.metadata.fromCache) clearTimeout(slow);
        note = "";
        list = snap.docs.map((d) => clean(d.data(), d.id)).filter(Boolean); sort(); tell();
      }, (err) => { clearTimeout(slow); readOnly = true; note = `The saved list is not available here (${err && err.code ? err.code : "unknown"}).`; tell(); });
    }
    async function add(area, name) {
      const doc = { name: String(name || "").trim().slice(0, 60) || `Area ${list.length + 1}`, l: Number(area.l.toFixed(3)), b: Number(area.b.toFixed(3)), r: area.r, created: Date.now() };
      if (!db) { list.push(clean(doc, `local-${doc.created}`)); sort(); keep(); tell(); return; }
      try { await db.collection("areas").doc().set(doc); }
      catch (e) {
        if (e && e.code === "invalid_argument") { readOnly = true; note = "This copy of the page is read-only, so areas cannot be saved in it."; } else note = "Saving did not work. Try again in a moment.";
        tell();
      }
    }
    async function remove(id) {
      if (!db) { list = list.filter((a) => a.id !== id); keep(); tell(); return; }
      try { await db.doc(`areas/${id}`).delete(); } catch (e) { note = "Removing did not work. Try again in a moment."; tell(); }
    }
    return { start, add, remove, watch: (fn) => subs.add(fn), all: () => list, shared: () => !!db, note: () => note, readOnly: () => readOnly };
  })();

  // ------------------------------------------------------------ the selected area
  // An area is a disk on the sky: centre (l, b) and radius r, all in degrees.
  let vec256 = null, areaToken = 0, areaTimer = 0;
  const MEASURES = {
    mean: { label: "Average", unit: "µK", low: () => "as cold or colder", high: () => "as warm or warmer" },
    contrast: { label: "Against its ring", unit: "µK", low: (one) => `as far below ${one ? "its" : "their"} ring`, high: (one) => `as far above ${one ? "its" : "their"} ring` },
    spread: { label: "Spread", unit: "µK", low: () => "as smooth or smoother", high: () => "as rough or rougher" },
    dust: { low: () => "as free of dust or freer", high: () => "as dusty or dustier" },
    glow: { low: () => "as faint or fainter", high: () => "as bright or brighter" },
  };
  function setArea(area, settled = true) {
    state.area = { l: ((area.l % 360) + 360) % 360, b: Math.max(-90, Math.min(90, area.b)), r: Math.max(1, Math.min(90, Math.round(area.r * 10) / 10)) };
    sky.pin = [state.area.l, state.area.b]; sky.probeRadius = state.area.r; sky.drawOver();
    const card = $("area-card");
    if (!card) return;
    areaHead(card);
    clearTimeout(areaTimer);
    if (settled) fillArea(card); else areaTimer = setTimeout(() => fillArea(card), 220);
  }
  function setPin(lb) { setArea({ l: lb[0], b: lb[1], r: state.area ? state.area.r : 10 }); }
  function areaHead(card) {
    const a = state.area, head = card.querySelector(".area-head");
    head.hidden = !a;
    if (!a) return;
    const sq = Area.squareDegrees(a.r), slider = $("area-radius");
    const round3 = (x) => Number(x.toPrecision(3));
    $("area-summary").textContent = `Centre l ${a.l.toFixed(2)}°, b ${F.deg(a.b, 2)} · radius ${F.num(a.r, 3)}° · ${F.int(round3(sq))} square degrees (${F.num((100 * sq) / Area.squareDegrees(180), 2)}% of the sky) · about ${F.int(round3(sq / (Area.squareDegrees(180) / HP.npix(2048))))} pixels of the file`;
    $("area-radius-text").textContent = `${F.num(a.r, 3)}°`;
    if (document.activeElement !== slider) slider.value = String(a.r);
    renderSaved();
  }
  function rankLine(values, x, m) {
    const k = Area.rank(values, x), low = k.lo <= k.hi, count = low ? k.lo : k.hi, one = count <= 1;
    return `${count ? F.int(count) : "None"} of ${F.int(k.n)} same-size areas ${one ? "is" : "are"} ${(low ? m.low : m.high)(one)}${count ? ` (${F.num((100 * count) / k.n, 2)}%)` : ""}`;
  }
  async function fillArea(card) {
    const body = card.querySelector(".area-body"), a = state.area, token = ++areaToken;
    if (!a) return;
    const alive = () => token === areaToken && card.isConnected;
    try {
      const cmp = await Area.compare(a, alive);
      if (!cmp || !alive()) return;
      const own = cmp.own;
      if (!(own.clear > 0)) { put(body, el("p", { class: "em", text: "This area lies entirely inside the common mask, so there is no usable sky in it." })); return; }
      const [T, M, ...freq] = await Promise.all([Store.get("smica.I_STOKES"), Store.get("mask_int.TMASK"), ...C.FREQS.map((q) => Store.get(`f${q}.I_STOKES`))]);
      const inside = await Area.means(a, freq);
      if (!alive()) return;

      // --- how it ranks
      const rows = [
        ["Average temperature", `${F.num(own.mean, 3)} µK`, rankLine(cmp.mean, own.mean, MEASURES.mean)],
        ["Against the ring just outside it", own.contrast === null ? "–" : `${own.contrast > 0 ? "+" : ""}${F.num(own.contrast, 3)} µK`, own.contrast === null ? "Too much of the ring is masked." : rankLine(cmp.contrast, own.contrast, MEASURES.contrast)],
        ["Spread from pixel to pixel", `${F.num(own.spread, 3)} µK`, rankLine(cmp.spread, own.spread, MEASURES.spread)],
        ["Dust (857 GHz brightness)", `${F.num(own.dust, 3)} MJy/sr`, rankLine(cmp.dust, own.dust, MEASURES.dust)],
        ["Low-frequency glow (30 GHz less the cleaned map)", `${F.num(own.sync, 3)} µK`, rankLine(cmp.sync, own.sync, MEASURES.glow)],
      ];
      const histHost = el("div", {}), segHost = el("div", {});
      const drawHist = () => {
        const key = state.areaMeasure, m = MEASURES[key], vals = cmp[key], x = own[key];
        put(segHost, seg(Object.entries(MEASURES).map(([k, v]) => [v.label, k]), key, (k) => { state.areaMeasure = k; drawHist(); }));
        if (x === null || !vals.length) { put(histHost, el("p", { class: "col-short", text: "Too much of the ring is masked to compare." })); return; }
        let lo = Math.min(x, ...vals), hi = Math.max(x, ...vals);
        const pad = (hi - lo) * 0.04 || 1; lo -= pad; hi += pad;
        const nb = 36, counts = new Array(nb).fill(0), xs = counts.map((_, i) => lo + ((hi - lo) * (i + 0.5)) / nb);
        for (const v of vals) counts[Math.min(nb - 1, Math.floor(((v - lo) / (hi - lo)) * nb))]++;
        new Chart(histHost, { height: 200, aria: `How ${m.label.toLowerCase()} is spread over same-size areas across the sky`,
          x: { min: lo, max: hi, label: `${m.label} inside each area (${m.unit})`, fmt: (v) => F.num(v, 3) }, y: { min: 0, max: Math.max(...counts) * 1.12, fmt: (v) => F.num(v, 3) },
          series: [{ kind: "bars", x: xs, y: counts, color: "s1" }], snap: xs, marks: [{ x, text: "this area", side: x > (lo + hi) / 2 ? "left" : "right" }],
          tip: (q, i) => ({ title: `${F.num(lo + ((hi - lo) * i) / nb, 3)} to ${F.num(lo + ((hi - lo) * (i + 1)) / nb, 3)} ${m.unit}`, rows: [["s1", "bar", F.int(counts[i]), "areas"]] }) });
      };

      // --- average temperature in rings around the centre (finer map, unmasked pixels only)
      if (!vec256) vec256 = HP.pixelVectors(256);
      const ext = Math.min(180, Math.max(20, Math.ceil(2.5 * a.r))), step = ext > 90 ? 2 : 1, nr = Math.ceil(ext / step);
      const c = Sky.unit(a.l, a.b), cosMax = Math.cos(ext * D2R), sum = new Float64Array(nr), cnt = new Uint32Array(nr), tot = new Uint32Array(nr), v = vec256;
      for (let p = 0; p < T.length; p++) {
        const d = c[0] * v[3 * p] + c[1] * v[3 * p + 1] + c[2] * v[3 * p + 2];
        if (d < cosMax) continue;
        const k = Math.min(nr - 1, Math.floor((Math.acos(Math.min(1, d)) * R2D) / step));
        tot[k]++;
        if (M[p] >= 0.9) { sum[k] += T[p]; cnt[k]++; }
      }
      const xs = [], ring = [], disk = [];
      let s = 0, m = 0, peak = 40;
      for (let k = 0; k < nr; k++) { s += sum[k]; m += cnt[k]; xs.push((k + 0.5) * step); ring.push(cnt[k] ? sum[k] / cnt[k] : null); disk.push(m ? s / m : null); }
      for (const y of [...ring, ...disk]) if (y !== null) peak = Math.max(peak, Math.abs(y));
      const top = Math.ceil(peak / 20) * 20, ringHost = el("div", {});

      put(body, el("div", { class: "area-grid" },
        el("div", {},
          el("h4", { text: "How it ranks among same-size areas across the sky" }),
          el("p", { class: "col-short", text: `${F.pct(1 - own.clear, 1)} of this area is inside the common mask and is left out. It is compared with ${F.int(cmp.mean.length)} areas of the same size, spread evenly over the sky, that are at least 70% clear of the mask.` }),
          el("table", { class: "rank" }, el("tbody", {}, rows.map(([k, val, where]) => el("tr", {}, el("td", { text: k }), el("td", { text: val }), el("td", { text: where }))))),
          a.r > 30 ? el("p", { class: "col-short", text: "At this size the comparison areas overlap heavily. There are only a handful of independent ones on the whole sky, so the rankings say little." }) : null,
          segHost, histHost),
        el("div", {},
          el("h4", { text: "Average temperature in rings around its centre" }), ringHost,
          el("h4", { text: "Average brightness inside it, map by map" }),
          el("table", { class: "stats" }, el("thead", {}, el("tr", {}, el("th", { text: "" }), el("th", { text: "As measured" }), el("th", { text: "Less the cleaned map" }))),
            el("tbody", {}, C.FREQS.map((q, i) => { const u = LAY[`f${q}.I_STOKES`].unit; return el("tr", {}, el("td", { text: `${Number(q)} GHz` }), el("td", { text: F.withUnit(inside[i], u, 4) }), el("td", { text: u === "µK" ? F.withUnit(inside[i] - own.mean, u, 3) : "" })); }))),
          el("p", { class: "col-short", text: "Up to 353 GHz each map holds the background as well as the Galaxy. Taking the cleaned map's average off leaves what the Galaxy and the map's own zero level add." }))));
      drawHist();
      new Chart(ringHost, { height: 230, aria: "Average temperature in rings around the centre of the area",
        x: { min: 0, max: ext, label: "Angle from the centre (degrees)", fmt: (q) => `${q}°` }, y: { min: -top, max: top, label: "µK", fmt: (q) => F.num(q, 3) },
        series: [{ name: `Average in each ${step}° ring`, kind: "line", x: xs, y: ring, color: "s1" }, { name: "Average of everything inside", kind: "line", x: xs, y: disk, color: "s2" }], snap: xs,
        marks: [{ x: a.r, text: "edge of the area", side: a.r > ext / 2 ? "left" : "right" }],
        tip: (x, i) => ({ title: `${i * step}° to ${(i + 1) * step}° from the centre`, rows: [["s1", "", ring[i] === null ? "all masked" : `${F.num(ring[i], 3)} µK`, `ring · ${F.int(cnt[i])} of ${F.int(tot[i])} pixels unmasked`], ["s2", "", disk[i] === null ? "–" : `${F.num(disk[i], 3)} µK`, `inside ${(i + 1) * step}°`]] }) });
    } catch (e) { fatal(e); }
  }
  // The saved list and the hand-over snippet. Names come from storage, so they are only ever set as text.
  function renderSaved() {
    const host = $("area-saved");
    if (!host) return;
    const a = state.area, list = Saved.all(), old = $("area-name"), typed = old ? old.value : "", hadFocus = old && document.activeElement === old;
    sky.saved = list; sky.drawOver();
    const name = el("input", { type: "text", id: "area-name", placeholder: "Name for this area", maxlength: "60", "aria-label": "Name for this area" });
    name.value = typed;
    const save = el("button", { type: "button", class: "ghost", text: "Save this area", onclick: () => { if (!state.area) return; const typed = name.value; name.value = ""; Saved.add(state.area, typed); } });
    save.disabled = !a || Saved.readOnly();
    name.addEventListener("keydown", (e) => { if (e.key === "Enter") save.click(); });
    const code = a ? `# Galactic l, b and radius in degrees\nimport numpy as np, healpy as hp\nvec = hp.ang2vec(${a.l.toFixed(3)}, ${a.b.toFixed(3)}, lonlat=True)\nrows = hp.query_disc(2048, vec, np.radians(${a.r}), nest=True)   # row numbers of this area in the Planck files` : "";
    const copy = (text, btn) => { const done = () => { const t = btn.textContent; btn.textContent = "Copied"; setTimeout(() => { btn.textContent = t; }, 1400); };
      try { navigator.clipboard.writeText(text).then(done).catch(() => {}); } catch (e) { /* select the text by hand instead */ } };
    const copyCode = el("button", { type: "button", class: "ghost", text: "Copy" }), copyList = el("button", { type: "button", class: "ghost", text: "Copy the list" });
    copyCode.addEventListener("click", () => copy(code, copyCode));
    copyList.addEventListener("click", () => copy(JSON.stringify(list.map(({ name: n, l, b, r }) => ({ name: n, l, b, r })), null, 1), copyList));
    put(host,
      el("h4", { text: "Saved areas" }),
      el("p", { class: "col-short", text: Saved.shared() ? "Saved with this page. Claude can read this list and work the areas out at full resolution from the original files." : "Saved in this browser only. Use Copy the list to hand them on for analysis at full resolution." }),
      el("div", { class: "probe-ctl" }, name, save, list.length ? copyList : null),
      Saved.note() ? el("p", { class: "col-short", text: Saved.note() }) : null,
      list.length ? el("div", { class: "saved-list" }, list.map((s) => el("div", { class: "saved-row" },
        el("b", { text: s.name }), el("span", { class: "mono", text: `l ${s.l.toFixed(2)}°, b ${F.deg(s.b, 2)}, radius ${F.num(s.r, 3)}°` }),
        el("button", { type: "button", class: "ghost", text: "Show", onclick: () => { sky.setView({ l0: s.l, b0: s.b }); setArea(s); } }),
        Saved.readOnly() ? null : el("button", { type: "button", class: "ghost", text: "Remove", onclick: () => Saved.remove(s.id) }),
        s.full && s.full.mean_uK !== undefined ? el("span", { class: "full", text: `At full resolution${s.full.date ? ` (${s.full.date})` : ""}: average ${F.num(s.full.mean_uK, 4)} µK over ${F.int(s.full.n_unmasked || 0)} unmasked pixels of ${F.int(s.full.n_total || 0)}`
          + (s.full.std_uK !== undefined ? `, spread ${F.num(s.full.std_uK, 4)} µK` : "") + (s.full.noise_uK !== undefined ? `, noise ${F.num(s.full.noise_uK, 3)} µK per pixel` : "") + "." }) : null)))
        : el("p", { class: "col-short", text: "Nothing saved yet. Place an area, give it a name and press Save this area." }),
      a ? el("div", {}, el("div", { class: "probe-ctl" }, el("h4", { text: "The same area in Python" }), copyCode), el("pre", { class: "snippet", text: code })) : null);
    if (hadFocus) name.focus();
  }
  function areaCard() {
    const jump = (label, a) => el("button", { type: "button", class: "ghost", text: label, onclick: () => { sky.setView({ l0: a.l, b0: a.b }); setArea(a); } });
    const slider = el("input", { type: "range", id: "area-radius", min: "1", max: "90", step: "0.5", value: String(state.area ? state.area.r : 10), "aria-label": "Radius of the area in degrees" });
    slider.addEventListener("input", () => { if (state.area) setArea({ ...state.area, r: Number(slider.value) }, false); });
    const card = el("div", { class: "card full", id: "area-card" },
      el("h3", { text: "Selected area" }),
      el("p", {}, "Pick a round patch of sky and see how it compares with the rest. Click the map to place one, or press Draw above the map and drag from its centre outwards. The dashed circle on the map is the area."),
      el("div", { class: "probe-ctl" }, el("span", { class: "label", text: "Try" }), D.candidates.map((cd) => jump(`feature ${cd.id}${cd.note ? ` (${cd.note})` : ""}`, { l: cd.lb[0], b: cd.lb[1], r: cd.radius }))),
      el("div", { class: "area-head", hidden: true }, el("p", { class: "em", id: "area-summary" }),
        el("div", { class: "probe-ctl" }, el("label", { for: "area-radius", text: "Radius" }), slider, el("b", { id: "area-radius-text" }))),
      el("div", { class: "area-body" }, state.area ? el("p", { class: "col-short", text: "Working it out…" }) : el("p", { class: "em", text: "No area yet." })),
      el("div", { class: "area-saved", id: "area-saved" }),
      el("p", { class: "note" }, "A ranking is not a probability. Every sky has a coldest patch and a warmest one, and you chose this place after looking at the map. Whether a patch is stranger than chance allows can only be judged against many simulated skies, searched in exactly the same way. The rankings here use the maps averaged to 27′ pixels."),
      el("p", {}, "Features 2, 3, 7 and 10 are the four places a 2011 search of the older WMAP data singled out (Feeney, Johnson, Mortlock and Peiris), at the sizes that paper fitted. Its conclusion was that the data did not favour collisions."));
    // The card is filled once it is on the page.
    setTimeout(() => { if (!card.isConnected) return; areaHead(card); renderSaved(); if (state.area) fillArea(card); });
    return card;
  }

  // ------------------------------------------------------------ cards under the bench
  function cutoutCard() {
    const fld = D.facts.cutout, span = (fld.npx * fld.arcmin_per_px) / 60;
    const TEXT = {
      "cut.smica_I": "Temperature at full detail. The blobs are real signal; the smallest are about 5′, the width of the blur.",
      "cut.smica_Q": "Q at full detail: pixel noise. No pattern survives at this scale.",
      "cut.hmdiff_I": "The noise in the temperature map (half-mission difference) on the same colour scale as the temperature. It is barely visible.",
      "cut.f143_I": "The raw 143 GHz channel. Nearly the same picture as the cleaned map, a little blurrier (7′ against 5′) and a little noisier.",
    };
    const canvas = el("canvas", { width: fld.npx, height: fld.npx, role: "img", "aria-label": "Patch of sky at full resolution" });
    const read = el("div", { class: "readout" }), words = el("p", {}), segHost = el("div", {});
    let values = null;
    const paint = async () => {
      const layer = LAY[state.cut];
      values = await Store.get(state.cut);
      const cidx = Sky.colorIndex(layer, values, layer.lo, layer.hi), lut = Colors.table(layer.kind).full, ctx = canvas.getContext("2d"), img = ctx.createImageData(fld.npx, fld.npx), px = new Uint32Array(img.data.buffer);
      for (let i = 0; i < px.length; i++) px[i] = lut[cidx[i]];
      ctx.putImageData(img, 0, 0);
      words.textContent = TEXT[state.cut];
      put(read, el("span", { text: `Colours span ${F.num(layer.lo, 3)} to ${F.withUnit(layer.hi, layer.unit, 3)}. Move over the patch to read values.` }));
      put(segHost, seg([["Temperature", "cut.smica_I"], ["Q", "cut.smica_Q"], ["Temperature noise", "cut.hmdiff_I"], ["143 GHz", "cut.f143_I"]], state.cut, (v) => { state.cut = v; paint().catch(fatal); }));
    };
    canvas.addEventListener("pointermove", (e) => {
      if (!values) return;
      const r = canvas.getBoundingClientRect(), i = Math.min(fld.npx - 1, Math.floor(((e.clientX - r.left) / r.width) * fld.npx)), j = Math.min(fld.npx - 1, Math.floor(((e.clientY - r.top) / r.height) * fld.npx));
      const dx = -(i - (fld.npx - 1) / 2) * fld.arcmin_per_px / 60, dy = -(j - (fld.npx - 1) / 2) * fld.arcmin_per_px / 60, layer = LAY[state.cut];
      put(read, el("span", {}, el("b", { text: F.stored(values[j * fld.npx + i], layer) })),
        el("span", { text: `${F.num(Math.abs(dx), 2)}° ${dx >= 0 ? "east" : "west"}, ${F.num(Math.abs(dy), 2)}° ${dy >= 0 ? "north" : "south"} of the centre` }));
    });
    redrawers.push(() => paint().catch(fatal));
    paint().catch(fatal);
    return el("div", { class: "card full" }, el("h3", { text: "One patch at full resolution" }),
      el("p", {}, `The whole-sky view above averages the file's pixels in blocks. This patch does not: it is ${F.num(span, 2)}° across, centred on the Cold Spot (l ${fld.l}°, b ${F.deg(fld.b, 0)}), and sampled every ${fld.arcmin_per_px}′, finer than the file's own ${F.num(HP.pixelArcmin(2048), 3)}′ pixels. North is up and Galactic longitude increases to the left.`),
      el("div", { class: "cut" }, canvas, el("div", { class: "cut-side" }, segHost, words, read)));
  }
  function beamCard() {
    const b = D.beam, host = el("div", {});
    const card = el("div", { class: "card full" }, el("h3", { text: "Table 2: how much of each scale survives the blur" }),
      el("p", {}, `${F.int(b.rows)} rows, one per multipole from 0 to ${F.int(b.rows - 1)}. The first rows of `, el("code", { text: "INT_BEAM" }), ` read ${b.first.int.map((v) => F.num(v, 5)).join(", ")}: zero for ℓ = 0 and 1, then essentially 1.`),
      el("p", {}, `The polarisation curve is cut to zero above ℓ = ${F.int(b.pol_last)} and the temperature curve reaches zero at ℓ = ${F.int(b.int_last)}. The maps hold nothing finer than that.`), host);
    new Chart(host, { height: 240, aria: "Beam transfer function",
      x: { min: 0, max: 4096, label: "Multipole ℓ", top: { label: "Angular size", ticks: [1, 1 / 6, 1 / 12, 3 / 60, 2.7 / 60].map((a) => ({ at: 180 / a, text: F.angle(a) })) } },
      y: { min: 0, max: 1.05, label: "Fraction kept", fmt: (v) => F.num(v, 2) },
      series: [{ name: "INT_BEAM (temperature)", kind: "line", x: b.l, y: b.int, color: "s1" }, { name: "POL_BEAM (polarisation)", kind: "line", x: b.l, y: b.pol, color: "s2", size: 1.5 }], snap: b.l,
      tip: (x, i) => ({ title: `ℓ = ${x} · about ${F.angle(180 / Math.max(1, x))}`, rows: [["s1", "", F.num(b.int[i], 3), "temperature"], ["s2", "", F.num(b.pol[i], 3), "polarisation"]] }) });
    return card;
  }
  function noiseCard() {
    const sn = D.spectra.signal_noise, hosts = [el("div", {}), el("div", {})];
    const card = el("div", { class: "card full" }, el("h3", { text: "Signal against noise, scale by scale" }),
      el("p", {}, "Blue is the sky signal the best-fit model expects in the map as stored (after the blur). Orange is the noise, measured here from the half-mission difference outside the masks. Where blue is above orange, a single pattern of that size is measured better than the noise; where it is below, only averages over many patterns are."),
      el("div", { class: "pair" }, el("div", {}, el("span", { class: "sublabel", text: "Temperature (TT)" }), hosts[0]), el("div", {}, el("span", { class: "sublabel", text: "E-mode polarisation (EE)" }), hosts[1])),
      el("h3", { text: "Typical size of signal and noise after smoothing" }),
      el("div", { class: "scroll" }, el("table", { class: "rows" },
        el("thead", {}, el("tr", {}, el("th", { class: "dim", text: "Smoothed to" }), ["Temperature signal", "Temperature noise", "Q or U signal", "Q or U noise"].map((t) => el("th", { text: t }))),
          el("tr", { class: "unit" }, el("th", { class: "dim", text: "" }), [0, 1, 2, 3].map(() => el("th", { text: "µK" })))),
        el("tbody", {}, D.scales.map((s) => el("tr", {}, el("td", { class: "dim", text: s.fwhm === 5 ? "5′ (as stored)" : F.angle(s.fwhm / 60) }),
          [s.t_signal, s.t_noise, s.p_signal, s.p_noise].map((v) => el("td", { text: F.num(v, 3) }))))))),
      el("p", {}, "Signal is what the best-fit model predicts; noise comes from the half-mission difference. The half-difference cannot see errors that are the same in both halves, so on the largest scales the true uncertainty in polarisation is bigger than this table says."));
    const make = (host, sig, noi, name) => new Chart(host, { height: 250, aria: `${name}: signal and noise power by multipole`,
      x: { min: 2, max: 2000, log: true, label: "Multipole ℓ", ticks: [2, 5, 10, 20, 50, 100, 200, 500, 1000, 2000], fmt: (v) => String(v) },
      y: { min: Math.pow(10, Math.floor(Math.log10(Math.min(...noi.filter((v) => v > 0), ...sig.filter((v) => v > 0))))), max: Math.pow(10, Math.ceil(Math.log10(Math.max(...sig, ...noi)))), log: true, label: "Dℓ (µK²)", fmt: (v) => F.num(v, 1) },
      series: [{ name: "Sky signal (model)", kind: "line", x: sn.l, y: sig, color: "s1" }, { name: "Noise (measured)", kind: "line", x: sn.l, y: noi, color: "s2" }], snap: sn.l,
      tip: (x, i) => ({ title: `ℓ ≈ ${F.num(x, 4)} · about ${F.angle(180 / x)}`, rows: [["s1", "", `${F.num(sig[i], 3)} µK²`, "signal"], ["s2", "", `${F.num(noi[i], 3)} µK²`, "noise"]] }) });
    make(hosts[0], sn.tt_signal, sn.tt_noise, "Temperature");
    make(hosts[1], sn.ee_signal, sn.ee_noise, "E-mode polarisation");
    return card;
  }
  function rowsCard(it) {
    const blocks = [];
    it.files.forEach((name, fi) => {
      for (const t of D.files[name].peek || []) {
        const h = D.files[name].hdus.find((x) => x.index === t.hdu), ns = h.keys && h.keys.NSIDE, o = [0, 0];
        blocks.push(el("p", { class: "em" }, el("code", { text: name }), ` · table ${t.hdu}, first ${t.rows.length} of ${F.int(h.rows)} rows`));
        blocks.push(el("div", { class: "scroll" }, el("table", { class: "rows" },
          el("thead", {}, el("tr", {}, el("th", { class: "dim", text: "Row" }), ns ? el("th", { class: "dim", text: "Points at (l, b)" }) : null, t.names.map((n) => el("th", { text: n }))),
            el("tr", { class: "unit" }, el("th", { class: "dim", text: ns ? "= pixel number" : "= multipole ℓ" }), ns ? el("th", { class: "dim", text: "" }) : null, h.columns.map((c) => el("th", { text: c.unit && c.unit !== "none" ? c.unit : "" })))),
          el("tbody", {}, t.rows.map((r, i) => {
            if (ns) HP.nest2zphi(ns, i, o);
            return el("tr", {}, el("td", { class: "dim", text: String(i) }), ns ? el("td", { class: "dim", text: `${(o[1] * R2D).toFixed(3)}°, ${F.deg(Math.asin(o[0]) * R2D, 3)}` }) : null, r.map((v) => el("td", { text: F.num(v, 4) })));
          })))));
      }
    });
    return el("div", { class: "card full" }, el("h3", { text: "The first rows, exactly as stored" }),
      el("p", {}, "A map file is a plain table. Row n holds every column's value for pixel n, and the pixel number alone says where on the sky that is. In NESTED order the first rows sit side by side on the Galactic equator at longitude 45°, inside the plane of the Galaxy."), blocks);
  }
  function headerCard(it) {
    const blocks = [], seen = new Set();
    it.files.forEach((name) => D.files[name].hdus.forEach((h) => {
      const pre = el("pre", { class: "cards" });
      for (const card of h.cards) {
        const key = card.slice(0, 8).trim(), base = key.replace(/\d+$/, ""), hit = C.keywords[key] ? key : C.keywords[base] ? base : null;
        if (hit) { seen.add(hit); pre.append(el("mark", { title: C.keywords[hit], text: card.slice(0, 8) }), card.slice(8) + "\n"); }
        else if (key === "COMMENT" || key === "") pre.append(el("span", { class: "cm", text: card + "\n" }));
        else pre.append(card + "\n");
      }
      blocks.push(el("details", { class: "hdr" }, el("summary", {}, `${it.files.length > 1 ? name + " · " : ""}Block ${h.index}: ${h.index === 0 ? "empty opening block" : "table"}`, el("span", { text: `${h.cards.length} header lines` })), pre));
    }));
    const firstTable = blocks[1] || blocks[0];
    if (firstTable) firstTable.open = true;
    return el("div", { class: "card full" }, el("h3", { text: "The header, as stored" }),
      el("p", {}, "Every block of a FITS file opens with plain-text lines of the form KEYWORD = value / comment. They say how to read the numbers that follow. The highlighted keywords are explained underneath."), blocks,
      el("dl", { class: "kwlist" }, [...seen].map((k) => el("div", {}, el("dt", { text: /^(TTYPE|TFORM|TUNIT)$/.test(k) ? `${k}n` : k }), el("dd", { text: C.keywords[k] })))));
  }
  function textRowsCard(it) {
    const S = D.spectra, id = state.item, sets = [];
    if (id === "bb") sets.push([it.files[0], ["l", "Dl", "dDl"], S.bb, ["l", "d", "e"]]);
    else if (id === "theory") sets.push([it.files[0], ["L", "TT", "TE", "EE", "BB", "PP"], S.theory, ["l", "tt", "te", "ee", "bb", "pp"]]);
    else sets.push([it.files[1], ["l", "Dl", "-dDl", "+dDl", "BestFit"], S[id].binned, ["l", "d", "lo", "hi", "fit"]], [it.files[0], ["l", "Dl", "-dDl", "+dDl"], S[id].full, ["l", "d", "lo", "hi"]]);
    const blocks = sets.map(([name, heads, data, keys]) => {
      const n = data[keys[0]].length, body = el("tbody", {});
      const fill = (count) => { put(body); for (let i = 0; i < count; i++) body.append(el("tr", {}, keys.map((k) => el("td", { text: F.num(data[k][i], 5) })))); };
      fill(Math.min(n, 12));
      const more = n > 12 ? el("button", { type: "button", class: "ghost", text: `Show all ${F.int(n)} rows`, onclick: () => { fill(n); more.remove(); } }) : null;
      return [el("p", { class: "em" }, el("code", { text: name }), ` · ${F.int(n)} rows`), el("div", { class: "tall" }, el("table", { class: "rows" }, el("thead", {}, el("tr", {}, heads.map((h) => el("th", { text: h })))), body)), more];
    });
    return el("div", { class: "card full" }, el("h3", { text: "The file as rows" }),
      el("p", {}, "These are plain text files: a first line naming the columns, then one line per multipole or per bin. Values are shown here to five significant figures."), blocks);
  }
  function paramsCard() {
    const rows = D.spectra.params, known = rows.filter((r) => C.PARAMS[r.name]), order = Object.keys(C.PARAMS), body = el("tbody", {});
    known.sort((a, b) => order.indexOf(a.name) - order.indexOf(b.name));
    const all = el("div", { class: "tall", hidden: true }, el("table", { class: "rows" }, el("thead", {}, el("tr", {}, ["Name in the file", "Value", "Label in the file"].map((h, i) => el("th", { class: i ? "" : "dim", text: h })))),
      el("tbody", {}, rows.map((r) => el("tr", {}, el("td", { class: "dim", text: r.name }), el("td", { text: F.num(r.value, 6) }), el("td", { class: "dim", text: r.latex }))))));
    for (const r of known) body.append(el("tr", {}, el("td", { class: "dim", text: C.PARAMS[r.name][0] }), el("td", { text: F.num(r.value, 5) }), el("td", { class: "dim", text: r.name }), el("td", { class: "dim", text: C.PARAMS[r.name][1] })));
    const btn = el("button", { type: "button", class: "ghost", text: `Show all ${rows.length} rows of the file`, onclick: () => { all.hidden = false; btn.remove(); } });
    return el("div", { class: "card full" }, el("h3", { text: "The numbers that matter most" }),
      el("p", {}, "The first six are the free numbers of the standard model. The rest of this short list is worked out from them."),
      el("div", { class: "scroll" }, el("table", { class: "rows" }, el("thead", {}, el("tr", {}, ["", "Value", "Name in the file", "What it is"].map((h, i) => el("th", { class: i === 1 ? "" : "dim", text: h })))), body)), btn, all);
  }
  function renderExtras(it) {
    for (const c of Chart.all) if (!c.host.isConnected) Chart.all.delete(c);
    redrawers = [];
    const make = { area: areaCard, cutout: cutoutCard, beam: beamCard, noise: noiseCard, rows: () => rowsCard(it), header: () => headerCard(it), textrows: () => textRowsCard(it) };
    const cards = it.kind === "params" ? [paramsCard()] : (it.extras || []).map((k) => make[k]());
    put($("extras"), ...cards);
  }

  // ------------------------------------------------------------ how to read these files
  function healpixDemo() {
    const canvas = el("canvas", { role: "img", "aria-label": "Globe divided into HEALPix pixels. Drag to turn it." }), out = el("p", { class: "em" }), hover = el("div", { class: "readout" });
    const st = { order: 2, scheme: "nest", l0: 35, b0: 28 };
    let zb = null, pb = null, w = 0;
    const draw = () => {
      const dpr = Math.min(window.devicePixelRatio || 1, 2), side = Math.max(120, Math.round(canvas.clientWidth * dpr));
      if (side !== w) { w = canvas.width = canvas.height = side; zb = new Float32Array(w * w); pb = new Float32Array(w * w); }
      const ns = 1 << st.order, np = HP.npix(ns), fn = st.scheme === "nest" ? HP.zphi2nest : HP.zphi2ring;
      Sky.directions({ proj: "globe", l0: st.l0, b0: st.b0, zoom: 1, pad: 3 }, w, w, zb, pb);
      const idx = new Int32Array(w * w), table = Colors.table("seq"), ctx = canvas.getContext("2d"), img = ctx.createImageData(w, w), px = new Uint32Array(img.data.buffer);
      for (let i = 0; i < idx.length; i++) idx[i] = zb[i] > 1 ? -1 : fn(ns, zb[i], pb[i]);
      const edge = Colors.table("mask").full[0];
      for (let i = 0; i < idx.length; i++) {
        const k = idx[i];
        if (k < 0) { px[i] = 0; continue; }
        const border = ((i + 1) % w && idx[i + 1] >= 0 && idx[i + 1] !== k) || (i + w < idx.length && idx[i + w] >= 0 && idx[i + w] !== k);
        px[i] = border ? edge : table.full[Math.round(30 + (200 * k) / Math.max(1, np - 1))];
      }
      ctx.putImageData(img, 0, 0);
      out.textContent = `Nside ${ns}: ${F.int(np)} pixels, each about ${F.angle(HP.pixelArcmin(ns) / 60)} across.`;
    };
    let drag = null;
    canvas.addEventListener("pointerdown", (e) => { canvas.setPointerCapture(e.pointerId); drag = [e.clientX, e.clientY]; });
    canvas.addEventListener("pointermove", (e) => {
      const r = canvas.getBoundingClientRect();
      if (drag) { const k = R2D / (r.width / 2); st.l0 += (e.clientX - drag[0]) * k; st.b0 = Math.max(-90, Math.min(90, st.b0 + (e.clientY - drag[1]) * k)); drag = [e.clientX, e.clientY]; draw(); return; }
      const lb = Sky.unproject({ proj: "globe", l0: st.l0, b0: st.b0, zoom: 1, pad: 3 / Math.min(window.devicePixelRatio || 1, 2) }, r.width, r.height, e.clientX - r.left, e.clientY - r.top);
      if (!lb) return put(hover);
      const ns = 1 << st.order, z = Math.sin(lb[1] * D2R), phi = lb[0] * D2R;
      put(hover, el("span", {}, "pixel ", el("b", { text: F.int(HP.zphi2nest(ns, z, phi)) }), " in NESTED order"), el("span", {}, "pixel ", el("b", { text: F.int(HP.zphi2ring(ns, z, phi)) }), " in RING order"));
    });
    const up = () => { drag = null; };
    canvas.addEventListener("pointerup", up); canvas.addEventListener("pointercancel", up);
    const slider = el("input", { type: "range", id: "hp-order", min: "0", max: "6", step: "1", value: String(st.order) });
    slider.addEventListener("input", () => { st.order = Number(slider.value); draw(); });
    const segHost = el("div", {});
    const segDraw = () => put(segHost, seg([["NESTED", "nest"], ["RING", "ring"]], st.scheme, (v) => { st.scheme = v; segDraw(); draw(); }));
    segDraw();
    new ResizeObserver(draw).observe(canvas);
    redrawersGlobal.push(draw);
    return el("div", { class: "card full" }, el("h3", { text: "How the sky becomes a list: HEALPix" }),
      el("div", { class: "hp" }, canvas, el("div", { class: "hp-side" },
        el("p", {}, "The sphere is cut into 12 equal diamond-shaped pixels. Each is split into 4, again and again. After k splits there are Nside = 2ᵏ pixels along each original edge and 12 × Nside² in all, every one covering the same area. A map file is then just one row per pixel."),
        el("div", { class: "hp-ctl" }, el("label", { for: "hp-order", text: "Splits" }), slider, tool("Numbered as", segHost)),
        out, hover,
        el("p", {}, "Colour runs from the first pixel in the list (pale) to the last (dark). In NESTED order, the one these files use, each of the 12 original pixels keeps its descendants together, so rows that are close in the file are usually close on the sky, and the parent of pixel p one level up is p ÷ 4 rounded down. In RING order the pixels are numbered along circles of constant latitude from north to south, which is what the routines that compute power spectra want. The library healpy converts between the two."),
        el("p", {}, `Planck's maps use Nside 2048 (${F.int(HP.npix(2048))} pixels, ${F.num(HP.pixelArcmin(2048), 3)}′ across), except the three lowest frequencies at Nside 1024 (${F.int(HP.npix(1024))} pixels, ${F.num(HP.pixelArcmin(1024), 3)}′).`))));
  }
  const redrawersGlobal = [];
  function buildConcepts() {
    put($("concepts"), el("h2", { text: "Reading these files" }),
      el("p", { text: "The ideas that every map file here relies on, and the words used on this page." }),
      el("div", { class: "cgrid" }, healpixDemo(),
        el("div", { class: "card full" }, el("h3", { text: "Words used on this page" }), el("dl", { class: "gloss" }, C.glossary.map(([t, d]) => el("div", {}, el("dt", { text: t }), el("dd", { text: d })))))));
    const link = ([text, href]) => el("li", {}, el("a", { href, target: "_blank", rel: "noopener", text }));
    put($("foot"), 
      el("div", {}, el("h3", { text: "Where the files came from" }), el("ul", {}, C.sources.data.map(link)), el("p", { text: `Downloaded and checked against the archive's stated sizes. This page was built on ${D.facts.built}.` })),
      el("div", {}, el("h3", { text: "What the descriptions rest on" }), el("ul", {}, C.sources.docs.map(link))),
      el("div", {}, el("h3", { text: "How this page was made" }), el("ul", {},
        el("li", { text: "Whole-sky views average the file's pixels in blocks (to Nside 256, 128 or 64) so the maps fit in a web page. Statistics labelled “File” were computed from every pixel of the original." }),
        el("li", { text: "Smoothed views, half-mission differences, the signal and noise figures, and the spectrum estimate were computed for this page and are marked as such. They are not in the files." }),
        el("li", { text: "Values on the page are rounded to about one part in 32 of each map's spread (one in 64 for the main temperature map)." }),
        el("li", { text: "When you zoom in past the stored pixel size, the picture is blended between pixel centres so it does not break into blocks. The read-outs always give the stored pixel's own value." }))));
  }

  // ------------------------------------------------------------ start
  function retheme() {
    sky.draw(); renderScale(); Chart.all.forEach((c) => c.draw()); drawThumbs();
    for (const fn of [...redrawers, ...redrawersGlobal]) fn();
  }
  try {
    buildRail();
    buildConcepts();
    Saved.watch(renderSaved);
    Saved.start();
    const fromHash = () => (location.hash || "").replace("#", "").replace(/-/g, "_");
    select(C.items[fromHash()] ? fromHash() : "smica");
    drawThumbs();
    window.addEventListener("hashchange", () => { const id = fromHash(); if (C.items[id] && id !== state.item) select(id); });
    if (window.matchMedia) window.matchMedia("(prefers-color-scheme: dark)").addEventListener("change", retheme);
    new MutationObserver(retheme).observe(document.documentElement, { attributes: true, attributeFilter: ["data-theme"] });
    if (document.fonts && document.fonts.ready) document.fonts.ready.then(() => { Chart.all.forEach((c) => c.draw()); sky.drawOver(); });
  } catch (e) { fatal(e); }
})();
