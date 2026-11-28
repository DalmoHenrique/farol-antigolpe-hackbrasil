"""Reputação de um domínio em listas de segurança. Hoje: VirusTotal (só para a demo).

Isolado neste arquivo para a troca futura por outro serviço (ex.: Google Web Risk) não mexer no resto:
basta manter a função `consultar` devolvendo um `Reputacao` ou None.

Regras de uso:
- Só o nome do site (ex.: pague.exemplo.com) é enviado, nunca o link inteiro (o endereço pode trazer dados da pessoa).
- Só gera alerta. "Não consta em listas" nunca vira sinal bom: golpe novo ainda não está em lista nenhuma.
- A versão gratuita do VirusTotal é de uso não comercial e limitada a 4 consultas por minuto.
  Sem chave, com o limite estourado ou com erro, devolve None e a análise segue sem este sinal.
"""
from __future__ import annotations

import os
import time
from collections import deque
from dataclasses import dataclass

import httpx

FONTE = "no VirusTotal"
URL = "https://www.virustotal.com/api/v3/domains/"
CACHE_S = 6 * 3600
LIMITE_POR_MINUTO = 4
ALERTAS_MINIMOS = 2  # um único mecanismo marcando costuma ser falso positivo

_cache: dict[str, tuple[float, "Reputacao | None"]] = {}
_chamadas: deque[float] = deque()


@dataclass
class Reputacao:
    perigoso: int   # mecanismos que marcam o domínio como malicioso ou suspeito
    total: int      # mecanismos que avaliaram

    @property
    def alerta(self) -> bool:
        return self.perigoso >= ALERTAS_MINIMOS


def _chave() -> str:
    return os.environ.get("VIRUSTOTAL_API_KEY", "").strip()


def _tem_cota() -> bool:
    agora = time.monotonic()
    while _chamadas and agora - _chamadas[0] > 60:
        _chamadas.popleft()
    if len(_chamadas) >= LIMITE_POR_MINUTO:
        return False
    _chamadas.append(agora)
    return True


async def consultar(client: httpx.AsyncClient, dominio: str) -> Reputacao | None:
    if not _chave() or not dominio or dominio.endswith(".example"):
        return None
    agora = time.monotonic()
    if dominio in _cache and agora - _cache[dominio][0] < CACHE_S:
        return _cache[dominio][1]
    if not _tem_cota():
        return None
    resultado: Reputacao | None = None
    try:
        r = await client.get(URL + dominio, headers={"x-apikey": _chave()}, timeout=5)
        if r.status_code == 429:
            return None  # limite do serviço: não guarda em cache, tenta de novo depois
        if r.status_code == 200:
            stats = r.json().get("data", {}).get("attributes", {}).get("last_analysis_stats") or {}
            perigoso = int(stats.get("malicious", 0)) + int(stats.get("suspicious", 0))
            total = perigoso + int(stats.get("harmless", 0)) + int(stats.get("undetected", 0))
            resultado = Reputacao(perigoso, total) if total else None
    except (httpx.HTTPError, ValueError, TypeError):
        return None
    _cache[dominio] = (agora, resultado)
    return resultado
