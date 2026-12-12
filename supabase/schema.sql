-- OpportunityAI — Phase 2 database schema.
--
-- HOW TO APPLY: Supabase Dashboard → SQL Editor → paste this entire file →
-- Run. Safe to design for a fresh project: tables are created IF NOT EXISTS.
--
-- AUTH NOTE: Supabase login/signup is deferred (owner decision). Row Level
-- Security is enabled with permissive `anon` policies so the backend (using
-- the anon or service-role key, server-side only) can operate during the
-- hackathon. TODO(auth): tighten these policies to per-user rows
-- (auth.uid() = student_id / user_id) when auth is implemented. The
-- service-role key bypasses RLS entirely when configured server-side.

create extension if not exists pgcrypto;

-- ---------------------------------------------------------------------------
-- updated_at helper
-- ---------------------------------------------------------------------------
create or replace function set_updated_at()
returns trigger
language plpgsql
as $$
begin
  new.updated_at = now();
  return new;
end;
$$;

-- ---------------------------------------------------------------------------
-- students
-- ---------------------------------------------------------------------------
create table if not exists public.students (
  id uuid primary key default gen_random_uuid(),
  email text not null unique,
  name text,
  nationality text,
  current_country text,
  degree text,
  field_of_study text,
  cgpa numeric,
  graduation_year int,
  skills text[] not null default '{}',
  preferred_countries text[] not null default '{}',
  funding_preferences text[] not null default '{}',
  opportunity_preferences text[] not null default '{}',
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

-- ---------------------------------------------------------------------------
-- opportunities (discovered once, matched against many profiles)
-- Unknown facts stay NULL — never invented. source_url is the dedupe key.
-- ---------------------------------------------------------------------------
create table if not exists public.opportunities (
  id uuid primary key default gen_random_uuid(),
  title text not null,
  organization text,
  opportunity_type text check (
    opportunity_type in ('scholarship', 'fellowship', 'internship', 'grant', 'other')
  ),
  description text,
  country text,
  funding_type text,
  funding_details text,
  accepted_nationalities text[] not null default '{}',
  eligible_degrees text[] not null default '{}',
  eligible_fields text[] not null default '{}',
  min_cgpa numeric,
  min_age int,
  max_age int,
  application_deadline date,
  required_documents text[] not null default '{}',
  application_url text,
  source_url text not null unique,
  evidence text,
  status text not null default 'active'
    check (status in ('active', 'expired', 'closed')),
  last_verified_at timestamptz,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

-- ---------------------------------------------------------------------------
-- matches (one row per student/opportunity pair, written by Phase 4 engine)
-- ---------------------------------------------------------------------------
create table if not exists public.matches (
  id uuid primary key default gen_random_uuid(),
  student_id uuid not null references public.students (id) on delete cascade,
  opportunity_id uuid not null references public.opportunities (id) on delete cascade,
  eligibility_status text not null default 'uncertain'
    check (eligibility_status in ('eligible', 'ineligible', 'uncertain')),
  relevance_score numeric check (relevance_score is null or relevance_score between 0 and 100),
  score_breakdown jsonb not null default '{}',
  reasons text[] not null default '{}',
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  unique (student_id, opportunity_id)
);

-- ---------------------------------------------------------------------------
-- saved_opportunities (bookmarks)
-- ---------------------------------------------------------------------------
create table if not exists public.saved_opportunities (
  id uuid primary key default gen_random_uuid(),
  student_id uuid not null references public.students (id) on delete cascade,
  opportunity_id uuid not null references public.opportunities (id) on delete cascade,
  created_at timestamptz not null default now(),
  unique (student_id, opportunity_id)
);

-- ---------------------------------------------------------------------------
-- agent_logs (real pipeline events only — never fabricated)
-- ---------------------------------------------------------------------------
create table if not exists public.agent_logs (
  id uuid primary key default gen_random_uuid(),
  student_id uuid references public.students (id) on delete set null,
  event_type text not null,
  message text,
  metadata jsonb not null default '{}',
  created_at timestamptz not null default now()
);

-- ---------------------------------------------------------------------------
-- Indexes
-- ---------------------------------------------------------------------------
create index if not exists idx_opportunities_type on public.opportunities (opportunity_type);
create index if not exists idx_opportunities_country on public.opportunities (country);
create index if not exists idx_opportunities_deadline on public.opportunities (application_deadline);
create index if not exists idx_opportunities_status on public.opportunities (status);
create index if not exists idx_matches_student on public.matches (student_id);
create index if not exists idx_matches_opportunity on public.matches (opportunity_id);
create index if not exists idx_saved_student on public.saved_opportunities (student_id);
create index if not exists idx_agent_logs_created on public.agent_logs (created_at desc);
create index if not exists idx_agent_logs_student on public.agent_logs (student_id);

-- ---------------------------------------------------------------------------
-- updated_at triggers
-- ---------------------------------------------------------------------------
drop trigger if exists trg_students_updated_at on public.students;
create trigger trg_students_updated_at
  before update on public.students
  for each row execute function set_updated_at();

drop trigger if exists trg_opportunities_updated_at on public.opportunities;
create trigger trg_opportunities_updated_at
  before update on public.opportunities
  for each row execute function set_updated_at();

drop trigger if exists trg_matches_updated_at on public.matches;
create trigger trg_matches_updated_at
  before update on public.matches
  for each row execute function set_updated_at();

-- ---------------------------------------------------------------------------
-- Row Level Security (permissive for the pre-auth hackathon stage — see TODO)
-- ---------------------------------------------------------------------------
alter table public.students enable row level security;
alter table public.opportunities enable row level security;
alter table public.matches enable row level security;
alter table public.saved_opportunities enable row level security;
alter table public.agent_logs enable row level security;

drop policy if exists "anon_all_students" on public.students;
create policy "anon_all_students" on public.students
  for all to anon using (true) with check (true);

drop policy if exists "anon_all_opportunities" on public.opportunities;
create policy "anon_all_opportunities" on public.opportunities
  for all to anon using (true) with check (true);

drop policy if exists "anon_all_matches" on public.matches;
create policy "anon_all_matches" on public.matches
  for all to anon using (true) with check (true);

drop policy if exists "anon_all_saved" on public.saved_opportunities;
create policy "anon_all_saved" on public.saved_opportunities
  for all to anon using (true) with check (true);

drop policy if exists "anon_all_agent_logs" on public.agent_logs;
create policy "anon_all_agent_logs" on public.agent_logs
  for all to anon using (true) with check (true);
