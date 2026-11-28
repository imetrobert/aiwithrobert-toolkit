#!/usr/bin/env python3
"""Checks the "Which origin turns into clients" card on the Leads screen in a headless browser (run by hand; needs: pip install playwright).
Run: python3 scripts/test_lead_origins.py
Proves: leads are grouped by origin (referral, pitch, talk QR, LinkedIn, blog, website, waitlist, by hand) per brand; "reached", "booked" and "won"
counts follow the pipeline stage; archived leads still count; the card is shown on the Leads screen and not when there are no leads.
WHEN THIS GOES RED: give Claude the FAIL lines and docs/common-edits.md "Lead origins". Uses fake names only."""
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
    pg.wait_for_function("typeof leadOrigins === 'function'")
    pg.evaluate("() => { S.auth.status = 'in'; S.auth.email = 't@e.com'; S.screen = 'leads'; render(); }")
    check('Which origin turns into clients' not in pg.inner_text('body'), 'card must not show when there are no leads')
    pg.evaluate("""() => {
      const mk = (id, brand, status, extra) => Object.assign({ id, brand, sel: [brand === 'seniors' ? 'seniors_handout' : 'business_pack'], typeId: brand === 'seniors' ? 'seniors_handout' : 'business_pack', lang: 'en', name: 'Fake ' + id, created: Date.now(), updated: Date.now(), step: 0, answers: {}, pastes: {}, results: {}, feas: null,
        lead: Object.assign({ status, contact: '', follow: '', note: '', archived: false, hist: {}, at: Date.now(), ref: '', code: '', after: {}, fu: {} }, extra || {}) });
      Store.write([
        mk('b1', 'business', 'won', { pitch: { o: { brand: 'business', company: 'Fake Co', url: 'https://fake.example', industry: 'x', first: '', email: '', lang: 'en', logoUrl: '' }, out: null, fid: '', at: 0 } }),
        mk('b2', 'business', 'contacted', { pitch: { o: { brand: 'business', company: 'Fake Two', url: 'https://fake2.example', industry: 'x', first: '', email: '', lang: 'en', logoUrl: '' }, out: null, fid: '', at: 0 } }),
        mk('b3', 'business', 'new', { pitch: { o: { brand: 'business', company: 'Fake Three', url: 'https://fake3.example', industry: 'x', first: '', email: '', lang: 'en', logoUrl: '' }, out: null, fid: '', at: 0 }, archived: true }),
        mk('b4', 'business', 'booked', { ref: 'A Friend' }),
        mk('b5', 'business', 'proposal', {}),
        mk('wl-9', 'seniors', 'contacted', {}),
        mk('s2', 'seniors', 'won', {}),
      ]); S.screen = 'leads'; render(); }""")
    txt = pg.inner_text('body')
    check('Which origin turns into clients (7 leads)' in txt, 'card title or lead count wrong: ' + txt[:0])
    pg.evaluate("document.querySelectorAll('details').forEach(d => d.open = true)")
    txt = pg.inner_text('body')
    check('3 Pitch I sent - 2 reached, 1 booked, 1 won' in txt, 'pitch row wrong (archived lead must count; new is not reached)')
    check('1 Referral - 1 reached, 1 booked, 0 won' in txt, 'referral row wrong')
    check('1 Added by hand - 1 reached, 1 booked, 0 won' in txt, 'hand row wrong (a proposal counts as reached and booked)')
    check('1 Waitlist sign-up - 1 reached, 0 booked, 0 won' in txt, 'waitlist row wrong')
    check('1 Added by hand - 1 reached, 1 booked, 1 won' in txt, 'seniors by-hand row wrong')
    check(txt.index('Business') < txt.index('Seniors', txt.index('Which origin')), 'Business should list before Seniors')
    # Lookalike finder: a won lead opens the finder form filled in; non-won leads have no button
    pg.evaluate("S.lFilter = 'active'; S.screen = 'leads'; render()")
    check('Find more like this client' not in pg.inner_text('body'), 'button must not show on active (not yet won) leads')
    pg.evaluate("S.lFilter = 'won'; render()")
    check(pg.inner_text('body').count('Find more like this client (AI)') == 2, 'button should show on the 2 won leads (one per brand)')
    pg.evaluate("""() => { localStorage.removeItem('awr_pf_v1'); FD.loaded = false; FD.items = []; FD.f.area = ''; FD.f.notes = ''; FD.f.types = ''; lookalikeStart(Store.all().find(x => x.id === 'b1')); }""")
    st = pg.evaluate("({screen: S.screen, stage: FD.stage, brand: FD.f.brand, area: FD.f.area, notes: FD.f.notes, types: FD.f.types})")
    check(st['screen'] == 'finder' and st['stage'] == 'form', 'finder form should open: %s' % st)
    check(st['brand'] == 'business' and st['area'] == 'Montréal' and 'Fake b1' in st['notes'] and 'fake.example' in st['notes'] and len(st['notes']) <= 300, 'form not filled from the lead: %s' % st)
    pr = pg.evaluate("fdPrompt(FD.f)")
    check('Fake b1' in pr and 'Extra guidance' in pr and 'Never invent' in pr, 'finder prompt should carry the lookalike note and keep its rules')
    check(not errs, 'page errors: %s' % errs)
    br.close()
if fails:
    print('\n'.join('FAIL ' + f for f in fails)); sys.exit(1)
print('OK lead origins')
