"""API do Escudo: confere cobranças (Pix, boleto, link, mensagem), responde dúvidas e recebe relatos."""
from __future__ import annotations

import asyncio
import json
import logging
import os
import re
import time
from collections import defaultdict, deque
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Literal

from fastapi import Depends, FastAPI, File, Form, Header, HTTPException, Request, Response, UploadFile
from pydantic import BaseModel, Field

import conferencia
import dados
import escudo
import ia
import leitura
import pix as pixlib
import voz
from analise import analisar
from boleto import decodificar, so_digitos
from privacidade import mascarar

log = logging.getLogger("escudo")
app = FastAPI(title="Escudo", docs_url=None, redoc_url=None)

TIPOS = {"image/jpeg", "image/png", "image/webp", "image/heic", "image/heif", "application/pdf"}
TAMANHO_MAX = 8 * 1024 * 1024
ORCAMENTO_RELEITURA_S = 10  # só relê se a primeira leitura terminou rápido
PROJETO = os.environ.get("GOOGLE_CLOUD_PROJECT", "project-5ad7775d-4962-452d-a49")
REVISORES = {e.strip().lower() for e in os.environ.get("ESCUDO_REVISORES", "").split(",") if e.strip()}
BASE = json.loads((Path(__file__).parent / "base_assistente.json").read_text(encoding="utf-8"))
ITENS = {i["id"]: i for i in BASE["itens"]}
RE_INDICADOR = re.compile(r"^(dominio|cnpj|pix|arrec|boleto):[\w.\-]{1,80}$")


# ---------------------------------------------------------------- proteção contra abuso
_chamadas: dict[str, deque] = defaultdict(deque)


def limite(maximo: int, janela_s: int = 300):
    """Limite de chamadas por origem e por rota. Simples e em memória: basta para até 3 instâncias."""
    def conferir(request: Request) -> None:
        origem = (request.headers.get("x-forwarded-for") or (request.client.host if request.client else "?")).split(",")[0].strip()
        fila = _chamadas[f"{request.url.path}|{origem}"]
        agora = time.monotonic()
        while fila and agora - fila[0] > janela_s:
            fila.popleft()
        if len(fila) >= maximo:
            raise HTTPException(429, "Muitas consultas seguidas. Espere alguns minutos e tente de novo.")
        fila.append(agora)
        if len(_chamadas) > 5000:
            _chamadas.clear()
    return conferir


def revisor(authorization: str = Header(default="")) -> str:
    """Só a equipe entra no painel: token do Firebase Authentication e e-mail na lista de revisores."""
    token = authorization.removeprefix("Bearer ").strip()
    if not token:
        raise HTTPException(401, "Entre com a conta da equipe.")
    try:
        from google.auth.transport import requests as transporte
        from google.oauth2 import id_token
        dados_token = id_token.verify_firebase_token(token, transporte.Request(), audience=PROJETO)
    except Exception:  # noqa: BLE001
        raise HTTPException(401, "Sessão inválida ou expirada. Entre de novo.")
    email = (dados_token or {}).get("email", "").lower()
    if not email or email not in REVISORES:
        raise HTTPException(403, "Esta conta não está na lista de revisores.")
    return email


@app.get("/api/saude")
def saude() -> dict:
    return {"status": "ok"}


# ---------------------------------------------------------------- farol antigolpe: conferir pelo código
class Leitura(BaseModel):
    texto: str = Field(default="", max_length=6000)
    codigos: list[str] = Field(default_factory=list, max_length=4)


@app.post("/api/ler", dependencies=[Depends(limite(40))])
def ler(l: Leitura) -> dict:
    """Acha os códigos de pagamento e o que está escrito (valor e vencimento). Nada é guardado."""
    return conferencia.ler_texto(l.texto, l.codigos)


@app.post("/api/conferir", dependencies=[Depends(limite(30))])
async def conferir(pedido: conferencia.Pedido) -> dict:
    resultado = await conferencia.conferir(pedido)
    dados.contar(conferencias=1, **{"estado_" + resultado["estado"]: 1, "tipo_" + pedido.tipo_cobranca: 1},
                 **({"alertas": 1} if resultado.get("confirmado") else {}))
    return resultado


