-- PIXEL FRANCOPHONE: storage for privacy-minimised unique visitor counts.
-- The Edge Function hashes browser-generated random IDs before storing them.
create table if not exists public.site_unique_visitors (
  visitor_hash text primary key,
  first_seen timestamptz not null default now()
);

alter table public.site_unique_visitors enable row level security;
revoke all on table public.site_unique_visitors from anon, authenticated;
grant all on table public.site_unique_visitors to service_role;
