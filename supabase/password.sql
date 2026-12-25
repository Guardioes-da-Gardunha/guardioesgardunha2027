-- Guardiões da Gardunha — password por atleta (substitui o PIN de 5 algarismos)
-- Cola no SQL Editor do Supabase e carrega em Run. Pode correr-se mais de uma vez.
-- Quem ainda tem PIN entra com ele até 31 de janeiro de 2027; a app pede-lhe que escolha uma password.

create schema if not exists extensions;
create extension if not exists pgcrypto with schema extensions;

alter table public.member_pins alter column pin_hash drop not null;
alter table public.member_pins add column if not exists pass_hash text;
alter table public.member_pins add column if not exists temp boolean not null default false;   -- password dada pela organização: tem de ser trocada

-- O PIN serve até ao fim do dia 31 de janeiro de 2027 (hora de Lisboa). Para mudar a data, muda aqui e volta a correr.
create or replace function public._pin_acabou() returns boolean
language sql stable as $$ select now() >= timestamp '2027-02-01 00:00' at time zone 'Europe/Lisbon'; $$;

-- Regras (as mesmas que a app mostra): 10 a 128 caracteres, maiúsculas, minúsculas e números, sem o nome nem palavras óbvias
create or replace function public._pass_ok(m uuid, p text) returns boolean
language sql stable security definer set search_path = public as $$
  select coalesce(char_length(p) between 10 and 128 and p <> lower(p) and p <> upper(p) and p ~ '[0-9]'
    and lower(p) !~ '(password|palavrapasse|gardunha|guardi|qwerty|abcdef|12345|54321|11111|00000)'
    and not exists (
      select 1 from public.docs d, regexp_split_to_table(lower(coalesce(d.data->>'nome', '')), '\s+') w
      where not d.deleted and ((d.col = 'athletes' and d.data->>'uid' = m::text) or (d.col = 'regs' and d.id = m::text))
        and char_length(w) >= 4 and position(w in lower(p)) > 0), false);
$$;

-- bcrypt com sal próprio de cada um (o sha256 antes evita o limite de 72 bytes do bcrypt)
create or replace function public._pass_hash(p text) returns text
language sql volatile set search_path = public, extensions as $$ select crypt(encode(sha256(convert_to(p, 'UTF8')), 'hex'), gen_salt('bf', 10)); $$;

-- Confere o que foi escrito: 'password' · 'temp' · 'pin' · null (errado)
create or replace function public._pass_check(m uuid, p text) returns text
language plpgsql stable security definer set search_path = public, extensions as $$
declare r public.member_pins;
begin
  select * into r from public.member_pins where member = m;
  if not found or p is null then return null; end if;
  if r.pass_hash is not null then
    if crypt(encode(sha256(convert_to(p, 'UTF8')), 'hex'), r.pass_hash) = r.pass_hash then return case when r.temp then 'temp' else 'password' end; end if;
    return null;
  end if;
  if r.pin_hash = public._pin_hash(m, p) then return 'pin'; end if;
  return null;
end $$;

-- Entrar com o nome (id) + password, ou PIN enquanto houver. Máx. 5 erros por atleta em cada hora.
create or replace function public.login_password(p_aid text, p_pass text) returns json
language plpgsql security definer set search_path = public as $$
declare m uuid := public._athlete_member(p_aid); k text := 'pin:' || coalesce(p_aid, ''); r text;
begin
  if auth.uid() is null then raise exception 'sem_sessao' using errcode = '28000'; end if;
  perform pg_advisory_xact_lock(hashtext(k));
  delete from public.attempts where at < now() - interval '1 day';
  if (select count(*) from public.attempts where kind = k and at > now() - interval '1 hour') >= 5 then
    raise exception 'demasiadas_tentativas' using errcode = '54000';
  end if;
  if m is not null then r := public._pass_check(m, p_pass); end if;
  if r = 'pin' and public._pin_acabou() then r := null; end if;
  if r is null then
    insert into public.attempts(auth_uid, kind) values (auth.uid(), k);   -- (sem erro, para a tentativa ficar registada)
    return null;
  end if;
  delete from public.attempts where kind = k;
  insert into public.sessions(auth_uid, member) values (auth.uid(), m)
    on conflict (auth_uid) do update set member = excluded.member, created_at = now();
  return json_build_object('member', m, 'kind', r);
end $$;

-- O que tem o atleta deste aparelho: 'password' · 'temp' · 'pin' · 'none'
create or replace function public.pass_state() returns text
language sql stable security definer set search_path = public as $$
  select coalesce((select case when p.pass_hash is null then 'pin' when p.temp then 'temp' else 'password' end
    from public.member_pins p where p.member = public.current_member()), 'none');
$$;

