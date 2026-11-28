"""Acesso ao Firestore: sites oficiais, golpes confirmados e relatos.

Nada aqui guarda imagem, CPF, telefone ou nome de pessoa. A chave Pix entra só como hash.
Sem Firestore (testes locais), usa a base inicial em memória.
"""
from __future__ import annotations

import hashlib
import json
import logging
import os
import time
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

log = logging.getLogger("dados")
BASE_INICIAL = json.loads((Path(__file__).parent / "dados_iniciais.json").read_text(encoding="utf-8"))
DIAS_GUARDA_RELATO = 90
USAR_FIRESTORE = os.environ.get("ESCUDO_FIRESTORE", "1") == "1"

_db = None
_memoria: dict[str, dict[str, dict]] = {
    nome: {d["id"]: {k: v for k, v in d.items() if k != "id"} for d in BASE_INICIAL[nome]}
    for nome in ("sites_oficiais", "golpes_confirmados", "relatos", "pedidos_revisao")
}
_cache_oficiais: tuple[float, list[dict]] | None = None


def _firestore():
    global _db, USAR_FIRESTORE
    if not USAR_FIRESTORE:
        return None
    if _db is None:
        try:
            from google.cloud import firestore
            _db = firestore.Client(project=os.environ.get("GOOGLE_CLOUD_PROJECT", "project-5ad7775d-4962-452d-a49"))
        except Exception:  # noqa: BLE001 - sem credencial local: segue em memória
            log.warning("Firestore indisponível; usando a base em memória")
            USAR_FIRESTORE = False
            return None
    return _db


def hash_chave(chave: str) -> str:
    """A chave Pix pode ser o CPF ou o telefone de alguém: só o hash é comparado e guardado."""
    return "pix:" + hashlib.sha256(chave.strip().lower().encode()).hexdigest()[:32]


def _todos(colecao: str) -> list[dict]:
    db = _firestore()
    if db is None:
        return [{"id": i, **d} for i, d in _memoria[colecao].items()]
    return [{"id": doc.id, **doc.to_dict()} for doc in db.collection(colecao).stream()]


def sites_oficiais() -> list[dict]:
    global _cache_oficiais
    if _cache_oficiais and time.monotonic() - _cache_oficiais[0] < 600:
        return _cache_oficiais[1]
    try:
        lista = _todos("sites_oficiais") or BASE_INICIAL["sites_oficiais"]
    except Exception:  # noqa: BLE001
        log.exception("falha ao ler sites oficiais")
        lista = BASE_INICIAL["sites_oficiais"]
    _cache_oficiais = (time.monotonic(), lista)
    return lista


def golpe_confirmado(indicadores: list[str]) -> dict | None:
    """Procura um golpe já confirmado pela equipe com algum dos indicadores (domínio, CNPJ ou hash da chave)."""
    indicadores = [i for i in dict.fromkeys(indicadores) if i][:30]
    if not indicadores:
        return None
    try:
        db = _firestore()
        if db is None:
            return next((d for d in _memoria["golpes_confirmados"].values()
                         if set(d.get("indicadores", [])) & set(indicadores)), None)
        from google.cloud.firestore_v1.base_query import FieldFilter
        consulta = db.collection("golpes_confirmados").where(
            filter=FieldFilter("indicadores", "array_contains_any", indicadores)).limit(1)
        return next((doc.to_dict() for doc in consulta.stream()), None)
    except Exception:  # noqa: BLE001 - a análise segue sem esta camada
        log.exception("falha ao consultar golpes confirmados")
        return None


def criar_relato(dados: dict) -> str:
    agora = datetime.now(timezone.utc)
    doc = {**dados, "status": "em_analise", "criado_em": agora,
           "apagar_em": agora + timedelta(days=DIAS_GUARDA_RELATO)}
    ident = uuid.uuid4().hex[:20]
    db = _firestore()
    if db is None:
        _memoria["relatos"][ident] = doc
    else:
        db.collection("relatos").document(ident).set(doc)
    return ident


def listar_relatos() -> list[dict]:
    itens = _todos("relatos")
    for item in itens:
        for campo in ("criado_em", "apagar_em", "decidido_em"):
            if isinstance(item.get(campo), datetime):
                item[campo] = item[campo].isoformat()
    return sorted(itens, key=lambda r: str(r.get("criado_em", "")), reverse=True)[:200]


def listar_confirmados() -> list[dict]:
    itens = _todos("golpes_confirmados")
    for item in itens:
        if isinstance(item.get("confirmado_em"), datetime):
            item["confirmado_em"] = item["confirmado_em"].isoformat()
    return itens[:200]


