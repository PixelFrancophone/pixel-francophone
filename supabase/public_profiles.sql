-- Pixel Francophone — profils publics de la communauté
-- À exécuter une seule fois dans Supabase > SQL Editor.
-- Seuls le pseudo, l'avatar et les dates publiques sont exposés. Aucun e-mail.

create table if not exists public.public_profiles (
  user_id uuid primary key references auth.users(id) on delete cascade,
  pseudo text not null check (char_length(pseudo) between 2 and 30),
  avatar_url text,
  obtained_count integer not null default 0 check (obtained_count >= 0),
  favorites_count integer not null default 0 check (favorites_count >= 0),
  completion_percent integer not null default 0 check (completion_percent between 0 and 100),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

alter table public.public_profiles
  add column if not exists obtained_count integer not null default 0,
  add column if not exists favorites_count integer not null default 0,
  add column if not exists completion_percent integer not null default 0;

alter table public.public_profiles enable row level security;

drop policy if exists "Profils publics consultables" on public.public_profiles;
create policy "Profils publics consultables"
on public.public_profiles for select
to anon, authenticated
using (true);

drop policy if exists "Membres créent leur profil" on public.public_profiles;
create policy "Membres créent leur profil"
on public.public_profiles for insert
to authenticated
with check (auth.uid() = user_id);

drop policy if exists "Membres modifient leur profil" on public.public_profiles;
create policy "Membres modifient leur profil"
on public.public_profiles for update
to authenticated
using (auth.uid() = user_id)
with check (auth.uid() = user_id);

-- Retirer les privilèges automatiques éventuels, puis appliquer le moindre privilège.
revoke all privileges on table public.public_profiles from anon, authenticated;
grant select on public.public_profiles to anon, authenticated;
grant insert, update on public.public_profiles to authenticated;

-- Abonnements publics entre membres PIXEL
create table if not exists public.profile_follows (
  follower_id uuid not null references auth.users(id) on delete cascade,
  followed_id uuid not null references public.public_profiles(user_id) on delete cascade,
  created_at timestamptz not null default now(),
  primary key (follower_id, followed_id),
  constraint profile_follows_no_self_follow check (follower_id <> followed_id)
);
create index if not exists profile_follows_followed_idx
  on public.profile_follows (followed_id, created_at desc);
alter table public.profile_follows enable row level security;
drop policy if exists "Abonnements visibles publiquement" on public.profile_follows;
create policy "Abonnements visibles publiquement"
on public.profile_follows for select to anon, authenticated using (true);
drop policy if exists "Membres suivent en leur nom" on public.profile_follows;
create policy "Membres suivent en leur nom"
on public.profile_follows for insert to authenticated
with check (auth.uid() = follower_id and follower_id <> followed_id);
drop policy if exists "Membres retirent leurs abonnements" on public.profile_follows;
create policy "Membres retirent leurs abonnements"
on public.profile_follows for delete to authenticated
using (auth.uid() = follower_id);
revoke all privileges on table public.profile_follows from anon, authenticated;
grant select on public.profile_follows to anon, authenticated;
grant insert, delete on public.profile_follows to authenticated;


-- Fil d’activité communautaire (publication sur consentement explicite)
alter table public.public_profiles
  add column if not exists share_activity boolean not null default false;

create table if not exists public.profile_activity (
  id bigint generated always as identity primary key,
  user_id uuid not null references public.public_profiles(user_id) on delete cascade,
  event_type text not null default 'location_obtained' check (event_type = 'location_obtained'),
  record_name text not null check (char_length(record_name) between 1 and 120),
  category text not null default 'Repère' check (char_length(category) between 1 and 40),
  created_at timestamptz not null default now()
);
create index if not exists profile_activity_user_created_idx
  on public.profile_activity (user_id, created_at desc);
alter table public.profile_activity enable row level security;
drop policy if exists "Activité partagée visible" on public.profile_activity;
create policy "Activité visible aux abonnés"
on public.profile_activity for select to authenticated
using (
  auth.uid() is not null
  and exists (
    select 1
    from public.profile_follows f
    join public.public_profiles p on p.user_id = profile_activity.user_id
    where f.follower_id = auth.uid()
      and f.followed_id = profile_activity.user_id
      and p.share_activity = true
  )
);
drop policy if exists "Membre publie sa propre activité" on public.profile_activity;
create policy "Membre publie sa propre activité"
on public.profile_activity for insert to authenticated
with check (
  auth.uid() = user_id
  and exists (
    select 1 from public.public_profiles p
    where p.user_id = profile_activity.user_id and p.share_activity = true
  )
);
revoke all privileges on table public.profile_activity from anon, authenticated;
grant select on public.profile_activity to anon, authenticated;
grant insert on public.profile_activity to authenticated;

drop policy if exists "Membre efface sa propre activité" on public.profile_activity;
create policy "Membre efface sa propre activité"
on public.profile_activity for delete to authenticated
using (auth.uid() = user_id);
grant delete on public.profile_activity to authenticated;
