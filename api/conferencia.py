"""Motor do farol antigolpe: verifica uma cobrança pelo PRÓPRIO CÓDIGO (Pix ou boleto).

A regra central: comparar o que a pessoa informou (tipo de cobrança, valor e vencimento escritos)
com o que está gravado no código. O nome de quem recebe nunca é critério, porque não está no código
de barras e, no Pix, é texto livre de quem monta a cobrança.

Não há consulta a serviços de fora: tudo sai do código ou da base do farol.

Três resultados possíveis: "sinais" (sinais de golpe), "sem_sinais" e "nao_verificado".
O farol nunca diz que é seguro nem afirma que é golpe.
"""
from __future__ import annotations

import asyncio
import re
from dataclasses import dataclass
from datetime import date
from typing import Literal

from pydantic import BaseModel, Field

import dados
import escrito as lido
import pix as pixlib
from boleto import decodificar, formatar_cnpj, so_digitos
from config import agora_brasilia
from privacidade import RE_LINHA, RE_NUMERAO, mascarar

NAO_CONFERE, ATENCAO, CONFERE, NAO_VERIFICAVEL = "nao_confere", "atencao", "confere", "nao_verificavel"
VENCIDO_HA_MUITO_DIAS = 365

TIPOS = {
    "luz": "conta de luz", "agua": "conta de água", "telefone": "conta de telefone ou internet",
    "prefeitura": "cobrança da prefeitura", "multa": "multa de trânsito", "loja": "compra online ou em loja",
    "servico": "serviço avulso ou profissional", "outra": "",
}
# 2ª posição do boleto de arrecadação (FEBRABAN): setor de quem cobra
SETORES = {"1": "prefeitura", "2": "água e saneamento", "3": "energia elétrica", "4": "telefone",
           "5": "órgão público", "6": "carnê ou cobrança de empresa", "7": "multa de trânsito", "9": "uso do banco"}
SETOR_ESPERADO = {"luz": {"3"}, "agua": {"2"}, "telefone": {"4"}, "prefeitura": {"1", "5"},
                  "multa": {"7", "5", "1"}, "loja": {"6"}, "servico": {"6"}}
TIPOS_DE_EMPRESA = {"luz", "agua", "telefone", "prefeitura", "multa"}  # quem cobra é sempre empresa ou órgão
# Boleto comum de banco: conta de luz e de água nunca usam; prefeitura e órgão de trânsito quase nunca.
# Provedor de internet, loja e prestador cobram assim, então nesses tipos o formato não é sinal.
BANCARIO_NAO_CONFERE = {"luz", "agua"}
BANCARIO_ATENCAO = {"prefeitura", "multa"}
MESES = ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto", "setembro",
         "outubro", "novembro", "dezembro"]
# fatura paga sem código: Pix Automático ou débito automático
RE_AUTOMATICO = re.compile(r"pix\s+autom[áa]tico|d[ée]bito\s+autom[áa]tico|d[ée]bito\s+em\s+conta", re.I)
TROCA_DIGITO = {"O": "0", "o": "0", "l": "1", "I": "1", "|": "1", "S": "5", "B": "8"}
RE_LETRA_ENTRE_DIGITOS = re.compile(r"(?<=\d)[OolI|SB](?=[\d.\- ]*\d)")
CANAL = "Procure quem está cobrando por um canal que você já conhecia."
AVISO = "Nunca use o número ou o link da mensagem."


class Escrito(BaseModel):
    """O que foi lido da mensagem. "valor" e "vencimento" são os principais; as listas trazem todos os que apareceram."""
    valor: float | None = None
    vencimento: date | None = None
    valores: list[float] = Field(default_factory=list, max_length=12)
    vencimentos: list[date] = Field(default_factory=list, max_length=12)

    def valor_para(self, no_codigo: float | None) -> float | None:
        """Se o valor do código aparece em algum lugar da mensagem, é ele que conta; senão, o valor principal."""
        if no_codigo is not None and any(abs(v - no_codigo) < 0.005 for v in self.valores):
            return no_codigo
        return self.valor

    def datas(self) -> list[date]:
        return ([self.vencimento] if self.vencimento else []) + [d for d in self.vencimentos if d != self.vencimento]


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


