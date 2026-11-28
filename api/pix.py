"""Leitura do Pix copia e cola (BR Code, padrão EMV do Banco Central). Sem IA e sem rede."""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from boleto import cnpj_valido, so_digitos

GUI_PIX = "br.gov.bcb.pix"
RE_PIX = re.compile(r"000201[0-9A-Za-z\s.,:/@*+\-_$%&()=?!;'#]{20,900}?6304[0-9A-Fa-f]{4}")
RE_UUID = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$", re.I)


def crc16(dados: str) -> str:
    """CRC16-CCITT-FALSE (polinômio 0x1021, valor inicial 0xFFFF), como exige o BR Code."""
    crc = 0xFFFF
    for byte in dados.encode("utf-8"):
        crc ^= byte << 8
        for _ in range(8):
            crc = ((crc << 1) ^ 0x1021) if crc & 0x8000 else (crc << 1)
            crc &= 0xFFFF
    return f"{crc:04X}"


def _tlv(texto: str) -> dict[str, str]:
    campos: dict[str, str] = {}
    i = 0
    while i + 4 <= len(texto):
        tag, tam = texto[i:i + 2], texto[i + 2:i + 4]
        if not tam.isdigit():
            raise ValueError("tamanho inválido")
        fim = i + 4 + int(tam)
        if fim > len(texto):
            raise ValueError("campo maior que o código")
        campos[tag] = texto[i + 4:fim]
        i = fim
    return campos


def cpf_valido(texto: str | None) -> bool:
    d = so_digitos(texto)
    if len(d) != 11 or d == d[0] * 11:
        return False
    for n in (9, 10):
        soma = sum(int(d[i]) * (n + 1 - i) for i in range(n))
        if (soma * 10 % 11) % 10 != int(d[n]):
            return False
    return True


def tipo_da_chave(chave: str) -> str:
    c = (chave or "").strip()
    if not c:
        return ""
    if "@" in c:
        return "email"
    if c.startswith("+"):
        return "telefone"
    if RE_UUID.match(c):
        return "aleatoria"
    d = so_digitos(c)
    if len(d) == 14 and cnpj_valido(d):
        return "cnpj"
    if len(d) == 11 and cpf_valido(d):
        return "cpf"
    return "desconhecida"


@dataclass
class PixCodigo:
    valido: bool = False
    erros: list[str] = field(default_factory=list)
    nome: str = ""       # nome do recebedor escrito no código (texto livre, não é prova)
    cidade: str = ""
    valor: float | None = None
    chave: str = ""
    tipo_chave: str = ""  # cpf | cnpj | telefone | email | aleatoria | desconhecida | ""
    url: str = ""         # Pix dinâmico: endereço da cobrança no banco/instituição de pagamento
    iniciacao: str = ""   # campo 01: "11" estático (pode ser montado à mão), "12" dinâmico (gerado por sistema)
    mcc: str = ""         # campo 52: ramo de quem recebe; na prática vem zerado quase sempre

    @property
    def dinamico(self) -> bool:
        return bool(self.url)


def limpar(texto: str | None) -> str:
    """Tira quebras de linha que o WhatsApp ou a leitura de imagem inserem no meio do código."""
    return re.sub(r"[\r\n\t]+", "", (texto or "").strip())


def achar_no_texto(texto: str | None) -> str | None:
    m = RE_PIX.search(texto or "")
    return limpar(m.group()) if m else None


def decodificar(codigo: str | None) -> PixCodigo:
    c = limpar(codigo)
    pix = PixCodigo()
    if not c.startswith("000201"):
        pix.erros.append("Não começa como um código Pix.")
        return pix
    if len(c) < 30 or c[-8:-4] != "6304":
        pix.erros.append("O código está incompleto.")
        return pix
    crc_ok = crc16(c[:-4]) == c[-4:].upper()
    try:
        campos = _tlv(c)
    except ValueError:
        pix.erros.append("O código está incompleto ou foi alterado.")
        return pix
    if not crc_ok:
        pix.erros.append("O dígito de conferência não bate: o código foi alterado ou copiado pela metade.")

    for tag in map(lambda n: f"{n:02d}", range(26, 52)):
        try:
            conta = _tlv(campos.get(tag, ""))
        except ValueError:
            continue
        if conta.get("00", "").lower() == GUI_PIX:
            pix.chave = conta.get("01", "")
            pix.url = conta.get("25", "")
            break
    else:
        pix.erros.append("Não é um código do Pix.")

    pix.tipo_chave = tipo_da_chave(pix.chave)
    pix.iniciacao = campos.get("01", "")
    pix.mcc = campos.get("52", "")
    pix.nome = campos.get("59", "").strip()
    pix.cidade = campos.get("60", "").strip()
    try:
        pix.valor = float(campos["54"]) if campos.get("54") else None
    except ValueError:
        pix.valor = None
    pix.valido = not pix.erros
    return pix


def montar(chave: str, nome: str, cidade: str, valor: float | None = None, txid: str = "***", dinamico: bool = False, url: str = "") -> str:
    """Gera um Pix copia e cola estático. Usado só para criar exemplos fictícios de teste."""
    def campo(tag: str, valor_campo: str) -> str:
        return f"{tag}{len(valor_campo):02d}{valor_campo}"

    conta = campo("00", GUI_PIX) + (campo("25", url) if url else campo("01", chave))
    corpo = campo("00", "01") + (campo("01", "12") if dinamico or url else "") + campo("26", conta) + campo("52", "0000") + campo("53", "986")
    if valor is not None:
        corpo += campo("54", f"{valor:.2f}")
    corpo += campo("58", "BR") + campo("59", nome[:25]) + campo("60", cidade[:15])
    corpo += campo("62", campo("05", txid)) + "6304"
    return corpo + crc16(corpo)
