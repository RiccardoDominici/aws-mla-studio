"""Testo da far leggere al TTS: la forma parlata di una frase del copione.

Il copione resta quello che si legge a schermo; cambia solo ciò che riceve la voce.
Gli identificatori di codice mettono in difficoltà il modello ("create_endpoint avvia
l'endpoint." usciva come "Create Ente.avvialit."): si leggono come li direbbe un docente.

    create_endpoint        -> create endpoint
    IDENTICAL_DATA_AND...  -> IDENTICAL DATA AND ...
    model.tar.gz           -> model punto tar punto gz
    ml.c5                  -> ml punto c5
    sagemaker.amazonaws.com -> sagemaker punto amazonaws punto com

Le sigle e i nomi di prodotto (SageMaker, ECR, EC2) non si toccano: il modello li legge
già in inglese. La verifica Whisper confronta l'audio con questa forma parlata.
"""

import re

# Punto tra due parti alfanumeriche di un identificatore: a.b, ml.c5, tar.gz.
# Non tocca i numeri con il punto delle migliaia (2.000) né la fine frase ("S3. Poi").
_DOT = re.compile(r"(?<=[A-Za-z0-9])\.(?=[A-Za-z])|(?<=[A-Za-z])\.(?=[0-9])")
_UNDERSCORE = re.compile(r"(?<=[A-Za-z0-9])_(?=[A-Za-z0-9])")


def speakable(sentence):
    """Forma parlata della frase per il TTS."""
    text = _UNDERSCORE.sub(" ", sentence)
    return _DOT.sub(" punto ", text)