class Evento(BaseModel):
    evento: Literal["compartilhou"]


@app.post("/api/evento", dependencies=[Depends(limite(20))])
def evento(e: Evento) -> dict:
    """Contagem anônima para as métricas do painel (sem dado da pessoa)."""
    dados.contar(compartilhamentos=1)
    return {"ok": True}


# ---------------------------------------------------------------- conferir (versão anterior, Escudo)
@app.post("/api/preparar", dependencies=[Depends(limite(40))])
async def preparar(pedido: escudo.Pedido) -> dict:
    """Mostra o que será conferido, antes da análise. Nada é guardado."""
    p = escudo.preparar(pedido)
    empresa = (pedido.empresa or "").strip()
    if not empresa and p["texto"]:
        empresa = (await escudo.ler_texto(p["texto"]))["empresa"]
    return {"empresa": empresa, "pix": bool(p["pix"]), "linha": bool(p["linha"]),
            "cnpjs": p["cnpjs"], "links": p["links"]}


@app.post("/api/analisar", dependencies=[Depends(limite(30))])
async def analisar_rota(pedido: escudo.Pedido) -> dict:
    return await escudo.analisar_pedido(pedido)


def _valida(linha: str | None) -> bool:
    return bool(so_digitos(linha)) and decodificar(linha).valido


def _seguro(func, *args, padrao=None):
    try:
        return func(*args)
    except Exception:  # noqa: BLE001
        log.exception("falha em %s", getattr(func, "__name__", func))
        return padrao


def _ler_documento(conteudo: bytes, mime: str) -> tuple[dict, str | None, str | None, list[str], list[str]]:
    """Retorna (extraido pela IA, barras, linha_impressa, fontes usadas, QR Codes). Roda em thread.

    Barras, QR, texto do PDF e IA rodam em paralelo. Se a IA falhar ou demorar, segue com o que
    foi lido de forma determinística; só falha se nada puder ser lido.
    """
    fontes: list[str] = []
    inicio = time.monotonic()
    with ThreadPoolExecutor(max_workers=4) as pool:
        f_ia = pool.submit(_seguro, ia.extrair, conteudo, mime)
        f_barras = pool.submit(_seguro, leitura.ler_codigos_barras, conteudo, mime, padrao=[])
        f_qr = pool.submit(_seguro, leitura.ler_qr, conteudo, mime, padrao=[])
        f_texto = pool.submit(_seguro, leitura.ler_linhas_texto_pdf, conteudo, padrao=[]) \
            if mime == "application/pdf" else None
        codigos = f_barras.result()
        qrs = f_qr.result()
        linhas_texto = f_texto.result() if f_texto else []
        extraido = f_ia.result()

    barras = next((c for c in codigos if _valida(c)), None)
    if barras:
        fontes.append("código de barras")
    linha_texto = next((l for l in linhas_texto if _valida(l)), None)
    if linha_texto:
        fontes.append("texto do PDF")

    if extraido is None:
        if not barras and not linha_texto and not qrs:
            raise RuntimeError("nenhuma fonte de leitura disponível")
        extraido = {"falha_leitura": True, "e_boleto": bool(barras or linha_texto)}
    else:
        fontes.append("leitura por IA")
    linha_ia = so_digitos(extraido.get("linha_digitavel"))

    # Sem fonte determinística e a leitura da IA não fecha os dígitos: tenta reler (até 2x),
    # respeitando o orçamento de tempo (o Firebase Hosting corta a requisição em 60 s)
    if extraido.get("e_boleto") and not barras and not linha_texto and linha_ia and not _valida(linha_ia):
        for _ in range(2):
            if time.monotonic() - inicio > ORCAMENTO_RELEITURA_S:
                break
            nova = so_digitos(_seguro(ia.reler_linha, conteudo, mime, padrao=""))
            if _valida(nova):
                linha_ia = nova
                extraido["linha_digitavel"] = nova
                fontes.append("releitura por IA")
                break

    return extraido, barras, (linha_texto or linha_ia or None), fontes, qrs


