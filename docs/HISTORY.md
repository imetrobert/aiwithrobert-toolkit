# History and decisions (for free Claude)

Read this only to learn WHY something is the way it is, or before reversing a decision. The current rules and recipes are in `CLAUDE.md` and `docs/common-edits.md`; always open the real file before editing. Condensed on 2026-12-01 from Robert's working notes. This repo is public, so no personal, financial or account details are kept here. When a significant change is made, add one dated line at the end.

## What this is
toolkit.aiwithrobert.com (repo aiwithrobert-toolkit): private admin tool in ONE static index.html, behind the shared Supabase login (app id `toolkit`). No AI API calls: AI steps are copy/paste into free chatbots.

## Decisions and why
- Branding follows the selected brand (Seniors blue, Business navy+gold). Interface English only; outputs have EN/FR. Message colours stay neutral (grey info, burnt-orange warning, red error). No emoji in client-facing outputs. Seniors wording says "bookings". Business safety box is red.
- Session materials (handout, workbook, slides, survey) come from one shared intake and one prompt per item; PDFs are built in-app (pdfBuild) because iOS print stamps URL and date. Saved sessions sync to table toolkit_sessions.
- Feasibility check: dated capability table CAPS_BUILTIN refreshed every 3 months by a chatbot prompt and JSON import; publishing it feeds the Business site (site_public_data, RPC public_caps). Prices FX_PRICE must equal the Business site Pricing section, llms.txt and the invoicing BUSINESS_SERVICES.
- Leads pipeline: rows from site_inquiries and waitlist_requests become leads; stage chips record done/skipped/auto; after-session follow-ups (thank-you, review request after 3 days, rebooking after 30); Won lead opens the invoicing app with client details (parameter names must match the invoicing repo).
- RULE: any new field on a lead must be added to cleanLead (it keeps only listed fields; lead.pitch vanished until 2026-11-27 for this reason).
- At-capacity (Site availability screen), anonymous site_hits counters, Surveys (Seniors workshops), Speaking engagements with per-talk QR, Testimonial vault (consent date required before publishing).
- Sales engine (2026-11-26/27): Prospect finder, Pitch builder (one-page PDF, email, LinkedIn message; wording check flags outcome claims and absolutes; he reviews every pitch), pitch follow-ups, Reply helper, workshop flyer, intake pre-fill, lead origins card, lookalike finder. Ideas not built: talk-venue finder, testimonial-to-social-post, GBP post helper.
- Hardening: docs/code-map.md is generated; never read index.html whole; scripts/check_toolkit.py; maintain.yml.

- 2026-12-01 audit: all 23 screens rendered at iPhone width with stubbed sign-in and data: no script errors, no sideways overflow, no tap targets under 32 px. Fixed: the material editor showed a blank page when no material was open (now returns home). Prices (FX_PRICE) match the Business site, bundle rounds to $3,950.
- 2026-12-01 UX: bottom tab bar (Home, Leads with a new-items badge, Materials, Sites, Analytics; hidden while building or editing a session: TAB_SCREENS, tabBar()); the brand pill in the header is a one-tap Seniors/Business switch (switchBrand()), and the big two-card picker on Home became a one-line band with a "Switch to ..." link; "Win clients" now runs Leads, Prospect finder, Pitch builder, (Business) Feasibility check, then Website metrics last; the Website preview table says "Swipe the table sideways". Not built yet (ideas): site health card, Search Console card, copy change helper, monthly content planner, review requests, LinkedIn post calendar.
