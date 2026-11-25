// HEALPix pixel numbering, NESTED and RING. z = sin(latitude), phi = longitude in radians.
// Ported from the reference C++ (healpix_base.cc) and checked against healpy in explorer/test.
const HP = (() => {
  const HALFPI = Math.PI / 2, TWOPI = 2 * Math.PI;
  const JRLL = [2, 2, 2, 2, 3, 3, 3, 3, 4, 4, 4, 4];
  const JPLL = [1, 3, 5, 7, 0, 2, 4, 6, 1, 3, 5, 7];

  function spread(v) {
    v &= 0xffff;
    v = (v | (v << 8)) & 0x00ff00ff;
    v = (v | (v << 4)) & 0x0f0f0f0f;
    v = (v | (v << 2)) & 0x33333333;
    v = (v | (v << 1)) & 0x55555555;
    return v;
  }
  function compress(v) {
    v &= 0x55555555;
    v = (v | (v >>> 1)) & 0x33333333;
    v = (v | (v >>> 2)) & 0x0f0f0f0f;
    v = (v | (v >>> 4)) & 0x00ff00ff;
    v = (v | (v >>> 8)) & 0x0000ffff;
    return v;
  }
  function wrapTT(phi) {
    let tt = phi / HALFPI;
    tt -= 4 * Math.floor(tt / 4);
    return tt >= 4 ? 0 : tt;
  }

  // Pixel that contains direction (z, phi), NESTED numbering.
  function zphi2nest(nside, z, phi) {
    const za = Math.abs(z), tt = wrapTT(phi);
    let face, ix, iy;
    if (za <= 2 / 3) {
      const t1 = nside * (0.5 + tt), t2 = nside * (z * 0.75);
      const jp = Math.floor(t1 - t2), jm = Math.floor(t1 + t2);
      const ifp = Math.floor(jp / nside), ifm = Math.floor(jm / nside);
      face = ifp === ifm ? (ifp | 4) : ifp < ifm ? ifp : ifm + 8;
      ix = jm & (nside - 1);
      iy = nside - (jp & (nside - 1)) - 1;
    } else {
      let ntt = Math.floor(tt);
      if (ntt > 3) ntt = 3;
      const tp = tt - ntt, tmp = nside * Math.sqrt(3 * (1 - za));
      let jp = Math.floor(tp * tmp), jm = Math.floor((1 - tp) * tmp);
      if (jp >= nside) jp = nside - 1;
      if (jm >= nside) jm = nside - 1;
      if (z >= 0) { face = ntt; ix = nside - jm - 1; iy = nside - jp - 1; }
      else { face = ntt + 8; ix = jp; iy = jm; }
    }
    return face * nside * nside + (spread(ix) | (spread(iy) << 1));
  }

  // Pixel that contains direction (z, phi), RING numbering.
  function zphi2ring(nside, z, phi) {
    const za = Math.abs(z), tt = wrapTT(phi);
    const nl4 = 4 * nside;
    if (za <= 2 / 3) {
      const t1 = nside * (0.5 + tt), t2 = nside * z * 0.75;
      const jp = Math.floor(t1 - t2), jm = Math.floor(t1 + t2);
      const ir = nside + 1 + jp - jm;
      const kshift = 1 - (ir & 1);
      const t = jp + jm - nside + kshift + 1 + nl4 + nl4;
      const ip = (t >> 1) % nl4;
      return 2 * nside * (nside - 1) + (ir - 1) * nl4 + ip;
    }
    const tp = tt - Math.floor(tt), tmp = nside * Math.sqrt(3 * (1 - za));
    const jp = Math.floor(tp * tmp), jm = Math.floor((1 - tp) * tmp);
    const ir = jp + jm + 1;
    let ip = Math.floor(tt * ir);
    if (ip >= 4 * ir) ip = 4 * ir - 1;
    return z > 0 ? 2 * ir * (ir - 1) + ip : 12 * nside * nside - 2 * ir * (ir + 1) + ip;
  }

  // Centre of a NESTED pixel: writes z and phi into out[0], out[1].
  function nest2zphi(nside, pix, out) {
    const npface = nside * nside;
    const face = Math.floor(pix / npface), ipf = pix - face * npface;
    const ix = compress(ipf), iy = compress(ipf >>> 1);
    const jr = JRLL[face] * nside - ix - iy - 1;
    let nr, z;
    if (jr < nside) { nr = jr; z = 1 - (nr * nr) / (3 * npface); }
    else if (jr > 3 * nside) { nr = 4 * nside - jr; z = (nr * nr) / (3 * npface) - 1; }
    else { nr = nside; z = ((2 * nside - jr) * 2) / (3 * nside); }
    let t = JPLL[face] * nr + ix - iy;
    if (t < 0) t += 8 * nr; else if (t >= 8 * nr) t -= 8 * nr;
    out[0] = z;
    out[1] = (0.5 * HALFPI * t) / nr;
    return out;
  }

  // Unit vectors of every NESTED pixel centre, packed x,y,z.
  function pixelVectors(nside) {
    const n = 12 * nside * nside, v = new Float32Array(3 * n), o = [0, 0];
    for (let p = 0; p < n; p++) {
      nest2zphi(nside, p, o);
      const s = Math.sqrt(Math.max(0, 1 - o[0] * o[0]));
      v[3 * p] = s * Math.cos(o[1]);
      v[3 * p + 1] = s * Math.sin(o[1]);
      v[3 * p + 2] = o[0];
    }
    return v;
  }

  // ---- smooth sampling between pixel centres (the HEALPix "get_interpol" scheme, which works ring by ring)
  // Per-Nside tables: for each ring its first pixel, pixel count, colatitude and half-pixel shift, plus RING -> NESTED numbering.
  const tables = {};
  function ringTable(nside) {
    if (tables[nside]) return tables[nside];
    const n4 = 4 * nside, np = 12 * nside * nside, ncap = 2 * nside * (nside - 1);
    const start = new Int32Array(n4 + 1), count = new Int32Array(n4 + 1), theta = new Float64Array(n4 + 1), shift = new Float32Array(n4 + 1);
    for (let ring = 1; ring < n4; ring++) {
      const north = ring > 2 * nside ? n4 - ring : ring;
      let th, cnt, sh, st;
      if (north < nside) {
        const tmp = (north * north) / (3 * nside * nside);
        th = Math.atan2(Math.sqrt(tmp * (2 - tmp)), 1 - tmp); cnt = 4 * north; sh = 0.5; st = 2 * north * (north - 1);
      } else {
        th = Math.acos(((2 * nside - north) * 2) / (3 * nside)); cnt = n4; sh = ((north - nside) & 1) === 0 ? 0.5 : 0; st = ncap + (north - nside) * cnt;
      }
      if (north !== ring) { th = Math.PI - th; st = np - st - cnt; }
      start[ring] = st; count[ring] = cnt; theta[ring] = th; shift[ring] = sh;
    }
    const r2n = new Int32Array(np), o = [0, 0];
    for (let p = 0; p < np; p++) { nest2zphi(nside, p, o); r2n[zphi2ring(nside, o[0], o[1])] = p; }
    return (tables[nside] = { start, count, theta, shift, r2n, np, n4 });
  }
  // Value at direction (z, phi) blended from the four nearest pixel centres. `c` holds one number per
  // NESTED pixel; numbers above 255 mean "no data", and then -1 comes back so the caller can fall back.
  function sample(T, nside, z, phi, c) {
    const n4 = T.n4, az = z < 0 ? -z : z, start = T.start, count = T.count, theta = T.theta, shift = T.shift, r2n = T.r2n;
    let ir1;
    if (az <= 2 / 3) ir1 = Math.floor(nside * (2 - 1.5 * z));
    else { const ir = Math.floor(nside * Math.sqrt(3 * (1 - az))); ir1 = z > 0 ? ir : n4 - ir - 1; }
    const ir2 = ir1 + 1, th = Math.acos(z);
    let p0 = 0, p1 = 0, p2 = 0, p3 = 0, w0 = 0, w1 = 0, w2 = 0, w3 = 0;
    if (ir1 > 0) {
      const nr = count[ir1], t = (phi * nr) / TWOPI - shift[ir1];
      let i1 = Math.floor(t), i2 = i1 + 1;
      const w = t - i1;
      if (i1 < 0) i1 += nr;
      if (i2 >= nr) i2 -= nr;
      p0 = start[ir1] + i1; p1 = start[ir1] + i2; w0 = 1 - w; w1 = w;
    }
    if (ir2 < n4) {
      const nr = count[ir2], t = (phi * nr) / TWOPI - shift[ir2];
      let i1 = Math.floor(t), i2 = i1 + 1;
      const w = t - i1;
      if (i1 < 0) i1 += nr;
      if (i2 >= nr) i2 -= nr;
      p2 = start[ir2] + i1; p3 = start[ir2] + i2; w2 = 1 - w; w3 = w;
    }
    if (ir1 === 0) {                                     // above the first ring: share with the pixels across the pole
      const wt = th / theta[ir2], f = (1 - wt) * 0.25;
      w2 *= wt; w3 *= wt; w0 = f; w1 = f; w2 += f; w3 += f;
      p0 = (p2 + 2) & 3; p1 = (p3 + 2) & 3;
    } else if (ir2 === n4) {                             // below the last ring
      const wt = (th - theta[ir1]) / (Math.PI - theta[ir1]), f = wt * 0.25;
      w0 *= 1 - wt; w1 *= 1 - wt; w0 += f; w1 += f; w2 = f; w3 = f;
      p2 = ((p0 + 2) & 3) + T.np - 4; p3 = ((p1 + 2) & 3) + T.np - 4;
    } else {
      const wt = (th - theta[ir1]) / (theta[ir2] - theta[ir1]);
      w0 *= 1 - wt; w1 *= 1 - wt; w2 *= wt; w3 *= wt;
    }
    const a = c[r2n[p0]], b = c[r2n[p1]], d = c[r2n[p2]], e = c[r2n[p3]];
    if (a > 255 || b > 255 || d > 255 || e > 255) return -1;
    return w0 * a + w1 * b + w2 * d + w3 * e;
  }

  const npix = (nside) => 12 * nside * nside;
  // Side of a square with the same area as one pixel, in arcminutes.
  const pixelArcmin = (nside) => Math.sqrt((4 * Math.PI) / npix(nside)) * (180 / Math.PI) * 60;

  return { zphi2nest, zphi2ring, nest2zphi, pixelVectors, ringTable, sample, npix, pixelArcmin, TWOPI, HALFPI };
})();
if (typeof module !== "undefined") module.exports = HP;
