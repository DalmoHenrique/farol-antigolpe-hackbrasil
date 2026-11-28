"""Checagens do boleto e veredito. A IA só lê o documento; o risco é decidido aqui, por regras."""
from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import date

import httpx

from boleto import (
    codigo_banco_impresso,
    cnpj_valido,
    decodificar,
    formatar_cnpj,
    nomes_parecidos,
    normalizar_cnpj,
    parse_data,
    parse_valor,
    so_digitos,
)

BRASILAPI = "https://brasilapi.com.br/api"
IDADE_MINIMA_DIAS = 90

OK, ALERTA, CRITICO, INFO = "ok", "alerta", "critico", "info"


@dataclass
class Checagem:
    id: str
    titulo: str
    status: str
    detalhe: str


def _brl(v: float | None) -> str:
    if v is None:
        return "-"
    return "R$ " + f"{v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


async def consultar_cnpj(client: httpx.AsyncClient, cnpj: str) -> tuple[str, dict | None]:
    """Retorna ("ok", dados) | ("nao_encontrado", None) | ("erro", None)."""
    try:
        r = await client.get(f"{BRASILAPI}/cnpj/v1/{normalizar_cnpj(cnpj)}")
        if r.status_code == 200:
            return "ok", r.json()
        if r.status_code == 404:
            return "nao_encontrado", None
    except httpx.HTTPError:
        pass
    return "erro", None


async def consultar_banco(client: httpx.AsyncClient, codigo: str) -> dict | None:
    try:
        r = await client.get(f"{BRASILAPI}/banks/v1/{int(codigo)}")
        return r.json() if r.status_code == 200 else None
    except (httpx.HTTPError, ValueError):
        return None