def brl(valor: float) -> str:
    return "R$ " + f"{valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def identificar(codigo: str) -> str:
    """'pix', 'boleto' ou '' para um texto colado."""
    c = pixlib.limpar(codigo)
    if c.startswith("000201"):
        return "pix"
    return "boleto" if len(so_digitos(c)) in (44, 47, 48) else ""


def resumo_do_codigo(codigo: str) -> dict | None:
    """O que dá para mostrar na tela de escolha, lido só do código."""
    tipo = identificar(codigo)
    if tipo == "pix":
        p = pixlib.decodificar(codigo)
        return {"tipo": "pix", "rotulo": "Pix", "codigo": pixlib.limpar(codigo), "valido": p.valido,
                "valor": p.valor, "banco": None, "vencimento": None}
    if tipo == "boleto":
        b = decodificar(codigo)
        venc = b.vencimento() if b.tipo == "bancario" else None
        return {"tipo": "boleto", "rotulo": "Boleto", "codigo": so_digitos(codigo), "valido": b.valido,
                "valor": b.valor or None, "banco": b.banco_codigo if b.tipo == "bancario" else None,
                "vencimento": venc.isoformat() if venc else None}
    return None


def ler_texto(texto: str, codigos_extras: list[str] | None = None) -> dict:
    """Acha os códigos de pagamento válidos e o que está ESCRITO (valor e vencimento) num texto já sem dados pessoais."""
    texto = mascarar(texto)
    achados: list[str] = [c for c in (codigos_extras or []) if identificar(c)]
    achados += pixlib.achar_codigos(texto)  # no print, o código chega quebrado em linhas
    # Na leitura de imagem, um dígito do boleto pode sair como letra parecida (0 e O, 1 e l): corrige só entre dígitos
    numeros = RE_LETRA_ENTRE_DIGITOS.sub(lambda m: TROCA_DIGITO[m.group()], texto)
    achados += [so_digitos(m.group()) for m in RE_LINHA.finditer(numeros)]
    digitos_achados = [so_digitos(m.group()) for m in RE_LINHA.finditer(numeros)]
    for m in RE_NUMERAO.finditer(numeros):  # código copiado com espaços fora do lugar
        d = so_digitos(m.group())
        # a sequência pode vir colada a outros números: procura a janela de 48, 47 ou 44 dígitos que fecha a conferência
        janela = [d[i:i + n] for n in (48, 47, 44) for i in range(0, len(d) - n + 1) if decodificar(d[i:i + n]).valido][:1]
        achados += janela
        digitos_achados += janela
    if not achados and identificar(texto):
        achados.append(texto)
    vistos: dict[str, dict] = {}
    for c in achados:
        r = resumo_do_codigo(c)
        # código com dígito verificador ou CRC errado é erro de leitura ou de cópia: não segue para a verificação
        if r and r["valido"] and r["codigo"] not in vistos:
            vistos[r["codigo"]] = r
    # Tira do texto só os códigos achados, dígito a dígito. Tirar "qualquer sequência longa de números" levava junto
    # o ano de uma data escrita logo antes do código.
    resto = pixlib.RE_PIX.sub(" ", numeros)
    for digitos in [d for d in dict.fromkeys(digitos_achados) if d]:
        resto = re.sub(r"[\s.\-]{0,3}".join(digitos), " ", resto, count=1)
    valores, datas = lido.valores(resto), lido.datas(resto)
    return {"codigos": list(vistos.values())[:4],
            # houve texto de verdade para ler: sem código, a tela pode dizer que o documento não traz código
            "lido": len(re.sub(r"\s", "", texto)) >= 80,
            "pagamento_automatico": bool(RE_AUTOMATICO.search(texto)),
            "escrito": {"valor": valores[0] if valores else None, "vencimento": datas[0].isoformat() if datas else None,
                        "valores": valores, "vencimentos": [d.isoformat() for d in datas]}}


