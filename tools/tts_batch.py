#!/usr/bin/env python3
"""Sintesi delle audio-lezioni: una frase alla volta, verificata, con la durata esatta di ognuna.

Per ogni frase del copione (le stesse di make_timing.chapter_units):
  1. se è in cache (.tts-cache/<hash>.wav, ignorata da git) si riusa;
  2. altrimenti la sintetizza tools/tts_engine.py, leggendo la forma parlata della frase
     (tools/tts_text.py: identificatori di codice come create_endpoint o model.tar.gz), si tolgono i silenzi ai bordi e
     tools/tts_verify.py la fa riascoltare a Whisper: se il testo non torna o la velocità
     è anomala si riprova con un altro seme, fino a MAX_TRIES, e si tiene il tentativo migliore;
  3. le frasi si uniscono con GAP_SEC di pausa in audio/<id>.mp3.

audio/manifest.json registra per ogni capitolo l'hash del copione, il motore, la durata di
ogni frase (`sentence_sec`, da cui make_timing.py ricava i tempi esatti di slide e karaoke)
e le frasi rimaste sotto soglia dopo tutti i tentativi (`unverified`), da riascoltare.

Uso (con il Python di .venv-tts, che ha mlx-audio, mlx-whisper e soundfile):
    .venv-tts/bin/python tools/tts_batch.py --chapter ch10-infra-cicd
    .venv-tts/bin/python tools/tts_batch.py --stale            # capitoli con copione o motore cambiati
    .venv-tts/bin/python tools/tts_batch.py --stale --dry-run
    # prova: prime N frasi, output altrove, niente manifest né timing
    .venv-tts/bin/python tools/tts_batch.py --chapter ch10-infra-cicd --max-sentences 5 --out-dir DIR
"""

import argparse
import hashlib
import json
import logging
import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TOOLS_DIR = ROOT / "tools"
sys.path.insert(0, str(TOOLS_DIR))
from make_timing import GAP_SEC, chapter_units  # noqa: E402
import tts_engine  # noqa: E402
from tts_text import speakable  # noqa: E402
from tts_verify import ACCEPTED_SINCE, CHECK_VERSION, Verifier  # noqa: E402

CHAPTERS_DIR = ROOT / "content" / "chapters"
AUDIO_DIR = ROOT / "audio"
CACHE_DIR = ROOT / ".tts-cache"
MANIFEST_PATH = AUDIO_DIR / "manifest.json"
SAMPLE_RATE = tts_engine.SAMPLE_RATE
MAX_TRIES = 4
EDGE_PAD_SEC = 0.06  # silenzio lasciato ai bordi di ogni frase dopo il taglio
SILENCE_DB = -40.0   # sotto questa soglia (rispetto al picco) un tratto è silenzio

log = logging.getLogger("tts")


def sha256_text(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


# ---------- capitoli e manifest ----------

def load_chapters():
    out = {}
    for path in sorted(CHAPTERS_DIR.glob("*.json")):
        obj = json.loads(path.read_text(encoding="utf-8"))
        out[obj["id"]] = obj
    return out


def load_manifest():
    if not MANIFEST_PATH.exists():
        return {"version": 2, "chapters": {}}
    return json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))


