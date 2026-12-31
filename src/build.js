// Assembles the app:
//   dist/little-letters.html  - single self-contained page (used for the shareable artifact)
//   pwa/                      - installable offline PWA (index.html + manifest + service worker + icon)
// Usage: node build.js [path/to/model.json]
const fs = require('fs');
const path = require('path');
const R = p => fs.readFileSync(path.join(__dirname, p), 'utf8');
const modelPath = process.argv[2] || path.join(__dirname, 'ml', 'model.json');
const model = JSON.parse(fs.readFileSync(modelPath, 'utf8'));
model.source = model.source || 'synthetic';
delete model.arch;

let html = R('app.src.html')
  .replace('/*@GLYPHS@*/', () => R('glyphs.js'))
  .replace('/*@RASTER@*/', () => R('ml/raster.js'))
  .replace('/*@MODEL@*/', () => 'window.LL_MODEL = ' + JSON.stringify(model) + ';');

fs.mkdirSync(path.join(__dirname, 'dist'), { recursive: true });
fs.writeFileSync(path.join(__dirname, 'dist', 'little-letters.html'), html);

// PWA build: full document, manifest, service worker.
const pwa = path.join(__dirname, 'pwa');
fs.mkdirSync(pwa, { recursive: true });
const head = `<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, maximum-scale=1, user-scalable=no, viewport-fit=cover">
<meta name="apple-mobile-web-app-capable" content="yes"><meta name="mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-status-bar-style" content="default"><meta name="theme-color" content="#DDF0F2">
<link rel="manifest" href="manifest.webmanifest"><link rel="apple-touch-icon" href="icon-512.png"><link rel="icon" href="icon.svg">
<script>window.LL_PWA = 1;</script>
</head><body>
`;
fs.writeFileSync(path.join(pwa, 'index.html'), head + html.replace(/<meta name="claude:viewport-fit-sides"[^>]*>\n?/, '') + '\n</body></html>\n');
fs.writeFileSync(path.join(pwa, 'manifest.webmanifest'), JSON.stringify({
  name: 'Little Letters', short_name: 'Little Letters', start_url: './', display: 'fullscreen', orientation: 'landscape',
  background_color: '#DDF0F2', theme_color: '#DDF0F2',
  icons: [{ src: 'icon.svg', sizes: 'any', type: 'image/svg+xml' }, { src: 'icon-512.png', sizes: '512x512', type: 'image/png' }],
}, null, 2));
fs.writeFileSync(path.join(pwa, 'sw.js'), `// Offline cache: the whole app is one HTML file plus fonts.
const C = 'little-letters-v1';
self.addEventListener('install', e => e.waitUntil(caches.open(C).then(c => c.addAll(['./', 'index.html', 'manifest.webmanifest', 'icon.svg']))));
self.addEventListener('activate', e => e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k !== C).map(k => caches.delete(k))))));
self.addEventListener('fetch', e => {
  e.respondWith(caches.match(e.request).then(hit => hit || fetch(e.request).then(res => {
    if (res.ok && (e.request.url.startsWith(self.location.origin) || e.request.url.includes('fonts.g'))) { const cp = res.clone(); caches.open(C).then(c => c.put(e.request, cp)); }
    return res;
  }).catch(() => hit)));
});
`);
// icon-512.png is rendered once from icon.svg (see test/e2e.py tooling)
fs.writeFileSync(path.join(pwa, 'icon.svg'), `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512"><rect width="512" height="512" rx="110" fill="#DDF0F2"/><path d="M110 380 Q105 330 160 325 L370 312 Q410 305 420 260 Q430 220 400 205 L390 202 Q370 255 350 280 L170 292 Q90 298 110 380Z" fill="#9BE36B" stroke="#4F9E2E" stroke-width="10" stroke-linejoin="round"/><circle cx="250" cy="215" r="95" fill="#FFC23D" stroke="#E08A00" stroke-width="10"/><path d="M250 215 a12 12 0 0 1 24 0 a24 24 0 0 1 -48 6 a36 36 0 0 1 66 -12 a52 52 0 0 1 -78 42 a66 66 0 0 1 60 -102" fill="none" stroke="#FF6347" stroke-width="13" stroke-linecap="round"/><path d="M390 205 Q385 150 372 125" stroke="#4F9E2E" stroke-width="9" fill="none" stroke-linecap="round"/><path d="M415 205 Q425 150 440 128" stroke="#4F9E2E" stroke-width="9" fill="none" stroke-linecap="round"/><circle cx="370" cy="120" r="20" fill="#fff" stroke="#1D2B4F" stroke-width="6"/><circle cx="442" cy="124" r="20" fill="#fff" stroke="#1D2B4F" stroke-width="6"/><circle cx="375" cy="123" r="9" fill="#1D2B4F"/><circle cx="447" cy="127" r="9" fill="#1D2B4F"/><text x="256" y="470" text-anchor="middle" font-family="Arial Rounded MT Bold, Arial, sans-serif" font-weight="700" font-size="72" fill="#1D2B4F">Aa</text></svg>`);
console.log('built dist/little-letters.html (' + (html.length / 1024).toFixed(0) + ' KB) and pwa/');
