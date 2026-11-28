"""Motor do Escudo: confere um pedido de pagamento, link ou dados e devolve os sinais encontrados.

Quem decide são as regras deste arquivo. A IA só lê a mensagem (empresa citada e jeito do texto)
e nunca muda o resultado de uma checagem. O Escudo nunca afirma que algo é seguro.
"""
from __future__ import annotations

import asyncio
import re
import unicodedata
from dataclasses import asdict, dataclass
from datetime import date
from typing import Literal

import httpx
from pydantic import BaseModel, Field

import dados
import ia
import pix as pixlib
import reputacao
import sites
from analise import consultar_banco, consultar_cnpj, parse_data_iso
from boleto import cnpj_valido, decodificar, formatar_cnpj, nomes_parecidos, normalizar_cnpj, so_digitos
from privacidade import RE_CNPJ, RE_LINHA, mascarar

ALERTA, OK, INFO = "alerta", "ok", "info"
SITE_NOVO_DIAS = 90
EMPRESA_NOVA_DIAS = 180

RE_URGENCIA = re.compile(r"\b(urgente|hoje|imediat|últim[oa] aviso|ultim[oa] aviso|em \d+ ?h|24 ?h|prazo|expira|agora mesmo)", re.I)
RE_AMEACA = re.compile(r"\b(corte|cortad|bloque|suspens|cancelad|negativ|protest|multa|apreen|devolvid[oa] ao remetente)", re.I)
RE_CODIGO = re.compile(r"\b(c[óo]digo de (verifica|seguran|confirma)|token|senha|c[óo]digo que (chegou|enviamos)|cvv)", re.I)
RE_DADOS = re.compile(r"\b(confirme seus dados|atualiz\w+ (seu|o) cadastro|informe (seu|o) cpf|dados banc[áa]rios|n[úu]mero do cart[ãa]o)", re.I)


class Pedido(BaseModel):
    pedido: Literal["pagar", "link", "dados"] = "pagar"
    pix: str | None = Field(default=None, max_length=1200)
    linha: str | None = Field(default=None, max_length=120)
    texto: str | None = Field(default=None, max_length=6000)
    links: list[str] = Field(default_factory=list, max_length=5)
    cnpjs: list[str] = Field(default_factory=list, max_length=5)
    empresa: str | None = Field(default=None, max_length=80)


@dataclass
class Checagem:
    id: str
    titulo: str
    status: str
    detalhe: str
    fonte: str = ""


def _norm(texto: str | None) -> str:
    sem_acento = unicodedata.normalize("NFKD", texto or "").encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]", "", sem_acento.lower())


_MINUSCULAS = {"da", "de", "do", "das", "dos", "e"}
_SIGLAS = {"sa", "s.a.", "s/a", "me", "epp", "eireli", "mei"}


def _nome(razao: str) -> str:
    """'BANCO DO BRASIL SA' -> 'Banco do Brasil SA'."""
    partes = []
    for p in (razao or "").split():
        baixo = p.lower()
        partes.append(baixo if baixo in _MINUSCULAS and partes else p.upper() if baixo in _SIGLAS else p.capitalize())
    texto = " ".join(partes)
    return texto if len(texto) <= 60 else texto[:57].rstrip() + "..."


def _artigo(empresa: str) -> str:
    """'a Energia Sul', 'os Correios', 'o Nubank'. Sem cadastro, usa 'a' (a empresa)."""
    if not empresa:
        return "quem cobrou"
    return f"{(oficial_da(empresa) or {}).get('artigo', 'a')} {empresa}"


def oficial_da(empresa: str | None) -> dict | None:
    alvo = _norm(empresa)
    if len(alvo) < 3:
        return None
    for site in dados.sites_oficiais():
        for nome in site.get("nomes", []):
            n = _norm(nome)
            if n and (n in alvo or alvo in n):
                return site
    return None


def _e_oficial(host: str, site: dict) -> bool:
    return any(host == d or host.endswith("." + d) for d in site.get("dominios", []))


