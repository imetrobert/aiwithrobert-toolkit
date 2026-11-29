// Offline test of the Monday digest logic (no network). Run by hand: node scripts/test_weekly_digest.mjs
import { leadActions, invoiceSummary, talkSummary, capacityLines, buildEmail } from './weekly-digest.mjs';
let fails = 0; const ok = (c, m) => { if (!c) { fails++; console.log('FAIL ' + m); } };
const now = Date.parse('2026-12-07T12:00:00Z'), today = '2026-12-07';
const recs = [
  { name: 'Fake Clinic', lead: { status: 'contacted', follow: '2026-12-04', archived: false, at: now - 6 * 864e5, pitch: { o: {} }, fu: {} } },
  { name: 'Fake Library', lead: { status: 'booked', follow: '2026-12-09', archived: false } },
  { name: 'Fake Archived', lead: { status: 'new', follow: '2026-12-01', archived: true } },
  { name: 'Fake Won', lead: { status: 'after', at: now - 4 * 864e5, after: { thanks: '2026-12-03' }, archived: false } },
  { name: 'Fake Last', lead: { status: 'contacted', at: now - 20 * 864e5, pitch: { o: {} }, fu: { nudge: '2026-11-25' }, archived: false } },
];
const a = leadActions(recs, today, now);
ok(a.follow.length === 1 && a.follow[0].name === 'Fake Clinic' && a.follow[0].days === 3, 'follow-up: only the late, live, unarchived lead');
ok(a.pitch.some(x => x.name === 'Fake Clinic' && x.what === 'gentle follow-up') && a.pitch.some(x => x.name === 'Fake Last' && x.what === 'last note'), 'pitch follow-ups nudge and last note');
ok(a.after.length === 1 && a.after[0].what === 'review or testimonial request', 'after-session: review due after 3 days, thank-you already done');
const inv = invoiceSummary([{ status: 'sent', due_date: '2026-12-01', client_name: 'Fake Co', invoice_number: 'AWR-1', total: '100' }, { status: 'sent', due_date: '2026-12-20', client_name: 'B', invoice_number: 'x', total: 5 }, { status: 'paid', due_date: '2026-11-01', client_name: 'C', invoice_number: 'y', total: 1 }], today);
ok(inv.overdue.length === 1 && inv.overdue[0].days === 6 && inv.waiting === 1, 'invoices: one overdue, one within terms, paid ignored');
const tk = talkSummary([{ title: 'T1', date: '2026-12-10', status: 'confirmed' }, { title: 'T2', date: '2027-02-01', status: 'confirmed' }, { title: 'T3', date: '2026-12-01', status: 'delivered' }, { title: 'T4', date: '2026-12-09', status: 'idea' }], today);
ok(tk.upcoming.length === 1 && tk.upcoming[0].title === 'T1' && tk.needFollowUp.length === 1, 'talks: one upcoming, one delivered');
const cap = capacityLines([{ site: 'seniors', manual_on: false, start_at: '2026-12-10T05:00:00Z', end_at: '2026-12-20T05:00:00Z' }, { site: 'business', manual_on: true, reopen_date: '2027-01-05' }], now);
ok(cap.length === 2 && /goes to at capacity/.test(cap[0]) && /AT CAPACITY now/.test(cap[1]), 'capacity lines');
const m = buildEmail({ actions: a, invoices: inv, talks: tk, capacity: cap, fresh: ['Website message from Fake (business)'], problems: [] }, today);
ok(/Leads to follow up/i.test(m.content) && /Fake Clinic/.test(m.content) && /Turn this email off/.test(m.content) && /to look at/.test(m.subject), 'email has sections, off note and subject');
const e = buildEmail({}, today); ok(/nothing needs you/.test(e.subject) && /Nothing needs you/.test(e.content), 'empty week email');
const p = buildEmail({ problems: ['invoices (Supabase 401 on invoices)'] }, today); ok(/COULD NOT CHECK/.test(p.content), 'problems are listed');
if (fails) process.exit(1); console.log('OK weekly digest');
