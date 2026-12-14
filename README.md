# MLA Studio

Sito di studio interattivo per l'esame **AWS Certified Machine Learning Engineer – Associate (MLA-C02)** — appunti in italiano, audio-lezioni con sintesi vocale locale, slide sincronizzate, quiz e tracciamento dei progressi.

Sito: https://mla-studio.pages.dev

Appunti e sito web a cura di Riccardo Dominici.

## Contenuti

14 capitoli + 1 scheda di ripasso last-minute, organizzati in 3 aree. I capitoli 8-14 approfondiscono quelli di base (per esempio il 12 approfondisce il 6) e stanno accanto a quello che approfondiscono in mappa:

| Area | Capitoli |
|------|----------|
| Fondamenti | 1. Guida all'esame · 2. Data Preparation for ML · 8. Dati in profondità |
| Pratica MLOps | 3. Sviluppo modelli ML · 4. Deployment e orchestrazione · 5. Monitoraggio e sicurezza · 9. Training avanzato · 10. Infrastruttura e CI/CD · 11. Costi e sicurezza |
| Applicazioni | 6. GenAI su AWS: Bedrock e RAG · 7. Strategia d'esame e casi pratici · 12. GenAI: RAG avanzato · 13. Agenti e valutazione · 14. Servizi AI |
| Ripasso | Scheda rapida pre-esame (servizi AWS, trappole, checklist) |

Ogni capitolo ha 4 schede: **Lezione guidata** (audio + slide + trascrizione karaoke), **Riassunto** (con le fonti online), **Parole chiave**, **Quiz**. Un capitolo senza file mostra "contenuti in arrivo".

In più, un **banco domande** con risposta singola e multipla, filtri, simulazioni a tempo per MLA-C02 e MLA-C01 e spiegazione per ogni domanda. Conteggi di domande, minuti di audio e capitoli con audio si calcolano al caricamento e compaiono in home: questo file non li riporta.

Il sito è pensato per l'esame MLA-C02 (beta dal 29/09/2026, GA prevista a inizio 2027), che porta GenAI, RAG e agenti in tutti i domini. La precedente MLA-C01 (in inglese fino al 28/09/2026) resta coperta: i capitoli segnalano cosa vale solo per l'una o per l'altra guida.

Lo stato della copertura rispetto all'esame è in `docs/TODO.md` (generato da `docs/todo.json`).

## Caratteristiche

- **Mappa SVG** dei capitoli con stato di avanzamento (da fare / in corso / completato)
- **Audio-lezioni TTS** in italiano con i termini tecnici in inglese (Qwen3-TTS, voce femminile clonata, sintesi locale — nessun servizio esterno)
- **Slide sincronizzate** con l'audio: navigare le slide sposta il punto di ascolto
- **Slide con schemi**: oltre alle parole chiave, tabelle comparative, flussi,
  alberi di decisione, matrici di confusione e grafici — disegnati in DOM e SVG
  dal tema carta-penna, senza immagini né dipendenze
- **Player custom**: play/pausa, ±10s, barra con marcatori slide, velocità di riproduzione
- **Trascrizione karaoke**: highlight in tempo reale, auto-scroll, click sulla frase = seek
- **Formule** composte in MathML nativo (offline, zero CDN), con fallback Unicode
- **Quiz** di fine capitolo + **tracker** dei progressi in `localStorage`
- **Banco domande** (`domande.html`): domande filtrabili per capitolo, difficoltà,
  stato (da fare / sbagliate / corrette / segnate ★), origine (🤖 generate dal sito /
  🌐 adattate da pratica online) e ricerca testuale, con selezione multipla
  per ogni riga di filtro, feedback
  immediato e spiegazione; **simulazione d'esame** a tempo con punteggio e correzione
- **Slide ↔ domande**: dopo la risposta, "Rivedi la spiegazione" apre la slide della
  lezione che insegna il concetto; dalla slide, "✍️ Allenati sulle domande di questa
  slide (N)" apre il banco filtrato sulle domande che rimandano lì
  (`domande.html?lesson=<capitolo>:<slide>`), anche quelle di altri capitoli
