#!/usr/bin/env python3
"""Checks the shared toolkit pipeline: two accounts, one list of sessions (run by hand; needs: pip install playwright).
Run: python3 scripts/test_shared_sessions.py
Proves: an account with the toolkit app_admin role loads every session the database lets it read, not only its own; a
session created in the other account is marked with the account it came from; saving that session updates the row where
it lives instead of making a second copy under the signed-in account; the same session saved under both accounts shows
once, newest first; deleting one session and Delete all reach the right rows.
WHEN THIS GOES RED: give Claude the FAIL lines and docs/common-edits.md "Two accounts, one pipeline". Uses fake names and
a fake database only; nothing is written to Supabase."""
import base64, json, os, sys
from playwright.sync_api import sync_playwright
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
ME = '11111111-1111-4111-8111-111111111111'
OTHER = '22222222-2222-4222-8222-222222222222'
fails = []
def check(c, m):
    if not c: fails.append(m)
def jwt(uid):
    b = base64.urlsafe_b64encode(json.dumps({'sub': uid}).encode()).decode().rstrip('=')
    return 'eyJhbGciOiJIUzI1NiJ9.' + b + '.sig'
def rec(id, name, updated):
    return {'id': id, 'brand': 'business', 'sel': ['business_pack'], 'typeId': 'business_pack', 'lang': 'en', 'name': name,
            'created': 1766900000000, 'updated': updated, 'step': 0, 'answers': {}, 'pastes': {}, 'results': {}, 'feas': None,
            'lead': {'status': 'new', 'contact': '', 'follow': '', 'note': '', 'archived': False, 'hist': {}, 'at': 1766900000000, 'ref': '', 'code': '', 'after': {}, 'fu': {}}}
rows = {'now': [
    {'user_id': ME, 'id': 's1', 'updated_at': '2027-01-01T12:00:00Z', 'data': rec('s1', 'My own session', 1767000000000)},
    {'user_id': OTHER, 'id': 's2', 'updated_at': '2027-01-01T12:00:00Z', 'data': dict(rec('s2', 'Created in the other account', 1767000000000), ownerMail='other@example.com')},
]}
reqs = []
def handler(route):
    r = route.request
    reqs.append({'method': r.method, 'url': r.url, 'body': r.post_data or ''})
    if r.method == 'GET':
        route.fulfill(status=200, content_type='application/json', body=json.dumps(rows['now']))
    else:
        route.fulfill(status=204, body='')
