"""Validação e decodificação de boletos (regras FEBRABAN), sem IA.

Suporta:
- Boleto bancário: linha digitável de 47 dígitos ou código de barras de 44 dígitos.
- Boleto de arrecadação (contas de consumo e tributos): linha de 48 dígitos começando com 8.
"""
from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field
from datetime import date, timedelta
from difflib import SequenceMatcher

# Fator de vencimento: base original 07/10/1997. O fator 9999 caiu em 21/02/2025 e o
# contador reiniciou em 1000 no dia 22/02/2025 (nova base = 29/05/2022).
BASE_ANTIGA = date(1997, 10, 7)
BASE_NOVA = date(2022, 5, 29)


def so_digitos(texto: str | None) -> str:
    return re.sub(r"\D", "", texto or "")


# ---------------------------------------------------------------- dígitos verificadores
def mod10(numero: str) -> int:
    soma, peso = 0, 2
    for d in reversed(numero):
        p = int(d) * peso
        soma += p // 10 + p % 10
        peso = 1 if peso == 2 else 2
    return (10 - soma % 10) % 10


def mod11_bancario(numero: str) -> int:
    """DV geral do código de barras bancário (pesos 2 a 9). Resto 0, 10 ou 11 vira 1."""
    soma, peso = 0, 2
    for d in reversed(numero):
        soma += int(d) * peso
        peso = 2 if peso == 9 else peso + 1
    dv = 11 - soma % 11
    return 1 if dv in (0, 10, 11) else dv


def mod11_arrecadacao(numero: str) -> int:
    soma, peso = 0, 2
    for d in reversed(numero):
        soma += int(d) * peso
        peso = 2 if peso == 9 else peso + 1
    resto = soma % 11
    return 0 if resto in (0, 1) else 11 - resto


# ---------------------------------------------------------------- resultado
@dataclass
class BoletoDecodificado:
    tipo: str  # "bancario" | "arrecadacao" | "invalido"
    entrada: str
    valido: bool = False
    erros: list[str] = field(default_factory=list)
    codigo_barras: str | None = None
    banco_codigo: str | None = None
    moeda: str | None = None
    valor: float | None = None
    fator_vencimento: int | None = None
    vencimento_candidatos: list[date] = field(default_factory=list)

    def vencimento(self, impresso: date | None = None, hoje: date | None = None) -> date | None:
        """Escolhe a data do fator: a que bate com a impressa, ou a mais próxima de hoje."""
        if not self.vencimento_candidatos:
            return None
        if impresso and impresso in self.vencimento_candidatos:
            return impresso
        ref = hoje or date.today()
        return min(self.vencimento_candidatos, key=lambda d: abs((d - ref).days))


def _datas_do_fator(fator: int) -> list[date]:
    if fator == 0:
        return []
    datas = [BASE_ANTIGA + timedelta(days=fator)]
    if fator >= 1000:
        datas.append(BASE_NOVA + timedelta(days=fator))
    return datas


def _bancario_por_barras(barras: str, entrada: str) -> BoletoDecodificado:
    b = BoletoDecodificado(tipo="bancario", entrada=entrada, codigo_barras=barras)
    b.banco_codigo, b.moeda = barras[0:3], barras[3]
    dv = int(barras[4])
    if mod11_bancario(barras[:4] + barras[5:]) != dv:
        b.erros.append("Dígito verificador geral do código de barras não confere.")
    b.fator_vencimento = int(barras[5:9])
    b.vencimento_candidatos = _datas_do_fator(b.fator_vencimento)
    b.valor = int(barras[9:19]) / 100
    if b.moeda != "9":
        b.erros.append(f"Código de moeda {b.moeda} incomum (o real é 9).")
    b.valido = not b.erros
    return b


