// Colour scales for the sky maps. Stops are interpolated in OKLab so lightness runs evenly.
const Colors = (() => {
  const N = 256;
  const lin = (c) => { c /= 255; return c <= 0.04045 ? c / 12.92 : Math.pow((c + 0.055) / 1.055, 2.4); };
  const gam = (c) => 255 * (c <= 0.0031308 ? 12.92 * c : 1.055 * Math.pow(c, 1 / 2.4) - 0.055);
  function hex2lab(h) {
    const r = lin(parseInt(h.slice(1, 3), 16)), g = lin(parseInt(h.slice(3, 5), 16)), b = lin(parseInt(h.slice(5, 7), 16));
    const l = Math.cbrt(0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b);
    const m = Math.cbrt(0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b);
    const s = Math.cbrt(0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b);
    return [0.2104542553 * l + 0.793617785 * m - 0.0040720468 * s, 1.9779984951 * l - 2.428592205 * m + 0.4505937099 * s, 0.0259040371 * l + 0.7827717662 * m - 0.808675766 * s];
  }
  function lab2rgb(L, a, b) {
    const l = (L + 0.3963377774 * a + 0.2158037573 * b) ** 3, m = (L - 0.1055613458 * a - 0.0638541728 * b) ** 3, s = (L - 0.0894841775 * a - 1.291485548 * b) ** 3;
    const c = [4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s, -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s, -0.0041960863 * l - 0.7034186147 * m + 1.707614701 * s];
    return c.map((v) => Math.round(Math.min(255, Math.max(0, gam(Math.min(1, Math.max(0, v)))))));
  }
  function ramp(stops) {
    const labs = stops.map(hex2lab), out = [];
    for (let i = 0; i < N; i++) {
      const x = (i / (N - 1)) * (labs.length - 1), k = Math.min(labs.length - 2, Math.floor(x)), f = x - k;
      out.push(lab2rgb(labs[k][0] + f * (labs[k + 1][0] - labs[k][0]), labs[k][1] + f * (labs[k + 1][1] - labs[k][1]), labs[k][2] + f * (labs[k + 1][2] - labs[k][2])));
    }
    return out;
  }
  const hexRgb = (h) => [parseInt(h.slice(1, 3), 16), parseInt(h.slice(3, 5), 16), parseInt(h.slice(5, 7), 16)];

  // div: cold (blue) through a neutral middle to hot (red). seq: little to much, one hue.
  // In the dark theme the neutral end is dark and the extremes are light, so "far from zero" is always "far from the background".
  const STOPS = {
    light: {
      div: ["#0d366b", "#184f95", "#256abf", "#3987e5", "#6da7ec", "#9ec5f4", "#cde2fb", "#f0efec", "#fed4d0", "#f7aba4", "#ed7f78", "#e14c4a", "#ba3334", "#902123", "#671215"],
      seq: ["#f4f6f9", "#cde2fb", "#9ec5f4", "#6da7ec", "#3987e5", "#256abf", "#184f95", "#0d366b"],
      mask: ["#7d8693", "#d5e9ec"], nan: "#c8cdd4", veil: "#ffffff",
    },
    dark: {
      div: ["#cde2fb", "#9ec5f4", "#6da7ec", "#3987e5", "#256abf", "#184f95", "#2b2d31", "#902123", "#ba3334", "#e14c4a", "#ed7f78", "#f7aba4", "#fed4d0"],
      seq: ["#22262d", "#0d366b", "#184f95", "#256abf", "#3987e5", "#6da7ec", "#9ec5f4", "#cde2fb"],
      mask: ["#2c3038", "#3d8f99"], nan: "#3a404a", veil: "#151920",
    },
  };
  const cache = {};
  const pack = (c) => ((255 << 24) | (c[2] << 16) | (c[1] << 8) | c[0]) >>> 0;

  function theme() {
    const forced = document.documentElement.getAttribute("data-theme");
    if (forced === "dark" || forced === "light") return forced;
    return window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
  }

  // Lookup table for one kind of map in one theme: 256 colours, plus one for missing data at index 256.
  function table(kind, th = theme()) {
    const key = kind + th;
    if (cache[key]) return cache[key];
    const set = STOPS[th], rgb = ramp(set[kind]), veil = hexRgb(set.veil), nan = hexRgb(set.nan);
    const full = new Uint32Array(N + 1), dim = new Uint32Array(N + 1);
    const fade = (c) => c.map((v, i) => Math.round(v + (veil[i] - v) * 0.74));
    rgb.forEach((c, i) => { full[i] = pack(c); dim[i] = pack(fade(c)); });
    full[N] = pack(nan); dim[N] = pack(fade(nan));
    const css = (i) => `rgb(${rgb[Math.max(0, Math.min(N - 1, Math.round(i)))].join(",")})`;
    // CSS gradient for the part of the scale between positions t0 and t1 (0..1)
    const gradient = (t0, t1) => {
      const parts = [];
      for (let k = 0; k <= 24; k++) parts.push(css((t0 + ((t1 - t0) * k) / 24) * (N - 1)));
      return `linear-gradient(to right, ${parts.join(",")})`;
    };
    return (cache[key] = { full, dim, css, gradient, rgb });
  }

  return { table, theme, N };
})();
