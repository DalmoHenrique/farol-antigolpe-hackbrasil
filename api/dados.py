"""Acesso ao Firestore: a base do farol (destinos de pagamento com sinais de golpe) e os contadores de uso.

Nada aqui guarda imagem, texto da mensagem, valor, CPF, telefone ou nome. O destino do pagamento entra
só como hash com sal: a chave Pix pode ser o CPF ou o telefone de alguém.
Sem Firestore (testes locais), tudo fica em memória.
"""
from __future__ import annotations

import hashlib
import hmac
import logging
import os
from datetime import date, datetime, timedelta, timezone

from config import PROJETO

log = logging.getLogger("dados")
USAR_FIRESTORE = os.environ.get("ESCUDO_FIRESTORE", "1") == "1"
COLECAO = "destinos_sinalizados"
VALIDADE_DIAS = 90  # sem nova ocorrência nesse prazo, o registro deixa de valer

_db = None
_memoria: dict[str, dict[str, dict]] = {COLECAO: {}, "metricas": {}}


def _sal() -> bytes:
    """Sal do hash, guardado fora do código (Secret Manager). Sem ele, a base fica desligada."""
    return os.environ.get("FAROL_SAL", "").encode()


def _firestore():
    global _db, USAR_FIRESTORE
    if not USAR_FIRESTORE:
        return None
    if _db is None:
        try:
            from google.cloud import firestore
            _db = firestore.Client(project=PROJETO)
        except Exception:  # noqa: BLE001 - sem credencial local: segue em memória
            log.warning("Firestore indisponível; usando a base em memória")
            USAR_FIRESTORE = False
            return None
    return _db


def hash_destino(tipo: str, destino: str) -> str:
    """Indicador do destino ("pix" ou "boleto"): HMAC-SHA256 com o sal do servidor. Vazio quando não há sal."""
    sal = _sal()
    if not sal or not destino:
        return ""
    return f"{tipo}-" + hmac.new(sal, destino.strip().lower().encode(), hashlib.sha256).hexdigest()[:40]


def destino_registrado(indicadores: list[str], hoje: date | None = None) -> dict | None:
    """Procura o destino na base. Registro sem ocorrência há mais de 90 dias não vale. Se a base falhar, segue sem ela."""
    hoje = hoje or date.today()
    limite = (hoje - timedelta(days=VALIDADE_DIAS)).isoformat()
    try:
        db = _firestore()
        for ident in [i for i in indicadores if i][:4]:
            doc = _memoria[COLECAO].get(ident) if db is None else db.collection(COLECAO).document(ident).get(timeout=4).to_dict()
            if doc and str(doc.get("ultima", "")) >= limite:
                return doc
    except Exception:  # noqa: BLE001
        log.exception("falha ao consultar a base do farol")
    return None


def registrar_destino(indicadores: list[str], sinais: list[str], tipo_cobranca: str, formato: str, hoje: date | None = None) -> None:
    """Guarda o destino de uma cobrança com sinais de golpe. Sem texto livre, sem dia nem hora, sem nada de quem verificou."""
    hoje = hoje or date.today()
    try:
        db = _firestore()
        for ident in [i for i in indicadores if i][:4]:
            campos = {"formato": formato, "tipo_cobranca": tipo_cobranca, "sinais": sorted(set(sinais))[:6],
                      "ultima": hoje.isoformat(),
                      "apagar_em": datetime.combine(hoje + timedelta(days=VALIDADE_DIAS), datetime.min.time(), timezone.utc)}
            if db is None:
                doc = _memoria[COLECAO].setdefault(ident, {"mes": f"{hoje:%Y-%m}", "vezes": 0})
                doc.update(campos, vezes=doc["vezes"] + 1)
                continue
            from google.cloud import firestore
            ref = db.collection(COLECAO).document(ident)
            if not ref.get(timeout=4).exists:
                campos["mes"] = f"{hoje:%Y-%m}"  # mês da primeira ocorrência, usado no texto do alerta
            ref.set({**campos, "vezes": firestore.Increment(1)}, merge=True, timeout=4)
    except Exception:  # noqa: BLE001 - a verificação já foi entregue; o registro falha em silêncio
        log.exception("falha ao registrar destino")


def contar(**campos: int) -> None:
    """Soma contadores anônimos do dia. Nunca guarda nada sobre a pessoa. Falha em silêncio."""
    try:
        db = _firestore()
        dia = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        if db is None:
            doc = _memoria["metricas"].setdefault(dia, {})
            for campo, n in campos.items():
                doc[campo] = doc.get(campo, 0) + n
            return
        from google.cloud import firestore
        db.collection("metricas").document(dia).set({c: firestore.Increment(n) for c, n in campos.items()}, merge=True)
    except Exception:  # noqa: BLE001
        log.exception("falha ao contar métrica")
