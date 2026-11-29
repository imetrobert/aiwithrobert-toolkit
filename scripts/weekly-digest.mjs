// Monday digest for the AI with Robert Toolkit: one plain-text email with what needs you this week.
// Run by .github/workflows/weekly-digest.yml (Mondays) or by hand: `node scripts/weekly-digest.mjs --dry-run` prints the email instead of sending it.
// Needs (GitHub Actions secrets): SUPABASE_URL, SUPABASE_SERVICE_ROLE_KEY, EMAILJS_SERVICE_ID, EMAILJS_TEMPLATE_ID, EMAILJS_PUBLIC_KEY,
//   EMAILJS_PRIVATE_KEY, NOTIFY_EMAIL (the same values as the ETF tracker repo). The on/off switch is the toolkit's "Monday digest" screen
//   (table digest_settings). If the switch cannot be read, nothing is sent. No figures or names are logged beyond counts.
// Pure functions are exported for scripts/test_weekly_digest.mjs (offline).

const DAY = 864e5;
const dayOnly = d => (d instanceof Date ? d : new Date(d)).toISOString().slice(0, 10);
const daysBetween = (a, b) => Math.round((Date.parse(b + 'T12:00:00Z') - Date.parse(a + 'T12:00:00Z')) / DAY);
const clip = (s, n) => String(s == null ? '' : s).replace(/\s+/g, ' ').trim().slice(0, n);
const LIVE = ['new', 'checked', 'waiting', 'contacted', 'booked', 'proposal'];
const AFTER = [['thanks', 'thank-you email', 0], ['review', 'review or testimonial request', 3], ['rebook', 'rebooking nudge', 30]];

/** Leads that need an action. `recs` = session records (rec.lead). `today` = 'YYYY-MM-DD', `now` = ms. */
export function leadActions(recs, today, now) {
  const out = { follow: [], pitch: [], after: [] };
  for (const r of recs || []) {
    const l = r && r.lead; if (!l || l.archived) continue;
    const name = clip(r.name || 'Unnamed lead', 60);
    if (LIVE.includes(l.status) && l.follow && /^\d{4}-\d{2}-\d{2}$/.test(l.follow) && l.follow <= today)
      out.follow.push({ name, days: daysBetween(l.follow, today) });
    if (l.status === 'contacted' && l.pitch) {
      const fu = l.fu || {}, t0 = l.at || 0;
      if (!fu.nudge && now >= t0 + 4 * DAY) out.pitch.push({ name, what: 'gentle follow-up' });
      else if (fu.nudge && !fu.last && /^\d{4}-\d{2}-\d{2}$/.test(fu.nudge) && daysBetween(fu.nudge, today) >= 10) out.pitch.push({ name, what: 'last note' });
    }
    if (l.status === 'after') {
      const a = l.after || {}, t0 = l.at || 0;
      const due = AFTER.filter(([k, , d]) => !a[k] && now >= t0 + d * DAY).map(x => x[1]);
      if (due.length) out.after.push({ name, what: due.join(', ') });
    }
  }
  out.follow.sort((a, b) => b.days - a.days);
  return out;
}

/** Sent invoices past their due date, and sent ones still within terms. */
export function invoiceSummary(invs, today) {
  const sent = (invs || []).filter(i => i && i.status === 'sent');
  const over = sent.filter(i => i.due_date && i.due_date < today).map(i => ({ who: clip(i.client_name, 50), num: clip(i.invoice_number, 30), total: Number(i.total) || 0, days: daysBetween(i.due_date, today) })).sort((a, b) => b.days - a.days);
  return { overdue: over, waiting: sent.length - over.length };
}

/** Talks in the next `ahead` days (pitched or confirmed) and delivered talks still without follow-up. */
export function talkSummary(talks, today, ahead = 14) {
  const end = dayOnly(new Date(Date.parse(today + 'T12:00:00Z') + ahead * DAY));
  const up = [], follow = [];
  for (const t of talks || []) {
    if (!t) continue; const title = clip(t.title || t.org || 'Talk', 60);
    if (t.date && ['pitched', 'confirmed'].includes(t.status) && t.date >= today && t.date <= end) up.push({ title, date: t.date, status: t.status });
    if (t.status === 'delivered') follow.push({ title });
  }
  up.sort((a, b) => a.date.localeCompare(b.date));
  return { upcoming: up, needFollowUp: follow };
}

