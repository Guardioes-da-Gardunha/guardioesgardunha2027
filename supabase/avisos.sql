-- Guardiões da Gardunha — Avisos (notificações no telemóvel)
-- Cola no SQL Editor do Supabase e carrega em Run. Pode correr-se mais de uma vez.
-- Antes disto, cria a Edge Function "avisos" (ver supabase/functions/avisos/index.ts e o README).
--
-- O que faz:
--  · guarda as subscrições de avisos de cada atleta (só o próprio as cria e apaga);
--  · sempre que entra ou muda um tempo, chama a função "avisos", que vê se algum bordão
--    ou liderança do mês mudou de mãos e avisa quem o perdeu;
--  · no dia 1 de cada mês, às 9h, chama a função para avisar quem ficou no pódio do mês anterior.

create extension if not exists pg_net;
create extension if not exists pg_cron;

-- ───────── subscrições ─────────
create table if not exists public.push_subs (
  endpoint   text primary key,
  member     uuid not null,
  p256dh     text not null,
  auth       text not null,
  created_at timestamptz not null default now()
);
create index if not exists push_subs_member on public.push_subs (member);
create table if not exists public.push_state (k text primary key, v jsonb not null, updated_at timestamptz not null default now());
alter table public.push_subs  enable row level security;
alter table public.push_state enable row level security;
-- (sem políticas = só as funções abaixo e a Edge Function lhes acedem)

create or replace function public.push_subscribe(p_endpoint text, p_p256dh text, p_auth text) returns boolean
language plpgsql security definer set search_path = public as $$
begin
  if auth.uid() is null then return false; end if;
  if char_length(p_endpoint) > 1000 or char_length(p_p256dh) > 200 or char_length(p_auth) > 100 then return false; end if;
  insert into public.push_subs (endpoint, member, p256dh, auth) values (p_endpoint, public.current_member(), p_p256dh, p_auth)
  on conflict (endpoint) do update set member = excluded.member, p256dh = excluded.p256dh, auth = excluded.auth;
  return true;
end $$;

create or replace function public.push_unsubscribe(p_endpoint text) returns void
language sql security definer set search_path = public as $$
  delete from public.push_subs where endpoint = p_endpoint and member = public.current_member();
$$;

create or replace function public.push_is_on(p_endpoint text) returns boolean
language sql stable security definer set search_path = public as $$
  select exists (select 1 from public.push_subs where endpoint = p_endpoint and member = public.current_member());
$$;

-- chave pública dos avisos (a privada nunca sai da base de dados; é criada pela Edge Function na primeira vez)
create or replace function public.push_public_key() returns text
language sql stable security definer set search_path = public as $$
  select v from public.secrets where k = 'vapid_public';
$$;

grant execute on function public.push_subscribe(text, text, text) to authenticated;
grant execute on function public.push_unsubscribe(text) to authenticated;
grant execute on function public.push_is_on(text) to authenticated;
grant execute on function public.push_public_key() to anon, authenticated;

-- ───────── chamar a Edge Function ─────────
create or replace function public._avisos_call(p_body jsonb) returns void
language plpgsql security definer set search_path = public as $$
begin
  perform net.http_post(
    url     := 'https://ghqmlghqpzhjhrqckrdz.supabase.co/functions/v1/dynamic-endpoint',
    headers := jsonb_build_object('Content-Type', 'application/json',
                 'Authorization', 'Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6ImdocW1sZ2hxcHpoamhycWNrcmR6Iiwicm9sZSI6ImFub24iLCJpYXQiOjE3OTE2NDk3NzAsImV4cCI6MjEwNzIyNTc3MH0.F-Mq8ocQGSoOgFtCaDw3Ih-Iu8gqDv034Eynmv4OZUU'),
    body    := p_body);
exception when others then null; -- um aviso que falha nunca pode impedir a gravação de um tempo
end $$;

-- sempre que mudam tempos, revisões ou a configuração, a função procura bordões que mudaram de mãos
create or replace function public._avisos_docs() returns trigger
language plpgsql security definer set search_path = public as $$
begin
  if new.col in ('efforts', 'manual', 'review', 'config', 'athletes', 'claims') then
    perform public._avisos_call(jsonb_build_object('type', 'scan'));
  end if;
  return null;
end $$;
drop trigger if exists avisos_docs on public.docs;
create trigger avisos_docs after insert or update on public.docs for each row execute function public._avisos_docs();

-- pódio do mês: dia 1, às 9h (hora de Lisboa ≈ 9h UTC no inverno)
do $$ begin
  perform cron.unschedule('avisos-podio') where exists (select 1 from cron.job where jobname = 'avisos-podio');
  perform cron.schedule('avisos-podio', '0 9 1 * *', $c$ select public._avisos_call('{"type":"podium"}'::jsonb) $c$);
end $$;