def preparar(pedido: Pedido) -> dict:
    """Junta o que veio do navegador com o que dá para tirar do texto, já com dados pessoais escondidos."""
    texto = mascarar(pedido.texto)
    codigo_pix = pixlib.limpar(pedido.pix) or pixlib.achar_no_texto(texto) or ""
    linha = so_digitos(pedido.linha)
    if not linha:
        m = RE_LINHA.search(texto)
        linha = so_digitos(m.group()) if m else ""
    sem_codigos = RE_LINHA.sub(" ", pixlib.RE_PIX.sub(" ", texto))
    cnpjs = [normalizar_cnpj(c) for c in pedido.cnpjs] + [normalizar_cnpj(m.group()) for m in RE_CNPJ.finditer(sem_codigos)]
    cnpjs = [c for c in dict.fromkeys(cnpjs) if len(c) == 14][:3]
    links = list(pedido.links) + sites.extrair_links(sem_codigos)
    vistos: dict[str, str] = {}
    for link in links:
        dominio = sites.dominio_de(link)
        if dominio and dominio not in vistos:
            vistos[dominio] = link
    return {"texto": texto, "pix": codigo_pix, "linha": linha, "cnpjs": cnpjs, "links": list(vistos.values())[:3]}


async def ler_texto(texto: str) -> dict:
    """Empresa citada e jeito da mensagem. Regras por palavra-chave somadas à leitura da IA (que pode falhar)."""
    sinais = {"urgencia": bool(RE_URGENCIA.search(texto)), "ameaca": bool(RE_AMEACA.search(texto)),
              "pede_codigo_ou_senha": bool(RE_CODIGO.search(texto)), "pede_dados_pessoais": bool(RE_DADOS.search(texto))}
    empresa = ""
    if len(texto.strip()) >= 12:
        try:
            lido = await asyncio.to_thread(ia.ler_mensagem, texto)
            empresa = (lido.get("empresa_citada") or "").strip()[:60]
            for chave in sinais:
                sinais[chave] = sinais[chave] or bool(lido.get(chave))
        except Exception:  # noqa: BLE001 - sem IA, seguem as regras por palavra-chave
            pass
    return {"empresa": empresa, "sinais": sinais}


async def analisar_pedido(pedido: Pedido, hoje: date | None = None) -> dict:
    hoje = hoje or date.today()
    p = preparar(pedido)
    leitura = await ler_texto(p["texto"]) if p["texto"] else {"empresa": "", "sinais": {}}
    empresa = (pedido.empresa or "").strip() or leitura["empresa"]
    oficial = oficial_da(empresa)
    checks: list[Checagem] = []
    indicadores: list[str] = []

    async with httpx.AsyncClient(timeout=6, headers={"User-Agent": "escudo/1.0"}) as client:
        codigo = pixlib.decodificar(p["pix"]) if p["pix"] else None
        if codigo:
            await _checar_quem_recebe(client, codigo, empresa, checks, indicadores)
        for cnpj in p["cnpjs"]:
            await _checar_cnpj(client, cnpj, empresa, hoje, checks, indicadores)
        for link in p["links"]:
            await _checar_site(client, link, empresa, oficial, hoje, checks, indicadores)
        if codigo:
            _checar_codigo_pix(codigo, checks)
        if p["linha"]:
            await _checar_boleto(client, p["linha"], checks)
    _checar_mensagem(pedido.pedido, leitura["sinais"], checks)

    confirmado = dados.golpe_confirmado(indicadores)
    return montar_resultado(pedido.pedido, empresa, checks, confirmado, indicadores)


async def _checar_quem_recebe(client, codigo: pixlib.PixCodigo, empresa: str, checks, indicadores) -> None:
    if codigo.chave:
        indicadores.append(dados.hash_chave(codigo.chave))
    fonte = "Conferido no código Pix"
    titulo = "Quem recebe o dinheiro"
    if not codigo.valido and not codigo.chave and not codigo.url:
        return
    if codigo.tipo_chave == "cpf":
        checks.append(Checagem("recebedor", titulo, ALERTA, f"Uma pessoa, não {_artigo(empresa)}.", fonte))
    elif codigo.tipo_chave in ("telefone", "email"):
        tipo = "um telefone" if codigo.tipo_chave == "telefone" else "um e-mail"
        checks.append(Checagem("recebedor", titulo, ALERTA,
                               f"A chave é {tipo}, não um CNPJ. Não dá para saber se é {_artigo(empresa)}.", fonte))
    elif codigo.tipo_chave == "cnpj":
        indicadores.append("cnpj:" + normalizar_cnpj(codigo.chave))
        estado, emp = await consultar_cnpj(client, codigo.chave)
        if estado != "ok":
            checks.append(Checagem("recebedor", titulo, INFO,
                                   f"A chave é o CNPJ {formatar_cnpj(normalizar_cnpj(codigo.chave))}. Não consegui consultar a empresa agora.", fonte))
            return
        razao, fantasia = emp.get("razao_social") or "", emp.get("nome_fantasia") or ""
        fonte = "Conferido no código Pix e na Receita Federal"
        if empresa and not (nomes_parecidos(empresa, razao) or nomes_parecidos(empresa, fantasia)):
            checks.append(Checagem("recebedor", titulo, ALERTA, f"{_nome(razao)}, não {_artigo(empresa)}.", fonte))
        else:
            checks.append(Checagem("recebedor", titulo, OK, f"{_nome(razao)}. Confira esse nome no app do banco antes de confirmar.", fonte))
    elif codigo.nome and empresa and not nomes_parecidos(codigo.nome, empresa):
        checks.append(Checagem("recebedor", titulo, ALERTA,
                               f"O código diz “{_nome(codigo.nome)}”, não {_artigo(empresa)}.", fonte))
    elif codigo.nome:
        checks.append(Checagem("recebedor", titulo, INFO,
                               f"O código diz “{_nome(codigo.nome)}”. Esse nome pode ser escrito por qualquer pessoa: confira no app do banco.", fonte))


