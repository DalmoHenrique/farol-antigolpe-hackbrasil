"""Esconde dados pessoais (CPF, telefone, e-mail) de textos antes de qualquer uso ou gravação.

O navegador já faz isso antes de enviar. A API repete, para o caso de algo ter escapado.
Códigos Pix, linhas de boleto, CNPJs e links são preservados: são dados da cobrança, não da pessoa.
"""
from __future__ import annotations

import re

from pix import RE_PIX

# Código Pix com o final ilegível (lido de imagem): preserva as linhas seguidas dele
RE_PIX_SOLTO = re.compile(r"000201[^\n]{10,}(?:\n[^\n]+){0,9}")

RE_CNPJ = re.compile(r"\b\d{2}\.?\d{3}\.?\d{3}/\d{4}-?\d{2}\b|\b\d{14}\b")
RE_LINHA = re.compile(r"\b\d{5}\.?\d{5}\s*\d{5}\.?\d{6}\s*\d{5}\.?\d{6}\s*\d\s*\d{14}\b|\b8\d{10}[\s-]*\d\s*(?:\d{11}[\s-]*\d\s*){3}")
# Sequência longa de dígitos (44 a 48, com espaços, pontos ou hifens): é código de boleto, não telefone nem CPF
# Na leitura de imagem um dígito pode sair como letra parecida (0 e O, 1 e l): a sequência é preservada assim mesmo
RE_NUMERAO = re.compile(r"\d(?:[\s.\-]{0,3}[\dOolI|SB]){43,60}")
RE_URL = re.compile(r"\bhttps?://[^\s<>\"']+|\bwww\.[^\s<>\"']+", re.I)
RE_CPF = re.compile(r"(?<![\d.])\d{3}\.\d{3}\.\d{3}-\d{2}(?!\d)|(?<![\d.])\d{11}(?![\d.])")
RE_TELEFONE = re.compile(r"(?<![\d.,])(?:\+?55[\s.-]?)?\(?\d{2}\)?[\s.-]?9?\d{4}[\s.-]?\d{4}(?![\d,])")
RE_CARTAO = re.compile(r"(?<![\d.])(?:\d{4}[ -]?){3}\d{1,7}(?![\d,])")
RE_EMAIL = re.compile(r"\b[\w.+-]+@[\w-]+(?:\.[\w-]+)+\b")

LIMITE_TEXTO = 20000


def mascarar(texto: str | None) -> str:
    t = (texto or "")[:LIMITE_TEXTO]
    guardados: list[str] = []

    def guardar(m: re.Match) -> str:
        guardados.append(m.group())
        return f"\x00{len(guardados) - 1}\x00"

    for rx in (RE_PIX, RE_PIX_SOLTO, RE_URL, RE_NUMERAO, RE_LINHA, RE_CNPJ):
        t = rx.sub(guardar, t)
    t = RE_EMAIL.sub("[e-mail escondido]", t)
    t = RE_CARTAO.sub("[cartão escondido]", t)
    t = RE_CPF.sub("[CPF escondido]", t)
    t = RE_TELEFONE.sub("[telefone escondido]", t)
    return re.sub(r"\x00(\d+)\x00", lambda m: guardados[int(m.group(1))], t)
