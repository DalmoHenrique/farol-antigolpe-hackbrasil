"""Consultas públicas usadas na conferência: CNPJ na Receita e código de banco, pela BrasilAPI."""
from __future__ import annotations

from datetime import date

import httpx

from boleto import normalizar_cnpj

BRASILAPI = "https://brasilapi.com.br/api"


async def consultar_cnpj(client: httpx.AsyncClient, cnpj: str) -> tuple[str, dict | None]:
    """Retorna ("ok", dados) | ("nao_encontrado", None) | ("erro", None)."""
    try:
        r = await client.get(f"{BRASILAPI}/cnpj/v1/{normalizar_cnpj(cnpj)}")
        if r.status_code == 200:
            return "ok", r.json()
        if r.status_code == 404:
            return "nao_encontrado", None
    except httpx.HTTPError:
        pass
    return "erro", None


async def consultar_banco(client: httpx.AsyncClient, codigo: str) -> dict | None:
    try:
        r = await client.get(f"{BRASILAPI}/banks/v1/{int(codigo)}")
        return r.json() if r.status_code == 200 else None
    except (httpx.HTTPError, ValueError):
        return None


def parse_data_iso(texto: str | None) -> date | None:
    try:
        return date.fromisoformat((texto or "")[:10])
    except ValueError:
        return None