def mascarar_chave(chave: str, tipo: str) -> str:
    d = so_digitos(chave)
    if tipo == "cpf":
        return f"***.{d[3:6]}.{d[6:9]}-**"
    if tipo == "cnpj":
        return formatar_cnpj(d) if len(d) == 14 else chave[:2] + "…"
    if tipo == "telefone":
        return f"({d[-11:-9]}) *****-**{d[-2:]}" if len(d) >= 10 else "telefone"
    if tipo == "email":
        usuario, _, dominio = chave.partition("@")
        return f"{usuario[:1]}***@{dominio}"
    return chave[:4] + "…"


def _item_valor(escrito: float | None, no_codigo: float | None, formato: str) -> Item | None:
    if no_codigo is None:
        return None
    onde = "O código Pix" if formato == "pix" else "O código de barras"
    fonte, fonte_det = "Escrito e código", "Mensagem e código"
    if escrito is None:
        # Sem o valor escrito não há comparação: a linha só informa o valor do código
        return Item("valor", "Valor", [f"{onde} cobra {brl(no_codigo)}.", "Não foi possível ler o valor escrito na mensagem."],
                    NAO_VERIFICAVEL, "Código", f"O valor gravado no código é {brl(no_codigo)}. Sem o valor escrito na mensagem, "
                    "não há com o que comparar. Antes de pagar, verifique o valor no app do banco.", "Código")
    if abs(escrito - no_codigo) < 0.005:
        return Item("valor", "Valor", [f"O valor no código ({brl(no_codigo)}) bate com o valor escrito na mensagem."], CONFERE,
                    fonte, f"O valor gravado no código é {brl(no_codigo)}, o mesmo da mensagem.", fonte_det)
    return Item("valor", "Valor", [f"A mensagem mostra {brl(escrito)}.", f"{onde} cobra {brl(no_codigo)}."], NAO_CONFERE, fonte,
                f"O código grava o valor real ({brl(no_codigo)}), diferente do valor escrito na mensagem ({brl(escrito)}). "
                "Quem paga, paga o valor do código.", fonte_det)


def _item_vencimento(escrito: date | None, no_codigo: date | None, hoje: date) -> Item | None:
    if no_codigo is None:
        return None
    fonte, fonte_det = "Escrito e código", "Estrutura da linha digitável"
    data = f"{no_codigo:%d/%m/%Y}"
    if escrito and escrito != no_codigo:
        return Item("vencimento", "Vencimento", [f"A mensagem mostra {escrito:%d/%m/%Y}.", f"O código traz {data}."], NAO_CONFERE,
                    fonte, f"A mensagem mostra {escrito:%d/%m/%Y}. A data gravada no código é {data}.", fonte_det)
    if (hoje - no_codigo).days > VENCIDO_HA_MUITO_DIAS:
        return Item("vencimento", "Vencimento", [f"O código traz {data}.", "É um boleto vencido há muito tempo."], ATENCAO,
                    fonte, f"A data gravada no código é {data}. Boleto antigo reemitido é um jeito comum de golpe.", fonte_det)
    if escrito is None:
        return None  # sem a data escrita não há o que comparar
    return Item("vencimento", "Vencimento", [f"Data de vencimento ({data}) igual à da mensagem."], CONFERE, fonte,
                f"A data gravada no código é a mesma da mensagem: {data}.", fonte_det)


def _marcar_base(itens: list[Item], registrado: dict | None) -> None:
    """Destino já registrado na base: a linha "Quem recebe" vira Atenção. Um "Não confere" da própria verificação fica como está."""
    if not registrado:
        return
    texto = "O destino deste pagamento já apareceu em outra cobrança com sinais de golpe."
    detalhe = (texto + " O registro é automático, feito pelo próprio farol. "
               "O nome de quem recebe não está no código: só o app do banco informa.")
    quem = next((i for i in itens if i.id == "quem"), None)
    if quem is None:
        itens.insert(0, Item("quem", "Quem recebe", [texto], ATENCAO, "Base do farol", detalhe, "Base do farol antigolpe"))
    elif quem.estado != NAO_CONFERE:
        quem.linhas, quem.estado, quem.fonte, quem.detalhe, quem.fonte_detalhe = [texto], ATENCAO, "Base do farol", detalhe, "Base do farol antigolpe"


