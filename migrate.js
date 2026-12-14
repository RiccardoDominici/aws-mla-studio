/* migrate.js — importa i progressi arrivati dal vecchio dominio.
 *
 * mla-c01-studio.pages.dev ora reindirizza qui. localStorage è legato al
 * dominio, quindi il vecchio sito passa le sue chiavi `mla-*` nel frammento
 * (#mla-migrate=<JSON>): il frammento non arriva mai al server. Va caricato
 * prima degli altri script, così tracker e banco domande leggono già i dati.
 * Una chiave già presente qui non viene sovrascritta: vince il dato locale.
 */
(function () {
  var PREFIX = '#mla-migrate=';
  var hash = location.hash;
  if (hash.indexOf(PREFIX) !== 0) return;
  try {
    var data = JSON.parse(decodeURIComponent(hash.slice(PREFIX.length)));
    Object.keys(data).forEach(function (key) {
      if (key.indexOf('mla-') !== 0 || typeof data[key] !== 'string') return;
      if (localStorage.getItem(key) === null) localStorage.setItem(key, data[key]);
    });
  } catch (e) { /* dati illeggibili: si prosegue senza importare */ }
  history.replaceState(null, '', location.pathname + location.search);
})();
