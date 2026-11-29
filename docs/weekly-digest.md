# Monday digest (weekly email of what needs you)

What it is: every Monday about 7 or 8 am Montreal time one plain-text email lists new website messages, leads to follow up, pitch follow-ups and
after-session emails due, sent invoices past their due date, talks in the next 14 days (and delivered talks without follow-up) and site availability.
A quiet week sends a one-line "nothing needs you". Code: `scripts/weekly-digest.mjs`; schedule: `.github/workflows/weekly-digest.yml`; switch:
toolkit home, Settings and backup, **Monday digest** (table `digest_settings`, `migration/digest_settings.sql`).

## Turn it on or off (every day use)
- Toolkit, Settings and backup, **Monday digest**, tap the button. Off means nothing is sent, even if the Monday job still runs.
- Second way, at GitHub: repo imetrobert/aiwithrobert-toolkit, Actions, "Monday digest", the "..." menu, **Disable workflow** (Enable workflow turns it back on).
- If the switch cannot be read (table missing, Supabase down) the job sends nothing and says why in its log.

## One-time setup (about 10 minutes, all on the iPhone)
1. **Table.** Paste this to the Supabase AI assistant: "Run the contents of migration/digest_settings.sql from imetrobert/aiwithrobert-toolkit: it creates table digest_settings (one row, key weekly_digest, enabled, last_sent_at, last_status) with RLS using has_app_access('toolkit') and the explicit Data API grants." (Or paste the file's text into the SQL editor.) Then open the toolkit Monday digest screen: it should show a card with ON.
2. **Secrets.** GitHub, repo aiwithrobert-toolkit, Settings, Secrets and variables, Actions, New repository secret, seven times, same values as the ETF tracker repo:
   `SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY` (Supabase, Project Settings, API, the secret key; never put it in a file), `EMAILJS_SERVICE_ID`,
   `EMAILJS_TEMPLATE_ID`, `EMAILJS_PUBLIC_KEY`, `EMAILJS_PRIVATE_KEY`, `NOTIFY_EMAIL` (where the digest goes).
   The EmailJS template must use `{{subject}}`, `{{content}}` and `{{to_email}}` (the ETF template already does; reuse it). One email a week is about 4 of the 200 EmailJS sends per cycle.
3. **Try it.** Actions, Monday digest, Run workflow (leave "dry run" ticked): the log prints the email. Untick dry run and run again to receive a real one.

## What counts as what (change in `scripts/weekly-digest.mjs`)
- Leads to follow up: live stages (new to proposal), not archived, follow-up date today or earlier. Pitch follow-ups: stage Invited to call with a stored pitch, nudge after 4 days, last note 10 days after the nudge. After-session: same 0 / 3 / 30 day rule as the toolkit.
- Invoices: status `sent` and due date before today (invoicing app table `invoices`, read with the service role). Talks: status pitched or confirmed with a date in the next 14 days; status delivered.
- To add a section: write a small pure function like `talkSummary`, call it inside `main()` with `part('name', ...)` (a failing section is listed under "COULD NOT CHECK", it never stops the email), add a `sec(...)` line in `buildEmail`, and a check in `scripts/test_weekly_digest.mjs`.

## Tests (by hand)
`node scripts/test_weekly_digest.mjs` (logic, no network) and `python3 scripts/test_digest_switch.py` (the toolkit switch; needs playwright).
WHEN SOMETHING IS WRONG: open Actions, Monday digest, the last run's log. "switched off" means the toolkit switch is off; "Could not read the on/off switch" means step 1 was not done or Supabase was down; "EmailJS error 4xx" means a wrong EmailJS secret or the quota.