async def conferir(pedido: Pedido, hoje: date | None = None) -> dict:
    hoje = hoje or date.today()
    tipo_codigo = identificar(pedido.codigo)
    if not tipo_codigo:
        return _invalido()
    resultado, indicadores = _conferir_pix(pedido, hoje) if tipo_codigo == "pix" else _conferir_boleto(pedido, hoje)
    if resultado["formato"] == "invalido":
        return resultado
    itens: list[Item] = resultado.pop("_itens")
    registrado = await asyncio.to_thread(dados.destino_registrado, indicadores, hoje)  # o Firestore é síncrono
    _marcar_base(itens, registrado)
    final = _montar(resultado, itens, registrado, pedido.tipo_cobranca, hoje)
    # Registro automático: só quando a própria verificação encontrou algo que não confere.
    # Um destino que está só na base não gera novo registro, senão um erro se confirmaria sozinho.
    if final["estado"] == "sinais" and indicadores:
        sinais = [i.id for i in itens if i.estado == NAO_CONFERE]
        await asyncio.to_thread(dados.registrar_destino, indicadores, sinais, pedido.tipo_cobranca, final["formato"], hoje)
    return final


def _invalido() -> dict:
    return {"estado": "nao_verificado", "formato": "invalido", "titulo": "Na dúvida, não pague", "resumo": "",
            "alerta": None, "intro": "", "itens": [], "passos": [], "titulo_passos": ""}


# ---------------------------------------------------------------- Pix
def _conferir_pix(pedido: Pedido, hoje: date) -> tuple[dict, list[str]]:
    p = pixlib.decodificar(pedido.codigo)
    if not p.valido:
        return _invalido(), []
    tipo = pedido.tipo_cobranca
    itens: list[Item] = []
    indicadores = [h for h in [dados.hash_destino("pix", p.chave)] if h] if p.chave else []
    fonte = "Código Pix"
    para = f" para uma {TIPOS[tipo]}" if tipo in TIPOS_DE_EMPRESA else ""
    nome_banco = "O nome de quem recebe não está no código: verifique no app do banco."

    # 1. Quem recebe: tipo da chave (campo 26). É estrutural: quem monta o código não consegue disfarçar.
    if p.dinamico and not p.chave:
        itens.append(Item("quem", "Quem recebe", ["O código não traz a chave de quem recebe.", nome_banco], NAO_VERIFICAVEL, fonte,
                          "Em cobrança gerada por sistema, a chave fica na instituição de pagamento, e não no código.", fonte))
    elif p.tipo_chave == "cpf":
        chave = f"A chave gravada no código é um CPF ({mascarar_chave(p.chave, 'cpf')})"
        if tipo in TIPOS_DE_EMPRESA:
            itens.append(Item("quem", "Quem recebe", [f"{chave}{para}."], NAO_CONFERE, fonte,
                              f"Você informou {TIPOS[tipo]}. Esse tipo de cobrança é pago para empresas ou órgãos, e esta chave é de uma pessoa.", fonte))
        elif tipo == "loja":
            itens.append(Item("quem", "Quem recebe", [f"{chave}.", "Lojas costumam receber em chave de empresa."], ATENCAO, fonte,
                              "A chave é de uma pessoa. Loja pequena pode receber assim, e golpe também.", fonte))
        elif tipo == "servico":
            itens.append(Item("quem", "Quem recebe", [f"{chave}.", "Isso é comum em serviço de autônomo. " + nome_banco], NAO_VERIFICAVEL, fonte,
                              "Diarista, pintor e autônomo costumam receber em chave de CPF. O código não informa o nome da pessoa.", fonte))
        else:
            itens.append(Item("quem", "Quem recebe", [f"{chave}.", nome_banco], NAO_VERIFICAVEL, fonte,
                              "Sem saber que tipo de cobrança é, não há como dizer se esta chave combina.", fonte))
    elif p.tipo_chave == "cnpj":
        itens.append(Item("quem", "Quem recebe", [f"A chave gravada no código é um CNPJ ({mascarar_chave(p.chave, 'cnpj')}).", nome_banco],
                          NAO_VERIFICAVEL, fonte, "A chave é de uma empresa. O código não informa qual empresa: só o app do banco informa o nome.", fonte))
    elif p.tipo_chave:
        nome = {"telefone": "um telefone", "email": "um e-mail", "aleatoria": "uma chave aleatória"}.get(p.tipo_chave, "uma chave")
        itens.append(Item("quem", "Quem recebe", [f"A chave gravada no código é {nome}.", nome_banco], NAO_VERIFICAVEL, fonte,
                          "Chave de telefone, de e-mail ou aleatória não indica se é de pessoa ou de empresa.", fonte))

    # 2. Como o código foi criado: campo 01 (11 = estático, 12 = dinâmico)
    detalhe_estatico = "Código estático pode ser montado por qualquer pessoa, em qualquer app de banco."
    if p.dinamico or p.iniciacao == "12":
        itens.append(Item("criado", "Como o código foi criado", ["Código gerado por um sistema de cobrança (Pix dinâmico)."], CONFERE, fonte,
                          "Código dinâmico só existe com conta em instituição autorizada a gerar cobranças.", fonte))
    elif tipo in TIPOS_DE_EMPRESA:
        itens.append(Item("criado", "Como o código foi criado", ["Código feito à mão (Pix estático), fora de um sistema de cobrança de empresa."],
                          NAO_CONFERE, fonte, detalhe_estatico + " Empresas e órgãos geram a cobrança no sistema deles.", fonte))
    elif tipo == "loja":
        itens.append(Item("criado", "Como o código foi criado", ["Código feito à mão (Pix estático).", "Lojas pequenas usam, e golpes também."],
                          ATENCAO, fonte, detalhe_estatico, fonte))

    # 3. Valor: campo 54. A ausência também é sinal.
    if p.valor is None:
        itens.append(Item("valor", "Valor", ["O código Pix não traz um valor fixo.", "Quem paga define o valor."], ATENCAO, fonte,
                          "Sem valor no código, o valor da mensagem não está garantido em lugar nenhum.", fonte))
    else:
        itens.append(_item_valor(pedido.escrito.valor_para(p.valor), p.valor, "pix"))

    base = {"formato": "pix", "_itens": itens,
            "intro": "Analisamos a estrutura do código Pix e comparamos com o tipo de cobrança informado.",
            "resumo_sinais": "O código Pix da mensagem não combina com o tipo de cobrança que você informou.",
            "resumo_nv": f"O código Pix não informa quem recebe o dinheiro. {CANAL}"}
    return base, indicadores


