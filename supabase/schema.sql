-- MediQueue database. Run once: Supabase dashboard -> SQL Editor -> New query -> paste -> Run.
--
-- Each demo visitor gets their own clinic (a random code in the link, ?c=...), so visitors never
-- see each other's queues. Anyone holding a clinic's link can read and edit it, which is right for
-- a public demo with made-up data. Rows can't be deleted directly; clear_day() is the only way.

create table if not exists public.clinics (
  id         text primary key check (id ~ '^[a-z0-9]{4,16}$'),
  name       text not null default 'City Care Clinic' check (length(name) <= 80),
  doctors    jsonb not null default '[]' check (pg_column_size(doctors) < 8000),
  history    jsonb not null default '[]' check (pg_column_size(history) < 8000),
  day        date not null default current_date,
  reset_at   timestamptz,
  created_at timestamptz not null default now()
);

create table if not exists public.tokens (
  id         text primary key check (length(id) <= 24),
  clinic_id  text not null references public.clinics (id) on delete cascade,
  day        date not null,
  data       jsonb not null check (pg_column_size(data) < 2000),
  updated_at timestamptz not null default now()
);
create index if not exists tokens_clinic_day on public.tokens (clinic_id, day);

-- The app (publishable key = "anon" role) may read, add and edit rows, but not delete them
grant usage on schema public to anon, authenticated;
grant select, insert, update on public.clinics, public.tokens to anon, authenticated;

alter table public.clinics enable row level security;
alter table public.tokens  enable row level security;

drop policy if exists "read clinics" on public.clinics;
drop policy if exists "add clinics"  on public.clinics;
drop policy if exists "edit clinics" on public.clinics;
drop policy if exists "read tokens"  on public.tokens;
drop policy if exists "add tokens"   on public.tokens;
drop policy if exists "edit tokens"  on public.tokens;
create policy "read clinics" on public.clinics for select to anon, authenticated using (true);
create policy "add clinics"  on public.clinics for insert to anon, authenticated with check (true);
create policy "edit clinics" on public.clinics for update to anon, authenticated using (true) with check (true);
create policy "read tokens"  on public.tokens  for select to anon, authenticated using (true);
create policy "add tokens"   on public.tokens  for insert to anon, authenticated with check (true);
create policy "edit tokens"  on public.tokens  for update to anon, authenticated using (true) with check (true);

-- Issue a token with the next number for that doctor today. The lock makes two phones taking a
-- token at the same moment get different numbers.
create or replace function public.create_token(p_clinic text, p_day date, p_token jsonb)
returns jsonb language plpgsql security definer set search_path = public as $$
declare
  n int;
  t jsonb;
begin
  perform pg_advisory_xact_lock(hashtext(p_clinic || '/' || (p_token->>'doctorId') || '/' || p_day));
  select coalesce(max((data->>'no')::int), 0) + 1 into n
    from tokens
   where clinic_id = p_clinic and day = p_day and data->>'doctorId' = p_token->>'doctorId';
  t := p_token || jsonb_build_object('no', n);
  insert into tokens (id, clinic_id, day, data) values (t->>'id', p_clinic, p_day, t);
  return t;
end $$;

-- Empty one clinic's queue for a day (Reset demo / Load sample day). Other screens see reset_at
-- change and reload.
create or replace function public.clear_day(p_clinic text, p_day date)
returns timestamptz language plpgsql security definer set search_path = public as $$
declare
  r timestamptz := clock_timestamp();
begin
  delete from tokens where clinic_id = p_clinic and day = p_day;
  update clinics set reset_at = r where id = p_clinic;
  return r;
end $$;

revoke all on function public.create_token(text, date, jsonb) from public;
revoke all on function public.clear_day(text, date) from public;
grant execute on function public.create_token(text, date, jsonb) to anon, authenticated;
grant execute on function public.clear_day(text, date) to anon, authenticated;

-- Live updates for every open screen
do $$
begin
  if not exists (select 1 from pg_publication_tables where pubname = 'supabase_realtime' and tablename = 'clinics') then
    alter publication supabase_realtime add table public.clinics;
  end if;
  if not exists (select 1 from pg_publication_tables where pubname = 'supabase_realtime' and tablename = 'tokens') then
    alter publication supabase_realtime add table public.tokens;
  end if;
end $$;
