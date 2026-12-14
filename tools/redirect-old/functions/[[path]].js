// Vecchio dominio mla-c01-studio.pages.dev → mla-studio.pages.dev.
//
// Le pagine (richieste di navigazione HTML) ricevono una pagina minima che porta
// con sé i progressi in localStorage (chiavi `mla-*`) nel frammento dell'URL,
// dove migrate.js del nuovo sito li importa. Tutto il resto (audio, JSON, API,
// link senza browser) riceve un 301 diretto. Percorso e query restano uguali.
const NEW_ORIGIN = 'https://mla-studio.pages.dev';

export function onRequest({ request }) {
  const url = new URL(request.url);
  const target = NEW_ORIGIN + url.pathname + url.search;
  const accept = request.headers.get('Accept') || '';
  if (request.method !== 'GET' || !accept.includes('text/html')) {
    return Response.redirect(target, 301);
  }
  const html = `<!DOCTYPE html>
<html lang="it"><head><meta charset="utf-8">
<meta name="robots" content="noindex">
<link rel="canonical" href="${target}">
<title>MLA Studio si è spostato</title>
<noscript><meta http-equiv="refresh" content="0; url=${target}"></noscript>
<script>
(function () {
  var target = ${JSON.stringify(target)};
  try {
    var data = {}, n = 0;
    for (var i = 0; i < localStorage.length; i++) {
      var k = localStorage.key(i);
      if (k.indexOf('mla-') === 0) { data[k] = localStorage.getItem(k); n++; }
    }
    if (n) target += '#mla-migrate=' + encodeURIComponent(JSON.stringify(data));
  } catch (e) { /* senza localStorage si reindirizza e basta */ }
  location.replace(target);
})();
</script></head>
<body><p>MLA Studio ora è su <a href="${target}">${NEW_ORIGIN.replace('https://', '')}</a>.</p></body></html>`;
  return new Response(html, {
    headers: { 'Content-Type': 'text/html; charset=utf-8', 'Cache-Control': 'no-store' },
  });
}
