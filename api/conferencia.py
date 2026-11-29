"""Motor do farol antigolpe: confere uma cobrança pelo PRÓPRIO CÓDIGO (Pix ou boleto).

A regra central: comparar o que a pessoa informou (tipo de cobrança, valor e vencimento escritos)
com o que está gravado no código. O nome de quem recebe nunca é critério, porque não está no código
de barras e, no Pix, é texto livre de quem monta a cobrança.

Três resultados possíveis: "sinais" (sinais de golpe), "sem_sinais" e "nao_verificado".
Nunca dizemos que é seguro nem afirmamos que é golpe. Fonte externa fora do ar vira
"não verificável", nunca "não confere".
"""
from __future__ import annotations

import asyncio
import re
from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Literal

import httpx
from pydantic import BaseModel, Field

import dados
import pix as pixlib
from config import USER_AGENT, agora_brasilia
from consultas import consultar_banco, consultar_cnpj, parse_data_iso
from boleto import decodificar, formatar_cnpj, so_digitos
from privacidade import RE_LINHA, RE_NUMERAO, mascarar

NAO_CONFERE, ATENCAO, CONFERE, NAO_VERIFICAVEL = "nao_confere", "atencao", "confere", "nao_verificavel"
EMPRESA_NOVA_DIAS = 180
VENCIDO_HA_MUITO_DIAS = 365

TIPOS = {
    "luz": "conta de luz", "agua": "conta de água", "telefone": "conta de telefone ou internet",
    "prefeitura": "cobrança da prefeitura", "multa": "multa", "loja": "compra em loja",
    "servico": "serviço de alguém", "outra": "",
}
# 2ª posição do boleto de arrecadação (FEBRABAN): setor de quem cobra
SETORES = {"1": "prefeitura", "2": "água e saneamento", "3": "energia e gás", "4": "telefone",
           "5": "órgão público", "6": "carnê ou cobrança de empresa", "7": "multa de trânsito", "9": "uso do banco"}
SETOR_ESPERADO = {"luz": {"3"}, "agua": {"2"}, "telefone": {"4"}, "prefeitura": {"1", "5"},
                  "multa": {"7", "5", "1"}, "loja": {"6"}, "servico": {"6"}}
TIPOS_DE_EMPRESA = {"luz", "agua", "telefone", "prefeitura", "multa"}  # quem cobra é sempre empresa ou órgão
MESES = ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto", "setembro",
         "outubro", "novembro", "dezembro"]
RE_VALOR = re.compile(r"R\$\s*(\d{1,3}(?:\.\d{3})*,\d{2}|\d+,\d{2})")
RE_DATA = re.compile(r"\b(\d{2})/(\d{2})/(\d{4})\b")


class Escrito(BaseModel):
    valor: float | None = None
    vencimento: date | None = None


class Pedido(BaseModel):
    codigo: str = Field(min_length=8, max_length=1200)
    tipo_cobranca: Literal["luz", "agua", "telefone", "prefeitura", "multa", "loja", "servico", "outra"] = "outra"
    canal: Literal["sms", "whatsapp", "email", "ligacao", "outro"] = "outro"
    escrito: Escrito = Field(default_factory=Escrito)


@dataclass
class Item:
    id: str
    titulo: str
    linhas: list[str]
    estado: str
    fonte: str            # etiqueta curta (versão computador)
    detalhe: str = ""     # texto da tela "todos os detalhes"
    fonte_detalhe: str = ""
    linhas_w: list[str] = field(default_factory=list)


def brl(valor: float) -> str:
    return "R$ " + f"{valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def identificar(codigo: str) -> str:
    """'pix', 'boleto' ou '' para um texto colado."""
    c = pixlib.limpar(codigo)
    if c.startswith("000201"):
        return "pix"
    return "boleto" if len(so_digitos(c)) in (44, 47, 48) else ""


def resumo_do_codigo(codigo: str) -> dict | None:
    """O que dá para mostrar na tela 'Confira o que lemos', lido só do código."""
    tipo = identificar(codigo)
    if tipo == "pix":
        p = pixlib.decodificar(codigo)
        return {"tipo": "pix", "rotulo": "Pix", "codigo": pixlib.limpar(codigo), "valido": p.valido,
                "valor": p.valor, "banco": None, "vencimento": None, "nome_no_codigo": p.nome}
    if tipo == "boleto":
        b = decodificar(codigo)
        venc = b.vencimento() if b.tipo == "bancario" else None
        return {"tipo": "boleto", "rotulo": "Boleto", "codigo": so_digitos(codigo), "valido": b.valido,
                "valor": b.valor or None, "banco": b.banco_codigo if b.tipo == "bancario" else None,
                "vencimento": venc.isoformat() if venc else None, "nome_no_codigo": ""}
    return None


