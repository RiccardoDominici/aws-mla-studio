"""Controllo automatico di una frase sintetizzata: Whisper la riascolta e la confronta col testo.

Serve a scartare le frasi uscite male dal TTS (parole storpiate, in italiano o nei termini
tecnici inglesi, frasi troncate, ripetizioni in loop) prima che finiscano nell'mp3.

Il confronto è sulle sole lettere e cifre, minuscole, senza spazi né punteggiatura:
così "auto scaling" e "autoscaling", o "ECR" e "e CR", contano come uguali e il punteggio
misura davvero cosa si sente, non come Whisper decide di scriverlo.
"""

import difflib
import re
import unicodedata

WHISPER_REPO = "mlx-community/whisper-large-v3-turbo"
SAMPLE_RATE = 16000  # Whisper lavora a 16 kHz

# Soglie: sotto MIN_SCORE la frase si rigenera; fuori dall'intervallo di velocità
# (caratteri del testo al secondo di audio) è troncata o allungata da un loop. Il minimo è
# basso perché le sigle ("AWS", "ECR") si leggono lettera per lettera.
MIN_SCORE = 0.90
MIN_CPS, MAX_CPS = 6.0, 22.0
# Ogni termine tecnico deve ritrovarsi nella trascrizione: la somiglianza dell'intera frase
# perdona un termine storpiato ("endpoint" -> "headpoint" costa il 2% in una frase lunga).
MIN_TERM_SCORE = 0.85
# Versione del controllo: le frasi in cache verificate con una versione precedente si riverificano.
CHECK_VERSION = 3
# Dalla versione 2 in poi il controllo è almeno così severo: una frase promossa da allora resta valida.
ACCEPTED_SINCE = 2

TOKEN = re.compile(r"[A-Za-z0-9][A-Za-z0-9._/+-]*[A-Za-z0-9]")


_UNITS = ["zero", "uno", "due", "tre", "quattro", "cinque", "sei", "sette", "otto", "nove",
          "dieci", "undici", "dodici", "tredici", "quattordici", "quindici", "sedici",
          "diciassette", "diciotto", "diciannove"]
_TENS = ["", "", "venti", "trenta", "quaranta", "cinquanta", "sessanta", "settanta", "ottanta", "novanta"]


def number_words(n):
    """Un intero 0..999999 in parole italiane, come le scrive il copione (dieci, ventotto, duemila)."""
    if n < 20:
        return _UNITS[n]
    if n < 100:
        tens, unit = divmod(n, 10)
        word = _TENS[tens]
        if unit in (1, 8):
            word = word[:-1]
        return word + (_UNITS[unit] if unit else "")
    if n < 1000:
        hundreds, rest = divmod(n, 100)
        head = "cento" if hundreds == 1 else _UNITS[hundreds] + "cento"
        return head + (number_words(rest) if rest else "")
    thousands, rest = divmod(n, 1000)
    head = "mille" if thousands == 1 else number_words(thousands) + "mila"
    return head + (number_words(rest) if rest else "")


def _spell_numbers(text):
    """Cifre in parole: "10 istanze" e "dieci istanze" si confrontano uguali (2.000 = 2000)."""
    def repl(m):
        n = int(m.group(0).replace(".", ""))
        return number_words(n) if n < 1_000_000 else m.group(0)
    return re.sub(r"\d{1,3}(?:\.\d{3})+(?!\d)|\d+", repl, text)


def letters(text):
    """Solo lettere e cifre, minuscole e senza accenti; i numeri scritti in parole."""
    # Whisper scrive "%" dove la voce dice "per cento": si confronta la forma parlata.
    text = text.replace("%", " per cento ")
    text = unicodedata.normalize("NFKD", _spell_numbers(text).lower())
    text = "".join(c for c in text if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]", "", text)


def similarity(expected, heard):
    """Somiglianza 0..1 tra il testo atteso e la trascrizione."""
    a, b = letters(expected), letters(heard)
    if not a or not b:
        return 0.0
    return difflib.SequenceMatcher(None, a, b, autojunk=False).ratio()


