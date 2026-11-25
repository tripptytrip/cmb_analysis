// node explorer/test/healpix.test.js CASES.json
const HP = require("../src/healpix.js");
const c = JSON.parse(require("fs").readFileSync(process.argv[2], "utf8"));
let bad = 0, total = 0;
for (const scheme of ["nest", "ring"]) {
  const f = scheme === "nest" ? HP.zphi2nest : HP.zphi2ring;
  for (const nside of Object.keys(c[scheme])) {
    const want = c[scheme][nside];
    let miss = 0;
    for (let i = 0; i < want.length; i++) { total++; if (f(+nside, c.z[i], c.phi[i]) !== want[i]) { miss++; if (miss <= 3) console.log(scheme, nside, "z", c.z[i], "phi", c.phi[i], "got", f(+nside, c.z[i], c.phi[i]), "want", want[i]); } }
    bad += miss;
    console.log(`${scheme} nside ${nside}: ${want.length - miss}/${want.length} match`);
  }
}
for (const nside of Object.keys(c.centres)) {
  const w = c.centres[nside], o = [0, 0];
  let worst = 0;
  for (let p = 0; p < w.z.length; p++) {
    HP.nest2zphi(+nside, p, o);
    let dphi = Math.abs(o[1] - w.phi[p]); if (dphi > Math.PI) dphi = 2 * Math.PI - dphi;
    worst = Math.max(worst, Math.abs(o[0] - w.z[p]), dphi);
    total++;
    if (HP.zphi2nest(+nside, o[0], o[1]) !== p) bad++;
  }
  console.log(`centres nside ${nside}: worst error ${worst.toExponential(2)} rad`);
  if (worst > 1e-9) bad++;
}
console.log(bad === 0 ? `PASS (${total} checks)` : `FAIL: ${bad} mismatches of ${total}`);
process.exit(bad === 0 ? 0 : 1);
