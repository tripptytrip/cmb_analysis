// Number formatting, a shared tooltip, and a small canvas chart (one x axis, one y axis).
const F = (() => {
  const SUP = { "-": "⁻", 0: "⁰", 1: "¹", 2: "²", 3: "³", 4: "⁴", 5: "⁵", 6: "⁶", 7: "⁷", 8: "⁸", 9: "⁹" };
  const group = (s) => s.replace(/\B(?=(\d{3})+(?!\d))/g, ",");
  // A number to about `sig` significant digits, with a real minus sign and thousands separators.
  function num(v, sig = 3) {
    if (v === null || v === undefined || v !== v) return "–";
    if (v === 0) return "0";
    const a = Math.abs(v), e = Math.floor(Math.log10(a));
    let body;
    if (e < -3 || e >= 9) {
      const m = (a / Math.pow(10, e)).toFixed(Math.max(0, sig - 1));
      body = `${m}×10${String(e).split("").map((c) => SUP[c]).join("")}`;
    } else {
      const dec = Math.max(0, sig - 1 - e), parts = a.toFixed(Math.min(dec, 6)).split(".");
      body = group(parts[0]) + (parts[1] && Number(parts[1]) !== 0 ? "." + parts[1].replace(/0+$/, "") : "");
    }
    return (v < 0 ? "−" : "") + body;
  }
  const int = (n) => group(String(Math.round(n)));
  const bytes = (n) => (n >= 1e9 ? `${(n / 1e9).toFixed(2)} GB` : n >= 1e6 ? `${Math.round(n / 1e6)} MB` : n >= 1e3 ? `${Math.round(n / 1e3)} kB` : `${n} B`);
  const pct = (f, d = 1) => `${(100 * f).toFixed(d)}%`;
  const deg = (v, d = 1) => `${v < 0 ? "−" : ""}${Math.abs(v).toFixed(d)}°`;
  const withUnit = (v, unit, sig = 3) => (unit ? `${num(v, sig)} ${unit}` : num(v, sig));
  // A value read off a packed map, shown no finer than the step it was stored with.
  function stored(v, layer) {
    if (v === null || v === undefined || v !== v) return "no data";
    const step = layer.step || 1, dec = step >= 1 ? 0 : Math.min(8, Math.ceil(-Math.log10(step)));
    const a = Math.abs(v), body = a !== 0 && (a < 1e-3 || a >= 1e9) ? num(a, 3) : group(a.toFixed(dec).split(".")[0]) + (dec ? "." + a.toFixed(dec).split(".")[1] : "");
    return (v < 0 && Number(a.toFixed(dec)) !== 0 ? "−" : "") + body + (layer.unit ? ` ${layer.unit}` : "");
  }
  // An angle given in degrees, in whichever of degrees or arcminutes reads best.
  const angle = (d) => (d >= 1 ? `${num(d, 2)}°` : `${num(d * 60, 2)}′`);
  return { num, int, bytes, pct, deg, withUnit, angle, stored };
})();

function el(tag, props = {}, ...kids) {
  const node = document.createElement(tag);
  for (const [k, v] of Object.entries(props)) {
    if (v === null || v === undefined || v === false) continue;
    if (k === "class") node.className = v;
    else if (k === "text") node.textContent = v;
    else if (k.startsWith("on")) node.addEventListener(k.slice(2), v);
    else if (k === "dataset") Object.assign(node.dataset, v);
    else node.setAttribute(k, v === true ? "" : v);
  }
  for (const kid of kids.flat(Infinity)) if (kid !== null && kid !== undefined && kid !== false) node.append(kid);
  return node;
}

// Replace a node's children; arrays are flattened and empty values skipped.
function put(node, ...kids) {
  node.replaceChildren(...kids.flat(Infinity).filter((k) => k !== null && k !== undefined && k !== false));
  return node;
}

const Tip = (() => {
  const box = () => document.getElementById("tip");
  // rows: [colourKey or null, keyShape, value, label]
  function show(x, y, title, rows) {
    const t = box();
    put(t, title ? el("h4", { text: title }) : null, rows.map(([color, shape, value, label]) =>
      el("div", {}, color ? el("span", { class: `key ${shape || ""} k-${color}` }) : null, el("b", { text: value }), label ? el("i", { text: label }) : null)));
    t.hidden = false;
    const r = t.getBoundingClientRect(), vw = document.documentElement.clientWidth, vh = window.innerHeight;
    t.style.left = `${Math.max(6, Math.min(vw - r.width - 6, x + 14))}px`;
    t.style.top = `${Math.max(6, y + 16 + r.height > vh ? y - r.height - 12 : y + 16)}px`;
  }
  const hide = () => { const t = box(); if (t) t.hidden = true; };
  return { show, hide };
})();

