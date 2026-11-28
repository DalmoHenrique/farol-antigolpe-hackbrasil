"""Regras do farol antigolpe: conferência pelo próprio código, sem rede e sem IA."""
import asyncio
import os
import sys
from datetime import date

os.environ["ESCUDO_FIRESTORE"] = "0"
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import conferencia as c  # noqa: E402
import pix  # noqa: E402
from boleto import mod10, mod11_bancario  # noqa: E402

HOJE = date(2026, 11, 23)


async def _sem_rede(client, valor):
    return None


async def _cnpj_fora_do_ar(client, cnpj):
    return "erro", None


c.consultar_banco = _sem_rede
c.consultar_cnpj = _cnpj_fora_do_ar


def arrecadacao(setor: str, valor: float) -> str:
    """Monta um código de barras de arrecadação fictício (44 dígitos), com valor em reais e módulo 10."""
    corpo = "8" + setor + "6" + f"{round(valor * 100):011d}" + "0123" + "0" * 25
    corpo = corpo[:43]
    return corpo[:3] + str(mod10(corpo)) + corpo[3:]


def bancario(banco: str, valor: float, fator: int = 1234) -> str:
    corpo = banco + "9" + f"{fator:04d}" + f"{round(valor * 100):010d}" + "1" * 25
    return corpo[:4] + str(mod11_bancario(corpo)) + corpo[4:]


def conferir(codigo, tipo, **escrito):
    return asyncio.run(c.conferir(c.Pedido(codigo=codigo, tipo_cobranca=tipo, escrito=c.Escrito(**escrito)), HOJE))


def estados(r):
    return {i["id"]: i["estado"] for i in r["itens"]}


def test_conta_de_luz_com_codigo_de_outro_setor_e_valor_diferente():
    r = conferir(arrecadacao("4", 1489.00), "luz", valor=148.90)
    assert r["estado"] == "sinais" and r["titulo"] == "Não pague esta cobrança"
    assert estados(r)["tipo"] == "nao_confere" and estados(r)["valor"] == "nao_confere"
    assert "R$ 148,90" in r["itens"][1]["linhas"][0] and "R$ 1.489,00" in r["itens"][1]["linhas"][1]


def test_conta_de_luz_que_bate_ainda_nao_diz_quem_recebe():
    r = conferir(arrecadacao("3", 148.90), "luz", valor=148.90)
    assert estados(r)["tipo"] == "confere" and estados(r)["valor"] == "confere"
    assert r["estado"] == "nao_verificado"  # o modelo não traz CNPJ: não dá para dizer "sem sinais"


def test_outra_cobranca_nunca_vira_sem_sinais():
    r = conferir(arrecadacao("3", 50.0), "outra", valor=50.0)
    assert r["estado"] == "nao_verificado" and "tipo" not in estados(r)


def test_pix_de_conta_de_luz_para_chave_de_cpf():
    codigo = pix.montar("11144477735", "ENERGIA SUL", "SAO PAULO")
    r = conferir(codigo, "luz", valor=148.90)
    assert r["estado"] == "sinais" and r["formato"] == "pix"
    assert estados(r) == {"quem": "nao_confere", "criado": "nao_confere", "valor": "atencao"}
    assert r["quem"]["chave"] == "***.444.777-**" and "ENERGIA SUL" not in str(r)  # o nome do código nunca aparece


def test_pix_de_servico_em_cpf_pesa_menos():
    r = conferir(pix.montar("11144477735", "JOAO", "SAO PAULO", 120.0), "servico", valor=120.0)
    assert estados(r)["quem"] == "confere" and r["estado"] == "sem_sinais"


def test_fonte_fora_do_ar_vira_nao_verificavel_e_nunca_nao_confere():
    r = conferir(pix.montar("11222333000181", "LOJA", "SAO PAULO", 80.0, dinamico=True), "loja", valor=80.0)
    assert estados(r)["quem"] == "nao_verificavel" and r["estado"] == "nao_verificado"
    assert any("Tente de novo" in p["titulo"] for p in r["passos"])


def test_boleto_de_banco_e_o_formato_mais_pobre():
    r = conferir(bancario("341", 148.90), "loja", valor=148.90)
    assert r["estado"] == "nao_verificado" and estados(r)["quem"] == "nao_verificavel" and estados(r)["valor"] == "confere"


def test_codigo_adulterado_nao_e_conferido():
    codigo = arrecadacao("3", 148.90)
    r = conferir(codigo[:10] + ("1" if codigo[10] != "1" else "2") + codigo[11:], "luz")
    assert r["formato"] == "invalido" and r["estado"] == "nao_verificado" and not r["itens"]


def test_leitura_acha_codigos_e_o_que_esta_escrito():
    texto = f"ENERGIA SUL: fatura de R$ 148,90 vence em 22/11/2026. CPF 123.456.789-00. Código: {arrecadacao('3', 1489.0)}"
    lido = c.ler_texto(texto)
    assert lido["escrito"] == {"valor": 148.90, "vencimento": "2026-11-22"}
    assert len(lido["codigos"]) == 1 and lido["codigos"][0]["valor"] == 1489.0


def test_nunca_diz_seguro_nem_pode_pagar():
    for r in (conferir(arrecadacao("3", 10.0), "luz", valor=10.0),
              conferir(pix.montar("11144477735", "A", "B", 5.0), "servico", valor=5.0)):
        texto = str(r).lower()
        assert "seguro" not in texto and "pode pagar" not in texto