def ler_texto(texto: str, codigos_extras: list[str] | None = None) -> dict:
    """Acha os códigos de pagamento e o que está ESCRITO (valor e vencimento) num texto já sem dados pessoais."""
    texto = mascarar(texto)
    achados: list[str] = [c for c in (codigos_extras or []) if identificar(c)]
    achados += [pixlib.limpar(m.group()) for m in pixlib.RE_PIX.finditer(texto)]
    achados += [so_digitos(m.group()) for m in RE_LINHA.finditer(texto)]
    for m in RE_NUMERAO.finditer(texto):  # código copiado com espaços fora do lugar
        d = so_digitos(m.group())
        # a sequência pode vir colada a outros números: procura a janela de 48, 47 ou 44 dígitos que fecha a conferência
        achados += [d[i:i + n] for n in (48, 47, 44) for i in range(0, len(d) - n + 1) if decodificar(d[i:i + n]).valido][:1]
    if not achados and identificar(texto):
        achados.append(texto)
    vistos: dict[str, dict] = {}
    for c in achados:
        r = resumo_do_codigo(c)
        if r and r["codigo"] not in vistos:
            vistos[r["codigo"]] = r
    resto = RE_NUMERAO.sub(" ", RE_LINHA.sub(" ", pixlib.RE_PIX.sub(" ", texto)))
    m_valor = RE_VALOR.search(resto)
    valor = float(m_valor.group(1).replace(".", "").replace(",", ".")) if m_valor else None
    venc = None
    perto = re.search(r"venc\w*[^\d]{0,24}(\d{2})/(\d{2})/(\d{4})", resto, re.I) or RE_DATA.search(resto)
    if perto:
        try:
            venc = date(int(perto.group(3)), int(perto.group(2)), int(perto.group(1)))
        except ValueError:
            venc = None
    return {"codigos": list(vistos.values())[:4],
            "escrito": {"valor": valor, "vencimento": venc.isoformat() if venc else None}}


def _cnpj_matriz(raiz8: str) -> str:
    """Monta o CNPJ da matriz (0001) a partir dos 8 primeiros dígitos, calculando os verificadores."""
    base = raiz8 + "0001"

    def dv(numeros: str, pesos: list[int]) -> str:
        resto = sum(int(a) * b for a, b in zip(numeros, pesos)) % 11
        return "0" if resto < 2 else str(11 - resto)

    d1 = dv(base, [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2])
    return base + d1 + dv(base + d1, [6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2])


def mascarar_chave(chave: str, tipo: str) -> str:
    d = so_digitos(chave)
    if tipo == "cpf":
        return f"***.{d[3:6]}.{d[6:9]}-**"
    if tipo == "cnpj":
        return formatar_cnpj(d)
    if tipo == "telefone":
        return f"({d[-11:-9]}) *****-**{d[-2:]}" if len(d) >= 10 else "telefone"
    if tipo == "email":
        usuario, _, dominio = chave.partition("@")
        return f"{usuario[:1]}***@{dominio}"
    return chave[:4] + "…"


def _ha(inicio: date, hoje: date) -> str:
    dias = (hoje - inicio).days
    return f"há {dias} dias" if dias < 365 else f"há {dias // 365} anos" if dias >= 730 else "há 1 ano"


