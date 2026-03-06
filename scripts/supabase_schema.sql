-- Clara Onboarding Pipeline — Supabase Schema
-- Run this once in the Supabase SQL editor before running the pipeline.

-- Account memos (v1 from demo call, v2 from onboarding)
create table if not exists account_memos (
  id            bigint generated always as identity primary key,
  account_id    text not null,
  company_name  text,
  version       text not null,
  memo          jsonb not null,
  updated_at    timestamptz default now(),
  unique (account_id, version)
);

-- Retell agent specs (v1 and v2)
create table if not exists agent_specs (
  id            bigint generated always as identity primary key,
  account_id    text not null,
  version       text not null,
  spec          jsonb not null,
  updated_at    timestamptz default now(),
  unique (account_id, version)
);

-- Changelogs (what changed between v1 and v2)
create table if not exists changelogs (
  id            bigint generated always as identity primary key,
  account_id    text not null,
  from_version  text not null,
  to_version    text not null,
  changes       jsonb not null,
  updated_at    timestamptz default now(),
  unique (account_id, from_version, to_version)
);
