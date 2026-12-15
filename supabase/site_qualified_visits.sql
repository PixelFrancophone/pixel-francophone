-- PIXEL FRANCOPHONE: daily aggregate qualified-visit counter.
-- One row per Europe/Paris calendar day; no visitor ID, page URL, or
-- individual browsing history is stored.
create schema if not exists private;

create table if not exists private.site_qualified_visit_counts (
  visit_date date primary key,
  visit_count bigint not null default 0 check (visit_count >= 0),
  updated_at timestamptz not null default now()
);

alter table private.site_qualified_visit_counts enable row level security;
revoke all on table private.site_qualified_visit_counts from public, anon, authenticated;
grant all on table private.site_qualified_visit_counts to service_role;

-- Increment only through the trusted Edge Function using its service role.
create or replace function public.increment_site_qualified_visits()
returns void
language plpgsql
security definer
set search_path = ''
as $$
declare
  local_today date := (now() at time zone 'Europe/Paris')::date;
begin
  delete from private.site_qualified_visit_counts
  where visit_date < (local_today - 760);

  insert into private.site_qualified_visit_counts as counts
    (visit_date, visit_count, updated_at)
  values
    (local_today, 1, now())
  on conflict (visit_date)
  do update set
    visit_count = counts.visit_count + 1,
    updated_at = now();
end;
$$;

revoke all on function public.increment_site_qualified_visits() from public, anon, authenticated;
grant execute on function public.increment_site_qualified_visits() to service_role;

-- Public aggregate only: expose totals, never the underlying daily rows.
create or replace function public.get_site_qualified_visit_totals()
returns table(today bigint, total bigint)
language sql
stable
security definer
set search_path = ''
as $$
  select
    coalesce(sum(visit_count) filter (
      where visit_date = (now() at time zone 'Europe/Paris')::date
    ), 0)::bigint as today,
    coalesce(sum(visit_count), 0)::bigint as total
  from private.site_qualified_visit_counts;
$$;

revoke all on function public.get_site_qualified_visit_totals() from public, anon, authenticated;
grant execute on function public.get_site_qualified_visit_totals() to anon, service_role;