# ---------------------------------------------------------------- boleto
def _conferir_boleto(pedido: Pedido, hoje: date) -> tuple[dict, list[str]]:
    b = decodificar(pedido.codigo)
    if b.tipo == "invalido" or not b.valido:
        return _invalido(), []
    tipo = pedido.tipo_cobranca
    itens: list[Item] = []
    indicadores: list[str] = []
    barras = b.codigo_barras or ""
    fonte = "Lido no código de barras"
    informou = f"Você informou {TIPOS[tipo]}." if tipo != "outra" else ""

    if b.tipo == "arrecadacao":
        setor = barras[1]
        nome_setor = SETORES.get(setor, "outro tipo de cobrança")
        # 1. Tipo de cobrança: o dado mais forte que existe em qualquer formato
        if tipo != "outra":
            det = "Boletos de conta e de imposto são de arrecadação: começam com o dígito 8 e trazem, no próprio código, o setor de quem cobra. "
            if setor in SETOR_ESPERADO.get(tipo, set()):
                itens.append(Item("tipo", "Tipo de cobrança", [f"Boleto de arrecadação compatível com o setor de {nome_setor}."], CONFERE,
                                  fonte, det + f"{informou} O código deste boleto é do setor de {nome_setor}.", "Estrutura da linha digitável (FEBRABAN)"))
            else:
                itens.append(Item("tipo", "Tipo de cobrança", [informou, f"O código é de boleto de {nome_setor}."], NAO_CONFERE, fonte,
                                  det + f"{informou} O código deste boleto é do setor de {nome_setor}.", "Estrutura da linha digitável (FEBRABAN)"))
        # 2. Valor (posições 5 a 15, quando a 3ª posição indica valor em reais)
        itens.append(_item_valor(pedido.escrito.valor_para(b.valor), b.valor, "boleto"))
        # 3. Quem recebe: o código identifica quem cobra por um número de convênio. Este destino não entra na base:
        #    o convênio é da empresa ou do órgão verdadeiro, e marcá-lo atingiria as contas legítimas.
        itens.append(Item("quem", "Quem recebe", ["O nome de quem recebe não está no código.", "Verifique o nome no app do banco antes de pagar."],
                          NAO_VERIFICAVEL, fonte, "Neste tipo de boleto, o código identifica quem cobra por um número de convênio, e não pelo nome. "
                          "O nome de quem recebe só o app do banco informa.", "Estrutura da linha digitável (FEBRABAN)"))
        # 4. Vencimento: fica no campo livre, no padrão de cada órgão. Só há comparação quando a data escrita aparece nele.
        venc = next((d for d in pedido.escrito.datas() if f"{d:%Y%m%d}" in barras[19:] or f"{d:%d%m%Y}" in barras[19:]), None)
        if venc:
            itens.append(_item_vencimento(venc, venc, hoje))
        resumo_nv = f"Não foi possível comparar tudo o que o código traz com a mensagem. {CANAL}"
    else:
        # Boleto comum de banco: o formato mais pobre. Não traz setor, CNPJ nem nome.
        indicadores = [h for h in [dados.hash_destino("boleto", barras[19:44])] if h]
        det = ("Contas de luz e de água usam boletos de arrecadação, que começam com o dígito 8 e identificam o setor. "
               "Este código é um boleto comum de banco.")
        if tipo in BANCARIO_NAO_CONFERE:
            itens.append(Item("tipo", "Tipo de cobrança", [informou, f"O código é de boleto comum de banco, e {TIPOS[tipo]} usa outro tipo de boleto."],
                              NAO_CONFERE, fonte, det, "Estrutura da linha digitável (FEBRABAN)"))
        elif tipo in BANCARIO_ATENCAO:
            itens.append(Item("tipo", "Tipo de cobrança", [informou, "O código é de boleto comum de banco. Prefeituras e órgãos de trânsito costumam usar outro tipo de boleto."],
                              ATENCAO, fonte, "Tributos e multas costumam vir em boleto de arrecadação, que começa com o dígito 8. "
                              "Este código é um boleto comum de banco. Alguns órgãos usam os dois tipos.", "Estrutura da linha digitável (FEBRABAN)"))
        itens.append(_item_valor(pedido.escrito.valor_para(b.valor), b.valor, "boleto"))
        # Se alguma data escrita é a do código, é ela que conta; senão, compara com a data principal
        escritas = pedido.escrito.datas()
        venc = next((d for d in escritas if d in b.vencimento_candidatos), escritas[0] if escritas else None)
        itens.append(_item_vencimento(venc, b.vencimento(venc, hoje), hoje))
        itens.append(Item("quem", "Quem recebe", ["Este tipo de boleto não guarda quem recebe dentro do código."], NAO_VERIFICAVEL, fonte,
                          "O boleto comum de banco traz banco, valor e vencimento, e para por aí. "
                          "O nome de quem recebe só o app do banco informa.", "Estrutura da linha digitável (FEBRABAN)"))
        resumo_nv = f"Não foi possível identificar quem recebe o dinheiro por este tipo de boleto. {CANAL}"

    base = {"formato": "boleto", "_itens": [i for i in itens if i],
            "intro": "Comparamos a mensagem e as suas respostas com os dados reais gravados no código.",
            "resumo_sinais": "O que está escrito na mensagem não bate com o que está gravado no código de barras.",
            "resumo_nv": resumo_nv}
    return base, indicadores