def decodificar(texto: str) -> BoletoDecodificado:
    """Recebe linha digitável (47 ou 48) ou código de barras (44) e valida."""
    d = so_digitos(texto)

    if len(d) == 47:  # linha digitável bancária
        erros = []
        for nome, corpo, dv in (("1º", d[0:9], d[9]), ("2º", d[10:20], d[20]), ("3º", d[21:31], d[31])):
            if mod10(corpo) != int(dv):
                erros.append(f"Dígito verificador do {nome} campo não confere.")
        barras = d[0:4] + d[32] + d[33:47] + d[4:9] + d[10:20] + d[21:31]
        b = _bancario_por_barras(barras, d)
        b.erros = erros + b.erros
        b.valido = not b.erros
        return b

    if len(d) == 44 and d[0] != "8":  # código de barras bancário
        return _bancario_por_barras(d, d)

    if len(d) in (44, 48) and d[0] == "8":  # arrecadação
        b = BoletoDecodificado(tipo="arrecadacao", entrada=d)
        if len(d) == 48:
            blocos = [d[i:i + 12] for i in range(0, 48, 12)]
            barras = "".join(bl[:11] for bl in blocos)
        else:
            blocos, barras = [], d
        id_valor = barras[2]
        calc = mod10 if id_valor in "67" else mod11_arrecadacao
        for i, bl in enumerate(blocos, 1):
            if calc(bl[:11]) != int(bl[11]):
                b.erros.append(f"Dígito verificador do bloco {i} não confere.")
        if calc(barras[:3] + barras[4:]) != int(barras[3]):
            b.erros.append("Dígito verificador geral não confere.")
        b.codigo_barras = barras
        if id_valor in "68":  # valor efetivo em reais
            b.valor = int(barras[4:15]) / 100
        b.valido = not b.erros
        return b

    b = BoletoDecodificado(tipo="invalido", entrada=d)
    b.erros.append(f"Quantidade de dígitos inválida ({len(d)}). Esperado: 47, 48 ou 44.")
    return b


# ---------------------------------------------------------------- CNPJ
def _valor_cnpj(c: str) -> int:
    return ord(c) - 48  # vale para dígitos e letras (CNPJ alfanumérico, 2026)


def normalizar_cnpj(texto: str | None) -> str:
    return re.sub(r"[^0-9A-Z]", "", (texto or "").upper())


def cnpj_valido(texto: str | None) -> bool:
    c = normalizar_cnpj(texto)
    if len(c) != 14 or not c[12:].isdigit() or len(set(c)) == 1:
        return False
    def dv(base: str, pesos: list[int]) -> int:
        r = sum(_valor_cnpj(ch) * p for ch, p in zip(base, pesos)) % 11
        return 0 if r < 2 else 11 - r
    d1 = dv(c[:12], [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2])
    d2 = dv(c[:12] + str(d1), [6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2])
    return c[12:] == f"{d1}{d2}"


def formatar_cnpj(texto: str) -> str:
    c = normalizar_cnpj(texto)
    return f"{c[0:2]}.{c[2:5]}.{c[5:8]}/{c[8:12]}-{c[12:14]}" if len(c) == 14 else texto


# ---------------------------------------------------------------- comparação de nomes
_SUFIXOS = {"LTDA", "SA", "S", "A", "ME", "EPP", "EIRELI", "MEI", "CIA", "COMPANHIA", "DE", "DA", "DO", "DOS", "DAS", "E"}


def normalizar_nome(nome: str | None) -> str:
    t = unicodedata.normalize("NFKD", nome or "").encode("ascii", "ignore").decode().upper()
    t = re.sub(r"[^A-Z0-9 ]", " ", t)
    return " ".join(p for p in t.split() if p not in _SUFIXOS)


def nomes_parecidos(a: str | None, b: str | None) -> bool:
    na, nb = normalizar_nome(a), normalizar_nome(b)
    if not na or not nb:
        return False
    if na in nb or nb in na:
        return True
    ta, tb = set(na.split()), set(nb.split())
    jaccard = len(ta & tb) / len(ta | tb)
    return jaccard >= 0.5 or SequenceMatcher(None, na, nb).ratio() >= 0.75


# ---------------------------------------------------------------- utilidades de leitura
def parse_valor(texto: str | None) -> float | None:
    if not texto:
        return None
    t = re.sub(r"[^0-9,\.]", "", texto)
    if not t:
        return None
    if "," in t:
        t = t.replace(".", "").replace(",", ".")
    try:
        return round(float(t), 2)
    except ValueError:
        return None


def parse_data(texto: str | None) -> date | None:
    m = re.search(r"(\d{2})/(\d{2})/(\d{4})", texto or "")
    if not m:
        return None
    try:
        return date(int(m.group(3)), int(m.group(2)), int(m.group(1)))
    except ValueError:
        return None


def codigo_banco_impresso(texto: str | None) -> str | None:
    m = re.search(r"(\d{3})", texto or "")
    return m.group(1) if m else None
