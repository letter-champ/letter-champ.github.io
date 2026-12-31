// Generates synthetic "child handwriting" samples from the glyph library.
// Each sample: random affine distortion, low-frequency wobble, jitter, over/undershoot,
// variable pen width; rasterised into 28x28 exactly like the app's preprocessing.
// Usage: node gen_data.js <perClass> <out.bin> <seed>
const fs = require('fs');
const path = require('path');
const { GLYPHS, CLASSES } = require(path.join(__dirname, '..', 'glyphs.js'));
const raster = require(path.join(__dirname, 'raster.js'));

const per = +(process.argv[2] || 800);
const out = process.argv[3] || 'train.bin';
let seed = +(process.argv[4] || 1);
const rnd = () => { seed = (seed * 1664525 + 1013904223) >>> 0; return seed / 4294967296; };
const U = (a, b) => a + (b - a) * rnd();
const gauss = () => { let u = 0, v = 0; while (!u) u = rnd(); while (!v) v = rnd(); return Math.sqrt(-2 * Math.log(u)) * Math.cos(2 * Math.PI * v); };

function distort(strokes) {
  const rot = U(-0.22, 0.22), shear = U(-0.25, 0.25), sx = U(0.75, 1.25), sy = U(0.8, 1.2);
  const c = Math.cos(rot), s = Math.sin(rot);
  const wobAmp = U(0.0, 0.06), wobFreq = U(2, 7);
  const res = [];
  strokes.forEach(st => {
    const isDot = st.length === 2 && Math.hypot(st[1][0] - st[0][0], st[1][1] - st[0][1]) < 0.01;
    if (isDot && rnd() < 0.2) return; // children often forget the dot
    let pts = st.map(p => p.slice());
    if (!isDot) {
      // overshoot / undershoot at ends
      const trimA = Math.floor(pts.length * U(-0.06, 0.08)), trimB = Math.floor(pts.length * U(-0.06, 0.08));
      if (trimA > 0) pts = pts.slice(trimA);
      if (trimB > 0) pts = pts.slice(0, pts.length - trimB);
      if (pts.length < 2) pts = st.map(p => p.slice());
      const ph1 = U(0, 6.28), ph2 = U(0, 6.28);
      pts = pts.map((p, i) => {
        const t = i / pts.length;
        return [p[0] + wobAmp * Math.sin(wobFreq * t * 6.28 + ph1) + 0.006 * gauss(),
                p[1] + wobAmp * Math.sin(wobFreq * t * 6.28 + ph2) + 0.006 * gauss()];
      });
    }
    // per-stroke offset (strokes don't quite meet)
    const ox = U(-0.04, 0.04), oy = U(-0.04, 0.04);
    res.push(pts.map(([x, y]) => {
      x = x * sx + y * shear + ox; y = y * sy + oy;
      return [x * c - y * s, x * s + y * c];
    }));
  });
  return res;
}

const glyphs = CLASSES.map(ch => GLYPHS.find(g => g.ch === ch));
const N = per * glyphs.length;
const X = Buffer.alloc(N * 784);
const Y = Buffer.alloc(N);
let k = 0;
for (let r = 0; r < per; r++) {
  glyphs.forEach((g, ci) => {
    const img = raster.rasterize(distort(g.strokes), U(1.3, 2.8));
    for (let i = 0; i < 784; i++) X[k * 784 + i] = Math.round(img[i] * 255);
    Y[k] = ci; k++;
  });
}
fs.writeFileSync(out, Buffer.concat([X, Y]));
console.log('wrote', N, 'samples to', out);
