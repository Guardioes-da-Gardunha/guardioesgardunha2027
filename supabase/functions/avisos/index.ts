// Guardiões da Gardunha — Edge Function "avisos" (notificações no telemóvel)
// Supabase → Edge Functions → Deploy a new function → Via Editor → nome: avisos → cola este ficheiro → Deploy.
// Não precisa de segredos: o Supabase já dá SUPABASE_URL, SUPABASE_ANON_KEY e SUPABASE_SERVICE_ROLE_KEY,
// e as chaves dos avisos (VAPID) são criadas e guardadas na base de dados na primeira vez.
//
// Pedidos aceites (POST, JSON):
//   {type:'scan'}                    → procura bordões e lideranças do mês que mudaram de mãos e avisa quem os perdeu
//   {type:'podium'}                  → avisa quem ficou no pódio do mês anterior (corre no dia 1 de cada mês)
//   {type:'broadcast', title, body}  → aviso da organização a todos (só organizador)
//   {type:'direct', to, title, body} → mensagem da organização a UM atleta (to = membro) ou a todos (to = 'all'); fica na caixa de entrada e vai ao telemóvel (só organizador)
//   {type:'reply'}                   → o atleta acabou de responder à organização: avisa os organizadores (texto lido da base de dados)
//   {type:'comment', key}            → o atleta acabou de comentar uma atividade: avisa o dono da atividade (texto lido da base de dados)
//   {type:'key'}                     → chave pública para o telemóvel se inscrever
//   {type:'test'}                    → aviso de teste para o próprio aparelho
import webpush from 'npm:web-push@3.6.7';

const URL_ = Deno.env.get('SUPABASE_URL')!;
const SRV = Deno.env.get('SUPABASE_SERVICE_ROLE_KEY')!;
const ANON = Deno.env.get('SUPABASE_ANON_KEY')!;
const SITE = 'https://guardioes-da-gardunha.github.io/guardioesgardunha2027/';
const CORS = { 'Access-Control-Allow-Origin': '*', 'Access-Control-Allow-Headers': 'authorization, apikey, content-type, x-user-token', 'Access-Control-Allow-Methods': 'POST, OPTIONS' };
const MESES = ['janeiro', 'fevereiro', 'março', 'abril', 'maio', 'junho', 'julho', 'agosto', 'setembro', 'outubro', 'novembro', 'dezembro'];

