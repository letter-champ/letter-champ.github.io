"""Headless end-to-end checks for Little Letters (Playwright + Chromium).
Run: PLAYWRIGHT_BROWSERS_PATH=/opt/pw-browsers python3 test/e2e.py
"""
import json, math, os, random, sys
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHOTS = os.path.join(ROOT, 'test', 'shots'); os.makedirs(SHOTS, exist_ok=True)
html = open(os.path.join(ROOT, 'dist', 'little-letters.html')).read()
wrapper = os.path.join(ROOT, 'test', '_page.html')
open(wrapper, 'w').write('<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover"></head><body>' + html + '</body></html>')
errors = []
fails = []
def check(cond, msg):
    print(('PASS ' if cond else 'FAIL ') + msg)
    if not cond: fails.append(msg)

with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={'width': 1180, 'height': 820}, device_scale_factor=1)
    pg.on('pageerror', lambda e: errors.append(str(e)))
    pg.on('console', lambda m: m.type == 'error' and 'fonts.g' not in m.text and errors.append(m.text))
    pg.goto('file://' + wrapper)
    pg.wait_for_timeout(500)
    pg.screenshot(path=f'{SHOTS}/1-map.png')

    # ---------- Scorer quality on every glyph (in-page, real geometry) ----------
    res = pg.evaluate("""async () => {
      const L = window.__LL; L.start('A'); await new Promise(r => setTimeout(r, 300));
      document.querySelector('#msgO').hidden = true;
      const out = {};
      const rnd = (() => { let s = 7; return () => (s = (s * 16807) % 2147483647) / 2147483647; })();
      for (const g of L.GLYPHS) {
        L.cur.g = g; L.cur.stage = 1;
        // place glyph like the app does
        const U = L.U;
        const res = { perfect: [], wobbly: [], reversed: [], wrong: [] };
        g.strokes.forEach((s, i) => {
          const ref = L.refPx(s); const r = L.strokeTol(ref, 2);
          const perfect = ref.map(q => [q[0], q[1]]);
          const ph = rnd() * 6;
          const wob = ref.map((q, k) => [q[0] + Math.sin(k * .3 + ph) * r * .45 + (rnd() - .5) * r * .2, q[1] + Math.cos(k * .27 + ph) * r * .45]);
          const rev = perfect.slice().reverse();
          const other = L.GLYPHS[(L.GLYPHS.indexOf(g) + 17) % L.GLYPHS.length];
          const wrong = L.refPx(other.strokes[0]).map(q => [q[0] + U * .35, q[1]]);
          res.perfect.push(L.scoreStroke(perfect, ref, r).score);
          res.wobbly.push(L.scoreStroke(wob, ref, r).score);
          res.reversed.push(L.scoreStroke(rev, ref, r));
          res.wrong.push(L.scoreStroke(wrong, ref, r).score);
        });
        out[g.id] = { perfect: Math.min(...res.perfect), wobbly: Math.min(...res.wobbly), revScore: Math.max(...res.reversed.map(m => m.score)),
          revMin: Math.min(...res.reversed.map(m => m.score)), wrong: Math.max(...res.wrong) };
      }
      return out;
    }""")
    bad_perfect = [k for k, v in res.items() if v['perfect'] < .9]
    bad_wobbly = [k for k, v in res.items() if v['wobbly'] < .5]
    bad_wrong = [k for k, v in res.items() if v['wrong'] >= .5]
    check(not bad_perfect, f'perfect tracing scores >= 0.9 on all {len(res)} glyphs {bad_perfect}')
    check(len(bad_wobbly) <= 3, f'wobbly-but-close tracing accepted (>=0.5): failures {bad_wobbly}')
    # A shifted stroke from another glyph sometimes truly overlaps a stroke here (e.g. a vertical stem), so allow a few.
    check(len(bad_wrong) <= 6, f'stroke from a different glyph rejected (<0.5); coincidental overlaps: {bad_wrong}')
    bad_rev = [k for k, v in res.items() if v['revMin'] < .85]
    check(not bad_rev, f'tracing in the opposite direction is accepted on all {len(res)} glyphs {bad_rev}')
    sample = {k: res[k] for k in ['A', 'B', 'S', 'g', 'circle', '8', 'triangle', 'heart', 'star']}
    print('  sample:', json.dumps({k: {kk: (round(vv, 2) if isinstance(vv, float) else vv) for kk, vv in v.items()} for k, v in sample.items()}))

    # ---------- Recogniser on clean glyphs ----------
    rec = pg.evaluate("""() => {
      const L = window.__LL; const out = { ok: 0, okGroup: 0, n: 0, miss: [] };
      for (const g of L.GLYPHS) { if (g.isShape) continue;
        const r = L.recognise(g.strokes); out.n++;
        if (r[0][0] === g.ch) out.ok++;
        if (L.groupOf(g.ch).has(r[0][0])) out.okGroup++; else out.miss.push(g.ch + '->' + r[0][0]);
      }
      return out;
    }""")
    check(rec['okGroup'] >= rec['n'] - 4, f"recogniser on clean glyphs: exact {rec['ok']}/{rec['n']}, with look-alike groups {rec['okGroup']}/{rec['n']} misses {rec['miss']}")

    # ---------- Full play loop with the mouse acting as a pencil ----------
    pg.reload(); pg.wait_for_timeout(400)
    pg.click('#playBtn'); pg.wait_for_timeout(400)
    pg.screenshot(path=f'{SHOTS}/2-grip.png')
    pg.click('#gripGo')
    pg.wait_for_timeout(5500)  # Pip demo at stage 1
    pg.screenshot(path=f'{SHOTS}/3-stage1.png')
    def trace(jitter=0.0, reverse=False):
        info = pg.evaluate("""() => { const L = window.__LL, r = document.querySelector('#inkC').getBoundingClientRect();
          return { id: L.cur.g.id, left: r.left, top: r.top, strokes: L.cur.g.strokes.map(s => L.refPx(s)), on: L.cur.inputOn, stage: L.cur.stage, U: L.U }; }""")
        for s in info['strokes']:
            pts = s[::-1] if reverse else s
            if len(pts) <= 2 and abs(pts[0][1] - pts[-1][1]) < 1:
                pts = [pts[0], [pts[0][0] + 1, pts[0][1] + 2]]
            j = lambda: (random.random() - .5) * jitter * info['U']
            pg.mouse.move(info['left'] + pts[0][0] + j(), info['top'] + pts[0][1] + j())
            pg.mouse.down()
            for q in pts[1:]:
                pg.mouse.move(info['left'] + q[0] + j(), info['top'] + q[1] + j(), steps=2)
            pg.mouse.up(); pg.wait_for_timeout(120)
        return info
    info = trace(0.02)
    pg.wait_for_timeout(700)
    pg.screenshot(path=f'{SHOTS}/4-celebrate.png')
    st = pg.evaluate("() => { const p = window.__LL.S.progress; return Object.fromEntries(Object.entries(p).map(([k, v]) => [k, { stage: v.stage, recent: v.recent, att: v.attempts }])); }")
    check(st.get(info['id'], {}).get('att') == 1 and st[info['id']]['recent'][-1] >= 2, f"careful trace of {info['id']} earns 2+ stars: {st.get(info['id'])}")
    pg.wait_for_function(f"() => window.__LL.cur.g.id !== '{info['id']}' && window.__LL.cur.inputOn", timeout=20000)
    # second glyph: a deliberately bad scribble, three times -> "together" path
    info2 = pg.evaluate("() => ({ id: window.__LL.cur.g.id, stage: window.__LL.cur.stage })")
    box = pg.eval_on_selector('#inkC', 'e => { const r = e.getBoundingClientRect(); return [r.left, r.top, r.width, r.height]; }')
    for k in range(3):
        pg.wait_for_function('() => window.__LL.cur.inputOn', timeout=20000)
        pg.mouse.move(box[0] + box[2] * .82, box[1] + box[3] * .8); pg.mouse.down()
        for t in range(12): pg.mouse.move(box[0] + box[2] * (.82 + .05 * math.sin(t)), box[1] + box[3] * (.8 - .02 * t), steps=2)
        pg.mouse.up(); pg.wait_for_timeout(300)
        if k == 0: pg.screenshot(path=f'{SHOTS}/5-hint.png')
    pg.wait_for_timeout(900)
    st2 = pg.evaluate(f"() => window.__LL.S.progress['{info2['id']}']")
    check(st2 and st2['recent'] and st2['recent'][-1] == 1, f"scribbles on {info2['id']} lead to a gentle 1-star 'together' attempt: recent={st2 and st2['recent']}")

    # ---------- Ladder: promote through stages, then a stage-5 copy with the recogniser ----------
    lad = pg.evaluate("""() => { const L = window.__LL; const p = L.prog('C'); p.stage = 5; p.recent = []; return true; }""")
    pg.click('#homeBtn'); pg.wait_for_timeout(300)
    pg.evaluate("() => window.__LL.start('C')")
    pg.wait_for_function("() => window.__LL.cur.g.id === 'C' && window.__LL.cur.inputOn && window.__LL.cur.stage === 5", timeout=15000)
    pg.wait_for_timeout(300)
    pg.screenshot(path=f'{SHOTS}/6-stage5-copy.png')
    # write a C freehand somewhere else on the board, half size
    box = pg.eval_on_selector('#inkC', 'e => { const r = e.getBoundingClientRect(); return [r.left, r.top, r.width, r.height]; }')
    cx, cy, rr = box[0] + box[2] * .5, box[1] + box[3] * .5, box[3] * .2
    pts = [(cx + rr * .9 * math.cos(math.radians(a)), cy + rr * math.sin(math.radians(a))) for a in range(-40, -321, -10)]
    pg.mouse.move(*pts[0]); pg.mouse.down()
    for q in pts[1:]: pg.mouse.move(*q, steps=2)
    pg.mouse.up(); pg.wait_for_timeout(300)
    pg.click('#doneBtn'); pg.wait_for_timeout(600)
    stC = pg.evaluate("() => window.__LL.S.progress['C']")
    check(stC['recent'] and stC['recent'][-1] >= 2, f"freehand C at copy stage recognised: recent={stC['recent']}")
    pg.screenshot(path=f'{SHOTS}/7-copy-result.png')
    pg.wait_for_timeout(3500)


    # ---------- Any direction, any start, in pieces (real pointer input) ----------
    def live(gid, pieces):
        pg.click('#homeBtn'); pg.wait_for_timeout(200)
        pg.evaluate(f"() => {{ const p = window.__LL.prog('{gid}'); p.stage = 2; p.recent = []; p.attempts = 1; }}")
        pg.evaluate(f"() => window.__LL.start('{gid}')")
        pg.wait_for_function(f"() => window.__LL.cur.g.id === '{gid}' && window.__LL.cur.inputOn", timeout=20000)
        pg.wait_for_timeout(200)
        info = pg.evaluate("""() => { const L = window.__LL, r = document.querySelector('#inkC').getBoundingClientRect();
          return { left: r.left, top: r.top, U: L.U, ref: L.refPx(L.cur.g.strokes[0]) }; }""")
        for pts in pieces(info):
            pg.mouse.move(info['left'] + pts[0][0], info['top'] + pts[0][1]); pg.mouse.down()
            for q in pts[1:]: pg.mouse.move(info['left'] + q[0], info['top'] + q[1], steps=2)
            pg.mouse.up(); pg.wait_for_timeout(250)
        pg.wait_for_timeout(600)
        return pg.evaluate(f"() => window.__LL.S.progress['{gid}'].recent")
    def tri_sides(info):
        r = info['ref']; n = len(r); a, b, c = r[0], r[n // 3], r[2 * n // 3]
        seg = lambda p, q: [[p[0] + (q[0] - p[0]) * t / 12, p[1] + (q[1] - p[1]) * t / 12] for t in range(13)]
        return [seg(b, c), seg(a, b)[::-1], seg(c, r[-1])]   # three separate sides, mixed order and direction
    rec = live('triangle', tri_sides)
    check(rec and rec[-1] >= 2, f'triangle drawn as three separate lines, mixed order and direction: stars {rec}')
    def o_from_bottom(info):
        r = info['ref']; k = len(r) // 2
        loop = r[k:] + r[1:k + 1]
        return [loop[::-1]]                                   # starts at the bottom, goes the other way round
    rec = live('O', o_from_bottom)
    check(rec and rec[-1] >= 2, f'O started at the bottom and drawn the opposite way: stars {rec}')
    def o_halves(info):
        r = info['ref']; k = len(r) // 2
        return [r[:k + 2], r[k - 1:][::-1]]
    rec = live('o', o_halves)
    check(rec and rec[-1] >= 2, f'small o drawn as two halves: stars {rec}')
    pg.wait_for_timeout(3500)
    # ---------- Parent area ----------
    pg.click('#homeBtn'); pg.wait_for_timeout(300)
    pg.evaluate("() => { document.querySelector('#gate').hidden = true; }")
    lock = pg.query_selector('#lock').bounding_box()
    pg.mouse.move(lock['x'] + 20, lock['y'] + 20); pg.mouse.down(); pg.wait_for_timeout(2300); pg.mouse.up()
    q = pg.text_content('#gateQ'); a, bb = [int(x) for x in q.replace('= ?', '').split('+')]
    pg.click(f'#gateOpts button[data-v="{a + bb}"]'); pg.wait_for_timeout(300)
    check(pg.is_visible('#parent'), 'parent gate opens with the right answer')
    pg.click('.pcell >> nth=5'); pg.wait_for_timeout(200)
    pg.screenshot(path=f'{SHOTS}/8-parent.png', full_page=True)
    pg.click('[data-tab="settings"]'); pg.wait_for_timeout(150)
    pg.screenshot(path=f'{SHOTS}/9-settings.png')

    # ---------- Phone width ----------
    m = b.new_page(viewport={'width': 400, 'height': 800})
    m.goto('file://' + wrapper); m.wait_for_timeout(400)
    sw = m.evaluate('document.documentElement.scrollWidth')
    check(sw <= 400, f'no horizontal scroll at 400px (scrollWidth {sw})')
    m.screenshot(path=f'{SHOTS}/10-phone.png')
    b.close()

errors = [e for e in errors if 'ERR_TUNNEL' not in e and 'ERR_NAME' not in e and 'ERR_INTERNET' not in e]  # offline fonts in CI
check(not errors, f'no page errors {errors[:5]}')
print('\nFAILED:' if fails else '\nALL PASSED', fails)
