// Drawing HEALPix maps on a canvas: projections, colours, and the interactive sky view.
const Sky = (() => {
  const D2R = Math.PI / 180, R2D = 180 / Math.PI, TWO_PI = 2 * Math.PI;

  // Rotation that puts Galactic (l0, b0) at the centre of the view with north up.
  // Rows of nine: the centre direction, east (towards larger longitude), north.
  function basis(l0, b0) {
    const l = l0 * D2R, b = b0 * D2R, cl = Math.cos(l), sl = Math.sin(l), cb = Math.cos(b), sb = Math.sin(b);
    return [cb * cl, cb * sl, sb, -sl, cl, 0, -sb * cl, -sb * sl, cb];
  }
  // The inside view looks out from the centre of the sphere. It uses the stereographic projection, as
  // planetarium programs do: it stays natural at wide angles and draws every circle on the sky as a circle.
  const INSIDE_FOV = 120;                      // degrees across the picture at zoom 1
  const fieldOfView = (view) => Math.min(300, INSIDE_FOV / view.zoom);
  function radii(view, w, h) {
    if (view.proj === "inside") { const k = w / 2 / (2 * Math.tan((fieldOfView(view) * D2R) / 4)); return [k, k]; }
    if (view.proj === "globe") { const r = (Math.min(w, h) / 2 - view.pad) * view.zoom; return [r, r]; }
    const rx = (w / 2 - view.pad) * view.zoom;
    return [rx, rx / 2];
  }

  // For every pixel of a w x h image, the sky direction it shows: z = sin(latitude) into zb and
  // longitude (radians) into pb. z = 2 marks pixels with no sky behind them.
  // Longitude increases to the left, as it does when looking out at the sky.
  function directions(view, w, h, zb, pb) {
    const B = basis(view.l0, view.b0), cx = w / 2, cy = h / 2, [rx, ry] = radii(view, w, h), globe = view.proj === "globe", inside = view.proj === "inside";
    let i = 0;
    for (let y = 0; y < h; y++) {
      const Y = (cy - (y + 0.5)) / ry;
      let sinLat = 0, cosLat = 0, ca = 1;
      if (!globe && !inside) {
        if (Y > 1 || Y < -1) { for (let x = 0; x < w; x++) zb[i++] = 2; continue; }
        const aux = Math.asin(Y);
        ca = Math.cos(aux);
        sinLat = (2 * aux + Math.sin(2 * aux)) / Math.PI;
        cosLat = Math.sqrt(Math.max(0, 1 - sinLat * sinLat));
      }
      for (let x = 0; x < w; x++, i++) {
        const X = (x + 0.5 - cx) / rx;
        let vx, vy, vz;
        if (inside) {
          const q = (X * X + Y * Y) / 4, d = 1 / (1 + q);
          vx = (1 - q) * d; vy = -X * d; vz = Y * d;
        } else if (globe) {
          const rr = X * X + Y * Y;
          if (rr > 1) { zb[i] = 2; continue; }
          vx = Math.sqrt(1 - rr); vy = -X; vz = Y;
        } else {
          const lam = (Math.PI * X) / ca;
          if (lam > Math.PI || lam < -Math.PI) { zb[i] = 2; continue; }
          vx = cosLat * Math.cos(lam); vy = -cosLat * Math.sin(lam); vz = sinLat;
        }
        const gx = B[0] * vx + B[3] * vy + B[6] * vz, gy = B[1] * vx + B[4] * vy + B[7] * vz, gz = B[2] * vx + B[5] * vy + B[8] * vz;
        zb[i] = gz > 1 ? 1 : gz < -1 ? -1 : gz;
        const p = Math.atan2(gy, gx);
        pb[i] = p < 0 ? p + TWO_PI : p;
      }
    }
  }

  // The direction under one point of the image, as [l, b] in degrees, or null off the sky.
  function unproject(view, w, h, px, py) {
    const B = basis(view.l0, view.b0), [rx, ry] = radii(view, w, h);
    const X = (px - w / 2) / rx, Y = (h / 2 - py) / ry;
    let vx, vy, vz;
    if (view.proj === "inside") {
      const q = (X * X + Y * Y) / 4, d = 1 / (1 + q);
      vx = (1 - q) * d; vy = -X * d; vz = Y * d;
    } else if (view.proj === "globe") {
      const rr = X * X + Y * Y;
      if (rr > 1) return null;
      vx = Math.sqrt(1 - rr); vy = -X; vz = Y;
    } else {
      if (Y > 1 || Y < -1) return null;
      const aux = Math.asin(Y), lam = (Math.PI * X) / Math.cos(aux);
      if (lam > Math.PI || lam < -Math.PI) return null;
      const s = (2 * aux + Math.sin(2 * aux)) / Math.PI, c = Math.sqrt(Math.max(0, 1 - s * s));
      vx = c * Math.cos(lam); vy = -c * Math.sin(lam); vz = s;
    }
    const gx = B[0] * vx + B[3] * vy + B[6] * vz, gy = B[1] * vx + B[4] * vy + B[7] * vz, gz = B[2] * vx + B[5] * vy + B[8] * vz;
    let l = Math.atan2(gy, gx) * R2D;
    if (l < 0) l += 360;
    return [l, Math.asin(Math.max(-1, Math.min(1, gz))) * R2D];
  }

  // Where Galactic (l, b) lands in the image: [x, y, visible].
  function project(view, w, h, l, b) {
    const B = basis(view.l0, view.b0), [rx, ry] = radii(view, w, h);
    const cb = Math.cos(b * D2R), gx = cb * Math.cos(l * D2R), gy = cb * Math.sin(l * D2R), gz = Math.sin(b * D2R);
    const vx = B[0] * gx + B[1] * gy + B[2] * gz, vy = B[3] * gx + B[4] * gy + B[5] * gz, vz = B[6] * gx + B[7] * gy + B[8] * gz;
    if (view.proj === "inside") { const d = 1 + vx; return d < 0.1 ? [0, 0, false] : [w / 2 - ((2 * vy) / d) * rx, h / 2 - ((2 * vz) / d) * ry, true]; }
    if (view.proj === "globe") return [w / 2 - vy * rx, h / 2 - vz * ry, vx > 0];
    const lat = Math.asin(Math.max(-1, Math.min(1, vz))), lam = -Math.atan2(vy, vx);
    // Solve 2a + sin 2a = pi sin(lat) for the oval's own latitude a. The usual stepping stalls at the
    // poles, where the slope vanishes, so it starts from a guess that is already right there and runs until it settles.
    const target = Math.PI * Math.sin(lat), sign = lat < 0 ? -1 : 1;
    let a = sign * (Math.PI / 2 - Math.pow(((3 * Math.PI) / 4) * (1 - Math.abs(Math.sin(lat))), 1 / 3));
    if (Math.abs(lat) < 1) a = lat;
    for (let k = 0; k < 60; k++) {
      const d = 2 + 2 * Math.cos(2 * a);
      if (Math.abs(d) < 1e-12) break;
      const step = (2 * a + Math.sin(2 * a) - target) / d;
      a -= step;
      if (Math.abs(step) < 1e-13) break;
    }
    a = Math.max(-Math.PI / 2, Math.min(Math.PI / 2, a));
    return [w / 2 + ((lam * Math.cos(a)) / Math.PI) * rx, h / 2 - Math.sin(a) * ry, true];
  }

  // ---- colours
  const stretchOf = (layer) => (layer.stretch === "asinh" ? (x) => Math.asinh(x / layer.a) : (x) => x);
  // Position of the range [lo, hi] on the colour table, as indices 0..255.
  function span(layer, lo, hi) {
    const f = stretchOf(layer);
    if (layer.kind === "div") {
      const um = Math.max(Math.abs(f(lo)), Math.abs(f(hi))) || 1;
      return { f, off: -um, scale: 255 / (2 * um), t0: ((f(lo) + um) / (2 * um)) * 255, t1: ((f(hi) + um) / (2 * um)) * 255 };
    }
    const u0 = f(lo), u1 = f(hi);
    return { f, off: u0, scale: 255 / (u1 - u0 || 1), t0: 0, t1: 255 };
  }
  // Colour-table index for every value (256 = missing).
  function colorIndex(layer, values, lo, hi, out) {
    const { f, off, scale, t0, t1 } = span(layer, lo, hi), n = values.length;
    const c = out && out.length === n ? out : new Uint16Array(n);
    for (let i = 0; i < n; i++) {
      const x = values[i];
      if (x !== x) { c[i] = 256; continue; }
      const t = (f(x) - off) * scale;
      c[i] = t < t0 ? t0 : t > t1 ? t1 : t;
    }
    return c;
  }
  // Tick marks for a colour bar or histogram axis: [{v, pos}] with pos from 0 to 1 along the bar.
  function ticks(layer, lo, hi, room = 6) {
    const f = stretchOf(layer), u0 = f(lo), u1 = f(hi), pos = (v) => (f(v) - u0) / (u1 - u0);
    const gap = 1 / room, out = [{ v: lo, pos: 0, end: "l" }, { v: hi, pos: 1, end: "r" }];
    const cand = [];
    if (layer.stretch === "asinh") {
      // zero first, then powers of ten from the largest down, then 3 x powers of ten
      const top = Math.max(Math.abs(lo), Math.abs(hi));
      if (lo < 0 && hi > 0) cand.push(0);
      for (const m of [1, 3]) for (let k = 8; k >= -8; k--) { const v = Number(`${m}e${k}`); if (v <= top) cand.push(v, -v); }
    } else {
      const raw = (hi - lo) / room, k = Math.pow(10, Math.floor(Math.log10(raw))), step = [1, 2, 2.5, 5, 10].map((m) => m * k).find((s) => s >= raw);
      if (lo < 0 && hi > 0) cand.push(0);
      for (let v = Math.ceil(lo / step) * step; v < hi; v += step) cand.push(Math.abs(v) < step * 1e-6 ? 0 : v);
    }
    for (const v of cand) {
      if (v <= lo || v >= hi) continue;
      const p = pos(v);
      if (out.every((t) => Math.abs(t.pos - p) >= gap * 0.8)) out.push({ v, pos: p });
    }
    return out.sort((p, q) => p.pos - q.pos);
  }

  // Small whole-sky picture of a layer, for the file index.
  function thumbnail(canvas, layer, values) {
    const w = (canvas.width = 92), h = (canvas.height = 46), n = w * h;
    const zb = new Float32Array(n), pb = new Float32Array(n);
    directions({ proj: "mollweide", l0: 0, b0: 0, zoom: 1, pad: 0.5 }, w, h, zb, pb);
    const cidx = colorIndex(layer, values, layer.lo, layer.hi), lut = Colors.table(layer.kind).full;
    const ctx = canvas.getContext("2d"), img = ctx.createImageData(w, h), px = new Uint32Array(img.data.buffer);
    for (let i = 0; i < n; i++) px[i] = zb[i] > 1 ? 0 : lut[cidx[HP.zphi2nest(layer.nside, zb[i], pb[i])]];
    ctx.putImageData(img, 0, 0);
  }

  // Great-circle helpers (degrees)
  function offset(l, b, radius, bearing) {
    const br = bearing * D2R, r = radius * D2R, sb = Math.sin(b * D2R), cb = Math.cos(b * D2R);
    const s2 = sb * Math.cos(r) + cb * Math.sin(r) * Math.cos(br);
    const l2 = l * D2R + Math.atan2(Math.sin(br) * Math.sin(r) * cb, Math.cos(r) - sb * s2);
    return [((l2 * R2D) % 360 + 360) % 360, Math.asin(Math.max(-1, Math.min(1, s2))) * R2D];
  }
  const unit = (l, b) => { const c = Math.cos(b * D2R); return [c * Math.cos(l * D2R), c * Math.sin(l * D2R), Math.sin(b * D2R)]; };

  // ---- the interactive view
  class View {
    constructor(box, mapCanvas, overCanvas, hooks = {}) {
      Object.assign(this, { box, map: mapCanvas, over: overCanvas, hooks });
      this.view = { proj: "mollweide", l0: 0, b0: 0, zoom: 1, pad: 2 };
      this.layer = null; this.values = null; this.range = null; this.cidx = null;
      this.veil = null;                       // {values, nside}: sky to fade (a mask)
      this.show = { grid: false, marks: false, cands: false, saved: true };
      this.saved = [];                        // areas the viewer has saved: {name, l, b, r}
      this.mode = "turn";                     // "turn": dragging moves the sky; "draw": dragging draws an area
      this.pin = null; this.probeRadius = 0;
      this.buf = {};                          // direction buffers by quality
      this.timer = 0;
      this.pointers = new Map();
      this.bind();
      new ResizeObserver(() => this.draw(true)).observe(box);
    }
    size() {
      const dpr = Math.min(window.devicePixelRatio || 1, 2);
      return { cw: this.box.clientWidth, ch: this.box.clientHeight, dpr };
    }
    setLayer(layer, values, range) {
      this.layer = layer; this.values = values; this.range = range || { lo: layer.lo, hi: layer.hi }; this.cidx = null;
      this.draw();
    }
    setRange(lo, hi, moving = false) { this.range = { lo, hi }; this.cidx = null; this.draw(moving); }
    setVeil(veil) { this.veil = veil; this.draw(); }
    zoomLimits() { return this.view.proj === "inside" ? [0.5, 12] : [1, 14]; }
    setView(patch) {
      Object.assign(this.view, patch);
      const [lo, hi] = this.zoomLimits();
      this.view.zoom = Math.max(lo, Math.min(hi, this.view.zoom));
      this.box.dataset.proj = this.view.proj; this.draw(); if (this.hooks.view) this.hooks.view(this.view);
    }
    turn(dl, db) {
      const v = this.view;
      v.l0 = (((v.l0 + dl) % 360) + 360) % 360;
      v.b0 = Math.max(-90, Math.min(90, v.b0 + db));
      this.draw(true);
    }
    zoomBy(f, at) {
      const v = this.view;
      if (at) { v.l0 = at[0]; v.b0 = at[1]; }
      const [lo, hi] = this.zoomLimits();
      v.zoom = Math.max(lo, Math.min(hi, v.zoom * f));
      this.draw(true);
    }
    degPerPx() {
      const { cw, ch } = this.size(), [rx] = radii(this.view, cw, ch);
      return this.view.proj === "mollweide" ? 180 / rx : R2D / rx;
    }

    // Draw now. While the view is moving, draw coarse and sharpen once it rests.
    draw(moving = false) {
      if (!this.layer || !this.values) return;
      clearTimeout(this.timer);
      if (moving) {
        this.paint(true);
        this.timer = setTimeout(() => { this.paint(false); if (this.hooks.view) this.hooks.view(this.view); }, 140);
      } else this.paint(false);
      this.drawOver();
    }
    paint(moving) {
      const { cw, ch, dpr } = this.size();
      if (!cw || !ch) return;
      // How many screen pixels one stored pixel covers at the centre of the view. Where stored pixels are much
      // coarser than the screen there is nothing finer to draw, so fewer points are drawn and the browser enlarges them.
      const mag = HP.pixelArcmin(this.layer.nside) / 60 / (this.degPerPx() / dpr);
      const rest = Math.max(1, Math.min(3, Math.floor(mag / 3))), coarse = moving ? Math.max(3, rest) : rest;
      // At rest, and once stored pixels would show as blocks, blend between pixel centres. Masks keep their hard edges.
      // (The inside view enlarges the sky towards its edges, so judge by the edge there.)
      const edge = this.view.proj === "inside" ? 1 / Math.cos((fieldOfView(this.view) * D2R) / 4) ** 2 : 1;
      const smooth = !moving && this.layer.kind !== "mask" && (mag * edge) / coarse > 0.7;
      const w = Math.max(8, Math.round((cw * dpr) / coarse)), h = Math.max(8, Math.round((ch * dpr) / coarse)), n = w * h;
      let b = this.buf[coarse];
      if (!b || b.n !== n) b = this.buf[coarse] = { n, z: new Float32Array(n), p: new Float32Array(n), img: null, key: "", idx: {} };
      const v = this.view, key = [v.proj, v.l0, v.b0, v.zoom, w, h].join();
      // Directions depend only on the view, and pixel numbers only on the view and Nside, so both are
      // kept while the view rests: switching column or file then costs one pass of table look-ups.
      if (b.key !== key) { directions({ ...v, pad: (v.pad * dpr) / coarse }, w, h, b.z, b.p); b.key = key; }
      const z = b.z, p = b.p, nest = HP.zphi2nest;
      const pixels = (ns) => {
        let e = b.idx[ns];
        if (!e || e.a.length !== n) e = b.idx[ns] = { key: "", a: new Int32Array(n) };
        if (e.key !== key) { const a = e.a; for (let i = 0; i < n; i++) a[i] = z[i] > 1 ? -1 : nest(ns, z[i], p[i]); e.key = key; }
        return e.a;
      };
      if (!this.cidx) this.cidx = colorIndex(this.layer, this.values, this.range.lo, this.range.hi, this.cidx);
      const table = Colors.table(this.layer.kind), full = table.full, dim = table.dim, cidx = this.cidx;
      const nside = this.layer.nside, veil = this.veil, vidx = veil ? pixels(veil.nside) : null, vv = veil ? veil.values : null;
      if (this.map.width !== w || this.map.height !== h) { this.map.width = w; this.map.height = h; }
      const ctx = this.map.getContext("2d");
      if (!b.img || b.img.width !== w || b.img.height !== h) b.img = ctx.createImageData(w, h);
      const px = new Uint32Array(b.img.data.buffer);
      if (smooth) {
        const T = HP.ringTable(nside), sample = HP.sample;
        for (let i = 0; i < n; i++) {
          if (z[i] > 1) { px[i] = 0; continue; }
          let t = sample(T, nside, z[i], p[i], cidx);
          if (t < 0) t = cidx[nest(nside, z[i], p[i])];          // a neighbour has no data: use the pixel itself
          px[i] = vidx && vv[vidx[i]] < 0.5 ? dim[t | 0] : full[t | 0];
        }
      } else {
        const idx = pixels(nside);
        for (let i = 0; i < n; i++) {
          const k = idx[i];
          px[i] = k < 0 ? 0 : vidx && vv[vidx[i]] < 0.5 ? dim[cidx[k]] : full[cidx[k]];
        }
      }
      ctx.putImageData(b.img, 0, 0);
    }

    // Lines and labels drawn over the map.
    drawOver() {
      const { cw, ch, dpr } = this.size(), c = this.over;
      if (!cw || !ch) return;
      if (c.width !== Math.round(cw * dpr) || c.height !== Math.round(ch * dpr)) { c.width = Math.round(cw * dpr); c.height = Math.round(ch * dpr); }
      const ctx = c.getContext("2d");
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      ctx.clearRect(0, 0, cw, ch);
      const css = getComputedStyle(this.box), ink = css.getPropertyValue("--ink").trim(), panel = css.getPropertyValue("--panel").trim();
      const v = this.view, P = (l, b) => project(v, cw, ch, l, b);
      // A line through sky positions, lifted wherever it leaves the visible sky or wraps round the map edge.
      const path = (pts) => {
        ctx.beginPath();
        let last = null;
        for (const [l, b] of pts) {
          const q = P(l, b);
          if (!q[2]) { last = null; continue; }
          if (last && Math.hypot(q[0] - last[0], q[1] - last[1]) < cw / 4) ctx.lineTo(q[0], q[1]); else ctx.moveTo(q[0], q[1]);
          last = q;
        }
        ctx.stroke();
      };
      const label = (text, x, y, align = "left") => {
        ctx.font = '500 11.5px "IBM Plex Sans", system-ui, sans-serif'; ctx.textAlign = align; ctx.textBaseline = "middle";
        ctx.lineWidth = 3; ctx.strokeStyle = panel; ctx.lineJoin = "round"; ctx.strokeText(text, x, y);
        ctx.fillStyle = ink; ctx.fillText(text, x, y);
      };
      if (this.show.grid) {
        ctx.lineWidth = 1; ctx.strokeStyle = ink; ctx.globalAlpha = 0.28;
        for (let l = 0; l < 360; l += 30) path(Array.from({ length: 87 }, (_, k) => [l, -86 + 2 * k]));
        for (let b = -60; b <= 60; b += 30) path(Array.from({ length: 181 }, (_, k) => [2 * k, b]));
        ctx.globalAlpha = 1;
        for (let l = 0; l < 360; l += 60) { const q = P(l, 0); if (q[2]) label(`l ${l}°`, q[0] + 3, q[1] - 8); }
        for (const b of [-60, -30, 30, 60]) { const q = P(v.l0, b); if (q[2]) label(`b ${b > 0 ? "+" : "−"}${Math.abs(b)}°`, q[0] + 3, q[1] - 8); }
      }
      // A circle of angular radius r, with a pale edge under the dark line so it reads on any colour.
      const circle = (l, b, r, dash) => {
        const pts = Array.from({ length: 73 }, (_, k) => offset(l, b, r, 5 * k));
        ctx.setLineDash([]); ctx.lineWidth = 4; ctx.strokeStyle = panel; ctx.globalAlpha = 0.85; path(pts);
        ctx.globalAlpha = 1; ctx.lineWidth = 1.5; ctx.strokeStyle = ink; if (dash) ctx.setLineDash(dash); path(pts); ctx.setLineDash([]);
      };
      if (this.show.cands) {
        for (const cnd of DATA.candidates) {
          circle(cnd.lb[0], cnd.lb[1], cnd.radius);
          const q = P(...offset(cnd.lb[0], cnd.lb[1], cnd.radius, 0));
          if (q[2]) label(`feature ${cnd.id}`, q[0], q[1] - 9, "center");
        }
      }
      if (this.show.marks) {
        for (const m of DATA.landmarks) {
          const q = P(m.lb[0], m.lb[1]);
          if (!q[2]) continue;
          ctx.beginPath(); ctx.arc(q[0], q[1], 4, 0, TWO_PI); ctx.lineWidth = 3; ctx.strokeStyle = panel; ctx.stroke();
          ctx.lineWidth = 1.5; ctx.strokeStyle = ink; ctx.stroke();
          if (m.place === "left") label(m.name, q[0] - 8, q[1], "right");
          else if (m.place === "below") label(m.name, q[0], q[1] + 14, "center");
          else label(m.name, q[0] + 8, q[1]);
        }
      }
      if (this.show.saved) {
        for (const a of this.saved) {
          circle(a.l, a.b, a.r);
          const q = P(...offset(a.l, a.b, a.r, 180));
          if (q[2]) label(a.name, q[0], q[1] + 10, "center");
        }
      }
      if (this.pin) {
        const q = P(this.pin[0], this.pin[1]);
        if (this.probeRadius) circle(this.pin[0], this.pin[1], this.probeRadius, [5, 4]);
        if (q[2]) {
          for (const [wd, col] of [[4, panel], [1.5, ink]]) {
            ctx.lineWidth = wd; ctx.strokeStyle = col; ctx.beginPath();
            ctx.moveTo(q[0] - 9, q[1]); ctx.lineTo(q[0] - 3, q[1]); ctx.moveTo(q[0] + 3, q[1]); ctx.lineTo(q[0] + 9, q[1]);
            ctx.moveTo(q[0], q[1] - 9); ctx.lineTo(q[0], q[1] - 3); ctx.moveTo(q[0], q[1] + 3); ctx.lineTo(q[0], q[1] + 9); ctx.stroke();
          }
        }
      }
    }

    at(ev) {
      const r = this.over.getBoundingClientRect();
      return unproject(this.view, r.width, r.height, ev.clientX - r.left, ev.clientY - r.top);
    }
    info(lb) {
      if (!lb || !this.layer) return null;
      const z = Math.sin(lb[1] * D2R), phi = lb[0] * D2R, pix = HP.zphi2nest(this.layer.nside, z, phi);
      return { l: lb[0], b: lb[1], z, phi, pix, value: this.values[pix] };
    }
    setMode(mode) {
      this.mode = mode;
      this.over.classList.toggle("drawing", mode === "draw");
      if (this.hooks.mode) this.hooks.mode(mode);
    }
    bind() {
      const el = this.over;
      let start = null, moved = false, pinch = 0, drawFrom = null;
      const apart = (p, q) => { const a = unit(p[0], p[1]), b = unit(q[0], q[1]); return Math.acos(Math.max(-1, Math.min(1, a[0] * b[0] + a[1] * b[1] + a[2] * b[2]))) * R2D; };
      el.addEventListener("pointerdown", (e) => {
        el.setPointerCapture(e.pointerId);
        this.pointers.set(e.pointerId, [e.clientX, e.clientY]);
        start = [e.clientX, e.clientY]; moved = false;
        drawFrom = this.mode === "draw" && this.pointers.size === 1 ? this.at(e) : null;
        if (this.pointers.size === 2) { const [a, b] = [...this.pointers.values()]; pinch = Math.hypot(a[0] - b[0], a[1] - b[1]); }
      });
      el.addEventListener("pointermove", (e) => {
        if (!this.pointers.has(e.pointerId)) { if (this.hooks.hover) this.hooks.hover(this.info(this.at(e))); return; }
        const prev = this.pointers.get(e.pointerId);
        this.pointers.set(e.pointerId, [e.clientX, e.clientY]);
        if (this.pointers.size === 2) {
          const [a, b] = [...this.pointers.values()], d = Math.hypot(a[0] - b[0], a[1] - b[1]);
          if (pinch > 0 && d > 0) this.zoomBy(d / pinch);
          pinch = d; moved = true;
          return;
        }
        if (!moved && Math.hypot(e.clientX - start[0], e.clientY - start[1]) < 4) return;
        if (drawFrom) {                       // drawing an area: the press is its centre, the pointer its edge
          moved = true;
          const here = this.at(e);
          if (!here) return;
          const r = Math.max(1, Math.min(90, Math.round(apart(drawFrom, here) * 10) / 10));
          this.pin = drawFrom; this.probeRadius = r; this.drawOver();
          if (this.hooks.area) this.hooks.area({ l: drawFrom[0], b: drawFrom[1], r }, false);
          return;
        }
        moved = true; el.classList.add("dragging");
        const k = this.degPerPx();
        this.turn((e.clientX - prev[0]) * k, (e.clientY - prev[1]) * k);
      });
      const end = (e) => {
        if (!this.pointers.has(e.pointerId)) return;
        this.pointers.delete(e.pointerId); el.classList.remove("dragging");
        if (drawFrom) {
          const from = drawFrom;
          drawFrom = null;
          if (moved && this.hooks.area) this.hooks.area({ l: from[0], b: from[1], r: this.probeRadius }, true);
          else if (!moved && e.type === "pointerup" && this.hooks.pick) this.hooks.pick(from);
          this.setMode("turn");
          return;
        }
        if (!moved && e.type === "pointerup" && this.hooks.pick) { const lb = this.at(e); if (lb) this.hooks.pick(lb); }
      };
      el.addEventListener("pointerup", end);
      el.addEventListener("pointercancel", end);
      el.addEventListener("pointerleave", () => { if (this.hooks.hover) this.hooks.hover(null); });
      el.addEventListener("dblclick", (e) => { const lb = this.at(e); if (lb) this.zoomBy(1.8, lb); });
      el.addEventListener("wheel", (e) => {
        if (!(e.ctrlKey || e.metaKey) && !document.fullscreenElement) return;      // plain scrolling must still scroll the page
        e.preventDefault();
        this.zoomBy(Math.exp(-e.deltaY * 0.0025));
      }, { passive: false });
      el.addEventListener("keydown", (e) => {
        const step = 6 / this.view.zoom;
        const act = { ArrowLeft: () => this.turn(step, 0), ArrowRight: () => this.turn(-step, 0), ArrowUp: () => this.turn(0, -step), ArrowDown: () => this.turn(0, step),
          "+": () => this.zoomBy(1.4), "=": () => this.zoomBy(1.4), "-": () => this.zoomBy(1 / 1.4), "0": () => this.setView({ l0: 0, b0: 0, zoom: 1 }) }[e.key];
        if (act) { e.preventDefault(); act(); }
      });
    }
  }

  return { View, directions, project, unproject, colorIndex, span, ticks, thumbnail, offset, unit, stretchOf, fieldOfView, D2R, R2D };
})();
