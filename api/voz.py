"""'Ouvir resposta': transforma texto em fala com o Google Cloud Text-to-Speech.

Usa a conta de serviço do próprio Cloud Run (sem chave no código). O áudio não é guardado em disco:
fica só um cache pequeno em memória, por texto, para não gerar a mesma fala duas vezes.
"""
from __future__ import annotations

import asyncio
import base64
import hashlib
import os

import httpx

PROJETO = os.environ.get("GOOGLE_CLOUD_PROJECT", "project-5ad7775d-4962-452d-a49")
URL = "https://texttospeech.googleapis.com/v1/text:synthesize"
# Chirp 3 HD: voz gerada por IA, bem mais natural que as anteriores. Lista: GET /v1/voices?languageCode=pt-BR
VOZ = os.environ.get("FAROL_VOZ", "pt-BR-Chirp3-HD-Aoede")
VOZ_RESERVA = "pt-BR-Neural2-A"
_cache: dict[str, bytes] = {}
_credenciais = None


def _token() -> str:
    global _credenciais
    import google.auth
    from google.auth.transport.requests import Request
    if _credenciais is None:
        _credenciais, _ = google.auth.default(scopes=["https://www.googleapis.com/auth/cloud-platform"])
    if not _credenciais.valid:
        _credenciais.refresh(Request())
    return _credenciais.token


async def sintetizar(texto: str) -> bytes:
    texto = " ".join(texto.split())[:900]
    chave = hashlib.sha256((VOZ + texto).encode()).hexdigest()
    if chave in _cache:
        return _cache[chave]
    token = await asyncio.to_thread(_token)
    corpo = {"input": {"text": texto}, "voice": {"languageCode": "pt-BR", "name": VOZ},
             "audioConfig": {"audioEncoding": "MP3"}}
    async with httpx.AsyncClient(timeout=15) as client:
        r = await client.post(URL, json=corpo, headers={"Authorization": f"Bearer {token}", "x-goog-user-project": PROJETO})
        if r.status_code == 400:  # voz indisponível: usa a de reserva
            corpo["voice"] = {"languageCode": "pt-BR", "name": VOZ_RESERVA}
            r = await client.post(URL, json=corpo, headers={"Authorization": f"Bearer {token}", "x-goog-user-project": PROJETO})
        r.raise_for_status()
    audio = base64.b64decode(r.json()["audioContent"])
    if len(_cache) > 60:
        _cache.clear()
    _cache[chave] = audio
    return audio
