// What each file and column is, in plain words. Numbers come from DATA (measured from the files)
// or from Planck's own documentation, which is named where it is used. `backticks` mark names as code.
const CONTENT = (() => {
  const f = DATA.facts, L = DATA.layers, pct = F.pct, num = F.num;
  const FREQS = ["030", "044", "070", "100", "143", "217", "353", "545", "857"];
  // Planck 2018 results I, Table 4
  const BEAM = { "030": 32.29, "044": 27.94, "070": 13.08, 100: 9.66, 143: 7.22, 217: 4.9, 353: 4.92, 545: 4.67, 857: 4.22 };
  const TNOISE = { "030": "2.5", "044": "2.7", "070": "3.5", 100: "1.29", 143: "0.55", 217: "0.78", 353: "2.56" };
  const PNOISE = { "030": "3.5", "044": "4.0", "070": "5.0", 100: "1.96", 143: "1.17", 217: "1.75", 353: "7.31" };
  const KJY = { 545: "0.78", 857: "0.72" };
  const scale = (fw) => DATA.scales.find((s) => s.fwhm === fw);

  const STOKES_Q = [
    "One of two numbers that describe linear polarisation: the direction in which the light's electric field prefers to swing. Q is positive when that direction runs north to south on the sky, and negative when it runs east to west.",
  ];
  const STOKES_U = [
    "The partner of Q: the same measurement for the two diagonal directions. Which diagonal counts as positive depends on the convention. These files use the one called COSMO (header keyword `POLCCONV`), the opposite of the IAU convention used by many other astronomy tools, so U changes sign between the two.",
  ];

  // Two views of a half-mission column: how strong the noise is, and one sample of it.
  const HM_VIEWS = (c) => [
    ["Noise level", `hm.${c}.rms`, "Shown: the spread of (first half − second half) ÷ 2 inside each block of 256 file pixels. Along the Galactic plane the two files are almost identical, so that pale strip says nothing about the real noise."],
    ["One noise sample", `hm.${c}`, "Shown: (first half − second half) ÷ 2, averaged in blocks of 1,024 file pixels"]];

  const smicaColumns = [
    { name: "I_STOKES", short: "Temperature", layer: "smica.I_STOKES",
      variants: [["as stored", "smica.I_STOKES"], ["1°", "smica.I_STOKES.s60"], ["2°", "smica.I_STOKES.s120"], ["5°", "smica.I_STOKES.s300"], ["10°", "smica.I_STOKES.s600"], ["20°", "smica.I_STOKES.s1200"]],
      long: [
        `How much warmer or colder than average the microwave background is in each pixel. The file stores kelvin; this page shows millionths of a kelvin (µK).`,
        `The average temperature (2.7255 K) and the dipole caused by our motion through space are not in the map, so the values scatter around zero. Outside the masked sky the spread from pixel to pixel is ${num(f.t_std_keep)} µK, of which about ${num(f.t_noise, 2)} µK is instrument noise.`,
        `Along the plane of the Galaxy the cleaning breaks down and values run from ${num(f.t_min_all, 4)} to +${num(f.t_max_all, 4)} µK. Those are the pixels the masks remove.`,
      ] },
    { name: "Q_STOKES", short: "Polarisation, north–south against east–west", layer: "smica.Q_STOKES",
      variants: [["as stored", "smica.Q_STOKES"], ["1°", "smica.Q_STOKES.s60"], ["5°", "smica.Q_STOKES.s300"]],
      long: [...STOKES_Q,
        `At full resolution this column is almost all noise: the spread is ${num(f.q_std_keep)} µK per pixel, while the best-fit model expects a real signal of about ${num(scale(5).p_signal, 2)} µK. The signal only starts to show after averaging over patches of a degree or more, which is what the smoothing control does.`] },
    { name: "U_STOKES", short: "Polarisation, the two diagonals", layer: "smica.U_STOKES",
      variants: [["as stored", "smica.U_STOKES"], ["1°", "smica.U_STOKES.s60"], ["5°", "smica.U_STOKES.s300"]],
      long: [...STOKES_U, `Like Q, it is almost all noise at full resolution (${num(f.u_std_keep)} µK per pixel).`] },
    { name: "TMASK", short: "SMICA's own trust map, temperature", layer: "smica.TMASK",
      long: [
        `SMICA's own confidence mask for temperature: 1 where SMICA trusts its cleaning, 0 where it does not. ${pct(f.smica_tmask)} of the sky is 1.`,
        `This is not the common mask in the separate mask file. That one keeps ${pct(f.fsky_int)} and is the one Planck recommends for analysis. The two disagree in ${F.int(f.tmask_differs)} pixels.`] },
    { name: "PMASK", short: "SMICA's own trust map, polarisation", layer: "smica.PMASK",
      long: [`The same for the Q and U columns. ${pct(f.smica_pmask)} of the sky is 1. The common polarisation mask in the separate file is stricter (${pct(f.fsky_pol)}).`] },
    { name: "I_STOKES_INP", short: "Temperature with the Galaxy filled in, for pictures", layer: "smica.I_STOKES_INP",
      long: [
        `A picture version of the temperature map. Planck's documentation describes the inpainted maps as “intended for PR purposes”. The worst of the Galactic plane (${pct(1 - f.smica_tmaskinp)} of the sky, marked by \`TMASKINP\`) has been filled with plausible-looking background so that the whole sky can be shown.`,
        `Measured here, it is close to \`I_STOKES\` but identical nowhere: outside the filled region the two differ by 17 µK per pixel (rms). For analysis use \`I_STOKES\` with a mask.`,
        `The smoothed views of the temperature on this page start from this column, so that the bright plane does not smear across the sky.`] },
    { name: "Q_STOKES_INP", short: "Filtered Q, for pictures", layer: "smica.Q_STOKES_INP",
      long: [
        `A picture version of Q, also “intended for PR purposes”. It is more than Q with the gaps filled: it has been heavily filtered. Its spread is ${num(f.qinp_std_keep, 2)} µK per pixel against ${num(f.q_std_keep)} µK for \`Q_STOKES\`.`,
        `Measured here, it keeps about 80% of the power of \`Q_STOKES\` at multipoles 50 to 100, 37% at 200, 12% at 400, and almost none above 800. What is left is a mix of real polarisation pattern and leftover noise at scales of a degree or so.`] },
    { name: "U_STOKES_INP", short: "Filtered U, for pictures", layer: "smica.U_STOKES_INP",
      long: [`The picture version of U, filtered the same way as \`Q_STOKES_INP\`.`] },
    { name: "TMASKINP", short: "Where the temperature was filled in", layer: "smica.TMASKINP",
      long: [`Marks the pixels that were filled in to make \`I_STOKES_INP\`: 0 inside the filled region, 1 elsewhere. ${pct(f.smica_tmaskinp)} of the sky is 1.`] },
    { name: "PMASKINP", short: "Where the polarisation was filled in", layer: "smica.PMASKINP",
      long: [`The same for the picture versions of Q and U. ${pct(f.smica_pmaskinp)} of the sky is 1.`] },
  ];

  const items = {
    smica: {
      kind: "map", label: "CMB map (SMICA)", sub: "2.01 GB · I Q U + masks", thumb: "smica.I_STOKES", first: "I_STOKES",
      title: "Cleaned CMB map (SMICA)", files: ["COM_CMB_IQU-smica_2048_R3.00_full.fits"],
      what: [
        "Planck's picture of the microwave background with the glow of our own Galaxy removed as far as possible. It was made by combining the nine frequency maps so that whatever changes with frequency (the Galaxy) cancels and whatever stays the same (the background) remains.",
        "SMICA is one of four methods Planck used for this. The other three (Commander, NILC and SEVEM) give very similar maps. This is the file a collision search would run on.",
      ],
      facts: [["Sharpness", "5′", "width of the blur (FWHM)"], ["Unit", "K_CMB", "shown here as µK"]],
      search: `For a collision search: use \`I_STOKES\` together with the common temperature mask. At the sizes a collision would affect (a degree and up) the instrument noise is under 1 µK against fluctuations of ${num(scale(600).t_signal, 2)} to ${num(scale(60).t_signal, 2)} µK, so noise is not the limit. The limit is the ordinary random pattern of the background itself, which is why simulated skies are needed to judge anything that turns up.`,
      tables: [
        { hdu: 1, title: "Table 1: the map", rowIs: "one row per sky pixel", columns: smicaColumns },
        { hdu: 2, title: "Table 2: the blur", rowIs: "one row per multipole ℓ, from ℓ = 0", chart: "beam", columns: [
          { name: "INT_BEAM", short: "How much of each scale survives, temperature",
            long: [`How much of each angular scale survives the blurring of the telescope and the processing. Row n is multipole ℓ = n. A value of 1 means untouched, 0 means erased.`,
              `Rows 0 and 1 are exactly zero, which says the map carries no average level and no dipole. Down to about ℓ = 3000 the curve matches a Gaussian blur ${num(DATA.beam.fwhm_int, 2)}′ wide, the “5 arcminute resolution” Planck quotes. Half of the amplitude is gone by ℓ = ${F.int(DATA.beam.half_l)}.`] },
          { name: "POL_BEAM", short: "The same for polarisation",
            long: [`The same curve for the Q and U columns. It follows the temperature curve closely (${num(DATA.beam.fwhm_pol, 2)}′) and is then cut to zero above ℓ = ${F.int(DATA.beam.pol_last)}.`] },
        ] },
      ],
      extras: ["area", "cutout", "beam", "rows", "header"],
    },

    hm: {
      kind: "map", label: "Half-mission pair", sub: "2 × 604 MB · I Q U", thumb: "hm.I_STOKES.rms", first: "I_STOKES",
      title: "Half-mission maps", files: ["COM_CMB_IQU-smica_2048_R3.00_hm1.fits", "COM_CMB_IQU-smica_2048_R3.00_hm2.fits"],
      what: [
        "The same cleaned map made twice: once from the first half of the mission's observations and once from the second. The sky is the same in both; the instrument noise is not. Half of their difference therefore cancels the sky and leaves a sample of the noise.",
        "The maps shown here are that half-difference. This page made them from the two files; neither file contains them. Planck's documentation says such maps give an approximate noise estimate and “should be used with caution”.",
      ],
      facts: [["Noise per pixel, T", `${num(f.t_noise)} µK`, "full resolution, outside the masks"], ["Noise per pixel, Q", `${num(f.q_noise)} µK`, ""], ["Noise per pixel, U", `${num(f.u_noise)} µK`, ""]],
      search: "For a collision search: noise is not what limits the temperature map at any scale of interest. It does limit polarisation, where signal and noise are about equal from a degree upwards (see the table below).",
      tables: [
        { hdu: 1, title: "Table 1 in each file", rowIs: "one row per sky pixel", columns: [
          { name: "I_STOKES", short: "Temperature, half the data", layer: "hm.I_STOKES.rms", variantLabel: "Showing", variants: HM_VIEWS("I_STOKES"),
            long: [`Temperature from one half of the mission. Each file on its own looks just like the full map. What is worth seeing is (first half − second half) ÷ 2, which is noise with the sky removed.`,
              `At full resolution the spread of that difference is ${num(f.t_noise)} µK per pixel outside the masks. It follows how often each part of the sky was observed: about ${num(f.t_noise_pole, 2)} µK near the ecliptic poles and ${num(f.t_noise_plane, 2)} µK near the ecliptic plane.`] },
          { name: "Q_STOKES", short: "Q, half the data", layer: "hm.Q_STOKES.rms", variantLabel: "Showing", variants: HM_VIEWS("Q_STOKES"),
            long: [`Q from one half of the mission. The half-difference has a spread of ${num(f.q_noise)} µK per pixel, as large as \`Q_STOKES\` in the full map (${num(f.q_std_keep)} µK). In other words the full Q map at this resolution is noise.`,
              `Near the ecliptic poles it is about ${num(f.q_noise_pole, 2)} µK, near the ecliptic plane ${num(f.q_noise_plane, 2)} µK.`] },
          { name: "U_STOKES", short: "U, half the data", layer: "hm.U_STOKES.rms", variantLabel: "Showing", variants: HM_VIEWS("U_STOKES"),
            long: [`U from one half of the mission. Half-difference spread: ${num(f.u_noise)} µK per pixel.`] },
        ] },
      ],
      extras: ["noise", "area", "rows", "header"],
    },

    mask_int: {
      kind: "map", label: "Common mask, temperature", sub: "201 MB · 1 column", thumb: "mask_int.TMASK", first: "TMASK",
      title: "Common mask for temperature", files: ["COM_Mask_CMB-common-Mask-Int_2048_R3.00.fits"],
      what: [
        `Where to trust the cleaned temperature maps: 1 means use this pixel, 0 means leave it out. It keeps ${pct(f.fsky_int)} of the sky.`,
        "It was built from the places where Planck's four cleaning methods disagree with one another, then widened with some of their individual masks. Planck calls it the preferred mask for temperature analysis.",
      ],
      facts: [["Sky kept", pct(f.fsky_int), `${F.int(L["mask_int.TMASK"].stats.n_kept)} pixels`], ["Sky removed", pct(1 - f.fsky_int), ""]],
      search: `For a collision search: ${pct(1 - f.fsky_int, 0)} of the sky is hidden, most of it a band along the Galactic plane. A disk that crosses the band is only partly visible, and the smaller holes interrupt any filter run across the map, so the search has to carry the mask through every step.`,
      tables: [{ hdu: 1, title: "Table 1", rowIs: "one row per sky pixel", columns: [
        { name: "TMASK", short: "1 = use, 0 = leave out", layer: "mask_int.TMASK",
          long: ["Stored as a decimal number but only ever 0 or 1. In the reduced view on this page, pixels on the edge of a hole show in-between shades because each shown pixel averages 64 of the file's pixels."] }] }],
      extras: ["area", "rows", "header"],
    },
    mask_pol: {
      kind: "map", label: "Common mask, polarisation", sub: "201 MB · 1 column", thumb: "mask_pol.PMASK", first: "PMASK",
      title: "Common mask for polarisation", files: ["COM_Mask_CMB-common-Mask-Pol_2048_R3.00.fits"],
      what: [`The same idea for the Q and U maps: 1 means use, 0 means leave out. It keeps ${pct(f.fsky_pol)} of the sky. Used together with the temperature mask, ${pct(f.fsky_both)} of the sky survives both.`],
      facts: [["Sky kept", pct(f.fsky_pol), `${F.int(L["mask_pol.PMASK"].stats.n_kept)} pixels`], ["Kept by both masks", pct(f.fsky_both), ""]],
      tables: [{ hdu: 1, title: "Table 1", rowIs: "one row per sky pixel", columns: [
        { name: "PMASK", short: "1 = use, 0 = leave out", layer: "mask_pol.PMASK", long: ["Only ever 0 or 1 in the file."] }] }],
      extras: ["area", "rows", "header"],
    },
    miss: {
      kind: "map", label: "Half-mission missing pixels", sub: "2 × 201 MB", thumb: "miss_int.TMASK", first: "TMASK",
      title: "Missing-pixel masks for the half-mission maps", files: ["COM_Mask_CMB-HM-Misspix-Mask-Int_2048_R3.00.fits", "COM_Mask_CMB-HM-Misspix-Mask-Pol_2048_R3.00.fits"],
      what: [
        `Each half of the mission left some pixels unobserved. These masks are 0 where a half-mission map has no real data (${pct(1 - f.miss_int)} of the sky) and 1 elsewhere. Planck's documentation strongly encourages using them whenever the half-mission maps are used.`,
        `The noise figures on this page use them together with the common masks, which leaves ${pct(f.fsky_hm_int)} of the sky for temperature.`,
      ],
      facts: [["Sky kept", pct(f.miss_int), "temperature file"], ["Sky kept", pct(f.miss_pol), "polarisation file"]],
      tables: [
        { hdu: 1, file: 0, title: "Table 1, temperature file", rowIs: "one row per sky pixel", columns: [
          { name: "TMASK", short: "1 = observed in both halves", layer: "miss_int.TMASK", long: ["The dark streaks and wedges follow Planck's scanning circles. They are stretches of the scan that one half of the mission did not cover."] }] },
        { hdu: 1, file: 1, title: "Table 1, polarisation file", rowIs: "one row per sky pixel", columns: [
          { name: "PMASK", short: "1 = observed in both halves", layer: "miss_pol.PMASK", long: ["The same for the polarisation maps."] }] },
      ],
      extras: ["area", "rows", "header"],
    },
  };

  // ---- the nine frequency maps
  const FREQ_WHAT = {
    "030": "The lowest of Planck's nine frequencies and the blurriest map. Besides the microwave background it shows synchrotron radiation, from fast electrons spiralling in the Galaxy's magnetic field, and the glow of hot gas. Both fade at higher frequencies.",
    "044": "Much like 30 GHz with a little less of the Galaxy in it.",
    "070": "Close to the frequency where the Galaxy is faintest compared with the background, so most of the sky away from the plane is already background. The last of the three channels from the Low Frequency Instrument, which are stored on a coarser grid than the rest.",
    100: "The first channel of the High Frequency Instrument. Away from the Galactic plane it is mostly background. It also picks up a spectral line of carbon monoxide from cold gas clouds.",
    143: "Planck's most sensitive channel for the background: the lowest noise of the nine.",
    217: "The background is still clear away from the plane, but the glow of dust grains in the Galaxy is rising and takes over at higher frequencies. This band also contains a carbon monoxide line.",
    353: "Dominated by the Galaxy's dust. The highest frequency at which Planck measured polarisation, and so the main map of polarised dust.",
    545: "Dust, and the combined glow of distant dusty galaxies. The background can no longer be seen by eye. The unit changes to MJy/sr and there is no polarisation.",
    857: "The highest frequency: almost entirely the Galaxy's dust. Intensity only.",
  };
  for (const fq of FREQS) {
    const ch = DATA.channels[fq], id = `f${fq}`, ghz = Number(fq), mjy = ghz >= 545, pol = !mjy, unit = mjy ? "MJy/sr" : "µK";
    const noiseUk = mjy ? null : Math.sqrt(ch.ii_cov_median) * 1e6;
    const cols = [
      { name: "I_STOKES", short: "Total brightness", layer: `${id}.I_STOKES`, long: [
        "The brightness of the sky at this frequency in each pixel, with everything added together: the microwave background, the Galaxy, distant galaxies and noise. The dipole from our motion has been removed.",
        mjy ? "At this frequency the file uses MJy/sr, a plain brightness unit, because almost nothing here is microwave background."
          : "The unit K_CMB is chosen so that a ripple in the background reads the same at every frequency, while anything with a different colour, such as the Galaxy, changes from map to map. That difference is the handle the cleaning methods use.",
        mjy ? "The colour scale is compressed (roughly logarithmic) so that faint dust far from the plane and the bright plane are both visible."
          : "The colour scale is linear near zero, so the background's ripples show, and compressed beyond a few hundred µK so the Galaxy does not swamp it.",
      ] },
    ];
    if (pol) cols.push(
      { name: "Q_STOKES", short: "Polarisation, north–south against east–west", layer: `${id}.Q_STOKES`, long: [...STOKES_Q,
        ghz <= 44 ? "At this frequency the polarised light is mostly synchrotron radiation, which traces the Galaxy's magnetic field in great loops reaching far from the plane."
          : ghz === 353 ? "At this frequency the polarised light is mostly from dust grains lined up by the Galaxy's magnetic field."
          : "Away from the Galactic plane this column is mostly noise."] },
      { name: "U_STOKES", short: "Polarisation, the two diagonals", layer: `${id}.U_STOKES`, long: STOKES_U });
    cols.push({ name: "HITS", short: "How many samples landed here", layer: `${id}.HITS`, long: [
      "How many detector samples fell in this pixel over the whole mission, all detectors of this channel together.",
      `Planck spun once a minute, sweeping circles that all pass close to the ecliptic poles, so those two regions were seen far more often than the rest. The median pixel has ${F.int(ch.hits_median)} samples; the most visited has ${F.int(ch.hits_max)}. More samples mean less noise.`] });
    const cov = (name, short, long, seq) => ({ name, short, layer: fq === "143" ? `${id}.${name}` : null, see: fq === "143" ? null : ["f143", name], long });
    cols.push(cov("II_COV", "Noise squared, brightness", [
      "The expected noise variance of the brightness in this pixel, which is the noise squared. It is close to a constant divided by `HITS`.",
      noiseUk ? `Its square root is the noise per pixel. The median outside the mask is ${num(noiseUk, 2)} µK.` : "Its square root is the noise per pixel."]));
    if (pol) cols.push(
      cov("IQ_COV", "How I noise and Q noise are tied", ["How strongly the noise in I and the noise in Q rise and fall together in this pixel. Zero would mean they are independent. It depends on the directions from which the detectors crossed the pixel, so it follows the scanning pattern."]),
      cov("IU_COV", "How I noise and U noise are tied", ["The same for I and U."]),
      cov("QQ_COV", "Noise squared, Q", ["The expected noise variance of Q in this pixel."]),
      cov("QU_COV", "How Q noise and U noise are tied", ["How strongly the noise in Q and the noise in U rise and fall together."]),
      cov("UU_COV", "Noise squared, U", ["The expected noise variance of U in this pixel."]));
    items[id] = {
      kind: "map", label: `${ghz} GHz`, sub: `${F.bytes(DATA.files[ch.file].bytes)} · ${pol ? "I Q U" : "I only"}`, thumb: `${id}.I_STOKES`, first: "I_STOKES",
      title: `Sky at ${ghz} GHz`, files: [ch.file], channel: fq,
      what: ["The sky as Planck measured it in one of its nine frequency bands, before any cleaning.", FREQ_WHAT[fq]],
      facts: [
        ["Band centre", `${num(ch.centre, 4)} GHz`, `about ${num(ch.bandwidth, 2)} GHz wide`],
        ["Sharpness", `${BEAM[fq]}′`, "width of the blur (FWHM)"],
        mjy ? ["Noise", `${KJY[fq]} kJy/sr·deg`, "over a 1° patch"] : ["Noise, brightness", `${TNOISE[fq]} µK·deg`, "over a 1° patch"],
        pol ? ["Noise, polarisation", `${PNOISE[fq]} µK·deg`, "over a 1° patch"] : null,
        ["Unit", mjy ? "MJy/sr" : "K_CMB", mjy ? "" : "shown here as µK"],
      ].filter(Boolean),
      factsSource: "Sharpness and noise are from Planck 2018 results I, Table 4. The rest is read from the file.",
      tables: [{ hdu: 1, title: "Table 1: the map", rowIs: "one row per sky pixel", columns: cols }],
      extras: ["area", "rows", "header"],
    };
  }

  // ---- power spectra (plain text files)
  const ELL = "Multipole ℓ: how many waves fit around the sky. A feature of angular size θ shows up near ℓ = 180° ÷ θ. ℓ = 2 is the broadest pattern (patches 90° across); ℓ = 220, the first peak, is a little under 1°.";
  const spec = (id, label, title, files, what, columns, extra) => {
    items[id] = { kind: "spectrum", label, sub: files.length > 1 ? `${files.length} text files` : "text file", thumb: `spark:${id}`, title, files, what, columns, extras: ["textrows"], ...extra };
  };
  spec("tt", "TT · temperature", "Temperature power spectrum (TT)",
    ["COM_PowerSpect_CMB-TT-full_R3.01.txt", "COM_PowerSpect_CMB-TT-binned_R3.01.txt"],
    ["How strong the temperature ripples are at each angular size. It squeezes the 50 million pixels of the map into about 2,500 numbers, and it is what the standard model of cosmology is fitted to.",
      "There are two files: one value for every multipole (full), and averages over bins about 30 multipoles wide (binned). Multipoles 2 to 29 were measured with a different method from the rest, which is why their error bars are lopsided."],
    [
      { name: "l", short: "Multipole ℓ", long: [ELL, "In the binned file this is the average ℓ of the bin, so it is not a whole number."] },
      { name: "Dl", short: "Power at that scale, µK²", long: ["Dℓ = ℓ(ℓ+1)Cℓ ÷ 2π, in µK². Cℓ is the average squared strength of all the patterns with that ℓ. The extra factor keeps the curve roughly level where the ripples are equally strong per octave of scale."] },
      { name: "-dDl", short: "Lower error bar", long: ["How far below the measured value the truth could plausibly be (68% confidence). Below ℓ = 30 the lower and upper bars differ; from ℓ = 30 they are equal."] },
      { name: "+dDl", short: "Upper error bar", long: ["How far above."] },
      { name: "BestFit", short: "The model, binned the same way", long: ["Only in the binned file: the best-fit standard model averaged over the same bin."] },
    ],
    { search: "For a collision search: a disk tens of degrees across puts its power at ℓ below about 20, the far left of this chart. There are only 2ℓ + 1 independent patterns at each ℓ, so the measured values there scatter widely around any model. That scatter is called cosmic variance, and no instrument can reduce it." });
  spec("te", "TE · temperature × polarisation", "Temperature–polarisation cross spectrum (TE)",
    ["COM_PowerSpect_CMB-TE-full_R3.01.txt", "COM_PowerSpect_CMB-TE-binned_R3.02.txt"],
    ["How the temperature pattern and the E-mode polarisation pattern rise and fall together at each angular size. Positive where the two tend to line up, negative where they are opposed.",
      "E-modes are the part of the polarisation pattern that the same sound waves which made the temperature peaks would produce. The swing between positive and negative is the signature of those waves."],
    [
      { name: "l", short: "Multipole ℓ", long: [ELL] },
      { name: "Dl", short: "Cross power, µK²", long: ["Dℓ = ℓ(ℓ+1)Cℓ ÷ 2π for temperature times E-mode polarisation, in µK². It can be negative."] },
      { name: "-dDl", short: "Lower error bar", long: ["68% confidence."] },
      { name: "+dDl", short: "Upper error bar", long: ["68% confidence."] },
      { name: "BestFit", short: "The model, binned the same way", long: ["Only in the binned file."] },
    ]);
  spec("ee", "EE · polarisation", "E-mode polarisation power spectrum (EE)",
    ["COM_PowerSpect_CMB-EE-full_R3.01.txt", "COM_PowerSpect_CMB-EE-binned_R3.02.txt"],
    ["How strong the E-mode polarisation pattern is at each angular size. It is about a hundred times weaker than the temperature spectrum, and its peaks sit between the temperature peaks.",
      "Single multipoles are very noisy here, as the grey points show. Only the binned averages follow the model closely."],
    [
      { name: "l", short: "Multipole ℓ", long: [ELL] },
      { name: "Dl", short: "Power, µK²", long: ["Dℓ = ℓ(ℓ+1)Cℓ ÷ 2π for E-mode polarisation, in µK²."] },
      { name: "-dDl", short: "Lower error bar", long: ["68% confidence."] },
      { name: "+dDl", short: "Upper error bar", long: ["68% confidence."] },
      { name: "BestFit", short: "The model, binned the same way", long: ["Only in the binned file."] },
    ]);
  spec("bb", "BB · largest scales only", "B-mode polarisation, largest scales (BB)",
    ["COM_PowerSpect_CMB-low-ell-BB-full_R3.01.txt"],
    ["B-modes are the twisting part of the polarisation pattern. Sound waves cannot make them. Gravitational waves from the very early universe could, which is why people look for them.",
      "This file covers only ℓ = 2 to 29. Every value is consistent with zero. Planck's documentation notes that this spectrum is not part of its baseline likelihood."],
    [
      { name: "l", short: "Multipole ℓ", long: [ELL] },
      { name: "Dl", short: "Power, µK²", long: ["Dℓ for B-mode polarisation, in µK². Negative values are possible: each estimate scatters around the true value, which is close to zero."] },
      { name: "dDl", short: "Error bar", long: ["One error bar, the same above and below (68% confidence)."] },
    ]);
  spec("theory", "Best-fit model curves", "Best-fit model spectra",
    ["COM_PowerSpect_CMB-base-plikHM-TTTEEE-lowl-lowE-lensing-minimum-theory_R3.01.txt"],
    ["The spectra predicted by the standard model of cosmology with the six numbers that fit Planck's data best. One row for each multipole from 2 to 2508. These are the smooth curves drawn through the measurements on the other spectrum pages.",
      "Random skies for testing a collision search would be drawn from these curves."],
    [
      { name: "L", short: "Multipole ℓ", long: [ELL] },
      { name: "TT", short: "Temperature, µK²", long: ["Model Dℓ for temperature."] },
      { name: "TE", short: "Temperature × E-mode, µK²", long: ["Model Dℓ for the cross spectrum."] },
      { name: "EE", short: "E-mode, µK²", long: ["Model Dℓ for E-mode polarisation."] },
      { name: "BB", short: "B-mode, µK²", long: ["Model Dℓ for B-mode polarisation. In this model it comes only from gravitational lensing turning a little E into B, so it is tiny."] },
      { name: "PP", short: "Lensing", long: ["The spectrum of the lensing potential: how much the matter between us and the background bends its light at each scale. It has no unit."] },
    ]);
  items.params = {
    kind: "params", label: "Best-fit parameters", sub: "text file", thumb: "glyph:params",
    title: "Best-fit model parameters", files: ["COM_PowerSpect_CMB-base-plikHM-TTTEEE-lowl-lowE-lensing-minimum_R3.01.txt"],
    what: ["The numbers of the best-fit model. The six free numbers of the standard model come first, then calibration and foreground settings, fixed assumptions, and quantities worked out from the fit such as the Hubble constant and the age of the universe.",
      `The file has ${DATA.spectra.params.length} rows in the form: row number, value, short name, mathematical label.`],
    extras: [],
  };

  const PARAMS = {
    omegabh2: ["Ordinary matter", "Density of ordinary (atomic) matter, as Ω_b h²."],
    omegach2: ["Dark matter", "Density of cold dark matter, as Ω_c h²."],
    theta: ["Sound horizon angle", "100 × the angle the sound horizon covers on the sky. It fixes where the peaks sit."],
    tau: ["Reionisation haze", "How much the first stars' light re-scattered the background (optical depth)."],
    logA: ["Ripple strength", "Strength of the first ripples, as ln(10¹⁰ A_s)."],
    ns: ["Ripple tilt", "How ripple strength changes with size. 1 would mean the same at all sizes."],
    H0: ["Hubble constant", "Expansion rate today, in km/s per megaparsec. Worked out from the six above."],
    omegam: ["Matter fraction", "Share of the universe's energy that is matter, today."],
    omegal: ["Dark energy fraction", "Share that is dark energy, today."],
    sigma8: ["Clumpiness", "How lumpy matter is today on scales of 8 Mpc/h."],
    age: ["Age", "Age of the universe, in billions of years."],
    zrei: ["Reionisation redshift", "When the first stars re-ionised the gas."],
    zstar: ["Redshift of the background", "When the background light was released."],
    rdrag: ["Sound horizon", "Distance sound travelled before atoms formed, in megaparsecs."],
  };

  const groups = [
    { title: "Cleaned CMB sky", items: ["smica", "hm"] },
    { title: "Masks", items: ["mask_int", "mask_pol", "miss"] },
    { title: "Frequency maps", items: FREQS.map((q) => `f${q}`) },
    { title: "Power spectra", items: ["tt", "te", "ee", "bb", "theory", "params"] },
  ];

  // Header keywords worth knowing, shown beside the raw header.
  const keywords = {
    XTENSION: "What kind of block this is. BINTABLE means a table of numbers stored in binary.",
    NAXIS1: "Bytes in one row of the table.",
    NAXIS2: "Number of rows. For a map, the number of sky pixels.",
    TFIELDS: "Number of columns.",
    TTYPE: "TTYPEn is the name of column n.",
    TFORM: "TFORMn is how column n is stored: E is a 4-byte decimal number, J a 4-byte whole number.",
    TUNIT: "TUNITn is the unit of column n.",
    PIXTYPE: "HEALPIX: the rows are pixels of the HEALPix grid.",
    ORDERING: "The order the pixels come in: NESTED or RING. These files are all NESTED.",
    NSIDE: "Grid fineness. The sky has 12 × NSIDE² pixels.",
    COORDSYS: "The coordinate frame of the grid. GALACTIC here.",
    POLCCONV: "Sign convention for U. COSMO here.",
    BAD_DATA: "The value used to mark a pixel with no data.",
    FIRSTPIX: "Pixel number of the first row.",
    LASTPIX: "Pixel number of the last row.",
    INDXSCHM: "IMPLICIT means the row number is the pixel number; no index column is stored.",
    METHOD: "The cleaning method that made the map.",
    "AST-COMP": "The astrophysical component the map holds. CMB here.",
    FREQ: "Nominal frequency of the channel, in GHz.",
    RESTFRQ: "Effective centre frequency of the band, in GHz.",
    RESTFREQ: "Effective centre frequency of the band, in GHz.",
    BNDWID: "Approximate width of the band, in GHz.",
    PROCVER: "Version of the processing pipeline.",
    LMIN: "Multipole of the first row of the blur table.",
    LMAX_I: "Multipole of the last row, temperature.",
    LMAX_P: "Multipole of the last row, polarisation.",
    EXTNAME: "Name of this table.",
    "EXT-NAME": "Name of this table.",
  };

  const glossary = [
    ["FITS file", "Astronomy's standard file format. A file is a chain of blocks. Each block has a plain-text header of 80-character lines (keyword = value / comment) followed by data. In these files the first block is empty and the second holds a table."],
    ["Stokes I, Q, U", "Three numbers per pixel. I is brightness. Q and U together give the strength and direction of linear polarisation: strength is √(Q² + U²)."],
    ["K_CMB", "Kelvin on a scale tuned to the background: a small change in the background's own temperature reads the same at every frequency. Light with any other colour reads differently from band to band."],
    ["MJy/sr", "Megajansky per steradian: brightness per unit area of sky, with no reference to the background. Used for the two highest frequencies."],
    ["Beam, FWHM", "The telescope blurs each point of the sky into a small blob. FWHM (full width at half maximum) is the width of that blob. Detail finer than this is lost."],
    ["Galactic coordinates", "Longitude l runs along the Milky Way, starting at the Galaxy's centre. Latitude b is the angle above or below its plane. On these maps longitude increases to the left, as it does when you look out at the sky."],
    ["Three views, one sphere", "The sky is the inside of a sphere with us at the centre. Whole sky unrolls all of it into an oval, which stretches shapes near the edges. Globe shows half of it at a time, like looking into a bowl. From inside puts you at the centre looking out. Dragging only changes which direction is in the middle of the picture; the data stay the same. That is why the Galaxy is a straight band in one view and a ring in another."],
    ["Mask", "A map of 0s and 1s saying which pixels to leave out, usually because the Galaxy or a bright source could not be cleaned away."],
    ["Multipole ℓ", "A way of sorting patterns by size: ℓ waves around the sky, so angular size is about 180° ÷ ℓ."],
    ["Cosmic variance", "We have one sky. At a given ℓ it offers only 2ℓ + 1 independent patterns, so large-scale measurements scatter around the model however good the instrument."],
    ["Half-mission", "A split of the observations into the first and second halves of the mission, used to tell sky (the same in both) from noise (different)."],
    ["Inpainting", "Filling a masked region with made-up but plausible sky so that a map can be shown or processed whole."],
    ["Smoothing", "Blurring a map to a chosen width so that only features larger than that remain. It also averages noise down."],
  ];

  const sources = {
    data: [
      ["ESA Planck Legacy Archive", "https://pla.esac.esa.int/"],
      ["NASA/IPAC mirror, release 3", "https://irsa.ipac.caltech.edu/data/Planck/release_3/"],
    ],
    docs: [
      ["Planck Legacy Archive explanatory supplement: CMB maps, frequency maps, spectra", "https://wiki.cosmos.esa.int/planck-legacy-archive/index.php/Main_Page"],
      ["Planck 2018 results I (overview), Table 4", "https://arxiv.org/abs/1807.06205"],
      ["Feeney, Johnson, Mortlock and Peiris 2011, Phys. Rev. D 84, 043507", "https://arxiv.org/abs/1012.3667"],
    ],
  };

  return { groups, items, keywords, glossary, sources, PARAMS, FREQS, BEAM };
})();
