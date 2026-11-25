// node explorer/test/interp.test.js CASES.json
const HP = require("../src/healpix.js");
const cases = JSON.parse(require("fs").readFileSync(process.argv[2], "utf8"));
let fail = 0;
for (const nside of Object.keys(cases)) {
  const c = cases[nside], T = HP.ringTable(+nside), map = Float64Array.from(c.map);
  let worst = 0;
  for (let i = 0; i < c.z.length; i++) worst = Math.max(worst, Math.abs(HP.sample(T, +nside, c.z[i], c.phi[i], map) - c.val[i]));
  // the RING -> NESTED table must be a permutation
  const seen = new Uint8Array(T.np); let dup = 0;
  for (const p of T.r2n) { if (seen[p]) dup++; seen[p] = 1; }
  console.log(`nside ${nside}: ${c.z.length} points, worst difference from healpy ${worst.toExponential(2)} (values 0 to 200), repeated table entries ${dup}`);
  if (worst > 1e-6 || dup) fail++;
}
console.log(fail ? "FAIL" : "PASS");
process.exit(fail ? 1 : 0);
