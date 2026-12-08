-- PIXEL FRANCOPHONE: daily aggregate qualified-visit counter.
-- One row per UTC day; no visitor ID, page URL, or individual browsing history.
create schema if not exists private;

create table if not exists private.site_qualified_visit_counts (
  visit_date date primary key,
  visit_count bigint not null default 0 check (visit_count >= 0),
  updated_at timestamptz not null default now()
);

alter table private.site_qualified_visit_counts enable row level security;
revoke all on table private.site_qualified_visit_counts from public, anon, authenticated;
grant all on table private.site_qualified_visit_counts to service_role;

create or replace function public.increment_site_qualified_visits()
returns void
language plpgsql
security definer
set search_path = ''
as $$
begin
  delete from private.site_qualified_visit_counts
  where visit_date < ((now() at time zone 'utc')::date - 760);

  insert into private.site_qualified_visit_counts as counts
    (visit_date, visit_count, updated_at)
  values
    ((now() at time zone 'utc')::date, 1, now())
  on conflict (visit_date)
  do update set
    visit_count = counts.visit_count + 1,
    updated_at = now();
end;
$$;

revoke all on function public.increment_site_qualified_visits() from public, anon, authenticated;
grant execute on function public.increment_site_qualified_visits() to service_role;
