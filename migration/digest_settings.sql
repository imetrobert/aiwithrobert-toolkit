-- AI with Robert Toolkit: on/off switch (and last-sent note) for the Monday digest email.
-- Run once in the Supabase SQL editor (same project as the other apps), BEFORE using the toolkit's "Monday digest" screen.
-- One row, key 'weekly_digest'. The toolkit flips `enabled`; the weekly GitHub job reads it and writes last_sent_at / last_status
-- with the service role. If this table is missing or unreadable, the job sends nothing (it fails safe).
-- Gated by has_app_access('toolkit'), like site_status. Explicit Data API grants are included.

create table if not exists public.digest_settings (
  key          text primary key check (key in ('weekly_digest')),
  enabled      boolean not null default true,
  last_sent_at timestamptz,
  last_status  text not null default '' check (char_length(last_status) <= 200),
  updated_at   timestamptz not null default now()
);

insert into public.digest_settings (key) values ('weekly_digest') on conflict (key) do nothing;

alter table public.digest_settings enable row level security;

drop policy if exists "digest_settings select" on public.digest_settings;
create policy "digest_settings select" on public.digest_settings
  for select to authenticated using (public.has_app_access('toolkit'));

drop policy if exists "digest_settings insert" on public.digest_settings;
create policy "digest_settings insert" on public.digest_settings
  for insert to authenticated with check (public.has_app_access('toolkit'));

drop policy if exists "digest_settings update" on public.digest_settings;
create policy "digest_settings update" on public.digest_settings
  for update to authenticated
  using (public.has_app_access('toolkit')) with check (public.has_app_access('toolkit'));

revoke all on public.digest_settings from anon;
revoke delete on public.digest_settings from authenticated;
grant select, insert, update on public.digest_settings to authenticated;
revoke truncate, references, trigger, maintain on public.digest_settings from authenticated;
grant all on public.digest_settings to service_role;