-- Escolher ou mudar a password. Devolve 'ok' ou 'errada' (a atual não confere). Os outros aparelhos têm de voltar a entrar.
create or replace function public.set_password(p_current text, p_new text) returns text
language plpgsql security definer set search_path = public as $$
declare m uuid := public.current_member(); a text; k text;
begin
  if auth.uid() is null or m is null then raise exception 'sem_sessao' using errcode = '28000'; end if;
  select d.id into a from public.docs d where d.col = 'athletes' and not d.deleted and d.data->>'uid' = m::text limit 1;
  if a is null and not exists (select 1 from public.docs where col = 'regs' and id = m::text and not deleted) then
    raise exception 'sem_inscricao' using errcode = '42501';
  end if;
  if not public._pass_ok(m, p_new) then raise exception 'password_fraca' using errcode = '22023'; end if;
  -- quem já é atleta e já tem PIN ou password tem de provar que os sabe
  if a is not null and exists (select 1 from public.member_pins where member = m) then
    k := 'pin:' || a;
    perform pg_advisory_xact_lock(hashtext(k));
    if (select count(*) from public.attempts where kind = k and at > now() - interval '1 hour') >= 5 then
      raise exception 'demasiadas_tentativas' using errcode = '54000';
    end if;
    if public._pass_check(m, p_current) is null then
      insert into public.attempts(auth_uid, kind) values (auth.uid(), k);
      return 'errada';
    end if;
    if p_current = p_new then raise exception 'password_igual' using errcode = '22023'; end if;
    delete from public.attempts where kind = k;
  end if;
  insert into public.member_pins(member, pin_hash, pass_hash, temp) values (m, null, public._pass_hash(p_new), false)
    on conflict (member) do update set pin_hash = null, pass_hash = excluded.pass_hash, temp = false, updated_at = now();
  delete from public.sessions where member = m and auth_uid <> auth.uid();
  return 'ok';
end $$;

-- A organização dá uma password temporária a quem se esqueceu; o atleta é obrigado a trocá-la quando entra
create or replace function public.admin_set_password(p_member uuid, p_pass text) returns boolean
language plpgsql security definer set search_path = public as $$
begin
  if not public.is_admin() then raise exception 'sem_permissao' using errcode = '42501'; end if;
  if not public._pass_ok(p_member, p_pass) then raise exception 'password_fraca' using errcode = '22023'; end if;
  insert into public.member_pins(member, pin_hash, pass_hash, temp) values (p_member, null, public._pass_hash(p_pass), true)
    on conflict (member) do update set pin_hash = null, pass_hash = excluded.pass_hash, temp = true, updated_at = now();
  delete from public.sessions where member = p_member and auth_uid <> auth.uid();
  delete from public.attempts where kind in (select 'pin:' || d.id from public.docs d where d.col = 'athletes' and d.data->>'uid' = p_member::text);
  return true;
end $$;

-- As funções antigas do PIN continuam a servir versões da app ainda por atualizar, mas nunca passam por cima de uma password
create or replace function public.pin_login(p_aid text, p_pin text) returns uuid
language sql security definer set search_path = public as $$ select (public.login_password(p_aid, p_pin)->>'member')::uuid; $$;

create or replace function public.set_pin(p_pin text) returns boolean
language plpgsql security definer set search_path = public as $$
declare m uuid := public.current_member();
begin
  if m is null then raise exception 'sem_sessao' using errcode = '28000'; end if;
  if exists (select 1 from public.member_pins where member = m and pass_hash is not null) or public._pin_acabou() then raise exception 'usa_password' using errcode = '42501'; end if;
  if coalesce(p_pin, '') !~ '^[0-9]{5}$' then raise exception 'pin_invalido' using errcode = '22023'; end if;
  if not exists (select 1 from public.docs where col = 'regs' and id = m::text and not deleted)
     and not exists (select 1 from public.docs where col = 'athletes' and not deleted and data->>'uid' = m::text) then
    raise exception 'sem_inscricao' using errcode = '42501';
  end if;
  insert into public.member_pins(member, pin_hash) values (m, public._pin_hash(m, p_pin))
    on conflict (member) do update set pin_hash = excluded.pin_hash, updated_at = now();
  return true;
end $$;

create or replace function public.admin_set_pin(p_member uuid, p_pin text) returns boolean
language plpgsql security definer set search_path = public as $$
begin
  if not public.is_admin() then raise exception 'sem_permissao' using errcode = '42501'; end if;
  raise exception 'usa_password' using errcode = '42501';   -- a organização passa a dar passwords temporárias
end $$;

revoke all on function public._pass_ok(uuid, text), public._pass_hash(text), public._pass_check(uuid, text), public._pin_hash(uuid, text) from public, anon, authenticated;
revoke all on function public.login_password(text, text), public.pass_state(), public.set_password(text, text), public.admin_set_password(uuid, text) from public, anon;
grant execute on function public.login_password(text, text), public.pass_state(), public.set_password(text, text), public.admin_set_password(uuid, text) to authenticated;

notify pgrst, 'reload schema';

-- Confirma: deve dizer «Password pronta»
select 'Password pronta' as estado, count(*) filter (where pass_hash is null) as ainda_com_pin, count(*) filter (where pass_hash is not null) as com_password from public.member_pins;
