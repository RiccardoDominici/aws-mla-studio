/* qbank-votes.js — voti sulle domande (online) ed esclusioni (locali).
 *
 * Voti: +1 "utile" / -1 "non utile", un voto per browser e per domanda, salvati
 * sul server (/api/votes, D1). Il votante è un UUID anonimo in localStorage.
 * Il proprio voto è anche in localStorage (chiave mla-voti): la card lo mostra
 * subito, senza aspettare la rete, e se l'API non risponde il voto resta locale
 * e viene rimandato al caricamento successivo.
 *
 * Esclusioni: una domanda, o tutto un capitolo, si nascondono dal banco (solo
 * in questo browser). Escludere UNA domanda conta anche come voto negativo
 * (-1) online; escludere un capitolo intero no: sarebbe un -1 a tappeto su
 * decine di domande che chi studia semplicemente non vuole ora.
 * Riammettere una domanda NON ritira il voto negativo: è un'opinione, non un filtro.
 *
 * Espone MLA.votes. Nessun DOM qui: lo disegna qbank-ui.js. */

(function () {
  'use strict';

  var API = 'api/votes';
  var KEY_MINE = 'mla-voti';         // { qid: 1 | -1, pending: { qid: 1|-1|0 } }
  var KEY_VOTER = 'mla-votante';
  var KEY_EXCL = 'mla-escluse';      // { questions: {qid:true}, chapters: {id:true} }

  var totals = {};                   // { qid: {up, down} } dal server
  var online = false;                // true dopo un GET riuscito

  /* ---------- localStorage tollerante ---------- */

  function read(key, fallback) {
    try {
      var raw = localStorage.getItem(key);
      var data = raw ? JSON.parse(raw) : null;
      return data && typeof data === 'object' ? data : fallback;
    } catch (err) {
      console.warn('[votes] localStorage illeggibile (' + key + '):', err);
      return fallback;
    }
  }

  function write(key, data) {
    try { localStorage.setItem(key, JSON.stringify(data)); }
    catch (err) { console.warn('[votes] salvataggio fallito (' + key + '):', err); }
  }

  function voterId() {
    var id = null;
    try { id = localStorage.getItem(KEY_VOTER); } catch (e) { /* ignorato */ }
    if (id && /^[0-9a-f-]{36}$/.test(id)) return id;
    id = (window.crypto && crypto.randomUUID) ? crypto.randomUUID()
      : 'xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx'.replace(/[xy]/g, function (c) {
        var r = Math.random() * 16 | 0;
        return (c === 'x' ? r : (r & 3) | 8).toString(16);
      });
    try { localStorage.setItem(KEY_VOTER, id); } catch (e) { /* ignorato */ }
    return id;
  }

  /* ---------- Voti ---------- */

  function mineAll() { return read(KEY_MINE, { pending: {} }); }

  /** Il mio voto su una domanda: 1, -1 o 0. */
  function mine(qid) { return mineAll()[qid] || 0; }

  /** Voti del server per una domanda, con il mio voto già incluso se in attesa. */
  function totalsOf(qid) {
    var t = totals[qid] || { up: 0, down: 0 };
    return { up: t.up, down: t.down, score: t.up - t.down };
  }

  function post(qid, v) {
    return fetch(API, {
      method: 'POST',
      headers: { 'content-type': 'application/json' },
      body: JSON.stringify({ q: qid, voter: voterId(), v: v })
    }).then(function (res) {
      if (!res.ok) throw new Error('HTTP ' + res.status);
      return res.json();
    });
  }

  /** Invia i voti rimasti in sospeso (rete assente al momento del voto). */
  function flushPending() {
    var data = mineAll();
    var pend = data.pending || {};
    Object.keys(pend).forEach(function (qid) {
      post(qid, pend[qid]).then(function (t) {
        var d = mineAll();
        if (d.pending && d.pending[qid] === pend[qid]) { delete d.pending[qid]; write(KEY_MINE, d); }
        totals[qid] = { up: t.up, down: t.down };
      }).catch(function () { /* riproverà al prossimo caricamento */ });
    });
  }

  /**
   * Scarica i totali. Risolve sempre (mai rifiuta): senza rete i totali restano
   * vuoti e `online` false, la pagina funziona lo stesso.
   */
  function load() {
    return fetch(API, { cache: 'no-store' })
      .then(function (res) {
        if (!res.ok) throw new Error('HTTP ' + res.status);
        return res.json();
      })
      .then(function (json) {
        totals = json && typeof json === 'object' ? json : {};
        online = true;
        flushPending();
      })
      .catch(function (err) {
        online = false;
        console.warn('[votes] totali non disponibili:', err.message);
      });
  }

  /**
   * Registra il mio voto. Votare di nuovo lo stesso valore lo ritira.
   * Ritorna una Promise col nuovo voto effettivo; i totali locali si aggiornano
   * subito (ottimismo), poi si allineano alla risposta del server.
   */
  function vote(qid, v) {
    var data = mineAll();
    data.pending = data.pending || {};
    var prev = data[qid] || 0;
    var next = prev === v ? 0 : v;

    var t = totals[qid] || { up: 0, down: 0 };
    t = { up: t.up, down: t.down };
    if (prev === 1) t.up--; if (prev === -1) t.down--;
    if (next === 1) t.up++; if (next === -1) t.down++;
    totals[qid] = t;

    if (next) data[qid] = next; else delete data[qid];
    data.pending[qid] = next;
    write(KEY_MINE, data);

    return post(qid, next).then(function (srv) {
      totals[qid] = { up: srv.up, down: srv.down };
      var d = mineAll();
      if (d.pending && d.pending[qid] === next) { delete d.pending[qid]; write(KEY_MINE, d); }
      return next;
    }).catch(function (err) {
      console.warn('[votes] voto salvato solo in locale, riproverò:', err.message);
      return next;
    });
  }

  /* ---------- Esclusioni ---------- */

  function exclAll() {
    var d = read(KEY_EXCL, { questions: {}, chapters: {} });
    d.questions = d.questions || {};
    d.chapters = d.chapters || {};
    return d;
  }

  var exclusions = {
    /** Vero se la domanda è nascosta, da sola o perché lo è il suo capitolo. */
    isExcluded: function (q, snap) {
      var d = snap || exclAll();
      return !!d.questions[q.id] || !!d.chapters[q.chapter];
    },
    questionExcluded: function (qid) { return !!exclAll().questions[qid]; },
    chapterExcluded: function (chapterId) { return !!exclAll().chapters[chapterId]; },
    snapshot: exclAll,

    /** Esclude una domanda e le dà un voto negativo. */
    excludeQuestion: function (qid) {
      var d = exclAll();
      d.questions[qid] = true;
      write(KEY_EXCL, d);
      if (mine(qid) !== -1) return vote(qid, -1);
      return Promise.resolve(-1);
    },
    /** Riammette una domanda (il voto negativo resta). */
    restoreQuestion: function (qid) {
      var d = exclAll();
      delete d.questions[qid];
      write(KEY_EXCL, d);
    },
    excludeChapter: function (chapterId) {
      var d = exclAll();
      d.chapters[chapterId] = true;
      write(KEY_EXCL, d);
    },
    restoreChapter: function (chapterId) {
      var d = exclAll();
      delete d.chapters[chapterId];
      write(KEY_EXCL, d);
    },
    /** Quante domande sono nascoste, su un insieme dato. */
    count: function (questions) {
      var d = exclAll();
      return questions.filter(function (q) { return exclusions.isExcluded(q, d); }).length;
    }
  };

  window.MLA = window.MLA || {};
  window.MLA.votes = {
    load: load,
    vote: vote,
    mine: mine,
    totalsOf: totalsOf,
    isOnline: function () { return online; },
    exclusions: exclusions
  };
})();
