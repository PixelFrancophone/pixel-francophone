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
-- Le propriétaire d'un profil peut aussi retirer un abonné indésirable.
drop policy if exists "Membres retirent leurs abonnés" on public.profile_follows;
create policy "Membres retirent leurs abonnés"
on public.profile_follows for delete to authenticated
using ((select auth.uid()) = followed_id);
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


-- Notifications communautaires automatiques
-- Les notifications de suivi et de découverte sont créées côté base,
-- sans droit d'insertion direct accordé au navigateur.
alter table public.notifications
  add column if not exists notification_type text not null default 'comment',
  add column if not exists activity_id bigint references public.profile_activity(id) on delete set null;
alter table public.notifications
  drop constraint if exists notifications_notification_type_check;
alter table public.notifications
  add constraint notifications_notification_type_check
  check (notification_type in ('comment', 'new_follower', 'new_discovery'));
create index if not exists notifications_recipient_created_idx
  on public.notifications (recipient_id, created_at desc);

create schema if not exists private;
revoke all on schema private from public, anon, authenticated;

create or replace function private.notify_new_follower()
returns trigger language plpgsql security definer
set search_path = pg_catalog, public
as $$
declare actor_pseudo text;
begin
  select pseudo into actor_pseudo from public.public_profiles where user_id = new.follower_id;
  insert into public.notifications
    (recipient_id, actor_id, comment_id, article_slug, message, notification_type)
  values
    (new.followed_id, new.follower_id, null, '', coalesce(actor_pseudo, 'Un membre PIXEL') || ' a commencé à te suivre.', 'new_follower');
  return new;
end;
$$;

create or replace function private.notify_new_discovery()
returns trigger language plpgsql security definer
set search_path = pg_catalog, public
as $$
declare actor_pseudo text;
begin
  select pseudo into actor_pseudo
  from public.public_profiles
  where user_id = new.user_id and share_activity = true;
  if actor_pseudo is null then return new; end if;
  insert into public.notifications
    (recipient_id, actor_id, comment_id, article_slug, message, notification_type, activity_id)
  select f.follower_id, new.user_id, null, '',
    actor_pseudo || ' vient de découvrir : ' || new.record_name,
    'new_discovery', new.id
  from public.profile_follows f
  where f.followed_id = new.user_id and f.follower_id <> new.user_id;
  return new;
end;
$$;

revoke all on function private.notify_new_follower() from public, anon, authenticated;
revoke all on function private.notify_new_discovery() from public, anon, authenticated;

drop trigger if exists profile_follow_notification on public.profile_follows;
create trigger profile_follow_notification after insert on public.profile_follows
for each row execute function private.notify_new_follower();
drop trigger if exists profile_activity_notification on public.profile_activity;
create trigger profile_activity_notification after insert on public.profile_activity
for each row execute function private.notify_new_discovery();


-- Blocage entre membres : un blocage est privé et empêche tout suivi mutuel.
create table if not exists public.profile_blocks (
  blocker_id uuid not null references auth.users(id) on delete cascade,
  blocked_id uuid not null references auth.users(id) on delete cascade,
  created_at timestamptz not null default now(),
  primary key (blocker_id, blocked_id),
  constraint profile_blocks_no_self_block check (blocker_id <> blocked_id)
);
create index if not exists profile_blocks_blocked_idx on public.profile_blocks (blocked_id, blocker_id);
alter table public.profile_blocks enable row level security;
drop policy if exists "Membres consultent leurs blocages" on public.profile_blocks;
create policy "Membres consultent leurs blocages" on public.profile_blocks for select to authenticated using ((select auth.uid()) = blocker_id);
drop policy if exists "Membres bloquent en leur nom" on public.profile_blocks;
create policy "Membres bloquent en leur nom" on public.profile_blocks for insert to authenticated with check ((select auth.uid()) = blocker_id and blocker_id <> blocked_id);
drop policy if exists "Membres débloquent en leur nom" on public.profile_blocks;
create policy "Membres débloquent en leur nom" on public.profile_blocks for delete to authenticated using ((select auth.uid()) = blocker_id);
revoke all privileges on table public.profile_blocks from anon, authenticated;
grant select, insert, delete on public.profile_blocks to authenticated;

-- Fonction privée consultée par la politique d'insertion des abonnements.
create or replace function private.is_profile_blocked(first_user uuid, second_user uuid)
returns boolean language sql stable security definer set search_path = pg_catalog, public
as $$
 select exists (select 1 from public.profile_blocks b
 where (b.blocker_id=first_user and b.blocked_id=second_user)
    or (b.blocker_id=second_user and b.blocked_id=first_user));
$$;
revoke all on function private.is_profile_blocked(uuid,uuid) from public, anon, authenticated;
grant usage on schema private to authenticated;
grant execute on function private.is_profile_blocked(uuid,uuid) to authenticated;

drop policy if exists "Membres suivent en leur nom" on public.profile_follows;
create policy "Membres suivent en leur nom" on public.profile_follows for insert to authenticated
with check ((select auth.uid())=follower_id and follower_id<>followed_id and not private.is_profile_blocked(follower_id,followed_id));

-- Un blocage supprime automatiquement les abonnements dans les deux sens.
create or replace function private.remove_blocked_follows()
returns trigger language plpgsql security definer set search_path = pg_catalog, public
as $$
begin
 delete from public.profile_follows
 where (follower_id=new.blocker_id and followed_id=new.blocked_id)
    or (follower_id=new.blocked_id and followed_id=new.blocker_id);
 return new;
end;
$$;
revoke all on function private.remove_blocked_follows() from public, anon, authenticated;
drop trigger if exists profile_block_cleanup_follows on public.profile_blocks;
create trigger profile_block_cleanup_follows after insert on public.profile_blocks
for each row execute function private.remove_blocked_follows();
