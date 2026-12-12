"""Motore TTS delle lezioni: Qwen3-TTS 1.7B (mlx-audio) con la voce clonata da un clip italiano.

Scelto il 2026-12-12 dopo un confronto d'ascolto con Chatterbox: pronuncia in inglese i termini
tecnici (SageMaker, endpoint, ECR, rollback...) senza spezzare la frase, e il resto in italiano.

La voce è quella di prima: si clona dallo stesso clip di riferimento usato con Chatterbox
(cartella di persona4, variabile d'ambiente PERSONA4_SRC), con la sua trascrizione.
"""

import hashlib
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PERSONA4_SRC = Path(os.environ.get("PERSONA4_SRC", ROOT.parent / "persona4" / "src"))
REFERENCE_AUDIO = PERSONA4_SRC / "persona4" / "voice" / "assets" / "marta_ref_it_female.wav"
REFERENCE_TEXT = (
    "Ciao, sono qui con te. Mi piace chiacchierare, ascoltare come è andata la giornata "
    "e trovare il lato divertente delle cose. Raccontami pure, ci sono e ti ascolto volentieri."
)

MODEL = "mlx-community/Qwen3-TTS-12Hz-1.7B-Base-8bit"
LANGUAGE = "italian"
SAMPLING = {"temperature": 0.9, "top_k": 50, "top_p": 1.0, "repetition_penalty": 1.05}
SAMPLE_RATE = 24000


def voice_params():
    """Tutto ciò che cambia il suono di una frase: entra nella chiave di cache."""
    ref = hashlib.sha256(REFERENCE_AUDIO.read_bytes()).hexdigest()
    return {"engine": "qwen3-tts", "model": MODEL, "language": LANGUAGE,
            "reference_sha256": ref, "sampling": SAMPLING, "sample_rate": SAMPLE_RATE}


MIN_CODEC_TOKENS = 12  # circa 1 s di audio (12,5 token al secondo)


def guard_early_eos(model):
    """Impedisce al modello di chiudere la frase prima di MIN_CODEC_TOKENS token.

    Su alcune frasi brevi ("AWS progetta anche chip propri.") Qwen3-TTS emette la fine
    al primo passo e non produce audio. mlx-audio passa a _sample_token i token già
    generati e l'id di fine: finché sono pochi, la fine si aggiunge ai token soppressi.
    Il campionamento dei codebook secondari (senza eos_token_id) non cambia.
    """
    import types

    original = model._sample_token

    def sample(self, logits, *args, generated_tokens=None, suppress_tokens=None,
               eos_token_id=None, **kwargs):
        if eos_token_id is not None and len(generated_tokens or []) < MIN_CODEC_TOKENS:
            suppress_tokens = list(suppress_tokens or []) + [eos_token_id]
            eos_token_id = None
        return original(logits, *args, generated_tokens=generated_tokens,
                        suppress_tokens=suppress_tokens, eos_token_id=eos_token_id, **kwargs)

    model._sample_token = types.MethodType(sample, model)


class Engine:
    """Carica il modello alla prima frase da sintetizzare (le frasi in cache non lo richiedono)."""

    def __init__(self):
        self._model = None

    def _ensure(self):
        if self._model is not None:
            return
        from mlx_audio.tts.utils import load_model

        if not REFERENCE_AUDIO.exists():
            raise SystemExit(f"clip di riferimento mancante: {REFERENCE_AUDIO} (imposta PERSONA4_SRC)")
        self._model = load_model(MODEL)
        if self._model.sample_rate != SAMPLE_RATE:
            raise SystemExit(f"sample rate {self._model.sample_rate}, atteso {SAMPLE_RATE}")
        guard_early_eos(self._model)

    def synthesize(self, text, seed):
        """Campioni float32 a SAMPLE_RATE. Il seme rende ripetibile ogni tentativo."""
        import mlx.core as mx
        import numpy as np

        self._ensure()
        mx.random.seed(seed)
        parts = [np.asarray(r.audio, dtype=np.float32) for r in self._model.generate(
            text=text, lang_code=LANGUAGE, ref_audio=str(REFERENCE_AUDIO),
            ref_text=REFERENCE_TEXT, split_pattern="\n", **SAMPLING)]
        if not parts:
            raise RuntimeError(f"nessun audio per: {text[:60]}")
        return np.concatenate(parts)