// ───────── base de dados (REST, com a chave de serviço) ─────────
async function rest(method: string, path: string, body?: unknown, extra: Record<string, string> = {}) {
  const r = await fetch(`${URL_}/rest/v1/${path}`, {
    method, headers: { apikey: SRV, Authorization: `Bearer ${SRV}`, 'Content-Type': 'application/json', ...extra },
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  const t = await r.text();
  if (!r.ok) throw new Error(`${method} ${path}: ${r.status} ${t}`);
  return t ? JSON.parse(t) : null;
}
async function userRpc(name: string, auth: string) {
  const r = await fetch(`${URL_}/rest/v1/rpc/${name}`, { method: 'POST', headers: { apikey: ANON, Authorization: auth, 'Content-Type': 'application/json' }, body: '{}' });
  return r.ok ? r.json() : null;
}

// ───────── chaves VAPID (criadas uma vez, guardadas em public.secrets) ─────────
async function keys() {
  const rows = await rest('GET', 'secrets?select=k,v&k=in.(vapid_public,vapid_private)');
  const m: Record<string, string> = {}; for (const x of rows) m[x.k] = x.v;
  if (m.vapid_public && m.vapid_private) return { pub: m.vapid_public, priv: m.vapid_private };
  const k = webpush.generateVAPIDKeys();
  await rest('POST', 'secrets', [{ k: 'vapid_public', v: k.publicKey }, { k: 'vapid_private', v: k.privateKey }], { Prefer: 'resolution=merge-duplicates' });
  return { pub: k.publicKey, priv: k.privateKey };
}

// ───────── enviar ─────────
type Msg = { title: string; body: string; url?: string; tag?: string };
async function send(members: string[] | null, msg: Msg) {
  const k = await keys();
  webpush.setVapidDetails(SITE, k.pub, k.priv);
  const q = members ? `push_subs?select=*&member=in.(${members.map(encodeURIComponent).join(',')})` : 'push_subs?select=*';
  if (members && !members.length) return 0;
  const subs = await rest('GET', q);
  let n = 0;
  for (const s of subs) {
    try {
      await webpush.sendNotification({ endpoint: s.endpoint, keys: { p256dh: s.p256dh, auth: s.auth } }, JSON.stringify({ url: SITE, ...msg }), { TTL: 86400 });
      n++;
    } catch (e) {
      const code = (e as { statusCode?: number }).statusCode;
      if (code === 404 || code === 410) await rest('DELETE', `push_subs?endpoint=eq.${encodeURIComponent(s.endpoint)}`);
    }
  }
  return n;
}

// ───────── dados da época (mesma lógica da página) ─────────
type Doc = { col: string; id: string; data: Record<string, any> };
async function load() {
  const docs: Doc[] = await rest('GET', 'docs?select=col,id,data&deleted=eq.false&col=in.(segments,athletes,claims,efforts,manual,review,config)');
  const by = (c: string) => docs.filter(d => d.col === c);
  const cfg = (docs.find(d => d.col === 'config' && d.id === 'main') || { data: {} as Record<string, any> }).data;
  const rv = (docs.find(d => d.col === 'review' && d.id === 'main') || { data: {} as Record<string, any> }).data;
  const segs = by('segments').map(d => d.data);
  const ath = by('athletes').map(d => ({ id: d.id, ...d.data }));
  const claims: Record<string, any> = {}; for (const d of by('claims')) claims[d.id] = d.data;
  const eff: Record<string, any> = {}; for (const d of by('efforts')) eff[d.id] = d.data;
  const man: Record<string, any> = {}; for (const d of by('manual')) man[d.id] = d.data;
  const ok = rv.ok || {}, no = rv.no || {};
  const owner = (a: any): string | null => {
    if (a.uid) return a.uid;
    let best: { uid: string; at: number } | null = null;
    for (const [uid, c] of Object.entries(claims)) { if (c.aid !== a.id || (a.block || []).includes(uid)) continue; if (!best || c.at < best.at) best = { uid, at: c.at }; }
    return best ? best.uid : null;
  };
  const from = Date.parse(cfg.from + 'T00:00:00') / 1000, to = Date.parse(cfg.to + 'T23:59:59') / 1000;
  const inPeriod = (st: number) => !cfg.periodOn || ((!isFinite(from) || st >= from) && (!isFinite(to) || st <= to));
  const mod = cfg.mod && cfg.mod !== 'all' ? cfg.mod : null;
  // tentativas válidas: [{a, s, t, st}]
  const att: { a: string; s: number; t: number; st: number }[] = [];
  const own: Record<string, string | null> = {};
  for (const a of ath) {
    const uid = owner(a); own[a.id] = uid;
    const srcs: [string, any][] = [];
    if (uid && eff[uid]) srcs.push(['u:' + uid, eff[uid]]);
    if (man[a.id]) srcs.push(['m:' + a.id, man[a.id]]);
    for (const [src, doc] of srcs) for (const [sn, arr] of Object.entries(doc.h || {})) for (const x of (arr as any[]) || []) {
      const key = src + '|' + sn + '|' + x.st;
      if (no[key] || !inPeriod(x.st)) continue;
      if (x.fl && !ok[key]) continue;
      if (mod && x.mod !== mod) continue;
      att.push({ a: a.id, s: +sn, t: x.t, st: x.st });
    }
  }
  const athBy: Record<string, any> = {}; for (const a of ath) athBy[a.id] = a;
  const grp = (aid: string) => cfg.podiumBy === 'todos' ? 'T' : ((athBy[aid] && athBy[aid].g) || 'M');
  const segName = (n: number) => { const s = segs.find((x: any) => x.n === n); return s && s.nome ? `${s.nome}` : `Caminho ${n}`; };
  const nome = (aid: string) => (athBy[aid] && athBy[aid].nome) || 'Alguém';
  return { cfg, att, own, grp, segName, nome };
}
const monthOf = (st: number) => {
  const p = new Intl.DateTimeFormat('en-CA', { timeZone: 'Europe/Lisbon', year: 'numeric', month: '2-digit' }).formatToParts(new Date(st * 1000));
  return p.find(x => x.type === 'year')!.value + '-' + p.find(x => x.type === 'month')!.value;
};
// melhor tempo de cada atleta, por caminho e grupo (género), ordenado
function ranking(att: { a: string; s: number; t: number; st: number }[], grp: (a: string) => string) {
  const best: Record<string, { a: string; t: number; st: number }> = {};
  for (const x of att) { const k = `${x.s}|${grp(x.a)}|${x.a}`; const b = best[k]; if (!b || x.t < b.t || (x.t === b.t && x.st < b.st)) best[k] = x; }
  const out: Record<string, { a: string; t: number; st: number }[]> = {};
  for (const [k, v] of Object.entries(best)) { const [s, g] = k.split('|'); (out[`${s}|${g}`] = out[`${s}|${g}`] || []).push(v); }
  for (const v of Object.values(out)) v.sort((x, y) => x.t - y.t || x.st - y.st);
  return out;
}
const fmt = (s: number) => { s = Math.round(s); const h = Math.floor(s / 3600), m = Math.floor((s % 3600) / 60), x = s % 60; return (h ? h + ':' + String(m).padStart(2, '0') : String(m)) + ':' + String(x).padStart(2, '0'); };

// ───────── estado (último dono conhecido de cada bordão e liderança) ─────────
async function getState(k: string) { const r = await rest('GET', `push_state?select=v,updated_at&k=eq.${k}`); return r[0] || null; }
// grava só se ninguém o mudou entretanto (evita avisos repetidos quando chegam vários pedidos ao mesmo tempo)
async function putState(k: string, v: unknown, prev: { updated_at: string } | null) {
  if (!prev) { try { await rest('POST', 'push_state', { k, v }); return true; } catch { return false; } }
  const r = await rest('PATCH', `push_state?k=eq.${k}&updated_at=eq.${encodeURIComponent(prev.updated_at)}`, { v, updated_at: new Date().toISOString() }, { Prefer: 'return=representation' });
  return Array.isArray(r) && r.length === 1;
}

async function scan() {
  const D = await load();
  const nowM = monthOf(Date.now() / 1000);
  const season = ranking(D.att, D.grp), month = ranking(D.att.filter(x => monthOf(x.st) === nowM), D.grp);
  const cur = { season: {} as Record<string, string>, month: {} as Record<string, string>, mk: nowM };
  for (const [k, v] of Object.entries(season)) cur.season[k] = v[0].a;
  for (const [k, v] of Object.entries(month)) cur.month[k] = v[0].a;
  const prev = await getState('holders');
  if (!(await putState('holders', cur, prev))) return { skipped: 'concorrente' };
  if (!prev || D.cfg.hide) return { saved: true }; // primeira vez, ou Quinzena Cega: não se avisa ninguém
  const old = prev.v as typeof cur;
  const msgs: { aid: string; msg: Msg }[] = [];
  const done = new Set<string>();
  for (const [k, aid] of Object.entries(cur.season)) {
    const was = old.season && old.season[k];
    if (!was || was === aid) continue;
    const s = +k.split('|')[0], top = season[k][0];
    msgs.push({ aid: was, msg: { title: 'Roubaram-te o bordão', body: `${D.nome(aid)} fez ${fmt(top.t)} em ${D.segName(s)}. Vai buscá-lo.`, tag: 'bordao-' + k } });
    done.add(was + '|' + k);
  }
  if (old.mk === nowM) for (const [k, aid] of Object.entries(cur.month)) {
    const was = old.month && old.month[k];
    if (!was || was === aid || done.has(was + '|' + k)) continue;
    const s = +k.split('|')[0], top = month[k][0];
    msgs.push({ aid: was, msg: { title: 'Perdeste a liderança do mês', body: `${D.nome(aid)} fez ${fmt(top.t)} em ${D.segName(s)} e passou-te à frente.`, tag: 'mes-' + k } });
  }
  let sent = 0;
  for (const m of msgs) { const uid = D.own[m.aid]; if (uid) sent += await send([uid], m.msg); }
  return { avisos: msgs.length, enviados: sent };
}

async function podium() {
  const D = await load();
  const d = new Date(); const pm = new Date(Date.UTC(d.getUTCFullYear(), d.getUTCMonth(), 1) - 86400000);
  const mk = monthOf(pm.getTime() / 1000);
  const prev = await getState('podium');
  if (prev && prev.v === mk) return { skipped: 'já enviado' };
  if (!(await putState('podium', mk, prev))) return { skipped: 'concorrente' };
  const P = D.cfg.podium || [8, 5, 3];
  const rk = ranking(D.att.filter(x => monthOf(x.st) === mk), D.grp);
  const per: Record<string, string[]> = {};
  for (const [k, v] of Object.entries(rk)) v.slice(0, 3).forEach((x, i) => { (per[x.a] = per[x.a] || []).push(`${i + 1}.º em ${D.segName(+k.split('|')[0])} (+${P[i]})`); });
  const nomeMes = MESES[+mk.slice(5) - 1];
  let sent = 0;
  for (const [aid, l] of Object.entries(per)) {
    const uid = D.own[aid]; if (!uid) continue;
    const body = l.length === 1 ? `Ficaste em ${l[0]}.` : `${l.length} pódios: ${l.slice(0, 3).join(', ')}${l.length > 3 ? '…' : ''}`;
    sent += await send([uid], { title: `O mês de ${nomeMes} fechou`, body, tag: 'podio-' + mk });
  }
  return { mes: mk, atletas: Object.keys(per).length, enviados: sent };
}

// ───────── mensagens e comentários (guardados em public.docs) ─────────
const nid = () => Date.now().toString(36) + Math.random().toString(36).slice(2, 7);
const nowS = () => Math.floor(Date.now() / 1000);
async function getDoc(col: string, id: string) {
  const r = await rest('GET', `docs?select=data&col=eq.${col}&id=eq.${encodeURIComponent(id)}&deleted=eq.false`);
  return r && r[0] ? (r[0].data as Record<string, any>) : null;
}
async function putDoc(col: string, id: string, data: unknown) {
  await rest('POST', 'docs?on_conflict=col,id', [{ col, id, data, deleted: false }], { Prefer: 'resolution=merge-duplicates,return=minimal' });
}
// membros que são organizadores (o telemóvel de cada um está inscrito com o seu "membro")
async function adminMembers(): Promise<string[]> {
  const a = await rest('GET', 'admins?select=auth_uid'); if (!a.length) return [];
  const ss = await rest('GET', 'sessions?select=auth_uid,member');
  const map: Record<string, string> = {}; for (const x of ss) map[x.auth_uid] = x.member;
  return [...new Set<string>(a.map((x: any) => map[x.auth_uid] || x.auth_uid))];
}
// dono (membro) de um atleta: o definido pela organização, senão o primeiro pedido não bloqueado
async function ownerOfAthlete(aid: string): Promise<string | null> {
  const a = await getDoc('athletes', aid); if (!a) return null;
  if (a.uid) return a.uid;
  const cs = await rest('GET', `docs?select=id,data&col=eq.claims&deleted=eq.false&data->>aid=eq.${encodeURIComponent(aid)}`);
  let best: { uid: string; at: number } | null = null;
  for (const c of cs) { if ((a.block || []).includes(c.id)) continue; const at = +(c.data.at || 0); if (!best || at < best.at) best = { uid: c.id, at }; }
  return best ? best.uid : null;
}
const clip = (t: string, n: number) => { t = String(t || '').replace(/\s+/g, ' ').trim(); return t.length > n ? t.slice(0, n - 1) + '…' : t; };
// não deixa o mesmo aparelho disparar avisos em cadeia
async function cooldown(k: string, secs: number) {
  const prev = await getState(k); const now = Date.now();
  if (prev && now - Date.parse(prev.updated_at) < secs * 1000) return false;
  return await putState(k, now, prev);
}
async function direct(b: any) {
  const title = clip(b.title, 80) || 'Organização', body = String(b.body || '').trim().slice(0, 600);
  if (!body) throw new Error('falta a mensagem');
  const to = String(b.to || ''); if (!to) throw new Error('falta o destinatário');
  const id = to === 'all' ? 'all' : to;
  const cur = (await getDoc('inbox', id)) || { m: [] };
  const m = [...(cur.m || []), { id: nid(), t: title, b: body, at: nowS() }].slice(-100);
  await putDoc('inbox', id, Object.assign({}, cur, { m }));
  const msg: Msg = { title, body: clip(body, 160), tag: to === 'all' ? 'org' : 'org-' + to };
  return { enviados: await send(to === 'all' ? null : [to], msg) };
}
async function reply(member: string) {
  const d = await getDoc('replies', member); const last = d && (d.m || []).slice(-1)[0];
  if (!last || nowS() - last.at > 180) return { skipped: 'sem resposta nova' };
  if (!(await cooldown('reply-' + member, 10))) return { skipped: 'aguarda' };
  const ath = await rest('GET', `docs?select=data&col=eq.athletes&deleted=eq.false&data->>uid=eq.${member}`);
  let nome = ath[0] ? ath[0].data.nome : null;
  if (!nome) { const cs = await rest('GET', `docs?select=data&col=eq.claims&deleted=eq.false&id=eq.${member}`); const aid = cs[0] && cs[0].data.aid; const a = aid && await getDoc('athletes', aid); nome = a ? a.nome : 'Um atleta'; }
  const adm = (await adminMembers()).filter(x => x !== member);
  return { enviados: await send(adm, { title: `${nome} respondeu`, body: clip(last.b, 160), tag: 'resp-' + member }) };
}
async function dm(member: string, to: string) {
  if (!to || to === member) return { skipped: 'sem destinatário' };
  const d = await getDoc('dm', `${member}_${to}`); const last = d && (d.m || []).slice(-1)[0];
  if (!last || nowS() - last.at > 180) return { skipped: 'sem mensagem nova' };
  if (!(await cooldown('dm-' + member + '-' + to, 8))) return { skipped: 'aguarda' };
  const ca = await rest('GET', `docs?select=id,data&col=eq.claims&deleted=eq.false&id=eq.${member}`);
  const aid = ca[0] && ca[0].data.aid; const a = aid && await getDoc('athletes', aid);
  return { enviados: await send([to], { title: `${a ? a.nome : 'Um atleta'} escreveu-te`, body: clip(last.b, 160), tag: 'dm-' + member }) };
}
async function comment(member: string, key: string) {
  const d = await getDoc('comments', member); const e = d && d.c && d.c[key]; const last = e && (e.l || []).slice(-1)[0];
  if (!last || nowS() - last.at > 180 || !e.a) return { skipped: 'sem comentário novo' };
  if (!(await cooldown('comment-' + member, 8))) return { skipped: 'aguarda' };
  const owner = await ownerOfAthlete(e.a); if (!owner || owner === member) return { skipped: 'sem destinatário' };
  const ca = await rest('GET', `docs?select=id,data&col=eq.claims&deleted=eq.false&id=eq.${member}`);
  const aid = ca[0] && ca[0].data.aid; const a = aid && await getDoc('athletes', aid);
  const nome = a ? a.nome : 'Alguém';
  return { enviados: await send([owner], { title: `${nome} comentou a tua atividade`, body: clip(last.t, 160), tag: 'com-' + key.slice(-40) }) };
}

Deno.serve(async (req: Request) => {
  if (req.method === 'OPTIONS') return new Response('ok', { headers: CORS });
  try {
    const b = await req.json().catch(() => ({}));
    // a sessão do utilizador vem em x-user-token (assim o Authorization pode ser a chave anónima e passar sempre a verificação do Supabase)
    const ut = req.headers.get('x-user-token');
    const auth = ut ? 'Bearer ' + ut : (req.headers.get('Authorization') || '');
    let out: unknown;
    if (b.type === 'key') out = { key: (await keys()).pub };
    else if (b.type === 'scan') out = await scan();
    else if (b.type === 'podium') out = await podium();
    else if (b.type === 'broadcast') {
      const adm = await userRpc('is_admin', auth);
      if (adm !== true) return new Response(JSON.stringify({ error: 'só a organização' }), { status: 403, headers: { ...CORS, 'Content-Type': 'application/json' } });
      out = await direct({ ...b, to: 'all' }); // também fica na caixa de entrada de todos
    } else if (b.type === 'direct') {
      const adm = await userRpc('is_admin', auth);
      if (adm !== true) return new Response(JSON.stringify({ error: 'só a organização' }), { status: 403, headers: { ...CORS, 'Content-Type': 'application/json' } });
      out = await direct(b);
    } else if (b.type === 'reply' || b.type === 'comment') {
      const w = await userRpc('whoami', auth);
      if (!w || !w.member) throw new Error('sem sessão');
      out = b.type === 'reply' ? await reply(w.member) : await comment(w.member, String(b.key || ''));
    } else if (b.type === 'dm') {
      const w = await userRpc('whoami', auth);
      if (!w || !w.member) throw new Error('sem sessão');
      out = await dm(w.member, String(b.to || ''));
    } else if (b.type === 'test') {
      const w = await userRpc('whoami', auth);
      if (!w || !w.member) throw new Error('sem sessão');
      out = { enviados: await send([w.member], { title: 'Guardiões da Gardunha', body: 'As notificações estão ligadas. Quando te roubarem o bordão, ficas a saber.', tag: 'teste' }) };
    } else throw new Error('pedido desconhecido');
    return new Response(JSON.stringify(out), { headers: { ...CORS, 'Content-Type': 'application/json' } });
  } catch (e) {
    return new Response(JSON.stringify({ error: String((e as Error).message || e) }), { status: 400, headers: { ...CORS, 'Content-Type': 'application/json' } });
  }
});