class Chart {
  // spec: { height, aria, x:{min,max,log,tr,label,ticks,fmt,top:{label,ticks:[{at,text}]}}, y:{min,max,log,label,ticks,fmt},
  //         series:[{name,kind:'line'|'dots'|'bars'|'steps',x,y,lo,hi,color,size,alpha,hollow,legend}], snap:[x], tip:(x)=>({title,rows}), marks:[{x,text}] }
  constructor(host, spec) {
    this.host = host;
    host.classList.add("chart");
    this.canvas = el("canvas", { tabindex: "0", role: "img" });
    this.legend = el("div", { class: "legend" });
    put(host, this.canvas, this.legend);
    this.at = -1;
    this.bind();
    new ResizeObserver(() => this.draw()).observe(host);
    Chart.all.add(this);
    this.set(spec);
  }
  set(spec) {
    this.spec = spec; this.at = -1;
    this.canvas.setAttribute("aria-label", spec.aria || "Chart");
    this.snap = spec.snap || (spec.series[0] ? spec.series[0].x : []);
    const keyed = spec.series.filter((s) => s.name);
    put(this.legend, keyed.length < 2 ? [] : keyed.map((s) =>
      el("span", {}, el("span", { class: `key ${s.kind === "line" || s.kind === "steps" ? "" : s.kind === "bars" ? "bar" : s.hollow ? "ring" : "dot"} k-${s.color}` }), s.name)));
    this.draw();
  }
  frame() {
    const s = this.spec, w = this.host.clientWidth, h = s.height || 260;
    const top = s.x.top ? 40 : 12, bottom = s.x.label ? 42 : 26, fy = s.y.fmt || ((v) => F.num(v));
    const yt = Chart.ticks(s.y, Math.max(3, Math.floor((h - top - bottom) / 44))).filter((v) => v >= s.y.min && v <= s.y.max);
    const pen = Chart.pen || (Chart.pen = document.createElement("canvas").getContext("2d"));
    pen.font = '11px "IBM Plex Mono", ui-monospace, monospace';
    const widest = Math.max(12, ...yt.map((v) => pen.measureText(fy(v)).width));
    const m = { l: Math.ceil(widest) + 12 + (s.y.label ? 22 : 0), r: 14, t: top, b: bottom };
    const tx = s.x.tr || (s.x.log ? Math.log10 : (v) => v), ty = s.y.log ? Math.log10 : (v) => v;
    const x0 = tx(s.x.min), x1 = tx(s.x.max), y0 = ty(s.y.min), y1 = ty(s.y.max);
    return { w, h, m, yt, sx: (v) => m.l + ((tx(v) - x0) / (x1 - x0)) * (w - m.l - m.r), sy: (v) => h - m.b - ((ty(v) - y0) / (y1 - y0)) * (h - m.t - m.b) };
  }
  static ticks(ax, room) {
    if (ax.ticks) return ax.ticks;
    const out = [];
    if (ax.log) {
      for (let k = Math.ceil(Math.log10(ax.min) - 1e-9); k <= Math.floor(Math.log10(ax.max) + 1e-9); k++) out.push(Number(`1e${k}`));
      if (out.length < 3) for (const v of out.slice()) for (const m of [2, 5]) if (v * m <= ax.max) out.push(v * m);
      return out.sort((a, b) => a - b);
    }
    const raw = (ax.max - ax.min) / room, k = Math.pow(10, Math.floor(Math.log10(raw))), step = [1, 2, 2.5, 5, 10].map((mm) => mm * k).find((v) => v >= raw);
    for (let v = Math.ceil(ax.min / step - 1e-9) * step; v <= ax.max + step * 1e-9; v += step) out.push(Math.abs(v) < step * 1e-9 ? 0 : Number(v.toPrecision(12)));
    return out;
  }
  draw() {
    const s = this.spec;
    if (!s) return;
    const { w, h, m, yt, sx, sy } = this.frame();
    if (!w) return;
    const dpr = Math.min(window.devicePixelRatio || 1, 2), c = this.canvas;
    c.style.height = `${h}px`;
    if (c.width !== Math.round(w * dpr) || c.height !== Math.round(h * dpr)) { c.width = Math.round(w * dpr); c.height = Math.round(h * dpr); }
    const ctx = c.getContext("2d"), css = getComputedStyle(this.host), col = (k) => css.getPropertyValue(`--${k}`).trim();
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.clearRect(0, 0, w, h);
    const sans = '"IBM Plex Sans", system-ui, sans-serif', mono = '"IBM Plex Mono", ui-monospace, monospace';
    const fx = s.x.fmt || ((v) => F.num(v)), fy = s.y.fmt || ((v) => F.num(v));
    const left = m.l, right = w - m.r, top = m.t, bottom = h - m.b;

    // grid and y axis
    ctx.lineWidth = 1; ctx.font = `11px ${mono}`; ctx.textBaseline = "middle"; ctx.textAlign = "right";
    for (const v of yt) {
      const y = Math.round(sy(v)) + 0.5;
      ctx.strokeStyle = v === 0 ? col("line-2") : col("line");
      ctx.beginPath(); ctx.moveTo(left, y); ctx.lineTo(right, y); ctx.stroke();
      ctx.fillStyle = col("ink-2"); ctx.fillText(fy(v), left - 7, y);
    }
    // x axis
    ctx.strokeStyle = col("line-2"); ctx.beginPath(); ctx.moveTo(left, bottom + 0.5); ctx.lineTo(right, bottom + 0.5); ctx.stroke();
    ctx.textAlign = "center"; ctx.textBaseline = "top";
    let lastX = -1e9;
    for (const v of Chart.ticks(s.x, Math.max(3, Math.floor((right - left) / 80)))) {
      if (v < s.x.min || v > s.x.max) continue;
      const x = sx(v), text = fx(v), tw = ctx.measureText(text).width;
      ctx.beginPath(); ctx.moveTo(Math.round(x) + 0.5, bottom); ctx.lineTo(Math.round(x) + 0.5, bottom + 4); ctx.stroke();
      if (x - tw / 2 < lastX + 6) continue;
      ctx.fillStyle = col("ink-2"); ctx.fillText(text, Math.min(right - tw / 2, Math.max(left + tw / 2 - 20, x)), bottom + 7);
      lastX = x + tw / 2;
    }
    ctx.font = `12px ${sans}`; ctx.fillStyle = col("ink-3");
    if (s.x.label) ctx.fillText(s.x.label, (left + right) / 2, bottom + 24);
    if (s.y.label) { ctx.save(); ctx.translate(9, (top + bottom) / 2); ctx.rotate(-Math.PI / 2); ctx.textBaseline = "middle"; ctx.fillText(s.y.label, 0, 0); ctx.restore(); }
    if (s.x.top) {
      ctx.textBaseline = "bottom"; ctx.font = `11px ${mono}`; lastX = -1e9;
      ctx.strokeStyle = col("line-2"); ctx.beginPath(); ctx.moveTo(left, top + 0.5); ctx.lineTo(right, top + 0.5); ctx.stroke();
      for (const t of s.x.top.ticks) {
        if (t.at < s.x.min || t.at > s.x.max) continue;
        const x = sx(t.at), tw = ctx.measureText(t.text).width;
        ctx.beginPath(); ctx.moveTo(Math.round(x) + 0.5, top); ctx.lineTo(Math.round(x) + 0.5, top - 4); ctx.stroke();
        if (x - tw / 2 < lastX + 6) continue;
        ctx.fillStyle = col("ink-2"); ctx.fillText(t.text, x, top - 6); lastX = x + tw / 2;
      }
      ctx.font = `12px ${sans}`; ctx.fillStyle = col("ink-3"); ctx.textAlign = "left"; ctx.fillText(s.x.top.label, left, top - 22); ctx.textAlign = "center";
    }
    for (const mk of s.marks || []) {
      const x = Math.round(sx(mk.x)) + 0.5;
      ctx.strokeStyle = col("line-2"); ctx.beginPath(); ctx.moveTo(x, top); ctx.lineTo(x, bottom); ctx.stroke();
      ctx.font = `11px ${sans}`; ctx.fillStyle = col("ink-3"); ctx.textAlign = mk.side === "left" ? "right" : "left"; ctx.textBaseline = "top";
      ctx.fillText(mk.text, x + (mk.side === "left" ? -5 : 5), top + 3); ctx.textAlign = "center";
    }

    // marks
    ctx.save(); ctx.beginPath(); ctx.rect(left, top - 1, right - left, bottom - top + 2); ctx.clip();
    const focusX = this.at >= 0 ? this.snap[this.at] : null;
    for (const se of s.series) {
      const color = col(se.color), n = se.x.length;
      ctx.globalAlpha = se.alpha || 1; ctx.strokeStyle = color; ctx.fillStyle = color;
      if (se.kind === "bars") {
        const band = n > 1 ? Math.abs(sx(se.x[1]) - sx(se.x[0])) : 12, bw = Math.max(1, Math.min(24, band - (band > 4 ? 2 : 0.5))), base = sy(s.y.min);
        for (let i = 0; i < n; i++) {
          if (!(se.y[i] > 0)) continue;
          const x = sx(se.x[i]), y = sy(Math.min(s.y.max, se.y[i]));
          ctx.globalAlpha = (se.alpha || 1) * (focusX !== null && se.x[i] !== focusX ? 0.55 : 1);
          ctx.fillRect(x - bw / 2, y, bw, base - y);
        }
      } else if (se.kind === "line" || se.kind === "steps") {
        ctx.lineWidth = se.size || 2; ctx.lineJoin = "round"; ctx.lineCap = "round"; ctx.beginPath();
        let pen = false, py = 0;
        for (let i = 0; i < n; i++) {
          const v = se.y[i];
          if (v === null || v !== v || (s.y.log && v <= 0)) { pen = false; continue; }
          const x = sx(se.x[i]), y = sy(v);
          if (!pen) ctx.moveTo(x, y); else if (se.kind === "steps") { ctx.lineTo(x, py); ctx.lineTo(x, y); } else ctx.lineTo(x, y);
          pen = true; py = y;
        }
        ctx.stroke();
      } else {
        const r = se.size || 2.5;
        if (se.lo) {
          ctx.lineWidth = 1; ctx.beginPath();
          for (let i = 0; i < n; i++) { const x = Math.round(sx(se.x[i])) + 0.5; ctx.moveTo(x, sy(se.y[i] - se.lo[i])); ctx.lineTo(x, sy(se.y[i] + se.hi[i])); }
          ctx.stroke();
        }
        if (r < 1.6) { for (let i = 0; i < n; i++) if (se.y[i] !== null) ctx.fillRect(sx(se.x[i]) - r, sy(se.y[i]) - r, 2 * r, 2 * r); }
        else for (let i = 0; i < n; i++) {
          if (se.y[i] === null) continue;
          ctx.beginPath(); ctx.arc(sx(se.x[i]), sy(se.y[i]), r, 0, 2 * Math.PI);
          if (se.hollow) { ctx.lineWidth = 1.5; ctx.fillStyle = col("panel"); ctx.fill(); ctx.stroke(); ctx.fillStyle = color; } else ctx.fill();
        }
      }
    }
    ctx.globalAlpha = 1;
    if (focusX !== null) {
      const x = Math.round(sx(focusX)) + 0.5;
      ctx.strokeStyle = col("ink-3"); ctx.lineWidth = 1; ctx.beginPath(); ctx.moveTo(x, top); ctx.lineTo(x, bottom); ctx.stroke();
    }
    ctx.restore();
  }
  focusAt(i, clientX, clientY) {
    if (i === this.at && clientX === undefined) return;
    this.at = i; this.draw();
    if (i < 0 || !this.spec.tip) { Tip.hide(); return; }
    const info = this.spec.tip(this.snap[i], i);
    if (!info) { Tip.hide(); return; }
    const r = this.canvas.getBoundingClientRect(), f = this.frame();
    Tip.show(clientX === undefined ? r.left + f.sx(this.snap[i]) : clientX, clientY === undefined ? r.top + f.m.t + 10 : clientY, info.title, info.rows);
  }
  bind() {
    const c = this.canvas;
    c.addEventListener("pointermove", (e) => {
      const r = c.getBoundingClientRect(), f = this.frame(), x = e.clientX - r.left;
      let best = -1, bd = 1e9;
      for (let i = 0; i < this.snap.length; i++) { const d = Math.abs(f.sx(this.snap[i]) - x); if (d < bd) { bd = d; best = i; } }
      this.focusAt(best, e.clientX, e.clientY);
    });
    c.addEventListener("pointerleave", () => this.focusAt(-1));
    c.addEventListener("blur", () => this.focusAt(-1));
    c.addEventListener("keydown", (e) => {
      if (e.key !== "ArrowLeft" && e.key !== "ArrowRight" && e.key !== "Escape") return;
      e.preventDefault();
      if (e.key === "Escape") return this.focusAt(-1);
      const n = this.snap.length, i = this.at < 0 ? (e.key === "ArrowRight" ? 0 : n - 1) : Math.max(0, Math.min(n - 1, this.at + (e.key === "ArrowRight" ? 1 : -1)));
      this.focusAt(i);
    });
  }
}
Chart.all = new Set();