async def _checar_cnpj(client, cnpj: str, empresa: str, hoje: date, checks, indicadores) -> None:
    titulo, fonte = "CNPJ da mensagem", "Conferido na Receita Federal"
    indicadores.append("cnpj:" + cnpj)
    if not cnpj_valido(cnpj):
        checks.append(Checagem("cnpj", titulo, ALERTA, "Esse número não é um CNPJ de verdade.", "Conferido pelos dígitos do CNPJ"))
        return
    estado, emp = await consultar_cnpj(client, cnpj)
    if estado == "nao_encontrado":
        checks.append(Checagem("cnpj", titulo, ALERTA, "Não existe na Receita Federal.", fonte))
        return
    if estado != "ok":
        checks.append(Checagem("cnpj", titulo, INFO, "Não consegui consultar a Receita Federal agora.", ""))
        return
    razao, fantasia = emp.get("razao_social") or "", emp.get("nome_fantasia") or ""
    situacao = (emp.get("descricao_situacao_cadastral") or "").upper()
    inicio = parse_data_iso(emp.get("data_inicio_atividade"))
    problemas: list[str] = []
    if inicio and (hoje - inicio).days < EMPRESA_NOVA_DIAS:
        problemas.append(f"Aberto {sites.ha_quanto_tempo(inicio, hoje)}.")
    if situacao and situacao != "ATIVA":
        problemas.append(f"Situação {situacao.lower()} na Receita.")
    if empresa and not (nomes_parecidos(empresa, razao) or nomes_parecidos(empresa, fantasia)):
        problemas.append(f"É de “{_nome(razao)}”, não d{_artigo(empresa)}.")
    if problemas:
        checks.append(Checagem("cnpj", titulo, ALERTA, " ".join(problemas), fonte))
    else:
        desde = f", aberta {sites.ha_quanto_tempo(inicio, hoje)}" if inicio else ""
        checks.append(Checagem("cnpj", titulo, OK, f"{_nome(razao)}, ativa{desde}.", fonte))


async def _checar_site(client, link: str, empresa: str, oficial: dict | None, hoje: date, checks, indicadores) -> None:
    titulo = "Site da cobrança"
    host, dominio = sites.host_de(link), sites.dominio_de(link)
    if not dominio:
        return
    indicadores.append("dominio:" + dominio)
    if oficial and _e_oficial(host, oficial):
        checks.append(Checagem("site", titulo, OK, f"É um site oficial cadastrado pela equipe ({oficial['empresa']}).",
                               "Conferido na lista de sites oficiais"))
        return
    problemas: list[str] = []
    fontes: list[str] = []
    registro = await sites.consultar_registro(client, dominio)
    if registro and registro.criado_em and (hoje - registro.criado_em).days < SITE_NOVO_DIAS:
        problemas.append(f"Criado {sites.ha_quanto_tempo(registro.criado_em, hoje)}.")
        fontes.append("no registro do domínio")
    if oficial:
        problemas.append("Não é o oficial.")
        fontes.append("na lista de sites oficiais")
    else:
        marcas = [n for s in dados.sites_oficiais() for n in s.get("nomes", []) if len(_norm(n)) >= 6
                  and not any(dominio == d or dominio.endswith("." + d) for d in s.get("dominios", []))]
        imitada = sites.imita(dominio, marcas)
        if imitada:
            problemas.append(f"Usa o nome {imitada}, mas não é o site oficial.")
            fontes.append("na lista de sites oficiais")
    if sites.encurtador(link):
        problemas.append("É um link encurtado, que esconde o endereço de verdade.")
    if sites.eh_ip(host):
        problemas.append("O endereço é só um número, sem nome de site.")
    if host.startswith("xn--") or ".xn--" in host:
        problemas.append("O endereço usa letras especiais que imitam outras.")
    # Reputação em listas de segurança: só gera alerta. Não constar em lista nunca vira sinal bom.
    rep = None if sites.encurtador(link) or sites.eh_ip(host) else await reputacao.consultar(client, host.removeprefix("www."))
    if rep and rep.alerta:
        problemas.append(f"{rep.perigoso} serviços de segurança marcam este site como perigoso.")
        fontes.append(reputacao.FONTE)
    fonte =("Conferido " + " e ".join(dict.fromkeys(fontes))) if fontes else "Conferido no endereço do link"
    if problemas:
        checks.append(Checagem("site", titulo, ALERTA, " ".join(problemas), fonte))
    elif registro and registro.criado_em:
        checks.append(Checagem("site", titulo, INFO,
                               f"{dominio}, criado {sites.ha_quanto_tempo(registro.criado_em, hoje)}. Não sei dizer se é o oficial.",
                               "Conferido no registro do domínio"))
    else:
        checks.append(Checagem("site", titulo, INFO, f"{dominio}: não consegui ver quando foi criado nem de quem é.", ""))