async def _ler_envio(arquivo: UploadFile) -> tuple[bytes, str]:
    mime = (arquivo.content_type or "").lower()
    if mime == "image/jpg":
        mime = "image/jpeg"
    if mime not in TIPOS:
        raise HTTPException(415, "Formato não suportado. Envie JPG, PNG, WEBP, HEIC ou PDF.")
    conteudo = await arquivo.read(TAMANHO_MAX + 1)  # processado só em memória; nada é gravado
    if len(conteudo) > TAMANHO_MAX:
        raise HTTPException(413, "Arquivo maior que 8 MB.")
    return conteudo, mime


@app.post("/api/analisar-arquivo", dependencies=[Depends(limite(15))])
async def analisar_arquivo(
    arquivo: UploadFile = File(...),
    pedido: str = Form(default="pagar"),
    consentimento: str = Form(default=""),
) -> dict:
    """Plano B da leitura no celular: a pessoa autoriza o envio do arquivo, que é lido em memória e descartado."""
    if consentimento != "sim":
        raise HTTPException(400, "É preciso autorizar o envio do arquivo para a leitura.")
    if pedido not in ("pagar", "link", "dados"):
        pedido = "pagar"
    conteudo, mime = await _ler_envio(arquivo)
    try:
        extraido, barras, linha_impressa, _fontes, qrs = await asyncio.to_thread(_ler_documento, conteudo, mime)
        codigo_pix = next((q for q in map(pixlib.achar_no_texto, qrs) if q), None)
        e_boleto = bool(barras) or (bool(extraido.get("e_boleto")) and not codigo_pix)
        if e_boleto:
            antigo = await analisar(extraido, None, None, barras=barras, linha_impressa=linha_impressa)
            resultado = escudo.resultado_de_boleto(antigo, pedido)
        else:
            texto = await asyncio.to_thread(_seguro, ia.transcrever, conteudo, mime, padrao="")
            if not texto and not codigo_pix:
                raise RuntimeError("nada lido")
            resultado = await escudo.analisar_pedido(escudo.Pedido(pedido=pedido, pix=codigo_pix, texto=mascarar(texto)))
    except HTTPException:
        raise
    except Exception:  # noqa: BLE001
        log.exception("falha na leitura do arquivo")
        raise HTTPException(502, "Não consegui ler o arquivo agora. Tente de novo ou cole o código.")
    finally:
        del conteudo
    resultado["lido"] = "servidor"
    return resultado


@app.post("/api/boleto/analisar", dependencies=[Depends(limite(15))])
async def analisar_boleto(
    arquivo: UploadFile | None = File(default=None),
    linha_digitavel: str | None = Form(default=None),
    recebedor_app: str | None = Form(default=None),
) -> dict:
    """Rota da primeira versão (analisador de boleto), mantida por compatibilidade."""
    if arquivo is None and not (linha_digitavel or "").strip():
        raise HTTPException(400, "Envie a foto/PDF do boleto ou digite a linha digitável.")
    extraido: dict = {}
    barras = linha_impressa = None
    fontes: list[str] = []
    if arquivo is not None:
        conteudo, mime = await _ler_envio(arquivo)
        try:
            extraido, barras, linha_impressa, fontes, _ = await asyncio.to_thread(_ler_documento, conteudo, mime)
        except Exception:  # noqa: BLE001
            log.exception("falha na leitura do documento")
            raise HTTPException(502, "Não consegui ler o documento agora. Tente de novo ou digite a linha digitável.")
        finally:
            del conteudo
    resultado = await analisar(extraido, linha_digitavel, recebedor_app, barras=barras, linha_impressa=linha_impressa)
    resultado["explicacao"] = ia.explicacao_padrao(resultado)
    resultado["fontes"] = fontes
    return resultado


# ---------------------------------------------------------------- o que fazer agora
class Pergunta(BaseModel):
    pergunta: str = Field(min_length=2, max_length=500)
    historico: list[dict] = Field(default_factory=list, max_length=12)


@app.get("/api/ajuda")
def ajuda() -> dict:
    campos = ("id", "pergunta", "resposta", "fonte")
    frequentes = sorted((i for i in BASE["itens"] if i.get("faq")), key=lambda i: i["faq"])
    return {"perguntas": [{k: i[k] for k in campos} for i in frequentes],
            "destaques": [{k: i[k] for k in campos} for i in BASE["itens"] if i.get("destaque")]}


