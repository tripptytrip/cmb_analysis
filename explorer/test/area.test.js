// node explorer/test/area.test.js   - the fast disk measure against a plain one that visits every pixel
global.HP = require("../src/healpix.js");
const Area = require("../src/area.js");
let seed = 12345;
const rnd = () => (seed = (seed * 1103515245 + 12345) % 2147483648) / 2147483648;
const n256 = 12 * 256 * 256, n128 = 12 * 128 * 128;
const T = new Float32Array(n256), M = new Float32Array(n256), D = new Float32Array(n128), S = new Float32Array(n128);
for (let i = 0; i < n256; i++) { T[i] = (rnd() - 0.5) * 400; M[i] = rnd() < 0.2 ? rnd() : 1; }
for (let i = 0; i < n128; i++) { D[i] = rnd() * 10; S[i] = rnd() * 100; }
const P = Area.build(T, M, D, S), v = P.vec;
function plain(cx, cy, cz, r) {
  const cosIn = Math.cos((r * Math.PI) / 180), cosOut = Math.max(-1, 2 * cosIn - 1);
  let nIn = 0, wIn = 0, sT = 0, sT2 = 0, sD = 0, sS = 0, nOut = 0, wOut = 0, sTo = 0;
  for (let p = 0; p < n128; p++) {
    const d = cx * v[3 * p] + cy * v[3 * p + 1] + cz * v[3 * p + 2];
    if (d >= cosIn) { nIn++; wIn += P.W[p]; sT += P.TW[p]; sT2 += P.T2W[p]; sD += P.DW[p]; sS += P.SW[p]; }
    else if (d >= cosOut) { nOut++; wOut += P.W[p]; sTo += P.TW[p]; }
  }
  const mean = sT / wIn;
  return { n: nIn, clear: wIn / nIn, mean, spread: Math.sqrt(Math.max(0, sT2 / wIn - mean * mean)), contrast: nOut && wOut / nOut >= 0.5 ? mean - sTo / wOut : null, dust: sD / wIn, sync: sS / wIn };
}
let worst = 0, bad = 0, cases = 0;
for (const r of [1, 1.7, 3, 6.4, 10, 25, 45, 60, 89, 90]) for (let t = 0; t < 40; t++) {
  const z = rnd() * 2 - 1, ph = rnd() * 6.2831853, s = Math.sqrt(1 - z * z), c = [s * Math.cos(ph), s * Math.sin(ph), z];
  const a = Area.measure(P, c[0], c[1], c[2], r), b = plain(c[0], c[1], c[2], r);
  cases++;
  if (a.n !== b.n) { bad++; if (bad < 4) console.log("pixel count differs", r, a.n, b.n); }
  for (const k of ["clear", "mean", "spread", "contrast", "dust", "sync"]) {
    if ((a[k] === null) !== (b[k] === null)) { bad++; continue; }
    if (a[k] !== null) worst = Math.max(worst, Math.abs(a[k] - b[k]) / (1 + Math.abs(b[k])));
  }
}
const expect = Area.squareDegrees(10) / (41252.96 / n128), got = Area.measure(P, 0.6, 0.0, 0.8, 10).n;
console.log(`${cases} disks: pixel-count mismatches ${bad}, worst relative difference ${worst.toExponential(2)}`);
console.log(`a 10-degree disk holds ${got} pixels; its area predicts ${expect.toFixed(0)}`);
console.log("rank check", JSON.stringify(Area.rank([1, 2, 2, 3, 5], 2)), "| whole sky", Area.squareDegrees(180).toFixed(1), "sq deg");
const ok = !bad && worst < 1e-4 && Math.abs(got - expect) / expect < 0.02;
console.log(ok ? "PASS" : "FAIL");
process.exit(ok ? 0 : 1);