def _checar_codigo_pix(codigo: pixlib.PixCodigo, checks) -> None:
    if not codigo.valido:
        checks.append(Checagem("pix", "Código Pix", ALERTA, codigo.erros[0], "Conferido no código Pix"))
    elif codigo.tipo_chave in ("cpf", "cnpj"):
        checks.append(Checagem("pix", "Código Pix", OK, "Funciona. O código está inteiro.", ""))
    else:
        checks.append(Checagem("pix", "Código Pix", OK, "Funciona, mas não mostra quem recebe.", ""))


async def _checar_boleto(client, linha: str, checks) -> None:
    fonte = "Conferido no código do boleto"
    dec = decodificar(linha)
    if dec.tipo == "invalido":
        checks.append(Checagem("boleto", "Linha do boleto", ALERTA, "Não tem o formato de um boleto.", fonte))
        return
    if not dec.valido:
        checks.append(Checagem("boleto", "Linha do boleto", ALERTA,
                               "Os dígitos de conferência não batem: a linha foi alterada ou copiada com erro.", fonte))
        return
    checks.append(Checagem("boleto", "Linha do boleto", OK, "Os dígitos de conferência batem.", fonte))
    if dec.tipo == "bancario" and dec.banco_codigo:
        banco = await consultar_banco(client, dec.banco_codigo)
        nome = (banco or {}).get("fullName") or (banco or {}).get("name") or f"banco {dec.banco_codigo}"
        checks.append(Checagem("banco", "Banco do boleto", INFO,
                               f"O dinheiro vai para o {nome}. Veja se é o banco que aparece no boleto.", fonte))
    if dec.valor:
        valor = f"{dec.valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
        checks.append(Checagem("valor", "Valor do boleto", INFO, f"O código cobra R$ {valor}. Veja se é o valor esperado.", fonte))


def _checar_mensagem(tipo_pedido: str, sinais: dict, checks) -> None:
    fonte = "Lido na mensagem"
    if sinais.get("pede_codigo_ou_senha"):
        checks.append(Checagem("codigo", "Pedido de código ou senha", ALERTA,
                               "Empresas e bancos não pedem código nem senha por mensagem.", fonte))
    elif sinais.get("pede_dados_pessoais") and tipo_pedido == "dados":
        checks.append(Checagem("dados", "Pedido de dados", ALERTA,
                               "Pede dados seus por mensagem. Confirme pelo canal oficial antes de informar.", fonte))
    if sinais.get("urgencia") and sinais.get("ameaca"):
        checks.append(Checagem("pressa", "Jeito da mensagem", ALERTA, "Tem pressa e ameaça, o que é comum em golpes.", fonte))
    elif sinais.get("urgencia") or sinais.get("ameaca"):
        checks.append(Checagem("pressa", "Jeito da mensagem", INFO, "Pede pressa. Golpes costumam apressar a decisão.", fonte))


