"""Leitura do Pix copia e cola (BR Code, padrão EMV do Banco Central). Sem IA e sem rede."""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from itertools import product

from boleto import cnpj_valido, so_digitos

GUI_PIX = "br.gov.bcb.pix"
# O fim do código ("6304" e os 4 caracteres do CRC) pode vir cortado por quebra de linha ou por hífen do celular.
_FIM = r"6[\s-]*3[\s-]*0[\s-]*4(?:[\s-]*[0-9A-Fa-f]){4}"
RE_FIM = re.compile(_FIM)
# Usada para preservar o código na limpeza de dados pessoais: vai até o último fim possível
RE_PIX = re.compile(r"000201[0-9A-Za-z\s.,:/@*+\-_$%&()=?!;'#]{20,900}" + _FIM)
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


# Trocas comuns da leitura de imagem (OCR): letras e números de desenho parecido
_PARECIDOS = {"g": "q", "q": "g", "O": "0", "o": "0", "0": "O", "l": "1", "I": "1", "1": "l", "S": "5", "5": "S",
              "B": "8", "8": "B", "Z": "2", "2": "Z", "G": "6", "6": "G", "D": "0", "T": "7", "7": "T", "/": "7", "|": "1"}


def _integro(codigo: str) -> bool:
    """O código fecha: estrutura de campos inteira e CRC batendo."""
    if not codigo.startswith("000201") or len(codigo) < 30 or codigo[-8:-4] != "6304" or crc16(codigo[:-4]) != codigo[-4:].upper():
        return False
    try:
        _tlv(codigo)
    except ValueError:
        return False
    return True


def _campos_fecham(codigo: str) -> bool:
    try:
        return "63" in _tlv(codigo)
    except ValueError:
        return False


RE_QUASE_UUID = re.compile(r"[0-9a-fA-FlIOo]{8}-[0-9a-fA-FlIOo]{4}-[0-9a-fA-FlIOo]{4}-[0-9a-fA-FlIOo]{4}-[0-9a-fA-FlIOo]{12}")
_SO_HEXA = str.maketrans({"l": "1", "I": "1", "O": "0", "o": "0"})


def recuperar(texto: str | None) -> str:
    """Remonta um código Pix lido de um print, onde ele chega quebrado em várias linhas.

    Cada quebra de linha pode ter caído num espaço do código (no nome de quem recebe, por exemplo), no meio
    de uma palavra ou depois de um hífen que o celular acrescentou; e a leitura de imagem às vezes põe um
    espaço a mais. Por isso cada emenda é testada de cada forma. Se ainda assim o CRC não bate, tenta trocar
    um único caractere por outro de desenho parecido (q e g, 0 e O, 1 e l). Só devolve um código que fecha
    por inteiro; se nenhum fechar, devolve o texto sem as quebras, como chegou.
    """
    bruto = (texto or "").strip()
    simples = limpar(bruto)
    if _integro(simples):
        return simples
    pedacos = re.split(r"(\s+)", bruto)  # partes e, entre elas, o que as separa
    partes, separadores = pedacos[0::2], pedacos[1::2]
    if not separadores or len(separadores) > 13:
        return simples
    emendas = []
    for anterior, sep in zip(partes, separadores):
        if "\n" not in sep and "\r" not in sep:
            emendas.append((" ", ""))            # espaço na mesma linha: quase sempre é do código
        elif anterior.endswith("-"):
            emendas.append(("-", "", " "))       # quebra depois de hífen: o hífen costuma ser do celular
        else:
            emendas.append(("", " "))
    candidatos = []
    for n, escolha in enumerate(product(*emendas)):
        if n >= 20000:
            break
        codigo = partes[0]
        for emenda, parte in zip(escolha, partes[1:]):
            codigo = (codigo[:-1] if emenda == "-" else codigo + emenda) + parte
        # chave aleatória só tem números e letras de "a" a "f": um "l" ali é um "1" mal lido
        codigo = RE_QUASE_UUID.sub(lambda m: m.group().translate(_SO_HEXA), codigo)
        if _integro(codigo):
            return codigo
        candidatos.append(codigo)
    # Sem CRC batendo: ficam só as formas em que os campos fecham até o fim, e nelas tenta-se uma troca
    estruturais = [c for c in candidatos if _campos_fecham(c)] or candidatos[:4]
    for codigo in estruturais[:8]:
        for i, letra in enumerate(codigo):
            troca = _PARECIDOS.get(letra)
            if troca and _integro(codigo[:i] + troca + codigo[i + 1:]):
                return codigo[:i] + troca + codigo[i + 1:]
    return simples


def achar_codigos(texto: str) -> list[str]:
    """Códigos Pix íntegros dentro de um texto (colado ou lido de imagem), já remontados."""
    achados: list[str] = []
    for inicio in re.finditer("000201", texto):
        for fim in RE_FIM.finditer(texto, inicio.start() + 20, inicio.start() + 1000):
            codigo = recuperar(texto[inicio.start():fim.end()])
            if _integro(codigo):
                if codigo not in achados:
                    achados.append(codigo)
                break
    return achados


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
