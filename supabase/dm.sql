-- Guardiões da Gardunha — mensagens entre atletas
-- Cola no SQL Editor do Supabase e carrega em Run. Pode correr-se mais de uma vez.
-- Pré-requisitos já corridos: schema.sql, cega.sql, reacoes.sql, avisos.sql, mensagens.sql.
--
-- Duas coleções novas:
--   dm      id = '<quem escreve>_<para quem>' → {m:[{id,b,at}]}   só QUEM ESCREVE grava; só os DOIS leem.
--                                                  A organização NÃO lê estas conversas.
--   dmseen  id = membro → {<outro membro>: até quando li}         só o próprio lê e grava.

-- O id de uma conversa junta dois identificadores (36+1+36 = 73): sobe o limite de 64 para 80.
alter table public.docs drop constraint if exists docs_id_len;
alter table public.docs add constraint docs_id_len check (char_length(id) between 1 and 80);

alter table public.docs drop constraint if exists docs_col_ok;
alter table public.docs add constraint docs_col_ok
  check (col in ('segments','athletes','config','review','manual','claims','efforts','regs','private','reacts','comments','inbox','replies','dm','dmseen'));

drop policy if exists docs_read   on public.docs;
drop policy if exists docs_insert on public.docs;
drop policy if exists docs_update on public.docs;

create policy docs_read on public.docs for select to anon, authenticated using (
  (public.is_admin() and col not in ('dm','dmseen'))
  or col in ('segments','athletes','config','claims','comments')
  or (col in ('efforts','reacts') and (not public.blind_on() or id = public.current_member()::text))
  or (col in ('manual','review') and not public.blind_on())
  or (col in ('regs','replies','dmseen') and id = public.current_member()::text)
  or (col = 'inbox' and (id = public.current_member()::text or id = 'all'))
  or (col = 'dm' and (split_part(id, '_', 1) = public.current_member()::text or split_part(id, '_', 2) = public.current_member()::text))
);
create policy docs_insert on public.docs for insert to authenticated with check (
  (public.is_admin() and col not in ('dm','dmseen'))
  or (col in ('claims','efforts','regs','reacts','comments','replies','dmseen') and id = public.current_member()::text)
  or (col = 'dm' and split_part(id, '_', 1) = public.current_member()::text and split_part(id, '_', 2) <> public.current_member()::text and length(split_part(id, '_', 2)) > 0)
);
create policy docs_update on public.docs for update to authenticated
  using      ((public.is_admin() and col not in ('dm','dmseen')) or (col in ('claims','efforts','regs','reacts','comments','replies','dmseen') and id = public.current_member()::text) or (col = 'dm' and split_part(id, '_', 1) = public.current_member()::text))
  with check ((public.is_admin() and col not in ('dm','dmseen')) or (col in ('claims','efforts','regs','reacts','comments','replies','dmseen') and id = public.current_member()::text) or (col = 'dm' and split_part(id, '_', 1) = public.current_member()::text and split_part(id, '_', 2) <> public.current_member()::text));

-- Limite de tamanho: um documento destas coleções não passa de ~100 KB (evita abusos).
create or replace function public._limite_docs() returns trigger
language plpgsql as $$
begin
  if new.col in ('comments','replies','dm','dmseen') and pg_column_size(new.data) > 100000 then
    raise exception 'documento_demasiado_grande' using errcode = '54000';
  end if;
  return new;
end $$;
