"""O que está ESCRITO na mensagem ou no print: valores em reais e datas, lidos sem IA.

A leitura precisa aguentar o jeito de cada tela e os erros da leitura de imagem: "R$ 119.99" com ponto,
"R$1.489,00", "RS 148,90" (o cifrão lido como S), "100 reais", "Valor: 148,90", "11/12/26",
"11 de dezembro de 2026". As funções devolvem todos os candidatos, com o mais provável primeiro:
quem compara decide se o valor do código aparece entre eles.
"""
from __future__ import annotations

import re
from datetime import date

# número em reais: 1.489,00 · 1,489.00 · 1 489,00 · 119.99 · 119,99 · 120
_NUMERO = r"\d{1,3}(?:[.\s]\d{3})+(?:,\d{2})?|\d{1,3}(?:,\d{3})+(?:\.\d{2})?|\d+[.,]\d{2}|\d+"
# "R$", e o que a leitura de imagem faz com ele: RS, R5, R $, RS$
RE_COM_CIFRAO = re.compile(r"(?<![A-Za-z])R\s?[$S5]\$?\s*(" + _NUMERO + r")(?![\d/])", re.I)
RE_POR_EXTENSO = re.compile(r"(?<![\d.,/])(" + _NUMERO + r")\s*(?:reais|reias|real)\b", re.I)
RE_COM_ROTULO = re.compile(r"(?:valor|total|pagar|pagamento|fatura|cobran[çc]a|import[âa]ncia)[^\d\n]{0,30}?(\d{1,3}(?:[.\s]\d{3})*,\d{2}|\d+[.,]\d{2})(?![\d/])", re.I)
RE_ROTULO_PERTO = re.compile(r"(valor|total|pagar|fatura)[^\d\n]{0,30}$", re.I)

MESES = {"jan": 1, "fev": 2, "mar": 3, "abr": 4, "mai": 5, "jun": 6, "jul": 7, "ago": 8, "set": 9, "out": 10, "nov": 11, "dez": 12}
RE_DATA = re.compile(r"(?<!\d)(\d{1,2})\s?[/.\-]\s?(\d{1,2})\s?[/.\-]\s?(\d{4}|\d{2})(?!\d)")
RE_DATA_POR_EXTENSO = re.compile(r"(?<!\d)(\d{1,2})\s*(?:de\s+|/)?(jan|fev|mar|abr|mai|jun|jul|ago|set|out|nov|dez)[a-zç]*\.?\s*(?:de\s+|/)?(\d{4})", re.I)
RE_VENCIMENTO_PERTO = re.compile(r"venc\w*[^\d\n]{0,24}$", re.I)


def _numero(texto: str) -> float | None:
    t = re.sub(r"\s", "", texto)
    decimal = re.search(r"[.,]\d{2}$", t)
    inteiro = re.sub(r"[.,]", "", t[:decimal.start()] if decimal else t)
    try:
        return float(inteiro + ("." + t[-2:] if decimal else ""))
    except ValueError:
        return None


def valores(texto: str) -> list[float]:
    """Valores em reais escritos no texto. O primeiro é o principal: o que vem junto de "valor", "total" ou "pagar"; senão, o primeiro com "R$"."""
    achados: list[tuple[int, int, float]] = []  # (prioridade, posição, valor)
    for rx, prioridade in ((RE_COM_CIFRAO, 1), (RE_COM_ROTULO, 0), (RE_POR_EXTENSO, 2)):
        for m in rx.finditer(texto):
            v = _numero(m.group(1))
            if v is None or not 0 < v < 100_000_000:
                continue
            perto = prioridade == 1 and RE_ROTULO_PERTO.search(texto[max(0, m.start() - 40):m.start()])
            achados.append((0 if perto else prioridade, m.start(), v))
    unicos: list[float] = []
    for _, _, v in sorted(achados):
        if all(abs(v - u) >= 0.005 for u in unicos):
            unicos.append(v)
    return unicos[:12]


def datas(texto: str) -> list[date]:
    """Datas escritas no texto. A primeira é a principal: a que vem depois de "vencimento"; senão, a primeira."""
    achados: list[tuple[int, int, date]] = []
    for m in RE_DATA.finditer(texto):
        dia, mes, ano = int(m.group(1)), int(m.group(2)), int(m.group(3))
        ano += 2000 if ano < 100 else 0
        _guardar(achados, texto, m.start(), dia, mes, ano)
    for m in RE_DATA_POR_EXTENSO.finditer(texto):
        _guardar(achados, texto, m.start(), int(m.group(1)), MESES[m.group(2).lower()], int(m.group(3)))
    unicas: list[date] = []
    for _, _, d in sorted(achados):
        if d not in unicas:
            unicas.append(d)
    return unicas[:12]


def _guardar(achados: list, texto: str, posicao: int, dia: int, mes: int, ano: int) -> None:
    try:
        d = date(ano, mes, dia)
    except ValueError:
        return
    if 2000 <= ano <= 2100:
        perto = RE_VENCIMENTO_PERTO.search(texto[max(0, posicao - 34):posicao])
        achados.append((0 if perto else 1, posicao, d))