def save_chapter_entry(cid, entry):
    """Aggiorna nel manifest solo questo capitolo, rileggendo il file appena prima di scrivere:
    più processi in parallelo (un capitolo ciascuno) non si cancellano le voci a vicenda."""
    import fcntl

    lock_path = MANIFEST_PATH.with_suffix(".lock")
    with open(lock_path, "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        manifest = load_manifest()
        manifest["version"] = 2
        manifest["chapters"][cid] = entry
        tmp = MANIFEST_PATH.with_suffix(f".json.{os.getpid()}.tmp")
        tmp.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        os.replace(tmp, MANIFEST_PATH)


def is_stale(chapter, manifest, voice):
    """Vero se manca l'mp3, se il copione è cambiato o se è stato sintetizzato con un'altra voce."""
    entry = manifest["chapters"].get(chapter["id"])
    if entry is None or not (AUDIO_DIR / f"{chapter['id']}.mp3").exists():
        return True
    return (entry.get("script_sha256") != sha256_text(chapter["script"])
            or entry.get("voice") != voice)


# ---------- cache per frase ----------

def cache_key(text, voice):
    payload = json.dumps({"text": text, "voice": voice}, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def cache_read(key):
    """(campioni, esito della verifica) dalla cache, oppure None."""
    import numpy as np
    import soundfile as sf

    wav, meta = CACHE_DIR / f"{key}.wav", CACHE_DIR / f"{key}.json"
    if not (wav.exists() and meta.exists()):
        return None
    try:
        samples, sr = sf.read(str(wav), dtype="float32")
        info = json.loads(meta.read_text(encoding="utf-8"))
    except Exception as exc:  # file a metà dopo un'interruzione: si rifà
        log.warning("cache illeggibile (%s): %s", key[:12], exc)
        return None
    if sr != SAMPLE_RATE:
        return None
    return np.asarray(samples, dtype=np.float32), info


def cache_write(key, samples, info):
    """Scrittura atomica: wav e json temporanei, poi rinomina (prima il wav, il json fa da sigillo)."""
    import soundfile as sf

    CACHE_DIR.mkdir(exist_ok=True)
    tmp_wav = CACHE_DIR / f"{key}.tmp.wav"
    sf.write(str(tmp_wav), samples, SAMPLE_RATE, subtype="FLOAT")
    os.replace(tmp_wav, CACHE_DIR / f"{key}.wav")
    tmp_meta = CACHE_DIR / f"{key}.tmp.json"
    tmp_meta.write_text(json.dumps(info, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp_meta, CACHE_DIR / f"{key}.json")


# ---------- sintesi di una frase ----------

def trim_silence(samples):
    """Toglie il silenzio iniziale e finale, lasciando EDGE_PAD_SEC per lato."""
    import numpy as np

    if len(samples) == 0:
        return samples
    peak = float(np.max(np.abs(samples))) or 1.0
    win = int(SAMPLE_RATE * 0.02)
    n = len(samples) // win
    if n == 0:
        return samples
    frames = samples[: n * win].reshape(n, win)
    rms = np.sqrt(np.mean(frames ** 2, axis=1))
    loud = np.nonzero(rms > peak * 10 ** (SILENCE_DB / 20))[0]
    if len(loud) == 0:
        return samples
    pad = int(SAMPLE_RATE * EDGE_PAD_SEC)
    start = max(0, loud[0] * win - pad)
    end = min(len(samples), (loud[-1] + 1) * win + pad)
    return samples[start:end]


def synthesize_verified(engine, verifier, text, label, candidate=None):
    """Prova fino a MAX_TRIES semi; ritorna (campioni, esito) del primo ok o del migliore.

    `candidate` è un tentativo già fatto (dalla cache, bocciato da un controllo più nuovo):
    il suo seme non si ripete e resta in gara come tentativo migliore.
    """
    best = candidate
    tried = {candidate[1]["seed"]} if candidate else set()
    for seed in range(1, MAX_TRIES + 1 + len(tried)):
        if seed in tried:
            continue
        samples = trim_silence(engine.synthesize(text, seed))
        info = check(verifier, text, samples, seed)
        if info["ok"]:
            return samples, info
        log.info("%s: tentativo %d scartato, %s | sentito: %s", label, seed, info["why"], info["heard"][:90])
        if best is None or info["score"] > best[1]["score"]:
            best = (samples, info)
    log.warning("%s: nessun tentativo sopra soglia, tengo il migliore (%.2f)", label, best[1]["score"])
    return best


def check(verifier, text, samples, seed):
    ok, score, heard, why = verifier.check(text, samples, SAMPLE_RATE)
    return {"ok": ok, "score": round(score, 3), "heard": heard, "seed": seed, "why": why,
            "check_version": CHECK_VERSION}


# ---------- capitolo ----------

def assemble(buffers, chapter_id, out_dir):
    """Frasi + pause in un wav intermedio e nell'mp3 finale. Ritorna la durata."""
    import numpy as np
    import soundfile as sf

    gap = np.zeros(int(round(SAMPLE_RATE * GAP_SEC)), dtype=np.float32)
    parts = []
    for i, samples in enumerate(buffers):
        if i:
            parts.append(gap)
        parts.append(samples)
    audio = np.concatenate(parts)
    out_dir.mkdir(parents=True, exist_ok=True)
    wav_path, mp3_path = out_dir / f"{chapter_id}.wav", out_dir / f"{chapter_id}.mp3"
    sf.write(str(wav_path), audio, SAMPLE_RATE)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(wav_path), "-codec:a", "libmp3lame",
                    "-b:a", "64k", "-ar", str(SAMPLE_RATE), "-ac", "1", str(mp3_path)], check=True)
    return len(audio) / SAMPLE_RATE


def sentence_audio(engine, verifier, text, voice, label):
    """Audio verificato di una frase: (campioni, esito, preso_dalla_cache).

    Una frase in cache verificata con un controllo più vecchio si riascolta col controllo
    attuale; se non passa, si risintetizza tenendo il vecchio audio come candidato.
    La voce riceve la forma parlata (tts_text.speakable), e su quella si verifica e si indicizza la cache.
    """
    text = speakable(text)
    key = cache_key(text, voice)
    cached = cache_read(key)
    if cached is not None:
        samples, info = cached
        version = info.get("check_version", 0)
        if version == CHECK_VERSION or (info["ok"] and version >= ACCEPTED_SINCE):
            return samples, info, True
        info = check(verifier, text, samples, info.get("seed", 1))
        if info["ok"]:
            cache_write(key, samples, info)
            return samples, info, True
        log.info("%s: bocciata dal controllo attuale, %s", label, info["why"])
        samples, info = synthesize_verified(engine, verifier, text, label, candidate=(samples, info))
    else:
        samples, info = synthesize_verified(engine, verifier, text, label)
    cache_write(key, samples, info)
    return samples, info, False


def synthesize_chapter(engine, verifier, chapter, voice, args, out_dir):
    cid = chapter["id"]
    sentences = [text for text, _ in chapter_units(chapter)]
    if args.max_sentences:
        sentences = sentences[: args.max_sentences]
    buffers, unverified, hits = [], [], 0
    for i, text in enumerate(sentences):
        samples, info, from_cache = sentence_audio(engine, verifier, text, voice, f"{cid} frase {i}")
        hits += from_cache
        if not info["ok"]:
            unverified.append({"index": i, "text": text, **info})
        buffers.append(samples)
        if (i + 1) % 10 == 0 or i + 1 == len(sentences):
            log.info("%s: frase %d/%d (cache %d, da riascoltare %d)",
                     cid, i + 1, len(sentences), hits, len(unverified))
    duration = assemble(buffers, cid, out_dir)
    sentence_sec = [round(len(b) / SAMPLE_RATE, 4) for b in buffers]
    return duration, sentence_sec, unverified


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--chapter", help="id o elenco separato da virgole")
    g.add_argument("--all", action="store_true")
    g.add_argument("--stale", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--max-sentences", type=int, default=0)
    ap.add_argument("--out-dir", default="")
    args = ap.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

    chapters, manifest, voice = load_chapters(), load_manifest(), tts_engine.voice_params()
    if args.all:
        targets = list(chapters)
    elif args.stale:
        targets = [c for c in chapters if is_stale(chapters[c], manifest, voice)]
    else:
        targets = [c.strip() for c in args.chapter.split(",") if c.strip()]
    unknown = [c for c in targets if c not in chapters]
    if unknown:
        raise SystemExit(f"capitoli sconosciuti: {unknown}")
    log.info("capitoli: %s", ", ".join(targets) or "nessuno")
    if args.dry_run or not targets:
        return

    trial = bool(args.max_sentences or args.out_dir)
    out_dir = Path(args.out_dir) if args.out_dir else AUDIO_DIR
    engine, verifier = tts_engine.Engine(), Verifier()
    for cid in targets:
        chapter = chapters[cid]
        duration, sentence_sec, unverified = synthesize_chapter(
            engine, verifier, chapter, voice, args, out_dir)
        log.info("%s: COMPLETATO, %.1fs, %d frasi da riascoltare", cid, duration, len(unverified))
        if trial:
            continue
        save_chapter_entry(cid, {
            "script_sha256": sha256_text(chapter["script"]),
            "voice": voice,
            "duration": round(duration, 2),
            "sentence_sec": sentence_sec,
            "unverified": unverified,
            "synthesized_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        })
        (out_dir / f"{cid}.wav").unlink(missing_ok=True)
        subprocess.run([sys.executable, str(TOOLS_DIR / "make_timing.py"), "--chapter", cid],
                       check=True)


if __name__ == "__main__":
    main()
