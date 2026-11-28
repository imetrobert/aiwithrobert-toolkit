# At-capacity mode (Seniors and Business sites)

One-time setup: run `migration/site_capacity.sql` in the Supabase SQL editor (creates `site_status`, `waitlist_requests`,
and the public functions `site_capacity` and `join_waitlist`, with grants). Until it is run, the sites simply show normally.

Daily use (toolkit home):
- **Site availability**: one card per site, green = open, red = AT CAPACITY, amber = scheduled. "Set to at capacity now" /
  "Open for requests now" (also clears the schedule). Optional start, end and expected reopening date (device clock, Montreal).
  The site flips by itself at the scheduled times (decided by the database clock, no job to run).
- A scheduled window that has not started shows the site as green OPEN with an amber note "At capacity from X to Y" (home button and Site availability screen). While it is active the site shows AT CAPACITY with its dates and the reopening date.
- The tick "Same schedule for both sites" (on by default, Site availability screen) makes "Set to at capacity now" and "Save schedule and date" apply to Seniors and Business in one save. Untick it to set one site; "Open for requests now" always acts on one site. Code: `capSave` (accepts one id or a list), `capWindow`, `capReopen`; test `python3 scripts/test_capacity_schedule.py` (by hand).
- **Waitlist**: people who joined while a site was at capacity. Make a lead (goes to Leads), mark contacted, archive, copy emails.
- Also pause the Google Calendar booking page while at capacity: its link still works for anyone who has it.

What visitors see while a site is at capacity (script `js/capacity.js` in each site repo): phone number, discovery/booking
buttons, hero and speaking CTAs and the contact form are hidden; the contact section shows a "fully booked" notice (with the
reopening date if set) and a waitlist form (name, organization, email, phone, services, consent). EN and FR.