# ---------------------------------------------------------------- montagem
def _estado_geral(itens: list[Item], formato: str, tipo: str) -> str:
    estados = {i.id: i.estado for i in itens}
    if NAO_CONFERE in estados.values():
        return "sinais"
    # "Sem sinais" só existe em boleto, com o tipo de cobrança e o valor comparados e batendo.
    # No Pix o código não diz quem recebe; sem tipo informado ou sem valor lido não há o que comparar.
    if (formato == "boleto" and ATENCAO not in estados.values() and estados.get("tipo") == CONFERE
            and estados.get("valor") == CONFERE and estados.get("vencimento", CONFERE) == CONFERE):
        return "sem_sinais"
    return "nao_verificado"


def _passos(estado: str, formato: str) -> tuple[str, list[dict]]:
    canal = {"titulo": CANAL, "detalhe": AVISO}
    if estado == "sinais" and formato == "pix":
        return "O que fazer agora", [
            {"titulo": "Não pague e não copie o código Pix para o aplicativo do banco.", "detalhe": ""}, canal,
            {"titulo": "Já pagou? Procure seu banco agora e peça a devolução (MED).", "detalhe": "Quanto antes, maior a chance de recuperar."}]
    if estado == "sinais":
        return "O que fazer agora", [
            {"titulo": "Não pague o boleto e não abra links da mensagem.", "detalhe": ""}, canal,
            {"titulo": "Já pagou? Avise seu banco agora.",
             "detalhe": "Faça um boletim de ocorrência e guarde o boleto e o comprovante de pagamento."}]
    if estado == "nao_verificado":
        return "O que fazer agora", [{"titulo": "Não pague agora.", "detalhe": ""}, canal]
    return "Atenção antes de pagar", [
        {"titulo": "Desconfie de cobranças vindas de números desconhecidos ou com descontos inesperados.", "detalhe": ""},
        {"titulo": "Gere o boleto ou o código Pix você mesmo, por um canal que você já conhecia.", "detalhe": ""},
        {"titulo": "Verifique o nome e o CNPJ ou CPF de quem vai receber na tela do seu banco.",
         "detalhe": "Se notar qualquer diferença, cancele o pagamento e procure quem está cobrando por um canal que você já conhecia."}]


