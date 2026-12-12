#!/usr/bin/env python3
"""Verifica la sincronizzazione di content/timing.json sull'mp3 vero, frase per frase.

Per ogni frase taglia dall'mp3 l'intervallo [t0, t1] che il player evidenzia e lo fa
trascrivere a Whisper: se il timing è giusto, lì dentro c'è quella frase e nient'altro.
Poi controlla che la pausa tra una frase e la successiva sia davvero silenzio.
Non usa la cache del TTS né il manifest: misura solo ciò che il sito serve.

Uso:
    .venv-tts/bin/python tools/check_sync.py ch10-infra-cicd [altri id...]
Esce con codice 1 se qualche frase non torna.
"""

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from tts_verify import Verifier, similarity  # noqa: E402

SR = 16000
MIN_SENTENCE_SCORE = 0.85  # più basso della soglia TTS: i tagli ai bordi perdono qualche lettera
MAX_GAP_RMS = 0.01         # una pausa più rumorosa vuol dire che lì si sta ancora parlando


def decode(mp3):
    """L'mp3 decodificato come lo sente il browser, mono a 16 kHz."""
    import numpy as np

    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(mp3), "-f", "f32le",
                          "-ac", "1", "-ar", str(SR), "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.float32)


def check_chapter(cid, timing, verifier):
    import numpy as np

    entry = timing["chapters"][cid]
    audio = decode(ROOT / entry["audio"])
    sents = entry["sentences"]
    problems, scores = [], []
    for i, s in enumerate(sents):
        clip = audio[int(s["t0"] * SR): int(s["t1"] * SR)]
        heard = verifier.transcribe(clip, SR)
        score = similarity(s["text"], heard)
        scores.append(score)
        if score < MIN_SENTENCE_SCORE:
            problems.append(f"frase {i} ({s['t0']:.2f}-{s['t1']:.2f}) somiglianza {score:.2f}\n"
                            f"    testo:  {s['text'][:110]}\n    sentito: {heard[:110]}")
        if i + 1 < len(sents):
            gap = audio[int((s["t1"] + 0.03) * SR): int((sents[i + 1]["t0"] - 0.03) * SR)]
            rms = float(np.sqrt(np.mean(gap ** 2))) if len(gap) else 0.0
            if rms > MAX_GAP_RMS:
                problems.append(f"pausa dopo la frase {i} non silenziosa (RMS {rms:.3f})")
    tail = len(audio) / SR - entry["duration"]
    print(f"{cid}: {len(sents)} frasi, somiglianza media {sum(scores) / len(scores):.3f}, "
          f"minima {min(scores):.2f}, mp3 {len(audio) / SR:.2f}s vs timing {entry['duration']:.2f}s "
          f"({tail:+.2f}s), problemi {len(problems)}")
    for p in problems:
        print("  " + p)
    return not problems


def main():
    timing = json.loads((ROOT / "content" / "timing.json").read_text(encoding="utf-8"))
    verifier = Verifier()
    ok = all([check_chapter(cid, timing, verifier) for cid in sys.argv[1:]])
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
