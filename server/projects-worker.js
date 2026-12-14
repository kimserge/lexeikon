// LexEikôn — dictionary projects (accounts, projects, cards, publishing to GitHub).
// Bindings: D1 database as DB.
// Secrets (Settings → Variables and Secrets): GITHUB_TOKEN (fine-grained, Contents: read & write on kimserge/lexeikon),
//   e-mail: MAIL_SCRIPT_URL + MAIL_SECRET (Google Apps Script, see server/mail-apps-script.gs) or RESEND_API_KEY + MAIL_FROM,
//   ADMIN_EMAIL: administrator e-mail(s) and/or nickname(s), comma-separated (e.g. "kimserge" or "kimserge, me@unil.ch").
// ColLexEikôn (/col/*): access = administrators, nicknames in COL_USERS (optional, comma-separated), or users approved by an administrator (table col_access);
//   COL_GITHUB_TOKEN (optional) — token with Contents: read & write on kimserge/collexeikon; otherwise GITHUB_TOKEN must also cover kimserge/collexeikon.
// /priv/* (any signed-in user): dictionaries kept out of the public repository (ՆԲՀԼ), read from kimserge/collexeikon with the same token.
const ORIGINS = new Set(['https://kimserge.github.io']);
const REPO = 'kimserge/lexeikon', BRANCH = 'contrib', COLREPO = 'kimserge/collexeikon';
let ready = false, SYRLEM = null;

async function init(db) {
  if (ready) return;
  await db.batch([
    db.prepare(`CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY, nick TEXT UNIQUE NOT NULL, email TEXT NOT NULL,
      salt TEXT NOT NULL, hash TEXT NOT NULL, lang TEXT, created TEXT NOT NULL)`),
    db.prepare('CREATE TABLE IF NOT EXISTS sessions (token TEXT PRIMARY KEY, user_id INTEGER NOT NULL, created TEXT NOT NULL)'),
    db.prepare(`CREATE TABLE IF NOT EXISTS projects (id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL, name TEXT NOT NULL, slug TEXT NOT NULL,
      tl TEXT NOT NULL DEFAULT 'de', note TEXT, created TEXT NOT NULL, updated TEXT NOT NULL, pushed TEXT, UNIQUE(user_id, slug))`),
    db.prepare(`CREATE TABLE IF NOT EXISTS cards (id INTEGER PRIMARY KEY, project_id INTEGER NOT NULL, data TEXT NOT NULL,
      created TEXT NOT NULL, updated TEXT NOT NULL)`),
    db.prepare(`CREATE TABLE IF NOT EXISTS edits (id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL, dict TEXT NOT NULL, lang TEXT, okey TEXT NOT NULL,
      orig TEXT NOT NULL, head TEXT NOT NULL, text TEXT NOT NULL, note TEXT, status TEXT NOT NULL DEFAULT 'draft', anote TEXT,
      created TEXT NOT NULL, updated TEXT NOT NULL, sent TEXT, done TEXT)`),
  ]);
  for (const q of ['ALTER TABLE users ADD COLUMN sig TEXT', 'ALTER TABLE projects ADD COLUMN la TEXT', 'ALTER TABLE projects ADD COLUMN lb TEXT', 'ALTER TABLE projects ADD COLUMN sig TEXT',
    'ALTER TABLE projects ADD COLUMN status TEXT', 'ALTER TABLE projects ADD COLUMN accepted TEXT', 'ALTER TABLE projects ADD COLUMN anote TEXT', 'ALTER TABLE projects ADD COLUMN deleted TEXT', 'ALTER TABLE projects ADD COLUMN pubs INTEGER'])
    try { await db.prepare(q).run(); } catch (e) { /* column exists */ }
  ready = true;
}
const now = () => new Date().toISOString();
// administrator: ADMIN_EMAIL may hold e-mail addresses and/or nicknames, separated by commas
const admins = (env) => String(env.ADMIN_EMAIL || '').split(',').map((x) => x.trim().toLowerCase()).filter(Boolean);
const isAdmin = (env, u) => !!u && admins(env).some((a) => a === String(u.email || '').toLowerCase() || a === String(u.nick || '').toLowerCase());
let ADB = null;
// administrator address: an e-mail listed in ADMIN_EMAIL, otherwise the e-mail of the administrator's account
const adminMail = async (env) => { const m = admins(env).find((a) => a.includes('@')); if (m) return m;
  const n = admins(env)[0]; if (!n || !ADB) return ''; const u = await ADB.prepare('SELECT email FROM users WHERE nick=?1').bind(n).first(); return u ? u.email : ''; };