def montar_resultado(tipo_pedido: str, empresa: str, checks: list[Checagem], confirmado: dict | None,
                     indicadores: list[str]) -> dict:
    alertas = [c for c in checks if c.status == ALERTA]
    conferidos = [c for c in checks if c.status in (ALERTA, OK)]
    if alertas or confirmado:
        nivel, titulo = "sinais", "Sinais de golpe"
        n = len(alertas)
        if not n:
            resumo = "Um caso parecido já foi confirmado como golpe"
        elif empresa:
            resumo = f"{n} ponto não bate com {_artigo(empresa)}" if n == 1 else f"{n} pontos não batem com {_artigo(empresa)}"
        else:
            resumo = "1 ponto pede atenção" if n == 1 else f"{n} pontos pedem atenção"
    elif conferidos:
        nivel, titulo = "nenhum", "Nenhum sinal encontrado"
        resumo = "Isso não garante que a cobrança é verdadeira"
    else:
        nivel, titulo = "nao_verificavel", "Não deu para verificar"
        resumo = "Faltou informação para conferir"

    onde = f"Fale com {_artigo(empresa)} pelo app ou pela fatura." if empresa else "Fale com a empresa por um canal oficial."
    nota = {"sinais": f"Na dúvida, não pague. {onde}",
            "nenhum": f"O Escudo não garante que é verdadeiro. {onde}",
            "nao_verificavel": f"Sem conferir, não pague e não clique. {onde}"}[nivel]
    texto_confirmado = None
    if confirmado:
        alvo = {"site": "este site", "link": "este site"}.get(confirmado.get("tipo", ""), "estes dados")
        texto_confirmado = f"Cobranças com {alvo} foram confirmadas como golpe pela equipe do Escudo."
    return {
        "nivel": nivel, "titulo": titulo, "resumo": resumo, "empresa": empresa,
        "confirmado": texto_confirmado, "checagens": [asdict(c) for c in checks], "nota": nota,
        "passos": passos(tipo_pedido, empresa), "relatavel": nivel == "sinais",
        "relato": {"pedido": tipo_pedido, "empresa": empresa, "indicadores": list(dict.fromkeys(indicadores)),
                   "sinais": [f"{c.titulo}: {c.detalhe}" for c in alertas]},
    }


def passos(tipo_pedido: str, empresa: str) -> list[dict]:
    quem = f"Fale com {_artigo(empresa)}" if empresa else "Fale com a empresa"
    primeiro = {"pagar": ("Não pague e não clique", "Mesmo que a mensagem diga que é urgente."),
                "link": ("Não clique no link", "Mesmo que a mensagem diga que é urgente."),
                "dados": ("Não informe dados nem códigos", "Mesmo que a mensagem diga que é urgente.")}[tipo_pedido]
    terceiro = {"pagar": ("Já pagou? Fale com seu banco", "Peça a devolução do Pix ou a contestação do boleto o quanto antes."),
                "link": ("Já clicou? Troque suas senhas", "Comece pelo banco e pelo e-mail e avise o seu banco."),
                "dados": ("Já informou? Avise seu banco", "Troque suas senhas e acompanhe o extrato.")}[tipo_pedido]
    return [{"titulo": primeiro[0], "detalhe": primeiro[1]},
            {"titulo": quem, "detalhe": "Pelo app ou pelo número da sua fatura."},
            {"titulo": terceiro[0], "detalhe": terceiro[1]}]


FONTE_BOLETO = {"linha": "Conferido no código do boleto", "consistencia": "Conferido no código de barras",
                "banco": "Conferido no código do boleto", "valor": "Conferido no código do boleto",
                "vencimento": "Conferido no código do boleto", "cnpj": "Conferido na Receita Federal",
                "idade": "Conferido na Receita Federal", "nome": "Conferido na Receita Federal", "visual": "Lido no documento"}


def resultado_de_boleto(antigo: dict, tipo_pedido: str = "pagar") -> dict:
    """Converte a análise completa de um boleto (arquivo) para o formato de sinais do Escudo."""
    mapa = {"critico": ALERTA, "alerta": ALERTA, "ok": OK, "info": INFO}
    checks = [Checagem(c["id"], c["titulo"], mapa.get(c["status"], INFO), c["detalhe"], FONTE_BOLETO.get(c["id"], ""))
              for c in antigo.get("checagens", [])]
    extraido = (antigo.get("dados") or {}).get("extraido") or {}
    empresa = (extraido.get("beneficiario_nome") or "").strip().title()[:60]
    indicadores = []
    doc = normalizar_cnpj(extraido.get("beneficiario_documento"))
    if len(doc) == 14:
        indicadores.append("cnpj:" + doc)
    return montar_resultado(tipo_pedido, empresa, checks, dados.golpe_confirmado(indicadores), indicadores)
