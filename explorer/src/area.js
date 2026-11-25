// Statistics of a disk of sky, and how it ranks among same-size disks placed all over the sky.
// Works on the page's maps averaged to Nside 128 (27′ pixels), using only unmasked sky.
const Area = (() => {
  const NS = 128, D2R = Math.PI / 180, PER = (NS / 8) ** 2;      // pixels of this grid inside one Nside-8 pixel
  const PAD = 7.6 * D2R;                                         // an Nside-8 pixel reaches at most 7.5° from its centre
  let ready = null;

  // Built once. W is the unmasked share of each pixel; the other arrays are fields already multiplied by it,
  // so a mean over unmasked sky is (sum of field) / (sum of W).
  function build(T256, M256, dust, sync) {
    const n = 12 * NS * NS, W = new Float32Array(n), TW = new Float32Array(n), T2W = new Float32Array(n), DW = new Float32Array(n), SW = new Float32Array(n);
    for (let p = 0; p < n; p++) {
      let w = 0, t = 0, t2 = 0, all = 0;
      for (let k = 4 * p; k < 4 * p + 4; k++) {
        if (T256[k] !== T256[k]) continue;
        all += T256[k] / 4;
        if (M256[k] >= 0.9) { w++; t += T256[k]; t2 += T256[k] * T256[k]; }
      }
      W[p] = w / 4; TW[p] = t / 4; T2W[p] = t2 / 4;
      DW[p] = dust && dust[p] === dust[p] ? dust[p] * W[p] : 0;
      // The 30 GHz map holds the background too, so the cleaned map is taken off to leave the Galaxy's low-frequency glow.
      SW[p] = sync && sync[p] === sync[p] ? (sync[p] - all) * W[p] : 0;
    }
    return { n, W, TW, T2W, DW, SW, vec: HP.pixelVectors(NS), parents: HP.pixelVectors(8), centres: HP.pixelVectors(16) };
  }
  function prepare() {
    if (!ready) ready = Promise.all([Store.get("smica.I_STOKES"), Store.get("mask_int.TMASK"), Store.get("f857.I_STOKES"), Store.get("f030.I_STOKES")]).then((a) => build(...a));
    return ready;
  }

  // One disk: centre (cx, cy, cz), radius r in degrees. Also the ring of equal area just outside it.
  // Whole Nside-8 pixels that cannot reach the ring are skipped, so the cost follows the disk's size.
  function measure(P, cx, cy, cz, r) {
    const cosIn = Math.cos(r * D2R), cosOut = Math.max(-1, 2 * cosIn - 1);
    const reach = Math.cos(Math.min(Math.PI, Math.acos(cosOut) + PAD));
    const { vec, parents, W, TW, T2W, DW, SW } = P;
    let nIn = 0, wIn = 0, sT = 0, sT2 = 0, sD = 0, sS = 0, nOut = 0, wOut = 0, sTo = 0;
    for (let q = 0; q < 768; q++) {
      if (cx * parents[3 * q] + cy * parents[3 * q + 1] + cz * parents[3 * q + 2] < reach) continue;
      for (let p = q * PER, e = p + PER; p < e; p++) {
        const d = cx * vec[3 * p] + cy * vec[3 * p + 1] + cz * vec[3 * p + 2];
        if (d >= cosIn) { nIn++; const w = W[p]; if (w > 0) { wIn += w; sT += TW[p]; sT2 += T2W[p]; sD += DW[p]; sS += SW[p]; } }
        else if (d >= cosOut) { nOut++; const w = W[p]; if (w > 0) { wOut += w; sTo += TW[p]; } }
      }
    }
    if (!(wIn > 0)) return { clear: 0, n: nIn };
    const mean = sT / wIn;
    return { clear: wIn / nIn, n: nIn, mean, spread: Math.sqrt(Math.max(0, sT2 / wIn - mean * mean)),
      contrast: nOut && wOut / nOut >= 0.5 ? mean - sTo / wOut : null, dust: sD / wIn, sync: sS / wIn };
  }

  // The same disk at 3,072 evenly spread places. Places with under 70% unmasked sky are left out.
  // Yields to the page between batches; `alive` lets a newer request cancel this one.
  async function compare(area, alive) {
    const P = await prepare(), c = unit(area.l, area.b), cen = P.centres;
    const out = { own: measure(P, c[0], c[1], c[2], area.r), mean: [], contrast: [], spread: [], dust: [], sync: [], tried: cen.length / 3 };
    for (let i = 0; i < out.tried; i++) {
      if (i % 64 === 0) { await new Promise((go) => setTimeout(go)); if (!alive()) return null; }
      const m = measure(P, cen[3 * i], cen[3 * i + 1], cen[3 * i + 2], area.r);
      if (!(m.clear >= 0.7)) continue;
      out.mean.push(m.mean); out.spread.push(m.spread); out.dust.push(m.dust); out.sync.push(m.sync);
      if (m.contrast !== null) out.contrast.push(m.contrast);
    }
    return out;
  }

  // Mean inside the disk, unmasked sky only, for any maps stored at this grid's Nside.
  async function means(area, maps) {
    const P = await prepare(), c = unit(area.l, area.b), cosIn = Math.cos(area.r * D2R), { vec, W, n } = P;
    const sums = maps.map(() => 0);
    let w = 0;
    for (let p = 0; p < n; p++) {
      if (!(W[p] > 0) || c[0] * vec[3 * p] + c[1] * vec[3 * p + 1] + c[2] * vec[3 * p + 2] < cosIn) continue;
      w += W[p];
      for (let k = 0; k < maps.length; k++) { const v = maps[k][p]; if (v === v) sums[k] += v * W[p]; }
    }
    return sums.map((s) => (w > 0 ? s / w : NaN));
  }

  const unit = (l, b) => { const k = Math.cos(b * D2R); return [k * Math.cos(l * D2R), k * Math.sin(l * D2R), Math.sin(b * D2R)]; };
  // Where x sits among the values: how many are at or below it, and at or above it.
  const rank = (values, x) => { let lo = 0, hi = 0; for (const v of values) { if (v <= x) lo++; if (v >= x) hi++; } return { lo, hi, n: values.length }; };
  // Solid angle of a disk of radius r degrees, in square degrees.
  const squareDegrees = (r) => 2 * Math.PI * (1 - Math.cos(r * D2R)) * (180 / Math.PI) ** 2;

  return { NS, build, prepare, measure, compare, means, rank, squareDegrees, unit };
})();
if (typeof module !== "undefined") module.exports = Area;
