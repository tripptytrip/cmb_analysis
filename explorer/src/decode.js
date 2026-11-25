// The page's numbers and the packed maps. Maps are unpacked the first time they are needed.
const DATA = JSON.parse(document.getElementById("planck-data").textContent);

const Store = (() => {
  const cache = new Map();

  function packed(id) {
    const bin = atob(document.getElementById("blob-" + id).textContent.trim());
    const out = new Uint8Array(bin.length);
    for (let i = 0; i < bin.length; i++) out[i] = bin.charCodeAt(i);
    return out;
  }
  async function inflate(bytes) {
    if (typeof DecompressionStream === "undefined") {
      throw new Error("This browser cannot unpack the maps. A current Chrome, Edge, Firefox or Safari can.");
    }
    const stream = new Blob([bytes]).stream().pipeThrough(new DecompressionStream("deflate"));
    return new Uint8Array(await new Response(stream).arrayBuffer());
  }
  async function unpack(id) {
    const layer = DATA.layers[id], raw = await inflate(packed(id));
    if (layer.codec === "u8") {
      const out = new Float32Array(raw.length);
      for (let i = 0; i < raw.length; i++) out[i] = raw[i] / 255;
      return out;
    }
    // 16-bit integers stored as all low bytes then all high bytes, optionally as running differences
    const n = raw.length >> 1, out = new Float32Array(n), step = layer.step, delta = layer.delta;
    let acc = 0;
    for (let i = 0; i < n; i++) {
      let q = ((raw[i] | (raw[n + i] << 8)) << 16) >> 16;
      if (delta) { acc = ((acc + q) << 16) >> 16; q = acc; }
      out[i] = q === -32768 ? NaN : q * step;
    }
    return out;
  }
  // Promise of the values of a layer, in the layer's display unit.
  function get(id) {
    if (!DATA.layers[id]) return Promise.reject(new Error("no such layer: " + id));
    if (!cache.has(id)) cache.set(id, unpack(id));
    return cache.get(id);
  }
  return { get };
})();