const b64 = (buf) => btoa(String.fromCharCode(...new Uint8Array(buf)));
const rand = (n) => b64(crypto.getRandomValues(new Uint8Array(n))).replace(/[+/=]/g, '').slice(0, n);
async function pbkdf2(pass, salt) {
  const k = await crypto.subtle.importKey('raw', new TextEncoder().encode(pass), 'PBKDF2', false, ['deriveBits']);
  return b64(await crypto.subtle.deriveBits({ name: 'PBKDF2', hash: 'SHA-256', salt: new TextEncoder().encode(salt), iterations: 100000 }, k, 256));
}
const slugify = (s) => s.normalize('NFKD').replace(/\p{M}/gu, '').toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '').slice(0, 40) || 'dict';
const clean = (s, n = 2000) => String(s ?? '').replace(/[\u0000-\u0008\u000b-\u001f]/g, '').trim().slice(0, n);
// dictionary version: 1.0 at the first submission, then 1.01, 1.02, …
const verOf = (n) => { if (!n) return ''; n -= 1; const a = 1 + Math.floor(n / 100), b = n % 100; return b ? a + '.' + String(b).padStart(2, '0') : a + '.0'; };
const LANGS = ['syr', 'gez', 'ka', 'grc', 'la', 'hy', 'ar', 'cop'];
const side = (x) => ({ f: clean(x && x.f, 200), l: clean(x && x.l, 200), s: clean(x && x.s, 500), t: clean(x && x.t, 500) });
// card: {a:{f,l,s,t}, b:[{f,l,s,t}] (≤3)}; older cards {gf,gl,ar:[{f,r,t}],ref} are converted
function cardData(d) {
  if (d && !d.a && (d.gf || d.ar)) d = { a: { f: d.gf, l: d.gl, s: d.ref, t: '' }, b: (d.ar || []).map((x) => ({ f: x.f, l: x.r, s: '', t: x.t })) };
  return { a: side(d && d.a), b: (Array.isArray(d && d.b) ? d.b : []).slice(0, 3).map(side).filter((x) => x.f || x.l || x.s || x.t) };
}
// Dictionary file in LexEikôn format. Each side gets its own entry:
//   form
//   (→ lemma), source: translation          (lemma is a link … opening its own language; source grey \x0b…\x0c)
//   = other form (→ other lemma), source: translation
const XR = (w) => '\u2068\uE020' + w + '\uE021\u2069', ISO = (w) => '\u2068' + w + '\u2069';
function tail(x) {
  const g = x.s ? '\u000b' + x.s + '\u000c' : '';
  return g && x.t ? g + ': ' + x.t : g || x.t;
}
function ownLine(x) { const l = x.l && x.l !== x.f ? '(→ ' + XR(x.l) + ')' : '', t = tail(x); return [l, t].filter(Boolean).join(l && t ? ', ' : ''); }
function otherLine(x) { const l = x.l && x.l !== x.f ? ' (→ ' + XR(x.l) + ')' : '', t = tail(x); return '= ' + ISO(x.f) + l + (t ? ', ' + t : ''); }
function toDict(user, p, cards) {
  const E = [], la = p.la || 'grc', lb = p.lb || 'ar';
  for (const c of cards) {
    const d = cardData(JSON.parse(c.data));
    if (d.a.f) E.push([d.a.f, [ownLine(d.a), ...d.b.filter((x) => x.f).map(otherLine)].filter(Boolean).join('\n'), la]);
    for (const x of d.b) if (x.f) E.push([x.f, [ownLine(x), d.a.f ? otherLine(d.a) : ''].filter(Boolean).join('\n'), lb]);
  }
  return { id: 'u-' + user.nick + '-' + p.slug, name: p.name, sig: p.sig || '', ver: verOf(p.pubs), author: user.sig || user.nick, la, lb, tl: p.tl, note: p.note || '', updated: p.updated, lang: la,
    entries: E, cards: cards.map((c) => cardData(JSON.parse(c.data))) };
}
async function gh(env, path, opt = {}) {
  const r = await fetch('https://api.github.com/repos/' + REPO + path, { ...opt, headers: { Authorization: 'Bearer ' + env.GITHUB_TOKEN,
    Accept: 'application/vnd.github+json', 'User-Agent': 'lexeikon-projects', 'Content-Type': 'application/json' } });
  return r;
}
async function ensureBranch(env, branch) {
  if (branch === 'main') return;
  const br = await gh(env, '/git/ref/heads/' + branch);
  if (br.status !== 404) return;
  const main = await (await gh(env, '/git/ref/heads/main')).json();
  const r = await gh(env, '/git/refs', { method: 'POST', body: JSON.stringify({ ref: 'refs/heads/' + branch, sha: main.object.sha }) });
  if (!r.ok) throw new Error('branch');
}
async function getFile(env, path, branch) {
  const r = await gh(env, '/contents/' + encodeURI(path) + '?ref=' + branch);
  if (!r.ok) return null;
  const j = await r.json(), bin = atob(j.content.replace(/\n/g, ''));
  return { sha: j.sha, text: new TextDecoder().decode(Uint8Array.from(bin, (c) => c.charCodeAt(0))) };
}
// files over 1 MB: sha from the JSON listing, content through the raw media type
async function getBig(env, path, branch) {
  const m = await gh(env, '/contents/' + encodeURI(path) + '?ref=' + branch); if (!m.ok) return null;
  const sha = (await m.json()).sha;
  const r = await fetch('https://api.github.com/repos/' + REPO + '/contents/' + encodeURI(path) + '?ref=' + branch, { headers: { Authorization: 'Bearer ' + env.GITHUB_TOKEN,
    Accept: 'application/vnd.github.raw', 'User-Agent': 'lexeikon-projects' } });
  if (!r.ok) return null; return { sha, text: await r.text() };
}
// replace one entry [key, orig, …] of a built-in dictionary file; returns the new file text or null if the entry was not found
function patchEntry(text, okey, orig, head, nt) {
  const J = (x) => JSON.stringify(x), A = (x) => JSON.stringify(x).replace(/[\u007f-\uffff]/g, (c) => '\\u' + c.charCodeAt(0).toString(16).padStart(4, '0'));
  for (const enc of [J, A]) for (const sep of [', ', ',']) {
    const pat = enc(okey) + sep + enc(orig), i = text.indexOf(pat);
    if (i >= 0 && text.indexOf(pat, i + 1) < 0) return text.slice(0, i) + enc(head) + sep + enc(nt) + text.slice(i + pat.length);
  }
  try { const d = JSON.parse(text), E = Array.isArray(d) ? d : d.entries, k = E.findIndex((e) => e[0] === okey && e[1] === orig);
    if (k < 0) return null; E[k][0] = head; E[k][1] = nt; return JSON.stringify(d); } catch (e) { return null; }
}
async function pushFile(env, path, text, msg, branch = BRANCH, opt_sha) {
  await ensureBranch(env, branch);
  const cur = opt_sha === null ? null : opt_sha !== undefined ? { sha: opt_sha } : await getFile(env, path, branch);
  const bytes = new TextEncoder().encode(text);let bin = '';for (const b of bytes) bin += String.fromCharCode(b);
  const r = await gh(env, '/contents/' + encodeURI(path), { method: 'PUT', body: JSON.stringify({ message: msg, content: btoa(bin), branch, sha: cur ? cur.sha : undefined }) });
  if (!r.ok) throw new Error('push ' + r.status);
  return (await r.json()).content.html_url;
}
async function delFile(env, path, msg, branch) {
  const cur = await getFile(env, path, branch); if (!cur) return;
  const r = await gh(env, '/contents/' + encodeURI(path), { method: 'DELETE', body: JSON.stringify({ message: msg, sha: cur.sha, branch }) });
  if (!r.ok) throw new Error('delete ' + r.status);
}
// accepted dictionaries live on main: data/u/<id>.json, listed in data/u/index.json
const UIDX = 'data/u/index.json';
async function setIndex(env, id, meta, msg) {
  const cur = await getFile(env, UIDX, 'main');
  let L = []; try { L = cur ? JSON.parse(cur.text) : []; } catch (e) { L = []; }
  L = L.filter((x) => x.id !== id); if (meta) L.push(meta);
  await pushFile(env, UIDX, JSON.stringify(L, null, 1) + '\n', msg, 'main');
}
// e-mail: Google Apps Script web app (MAIL_SCRIPT_URL + MAIL_SECRET), or Resend (RESEND_API_KEY + MAIL_FROM)
async function mail(env, to, subject, text) {
  if (!to) return false;
  try {
    if (env.MAIL_SCRIPT_URL && env.MAIL_SECRET) {
      const r = await fetch(env.MAIL_SCRIPT_URL, { method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ secret: env.MAIL_SECRET, to, subject, text }) });
      return r.ok;
    }
    if (env.RESEND_API_KEY && env.MAIL_FROM) {
      const r = await fetch('https://api.resend.com/emails', { method: 'POST', headers: { Authorization: 'Bearer ' + env.RESEND_API_KEY, 'Content-Type': 'application/json' },
        body: JSON.stringify({ from: env.MAIL_FROM, to: [to], subject, text }) });
      return r.ok;
    }
  } catch (e) {}
  return false;
}
// messages to authors in their interface language
const MSG = {
  ru: { esub: 'Ваша правка к статье {n} отправлена на одобрение.', eacc: 'Ваша правка к статье {n} принята и внесена в словарь.', erej: 'Ваша правка к статье {n} не принята.', del: 'Ваш словарь {n} удалён. Он не был опубликован в LexEikôn.', sub: 'Словарь {n} отправлен на проверку. Вы получите письмо, когда администратор его рассмотрит.', acc: 'Ваш словарь {n} принят и теперь виден всем пользователям LexEikôn.', rej: 'Ваш словарь {n} пока не принят.', note: 'Комментарий администратора:' },
  en: { esub: 'Your correction to the entry {n} has been submitted for approval.', eacc: 'Your correction to the entry {n} has been accepted and applied to the dictionary.', erej: 'Your correction to the entry {n} has not been accepted.', del: 'Your dictionary {n} has been deleted. It had not been published in LexEikôn.', sub: 'Your dictionary {n} has been submitted for review. You will receive an e-mail once the administrator has reviewed it.', acc: 'Your dictionary {n} has been accepted and is now visible to all users of LexEikôn.', rej: 'Your dictionary {n} has not been accepted yet.', note: 'Comment from the administrator:' },
  de: { esub: 'Ihre Korrektur zum Eintrag {n} wurde zur Freigabe eingereicht.', eacc: 'Ihre Korrektur zum Eintrag {n} wurde angenommen und in das Wörterbuch übernommen.', erej: 'Ihre Korrektur zum Eintrag {n} wurde nicht angenommen.', del: 'Ihr Wörterbuch {n} wurde gelöscht. Es war in LexEikôn nicht veröffentlicht.', sub: 'Ihr Wörterbuch {n} wurde zur Prüfung eingereicht. Sie erhalten eine E-Mail, sobald der Administrator es geprüft hat.', acc: 'Ihr Wörterbuch {n} wurde angenommen und ist jetzt für alle Nutzer von LexEikôn sichtbar.', rej: 'Ihr Wörterbuch {n} wurde noch nicht angenommen.', note: 'Kommentar des Administrators:' },
  fr: { esub: 'Votre correction de l’article {n} a été soumise pour approbation.', eacc: 'Votre correction de l’article {n} a été acceptée et intégrée au dictionnaire.', erej: 'Votre correction de l’article {n} n’a pas été acceptée.', del: 'Votre dictionnaire {n} a été supprimé. Il n’avait pas été publié dans LexEikôn.', sub: 'Votre dictionnaire {n} a été soumis pour vérification. Vous recevrez un courriel dès que l’administrateur l’aura examiné.', acc: 'Votre dictionnaire {n} a été accepté et est désormais visible par tous les utilisateurs de LexEikôn.', rej: 'Votre dictionnaire {n} n’a pas encore été accepté.', note: 'Commentaire de l’administrateur :' },
  it: { esub: 'La vostra correzione alla voce {n} è stata inviata per l’approvazione.', eacc: 'La vostra correzione alla voce {n} è stata accettata e inserita nel dizionario.', erej: 'La vostra correzione alla voce {n} non è stata accettata.', del: 'Il vostro dizionario {n} è stato eliminato. Non era stato pubblicato in LexEikôn.', sub: 'Il vostro dizionario {n} è stato inviato per la revisione. Riceverete un’e-mail quando l’amministratore lo avrà esaminato.', acc: 'Il vostro dizionario {n} è stato accettato ed è ora visibile a tutti gli utenti di LexEikôn.', rej: 'Il vostro dizionario {n} non è stato ancora accettato.', note: 'Commento dell’amministratore:' },
};
const msg = (u, k, name, note) => { const M = MSG[u && u.lang] || MSG.en; return M[k].replace('{n}', '«' + name + '»') + (note ? '\n\n' + M.note + '\n' + note : '') + '\n\n— LexEikôn\nhttps://kimserge.github.io/lexeikon/proj.html'; };

