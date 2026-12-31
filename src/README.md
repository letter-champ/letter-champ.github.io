# Little Letters

A stylus-first handwriting app for ages 3–5. Children trace and then write 0–9, A–Z and a–z (plus five warm-up shapes) with Pip the paint-snail, get a celebration for every good attempt, and move up a six-step ladder from fat guided tracing to writing from memory.

It is one HTML file with no build-time dependencies: plain Canvas, Pointer Events and Web Audio, plus a small on-device neural network. The same code runs on an iPad with Apple Pencil and on Android tablets with an S Pen or USI stylus.

## Run it

**Quickest (iPad):** open the published artifact link in Safari. Progress is saved in that browser.

**As an installable app (full screen, offline):**

```bash
node build.js            # writes dist/ and pwa/
npx serve pwa            # or upload the pwa/ folder to any HTTPS static host
```

Open the URL on the iPad in Safari → Share → Add to Home Screen. The service worker (offline mode) needs HTTPS or localhost; over plain LAN http the app still works, just not offline.

**App Store / Play Store builds (Capacitor):**

```bash
npm init -y && npm i @capacitor/core @capacitor/cli @capacitor/ios @capacitor/android
npx cap init "Little Letters" com.yourname.littleletters --web-dir pwa
npx cap add ios && npx cap add android
npx cap open ios         # build and run from Xcode; `npx cap open android` for Android Studio
```

## Live site

The app is published with GitHub Pages from the root of this repo (`index.html`, `manifest.webmanifest`, `sw.js`, icons). To update it after changing the source:

```bash
cd src
node build.js ml/model.json
cp pwa/index.html pwa/manifest.webmanifest pwa/sw.js ..
git add -A && git commit -m "Update app" && git push
```

Bump the cache name in `sw.js` (`little-letters-v1` → `v2`) when you publish a change, so installed copies pick it up.

## Project layout

| Path | What it is |
| --- | --- |
| `app.src.html` | The app: screens, ink engine, stroke scorer, ladder, celebrations, parent area |
| `glyphs.js` | Stroke definitions for all 62 characters and 13 shapes, stickers, spoken lines, look-alike groups |
| `ml/raster.js` | 28×28 rasteriser shared by training and the app, so inputs match exactly |
| `ml/gen_data.js` | Synthetic child-style handwriting generator (wobble, slant, over/undershoot, gaps, missing dots) |
| `ml/train_np.py` | NumPy CNN trainer → `ml/model.json` (int8 weights, ~145 KB) |
| `ml/train_emnist_torch.py` | Retrain the same network on real EMNIST handwriting (optionally mixed with synthetic) |
| `build.js` | Inlines everything into `dist/little-letters.html` and builds `pwa/` |
| `test/e2e.py` | Headless Chromium checks: scorer on every glyph, recogniser, full play loop, parent gate, phone width |

## How the checking works

- **Stages 1–4 (tracing, dots):** each stroke is scored when the pencil lifts: coverage of the reference path, precision (staying near it), and a shape match that ignores direction. Any direction, any starting point (loops like O can start anywhere) and any stroke order are fine. Connected strokes can be drawn in one go (an L as one stroke), and one stroke can be drawn in several pieces (an O in two halves, a triangle as three lines). The arrows and numbered dots are hints only.
- **Shapes:** 13 shapes across Warm-up Wiggles (line, flat line, circle, cross, square) and Shape Park (triangle, rectangle, diamond, oval, heart, star, zigzag, wave).
- **Tolerance band** = 15% of letter height at stage 1, shrinking to 7% at stage 6; ×1.25 at age 3, ×1.1 at age 4, and diagonals get ×1.3 until age 5.
- **Stages 5–6 (copy, memory):** the drawing is aligned to the reference (position and size don't matter), then half geometric match, half CNN recognition, with look-alike groups (o/O/0, l/I/1, c/C, s/S…) counted as correct.
- **Stars:** ≥ 0.80 → 3, ≥ 0.62 → 2, else 1. Three missed strokes in one try end it gently with "let's do it together" and a demo.

## Tuning after playtests

Watch where your child gets stuck or bored, then adjust in `app.src.html`:

- `strokeTol()` — stage tolerances and age multipliers.
- `scoreStroke()` — metric weights (0.35 / 0.30 / 0.25 / 0.10) and the backwards-stroke cap.
- `starsFor()` — star thresholds.
- `finishAttempt()` — promotion and step-down rules, review intervals (1, 3, 7, 14, 30 days).

## Improving the recogniser

The bundled model is trained on synthetic handwriting generated from the app's own letter shapes (94% exact on held-out synthetic samples; every clean character correct when look-alikes count). For real-world robustness, run `ml/train_emnist_torch.py` on a machine with internet access and load the resulting `model.json` in Grown-ups → Cheer sounds → Handwriting model, or rebuild with `node build.js ml/model.json`.

## Privacy

Everything stays on the device (localStorage for progress, IndexedDB for cheer recordings). No account, analytics, ads or network calls besides loading the two Google Fonts.