- **Flashcards** (`trappole.html`): trappole d'esame, regole, numeri e metodi
  evidenziati nelle slide dei capitoli, raccolti in un mazzo solo con ricerca,
  filtro per capitolo e per tipo, e link alla slide originale
- 100% statico, zero build, zero dipendenze: funziona su qualsiasi hosting statico

## Uso locale

Serve un server HTTP (il `fetch` dei JSON non funziona da `file://`):

```bash
cd aws-mla-studio
python3 -m http.server 8000
# apri http://localhost:8000
```

## Audio e richieste Range

Il player posiziona l'audio impostando `currentTime` (±10s, slider, click sulla trascrizione). Il browser può farlo solo se ottiene dal server porzioni del file tramite l'header HTTP `Range`. Cloudflare Pages però serve gli asset statici ignorando quell'header: risponde sempre `200` con il file intero, e Chrome considera l'audio non seekable (ogni salto torna a 0).

Per questo il progetto contiene:

- `functions/audio/[[path]].js`: una Pages Function che risponde a `/audio/*` con `206` e `416` secondo lo standard, leggendo il file dall'asset binding;
- `_routes.json`: limita l'esecuzione della Function ai soli percorsi `/audio/*`, tutto il resto resta statico.

`python3 -m http.server` non supporta `Range`, quindi per provare il seek in locale usa wrangler, che esegue anche la Function:

```bash
npx wrangler pages dev .
# apri http://localhost:8788
```

## Struttura

```
├── index.html            # home: mappa SVG + progressi
├── chapter.html          # pagina capitolo (4 schede)
├── domande.html          # banco domande filtrabile + simulazione d'esame
├── trappole.html         # flashcards: trappole, regole e numeri delle slide
├── app.js                # registro dei 14 capitoli + loader (content/chapters/<id>.json)
├── map.js                # mappa SVG (desktop) o elenco (telefono)
├── chapter.js            # lezione: player, slide, karaoke, formule MathML
├── visuals.js            # schemi delle slide: schede, tabelle, flussi, grafici
├── quiz.js               # quiz di fine capitolo
├── qbank.js              # banco domande: caricamento, filtri, stato (dati)
├── qbank-ui.js           # banco domande: rendering, modalità studio/esame
├── trappole.js           # estrazione e rendering di trappole, regole e numeri
├── stats.js              # numeri della home: domande, minuti di audio, capitoli con audio
├── tracker.js            # progressi in localStorage (chiave: mla-progress)
├── migrate.js            # importa i progressi arrivati dal vecchio dominio
├── style.css             # tema carta-penna leggibile
├── _routes.json          # Cloudflare Pages: solo /audio/* passa dalla Function
├── functions/
│   └── audio/[[path]].js # Pages Function: richieste Range per l'audio
├── content/
│   ├── chapters/         # un file per capitolo: <id>.json (+ quick-ref.json)
│   ├── timing.json       # mappa tempo→frase→slide per il player (generato)
│   ├── questions/        # banco domande: un JSON per capitolo + contratto
│   └── README            # contratto v2 dei capitoli
├── audio/
│   ├── *.mp3             # audio-lezioni (gli unici file serviti dal player)
│   └── manifest.json     # hash del copione sintetizzato per ogni capitolo
└── tools/
    ├── make_timing.py            # rigenera content/timing.json (narrazioni → slide)
    ├── tts_batch.py              # sintesi vocale: cache per frase, verifica Whisper, --stale
    ├── tts_engine.py             # motore TTS (Qwen3-TTS 1.7B, voce clonata)
    ├── tts_text.py               # forma parlata per la voce (create_endpoint, model.tar.gz)
    ├── tts_verify.py             # Whisper riascolta ogni frase e la confronta col testo
    ├── check_sync.py             # verifica timing.json sull'mp3 vero, frase per frase
    ├── apply_slides.py           # applica bullet arricchiti senza toccare la narrazione
    ├── check_slides.py           # schema degli schemi, narrazione intatta, leggibilità
    ├── prune_echoes.mjs          # toglie dal JSON le schede che ripetono uno schema
    ├── slide_specs/              # specifiche degli schemi, una per capitolo
    ├── check_questions.py        # schema + bias di lunghezza del banco domande
    ├── check_answer_keys.py      # cerca chiavi `answer` puntate all'opzione errata
    ├── check_coverage.py         # ogni voce di docs/todo.json è spiegata e allenata?
    ├── check_traps.mjs           # flashcards estratte dalle slide, coerenti
    └── deploy.sh                 # pubblica su Cloudflare Pages senza i .wav
```

