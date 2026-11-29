"""Gera public/telas.js a partir do arquivo de protótipos (docs/prototipos/farol-antigolpe-prototipos.html).

Cada prancha do protótipo é HTML com estilos escritos. Este script recorta a área da página de cada
prancha (sem a moldura do celular ou do navegador) e guarda como modelo, em duas versões:
"m" (celular) e "w" (computador). O site monta as telas com esses modelos, então as medidas são as
do protótipo. Uso: python tools/gerar_telas.py
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

from bs4 import BeautifulSoup

RAIZ = Path(__file__).resolve().parent.parent
ORIGEM = RAIZ / "docs" / "prototipos" / "farol-antigolpe-prototipos.html"
DESTINO = RAIZ / "public" / "telas.js"
FONTE_INLINE = re.compile(r"font-family:'Plus Jakarta Sans',\s*sans-serif;?")
SECOES_PUBLICAS = {"pagamento", "resultados", "dados", "apoio2", "web"}
# Telas do protótipo que saíram do produto: jornada de dados, assistente, relato, painel e as que foram unidas a outras
TELAS_FORA = {"E1-colar", "E2", "E2-corrigir", "R-quem", "SH", "O1", "RL1", "RL2"}
PREFIXOS_FORA = ("D", "R-dados", "O-dados", "A1")


def pranchas(html: str):
    corpo = html[html.find("<body"):]
    marcas = [(m.start(), m.group(1)) for m in re.finditer(r'<section[^>]*id="([^"]*)"', corpo)] + [(len(corpo), "")]
    for i in range(len(marcas) - 1):
        secao = corpo[marcas[i][0]:marcas[i + 1][0]]
        for bloco in secao.split('<figure class="sc"')[1:]:
            codigo = re.search(r'class="cd">(.*?)</span>', bloco, re.S).group(1).strip()
            dentro = bloco[bloco.find('class="in"'):]
            dentro = dentro[dentro.find(">") + 1:]
            yield marcas[i][1], codigo, dentro


def area_da_pagina(fragmento: str) -> str:
    """Terceiro filho da prancha: a página em si, depois da barra de status e da barra de endereço."""
    sopa = BeautifulSoup(fragmento, "lxml")
    raiz = sopa.body.find("div", recursive=False)
    filhos = raiz.find_all(recursive=False)
    pagina = filhos[2]
    html = FONTE_INLINE.sub("", str(pagina)).replace('style=""', "")
    # Camadas sobrepostas (menu): no protótipo elas descontam a moldura do celular (64 px no topo, 22 px embaixo).
    # No site não há moldura: a camada cobre a tela inteira e a folha encosta na base.
    html = html.replace("position:absolute;left:0;right:0;top:64px;bottom:0", "position:fixed;left:0;right:0;top:0;bottom:0")
    html = html.replace("position:absolute;left:0;right:0;bottom:22px", "position:fixed;left:0;right:0;bottom:0")
    return html


def main() -> None:
    html = ORIGEM.read_text(encoding="utf-8")
    telas: dict[str, dict[str, str]] = {}
    for secao, codigo, fragmento in pranchas(html):
        if secao in SECOES_PUBLICAS:
            versao = "w" if secao == "web" else "m"
            nome = codigo[:-4] if codigo.lower().endswith("-web") else codigo
            if nome in TELAS_FORA or nome.startswith(PREFIXOS_FORA):
                continue
            telas.setdefault(nome, {})[versao] = area_da_pagina(fragmento)
    faltando = [n for n, v in telas.items() if set(v) != {"m", "w"}]
    DESTINO.write_text("// Gerado por tools/gerar_telas.py a partir do protótipo. Não editar à mão.\n"
                       "window.TELAS = " + json.dumps(telas, ensure_ascii=False, separators=(",", ":")) + ";\n", encoding="utf-8")
    print(f"{len(telas)} telas ({DESTINO.stat().st_size // 1024} KB)")
    if faltando:
        print("sem as duas versões:", faltando, file=sys.stderr)


if __name__ == "__main__":
    main()
