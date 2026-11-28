"""Checagem do site de uma cobrança: endereço, idade do domínio (RDAP) e sinais no próprio endereço."""
from __future__ import annotations

import ipaddress
import re
import time
from dataclasses import dataclass
from datetime import date, datetime
from urllib.parse import urlsplit

import httpx

from boleto import normalizar_nome, so_digitos

RE_URL = re.compile(r"\bhttps?://[^\s<>\"']+|\bwww\.[^\s<>\"']+", re.I)
RE_DOMINIO = re.compile(
    r"\b(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+(?:com|net|org|gov|edu|app|site|online|store|shop|info|link|top|xyz|"
    r"click|live|vip|cloud|digital|br|io|me|co|example)(?:\.br)?\b(?:/[^\s<>\"']*)?", re.I)
SEGUNDO_NIVEL_BR = {"com", "net", "org", "gov", "edu", "app", "art", "blog", "dev", "eco", "emp", "ind", "inf", "log",
                    "mil", "ong", "seg", "srv", "tec", "tv", "wiki", "adv", "jus", "leg", "mp"}
ENCURTADORES = {"bit.ly", "tinyurl.com", "cutt.ly", "is.gd", "t.co", "goo.gl", "ow.ly", "rebrand.ly", "encurtador.com.br",
                "abre.ai", "l1nk.dev", "shre.ink", "tiny.cc", "acesse.one", "acesse.dev", "s.id", "rb.gy", "t.ly"}
RDAP_BR = "https://rdap.registro.br/domain/"
RDAP_GERAL = "https://rdap.org/domain/"
RDAP_IANA = "https://data.iana.org/rdap/dns.json"
CACHE_S = 6 * 3600
_cache: dict[str, tuple[float, "Registro | None"]] = {}


@dataclass
class Registro:
    criado_em: date | None
    dono_documento: str  # CNPJ/CPF do titular (só domínios .br)
    dono_nome: str


def extrair_links(texto: str | None) -> list[str]:
    achados: list[str] = []
    for rx in (RE_URL, RE_DOMINIO):
        for m in rx.finditer(texto or ""):
            link = m.group().rstrip(".,;:)!?")
            if "@" in (texto or "")[max(0, m.start() - 1):m.start()]:
                continue  # parte de um e-mail
            if dominio_de(link) and all(dominio_de(link) != dominio_de(a) for a in achados):
                achados.append(link)
    return achados


def host_de(link: str) -> str:
    alvo = link if "://" in link else "http://" + link
    try:
        return (urlsplit(alvo).hostname or "").lower().strip(".")
    except ValueError:
        return ""


def dominio_de(link: str) -> str:
    """Domínio registrável: 'pague.energia-sul.com.br/x' -> 'energia-sul.com.br'."""
    host = host_de(link)
    if not host or "." not in host:
        return ""
    if eh_ip(host):
        return host
    partes = host.split(".")
    if partes[-1] == "br" and len(partes) >= 3 and partes[-2] in SEGUNDO_NIVEL_BR:
        return ".".join(partes[-3:])
    return ".".join(partes[-2:])


def eh_ip(host: str) -> bool:
    try:
        ipaddress.ip_address(host)
        return True
    except ValueError:
        return False


def encurtador(link: str) -> bool:
    return dominio_de(link) in ENCURTADORES or host_de(link) in ENCURTADORES


def imita(dominio: str, marcas: list[str]) -> str | None:
    """Devolve a marca que o endereço usa no nome sem ser um dos sites oficiais dela."""
    rotulo = re.sub(r"[^a-z0-9]", "", dominio.split(".")[0])
    for marca in marcas:
        chave = normalizar_nome(marca).replace(" ", "").lower()
        if len(chave) >= 4 and chave in rotulo:
            return marca
    return None


_servidores_rdap: tuple[float, dict[str, str]] | None = None


async def _rdap_do_tld(client: httpx.AsyncClient, tld: str) -> str:
    """Servidor RDAP oficial de cada terminação (.com, .org...), pela lista pública da IANA.

    Consultar o registro direto é mais estável do que passar pelo redirecionador rdap.org,
    que serve de reserva se a lista não puder ser lida.
    """
    global _servidores_rdap
    if not _servidores_rdap or time.monotonic() - _servidores_rdap[0] > 24 * 3600:
        mapa: dict[str, str] = {}
        try:
            r = await client.get(RDAP_IANA, timeout=5)
            for tlds, urls in r.json().get("services", []):
                base = next((u for u in urls if u.startswith("https://")), "")
                if base:
                    for t in tlds:
                        mapa[t.lower()] = base.rstrip("/") + "/domain/"
        except (httpx.HTTPError, ValueError, TypeError):
            pass
        if mapa:
            _servidores_rdap = (time.monotonic(), mapa)
    return (_servidores_rdap[1] if _servidores_rdap else {}).get(tld.lower(), RDAP_GERAL)


async def consultar_registro(client: httpx.AsyncClient, dominio: str) -> Registro | None:
    """Idade e dono do domínio pelo RDAP (registro.br para .br; rdap.org para os demais). None se não deu."""
    agora = time.monotonic()
    if dominio in _cache and agora - _cache[dominio][0] < CACHE_S:
        return _cache[dominio][1]
    if eh_ip(dominio) or dominio.endswith(".example"):
        return None
    base = RDAP_BR if dominio.endswith(".br") else await _rdap_do_tld(client, dominio.rsplit(".", 1)[-1])
    registro: Registro | None = None
    try:
        r = await client.get(base + dominio, follow_redirects=True, timeout=5)
        if r.status_code == 200:
            dados = r.json()
            criado = next((e.get("eventDate") for e in dados.get("events", [])
                           if e.get("eventAction") == "registration"), None)
            doc = nome = ""
            for ent in dados.get("entities", []):
                if "registrant" in ent.get("roles", []):
                    doc = so_digitos(ent.get("handle"))
                    for item in (ent.get("vcardArray") or [None, []])[1]:
                        if item and item[0] == "fn":
                            nome = str(item[3])
                    break
            registro = Registro(_data(criado), doc if len(doc) in (11, 14) else "", nome)
    except (httpx.HTTPError, ValueError, KeyError, IndexError, TypeError):
        registro = None
    _cache[dominio] = (agora, registro)
    return registro


def _data(texto: str | None) -> date | None:
    try:
        return datetime.fromisoformat((texto or "").replace("Z", "+00:00")).date()
    except ValueError:
        return None


def ha_quanto_tempo(inicio: date, hoje: date) -> str:
    dias = (hoje - inicio).days
    if dias <= 1:
        return "há 1 dia"
    if dias < 60:
        return f"há {dias} dias"
    if dias < 730:
        return f"há {dias // 30} meses"
    return f"há {dias // 365} anos"
