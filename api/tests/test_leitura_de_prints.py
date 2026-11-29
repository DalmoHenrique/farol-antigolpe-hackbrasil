"""Leitura de código Pix e de boleto a partir do texto de um print (como a leitura de imagem entrega)."""
import os
import sys

os.environ["ESCUDO_FIRESTORE"] = "0"
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import conferencia as c  # noqa: E402
import pix  # noqa: E402
from privacidade import mascarar  # noqa: E402

CODIGO = pix.montar("+5511900001234", "Marina Souza", "Sao Paulo", 100.00, txid="daqr17690692760694")
ALEATORIA = pix.montar("7d9f0a2b-5c1e-4a3f-9b8d-2e6c4f1a0b3d", "LOJA HORIZONTE LTDA", "CURITIBA", 259.90, txid="PED20261130X77")


def em_linhas(codigo: str, cortes: list[int], hifen: bool = False) -> str:
    """Quebra o código nas posições dadas, como um balão de conversa. Espaço no corte some; hífen é o do celular."""
    partes, anterior = [], 0
    for corte in cortes + [len(codigo)]:
        pedaco = codigo[anterior:corte]
        partes.append(pedaco.strip() + ("-" if hifen and corte < len(codigo) and not pedaco.endswith(" ") else ""))
        anterior = corte
    return "\n".join(partes)


def test_codigo_quebrado_em_linhas_inclusive_num_espaco():
    espaco = CODIGO.index("Marina Souza") + len("Marina")
    quebrado = em_linhas(CODIGO, [36, 70, espaco, espaco + 18])
    assert pix.recuperar(quebrado) == CODIGO


def test_hifen_que_o_celular_poe_na_quebra_nao_e_do_codigo():
    assert pix.recuperar(em_linhas(CODIGO, [40, 75, 120], hifen=True)) == CODIGO


def test_hifen_de_verdade_na_quebra_continua_no_codigo():
    corte = ALEATORIA.index("7d9f0a2b-") + len("7d9f0a2b-")
    assert pix.recuperar(em_linhas(ALEATORIA, [corte, corte + 40])) == ALEATORIA


def test_letra_parecida_lida_no_lugar_da_certa():
    lido = em_linhas(CODIGO, [40, 75, 120], hifen=True).replace("daqr", "dagr")  # "q" lido como "g"
    assert pix.recuperar(lido) == CODIGO


def test_espaco_a_mais_e_chave_aleatoria_com_l_no_lugar_de_1():
    lido = em_linhas(ALEATORIA, [38, 80, 125]).replace("5c1e", "5cle").replace("5919LOJA", "5919 LOJA")
    assert pix.recuperar(lido) == ALEATORIA


def test_final_do_codigo_cortado_pela_quebra():
    lido = "Segue o pix\n" + em_linhas(CODIGO, [45, 90, len(CODIGO) - 3], hifen=True) + "\n18:13"
    achados = c.ler_texto(lido)["codigos"]
    assert len(achados) == 1 and achados[0]["codigo"] == CODIGO and achados[0]["valor"] == 100.0


def test_so_devolve_codigo_que_fecha_por_inteiro():
    estragado = CODIGO.replace("Marina", "Marine").replace("0114", "0114X")  # dois erros: não há como garantir
    assert c.ler_texto(estragado)["codigos"] == []
    assert not pix.decodificar(pix.recuperar(estragado)).valido


def test_limpeza_de_dados_pessoais_nao_apaga_o_codigo_do_print():
    lido = "Titular: CPF 529.982.247-25, fone (11) 90000-1234\n" + em_linhas(CODIGO, [40, 75, 120], hifen=True)
    limpo = mascarar(lido)
    assert "529.982.247-25" not in limpo and "escondido" in limpo
    assert c.ler_texto(limpo)["codigos"][0]["codigo"] == CODIGO


def test_valor_escrito_por_extenso():
    assert c.ler_texto("Oi, pode me pagar por pix. São 100 reais\n" + CODIGO)["escrito"]["valor"] == 100.0
    assert c.ler_texto("Pix da rifa: 1.250,50 reais\n" + CODIGO)["escrito"]["valor"] == 1250.50


def test_boleto_com_letra_no_lugar_de_digito():
    from tests.test_conferencia import arrecadacao
    barras = arrecadacao("3", 148.90)
    lido = "Conta de luz de R$ 148,90\n" + (barras[:22] + "\n" + barras[22:]).replace("0", "O", 1)
    achados = c.ler_texto(lido)["codigos"]
    assert len(achados) == 1 and achados[0]["codigo"] == barras
