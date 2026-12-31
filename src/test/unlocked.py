"""Checks that nothing is locked on a brand-new profile."""
import os
from playwright.sync_api import sync_playwright
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
html = open(os.path.join(ROOT, 'dist', 'little-letters.html')).read()
w = os.path.join(ROOT, 'test', '_page.html')
open(w, 'w').write('<!doctype html><html><head><meta charset="utf-8"></head><body>' + html + '</body></html>')
ok = []
def check(c, m): print(('PASS ' if c else 'FAIL ') + m); ok.append(c)
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(viewport={'width': 1180, 'height': 820})
    errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto('file://' + w); pg.evaluate('localStorage.clear()'); pg.reload(); pg.wait_for_timeout(300)
    check(pg.evaluate("document.querySelectorAll('.island.locked, .bub.locked').length") == 0, 'no locked islands or characters on a new profile')
    pg.screenshot(path=os.path.join(ROOT, 'test', 'shots', '12-map-unlocked.png'))
    pg.click('.bub[aria-label="z"]'); pg.wait_for_timeout(500)
    check(pg.evaluate("window.__LL.cur.g && window.__LL.cur.g.id") == 'z', 'tapping small z (last world) opens it straight away')
    pg.click('#homeBtn'); pg.wait_for_timeout(200)
    pg.click('.isl-play[aria-label="Play Number Island"]'); pg.wait_for_timeout(300)
    q = pg.evaluate("window.__LL.session.queue.map(s => s.id)")
    check(set(q) == set('0123456789'), f'Number Island play button runs all ten numbers: {q}')
    pg.click('#gripGo'); pg.wait_for_timeout(200); pg.click('#homeBtn'); pg.wait_for_timeout(200)
    qs = set()
    for _ in range(6): qs |= set(pg.evaluate("window.__LL.buildQueue('mystery').map(s => s.id)"))
    check(len(qs) > 20 and any(c.islower() for c in qs) and any(c.isdigit() for c in qs), f'Mystery letters draws from every character on a new profile ({len(qs)} different seen)')
    b.close()
print('ALL OK' if all(ok) and not errs else 'FAILURES', errs)
