import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from boleto import cnpj_valido, decodificar, nomes_parecidos, parse_data, parse_valor  # noqa: E402
from gerar_boletos import montar_linha  # noqa: E402


def test_linha_valida_decodifica_banco_valor_vencimento():
    venc = date(2026, 11, 30)
    linha = montar_linha("237", 159.90, venc, "1234567890123456789012345")
    b = decodificar(linha)
    assert b.valido, b.erros
    assert b.banco_codigo == "237"
    assert b.valor == 159.90
    assert b.vencimento(impresso=venc) == venc


def test_digito_adulterado_e_detectado():
    linha = montar_linha("237", 159.90, date(2026, 11, 30), "1234567890123456789012345")
    adulterada = linha[:40] + str((int(linha[40]) + 1) % 10) + linha[41:]
    b = decodificar(adulterada)
    assert not b.valido


def test_codigo_de_barras_44():
    linha = montar_linha("001", 10.00, date(2026, 12, 15), "0" * 25)
    barras = decodificar(linha).codigo_barras
    b = decodificar(barras)
    assert b.valido and b.banco_codigo == "001" and b.valor == 10.00


def test_fator_antigo_e_novo():
    # fator 1000: 03/07/2000 (base antiga) ou 22/02/2025 (base nova)
    from boleto import _datas_do_fator
    assert _datas_do_fator(1000) == [date(2000, 7, 3), date(2025, 2, 22)]


def test_quantidade_errada():
    assert decodificar("123").tipo == "invalido"


def test_cnpj():
    assert cnpj_valido("60.746.948/0001-12")  # Bradesco
    assert cnpj_valido("02.558.157/0001-62")  # Telefônica
    assert not cnpj_valido("12.345.678/0001-00")
    assert not cnpj_valido("11.111.111/1111-11")


def test_nomes():
    assert nomes_parecidos("TELEFONICA BRASIL S.A.", "Telefônica Brasil SA")
    assert not nomes_parecidos("TELEFONICA BRASIL S.A.", "JOAO DA SILVA PAGAMENTOS")


def test_parse():
    assert parse_valor("R$ 1.590,00") == 1590.00
    assert parse_data("Vencimento 30/11/2026") == date(2026, 11, 30)
