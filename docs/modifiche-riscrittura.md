# Riscrittura in formato esame: domande con premessa o concetto cambiato

La riscrittura mantiene id, chiave e metadati. Qui sono elencate le domande in cui è cambiato anche
**cosa** viene chiesto, perché l'originale era sbagliato, superato o ambiguo. Da ricontrollare per prime.

## Capitolo 2

| Id | Cosa è cambiato |
|---|---|
| ch2-q04 | Glue non è destinazione delle S3 Event Notifications: la soluzione è Lambda. |
| ch2-q12 | Latenza portata a «pochi secondi»; il distrattore Firehose ha un buffer esplicito di 5 minuti. |
| ch2-q14 | Ora 2→4 shard con chiave ben distribuita e vincolo di modalità provisioned. |
| ch2-q15 | Parquet tramite record format conversion di Firehose, pulizia con Lambda. |
| ch2-q16 | Tolto «Studio Classic»; il discriminante è l'export verso SageMaker Pipelines. |
| ch2-q28 | Da «perché» a «quale approccio»; tolto il target encoding dai distrattori. |
| ch2-q34 | Fissata sulle label del dataset (metrica pre-training). |
| ch2-q36 | Da «cosa è andato storto» a «cosa fare». |
| ch2-ext11 | Tolta la lineage, che non fa parte del data profile. |
| ch2-ext12 | DataBrew non ha un trigger nativo su eventi S3: serve Lambda. |
| ch2-ext13 | I workgroup Athena non limitano la concorrenza: ora limite sui dati scansionati per query. |
| ch2-ext18 | Da «cosa succede ai record scaduti» a «come ottenere la scadenza a 24 ore». |
| ch2-b01 | Lo scenario superava il limite di cambi di modalità: ora chiede il rimedio. |
| ch2-b04 | «Letto due volte l'anno» diventa «al massimo una volta l'anno». |
| ch2-b08 | La documentazione è contraddittoria sugli augmented manifest: ora manifest semplice. |
| ch2-b21 | Mechanical Turk escluso dallo scenario; le corrette sono workforce private e vendor. |
| ch2-b24 | La seconda risposta corretta verifica un fatto diverso (nodo di destinazione ed esecuzione del job). |
| ch2-b28 | Aggiunto il vincolo sul segno della metrica, perché resti una sola risposta. |
