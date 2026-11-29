"""Regras do farol antigolpe: verificação pelo próprio código, sem rede e sem IA."""
import asyncio
import os
import sys
from datetime import date

os.environ["ESCUDO_FIRESTORE"] = "0"
os.environ["FAROL_SAL"] = "sal-de-teste"
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import conferencia as c  # noqa: E402
import dados  # noqa: E402
import pix  # noqa: E402
from boleto import mod10, mod11_bancario  # noqa: E402

HOJE = date(2026, 11, 23)
PROIBIDOS = (" ver ", "veja", "clique", "clicar", "selecion", "toque ", "digita ", "digite", "ligue", "ouça", " fale ", "assista",
             "seguro", "pode pagar", "risco", "confirmado", "receita federal")


def arrecadacao(setor: str, valor: float) -> str:
    """Monta um código de barras de arrecadação fictício (44 dígitos), com valor em reais e módulo 10."""
    corpo = "8" + setor + "6" + f"{round(valor * 100):011d}" + "0123" + "0" * 25
    corpo = corpo[:43]
    return corpo[:3] + str(mod10(corpo)) + corpo[3:]


def bancario(banco: str, valor: float, fator: int = 1234, livre: str = "1" * 25) -> str:
    corpo = banco + "9" + f"{fator:04d}" + f"{round(valor * 100):010d}" + livre
    return corpo[:4] + str(mod11_bancario(corpo)) + corpo[4:]


def conferir(codigo, tipo, hoje=HOJE, **escrito):
    return asyncio.run(c.conferir(c.Pedido(codigo=codigo, tipo_cobranca=tipo, escrito=c.Escrito(**escrito)), hoje))


def estados(r):
    return {i["id"]: i["estado"] for i in r["itens"]}


def setup_function():
    dados._memoria[dados.COLECAO].clear()


# ---------------------------------------------------------------- boleto de arrecadação
def test_conta_de_luz_com_codigo_de_outro_setor_e_valor_diferente():
    r = conferir(arrecadacao("4", 1489.00), "luz", valor=148.90)
    assert r["estado"] == "sinais" and r["titulo"] == "Não pague esta cobrança"
    assert estados(r)["tipo"] == "nao_confere" and estados(r)["valor"] == "nao_confere"
    valor = next(i for i in r["itens"] if i["id"] == "valor")
    assert "R$ 148,90" in valor["linhas"][0] and "R$ 1.489,00" in valor["linhas"][1]


def test_conta_de_luz_que_bate_fica_sem_sinais_mesmo_sem_saber_quem_recebe():
    r = conferir(arrecadacao("3", 148.90), "luz", valor=148.90)
    assert estados(r) == {"tipo": "confere", "valor": "confere", "quem": "nao_verificavel"}
    assert r["estado"] == "sem_sinais" and r["titulo"] == "Verifique no banco antes de pagar"
    assert r["titulo_passos"] == "Atenção antes de pagar" and len(r["passos"]) == 3


def test_sem_valor_escrito_nao_ha_sem_sinais():
    r = conferir(arrecadacao("3", 148.90), "luz")
    assert estados(r)["valor"] == "nao_verificavel" and r["estado"] == "nao_verificado"


def test_outra_cobranca_nunca_vira_sem_sinais():
    r = conferir(arrecadacao("3", 50.0), "outra", valor=50.0)
    assert r["estado"] == "nao_verificado" and "tipo" not in estados(r)


def test_arrecadacao_nunca_entra_na_base():
    conferir(arrecadacao("4", 1489.00), "luz", valor=148.90)
    assert not dados._memoria[dados.COLECAO]  # o convênio é da empresa verdadeira


# ---------------------------------------------------------------- boleto comum de banco
def test_conta_de_luz_em_boleto_de_banco_nao_confere():
    r = conferir(bancario("341", 1489.00), "luz", valor=148.90)
    assert r["estado"] == "sinais" and estados(r)["tipo"] == "nao_confere" and estados(r)["valor"] == "nao_confere"
    assert "boleto comum de banco" in " ".join(next(i for i in r["itens"] if i["id"] == "tipo")["linhas"])


def test_prefeitura_em_boleto_de_banco_e_atencao():
    r = conferir(bancario("341", 300.0), "prefeitura", valor=300.0)
    assert estados(r)["tipo"] == "atencao" and r["estado"] == "nao_verificado"


def test_loja_e_telefone_em_boleto_de_banco_nao_tem_linha_de_tipo():
    for tipo in ("loja", "telefone", "servico"):
        r = conferir(bancario("341", 148.90), tipo, valor=148.90)
        assert "tipo" not in estados(r) and r["estado"] == "nao_verificado"
        assert estados(r)["quem"] == "nao_verificavel" and estados(r)["valor"] == "confere"


# ---------------------------------------------------------------- Pix
def test_pix_de_conta_de_luz_para_chave_de_cpf():
    codigo = pix.montar("11144477735", "ENERGIA SUL", "SAO PAULO")
    r = conferir(codigo, "luz", valor=148.90)
    assert r["estado"] == "sinais" and r["formato"] == "pix"
    assert estados(r) == {"quem": "nao_confere", "criado": "nao_confere", "valor": "atencao"}
    assert "***.444.777-**" in str(r) and "ENERGIA SUL" not in str(r)  # o nome do código nunca aparece


