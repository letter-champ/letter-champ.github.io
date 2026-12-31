// Shared 28x28 rasteriser (EMNIST-style: crop to ink, longest side -> 20 px, centred).
// The same function body is used inside the app so training and inference match.
function rasterize(strokes, width) {
  let x0 = 1e9, x1 = -1e9, y0 = 1e9, y1 = -1e9;
  strokes.forEach(s => s.forEach(([x, y]) => { x0 = Math.min(x0, x); x1 = Math.max(x1, x); y0 = Math.min(y0, y); y1 = Math.max(y1, y); }));
  const img = new Float32Array(784);
  if (!isFinite(x0)) return img;
  const span = Math.max(x1 - x0, y1 - y0, 1e-6);
  const sc = 20 / span, cx = (x0 + x1) / 2, cy = (y0 + y1) / 2;
  const T = ([x, y]) => [14 + (x - cx) * sc, 14 + (y - cy) * sc];
  const r = width / 2;
  const seg = (a, b) => {
    const minx = Math.max(0, Math.floor(Math.min(a[0], b[0]) - r - 1)), maxx = Math.min(27, Math.ceil(Math.max(a[0], b[0]) + r + 1));
    const miny = Math.max(0, Math.floor(Math.min(a[1], b[1]) - r - 1)), maxy = Math.min(27, Math.ceil(Math.max(a[1], b[1]) + r + 1));
    const dx = b[0] - a[0], dy = b[1] - a[1], L2 = dx * dx + dy * dy || 1e-9;
    for (let py = miny; py <= maxy; py++) for (let px = minx; px <= maxx; px++) {
      const qx = px + 0.5, qy = py + 0.5;
      let t = ((qx - a[0]) * dx + (qy - a[1]) * dy) / L2; t = t < 0 ? 0 : t > 1 ? 1 : t;
      const d = Math.hypot(qx - a[0] - t * dx, qy - a[1] - t * dy);
      const v = Math.min(1, Math.max(0, r + 0.5 - d));
      const i = py * 28 + px; if (v > img[i]) img[i] = v;
    }
  };
  strokes.forEach(s => {
    const p = s.map(T);
    if (p.length === 1) p.push(p[0]);
    for (let i = 1; i < p.length; i++) seg(p[i - 1], p[i]);
  });
  return img;
}
if (typeof module !== 'undefined') module.exports = { rasterize };