with sync_playwright() as pw:
    br = pw.chromium.launch(); pg = br.new_page(viewport={'width': 390, 'height': 1000}); errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.route('**/*', lambda r: r.continue_() if r.request.url.startswith('file:') else r.abort())
    pg.route('**/rest/v1/toolkit_sessions*', handler)
    pg.goto('file://' + os.path.join(ROOT, 'index.html'))
    pg.wait_for_function("typeof Cloud === 'object' && typeof cloudWritePlan === 'function'")
    # signed in as ME, with a token that carries the id (no network needed for the token itself)
    pg.evaluate("""([tok, uid]) => {
      localStorage.setItem('awr_toolkit_auth', JSON.stringify({ access: tok, refresh: 'r', expires: Date.now() + 3600000, email: 'me@example.com', verified: Date.now() }));
      localStorage.removeItem('awr_toolkit_sessions');
      S.auth = { status: 'in', msg: '', email: 'me@example.com', busy: false }; S.screen = 'sessions'; S.sFilter = 'all'; render();
    }""", [jwt(ME), ME])
    check(pg.evaluate("Auth.uid()") == ME, 'Auth.uid() should read the id from the token')
    pg.evaluate("async () => { await Cloud.sync(); }")
    got = pg.evaluate("Store.all().map(x => ({ id: x.id, owner: x.owner, ownerMail: x.ownerMail }))")
    check(sorted(x['id'] for x in got) == ['s1', 's2'], 'sync should load every session the account may read, not only its own: %s' % got)
    check(any(x['id'] == 's2' and x['owner'] == OTHER for x in got), 'a session from the other account should keep its owner: %s' % got)
    check(all(x['method'] != 'GET' or 'user_id=eq.' not in x['url'] for x in reqs), 'the read must not filter by user_id: %s' % reqs[0]['url'] if reqs else 'no request')
    # the list marks where a session came from, and only when it is not mine
    txt = pg.inner_text('body')
    check('Created in the other account' in txt and 'My own session' in txt, 'both sessions should be listed')
    check(txt.count('Shared from other@example.com') == 1, 'the other account\'s session should be marked once: ' + txt)
    # saving the other account's session updates that row, never a copy under me
    reqs.clear()
    pg.evaluate("""async () => {
      openSession(Store.all().find(x => x.id === 's2'));
      S.name = 'Edited by the other account'; persist(); await Cloud.flush();
    }""")
    posts = [r for r in reqs if r['method'] == 'POST']
    patches = [r for r in reqs if r['method'] == 'PATCH']
    check(len(posts) == 0, 'saving another account\'s session must not POST a second copy: %s' % posts)
    check(len(patches) == 1 and 'user_id=eq.' + OTHER in patches[0]['url'] and 'id=eq.s2' in patches[0]['url'], 'the save should PATCH the owner\'s row: %s' % patches)
    check('Edited by the other account' in (patches[0]['body'] if patches else ''), 'the edit should carry the new name')
    check(pg.evaluate("Store.all().find(x => x.id === 's2').owner") == OTHER, 'the saved session should keep its owner')
    # my own session goes through the upsert
    reqs.clear()
    pg.evaluate("""async () => {
      openSession(Store.all().find(x => x.id === 's1'));
      S.name = 'Edited by me'; persist(); await Cloud.flush();
    }""")
    posts = [r for r in reqs if r['method'] == 'POST']
    check(len(posts) == 1 and 'on_conflict=user_id,id' in posts[0]['url'] and '"s1"' in posts[0]['body'], 'my own save should upsert my row: %s' % posts)
    check(not [r for r in reqs if r['method'] == 'PATCH'], 'my own save must not PATCH another account\'s row: %s' % reqs)
    # the same session saved under both accounts shows once, newest first
    rows['now'] = [
        {'user_id': ME, 'id': 's3', 'updated_at': '2027-01-01T10:00:00Z', 'data': rec('s3', 'Old copy', 1767000000000)},
        {'user_id': OTHER, 'id': 's3', 'updated_at': '2027-01-01T11:00:00Z', 'data': rec('s3', 'New copy', 1767000009000)},
    ]
    pg.evaluate("async () => { await Cloud.sync(); }")
    d = pg.evaluate("Store.all().filter(x => x.id === 's3').map(x => ({ name: x.name, owner: x.owner }))")
    check(len(d) == 1 and d[0]['name'] == 'New copy' and d[0]['owner'] == OTHER, 'one entry per session id, newest wins: %s' % d)
    # a session that was already on the device before sessions carried an owner adopts it from the cloud, even when
    # nothing about the session is newer; otherwise a save would post a second copy under the signed-in account
    rows['now'] = [{'user_id': OTHER, 'id': 's9', 'updated_at': '2027-01-01T09:00:00Z', 'data': rec('s9', 'Already on this device', 1767000000000)}]
    pg.evaluate("""(local) => { Store.write(Store.all().filter(x => x.id !== 's9').concat([Object.assign({}, local, { owner: '', ownerMail: '' })])); }""", json.loads('{"id": "s9", "brand": "business", "sel": ["business_pack"], "typeId": "business_pack", "lang": "en", "name": "Already on this device", "created": 1766900000000, "updated": 1767000000000, "step": 0, "answers": {}, "pastes": {}, "results": {}, "feas": null, "lead": {"status": "new", "contact": "", "follow": "", "note": "", "archived": false, "hist": {}, "at": 1766900000000, "ref": "", "code": "", "after": {}, "fu": {}}}'))
    pg.evaluate("async () => { await Cloud.sync(); }")
    d = pg.evaluate("Store.all().find(x => x.id === 's9')")
    check(d['owner'] == OTHER, 'a session already on the device should adopt its owner from the cloud: %s' % d)
    reqs.clear()
    pg.evaluate("""async () => { openSession(Store.all().find(x => x.id === 's9')); S.name = 'Touched'; persist(); await Cloud.flush(); }""")
    posts = [r for r in reqs if r['method'] == 'POST']
    patches = [r for r in reqs if r['method'] == 'PATCH']
    check(len(posts) == 0 and len(patches) == 1 and OTHER in patches[0]['url'], 'the adopted session should save to the owner\'s row: posts=%s patches=%s' % (posts, patches))
    # deleting goes to the owner's row; Delete all stays on my own rows
    reqs.clear()
    pg.evaluate("async () => { Store.remove('s2'); await new Promise(r => setTimeout(r, 50)); }")
    dels = [r for r in reqs if r['method'] == 'DELETE']
    check(len(dels) == 1 and 'user_id=eq.' + OTHER in dels[0]['url'], 'deleting the other account\'s session should target its row: %s' % dels)
    reqs.clear()
    pg.evaluate("async () => { Store.clear(); await new Promise(r => setTimeout(r, 50)); }")
    dels = [r for r in reqs if r['method'] == 'DELETE']
    check(len(dels) == 1 and 'user_id=eq.' + ME in dels[0]['url'] and '&id=eq.' not in dels[0]['url'], 'Delete all should clear only my own rows: %s' % dels)
    check(not errs, 'page errors: %s' % errs[:2])
    pg.evaluate("() => { S.auth = { status: 'in', msg: '', email: 'me@example.com', busy: false }; S.screen = 'sessions'; render(); }")
    pg.screenshot(path='/tmp/shared-sessions.png', full_page=True)
    br.close()
if fails:
    print('FAIL\n - ' + '\n - '.join(fails)); sys.exit(1)
print('OK: two accounts share one list of sessions; edits land on the owner\'s row, and Delete all stays on your own')
