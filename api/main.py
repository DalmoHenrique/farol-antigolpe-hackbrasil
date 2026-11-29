"""API do farol antigolpe: verifica cobranças (Pix e boleto) e entrega as perguntas da FAQ."""
from __future__ import annotations

import asyncio
import ipaddress
import json
import time
from collections import defaultdict, deque
from pathlib import Path
from typing import Literal

from fastapi import Depends, FastAPI, HTTPException, Request
from pydantic import BaseModel, Field

import conferencia
import dados

app = FastAPI(title="farol antigolpe", docs_url=None, redoc_url=None)

FAQ = json.loads((Path(__file__).parent / "faq.json").read_text(encoding="utf-8"))["perguntas"]


# ---------------------------------------------------------------- proteção contra abuso
_chamadas: dict[str, deque] = defaultdict(deque)

# Faixas dos proxies do Google (Firebase Hosting e a entrada do Cloud Run) que aparecem no X-Forwarded-For
_PROXIES_GOOGLE = [ipaddress.ip_network(r) for r in (
    "66.102.0.0/20", "74.125.0.0/16", "192.178.0.0/15", "64.233.160.0/19", "72.14.192.0/18",
    "209.85.128.0/17", "66.249.64.0/19", "35.191.0.0/16", "130.211.0.0/22",
)]


def ip_origem(request: Request) -> str:
    """IP de quem fez a requisição.

    Pelo site, o cabeçalho chega como "cliente, proxy do Google". Direto no Cloud Run, chega como
    "o que o cliente escreveu, cliente". Por isso a leitura é da direita para a esquerda, pulando os
    proxies do Google: o primeiro IP de fora é o do cliente. O que fica à esquerda dele não é confiável.
    """
    cadeia = [p.strip() for p in (request.headers.get("x-forwarded-for") or "").split(",") if p.strip()]
    for item in reversed(cadeia):
        try:
            ip = ipaddress.ip_address(item)
        except ValueError:
            continue
        if not any(ip in rede for rede in _PROXIES_GOOGLE):
            return item
    return request.client.host if request.client else "?"


def limite(maximo: int, janela_s: int = 300):
    """Limite de chamadas por origem e por rota, a cada 5 minutos. Simples e em memória: basta para até 3 instâncias.

    Os números são folgados porque várias pessoas na mesma rede (um evento, uma empresa) saem pelo mesmo IP.
    """
    def conferir(request: Request) -> None:
        origem = ip_origem(request)
        fila = _chamadas[f"{request.url.path}|{origem}"]
        agora = time.monotonic()
        while fila and agora - fila[0] > janela_s:
            fila.popleft()
        if len(fila) >= maximo:
            raise HTTPException(429, "Muitas consultas seguidas. Espere alguns minutos e tente de novo.")
        fila.append(agora)
        if len(_chamadas) > 5000:  # limpa só quem já saiu da janela, sem zerar o limite de todo mundo
            for chave in [k for k, f in _chamadas.items() if not f or agora - f[-1] > janela_s]:
                del _chamadas[chave]
    return conferir


@app.get("/api/saude")
def saude() -> dict:
    return {"status": "ok"}


# ---------------------------------------------------------------- verificar pelo código
class Leitura(BaseModel):
    texto: str = Field(default="", max_length=20000)  # um PDF de fatura com várias páginas
    codigos: list[str] = Field(default_factory=list, max_length=4)


@app.post("/api/ler", dependencies=[Depends(limite(160))])
def ler(l: Leitura) -> dict:
    """Acha os códigos de pagamento e o que está escrito (valor e vencimento). Nada é guardado."""
    return conferencia.ler_texto(l.texto, l.codigos)


@app.post("/api/conferir", dependencies=[Depends(limite(120))])
async def conferir(pedido: conferencia.Pedido) -> dict:
    """Aplica as regras ao código. Do que a pessoa envia, nada é guardado; só contadores e, com sinais de golpe, o destino em hash."""
    resultado = await conferencia.conferir(pedido)
    await asyncio.to_thread(dados.contar, conferencias=1, **{"estado_" + resultado["estado"]: 1, "tipo_" + pedido.tipo_cobranca: 1,
                                                             "canal_" + pedido.canal: 1},
                            **({"alertas": 1} if resultado.get("alerta") else {}))
    return resultado


class Evento(BaseModel):
    evento: Literal["compartilhou"]


@app.post("/api/evento", dependencies=[Depends(limite(80))])
def evento(e: Evento) -> dict:
    """Contagem anônima de uso (sem dado da pessoa)."""
    dados.contar(compartilhamentos=1)
    return {"ok": True}


# ---------------------------------------------------------------- FAQ
@app.get("/api/ajuda")
def ajuda() -> dict:
    return {"perguntas": FAQ}
