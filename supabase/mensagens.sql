-- Guardiões da Gardunha — mensagens da organização e comentários nas atividades
-- Cola no SQL Editor do Supabase e carrega em Run. Pode correr-se mais de uma vez.
-- Pré-requisitos já corridos: schema.sql, cega.sql, reacoes.sql, avisos.sql.
--
-- Três coleções novas (cada documento tem um único "dono", para ninguém mexer no que é de outro):
--   comments  id = membro  → {c:{<atividade>:{a, l:[{id,t,at,ed?}]}}}   comentários que ESSE atleta escreveu
--                            Todos leem; cada um escreve (e edita/apaga) só o seu. A organização pode apagar.
--   inbox     id = membro  → {m:[{id,t,b,at}]}                       mensagens da organização para ESSE atleta
--             id = 'all'   → {m:[…]}                                      avisos da organização para todos
--                            Só a organização escreve (a função "avisos" é que grava); o atleta lê o seu e o 'all'.
--   replies   id = membro  → {m:[{id,b,at}], seen}                respostas desse atleta à organização
--                            Só esse atleta escreve; ele e a organização leem.
-- A regra da Quinzena Cega (cega.sql) mantém-se: os comentários NÃO são escondidos (não mostram tempos).

alter table public.docs drop constraint if exists docs_col_ok;
alter table public.docs add constraint docs_col_ok
  check (col in ('segments','athletes','config','review','manual','claims','efforts','regs','private','reacts','comments','inbox','replies'));

create or replace function public.blind_on() returns boolean
language sql stable security definer set search_path = public as $$
  select coalesce((select (data->>'hide')::boolean from public.docs where col = 'config' and id = 'main' and not deleted), false);
$$;
grant execute on function public.blind_on() to anon, authenticated;

drop policy if exists docs_read   on public.docs;
drop policy if exists docs_insert on public.docs;
drop policy if exists docs_update on public.docs;

create policy docs_read on public.docs for select to anon, authenticated using (
  public.is_admin()
  or col in ('segments','athletes','config','claims','comments')
  or (col in ('efforts','reacts') and (not public.blind_on() or id = public.current_member()::text))
  or (col in ('manual','review') and not public.blind_on())
  or (col in ('regs','replies') and id = public.current_member()::text)
  or (col = 'inbox' and (id = public.current_member()::text or id = 'all'))
);
create policy docs_insert on public.docs for insert to authenticated with check (
  public.is_admin()
  or (col in ('claims','efforts','regs','reacts','comments','replies') and id = public.current_member()::text)
);
create policy docs_update on public.docs for update to authenticated
  using      (public.is_admin() or (col in ('claims','efforts','regs','reacts','comments','replies') and id = public.current_member()::text))
  with check (public.is_admin() or (col in ('claims','efforts','regs','reacts','comments','replies') and id = public.current_member()::text));

-- Limite de tamanho: um documento de comentários ou respostas não passa de ~100 KB (evita abusos).
create or replace function public._limite_docs() returns trigger
language plpgsql as $$
begin
  if new.col in ('comments','replies') and pg_column_size(new.data) > 100000 then
    raise exception 'documento_demasiado_grande' using errcode = '54000';
  end if;
  return new;
end $$;
drop trigger if exists docs_limite on public.docs;
create trigger docs_limite before insert or update on public.docs for each row execute function public._limite_docs();
