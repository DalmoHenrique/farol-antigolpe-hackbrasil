"""Grava a base inicial (dados fictícios de demonstração e sites oficiais) no Firestore, pela API REST.

Uso: python semear.py <token>   (token: gcloud auth print-access-token)
Não apaga nada; regrava os documentos da base inicial pelo id.
"""
import json
import sys
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

PROJETO = "project-5ad7775d-4962-452d-a49"
URL = f"https://firestore.googleapis.com/v1/projects/{PROJETO}/databases/(default)/documents"


def campo(v):
    if isinstance(v, bool):
        return {"booleanValue": v}
    if isinstance(v, datetime):
        return {"timestampValue": v.isoformat().replace("+00:00", "Z")}
    if isinstance(v, list):
        return {"arrayValue": {"values": [campo(i) for i in v]}}
    return {"stringValue": str(v)}


def main(token: str) -> None:
    base = json.loads((Path(__file__).parent / "dados_iniciais.json").read_text(encoding="utf-8"))
    agora = datetime.now(timezone.utc)
    for colecao in ("sites_oficiais", "golpes_confirmados", "relatos", "pedidos_revisao"):
        for item in base.get(colecao, []):
            doc = {k: v for k, v in item.items() if k != "id"}
            if colecao == "relatos":
                doc.update(criado_em=agora, apagar_em=agora + timedelta(days=90))
            if colecao == "golpes_confirmados":
                doc.update(confirmado_em=agora)
            if colecao == "pedidos_revisao":
                doc.update(recebido_em=agora)
            corpo = json.dumps({"fields": {k: campo(v) for k, v in doc.items()}}).encode()
            req = urllib.request.Request(f"{URL}/{colecao}/{item['id']}", data=corpo, method="PATCH", headers={
                "Authorization": f"Bearer {token}", "Content-Type": "application/json", "x-goog-user-project": PROJETO})
            urllib.request.urlopen(req, timeout=20).read()
        print(colecao, len(base.get(colecao, [])))


if __name__ == "__main__":
    main(sys.argv[1])
