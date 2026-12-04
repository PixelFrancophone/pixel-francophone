-- PixelFrancophone — salon de discussion en direct
-- À exécuter une seule fois dans Supabase > SQL Editor.

create table if not exists public.chat_messages (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references auth.users(id) on delete cascade,
  pseudo text not null check (char_length(pseudo) between 2 and 30),
  message text not null check (char_length(message) between 1 and 500),
  created_at timestamptz not null default now()
);

alter table public.chat_messages enable row level security;

drop policy if exists "Membres connectés lisent le chat" on public.chat_messages;
create policy "Membres connectés lisent le chat"
on public.chat_messages for select
to authenticated
using (true);

drop policy if exists "Membres envoient leurs propres messages" on public.chat_messages;
create policy "Membres envoient leurs propres messages"
on public.chat_messages for insert
to authenticated
with check (auth.uid() = user_id);

create index if not exists chat_messages_created_at_idx
on public.chat_messages (created_at desc);

-- Active les événements Realtime pour les nouveaux messages.
do $$
begin
  alter publication supabase_realtime add table public.chat_messages;
exception
  when duplicate_object then null;
  when undefined_object then
    raise notice 'Publication supabase_realtime absente : active Realtime pour chat_messages depuis le tableau de bord Supabase.';
end $$;