def _ha_meses(inicio: date, hoje: date) -> str:
    dias = (hoje - inicio).days
    meses = max(dias // 30, 1)
    return f"há {dias} dias" if dias < 30 else "há 1 mês" if meses == 1 else f"há {meses} meses"


async def _item_cnpj(client, cnpj: str, hoje: date, indicadores: list[str]) -> Item:
    """CNPJ de quem recebe, na Receita. A idade é o sinal; o nome nunca é comparado."""
    indicadores.append("cnpj:" + cnpj)
    estado, emp = await consultar_cnpj(client, cnpj)
    fonte = "Receita Federal"
    if estado == "erro":
        return Item("quem", "Quem recebe", ["Não conseguimos consultar o CNPJ de quem recebe agora."], NAO_VERIFICAVEL, fonte,
                    "A consulta à Receita Federal não respondeu. Sem ela, este item fica sem conferência.", fonte)
    if estado == "nao_encontrado":
        return Item("quem", "Quem recebe", ["O CNPJ de quem recebe não existe na Receita Federal."], NAO_CONFERE, fonte,
                    f"O código traz o CNPJ {formatar_cnpj(cnpj)}, que não foi encontrado na Receita Federal.", fonte)
    situacao = (emp.get("descricao_situacao_cadastral") or "").upper()
    inicio = parse_data_iso(emp.get("data_inicio_atividade"))
    aviso_nome = "O nome de quem recebe não aparece no código: só o banco mostra esse nome, na hora de confirmar."
    if situacao and situacao != "ATIVA":
        return Item("quem", "Quem recebe", [f"O CNPJ de quem recebe está com situação {situacao.lower()} na Receita Federal."],
                    NAO_CONFERE, fonte, f"CNPJ com situação {situacao.lower()}. {aviso_nome}", fonte)
    if inicio and (hoje - inicio).days < EMPRESA_NOVA_DIAS:
        dias = (hoje - inicio).days
        return Item("quem", "Quem recebe", [f"O CNPJ de quem recebe foi aberto há {dias} dias."], NAO_CONFERE, fonte,
                    f"CNPJ aberto há {dias} dias. {aviso_nome}", fonte, linhas_w=[f"Empresa aberta {_ha_meses(inicio, hoje)}."])
    return Item("quem", "Quem recebe", ["O CNPJ de quem recebe está ativo na Receita Federal."], CONFERE, fonte,
                f"CNPJ ativo na Receita Federal{', aberto ' + _ha(inicio, hoje) if inicio else ''}. {aviso_nome}", fonte)


def _item_valor(escrito: float | None, no_codigo: float | None, origem: str) -> Item | None:
    fonte, fonte_det = "Escrito e código", f"{origem} e print"
    if no_codigo is None:
        return None
    if escrito is None or abs(escrito - no_codigo) < 0.005:
        return Item("valor", "Valor", [f"Está escrito {brl(no_codigo)}.", "O código cobra o mesmo."], CONFERE, fonte,
                    f"O valor gravado no código é {brl(no_codigo)}, o mesmo da mensagem.", fonte_det)
    return Item("valor", "Valor", [f"Está escrito {brl(escrito)}.", f"O código cobra {brl(no_codigo)}."], NAO_CONFERE, fonte,
                f"A mensagem mostra {brl(escrito)}. O valor gravado no código é {brl(no_codigo)}. "
                "Quem paga paga o valor do código, não o da mensagem.", fonte_det)


def _item_vencimento(escrito: date | None, no_codigo: date | None, hoje: date, origem: str) -> Item | None:
    if no_codigo is None:
        return None
    fonte, fonte_det = "Escrito e código", f"{origem} e print"
    data = f"{no_codigo:%d/%m/%Y}"
    if escrito and escrito != no_codigo:
        return Item("vencimento", "Vencimento", [f"Está escrito {escrito:%d/%m/%Y}.", f"O código traz {data}."], NAO_CONFERE,
                    fonte, f"A mensagem mostra {escrito:%d/%m/%Y}. A data gravada no código é {data}.", fonte_det)
    if (hoje - no_codigo).days > VENCIDO_HA_MUITO_DIAS:
        return Item("vencimento", "Vencimento", [f"O código traz {data}.", "É um boleto vencido há muito tempo."], ATENCAO,
                    fonte, f"A data gravada no código é {data}. Boleto antigo reemitido é um jeito comum de golpe.", fonte_det)
    return Item("vencimento", "Vencimento", [f"Está escrito {data}.", "O código traz a mesma data."], CONFERE, fonte,
                f"A data do código e a data da mensagem são a mesma: {data}.", fonte_det)


async def conferir(pedido: Pedido, hoje: date | None = None) -> dict:
    hoje = hoje or date.today()
    tipo_codigo = identificar(pedido.codigo)
    if not tipo_codigo:
        return _invalido("Isso não parece um código Pix nem uma linha de boleto.")
    async with httpx.AsyncClient(timeout=6, headers={"User-Agent": USER_AGENT}) as client:
        if tipo_codigo == "pix":
            return await _conferir_pix(client, pedido, hoje)
        return await _conferir_boleto(client, pedido, hoje)


def _invalido(motivo: str) -> dict:
    return {"estado": "nao_verificado", "formato": "invalido", "titulo": "Na dúvida, não pague",
            "resumo": f"Este código não é válido. {motivo} Não conferimos mais nada.", "confirmado": None,
            "intro": "", "itens": [], "passos": _passos("nao_verificado", "boleto", False), "quem": None, "relato": None}


# ---------------------------------------------------------------- Pix
async def _conferir_pix(client, pedido: Pedido, hoje: date) -> dict:
    p = pixlib.decodificar(pedido.codigo)
    if not p.valido:
        return _invalido(p.erros[0] if p.erros else "")
    tipo = pedido.tipo_cobranca
    nome_tipo = TIPOS[tipo]
    informou = f"Você informou uma {nome_tipo}." if tipo in ("luz", "agua", "telefone", "prefeitura", "multa", "loja") \
        else "Você informou um serviço de alguém." if tipo == "servico" else ""
    itens: list[Item] = []
    indicadores = [dados.hash_chave(p.chave)] if p.chave else []
    fonte = "Código Pix"
    falhou_fonte = False

    # 1. Quem recebe: tipo da chave (campo 26). É estrutural, não dá para falsificar.
    chave = {"cpf": "uma chave de CPF, de pessoa", "cnpj": "uma chave de CNPJ, de empresa", "telefone": "uma chave de telefone",
             "email": "uma chave de e-mail", "aleatoria": "uma chave aleatória"}.get(p.tipo_chave, "")
    if p.dinamico and not p.chave:
        itens.append(Item("quem", "Quem recebe", ["O código não mostra a chave de quem recebe.",
                                                   "Ele aponta para uma cobrança gerada por uma instituição de pagamento."],
                          NAO_VERIFICAVEL, fonte, "Em cobrança gerada por sistema, a chave fica na instituição, não no código.", fonte))
    elif p.tipo_chave == "cpf":
        if tipo in TIPOS_DE_EMPRESA or tipo == "loja":
            estado = NAO_CONFERE if tipo in TIPOS_DE_EMPRESA else ATENCAO
            itens.append(Item("quem", "Quem recebe", [informou, f"O código manda o dinheiro para {chave}."], estado, fonte,
                              f"{informou} Esse tipo de cobrança é pago para empresas, e esta chave é de pessoa.", fonte))
        elif tipo == "servico":
            itens.append(Item("quem", "Quem recebe", ["O código manda o dinheiro para uma chave de CPF, de pessoa.",
                                                       "Isso é comum em serviço de autônomo."], CONFERE, fonte,
                              "Diarista, pintor e autônomo costumam receber em chave de CPF.", fonte))
        else:
            itens.append(Item("quem", "Quem recebe", [f"O código manda o dinheiro para {chave}."], NAO_VERIFICAVEL, fonte,
                              "Sem saber que tipo de cobrança é, não dá para dizer se esta chave combina.", fonte))
    elif p.tipo_chave == "cnpj":
        item = await _item_cnpj(client, so_digitos(p.chave), hoje, indicadores)
        if item.estado == CONFERE:
            item.linhas = ["O código manda o dinheiro para uma chave de CNPJ, de empresa.", "O CNPJ está ativo na Receita Federal."]
        falhou_fonte = item.estado == NAO_VERIFICAVEL
        itens.append(item)
    elif chave:
        itens.append(Item("quem", "Quem recebe", [f"O código manda o dinheiro para {chave}.",
                                                   "Ela não diz se é de pessoa ou de empresa."], NAO_VERIFICAVEL, fonte,
                          "Chave de telefone, e-mail ou aleatória não indica quem é o dono.", fonte))

    # 2. Como o código foi criado: campo 01 (11 = estático, 12 = dinâmico)
    if p.dinamico or p.iniciacao == "12":
        itens.append(Item("criado", "Como o código foi criado", ["O código foi gerado por um sistema de cobrança."], CONFERE, fonte,
                          "Código dinâmico só existe com conta em instituição autorizada a gerar cobranças.", fonte))
    elif tipo in TIPOS_DE_EMPRESA:
        itens.append(Item("criado", "Como o código foi criado", ["O código foi montado à mão.",
                                                                  "Cobranças de empresa costumam ser geradas pelo sistema delas."],
                          NAO_CONFERE, fonte, "Código estático pode ser montado por qualquer pessoa, em qualquer app de banco.", fonte))
    elif tipo == "loja":
        itens.append(Item("criado", "Como o código foi criado", ["O código foi montado à mão.",
                                                                  "Lojas pequenas usam isso, mas golpes também."], ATENCAO, fonte,
                          "Código estático pode ser montado por qualquer pessoa, em qualquer app de banco.", fonte))
    else:
        itens.append(Item("criado", "Como o código foi criado", ["O código foi montado à mão.",
                                                                  "É o comum em cobrança de pessoa para pessoa."],
                          CONFERE if tipo == "servico" else NAO_VERIFICAVEL, fonte,
                          "Código estático pode ser montado por qualquer pessoa, em qualquer app de banco.", fonte))

    # 3. Valor: campo 54. A ausência também é sinal.
    if p.valor is None:
        if pedido.escrito.valor is not None:
            itens.append(Item("valor", "Valor", [f"Está escrito {brl(pedido.escrito.valor)}.",
                                                  "O código não traz valor: quem paga digita o quanto quiser."], ATENCAO, fonte,
                              "Sem valor no código, o valor da mensagem não está garantido em lugar nenhum.", "Código Pix e print"))
    else:
        item = _item_valor(pedido.escrito.valor, p.valor, "Código Pix")
        if item:
            itens.append(item)

    confirmado = await asyncio.to_thread(dados.golpe_confirmado, indicadores)  # o Firestore é síncrono
    estado = _estado_geral(itens, confirmado, tipo)
    quem = {
        "tipo_chave": {"cpf": "CPF", "cnpj": "CNPJ", "telefone": "Telefone", "email": "E-mail", "aleatoria": "Aleatória"}.get(p.tipo_chave, "Não informada"),
        "chave": mascarar_chave(p.chave, p.tipo_chave) if p.chave else "não vem no código",
        "criado": "Gerado por sistema" if (p.dinamico or p.iniciacao == "12") else "Montado à mão",
        "valor": brl(p.valor) if p.valor is not None else "não vem no código",
        "estados": {i.id: i.estado for i in itens},
        "explica": (f"{informou} " if informou else "") + (
            "Esse tipo de cobrança é pago para empresas, e esta chave é de pessoa. Isso não prova que é golpe, mas é o tipo "
            "de troca que aparece em quase todo boleto e Pix adulterado." if p.tipo_chave == "cpf" and tipo in TIPOS_DE_EMPRESA
            else "O código mostra o tipo da chave, mas não o nome de quem recebe."),
    }
    destino = f"Chave {quem['tipo_chave']} {quem['chave']}" if p.chave else "Pix gerado por sistema"
    resumo = {"sinais": "O código Pix da mensagem não combina com o tipo de cobrança que você informou.",
              "sem_sinais": "Não encontramos sinais de golpe. Isso não quer dizer que a cobrança é verdadeira. "
                            "No app do banco, confira o nome de quem vai receber antes de confirmar.",
              "nao_verificado": "O código Pix não diz quem recebe o dinheiro. Fale com quem está cobrando por um canal que você já conhecia."}[estado]
    if estado == "sinais" and not any(i.estado == NAO_CONFERE for i in itens):
        resumo = "O destino deste pagamento já apareceu em um golpe confirmado pela nossa equipe."
    return _montar(estado, "pix", resumo, "Lemos o código Pix da mensagem. O nome de quem recebe não está dentro dele.",
                   itens, confirmado, hoje, falhou_fonte, quem,
                   {"destino": destino, "tipo": "Pix", "tipo_cobranca": tipo, "canal": pedido.canal, "indicadores": indicadores,
                    "achados": [f"{i.titulo}: {' '.join(i.linhas)}" for i in itens if i.estado in (NAO_CONFERE, ATENCAO)]})


# ---------------------------------------------------------------- boleto
async def _conferir_boleto(client, pedido: Pedido, hoje: date) -> dict:
    b = decodificar(pedido.codigo)
    if b.tipo == "invalido" or not b.valido:
        return _invalido("Os dígitos de conferência não batem: a linha foi alterada ou copiada com erro.")
    tipo = pedido.tipo_cobranca
    itens: list[Item] = []
    indicadores: list[str] = []
    falhou_fonte = False
    barras = b.codigo_barras or ""
    fonte = "Lido no código de barras"

    if b.tipo == "arrecadacao":
        setor = barras[1]
        nome_setor = SETORES.get(setor, "outro tipo de cobrança")
        # 1. Tipo de cobrança: o dado mais forte que temos em qualquer formato
        if tipo != "outra":
            informou = f"Você informou {TIPOS[tipo]}."
            det = ("Boletos de conta e de imposto dizem, no próprio código, de que setor são: luz, água, telefone, "
                   f"prefeitura ou multa. {informou} ")
            if setor in SETOR_ESPERADO.get(tipo, set()):
                itens.append(Item("tipo", "Tipo de cobrança", [informou, "O código confirma."], CONFERE, fonte,
                                  det + f"O código deste boleto é do setor de {nome_setor}.", "Código de barras"))
            else:
                itens.append(Item("tipo", "Tipo de cobrança", [informou, "O código de barras é de outro tipo de cobrança."],
                                  NAO_CONFERE, fonte, det + "O código deste boleto traz outro setor.", "Código de barras",
                                  linhas_w=[informou, "O código é de outro tipo de cobrança."]))
        # 2. Valor (posições 5 a 15, quando a 3ª posição indica valor em reais)
        item = _item_valor(pedido.escrito.valor, b.valor, "Código de barras")
        if item:
            itens.append(item)
        # 3. Quem recebe: o CNPJ só vem em parte dos modelos (segmento 6)
        if setor == "6":
            item = await _item_cnpj(client, _cnpj_matriz(barras[15:23]), hoje, indicadores)
            falhou_fonte = item.estado == NAO_VERIFICAVEL
            itens.append(item)
        else:
            indicadores.append(f"arrec:{setor}-{barras[15:19]}")
            itens.append(Item("quem", "Quem recebe", ["Este modelo de código não traz o CNPJ de quem recebe."], NAO_VERIFICAVEL,
                              "Receita Federal", "Neste modelo, o código identifica o órgão ou a empresa por um número de convênio, "
                              "e não pelo CNPJ. O nome de quem recebe só aparece no app do banco.", "Código de barras"))
        # 4. Vencimento: fica no campo livre, no padrão de cada órgão. Só comparamos quando a data escrita aparece nele.
        venc = pedido.escrito.vencimento
        if venc and (f"{venc:%Y%m%d}" in barras[19:] or f"{venc:%d%m%Y}" in barras[19:]):
            itens.append(_item_vencimento(venc, venc, hoje, "Código de barras"))
        intro = "Comparamos o que está escrito com o que está gravado no código de barras."
        destino = next((f"CNPJ {formatar_cnpj(i[5:])}" for i in indicadores if i.startswith("cnpj:")),
                       f"Boleto de {nome_setor}, convênio {barras[15:19]}")
        rotulo = "Boleto de arrecadação"
    else:
        # Boleto comum de banco: o formato mais pobre. Não traz setor, CNPJ nem nome.
        indicadores.append("boleto:" + dados.hash_chave(barras[19:44])[4:])
        itens.append(Item("quem", "Quem recebe", ["Este tipo de boleto não guarda quem recebe dentro do código."], NAO_VERIFICAVEL,
                          "Receita Federal", "O boleto comum de banco traz banco, valor e vencimento, e para por aí. "
                          "O nome impresso vem do mesmo papel que um golpista montaria.", "Código de barras"))
        item = _item_valor(pedido.escrito.valor, b.valor, "Código de barras")
        if item:
            itens.append(item)
        item = _item_vencimento(pedido.escrito.vencimento, b.vencimento(pedido.escrito.vencimento, hoje), hoje, "Código de barras")
        if item:
            itens.append(item)
        banco = await consultar_banco(client, b.banco_codigo) if b.banco_codigo else None
        if banco:
            itens.append(Item("banco", "Banco que emitiu", ["O código começa com um banco que existe e está em funcionamento."],
                              CONFERE, fonte, f"O código começa com {b.banco_codigo}, de {banco.get('fullName') or banco.get('name')}.",
                              "Código de barras e lista de bancos"))
        else:
            itens.append(Item("banco", "Banco que emitiu", ["Não achamos o banco deste código na lista de bancos."], NAO_VERIFICAVEL,
                              fonte, f"O código começa com {b.banco_codigo}. A lista pública de bancos não respondeu ou não tem esse número.",
                              "Código de barras e lista de bancos"))
            falhou_fonte = True
        intro = "Comparamos o que está escrito com o que está gravado no código de barras."
        destino = f"Boleto do banco {b.banco_codigo}"
        rotulo = "Boleto"

    confirmado = await asyncio.to_thread(dados.golpe_confirmado, indicadores)  # o Firestore é síncrono
    estado = _estado_geral(itens, confirmado, tipo)
    resumo = {"sinais": "O que está escrito na mensagem não bate com o que está no código de barras.",
              "sem_sinais": "Não encontramos sinais de golpe. Isso não quer dizer que a cobrança é verdadeira. "
                            "No app do banco, confira o nome de quem vai receber antes de confirmar.",
              "nao_verificado": "Este tipo de boleto não diz quem recebe o dinheiro. Fale com quem está cobrando por um canal que você já conhecia."}[estado]
    if estado == "sinais" and not any(i.estado == NAO_CONFERE for i in itens):
        resumo = "O destino deste pagamento já apareceu em um golpe confirmado pela nossa equipe."
    return _montar(estado, "boleto", resumo, intro, itens, confirmado, hoje, falhou_fonte, None,
                   {"destino": destino, "tipo": rotulo, "tipo_cobranca": tipo, "canal": pedido.canal, "indicadores": indicadores,
                    "achados": [f"{i.titulo}: {' '.join(i.linhas)}" for i in itens if i.estado in (NAO_CONFERE, ATENCAO)]})


# ---------------------------------------------------------------- montagem
def _estado_geral(itens: list[Item], confirmado: dict | None, tipo: str) -> str:
    estados = {i.id: i.estado for i in itens}
    if confirmado or NAO_CONFERE in estados.values():
        return "sinais"
    # Sem tipo declarado não há o que comparar; e sem saber quem recebe, o resultado honesto é "não verificado".
    if tipo == "outra" or estados.get("quem") == NAO_VERIFICAVEL or not itens:
        return "nao_verificado"
    return "sem_sinais"


def _passos(estado: str, formato: str, falhou_fonte: bool) -> list[dict]:
    canal = {"titulo": "Procure quem está cobrando por um canal que você já conhecia.",
             "detalhe": "Nunca use o número ou o link da mensagem."}
    if estado == "sinais" and formato == "pix":
        return [{"titulo": "Não pague e não copie o código.", "detalhe": ""}, canal,
                {"titulo": "Já pagou? Ligue para seu banco agora e peça a devolução (MED).",
                 "detalhe": "Quanto antes, maior a chance de recuperar."}]
    if estado == "sinais":
        return [{"titulo": "Não pague e não clique.", "detalhe": ""}, canal,
                {"titulo": "Já pagou? Avise seu banco agora.",
                 "detalhe": "Depois, faça um boletim de ocorrência e guarde o boleto e o comprovante."}]
    if estado == "nao_verificado":
        passos = [{"titulo": "Não pague agora.", "detalhe": ""}, canal]
        if falhou_fonte:
            passos.append({"titulo": "Tente de novo mais tarde.", "detalhe": "A fonte que faltou pode voltar em alguns minutos."})
        return passos
    return []


def _montar(estado, formato, resumo, intro, itens, confirmado, hoje, falhou_fonte, quem, relato) -> dict:
    titulo = {"sinais": "Não pague esta cobrança", "sem_sinais": "Confira no banco antes de pagar",
              "nao_verificado": "Na dúvida, não pague"}[estado]
    texto_confirmado = None
    if confirmado:
        quando = confirmado.get("confirmado_em")
        mes = "neste mês" if isinstance(quando, datetime) and (quando.year, quando.month) == (hoje.year, hoje.month) \
            else f"em {MESES[quando.month - 1]}" if isinstance(quando, datetime) else "recentemente"
        texto_confirmado = f"Já identificamos um golpe com este mesmo destino do pagamento {mes}."
    return {
        "estado": estado, "formato": formato, "titulo": titulo, "resumo": resumo, "confirmado": texto_confirmado,
        "intro": intro, "quem": quem, "relato": relato, "passos": _passos(estado, formato, falhou_fonte),
        "consultado_em": agora_brasilia().strftime("%H:%M"),
        "itens": [{"id": i.id, "titulo": i.titulo, "linhas": [l for l in i.linhas if l], "linhas_w": i.linhas_w, "estado": i.estado,
                   "fonte": i.fonte, "detalhe": i.detalhe, "fonte_detalhe": i.fonte_detalhe} for i in itens if i],
    }