## Narrazione, timing e sintesi vocale

Ogni slide ha il suo testo parlato (`narration`); il copione `script` è l'unione delle narrazioni.

- **Sintesi** con `tools/tts_batch.py`: Qwen3-TTS 1.7B via mlx-audio, voce clonata dal clip
  italiano di persona4 (`PERSONA4_SRC`, default `../persona4/src`). Legge in italiano e pronuncia
  in inglese i termini tecnici, senza spezzare la frase. Ogni frase si sintetizza a parte, si
  tolgono i silenzi ai bordi e Whisper la riascolta: se il testo non torna (parole italiane o
  inglesi storpiate, frase troncata, ripetizioni) si riprova con un altro seme, fino a 4 volte.
  Le frasi restano in cache (`.tts-cache/`, ignorata da git): un'interruzione riprende da dove
  era, e un capitolo modificato risintetizza solo le frasi cambiate.

  ```bash
  /opt/homebrew/bin/python3.12 -m venv .venv-tts
  .venv-tts/bin/pip install mlx-audio==0.4.5 mlx-whisper soundfile structlog numpy
  .venv-tts/bin/python tools/tts_batch.py --stale --dry-run      # quali capitoli cambierebbero
  .venv-tts/bin/python tools/tts_batch.py --stale                # copione o voce cambiati
  .venv-tts/bin/python tools/tts_batch.py --chapter quick-ref    # un capitolo
  ```

- **Timing**: `audio/manifest.json` registra per ogni capitolo copione, voce, durata esatta di
  ogni frase (`sentence_sec`) e le frasi rimaste sotto soglia (`unverified`, da riascoltare).
  `tools/make_timing.py` (lanciato da solo dopo ogni capitolo) ricava da lì `content/timing.json`:
  ogni frase dura quanto il suo audio, più 0,25 s di pausa. Senza quelle durate ripiega sulla
  stima in proporzione ai caratteri, che sbaglia di parecchi secondi, e lo dice nel log.

- **Verifica** con `tools/check_sync.py <id>`: taglia dall'mp3 ogni intervallo del timing, lo fa
  trascrivere a Whisper e controlla che contenga la sua frase e che le pause siano silenzio.

> Nota: i file `.wav` intermedi della sintesi vocale **non** sono nel repo (vedi `.gitignore`):
> il player usa solo gli `.mp3`.

## Schemi delle slide

Accanto alle parole chiave, ogni slide porta schemi veri: tabelle comparative,
flussi di pipeline, alberi di decisione, matrici di confusione, grafici a curve,
architetture a livelli. Il renderer è `visuals.js`: puro DOM e SVG, palette del
tema, nessuna immagine da caricare e niente da buildare.

Il contenuto vive nei `bullets` della slide (contratto in `content/README`):
accanto alle stringhe, oggetti con un `kind` (`table`, `flow`, `tree`, `matrix`,
`scaling`, `stats`, `note`...). Le stringhe vengono comunque rese come schede,
con il termine evidenziato quando il formato è `termine: definizione`.

**Arricchire le slide non tocca la narrazione.** L'audio è sintetizzato dalle
narrazioni, quindi si può lavorare sugli schemi senza risintetizzare nulla; il
controllo automatico impedisce di rompere questa regola per sbaglio:

```bash
python3 tools/apply_slides.py content/chapters/ch3-model-dev.json tools/slide_specs/ch3-model-dev.py
python3 tools/check_slides.py content/chapters/*.json
```

`check_slides.py` confronta il capitolo con la versione in git (`--base`, default
`HEAD`) e fallisce se `narration`, `title` o `script` sono cambiati: sono i campi
che legano slide, timing e mp3. Segnala anche schemi scritti male, slide troppo
piene e — come avviso, non errore — i bullet che ripetono lo schema invece di
aggiungere qualcosa.

Le specifiche in `tools/slide_specs/` sono la fonte di verità degli schemi: si
modifica il `.py`, si riapplica, e il JSON si rigenera da lì.

Una scheda che ripete parola per parola uno schema della stessa slide non viene
mostrata: `visuals.js` la nasconde, e `check_slides.py` la segnala. Per toglierla
anche dal dato (e non solo dalla vista) c'è:

```bash
node tools/prune_echoes.mjs --dry-run content/chapters/*.json
node tools/prune_echoes.mjs content/chapters/*.json
```

Lo script usa la stessa funzione del renderer, quindi non può divergere da ciò
che l'utente vede. Restano sempre le schede che portano un distinguo o una
conseguenza (`non`, `invece`, `solo`, `tranello`...): quelle aggiungono qualcosa
anche quando le parole coincidono.

## Banco domande

