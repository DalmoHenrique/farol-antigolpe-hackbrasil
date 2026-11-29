"""Configuração da API num lugar só. O projeto pode ser trocado pela variável de ambiente do Cloud Run."""
from __future__ import annotations

import os
from datetime import datetime, timedelta, timezone

PROJETO = os.environ.get("GOOGLE_CLOUD_PROJECT", "project-5ad7775d-4962-452d-a49")

# O Brasil não tem mais horário de verão, então o fuso de Brasília é fixo em UTC-3
FUSO_BRASILIA = timezone(timedelta(hours=-3))


def agora_brasilia() -> datetime:
    return datetime.now(FUSO_BRASILIA)
