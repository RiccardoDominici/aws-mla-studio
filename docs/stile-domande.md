# Stile delle domande — come all'esame vero

Guida per scrivere e riscrivere le domande di `content/questions/*.json`.
Lo schema (campi, Select TWO/THREE, bilanciamento delle opzioni) resta quello di
`content/questions/README`; questa guida riguarda **come sono scritte**.

## Da dove vengono i numeri

Confronto fatto il 30/11/2026:

| Fonte | Testo della domanda (parole) | Opzione (parole) |
|---|---|---|
| Esempi ufficiali AWS (MLS-C01, 10 domande) | media 58, mediana 50, da 29 a 101 | 12 |
| Pratica pubblica (CertSafari, CertLand, Tutorials Dojo, 45 domande) | media 51, max 71 | 11–24 |
| Banco del sito prima della riscrittura (1218) | media 21, max 47 | 13 |

Racconti di chi ha sostenuto l'esame (blog e dev.to 2024–2026): scenari aziendali con
più vincoli in competizione, una parola chiave decide la risposta, due opzioni
chiaramente sbagliate e due plausibili, distrattori "tecnicamente possibili ma
sbagliati", alcune domande lunghe di proposito per consumare tempo.

Il gap è **il testo della domanda**, non le opzioni: le opzioni ufficiali sono già lunghe
quanto le nostre.

## Due origini, un solo stile

- **🌐 Vere (`origin: "esterna"`)**: adattate da domande ufficiali AWS o da pratica
  pubblica e gratuita. Si tiene scenario, vincoli e risposta; il testo si riscrive (il
  sito è pubblico, i testi originali sono protetti). `source` cita la fonte, per esempio
  `"Adattata da CertSafari (MLA-C01)"`. **Mai da siti di dump** (ExamTopics e simili):
  violano l'NDA dell'esame.
- **🤖 Generate (`origin: "ai"`)**: scritte da zero, ma con la struttura delle vere qui
  sotto. Chi studia non deve distinguerle dallo stile.

## Il testo della domanda

Tre parti, nell'ordine:

1. **Chi e cosa** — un attore generico ("A company", "An ML engineer", "A retail
   team") e la situazione attuale, con i dati concreti (volume, formato, dove stanno i
   dati, cosa usano oggi).
2. **I vincoli** — 2 o 3, ciascuno in una frase. **Ogni frase aggiunta deve essere un
   vincolo che elimina un distrattore preciso**: niente riempitivi per arrivare alla
   lunghezza.
3. **La domanda** — una riga finale separata: "Which solution will meet these
   requirements?", "What should the ML engineer do…?".

Lunghezza: per capitolo, **mediana 45–55 parole**, poche sotto le 30, qualcuna oltre 70.
È una distribuzione, non un minimo per domanda: una domanda di calcolo può restare corta.

Qualificatori in MAIUSCOLO (LEAST operational overhead, MOST cost-effective, LEAST
amount of time) **solo dove c'è un vero compromesso** tra le opzioni. Negli esempi
ufficiali compaiono in una domanda su dieci; non metterli ovunque.

Niente domande nozionistiche secche ("Which API starts…?", "Which technique does XGBoost
implement?"): diventano uno scenario in cui quella nozione decide la scelta.

## Le opzioni

- Lunghezza simile tra loro, **circa 8–18 parole**. Il controllo "la corretta non è la più
  lunga" resta valido.
- Sono **soluzioni o azioni complete**, anche in due passi ("Create an AWS Glue crawler…
  Then, author an AWS Glue ETL job…"), non nomi di servizi nudi.
- **Mai la giustificazione dentro l'opzione**: "…that scales to zero and bills per
  invocation" regala la risposta. L'opzione dice cosa fare, non perché è giusto.
- Distrattori: alternative reali, che un ingegnere potrebbe davvero scegliere, ciascuna
  sbagliata perché **viola esattamente uno dei vincoli** del testo. Tipico dell'esame:
  due opzioni quasi uguali che differiscono per un dettaglio (servizio gestito o
  self-managed, sincrono o asincrono, una configurazione).
- Niente distrattori assurdi o fuori tema (un job di Ground Truth per trasformare uno
  stream).

## La spiegazione (`explain`)

In italiano o inglese come nel resto del capitolo, 2–4 frasi: perché la corretta soddisfa
tutti i vincoli e **quale vincolo elimina ciascun distrattore plausibile**.

## Cosa non cambia mai in una riscrittura

`id` (i progressi in `localStorage` sono legati all'id), `chapter`, `lesson`, `domain`,
`task`, `exam`, `todo`; `origin` e `source` per le domande già adattate. Il concetto
verificato e la risposta corretta restano gli stessi. Numeri e limiti (MB, secondi,
quote) vengono dalla spiegazione esistente o dalla documentazione AWS, mai inventati.

## Esempio

Prima (21 parole, nozionistica, distrattori deboli):

> A payment company needs fraud scores in under 100 ms for each transaction, 24/7.
> Which deployment should it use?

Dopo (stile esame):

> A payment company scores every card transaction with an XGBoost model hosted on
> Amazon SageMaker AI. Transactions arrive around the clock at a steady rate of about
> 300 requests per second. The checkout flow must receive each fraud score in less than
> 100 ms, and the team does not want to manage servers or containers outside SageMaker.
>
> Which deployment option meets these requirements?
>
> A. Deploy a SageMaker real-time endpoint on provisioned instances with auto scaling.
> B. Deploy a SageMaker Serverless Inference endpoint with the maximum memory size.
> C. Deploy a SageMaker asynchronous endpoint and return results through Amazon SNS.
> D. Run the model in containers on Amazon ECS behind an Application Load Balancer.

B è il distrattore vicino (senza concorrenza riservata i cold start rompono i 100 ms,
e la memoria non c'entra); C viola la latenza; D viola il "non
gestire container fuori da SageMaker".
