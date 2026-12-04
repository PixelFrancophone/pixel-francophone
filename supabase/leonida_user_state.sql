-- Pixel Francophone — sauvegarde cloud de la carte Leonida
-- À exécuter une seule fois dans Supabase > SQL Editor.
-- Chaque membre ne peut lire et modifier que sa propre ligne.

create table if not exists public.leonida_user_state (
  user_id uuid primary key references auth.users(id) on delete cascade,
  progress jsonb not null default '{}'::jsonb,
  favorites jsonb not null default '{}'::jsonb,
  weapons jsonb not null default '{}'::jsonb,
  waink jsonb not null default '{}'::jsonb,
  updated_at timestamptz not null default now()
);

alter table public.leonida_user_state enable row level security;

drop policy if exists "Membres lisent leur progression Leonida" on public.leonida_user_state;
create policy "Membres lisent leur progression Leonida"
on public.leonida_user_state for select
to authenticated
using (auth.uid() = user_id);

drop policy if exists "Membres créent leur progression Leonida" on public.leonida_user_state;
create policy "Membres créent leur progression Leonida"
on public.leonida_user_state for insert
to authenticated
with check (auth.uid() = user_id);

drop policy if exists "Membres modifient leur progression Leonida" on public.leonida_user_state;
create policy "Membres modifient leur progression Leonida"
on public.leonida_user_state for update
to authenticated
using (auth.uid() = user_id)
with check (auth.uid() = user_id);

create index if not exists leonida_user_state_updated_at_idx
on public.leonida_user_state (updated_at desc);
