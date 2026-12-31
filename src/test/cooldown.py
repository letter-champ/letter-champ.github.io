"""Checks: no nap by default (old saved 30-min default migrated), Keep playing restarts, 30-min option naps.
Run: PLAYWRIGHT_BROWSERS_PATH=/opt/pw-browsers python3 test/cooldown.py
"""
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
    pg.goto('file://' + w)
    # an old save with the previous 30-minute default and a session that just ended
    pg.evaluate("() => localStorage.setItem('littleLetters.v1', JSON.stringify({settings:{cooldownMin:30, age:4}, progress:{}, lastSessionEnd: Date.now()}))")
    pg.reload(); pg.wait_for_timeout(300)
    check(pg.evaluate("() => window.__LL.S.settings.cooldownMin") == 0, 'old 30-min default migrated to no break')
    check(not pg.is_disabled('#playBtn') and pg.is_hidden('#napNote'), 'Let\'s write! is available, no nap message')

    # end a round with no break -> Keep playing
    pg.evaluate("() => window.__LL.start('L')"); pg.wait_for_timeout(300)
    pg.evaluate("() => { const L = window.__LL; L.cur.inputOn = false; L.session.idx = L.session.queue.length; L.finale(); }")
    pg.wait_for_timeout(400)
    check(pg.is_visible('#finMore'), 'end of round offers Keep playing')
    pg.screenshot(path=os.path.join(ROOT, 'test', 'shots', '11-keep-playing.png'))
    pg.click('#finMore'); pg.wait_for_timeout(600)
    check(pg.is_visible('#play') and pg.evaluate("() => !!window.__LL.session && window.__LL.session.idx === 0"), 'Keep playing starts a new round right away')

    # parent turns on the 30-minute break -> Pip naps after a round
    pg.click('#homeBtn'); pg.wait_for_timeout(200)
    pg.evaluate("() => { window.__LL.S.settings.cooldownMin = 30; }")
    pg.evaluate("() => window.__LL.start('L')"); pg.wait_for_timeout(300)
    pg.evaluate("() => { const L = window.__LL; L.cur.inputOn = false; L.session.idx = L.session.queue.length; L.finale(); }")
    pg.wait_for_timeout(400)
    check(pg.is_hidden('#finMore') if pg.query_selector('#finMore') else True, 'with 30-min break there is no Keep playing button')
    pg.click('#finGo'); pg.wait_for_timeout(300)
    check(pg.is_disabled('#playBtn') and pg.is_visible('#napNote'), 'with 30-min break, play waits and shows the nap time: ' + (pg.text_content('#napNote') or ''))
    b.close()
print('ALL OK' if all(ok) and not errs else 'FAILURES', errs)