SUGESTOES_PADRAO = ["Como pedir a devolução de um Pix?", "Paguei um boleto falso. E agora?"]
AUDIOS = {"audio/webm", "audio/mp4", "audio/ogg", "audio/mpeg", "audio/wav", "audio/x-m4a", "audio/aac"}


@app.post("/api/assistente", dependencies=[Depends(limite(25))])
async def assistente(p: Pergunta) -> dict:
    return await _responder(p.pergunta, p.historico)


@app.post("/api/assistente-voz", dependencies=[Depends(limite(12))])
async def assistente_voz(audio: UploadFile = File(...), historico: str = Form(default="[]")) -> dict:
    """Pergunta falada, de até 30 segundos. O áudio é transcrito em memória e descartado; nada é guardado."""
    mime = (audio.content_type or "").split(";")[0].lower()
    if mime not in AUDIOS:
        raise HTTPException(415, "Formato de áudio não suportado.")
    conteudo = await audio.read(2 * 1024 * 1024 + 1)
    if len(conteudo) > 2 * 1024 * 1024:
        raise HTTPException(413, "Áudio maior que o permitido.")
    try:
        falado = await asyncio.to_thread(ia.transcrever_audio, conteudo, mime)
    except Exception:  # noqa: BLE001
        log.exception("falha ao transcrever áudio")
        raise HTTPException(502, "Não entendi o áudio.")
    finally:
        del conteudo
    pergunta = mascarar(falado)[:500].strip()
    if len(pergunta) < 3:
        return {"pergunta": "", "resposta": "", "fonte": "", "sugestoes": []}
    try:
        anteriores = json.loads(historico)[:12] if historico else []
    except ValueError:
        anteriores = []
    return {"pergunta": pergunta, **await _responder(pergunta, [h for h in anteriores if isinstance(h, dict)])}


class Fala(BaseModel):
    texto: str = Field(min_length=2, max_length=900)


@app.post("/api/falar", dependencies=[Depends(limite(30))])
async def falar(f: Fala) -> Response:
    """'Ouvir resposta': devolve o áudio (MP3) do texto, com a voz do Google Cloud Text-to-Speech."""
    try:
        return Response(await voz.sintetizar(f.texto), media_type="audio/mpeg", headers={"Cache-Control": "private, max-age=3600"})
    except Exception:  # noqa: BLE001 - o site usa a voz do próprio aparelho quando isto falha
        log.exception("falha ao gerar a fala")
        raise HTTPException(503, "Voz indisponível agora.")


async def _responder(texto: str, anteriores: list[dict]) -> dict:
    fora = {"resposta": BASE["fora_do_escopo"], "fonte": "", "sugestoes": SUGESTOES_PADRAO}
    pergunta = mascarar(texto)
    historico = [{"de": h.get("de"), "texto": mascarar(str(h.get("texto", "")))} for h in anteriores]
    try:
        r = await asyncio.to_thread(ia.responder_assistente, pergunta, historico, BASE["itens"])
    except Exception:  # noqa: BLE001
        log.exception("assistente indisponível")
        return {"resposta": "Não consegui responder agora. Veja as dúvidas frequentes ou tente de novo em instantes.",
                "fonte": "", "sugestoes": fora["sugestoes"]}
    texto_resposta = (r.get("resposta") or "").strip()
    if r.get("tipo") == "conversa" and texto_resposta:
        # Cumprimento ou pedido de ajuda genérico: acolhe e direciona, sem orientação de procedimento
        return {"resposta": texto_resposta[:500], "fonte": "", "conversa": True, "sugestoes": SUGESTOES_PADRAO}
    item = ITENS.get(r.get("id_fonte", ""))
    if r.get("tipo") != "resposta" or not item or not texto_resposta:
        return fora
    perguntas = {i["pergunta"] for i in BASE["itens"]}
    sugestoes = [s for s in r.get("sugestoes", []) if isinstance(s, str) and 3 < len(s) <= 60][:2]
    return {"resposta": r["resposta"].strip()[:900], "fonte": item["fonte"],
            "sugestoes": sugestoes or [q for q in perguntas if q != item["pergunta"]][:2]}