def technical_terms(text):
    """Sigle, nomi con maiuscole interne o cifre, identificatori puntati: SageMaker, ECR, ml.c5."""
    terms = []
    for tok in TOKEN.findall(text):
        if (re.search(r"[0-9]", tok) and re.search(r"[A-Za-z]", tok)
                or re.search(r"[A-Z].*[A-Z]", tok) or re.search(r"[a-z]\.[a-z]", tok)):
            if tok not in terms:
                terms.append(tok)
    return terms


def term_score(term, heard):
    """Quanto bene il termine si ritrova in un tratto della trascrizione (0..1).

    Una sigla letta in inglese ("ECS" = i-si-es) il Whisper italiano la scrive con la I
    ("ICS"): per le sigle in maiuscolo vale anche la variante con I al posto di E.
    """
    variants = [term]
    if re.fullmatch(r"[A-Z0-9-]+", term) and "E" in term:
        variants.append(term.replace("E", "I"))
    return max(_term_score(v, heard) for v in variants)


def _term_score(term, heard):
    a, b = letters(term), letters(heard)
    if not a:
        return 1.0
    best = 0.0
    for size in range(max(1, len(a) - 2), len(a) + 3):
        for i in range(max(1, len(b) - size + 1)):
            best = max(best, difflib.SequenceMatcher(None, a, b[i:i + size], autojunk=False).ratio())
            if best == 1.0:
                return best
    return best


class Verifier:
    """Trascrive l'audio di una frase con Whisper e assegna un punteggio."""

    def __init__(self, language="it"):
        self.language = language

    def transcribe(self, samples, sample_rate, prompt=None):
        import mlx_whisper
        import numpy as np

        audio = np.asarray(samples, dtype=np.float32)
        if sample_rate != SAMPLE_RATE:
            # Ricampionamento lineare: basta per il riconoscimento.
            n = int(len(audio) * SAMPLE_RATE / sample_rate)
            audio = np.interp(np.linspace(0, len(audio) - 1, n), np.arange(len(audio)), audio)
            audio = audio.astype(np.float32)
        out = mlx_whisper.transcribe(audio, path_or_hf_repo=WHISPER_REPO,
                                     language=self.language, condition_on_previous_text=False,
                                     initial_prompt=prompt)
        return out["text"].strip()

    def check(self, text, samples, sample_rate):
        """Ritorna (ok, punteggio, trascrizione, motivo).

        Whisper trascrive due volte: senza suggerimenti e con i termini tecnici della frase come
        suggerimento. Il suggerimento fa scrivere giusto un termine pronunciato bene in inglese
        (il modello è impostato sull'italiano), ma a volte fa inventare ripetizioni a Whisper:
        per ogni controllo vale la trascrizione migliore, così sbaglia Whisper solo se
        sbagliano entrambe. Un termine storpiato dalla voce resta storpiato in tutte e due.
        """
        duration = len(samples) / sample_rate
        cps = len(letters(text)) / duration if duration else 0.0
        terms = technical_terms(text)
        heard = [self.transcribe(samples, sample_rate)]
        if terms:
            heard.append(self.transcribe(samples, sample_rate, prompt=", ".join(terms)))
        scores = [similarity(text, h) for h in heard]
        score = max(scores)
        best = heard[scores.index(score)]
        if not MIN_CPS <= cps <= MAX_CPS:
            return False, score, best, f"velocità anomala ({cps:.1f} car/s)"
        if score < MIN_SCORE:
            return False, score, best, f"testo diverso (somiglianza {score:.2f})"
        weak = [(t, round(max(term_score(t, h) for h in heard), 2)) for t in terms]
        weak = [(t, v) for t, v in weak if v < MIN_TERM_SCORE]
        if weak:
            # Sotto soglia: tra più tentativi vince quello con meno termini storpiati.
            heard_all = " || ".join(heard)
            return False, min(score, MIN_SCORE - 0.01 * len(weak)), heard_all, f"termini non riconosciuti {weak}"
        return True, score, best, ""