/** Site availability lines worth mentioning (at capacity now, or a window starting within a week). */
export function capacityLines(rows, now) {
  const out = [];
  for (const r of rows || []) {
    const st = r.start_at ? Date.parse(r.start_at) : null, en = r.end_at ? Date.parse(r.end_at) : null, label = r.site === 'seniors' ? 'Seniors site' : 'Business site';
    const active = r.manual_on || (st !== null && st <= now && (en === null || now < en));
    if (active) out.push(`${label}: AT CAPACITY now${en ? ' until ' + dayOnly(en) : ''}${r.reopen_date ? ', reopening ' + r.reopen_date : ''}.`);
    else if (st !== null && st > now && st - now <= 7 * DAY) out.push(`${label}: goes to at capacity on ${dayOnly(st)}${en ? ' until ' + dayOnly(en) : ''}.`);
  }
  return out;
}

export function buildEmail(d, today) {
  const L = [], money = n => '$' + n.toLocaleString('en-CA', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
  const sec = (title, lines) => { if (lines.length) { L.push(title.toUpperCase()); lines.forEach(x => L.push('- ' + x)); L.push(''); } };
  const act = d.actions || { follow: [], pitch: [], after: [] }, inv = d.invoices || { overdue: [], waiting: 0 }, tk = d.talks || { upcoming: [], needFollowUp: [] };
  const newItems = d.fresh || [];
  sec('New since you last looked', newItems);
  sec('Leads to follow up', act.follow.map(x => `${x.name} (${x.days === 0 ? 'due today' : x.days + ' day' + (x.days === 1 ? '' : 's') + ' late'})`));
  sec('Pitch follow-ups to send', act.pitch.map(x => `${x.name}: ${x.what}`));
  sec('After-session emails to send', act.after.map(x => `${x.name}: ${x.what}`));
  sec('Unpaid invoices past due', inv.overdue.map(x => `${x.who}, ${x.num}, ${money(x.total)}, ${x.days} day${x.days === 1 ? '' : 's'} overdue`));
  sec('Talks coming up (next 14 days)', tk.upcoming.map(x => `${x.title} on ${x.date} (${x.status})`));
  sec('Delivered talks to follow up', tk.needFollowUp.map(x => x.title));
  sec('Site availability', d.capacity || []);
  const issues = d.problems || [];
  const empty = !L.length;
  const body = empty ? ['Nothing needs you this week.', ''] : L;
  if (inv.waiting) body.push(`${inv.waiting} sent invoice${inv.waiting === 1 ? ' is' : 's are'} still within terms.`, '');
  if (issues.length) { body.push('COULD NOT CHECK', ...issues.map(x => '- ' + x), ''); }
  body.push('Turn this email off any time: toolkit, Settings and backup, Monday digest.');
  const count = act.follow.length + act.pitch.length + act.after.length + inv.overdue.length + tk.upcoming.length + tk.needFollowUp.length + newItems.length;
  return { subject: empty ? `Monday digest ${today}: nothing needs you` : `Monday digest ${today}: ${count} thing${count === 1 ? '' : 's'} to look at`, content: body.join('\n') };
}

async function sb(path, opts = {}) {
  const { SUPABASE_URL, SUPABASE_SERVICE_ROLE_KEY: K } = process.env;
  const r = await fetch(`${SUPABASE_URL}/rest/v1/${path}`, { ...opts, headers: { apikey: K, Authorization: 'Bearer ' + K, 'Content-Type': 'application/json', ...(opts.headers || {}) } });
  if (!r.ok) throw new Error(`Supabase ${r.status} on ${path.split('?')[0]}`);
  return opts.method === 'PATCH' ? null : r.json();
}

async function main() {
  const dry = process.argv.includes('--dry-run'), env = process.env;
  if (!env.SUPABASE_URL || !env.SUPABASE_SERVICE_ROLE_KEY) { console.log('Supabase is not configured: nothing sent.'); return; }
  // 1. the switch (fail safe: unreadable or off means no email)
  let set;
  try { set = (await sb('digest_settings?key=eq.weekly_digest&select=enabled,last_sent_at'))[0]; } catch (e) { console.log('Could not read the on/off switch (' + e.message + '): nothing sent. Run migration/digest_settings.sql if this is the first time.'); return; }
  if (!set || set.enabled !== true) { console.log('The Monday digest is switched off in the toolkit: nothing sent.'); return; }
  const now = Date.now(), today = dayOnly(new Date(now)), problems = [], d = {};
  const part = async (name, fn) => { try { await fn(); } catch (e) { problems.push(name + ' (' + e.message + ')'); } };
  const since = set.last_sent_at || new Date(now - 7 * DAY).toISOString();
  await part('leads', async () => { const rows = await sb('toolkit_sessions?select=data&limit=1000'); d.actions = leadActions(rows.map(x => x.data), today, now); });
  await part('new messages', async () => {
    const q = t => sb(`${t}?status=eq.new&created_at=gte.${encodeURIComponent(since)}&select=site,name,organization&limit=50`);
    const [inq, wl] = await Promise.all([q('site_inquiries'), q('waitlist_requests')]);
    d.fresh = [...inq.map(x => `Website message from ${clip(x.name, 40)} (${x.site})`), ...wl.map(x => `Waitlist sign-up: ${clip(x.name, 40)} (${x.site})`)];
  });
  await part('invoices', async () => { d.invoices = invoiceSummary(await sb('invoices?status=eq.sent&select=client_name,invoice_number,total,due_date,status&limit=500'), today); });
  await part('talks', async () => { const rows = await sb('toolkit_talks?select=data&limit=500'); d.talks = talkSummary(rows.map(x => x.data), today); });
  await part('site availability', async () => { d.capacity = capacityLines(await sb('site_status?select=*'), now); });
  d.problems = problems;
  const mail = buildEmail(d, today);
  if (dry) { console.log('SUBJECT: ' + mail.subject + '\n\n' + mail.content); return; }
  const { EMAILJS_SERVICE_ID, EMAILJS_TEMPLATE_ID, EMAILJS_PUBLIC_KEY, EMAILJS_PRIVATE_KEY, NOTIFY_EMAIL } = env;
  let status = 'sent';
  if (!EMAILJS_SERVICE_ID || !EMAILJS_TEMPLATE_ID || !EMAILJS_PUBLIC_KEY || !EMAILJS_PRIVATE_KEY || !NOTIFY_EMAIL) { status = 'EmailJS not configured'; console.log(status + ': nothing sent.'); }
  else {
    const res = await fetch('https://api.emailjs.com/api/v1.0/email/send', { method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ service_id: EMAILJS_SERVICE_ID, template_id: EMAILJS_TEMPLATE_ID, user_id: EMAILJS_PUBLIC_KEY, accessToken: EMAILJS_PRIVATE_KEY, template_params: { subject: mail.subject, content: mail.content, to_email: NOTIFY_EMAIL } }) });
    if (!res.ok) status = 'EmailJS error ' + res.status;
    console.log(status === 'sent' ? 'Digest sent.' : status);
  }
  await sb('digest_settings?key=eq.weekly_digest', { method: 'PATCH', body: JSON.stringify({ last_sent_at: status === 'sent' ? new Date().toISOString() : set.last_sent_at, last_status: status + (problems.length ? ' (some sections could not be read)' : ''), updated_at: new Date().toISOString() }), headers: { Prefer: 'return=minimal' } }).catch(() => {});
  if (status !== 'sent') process.exitCode = 1;
}
if (import.meta.url === `file://${process.argv[1]}`) main().catch(e => { console.error('Digest failed:', e.message); process.exit(1); });
