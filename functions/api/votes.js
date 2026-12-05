// API dei voti sulle domande del banco (D1, binding VOTES_DB).
//
//   GET  /api/votes                 → { "<qid>": { up, down }, ... }  (solo domande votate)
//   POST /api/votes {q, voter, v}   → v = 1 (utile), -1 (non utile), 0 (ritira il voto)
//                                     risponde con { q, up, down } aggiornati
//
// Un voto per votante e domanda (chiave primaria): rivotare lo sostituisce.
// `voter` è un UUID anonimo generato dal browser. Non c'è autenticazione: è un
// sito di studio personale, il controllo serve contro i dati malformati e contro
// la crescita incontrollata della tabella, non contro chi vuole truccare i voti.

const QID = /^[a-z0-9][a-z0-9-]{2,39}$/;
const VOTER = /^[0-9a-f-]{36}$/;
const MAX_BODY = 512;

const json = (body, status = 200, extra = {}) =>
  new Response(JSON.stringify(body), {
    status,
    headers: { 'content-type': 'application/json; charset=utf-8', ...extra }
  });

export async function onRequestGet({ env }) {
  if (!env.VOTES_DB) return json({ error: 'database non configurato' }, 503);
  const { results } = await env.VOTES_DB
    .prepare('SELECT qid, SUM(v = 1) AS up, SUM(v = -1) AS down FROM votes GROUP BY qid')
    .all();
  const out = {};
  for (const r of results) out[r.qid] = { up: r.up, down: r.down };
  return json(out, 200, { 'cache-control': 'no-store' });
}

export async function onRequestPost({ request, env }) {
  if (!env.VOTES_DB) return json({ error: 'database non configurato' }, 503);

  const raw = await request.text();
  if (raw.length > MAX_BODY) return json({ error: 'richiesta troppo grande' }, 413);
  let body;
  try { body = JSON.parse(raw); } catch { return json({ error: 'JSON non valido' }, 400); }

  const { q, voter, v } = body || {};
  if (typeof q !== 'string' || !QID.test(q)) return json({ error: 'id domanda non valido' }, 400);
  if (typeof voter !== 'string' || !VOTER.test(voter)) return json({ error: 'votante non valido' }, 400);
  if (v !== 1 && v !== -1 && v !== 0) return json({ error: 'voto non valido' }, 400);

  if (v === 0) {
    await env.VOTES_DB.prepare('DELETE FROM votes WHERE qid = ?1 AND voter = ?2').bind(q, voter).run();
  } else {
    await env.VOTES_DB
      .prepare('INSERT INTO votes (qid, voter, v, ts) VALUES (?1, ?2, ?3, ?4) ' +
        'ON CONFLICT (qid, voter) DO UPDATE SET v = excluded.v, ts = excluded.ts')
      .bind(q, voter, v, Date.now())
      .run();
  }

  const row = await env.VOTES_DB
    .prepare('SELECT COALESCE(SUM(v = 1), 0) AS up, COALESCE(SUM(v = -1), 0) AS down FROM votes WHERE qid = ?1')
    .bind(q)
    .first();
  return json({ q, up: row.up, down: row.down });
}

export const onRequest = ({ request }) =>
  json({ error: 'metodo non consentito' }, 405, { allow: 'GET, POST' });