# ---------------------------------------------------------------- relatos e painel da equipe
class Relato(BaseModel):
    pedido: str = Field(default="pagar", max_length=10)
    empresa: str = Field(default="", max_length=80)
    indicadores: list[str] = Field(default_factory=list, max_length=10)
    sinais: list[str] = Field(default_factory=list, max_length=8)
    relato: str = Field(default="", max_length=1500)
    destino: str = Field(default="", max_length=80)       # ex.: "CNPJ 12.345.678/0001-90" ou "Chave CPF ***.111.222-**"
    tipo: str = Field(default="", max_length=40)          # ex.: "Boleto de arrecadação", "Pix"
    tipo_cobranca: str = Field(default="", max_length=20)
    canal: str = Field(default="", max_length=20)


@app.post("/api/relatos", dependencies=[Depends(limite(8))])
def relatar(r: Relato) -> dict:
    """Guarda o relato para revisão humana. Sem imagem, CPF, telefone ou nome; a chave Pix vai só como hash."""
    doc = {
        "pedido": r.pedido if r.pedido in ("pagar", "link", "dados") else "pagar",
        "empresa": mascarar(r.empresa)[:80],
        "indicadores": [i for i in r.indicadores if RE_INDICADOR.match(i)],
        "sinais": [mascarar(s)[:200] for s in r.sinais],
        "relato": mascarar(r.relato)[:1000],
        "destino": mascarar(r.destino)[:80], "tipo": mascarar(r.tipo)[:40],
        "tipo_cobranca": r.tipo_cobranca[:20], "canal": r.canal[:20],
    }
    if not doc["indicadores"] and not doc["relato"]:
        raise HTTPException(400, "Não há o que relatar.")
    try:
        ident = dados.criar_relato(doc)
        dados.contar(relatos=1)
    except Exception:  # noqa: BLE001
        log.exception("falha ao gravar relato")
        raise HTTPException(503, "Não consegui registrar o relato agora. Tente de novo em instantes.")
    return {"id": ident, "status": "em_analise"}


class Decisao(BaseModel):
    acao: Literal["confirmar", "descartar", "analisar"]
    evidencia: str = Field(default="", max_length=600)


@app.get("/api/painel/relatos")
def painel_relatos(email: str = Depends(revisor)) -> dict:
    return {"revisor": email, "relatos": dados.listar_relatos(), "confirmados": dados.listar_confirmados()}


@app.post("/api/painel/relatos/{ident}")
def painel_decidir(ident: str, d: Decisao, email: str = Depends(revisor)) -> dict:
    """Toda decisão é de uma pessoa da equipe e fica registrada com o e-mail de quem decidiu."""
    try:
        return dados.decidir_relato(ident, d.acao, email, d.evidencia.strip() or "Decisão da equipe no painel")
    except KeyError:
        raise HTTPException(404, "Relato não encontrado.")


@app.get("/api/painel/cnpj/{cnpj}")
async def painel_cnpj(cnpj: str, email: str = Depends(revisor)) -> dict:
    """Dados públicos do CNPJ (Receita Federal, via BrasilAPI) para a análise do relato."""
    import httpx
    from analise import consultar_cnpj
    async with httpx.AsyncClient(timeout=8, headers={"User-Agent": "farol-antigolpe/1.0"}) as client:
        estado, emp = await consultar_cnpj(client, so_digitos(cnpj))
    if estado != "ok":
        return {"estado": estado}
    return {"estado": "ok", "razao_social": emp.get("razao_social"), "abertura": emp.get("data_inicio_atividade"),
            "atividade": emp.get("cnae_fiscal_descricao"), "situacao": emp.get("descricao_situacao_cadastral")}


class NovoCaso(BaseModel):
    destino: str = Field(min_length=4, max_length=80)
    tipo: str = Field(default="", max_length=40)
    evidencia: str = Field(min_length=10, max_length=600)