def _montar(base: dict, itens: list[Item], registrado: dict | None, tipo: str, hoje: date) -> dict:
    formato = base["formato"]
    estado = _estado_geral(itens, formato, tipo)
    titulo = {"sinais": "Não pague esta cobrança", "sem_sinais": "Verifique no banco antes de pagar",
              "nao_verificado": "Na dúvida, não pague"}[estado]
    resumo = {"sinais": base["resumo_sinais"], "nao_verificado": base["resumo_nv"],
              "sem_sinais": "Não identificamos sinais de golpe. Isso não garante que a cobrança seja legítima. "
                            "Antes de pagar no app do banco, verifique o nome de quem vai receber."}[estado]
    alerta = None
    if registrado:
        ano, mes = (int(x) for x in str(registrado.get("mes", f"{hoje:%Y-%m}")).split("-"))
        quando = "neste mês" if (ano, mes) == (hoje.year, hoje.month) else f"em {MESES[mes - 1]}"
        alerta = {"titulo": "Golpe parecido já identificado",
                  "texto": f"Já identificamos sinais de golpe em outra cobrança com este mesmo destino do pagamento {quando}."}
        if estado == "nao_verificado":
            resumo = f"O destino deste pagamento já apareceu em outra cobrança com sinais de golpe. {CANAL}"
    ordem = {NAO_CONFERE: 0, ATENCAO: 1, CONFERE: 2, NAO_VERIFICAVEL: 3}
    titulo_passos, passos = _passos(estado, formato)
    return {
        "estado": estado, "formato": formato, "titulo": titulo, "resumo": resumo, "alerta": alerta,
        "intro": base["intro"], "titulo_passos": titulo_passos, "passos": passos,
        "consultado_em": agora_brasilia().strftime("%H:%M"),
        "itens": [{"id": i.id, "titulo": i.titulo, "linhas": [l for l in i.linhas if l], "estado": i.estado,
                   "fonte": i.fonte, "detalhe": i.detalhe, "fonte_detalhe": i.fonte_detalhe}
                  for i in sorted(itens, key=lambda i: ordem[i.estado])],
    }
