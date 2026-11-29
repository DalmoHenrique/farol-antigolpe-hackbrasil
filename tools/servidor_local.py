"""Servidor local para desenvolver o site: serve public/ e repassa /api/** para a API no ar.

Uso: python tools/servidor_local.py [porta]   (padrão: 8766)
Para usar uma API local: FAROL_API=http://127.0.0.1:8080 python tools/servidor_local.py
"""
from __future__ import annotations

import os
import sys
import urllib.error
import urllib.request
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

API = os.environ.get("FAROL_API", "https://boleto-api-959305989499.us-central1.run.app")
PUBLICO = str(Path(__file__).resolve().parent.parent / "public")


class Servidor(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=PUBLICO, **kwargs)

    def log_message(self, *args):  # silencioso
        pass

    def _repassar(self):
        tamanho = int(self.headers.get("Content-Length") or 0)
        corpo = self.rfile.read(tamanho) if tamanho else None
        cabecalhos = {k: v for k, v in self.headers.items() if k.lower() in ("content-type", "authorization")}
        pedido = urllib.request.Request(API + self.path, data=corpo, method=self.command, headers=cabecalhos)
        try:
            resposta = urllib.request.urlopen(pedido, timeout=60)
        except urllib.error.HTTPError as erro:
            resposta = erro
        dados = resposta.read()
        self.send_response(resposta.status if hasattr(resposta, "status") else resposta.code)
        self.send_header("Content-Type", resposta.headers.get("Content-Type", "application/json"))
        self.send_header("Content-Length", str(len(dados)))
        self.end_headers()
        self.wfile.write(dados)

    def do_GET(self):
        if self.path.startswith("/api/"):
            return self._repassar()
        return super().do_GET()

    def do_POST(self):
        return self._repassar()

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()


if __name__ == "__main__":
    porta = int(sys.argv[1]) if len(sys.argv) > 1 else 8766
    print(f"http://localhost:{porta}")
    ThreadingHTTPServer(("127.0.0.1", porta), Servidor).serve_forever()