def decidir_relato(ident: str, acao: str, revisor: str, evidencia: str = "") -> dict:
    """Decisão humana: "confirmar", "descartar" ou "analisar" (pedir mais informação).

    Nenhum caso entra na base de golpes confirmados sem esta decisão, que fica registrada com quem decidiu.
    """
    db = _firestore()
    agora = datetime.now(timezone.utc)
    relato = _memoria["relatos"].get(ident) if db is None else db.collection("relatos").document(ident).get().to_dict()
    if not relato:
        raise KeyError(ident)
    confirmar = acao == "confirmar"
    mudanca = {"status": {"confirmar": "confirmado", "descartar": "descartado"}.get(acao, "analisando"), "revisor": revisor,
               "evidencia": evidencia, "decidido_em": agora}
    confirmado = None
    if confirmar:
        confirmado = {"empresa": relato.get("empresa", ""), "tipo": relato.get("pedido", ""),
                      "destino": relato.get("destino", ""), "tipo_cobranca": relato.get("tipo_cobranca", ""),
                      "indicadores": relato.get("indicadores", []), "evidencia": evidencia,
                      "revisor": revisor, "confirmado_em": agora, "relato": ident,
                      "ficticio": bool(relato.get("ficticio"))}
    if db is None:
        relato.update(mudanca)
        if confirmado:
            _memoria["golpes_confirmados"][ident] = confirmado
    else:
        db.collection("relatos").document(ident).update(mudanca)
        if confirmado:
            db.collection("golpes_confirmados").document(ident).set(confirmado)
    return {"id": ident, **mudanca, "decidido_em": agora.isoformat()}


def semear() -> dict[str, int]:
    """Grava a base inicial no Firestore (dados fictícios e lista de sites oficiais). Não apaga nada."""
    db = _firestore()
    if db is None:
        raise RuntimeError("Firestore indisponível")
    agora = datetime.now(timezone.utc)
    total = {}
    for colecao in ("sites_oficiais", "golpes_confirmados", "relatos", "pedidos_revisao"):
        for item in BASE_INICIAL.get(colecao, []):
            doc = {k: v for k, v in item.items() if k != "id"}
            if colecao == "pedidos_revisao":
                doc.update(recebido_em=agora)
            if colecao == "relatos":
                doc.update(criado_em=agora, apagar_em=agora + timedelta(days=DIAS_GUARDA_RELATO))
            if colecao == "golpes_confirmados":
                doc.update(confirmado_em=agora)
            db.collection(colecao).document(item["id"]).set(doc)
        total[colecao] = len(BASE_INICIAL.get(colecao, []))
    return total


def contar(**campos: int) -> None:
    """Soma contadores anônimos do dia (métricas do painel). Nunca guarda nada sobre a pessoa. Falha em silêncio."""
    try:
        db = _firestore()
        dia = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        if db is None:
            doc = _memoria.setdefault("metricas", {}).setdefault(dia, {})
            for campo, n in campos.items():
                doc[campo] = doc.get(campo, 0) + n
            return
        from google.cloud import firestore
        db.collection("metricas").document(dia).set({c: firestore.Increment(n) for c, n in campos.items()}, merge=True)
    except Exception:  # noqa: BLE001
        log.exception("falha ao contar métrica")


def metricas(dias: int = 30) -> dict:
    """Soma os contadores dos últimos dias."""
    inicio = (datetime.now(timezone.utc) - timedelta(days=dias)).strftime("%Y-%m-%d")
    db = _firestore()
    docs = _memoria.get("metricas", {}) if db is None else {d.id: d.to_dict() for d in db.collection("metricas").stream()}
    total: dict[str, int] = {}
    for dia, doc in docs.items():
        if dia >= inicio:
            for campo, n in doc.items():
                total[campo] = total.get(campo, 0) + int(n)
    return total


def adicionar_caso(indicadores: list[str], destino: str, tipo: str, revisor: str, evidencia: str) -> str:
    """Caso confirmado incluído direto pela equipe (sem relato de origem)."""
    agora = datetime.now(timezone.utc)
    ident = uuid.uuid4().hex[:20]
    doc = {"indicadores": indicadores, "destino": destino, "tipo": tipo, "evidencia": evidencia, "revisor": revisor,
           "confirmado_em": agora, "ficticio": False}
    db = _firestore()
    if db is None:
        _memoria["golpes_confirmados"][ident] = doc
    else:
        db.collection("golpes_confirmados").document(ident).set(doc)
    return ident


def listar_revisoes() -> list[dict]:
    itens = _todos("pedidos_revisao")
    for item in itens:
        for campo in ("recebido_em", "decidido_em"):
            if isinstance(item.get(campo), datetime):
                item[campo] = item[campo].isoformat()
    return itens[:100]


def decidir_revisao(ident: str, acao: str, revisor: str) -> dict:
    """Resposta da equipe a um pedido de revisão: "remover" tira os casos ligados da base."""
    db = _firestore()
    pedido = _memoria["pedidos_revisao"].get(ident) if db is None else db.collection("pedidos_revisao").document(ident).get().to_dict()
    if not pedido:
        raise KeyError(ident)
    mudanca = {"status": {"remover": "removido", "manter": "mantido"}.get(acao, "aguardando"), "revisor": revisor,
               "decidido_em": datetime.now(timezone.utc)}
    removidos = 0
    if acao == "remover":
        alvo = set(pedido.get("indicadores", []))
        for caso in _todos("golpes_confirmados"):
            if alvo & set(caso.get("indicadores", [])):
                removidos += 1
                if db is None:
                    _memoria["golpes_confirmados"].pop(caso["id"], None)
                else:
                    db.collection("golpes_confirmados").document(caso["id"]).delete()
    if db is None:
        pedido.update(mudanca)
    else:
        db.collection("pedidos_revisao").document(ident).update(mudanca)
    return {"id": ident, "status": mudanca["status"], "casos_removidos": removidos}
