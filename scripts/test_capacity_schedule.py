#!/usr/bin/env python3
"""Checks Site availability: a scheduled window shows green OPEN plus an amber "At capacity from X to Y" note (home button and Site availability screen);
an active window shows AT CAPACITY with its dates and the reopening date; the "same schedule for both sites" tick saves both sites in one request and
can be unticked. Run by hand: python3 scripts/test_capacity_schedule.py (needs playwright). WHEN RED: give Claude the FAIL lines and docs/at-capacity.md."""
import os, sys, json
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
    pg.wait_for_function("typeof capScreen === 'function'")
    pg.evaluate("""() => { window.POSTS = []; S.auth.status = 'in'; S.auth.email = 't@e.com'; S.cap.status = 'ok';
      sbReq = async (m, path, body) => { if (m === 'POST') { POSTS.push(body); return { ok: true, status: 200, json: body }; } return { ok: true, status: 200, json: [] }; };
      const f = Date.now() + 5 * 864e5, g = f + 3 * 864e5;
      S.cap.rows = { seniors: { site: 'seniors', manual_on: false, start_at: new Date(f).toISOString(), end_at: new Date(g).toISOString(), reopen_date: '2027-02-01' },
                     business: { site: 'business', manual_on: false, start_at: new Date(Date.now() - 864e5).toISOString(), end_at: new Date(g).toISOString(), reopen_date: '2027-02-01' } };
      S.brand = 'seniors'; S.screen = 'home'; render(); }""")
    home = pg.inner_text('body')
    check('Seniors: open' in home and 'Scheduled at capacity from' in home and ' to ' in home, 'home: scheduled should show open + scheduled window')
    check('Seniors: scheduled' not in home, 'home: old "scheduled" wording still shown')
    pg.evaluate("S.screen = 'cap'; render()")
    t = pg.inner_text('body')
    check('OPEN FOR REQUESTS' in t and 'At capacity from' in t, 'screen: scheduled site should show open plus the window')
    check('AT CAPACITY' in t and 'Visitors are told it reopens' in t, 'screen: the active site should show AT CAPACITY and the reopening date')
    check('Same schedule for both sites' in t and 'Save schedule and date for both sites' in t, 'screen: both-sites tick missing')
    pg.evaluate("[...document.querySelectorAll('button')].filter(b => b.textContent === 'Save schedule and date for both sites').slice(0, 1).forEach(b => { { b.parentElement.querySelectorAll('input[type=datetime-local]')[0].value = '2027-03-01T09:00'; b.parentElement.querySelectorAll('input[type=datetime-local]')[1].value = '2027-03-10T09:00'; b.click(); } })")
    pg.wait_for_timeout(200)
    p = pg.evaluate("POSTS")
    check(len(p) == 1 and sorted(x['site'] for x in p[0]) == ['business', 'seniors'], 'both-sites save should be one request with both sites: %s' % p)
    check(len(p) == 1 and len({x['start_at'] for x in p[0]}) == 1, 'both sites should get the same start')
    pg.evaluate("POSTS.length = 0; S.cap.both = false; render()")
    t = pg.inner_text('body'); check('Save schedule and date for both' not in t, 'untick should switch to per-site buttons')
    pg.evaluate("[...document.querySelectorAll('button')].filter(b => b.textContent === 'Save schedule and date').slice(0, 1).forEach(b => b.click())")
    pg.wait_for_timeout(200)
    p = pg.evaluate("POSTS"); check(len(p) >= 1 and len(p[0]) == 1, 'unticked save should write one site')
    check(not errs, 'page errors: %s' % errs)
    br.close()
if fails:
    print('\n'.join('FAIL ' + f for f in fails)); sys.exit(1)
print('OK capacity schedule')
