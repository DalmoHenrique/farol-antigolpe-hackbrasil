"""Valor e vencimento escritos na mensagem: formatos de tela e erros comuns da leitura de imagem."""
import os
import sys
from datetime import date

import pytest

os.environ["ESCUDO_FIRESTORE"] = "0"
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import conferencia as c  # noqa: E402
import escrito  # noqa: E402
from tests.test_conferencia import HOJE, arrecadacao, bancario, conferir, estados  # noqa: E402


@pytest.mark.parametrize("texto, esperado", [
    ("Valor: R$ 148,90", 148.90),
    ("R$ 119.99", 119.99),                        # ponto no lugar da vírgula, como em alguns aplicativos
    ("R$119,99", 119.99),
    ("R$ 1.489,00", 1489.00),
    ("R$ 1,489.00", 1489.00),
    ("R$ 1 489,00", 1489.00),
    ("R$ 12.345.678,90", 12345678.90),
    ("R$ 120", 120.00),
    ("R$ 1.489", 1489.00),                        # três casas depois do ponto: é milhar
    ("RS 148,90", 148.90),                        # cifrão lido como S
    ("R5 148,90", 148.90),                        # cifrão lido como 5
    ("R $ 148,90", 148.90),
    ("Sua fatura de 148,90 reais", 148.90),
    ("São 100 reias", 100.00),
    ("Valor do documento 259,90", 259.90),
    ("Total a pagar: 1.250,50", 1250.50),
    ("TOTAL\nR$ 89,90", 89.90),
])
def test_valor_escrito_em_varios_formatos(texto, esperado):
    assert escrito.valores(texto)[0] == pytest.approx(esperado)


@pytest.mark.parametrize("texto", ["Banco 341", "Protocolo 2026113000123", "Ligue 0800 123 4567", "18:35", "CEP 01310-100", "Pedido 4821"])
def test_numero_que_nao_e_dinheiro_nao_vira_valor(texto):
    assert escrito.valores(texto) == []


def test_o_valor_principal_e_o_que_vem_com_rotulo():
    texto = "Multa R$ 2,00 Juros R$ 0,35 Consumo R$ 146,55 Total a pagar R$ 148,90"
    assert escrito.valores(texto)[0] == 148.90 and set(escrito.valores(texto)) == {2.0, 0.35, 146.55, 148.90}


@pytest.mark.parametrize("texto, esperado", [
    ("Vencimento: 11/12/2026", date(2026, 12, 11)),
    ("Venc. 11/12/26", date(2026, 12, 11)),
    ("vence em 11-12-2026", date(2026, 12, 11)),
    ("Vencimento 11.12.2026", date(2026, 12, 11)),
    ("Vencimento: 1/2/2027", date(2027, 2, 1)),
    ("Vence em 11 de dezembro de 2026", date(2026, 12, 11)),
    ("Vencimento 11/dez/2026", date(2026, 12, 11)),
    ("Vencimento: 11 / 12 / 2026", date(2026, 12, 11)),   # espaços que a leitura de imagem insere
])
def test_data_escrita_em_varios_formatos(texto, esperado):
    assert escrito.datas(texto)[0] == esperado


def test_a_data_principal_e_a_do_vencimento():
    texto = "Emissão: 26/11/2026 Referência 11/2026 Vencimento: 11/12/2026 Leitura em 20/11/2026"
    assert escrito.datas(texto)[0] == date(2026, 12, 11)
    assert escrito.datas("Data inválida 32/13/2026") == []


# ---------------------------------------------------------------- do texto ao resultado
def test_tela_de_aplicativo_com_valor_com_ponto():
    barras = bancario("341", 119.99)
    texto = ("Pagamento por Boleto\nSua fatura referente ao mês de Novembro está em ABERTO\nR$ 119.99\nVencimento: 11/12/2026\n"
             + barras[:22] + "\n" + barras[22:] + "\nCopiar código de barras")
    lido = c.ler_texto(texto)
    assert lido["escrito"]["valor"] == 119.99 and lido["escrito"]["vencimento"] == "2026-12-11"
    r = conferir(lido["codigos"][0]["codigo"], "telefone", **lido["escrito"])
    assert estados(r)["valor"] == "confere"


def test_fatura_com_varios_valores_usa_o_que_bate_com_o_codigo():
    texto = "Consumo R$ 146,55 Multa R$ 2,00 Juros R$ 0,35 Total a pagar R$ 148,90 Vencimento 30/11/2026 " + arrecadacao("3", 148.90)
    lido = c.ler_texto(texto)
    r = conferir(lido["codigos"][0]["codigo"], "luz", **lido["escrito"])
    assert estados(r)["valor"] == "confere" and r["estado"] == "sem_sinais"


def test_valor_do_codigo_que_nao_aparece_na_mensagem_continua_nao_conferindo():
    texto = "Consumo R$ 146,55 Multa R$ 2,00 Total a pagar R$ 148,90 " + arrecadacao("3", 1489.00)
    lido = c.ler_texto(texto)
    r = conferir(lido["codigos"][0]["codigo"], "luz", **lido["escrito"])
    assert estados(r)["valor"] == "nao_confere" and "R$ 148,90" in str(r) and "R$ 1.489,00" in str(r)


def test_varias_datas_usa_a_que_bate_com_o_codigo():
    from boleto import BASE_NOVA
    barras = bancario("341", 119.99, fator=(date(2026, 12, 11) - BASE_NOVA).days)
    texto = "Emitido em 26/11/2026. Total R$ 119,99. Pague até 11/12/2026. " + barras
    lido = c.ler_texto(texto)
    r = conferir(lido["codigos"][0]["codigo"], "telefone", **lido["escrito"])
    assert estados(r)["vencimento"] == "confere" and estados(r)["valor"] == "confere"


# ---------------------------------------------------------------- documento sem código
def test_documento_lido_sem_codigo_e_com_pagamento_automatico():
    texto = ("ENERGIA SUL S.A. Fatura de energia elétrica. Valor total R$ 85,19 Vencimento 06/12/2026 "
             "Fatura com PIX Automático programado. Certifique-se de que há saldo suficiente na conta cadastrada.")
    lido = c.ler_texto(texto)
    assert lido["codigos"] == [] and lido["lido"] and lido["pagamento_automatico"]
    assert lido["escrito"]["valor"] == 85.19 and lido["escrito"]["vencimento"] == "2026-12-06"


def test_texto_curto_ou_com_codigo_nao_e_tratado_como_documento_sem_codigo():
    assert not c.ler_texto("oi")["lido"]
    com_codigo = c.ler_texto("Conta de luz, débito em conta não cadastrado. Total R$ 148,90 " + arrecadacao("3", 148.90))
    assert len(com_codigo["codigos"]) == 1 and com_codigo["pagamento_automatico"]  # o aviso só vale quando não há código
