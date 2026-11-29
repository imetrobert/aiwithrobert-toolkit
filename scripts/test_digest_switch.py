#!/usr/bin/env python3
"""Checks the toolkit's "Monday digest" switch in a headless browser (run by hand; needs: pip install playwright).
Run: python3 scripts/test_digest_switch.py
Proves: the home button shows ON/OFF from digest_settings; the screen shows state and last-sent; the button flips the row with one upsert request;
a missing table shows the setup hint instead of a switch. WHEN RED: give Claude the FAIL lines and docs/weekly-digest.md."""
import os, sys
from playwright.sync_api import sync_playwright
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
fails = []
def check(c, m):
    if not c: fails.append(m)
with sync_playwright() as pw:
    br = pw.chromium.launch(); pg = br.new_page(viewport={'width': 390, 'height': 900}); errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.route('**/*', lambda r: r.continue_() if r.request.url.startswith('file:') else r.abort())
    pg.goto('file://' + os.path.join(ROOT, 'index.html'))
    pg.wait_for_function("typeof digestScreen === 'function'")
    pg.evaluate("""() => { window.REQ = []; S.auth.status = 'in'; S.auth.email = 't@e.com';
      window.DB = { enabled: true, last_sent_at: '2026-11-30T12:07:00Z', last_status: 'sent' };
      sbReq = async (m, path, body) => { REQ.push([m, path, body]);
        if (m === 'GET') return { ok: true, status: 200, json: [Object.assign({ key: 'weekly_digest' }, DB)] };
        DB = Object.assign({}, DB, body[0]); return { ok: true, status: 200, json: [Object.assign({ key: 'weekly_digest' }, DB)] }; };
      S.screen = 'home'; render(); digestLoad(); }""")
    pg.wait_for_timeout(300)
    check('Weekly email: ON' in pg.inner_text('body'), 'home button should show ON')
    pg.evaluate("S.screen = 'digest'; render()")
    t = pg.inner_text('body')
    check('Turn the Monday digest off' in t and 'Last sent:' in t, 'screen should offer to turn it off and show last sent')
    pg.evaluate("[...document.querySelectorAll('button')].find(b => b.textContent === 'Turn the Monday digest off').click()")
    pg.wait_for_timeout(300)
    posts = pg.evaluate("REQ.filter(r => r[0] === 'POST')")
    check(len(posts) == 1 and posts[0][2][0]['enabled'] is False and posts[0][2][0]['key'] == 'weekly_digest' and 'on_conflict=key' in posts[0][1], 'one upsert with enabled=false expected: %s' % posts)
    t = pg.inner_text('body'); check('is OFF' in t and 'Turn the Monday digest on' in t, 'screen should now show OFF and offer to turn on')
    pg.evaluate("S.screen = 'home'; render()"); check('Weekly email: OFF' in pg.inner_text('body'), 'home button should show OFF')
    # table missing
    pg.evaluate("""() => { DG.status = 'idle'; DG.row = null; sbReq = async () => ({ ok: false, status: 404, json: { message: 'relation does not exist' } }); S.screen = 'digest'; render(); digestLoad(); }""")
    pg.wait_for_timeout(300); t = pg.inner_text('body')
    check('digest_settings.sql' in t and 'Turn the Monday digest' not in t, 'missing table should show the setup hint and no switch')
    check(not errs, 'page errors: %s' % errs)
    br.close()
if fails:
    print('\n'.join('FAIL ' + f for f in fails)); sys.exit(1)
print('OK digest switch')