export default {
  async fetch(request, env) {
    const origin = request.headers.get('Origin'), allowed = origin !== null && ORIGINS.has(origin);
    const headers = { 'Content-Type': 'application/json; charset=utf-8', Vary: 'Origin', 'Cache-Control': 'no-store' };
    if (allowed) Object.assign(headers, { 'Access-Control-Allow-Origin': origin, 'Access-Control-Allow-Methods': 'GET, POST, PUT, DELETE, OPTIONS',
      'Access-Control-Allow-Headers': 'Content-Type, Authorization', 'Access-Control-Max-Age': '86400' });
    const reply = (body, status = 200) => new Response(body === null ? null : JSON.stringify(body), { status, headers });
    if (!allowed) return reply({ error: 'forbidden' }, 403);
    if (request.method === 'OPTIONS') return reply(null, 204);
    const db = env.DB; ADB = db; const url = new URL(request.url), P = url.pathname.replace(/\/+$/, '').split('/').filter(Boolean);
    const body = async () => { try { return await request.json(); } catch { return {}; } };
    try {
      await init(db);
      // ---- accounts ----
      if (request.method === 'POST' && P[0] === 'register') {
        const b = await body(), nick = clean(b.nick, 24).toLowerCase(), email = clean(b.email, 200), pass = String(b.password || ''), sig = clean(b.sig, 80);
        if (!/^[a-z0-9][a-z0-9_-]{2,23}$/.test(nick)) return reply({ error: 'nick' }, 400);
        if (!/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(email)) return reply({ error: 'email' }, 400);
        if (pass.length < 8) return reply({ error: 'password' }, 400);
        if (await db.prepare('SELECT 1 FROM users WHERE nick=?1').bind(nick).first()) return reply({ error: 'taken' }, 409);
        const salt = rand(16), hash = await pbkdf2(pass, salt);
        const u = await db.prepare('INSERT INTO users (nick,email,salt,hash,lang,created,sig) VALUES (?1,?2,?3,?4,?5,?6,?7) RETURNING id')
          .bind(nick, email, salt, hash, clean(b.lang, 5), now(), sig).first();
        const token = rand(40); await db.prepare('INSERT INTO sessions VALUES (?1,?2,?3)').bind(token, u.id, now()).run();
        await mail(env, await adminMail(env), 'LexEikôn: new contributor ' + nick, nick + ' <' + email + '> registered.');
        return reply({ token, nick, email, sig });
      }
      if (request.method === 'POST' && P[0] === 'login') {
        const b = await body(), nick = clean(b.nick, 200).toLowerCase();
        const u = await db.prepare('SELECT * FROM users WHERE nick=?1 OR lower(email)=?1').bind(nick).first();
        if (!u || (await pbkdf2(String(b.password || ''), u.salt)) !== u.hash) return reply({ error: 'login' }, 401);
        const token = rand(40); await db.prepare('INSERT INTO sessions VALUES (?1,?2,?3)').bind(token, u.id, now()).run();
        return reply({ token, nick: u.nick, email: u.email, sig: u.sig || '', admin: isAdmin(env, u) });
      }
      // ---- forgotten password: link by e-mail, valid 1 hour ----
      if (request.method === 'POST' && (P[0] === 'reset-request' || P[0] === 'reset')) {
        await db.prepare('CREATE TABLE IF NOT EXISTS pw_reset (token TEXT PRIMARY KEY, user_id INTEGER NOT NULL, created TEXT NOT NULL)').run();
        const b = await body();
        if (P[0] === 'reset-request') {
          const id = clean(b.nick, 200).toLowerCase(), u = id ? await db.prepare('SELECT * FROM users WHERE nick=?1 OR lower(email)=?1').bind(id).first() : null;
          if (u) { const t = rand(40), back = /^https:\/\/kimserge\.github\.io\/lexeikon\/[a-z0-9_./-]*$/i.test(String(b.back || '')) ? b.back : 'https://kimserge.github.io/lexeikon/col/';
            await db.prepare('DELETE FROM pw_reset WHERE user_id=?1').bind(u.id).run();
            await db.prepare('INSERT INTO pw_reset VALUES (?1,?2,?3)').bind(t, u.id, now()).run();
            await mail(env, u.email, 'LexEikôn: новый пароль', 'Здравствуйте, ' + u.nick + '!\n\nЧтобы задать новый пароль, откройте ссылку (действует 1 час):\n' + back + '#reset=' + t + '\n\nЕсли вы не просили смену пароля, просто не обращайте внимания на это письмо.'); }
          return reply({ ok: true });   // same answer whether or not the account exists
        }
        const pass = String(b.password || ''); if (pass.length < 8) return reply({ error: 'password' }, 400);
        const r = await db.prepare('SELECT * FROM pw_reset WHERE token=?1').bind(String(b.token || '')).first();
        if (!r || Date.now() - Date.parse(r.created) > 3600e3) return reply({ error: 'expired' }, 400);
        const salt = rand(16), hash = await pbkdf2(pass, salt);
        await db.batch([db.prepare('UPDATE users SET salt=?1, hash=?2 WHERE id=?3').bind(salt, hash, r.user_id), db.prepare('DELETE FROM pw_reset WHERE user_id=?1').bind(r.user_id), db.prepare('DELETE FROM sessions WHERE user_id=?1').bind(r.user_id)]);
        const u = await db.prepare('SELECT * FROM users WHERE id=?1').bind(r.user_id).first(), token = rand(40);
        await db.prepare('INSERT INTO sessions VALUES (?1,?2,?3)').bind(token, u.id, now()).run();
        return reply({ token, nick: u.nick, email: u.email, sig: u.sig || '', admin: isAdmin(env, u) });
      }
      // ---- Syriac word-form lookup for search: answers only the lemmata of the requested forms; the table itself is never sent ----
      if (request.method === 'GET' && P[0] === 'lem' && P[1] === 'syr') {
        const ws = String(url.searchParams.get('w') || '').split(/\s+/).filter(Boolean).slice(0, 3).map((x) => x.slice(0, 40));
        if (!ws.length) return reply({ L: {} });
        if (!SYRLEM) SYRLEM = (async () => {
          const r = await fetch('https://api.github.com/repos/' + COLREPO + '/contents/lexeikon/syr-lem.json.gz', { headers: { Authorization: 'Bearer ' + (env.COL_GITHUB_TOKEN || env.GITHUB_TOKEN),
            'User-Agent': 'lexeikon', 'X-GitHub-Api-Version': '2022-11-28', Accept: 'application/vnd.github.raw' } });
          if (!r.ok) throw new Error('github ' + r.status);
          return JSON.parse(await new Response(r.body.pipeThrough(new DecompressionStream('gzip'))).text()).F;
        })().catch((e) => { SYRLEM = null; throw e; });
        const F = await SYRLEM, nf = (x) => x.normalize('NFKD').replace(/\p{M}/gu, '').replace(/[\u0640\u070F\u200C-\u200F]/g, '').toLowerCase().trim(), L = {};
        for (const w of ws) { let k = nf(w), a = F[k]; for (let i = 0; !a && i < 3 && /^[\u0718\u0715\u0720\u0712]/.test(k) && k.length > 3; i++) { k = k.slice(1); a = F[k]; } if (a) L[w] = a; }
        return new Response(JSON.stringify({ L }), { status: 200, headers: { ...headers, 'Cache-Control': 'private, max-age=86400' } });
      }
      const tok = (request.headers.get('Authorization') || '').replace(/^Bearer\s+/, '');
      const user = tok ? await db.prepare('SELECT u.* FROM sessions s JOIN users u ON u.id=s.user_id WHERE s.token=?1').bind(tok).first() : null;
      if (!user) return reply({ error: 'auth' }, 401);
      if (request.method === 'POST' && P[0] === 'logout') { await db.prepare('DELETE FROM sessions WHERE token=?1').bind(tok).run(); return reply({ ok: true }); }
      const admin = isAdmin(env, user);
      // ---- dictionaries for signed-in users only (stored gzipped in the private repository kimserge/collexeikon, lexeikon/*) ----
      //   GET /priv/nbhl.json  — ՆԲՀԼ for the app (tools/nbhl/build.py);  GET /priv/nbhl.ttl — the same as OntoLex RDF (tools/nbhl/rdf.py)
      if (request.method === 'GET' && P[0] === 'priv') {
        const PRIV = { 'nbhl.json': ['lexeikon/nbhl.json.gz', 'application/json; charset=utf-8'], 'nbhl.ttl': ['lexeikon/nbhl.ttl.gz', 'text/turtle; charset=utf-8'],
          'graf.json': ['lexeikon/graf.json.gz', 'application/json; charset=utf-8'], 'graf.ttl': ['lexeikon/graf.ttl.gz', 'text/turtle; charset=utf-8'] };
        //   GET /priv/graf.json, /priv/graf.ttl — Graf 1954 (© CSCO) in full; GET /priv/graf-scan/fNNN.webp — its page images pp. 4–120
        const f = P[1] === 'graf-scan' && /^f\d{3}\.webp$/.test(P[2] || '') ? ['lexeikon/graf-scan/' + P[2], 'image/webp'] : PRIV[P[1]];
        if (!f) return reply({ error: 'not found' }, 404);
        const r = await fetch('https://api.github.com/repos/' + COLREPO + '/contents/' + f[0], { headers: { Authorization: 'Bearer ' + (env.COL_GITHUB_TOKEN || env.GITHUB_TOKEN),
          'User-Agent': 'lexeikon', 'X-GitHub-Api-Version': '2022-11-28', Accept: 'application/vnd.github.raw' } });
        if (!r.ok) return reply({ error: 'github', status: r.status }, 502);
        const dl = P[1].endsWith('.ttl') ? { 'Content-Disposition': 'attachment; filename="' + P[1] + '"' } : {};
        const gz = f[0].endsWith('.gz');
        return new Response(r.body, { status: 200, ...(gz ? { encodeBody: 'manual' } : {}),
          headers: { ...headers, ...dl, 'Content-Type': f[1], ...(gz ? { 'Content-Encoding': 'gzip' } : {}), 'Cache-Control': 'private, max-age=' + (gz ? 3600 : 86400) } });
      }
      if (request.method === 'GET' && P[0] === 'me') return reply({ nick: user.nick, email: user.email, sig: user.sig || '', admin });
      if (request.method === 'PUT' && P[0] === 'me') { const b = await body(), sig = clean(b.sig, 80);
        await db.prepare('UPDATE users SET sig=?1 WHERE id=?2').bind(sig, user.id).run(); return reply({ nick: user.nick, email: user.email, sig }); }
      // ---- administrator ----
      if (P[0] === 'admin') {
        if (!admin) return reply({ error: 'forbidden' }, 403);
        // built-in dictionaries: visibility, search, name, abbreviation, copyright (data/builtins.json on main)
        if (P[1] === 'builtins') {
          if (request.method === 'GET') { const f = await getFile(env, 'data/builtins.json', 'main'); let c = {}; try { c = f ? JSON.parse(f.text) : {}; } catch (e) {} return reply(c); }
          if (request.method === 'PUT') {
            const b = await body(), out = {};
            for (const [id, c] of Object.entries(b && typeof b.cfg === 'object' ? b.cfg : {})) {
              if (!/^b-[a-z0-9-]{1,20}$/.test(id) || !c || typeof c !== 'object') continue;
              const o = {}; if (c.show === false) o.show = false; if (c.search === false) o.search = false;
              for (const k of ['name', 'sig', 'cpy']) { const v = clean(c[k], k === 'sig' ? 40 : 300); if (v) o[k] = v; }
              if (Object.keys(o).length) out[id] = o;
            }
            await pushFile(env, 'data/builtins.json', JSON.stringify(out, null, 1) + '\n', 'builtins: settings by ' + user.nick, 'main');
            return reply({ ok: true, cfg: out });
          }
        }
        // proposed corrections to built-in dictionaries
        if (P[1] === 'edits') {
          if (request.method === 'GET' && !P[2]) {
            const r = await db.prepare(`SELECT e.*, u.nick, u.sig usig, u.email FROM edits e JOIN users u ON u.id=e.user_id WHERE e.status!='draft' ORDER BY e.sent DESC`).all();
            return reply(r.results);
          }
          const e = P[2] ? await db.prepare('SELECT * FROM edits WHERE id=?1').bind(+P[2]).first() : null;
          if (!e) return reply({ error: 'not found' }, 404);
          const author = await db.prepare('SELECT * FROM users WHERE id=?1').bind(e.user_id).first(), b = await body(), t = now(), note = clean(b.note, 2000);
          if (request.method === 'POST' && P[3] === 'accept') {
            const head = clean(b.head, 300) || e.head, text = String(b.text ?? e.text).slice(0, 200000);
            if (!/^b-[a-z0-9-]{1,20}$/.test(e.dict)) return reply({ error: 'dict' }, 400);
            const path = 'data/' + e.dict.slice(2) + '.json', meta = await gh(env, '/contents/' + encodeURI(path) + '?ref=main');
            if (!meta.ok) return reply({ error: 'file' }, 404);
            if (((await meta.json()).size || 0) > 1500000) {
              // large dictionaries: corrections go to a small overlay file data/fix/<id>.json, applied by the site on load
              const fp = 'data/fix/' + e.dict.slice(2) + '.json', ff = await getFile(env, fp, 'main');
              let L = []; try { L = ff ? JSON.parse(ff.text) : []; } catch (x) { L = []; }
              const rec = { id: e.id, okey: e.okey, orig: e.orig, head, text }, k = L.findIndex((r) => r.id === e.id);
              if (k >= 0) L[k] = rec; else L.push(rec);
              await pushFile(env, fp, JSON.stringify(L), `${e.dict}: correction by ${author.nick} (${head}) — accepted by ${user.nick}`, 'main', ff ? ff.sha : null);
              await db.prepare("UPDATE edits SET status='accepted', head=?1, text=?2, anote=?3, done=?4, updated=?4 WHERE id=?5").bind(head, text, note, t, e.id).run();
              await mail(env, author.email, 'LexEikôn: ' + head, msg(author, 'eacc', head, note));
              return reply({ ok: true, status: 'accepted' });
            }
            const f = await getBig(env, path, 'main');
            if (!f) return reply({ error: 'file' }, 404);
            const nt = e.status === 'accepted' ? patchEntry(f.text, e.head, e.text, head, text) : patchEntry(f.text, e.okey, e.orig, head, text);
            if (nt === null) return reply({ error: 'changed' }, 409);
            await pushFile(env, path, nt, `${e.dict}: correction by ${author.nick} (${head}) — accepted by ${user.nick}`, 'main', f.sha);
            await db.prepare("UPDATE edits SET status='accepted', head=?1, text=?2, anote=?3, done=?4, updated=?4 WHERE id=?5").bind(head, text, note, t, e.id).run();
            await mail(env, author.email, 'LexEikôn: ' + head, msg(author, 'eacc', head, note));
            return reply({ ok: true, status: 'accepted' });
          }
          if (request.method === 'POST' && P[3] === 'reject') {
            await db.prepare("UPDATE edits SET status='rejected', anote=?1, done=?2, updated=?2 WHERE id=?3").bind(note, t, e.id).run();
            await mail(env, author.email, 'LexEikôn: ' + e.head, msg(author, 'erej', e.head, note));
            return reply({ ok: true, status: 'rejected' });
          }
          return reply({ error: 'not found' }, 404);
        }
        if (request.method === 'GET' && P[1] === 'projects' && !P[2]) {
          const r = await db.prepare(`SELECT p.*, u.nick, u.sig usig, u.email, (SELECT count(*) FROM cards c WHERE c.project_id=p.id) n FROM projects p JOIN users u ON u.id=p.user_id ORDER BY p.pushed DESC, p.updated DESC`).all();
          return reply(r.results);
        }
        const p = P[2] ? await db.prepare('SELECT * FROM projects WHERE id=?1').bind(+P[2]).first() : null;
        if (!p) return reply({ error: 'not found' }, 404);
        const owner = await db.prepare('SELECT * FROM users WHERE id=?1').bind(p.user_id).first();
        const cards = (await db.prepare('SELECT * FROM cards WHERE project_id=?1 ORDER BY id').bind(p.id).all()).results, dict = toDict(owner, p, cards);
        if (request.method === 'GET' && !P[3]) {
          // forms of cards changed after the last submission (still "in progress" for the author)
          const wip = []; for (const c of cards) if (!p.pushed || c.updated > p.pushed) { try { const x = JSON.parse(c.data); if (x.a && x.a.f) wip.push(x.a.f); for (const y of x.b || []) if (y.f) wip.push(y.f); if (x.gf) wip.push(x.gf); } catch (e) {} }
          return reply({ ...dict, wip });
        }
        const t = now(), b = await body(), note = clean(b.note, 1000);
        if (request.method === 'POST' && P[3] === 'accept') {
          const file = 'data/u/' + dict.id + '.json';
          await pushFile(env, file, JSON.stringify(dict) + '\n', `accept: ${owner.nick}/${p.slug} (${cards.length} cards)`, 'main');
          await setIndex(env, dict.id, { id: dict.id, file: dict.id + '.json', name: dict.name, sig: dict.sig, ver: dict.ver, author: dict.author, la: dict.la, lb: dict.lb, tl: dict.tl, n: dict.entries.length, accepted: t }, 'index: + ' + dict.id);
          await db.prepare("UPDATE projects SET status='accepted', accepted=?1, anote=?2 WHERE id=?3").bind(t, note, p.id).run();
          await mail(env, owner.email, 'LexEikôn: ' + p.name, msg(owner, 'acc', p.name, note));
          return reply({ ok: true, status: 'accepted', accepted: t });
        }
        if (request.method === 'POST' && P[3] === 'reject') {
          await db.prepare("UPDATE projects SET status='rejected', anote=?1 WHERE id=?2").bind(note, p.id).run();
          await mail(env, owner.email, 'LexEikôn: ' + p.name, msg(owner, 'rej', p.name, note));
          return reply({ ok: true, status: 'rejected' });
        }
        if (request.method === 'POST' && P[3] === 'withdraw') {
          await delFile(env, 'data/u/' + dict.id + '.json', 'withdraw: ' + dict.id, 'main');
          await setIndex(env, dict.id, null, 'index: - ' + dict.id);
          if (p.deleted) await db.batch([db.prepare('DELETE FROM cards WHERE project_id=?1').bind(p.id), db.prepare('DELETE FROM projects WHERE id=?1').bind(p.id)]);
          else await db.prepare("UPDATE projects SET status='withdrawn', accepted=NULL, anote=?1 WHERE id=?2").bind(note, p.id).run();
          return reply({ ok: true, status: 'withdrawn' });
        }
        return reply({ error: 'not found' }, 404);
      }
      // ---- projects ----
      const own = async (id) => db.prepare('SELECT * FROM projects WHERE id=?1 AND user_id=?2 AND deleted IS NULL').bind(id, user.id).first();
      if (P[0] === 'projects' && P.length === 1) {
        if (request.method === 'GET') {
          const r = await db.prepare(`SELECT p.*, (SELECT count(*) FROM cards c WHERE c.project_id=p.id) n FROM projects p WHERE user_id=?1 AND deleted IS NULL ORDER BY updated DESC`).bind(user.id).all();
          return reply(r.results);
        }
        if (request.method === 'POST') {
          const b = await body(), name = clean(b.name, 120); if (!name) return reply({ error: 'name' }, 400);
          let slug = slugify(name), k = 1; while (await db.prepare('SELECT 1 FROM projects WHERE user_id=?1 AND slug=?2').bind(user.id, slug).first()) slug = slugify(name) + '-' + (++k);
          const t = now(), lg = (x, d) => (LANGS.includes(x) ? x : d), p = await db.prepare('INSERT INTO projects (user_id,name,slug,tl,note,created,updated,la,lb,sig) VALUES (?1,?2,?3,?4,?5,?6,?6,?7,?8,?9) RETURNING *')
            .bind(user.id, name, slug, clean(b.tl, 5) || 'de', clean(b.note, 1000), t, lg(b.la, 'grc'), lg(b.lb, 'ar'), clean(b.sig, 16)).first();
          return reply(p);
        }
      }
      if (P[0] === 'projects' && P[1]) {
        const p = await own(+P[1]); if (!p) return reply({ error: 'not found' }, 404);
        if (P.length === 2 && request.method === 'PUT') { const b = await body();
          const lg = (x, d) => (LANGS.includes(x) ? x : d);
          await db.prepare('UPDATE projects SET name=?1, tl=?2, note=?3, updated=?4, la=?5, lb=?6, sig=?7 WHERE id=?8').bind(clean(b.name, 120) || p.name, clean(b.tl, 5) || p.tl, clean(b.note, 1000), now(), lg(b.la, p.la || 'grc'), lg(b.lb, p.lb || 'ar'), clean(b.sig, 16) || p.sig || '', p.id).run();
          return reply(await own(p.id)); }
        if (P.length === 2 && request.method === 'DELETE') {
          // an accepted dictionary stays on the site: hide it from the author, keep it for the administrator
          if (p.status === 'accepted') { await db.prepare('UPDATE projects SET deleted=?1 WHERE id=?2').bind(now(), p.id).run();
            await mail(env, await adminMail(env), 'LexEikôn: ' + user.nick + ' deleted accepted dictionary ' + p.name, 'The project was removed by its author; the accepted version is still on the site. Withdraw it in the administration page if needed.');
            return reply({ ok: true, kept: true }); }
          const n = (await db.prepare('SELECT count(*) n FROM cards WHERE project_id=?1').bind(p.id).first()).n;
          await db.batch([db.prepare('DELETE FROM cards WHERE project_id=?1').bind(p.id), db.prepare('DELETE FROM projects WHERE id=?1').bind(p.id)]);
          await mail(env, user.email, 'LexEikôn: ' + p.name, msg(user, 'del', p.name));
          await mail(env, await adminMail(env), 'LexEikôn: ' + (user.sig || user.nick) + ' deleted ' + p.name + ' (' + n + ')', (user.sig || user.nick) + ' (' + user.nick + ', ' + user.email + ') deleted the unpublished dictionary «' + p.name + '» ' + (p.sig || '') + ', ' + n + ' cards' + (p.pushed ? ', last submitted ' + p.pushed.slice(0, 10) + ' (copy in the contrib branch)' : ', never submitted') + '.');
          return reply({ ok: true }); }
        if (P[2] === 'cards' && request.method === 'GET') return reply((await db.prepare('SELECT * FROM cards WHERE project_id=?1 ORDER BY id').bind(p.id).all()).results.map((c) => ({ ...c, data: cardData(JSON.parse(c.data)) })));
        if (P[2] === 'cards' && request.method === 'POST') { const t = now(), d = JSON.stringify(cardData(await body()));
          const c = await db.prepare('INSERT INTO cards (project_id,data,created,updated) VALUES (?1,?2,?3,?3) RETURNING *').bind(p.id, d, t).first();
          await db.prepare('UPDATE projects SET updated=?1 WHERE id=?2').bind(t, p.id).run(); return reply({ ...c, data: JSON.parse(c.data) }); }
        if (P[2] === 'cards' && P[3]) { const c = await db.prepare('SELECT * FROM cards WHERE id=?1 AND project_id=?2').bind(+P[3], p.id).first(); if (!c) return reply({ error: 'not found' }, 404);
          const t = now();
          if (request.method === 'PUT') { const d = JSON.stringify(cardData(await body()));
            await db.batch([db.prepare('UPDATE cards SET data=?1, updated=?2 WHERE id=?3').bind(d, t, c.id), db.prepare('UPDATE projects SET updated=?1 WHERE id=?2').bind(t, p.id)]);
            return reply({ ...c, data: JSON.parse(d), updated: t }); }
          if (request.method === 'DELETE') { await db.batch([db.prepare('DELETE FROM cards WHERE id=?1').bind(c.id), db.prepare('UPDATE projects SET updated=?1 WHERE id=?2').bind(t, p.id)]); return reply({ ok: true }); } }
        if (P[2] === 'publish' && request.method === 'POST') {
          const cards = (await db.prepare('SELECT * FROM cards WHERE project_id=?1 ORDER BY id').bind(p.id).all()).results;
          const file = 'contrib/' + user.nick + '/' + p.slug + '.json', t = now();
          const pubs = (p.pubs || 0) + 1, ver = verOf(pubs);
          const link = await pushFile(env, file, JSON.stringify(toDict(user, { ...p, updated: t, pubs }, cards), null, 1) + '\n', `contrib: ${user.nick}/${p.slug} v${ver} (${cards.length} cards)`);
          await db.prepare("UPDATE projects SET pushed=?1, status='pending', pubs=?2 WHERE id=?3").bind(t, pubs, p.id).run();
          const txt = `«${p.name}» v${ver} (${cards.length}) → ${link}`;
          const sent = await mail(env, user.email, 'LexEikôn: ' + p.name, msg(user, 'sub', p.name + ' v' + ver));
          await mail(env, await adminMail(env), 'LexEikôn: ' + (user.sig || user.nick) + ' — ' + p.name + ' (' + cards.length + ')', txt + '\n\nhttps://kimserge.github.io/lexeikon/admin.html');
          return reply({ ok: true, link, pushed: t, mailed: sent, pubs, ver });
        }
      }
      // ---- proposed corrections to built-in dictionaries ----
      if (P[0] === 'edits') {
        if (request.method === 'GET' && !P[1]) return reply((await db.prepare('SELECT * FROM edits WHERE user_id=?1 ORDER BY updated DESC').bind(user.id).all()).results);
        if (request.method === 'POST' && !P[1]) {
          const b = await body(), dict = clean(b.dict, 30), okey = String(b.okey || '').slice(0, 300), orig = String(b.orig || '').slice(0, 200000);
          if (!/^b-[a-z0-9-]{1,20}$/.test(dict) || !okey) return reply({ error: 'dict' }, 400);
          const t = now(), ex = await db.prepare("SELECT * FROM edits WHERE user_id=?1 AND dict=?2 AND okey=?3 AND orig=?4 AND status IN ('draft','pending')").bind(user.id, dict, okey, orig).first();
          const head = clean(b.head, 300) || okey, text = String(b.text ?? orig).slice(0, 200000), note = clean(b.note, 2000);
          if (ex) { await db.prepare('UPDATE edits SET head=?1, text=?2, note=?3, updated=?4 WHERE id=?5').bind(head, text, note, t, ex.id).run();
            return reply(await db.prepare('SELECT * FROM edits WHERE id=?1').bind(ex.id).first()); }
          return reply(await db.prepare('INSERT INTO edits (user_id,dict,lang,okey,orig,head,text,note,created,updated) VALUES (?1,?2,?3,?4,?5,?6,?7,?8,?9,?9) RETURNING *')
            .bind(user.id, dict, clean(b.lang, 8), okey, orig, head, text, note, t).first());
        }
        const e = P[1] ? await db.prepare('SELECT * FROM edits WHERE id=?1 AND user_id=?2').bind(+P[1], user.id).first() : null;
        if (!e) return reply({ error: 'not found' }, 404);
        const t = now();
        if (request.method === 'PUT' && !P[2]) { if (e.status === 'accepted') return reply({ error: 'done' }, 409); const b = await body();
          await db.prepare("UPDATE edits SET head=?1, text=?2, note=?3, updated=?4, status=CASE WHEN status='rejected' THEN 'draft' ELSE status END WHERE id=?5")
            .bind(clean(b.head, 300) || e.head, String(b.text ?? e.text).slice(0, 200000), clean(b.note, 2000), t, e.id).run();
          return reply(await db.prepare('SELECT * FROM edits WHERE id=?1').bind(e.id).first()); }
        if (request.method === 'DELETE' && !P[2]) { if (e.status === 'accepted') return reply({ error: 'done' }, 409);
          await db.prepare('DELETE FROM edits WHERE id=?1').bind(e.id).run(); return reply({ ok: true }); }
        if (request.method === 'POST' && P[2] === 'submit') {
          if (e.status === 'accepted') return reply({ error: 'done' }, 409);
          await db.prepare("UPDATE edits SET status='pending', sent=?1, updated=?1 WHERE id=?2").bind(t, e.id).run();
          await mail(env, user.email, 'LexEikôn: ' + e.head, msg(user, 'esub', e.head));
          await mail(env, await adminMail(env), 'LexEikôn: correction ' + e.dict + ' — ' + e.head + ' (' + (user.sig || user.nick) + ')',
            (user.sig || user.nick) + ' (' + user.nick + ') proposes a correction to ' + e.dict + ' «' + e.head + '».' + (e.note ? '\n\n' + e.note : '') + '\n\nhttps://kimserge.github.io/lexeikon/admin.html#edits');
          return reply({ ok: true, status: 'pending', sent: t });
        }
        return reply({ error: 'not found' }, 404);
      }
      // ---- ColLexEikôn: private repository kimserge/collexeikon, only for admins and users listed in COL_USERS ----
      if (P[0] === 'col') {
        await db.prepare('CREATE TABLE IF NOT EXISTS col_access (user_id INTEGER PRIMARY KEY, status TEXT NOT NULL, note TEXT, requested TEXT, decided TEXT)').run();
        const acc = await db.prepare('SELECT * FROM col_access WHERE user_id=?1').bind(user.id).first();
        const listed = String(env.COL_USERS || '').split(',').map((x) => x.trim().toLowerCase()).filter(Boolean).includes(user.nick);
        const allowed = admin || listed || (acc && acc.status === 'approved');
        // request access (any registered LexEikôn user)
        if (request.method === 'POST' && P[1] === 'request') {
          if (allowed) return reply({ status: 'approved' });
          const b = await body(), note = clean(b.note, 500);
          await db.prepare('INSERT INTO col_access (user_id,status,note,requested) VALUES (?1,\'pending\',?2,?3) ON CONFLICT(user_id) DO UPDATE SET status=\'pending\', note=?2, requested=?3, decided=NULL').bind(user.id, note, now()).run();
          await mail(env, await adminMail(env), 'ColLexEikôn: заявка на доступ — ' + user.nick, user.nick + ' <' + user.email + '> просит доступ к ColLexEikôn.' + (note ? '\n\n' + note : '') + '\n\nОдобрить: https://kimserge.github.io/lexeikon/col/');
          return reply({ status: 'pending' });
        }
        if (!allowed) return reply({ error: 'col-denied', status: acc ? acc.status : 'none' }, 403);
        // administrator: requests and access list
        if (P[1] === 'admin') {
          if (!admin) return reply({ error: 'admin' }, 403);
          if (request.method === 'GET' && P[2] === 'users') return reply((await db.prepare('SELECT u.nick, u.email, a.status, a.note, a.requested, a.decided FROM col_access a JOIN users u ON u.id=a.user_id ORDER BY (a.status=\'pending\') DESC, a.requested DESC').all()).results);
          if (request.method === 'POST' && ['approve', 'reject', 'revoke'].includes(P[2])) {
            const b = await body(), t = await db.prepare('SELECT * FROM users WHERE nick=?1').bind(clean(b.nick, 24).toLowerCase()).first();
            if (!t) return reply({ error: 'not found' }, 404);
            const st = P[2] === 'approve' ? 'approved' : P[2] === 'reject' ? 'rejected' : 'revoked';
            await db.prepare('INSERT INTO col_access (user_id,status,requested,decided) VALUES (?1,?2,?3,?3) ON CONFLICT(user_id) DO UPDATE SET status=?2, decided=?3').bind(t.id, st, now()).run();
            if (st === 'approved') await mail(env, t.email, 'ColLexEikôn: доступ открыт', 'Здравствуйте, ' + t.nick + '!\n\nВаш доступ к ColLexEikôn одобрен: https://kimserge.github.io/lexeikon/col/ (вход — ником и паролем LexEikôn).');
            return reply({ ok: true, status: st });
          }
        }
        if (request.method === 'GET' && P[1] === 'me') return reply({ nick: user.nick, admin, status: 'approved' });
        const cpath = String(url.searchParams.get('path') || '').replace(/^\/+/, '');
        if (!/^(projects|results)(\/|$)/.test(cpath) || cpath.split('/').includes('..')) return reply({ error: 'path' }, 400);
        const gh = (opt = {}) => fetch('https://api.github.com/repos/' + COLREPO + '/contents/' + cpath.split('/').map(encodeURIComponent).join('/'), { ...opt,
          headers: { Authorization: 'Bearer ' + (env.COL_GITHUB_TOKEN || env.GITHUB_TOKEN), 'User-Agent': 'collexeikon', 'X-GitHub-Api-Version': '2022-11-28', Accept: 'application/vnd.github+json', ...(opt.headers || {}) } });
        if (request.method === 'GET' && P[1] === 'list') { const r = await gh(); if (r.status === 404) return reply([]);
          if (!r.ok) return reply({ error: 'github', status: r.status }, 502); const j = await r.json();
          return reply((Array.isArray(j) ? j : []).map((x) => ({ name: x.name, type: x.type, size: x.size }))); }
        if (request.method === 'GET' && P[1] === 'raw') { const r = await gh({ headers: { Accept: 'application/vnd.github.raw' } });
          if (r.status === 404) return reply({ error: 'not found' }, 404); if (!r.ok) return reply({ error: 'github', status: r.status }, 502);
          const ext = (cpath.match(/\.([a-z0-9]+)$/i) || [, ''])[1].toLowerCase();
          const ct = { jpg: 'image/jpeg', jpeg: 'image/jpeg', png: 'image/png', webp: 'image/webp', tif: 'image/tiff', tiff: 'image/tiff', json: 'application/json; charset=utf-8', md: 'text/markdown; charset=utf-8' }[ext] || 'text/plain; charset=utf-8';
          return new Response(r.body, { status: 200, headers: { ...headers, 'Content-Type': ct, 'Cache-Control': 'private, max-age=60' } }); }
        if (request.method === 'PUT' && P[1] === 'file') { const b = await body(); if (typeof b.content !== 'string') return reply({ error: 'content' }, 400);
          // sha of the current file; right after a commit GitHub may briefly answer 404 or an old sha: retry
          const getSha = async () => { for (let i = 0; i < 3; i++) { const g = await gh({ headers: { Accept: 'application/vnd.github.object+json' } });
            if (g.ok) return (await g.json()).sha; if (g.status === 404 && i === 2) return undefined; await new Promise((z) => setTimeout(z, 500 * (i + 1))); } };
          const bytes = new TextEncoder().encode(b.content); let bin = ''; for (let i = 0; i < bytes.length; i += 0x8000) bin += String.fromCharCode.apply(null, bytes.subarray(i, i + 0x8000));
          let r; for (let i = 0; i < 3; i++) { const sha = await getSha();
            r = await gh({ method: 'PUT', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ message: clean(b.message || 'ColLexEikôn', 200) + ' [' + user.nick + ']', content: btoa(bin), sha }) });
            if (r.ok || ![409, 422].includes(r.status)) break; await new Promise((z) => setTimeout(z, 700 * (i + 1))); }
          if (!r.ok) return reply({ error: 'github', status: r.status, detail: ((await r.json().catch(() => ({}))).message || '').slice(0, 200) }, 502);
          return reply({ ok: true }); }
                // create new ColLexEikôn project with uploaded photos
        if (request.method === 'POST' && P[1] === 'create') {
          const b = await body();
          const name = clean(b.name, 80);
          if (!name || !/^[\w\s.-]{1,80}$/.test(name)) return reply({ error: 'name' }, 400);
          const photos = Array.isArray(b.photos) ? b.photos : [];
          if (!photos.length) return reply({ error: 'photos' }, 400);
          const slug = name.replace(/[^a-zA-Z0-9._-]+/g, '_').slice(0, 60) || 'proj';
          const base = 'projects/' + slug + '/';
          let txt = '@title ' + name + '\n@lang gez\n';
          for (let i = 0; i < photos.length; i++) {
            const ph = photos[i];
            const fname = (ph.name || ('page' + (i + 1) + '.jpg')).replace(/[^a-zA-Z0-9._-]/g, '_');
            const b64 = String(ph.data || '').replace(/\s/g, '');
            if (!b64) continue;
            const getSha = async () => { for (let k = 0; k < 3; k++) { const g = await gh({ headers: { Accept: 'application/vnd.github.object+json' } }); if (g.ok) return (await g.json()).sha; if (g.status === 404 && k === 2) return undefined; await new Promise(z => setTimeout(z, 400)); } };
            let r; for (let k = 0; k < 3; k++) { const sha = await getSha(); r = await gh({ method: 'PUT', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ message: 'photo ' + fname + ' [' + user.nick + ']', content: b64, sha }) }); if (r.ok || ![409, 422].includes(r.status)) break; await new Promise(z => setTimeout(z, 500)); }
            if (!r.ok) return reply({ error: 'upload', detail: fname }, 502);
            txt += '@page photos/' + fname + '\n(строка 1)\n(строка 2)\n\n';
          }
          const bytes = new TextEncoder().encode(txt); let bin = ''; for (let i = 0; i < bytes.length; i += 0x8000) bin += String.fromCharCode.apply(null, bytes.subarray(i, i + 0x8000));
          const r2 = await gh({ method: 'PUT', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ message: 'create project ' + name + ' [' + user.nick + ']', content: btoa(bin) }) });
          if (!r2.ok) return reply({ error: 'text.txt' }, 502);
          return reply({ ok: true, project: slug, pages: photos.length });
        }
        return reply({ error: 'not found' }, 404);
      }
      // all own dictionaries (for the main app)
      if (request.method === 'GET' && P[0] === 'dicts') {
        const ps = (await db.prepare('SELECT * FROM projects WHERE user_id=?1 AND deleted IS NULL').bind(user.id).all()).results, out = [];
        for (const p of ps) out.push(toDict(user, p, (await db.prepare('SELECT * FROM cards WHERE project_id=?1 ORDER BY id').bind(p.id).all()).results));
        return reply(out);
      }
      return reply({ error: 'not found' }, 404);
    } catch (e) {
      return reply({ error: 'unavailable', detail: String(e && e.message || e).slice(0, 200) }, 503);
    }
  },
};