def test_pix_nunca_vira_sem_sinais():
    for codigo, tipo in ((pix.montar("11144477735", "JOAO", "SAO PAULO", 120.0), "servico"),
                         (pix.montar("11222333000181", "LOJA", "SAO PAULO", 80.0, dinamico=True), "loja")):
        r = conferir(codigo, tipo, valor=120.0 if tipo == "servico" else 80.0)
        assert r["estado"] == "nao_verificado" and "nao_confere" not in estados(r).values()


def test_chave_de_cpf_em_servico_nao_e_sinal():
    r = conferir(pix.montar("11144477735", "JOAO", "SAO PAULO", 120.0), "servico", valor=120.0)
    assert estados(r)["quem"] == "nao_verificavel" and "criado" not in estados(r)


# ---------------------------------------------------------------- base do farol (registro automático)
def test_sinais_de_golpe_registram_o_destino_e_a_proxima_verificacao_mostra_o_alerta():
    codigo = pix.montar("11144477735", "ENERGIA SUL", "SAO PAULO")
    primeira = conferir(codigo, "luz", valor=148.90)
    assert primeira["alerta"] is None and len(dados._memoria[dados.COLECAO]) == 1
    segunda = conferir(codigo, "luz", valor=148.90)
    assert segunda["alerta"]["titulo"] == "Golpe parecido já identificado" and "neste mês" in segunda["alerta"]["texto"]
    assert estados(segunda)["quem"] == "nao_confere"  # o que a própria verificação achou continua valendo


def test_destino_so_registrado_vira_atencao_e_nao_gera_novo_registro():
    codigo = pix.montar("11144477735", "ENERGIA SUL", "SAO PAULO")
    conferir(codigo, "luz", valor=148.90)
    r = conferir(codigo, "servico", valor=148.90)
    assert r["estado"] == "nao_verificado" and estados(r)["quem"] == "atencao" and r["alerta"]
    assert next(iter(dados._memoria[dados.COLECAO].values()))["vezes"] == 1


def test_registro_perde_a_validade_em_90_dias():
    codigo = bancario("341", 1489.00)
    conferir(codigo, "luz", valor=148.90)
    assert conferir(codigo, "loja", valor=1489.00)["alerta"]
    assert conferir(codigo, "loja", hoje=date(2027, 3, 1), valor=1489.00)["alerta"] is None


def test_o_que_fica_guardado_nao_tem_a_chave_nem_texto_livre():
    conferir(pix.montar("11144477735", "ENERGIA SUL", "SAO PAULO"), "luz", valor=148.90)
    ident, doc = next(iter(dados._memoria[dados.COLECAO].items()))
    assert "11144477735" not in ident + str(doc)
    assert set(doc) == {"mes", "vezes", "formato", "tipo_cobranca", "sinais", "ultima", "apagar_em"}


def test_sem_sal_a_base_fica_desligada(monkeypatch):
    monkeypatch.delenv("FAROL_SAL")
    conferir(pix.montar("11144477735", "ENERGIA SUL", "SAO PAULO"), "luz", valor=148.90)
    assert not dados._memoria[dados.COLECAO]


# ---------------------------------------------------------------- leitura e textos
def test_codigo_adulterado_nao_e_verificado():
    codigo = arrecadacao("3", 148.90)
    ruim = codigo[:10] + ("1" if codigo[10] != "1" else "2") + codigo[11:]
    r = conferir(ruim, "luz")
    assert r["formato"] == "invalido" and not r["itens"]
    assert c.ler_texto(ruim)["codigos"] == []  # e nem chega à verificação


def test_leitura_acha_codigos_e_o_que_esta_escrito():
    texto = f"ENERGIA SUL: fatura de R$ 148,90 vence em 22/11/2026. CPF 123.456.789-00. Código: {arrecadacao('3', 1489.0)}"
    lido = c.ler_texto(texto)
    assert lido["escrito"]["valor"] == 148.90 and lido["escrito"]["vencimento"] == "2026-11-22"
    assert len(lido["codigos"]) == 1 and lido["codigos"][0]["valor"] == 1489.0


def test_textos_sem_promessa_e_sem_verbos_que_dependem_de_um_sentido():
    casos = [conferir(arrecadacao("3", 10.0), "luz", valor=10.0), conferir(arrecadacao("4", 10.0), "luz", valor=99.0),
             conferir(bancario("341", 10.0), "luz", valor=99.0), conferir(bancario("341", 10.0), "multa", valor=10.0),
             conferir(pix.montar("11144477735", "A", "B"), "luz"), conferir(pix.montar("11144477735", "A", "B", 5.0), "loja", valor=5.0),
             conferir(pix.montar("a@b.com", "A", "B", 5.0), "outra"), conferir(pix.montar("11144477735", "A", "B"), "servico")]
    for r in casos:
        texto = " " + str(r).lower()
        for palavra in PROIBIDOS:
            assert palavra not in texto, (palavra, texto)
