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