@app.post("/api/painel/casos")
def painel_novo_caso(c: NovoCaso, email: str = Depends(revisor)) -> dict:
    """Inclui um caso confirmado direto pela equipe. O destino pode ser um CNPJ ou uma chave Pix."""
    digitos = so_digitos(c.destino)
    if len(digitos) == 14:
        indicadores, destino = ["cnpj:" + digitos], "CNPJ " + conferencia.formatar_cnpj(digitos)
    else:
        tipo_chave = pixlib.tipo_da_chave(c.destino.strip())
        if tipo_chave in ("", "desconhecida"):
            raise HTTPException(400, "Informe um CNPJ ou uma chave Pix (CPF, telefone, e-mail ou aleatória).")
        indicadores = [dados.hash_chave(c.destino.strip())]
        destino = "Chave " + {"cpf": "CPF", "telefone": "Telefone", "email": "E-mail", "aleatoria": "aleatória", "cnpj": "CNPJ"}[tipo_chave] \
            + " " + conferencia.mascarar_chave(c.destino.strip(), tipo_chave)
    return {"id": dados.adicionar_caso(indicadores, destino, c.tipo, email, c.evidencia.strip()), "destino": destino}


_varredura: tuple[float, list[dict]] | None = None
RE_TEMA = re.compile(r"boleto|pix|c[óo]digo|sms|cobran[çc]a|falsa central|whatsapp", re.I)


@app.get("/api/painel/varredura")
async def painel_varredura(email: str = Depends(revisor)) -> dict:
    """Notícias recentes sobre golpes (GDELT, fonte pública). Só sugere temas: nada entra na base sem decisão de uma pessoa."""
    global _varredura
    if _varredura and time.monotonic() - _varredura[0] < 3600:
        return {"materias": _varredura[1], "em_cache": True}
    import httpx
    consulta = "golpe (boleto OR pix) sourcelang:portuguese"
    materias: list[dict] = []
    try:
        async with httpx.AsyncClient(timeout=12, headers={"User-Agent": "farol-antigolpe/1.0"}) as client:
            r = await client.get("https://api.gdeltproject.org/api/v2/doc/doc",
                                 params={"query": consulta, "mode": "artlist", "format": "json", "maxrecords": 15, "sort": "datedesc", "timespan": "3d"})
            if r.status_code != 200:  # a fonte limita a uma consulta a cada 5 segundos
                return {"materias": [], "erro": "A fonte pública limitou as consultas. Tente de novo em alguns minutos."}
            for a in (r.json().get("articles") or [])[:15]:
                titulo = (a.get("title") or "").strip()
                if not titulo or not a.get("url", "").startswith("http"):
                    continue
                materias.append({"titulo": titulo[:140], "url": a["url"], "dominio": a.get("domain", ""), "visto_em": a.get("seendate", ""),
                                 "fonte": "GDELT", "relevancia": "Alta" if len(RE_TEMA.findall(titulo)) >= 2 or re.search(r"golpe", titulo, re.I) and RE_TEMA.search(titulo) else "Média"})
    except Exception:  # noqa: BLE001
        log.exception("varredura indisponível")
        return {"materias": [], "erro": "A fonte pública não respondeu agora."}
    if materias:  # resultado vazio não fica guardado
        _varredura = (time.monotonic(), materias)
    return {"materias": materias, "em_cache": False}


@app.get("/api/painel/metricas")
def painel_metricas(email: str = Depends(revisor)) -> dict:
    """Contadores anônimos dos últimos 30 dias. Nenhum dado de quem usou o site."""
    relatos = dados.listar_relatos()
    return {"contadores": dados.metricas(30), "relatos": len(relatos),
            "viraram_casos": sum(1 for r in relatos if r.get("status") == "confirmado")}


class RespostaRevisao(BaseModel):
    acao: Literal["remover", "manter", "aguardar"]


@app.get("/api/painel/revisoes")
def painel_revisoes(email: str = Depends(revisor)) -> dict:
    return {"pedidos": dados.listar_revisoes(), "confirmados": dados.listar_confirmados()}


@app.post("/api/painel/revisoes/{ident}")
def painel_responder_revisao(ident: str, r: RespostaRevisao, email: str = Depends(revisor)) -> dict:
    try:
        return dados.decidir_revisao(ident, r.acao, email)
    except KeyError:
        raise HTTPException(404, "Pedido não encontrado.")