Ogni capitolo ha il suo file in `content/questions/<id>.json`. Il banco mostra le domande
singole e quelle a risposta multipla (tutto-o-niente, come all'esame). Due preset avviano una
simulazione a tempo: quella MLA-C02 e quella MLA-C01, con i pesi dei domini di ciascun esame.

Controllo di copertura rispetto alla to-do dell'esame:

```bash
python3 tools/check_coverage.py      # una riga per voce e riepilogo per gruppo
```

Domande in stile esame in `content/questions/<capitolo>.json`,
una per file secondo il contratto in `content/questions/README`. La pagina
`domande.html` le filtra per capitolo, difficoltà, stato, origine e testo libero
(con selezione multipla per riga: OR dentro la riga, AND tra righe); le
pagine capitolo linkano il proprio sottoinsieme con `domande.html?ch=<id>`.
Sotto ogni slide della lezione guidata il pulsante "✍️ Allenati sulle domande di
questa slide (N)" apre `domande.html?lesson=<id>:<N slide>`: le domande di tutto il
banco il cui `lesson` punta a quella slide (comprese le `approx`), con un riquadro
in cima per tornare alla slide o togliere il filtro. Il pulsante manca sulle slide
senza domande; il banco si carica dopo il render della lezione, senza rallentarla.
Risposte e domande segnate stanno in `localStorage` (chiave `mla-domande`,
separata dai progressi del corso).

Le domande sono **di pratica**, elaborate sulla exam guide ufficiale AWS e sulla
documentazione pubblica: non sono domande reali d'esame.

Dopo ogni modifica al banco, verifica schema e qualità:

```bash
python3 tools/check_questions.py content/questions/*.json
```

Oltre allo schema, lo script controlla che la risposta corretta non sia
riconoscibile dalla sola lunghezza — il difetto tipico dei banchi generati, che
insegna a scegliere "la risposta più lunga" invece del concetto.

Un secondo controllo cerca il difetto più grave, cioè la chiave `answer` che
punta all'opzione sbagliata mentre tutto il resto è scritto bene:

```bash
python3 tools/check_answer_keys.py content/questions/*.json
```

Usa la spiegazione come oracolo indipendente e segnala le incoerenze; le
segnalazioni vanno lette a mano, perché include falsi positivi.

## Flashcards

`trappole.html` (flashcards) non ha un archivio da mantenere: `trappole.js` legge i JSON dei
capitoli e raccoglie quello che le slide già mettono in evidenza.

- i bullet `kind: "note"` diventano schede "Trappola" o "Regola";
- le stringhe che iniziano con `Tranello`, `Trappola`, `Attenzione`,
  `Da non confondere`, `Regola`, `Ricorda`, `Trucco`… vengono lette con la
  stessa regola di `visuals.js` (titolo + testo);
- i blocchi `kind: "stats"` diventano "Numeri" da ricordare;
- sulle slide di metodo (titolo con "metodo", "checklist", "mapping", "pattern",
  "numeri da memorizzare") si aggiungono i passi dei flussi e le tabelle.

La distinzione tra trappola e regola è lessicale e chiusa, quindi stabile: un
titolo con "tranello", "trappola", "limite", "errore", "da non confondere"…
finisce tra le trappole, tutto il resto tra le regole. In caso di dubbio resta
tra le regole, mai fuori. La pagina ha ricerca, filtro per capitolo e per tipo,
e ogni scheda apre la slide originale (`chapter.html?id=<capitolo>&slide=N`).
Il capitolo 1 resta fuori: è la guida all'esame (metodo di studio), non
contenuto di certificazione.

Il controllo automatico esegue la stessa estrazione in Node e verifica che ogni
elemento punti a una slide esistente e che le trappole note restino riconosciute:

```bash
node tools/check_traps.mjs
```

## Voti e esclusioni (banco domande)

- **Voti**: 👍/👎 dopo aver risposto, un voto per browser e domanda, salvati online in un
  database **D1** (`mla-votes`, binding `VOTES_DB` in `wrangler.toml`) tramite la Function
  `functions/api/votes.js`. Lo schema è in `migrations/`; per applicarlo:
  `npx wrangler d1 migrations apply mla-votes --remote`. Il votante è un UUID anonimo in
  localStorage.
- **Esclusioni**: una domanda o un intero capitolo si nascondono (solo in quel browser).
  Escludere una singola domanda conta anche come voto negativo; escludere un capitolo no.
- **Use case**: categoria del filtro «Tipo» per le domande nel formato dell'esame vero
  (scenario, riga vuota, domanda; almeno 40 parole). Si riconosce dal testo, non è un
  campo dei JSON, e convive con singola/multipla.
- Prova locale con il database: `npx wrangler pages dev . --d1 VOTES_DB=<id>`.

## Deploy

Deploy su **Cloudflare Pages** (progetto `mla-studio`, solo file necessari, `.wav` esclusi):

```bash
tools/deploy.sh
```

Lo script copia il solo sito in una cartella temporanea e pubblica quella. Serve
perché `wrangler pages deploy .` carica tutta la cartella e Pages rifiuta i file
oltre 25 MiB: in `audio/` restano i `.wav` della sintesi TTS (fino a ~120 MiB
l'uno), che il player non usa — gli bastano gli `.mp3`. Restano fuori anche
`.git`, `.tts-cache`, `tools/`, `docs/` e i dotfile di lavoro.

Solo la prima volta, per creare il progetto:

```bash
npx wrangler pages project create mla-studio
```

### Vecchio indirizzo

`mla-c01-studio.pages.dev` (vecchio progetto `mla-c01-studio`) reindirizza a
`mla-studio.pages.dev` mantenendo percorso e query: `tools/redirect-old/` contiene
la Function che lo fa e il suo `deploy.sh`. Le pagine passano anche i progressi in
`localStorage` (chiavi `mla-*`, legate al dominio) nel frammento dell'URL, e
`migrate.js` li importa sul nuovo dominio senza sovrascrivere dati già presenti.
Audio, JSON e API ricevono un semplice 301.

## Fonti dei contenuti

Exam guide ufficiale https://aws.amazon.com/certification/certified-machine-learning-engineer-associate/,
AWS Skill Builder https://skillbuilder.aws/learn, documentazione SageMaker / Bedrock / Glue
(dettaglio completo nella sezione Fonti della home).