async def analisar(extraido: dict, linha_manual: str | None, recebedor_app: str | None, *,
                   barras: str | None = None, linha_impressa: str | None = None,
                   hoje: date | None = None) -> dict:
    """barras: código de barras lido das barras (zxing). linha_impressa: linha lida do texto/IA."""
    hoje = hoje or date.today()
    checks: list[Checagem] = []
    add = lambda *a: checks.append(Checagem(*a))  # noqa: E731

    linha_impressa = so_digitos(linha_impressa) or so_digitos(extraido.get("linha_digitavel")) \
        or so_digitos(extraido.get("codigo_barras_numerico"))
    if so_digitos(linha_manual):
        linha, origem_linha = so_digitos(linha_manual), "digitada por você"
    elif barras:
        linha, origem_linha = barras, "lida das barras do código"
    else:
        linha, origem_linha = linha_impressa, "lida do documento"

    # Linha impressa x código de barras: adulteração clássica troca só um dos dois
    if barras and linha_impressa:
        dec_impressa = decodificar(linha_impressa)
        if dec_impressa.valido and dec_impressa.codigo_barras != barras:
            checks.append(Checagem(
                "consistencia", "Linha digitável x código de barras", CRITICO,
                "A linha digitável impressa e o código de barras levam a pagamentos diferentes. "
                "Um dos dois foi alterado: não pague."))
        elif dec_impressa.valido:
            checks.append(Checagem("consistencia", "Linha digitável x código de barras", OK,
                                   "A linha digitável impressa é a mesma do código de barras."))

    venc_impresso = parse_data(extraido.get("vencimento"))
    valor_impresso = parse_valor(extraido.get("valor_documento"))
    banco_impresso = codigo_banco_impresso(extraido.get("banco_codigo_impresso"))
    benef_nome = (extraido.get("beneficiario_nome") or "").strip()
    benef_doc = extraido.get("beneficiario_documento") or ""

    dados: dict = {"extraido": extraido, "decodificado": None, "empresa": None, "banco_barras": None}

    async with httpx.AsyncClient(timeout=6, headers={"User-Agent": "copiloto-antigolpe/1.0"}) as client:
        # 1-2. Linha digitável
        dec = None
        if not linha:
            add("linha", "Linha digitável", ALERTA,
                "Não consegui ler a linha digitável. Digite-a no campo opcional para uma análise completa.")
        else:
            dec = decodificar(linha)
            dados["decodificado"] = {
                "tipo": dec.tipo, "valido": dec.valido, "erros": dec.erros, "banco_codigo": dec.banco_codigo,
                "valor": dec.valor, "vencimento": (v.isoformat() if (v := dec.vencimento(venc_impresso, hoje)) else None),
            }
            if dec.tipo == "invalido":
                add("linha", "Linha digitável", ALERTA, f"A linha {origem_linha} não tem formato de boleto. {dec.erros[0]}")
            elif dec.valido:
                add("linha", "Linha digitável", OK, f"Dígitos verificadores corretos (linha {origem_linha}).")
            else:
                status = CRITICO if origem_linha.startswith("digitada") else ALERTA
                add("linha", "Linha digitável", status,
                    "Dígitos verificadores não conferem: a linha pode ter sido adulterada"
                    + ("." if status == CRITICO else " ou lida com erro. Confira digitando-a no campo opcional."))

        # 3. Banco do código de barras x banco impresso
        if dec and dec.tipo == "bancario" and dec.banco_codigo:
            banco = await consultar_banco(client, dec.banco_codigo)
            nome_banco = (banco or {}).get("fullName") or (banco or {}).get("name") or f"banco {dec.banco_codigo}"
            dados["banco_barras"] = {"codigo": dec.banco_codigo, "nome": nome_banco}
            if banco_impresso and banco_impresso != dec.banco_codigo:
                add("banco", "Banco", CRITICO,
                    f"O boleto mostra o banco {banco_impresso} ({extraido.get('banco_nome_impresso') or '?'}), "
                    f"mas o código de barras manda o dinheiro para {nome_banco} ({dec.banco_codigo}).")
            elif banco_impresso:
                add("banco", "Banco", OK, f"Banco impresso e código de barras batem: {nome_banco} ({dec.banco_codigo}).")
            else:
                add("banco", "Banco", INFO, f"O código de barras é do {nome_banco} ({dec.banco_codigo}).")
        elif dec and dec.tipo == "arrecadacao":
            add("banco", "Tipo de boleto", INFO, "Boleto de arrecadação (conta de consumo ou tributo): não tem banco no código.")

        # 4. Valor
        if dec and dec.valor is not None:
            if dec.valor == 0:
                add("valor", "Valor", INFO, "O código de barras não tem valor fixo (valor em aberto).")
            elif valor_impresso is not None and abs(valor_impresso - dec.valor) > 0.009:
                add("valor", "Valor", CRITICO,
                    f"O valor impresso é {_brl(valor_impresso)}, mas o código de barras cobra {_brl(dec.valor)}.")
            elif valor_impresso is not None:
                add("valor", "Valor", OK, f"Valor impresso e código de barras batem: {_brl(dec.valor)}.")
            else:
                add("valor", "Valor", INFO, f"O código de barras cobra {_brl(dec.valor)}.")

        # 5. Vencimento
        if dec and dec.tipo == "bancario":
            venc_cod = dec.vencimento(venc_impresso, hoje)
            if venc_cod and venc_impresso and venc_cod != venc_impresso:
                add("vencimento", "Vencimento", ALERTA,
                    f"Vencimento impresso {venc_impresso:%d/%m/%Y} diferente do código de barras {venc_cod:%d/%m/%Y}.")
            elif venc_cod and venc_impresso:
                add("vencimento", "Vencimento", OK, f"Vencimento confere: {venc_cod:%d/%m/%Y}.")

        # 6-7. CNPJ do beneficiário
        empresa = None
        doc = normalizar_cnpj(benef_doc)
        if not doc and extraido.get("falha_leitura"):
            add("cnpj", "Empresa que vai receber", ALERTA,
                "Não consegui ler os dados impressos agora; conferi só o código de barras. "
                "Tente de novo em instantes ou informe o recebedor que o app do banco mostrou.")
        elif not doc and not extraido:
            add("cnpj", "Empresa que vai receber", ALERTA,
                "Só com a linha digitável não dá para conferir a empresa. Envie a foto ou o PDF, "
                "ou informe o recebedor que o app do banco mostrou.")
        elif not doc:
            add("cnpj", "CNPJ do beneficiário", ALERTA, "Não encontrei o CNPJ do beneficiário no boleto.")
        elif len(doc) == 11:
            add("cnpj", "Documento do beneficiário", ALERTA,
                "O beneficiário é uma pessoa física (CPF). Empresas costumam cobrar com CNPJ: confirme com quem cobrou.")
        elif not cnpj_valido(doc):
            add("cnpj", "CNPJ do beneficiário", CRITICO, f"O CNPJ impresso ({benef_doc}) é inválido: ele não existe.")
        else:
            st, empresa = await consultar_cnpj(client, doc)
            if st == "nao_encontrado":
                add("cnpj", "CNPJ do beneficiário", CRITICO, f"O CNPJ {formatar_cnpj(doc)} não foi encontrado na Receita Federal.")
            elif st == "erro":
                add("cnpj", "CNPJ do beneficiário", INFO, "Não consegui consultar a Receita agora. Tente de novo em instantes.")
            else:
                razao = empresa.get("razao_social") or ""
                fantasia = empresa.get("nome_fantasia") or ""
                situacao = (empresa.get("descricao_situacao_cadastral") or "").upper()
                inicio = parse_data_iso(empresa.get("data_inicio_atividade"))
                dados["empresa"] = {"cnpj": formatar_cnpj(doc), "razao_social": razao, "nome_fantasia": fantasia,
                                    "situacao": situacao, "inicio_atividade": inicio.isoformat() if inicio else None,
                                    "atividade": empresa.get("cnae_fiscal_descricao")}
                if situacao and situacao != "ATIVA":
                    add("cnpj", "Situação da empresa", CRITICO, f"A empresa {razao} está com situação {situacao} na Receita.")
                else:
                    add("cnpj", "Situação da empresa", OK, f"{razao} está ATIVA na Receita.")
                if inicio:
                    idade = (hoje - inicio).days
                    if idade < IDADE_MINIMA_DIAS:
                        add("idade", "Idade da empresa", ALERTA,
                            f"A empresa foi aberta há apenas {idade} dias ({inicio:%d/%m/%Y}). Golpes costumam usar empresas novas.")
                    else:
                        anos = idade // 365
                        add("idade", "Idade da empresa", OK,
                            f"Empresa aberta em {inicio:%d/%m/%Y}" + (f" ({anos} anos)." if anos else "."))
                if benef_nome:
                    if nomes_parecidos(benef_nome, razao) or nomes_parecidos(benef_nome, fantasia):
                        add("nome", "Nome do beneficiário", OK, "O nome impresso bate com o dono do CNPJ.")
                    else:
                        add("nome", "Nome do beneficiário", ALERTA,
                            f"O boleto diz '{benef_nome}', mas o CNPJ pertence a '{razao}'.")

        # 8. Recebedor mostrado no app do banco (opcional)
        if recebedor_app and recebedor_app.strip():
            r = recebedor_app.strip()
            r_doc = normalizar_cnpj(r)
            referencia = [benef_nome, (dados["empresa"] or {}).get("razao_social"), (dados["empresa"] or {}).get("nome_fantasia")]
            if len(r_doc) in (11, 14) and r_doc.isalnum() and any(ch.isdigit() for ch in r_doc):
                bate = bool(doc) and r_doc == doc
                quem = formatar_cnpj(r_doc)
            else:
                bate = any(nomes_parecidos(r, ref) for ref in referencia if ref)
                quem = r
            if bate:
                add("app", "Recebedor no app do banco", OK, "O recebedor que o app do banco mostrou é o mesmo do boleto.")
            else:
                add("app", "Recebedor no app do banco", CRITICO,
                    f"O app do banco mostrou '{quem}' como recebedor, diferente do beneficiário do boleto. "
                    "Não pague: é o sinal mais forte de boleto adulterado.")

    if extraido.get("observacoes_suspeitas"):
        add("visual", "Aparência do documento", INFO, extraido["observacoes_suspeitas"])

    status = [c.status for c in checks]
    if CRITICO in status:
        veredito, titulo = "vermelho", "Provável golpe"
    elif ALERTA in status:
        veredito, titulo = "amarelo", "Atenção antes de pagar"
    else:
        veredito, titulo = "verde", "Nenhum sinal de golpe encontrado"

    return {"veredito": veredito, "titulo": titulo, "checagens": [asdict(c) for c in checks], "dados": dados}


def parse_data_iso(texto: str | None) -> date | None:
    try:
        return date.fromisoformat((texto or "")[:10])
    except ValueError:
        return None
