"""Gera PDFs fictícios de cobrança, um por jeito de o código aparecer num PDF, para testar a leitura no aparelho.

Nada aqui é de verdade. Uso: python api/tests/gerar_pdfs.py  (grava em api/tests/amostras/pdfs)
Precisa de pymupdf e qrcode (pip install pymupdf qrcode), que não entram na API.
"""
import io
import os
import sys
from datetime import date

import pymupdf
import qrcode

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import pix  # noqa: E402
from gerar_massas import arrecadacao, bancario  # noqa: E402
from gerar_modelos import linha_arrecadacao, linha_bancaria  # noqa: E402

DESTINO = os.path.join(os.path.dirname(__file__), "amostras", "pdfs")
BANCO = bancario(119.99, livre="1090000012312312312312312", vencimento=date(2026, 12, 11))
ENERGIA = arrecadacao("3", 148.90, convenio="0654")
PIX_CNPJ = pix.montar("11222333000181", "ENERGIA SUL SA", "SAO PAULO", 148.90, dinamico=True)
PIX_ESTATICO = pix.montar("52998224725", "ENERGIA SUL", "SAO PAULO", 148.90)
CABECALHO = ["ENERGIA SUL S.A.", "Fatura de energia elétrica", "Cliente: Maria de Teste", "Instalação: 0000000000", "Referente a Novembro de 2026", ""]


def pagina(doc, linhas: list[str], qr: str | None = None, lado_qr: int = 110, y_qr: int = 600, tamanho: float = 11):
    p = doc.new_page(width=595, height=842)
    y = 70
    for i, linha in enumerate(linhas):
        p.insert_text((60, y), linha, fontsize=16 if i == 0 else tamanho, fontname="hebo" if i == 0 else "helv")
        y += 26 if i == 0 else tamanho * 1.7
    if qr:
        figura = qrcode.make(qr, border=3, box_size=8)
        memoria = io.BytesIO()
        figura.save(memoria, format="PNG")
        p.insert_image(pymupdf.Rect(60, y_qr, 60 + lado_qr, y_qr + lado_qr), stream=memoria.getvalue())
    return p


def como_imagem(origem: pymupdf.Document, dpi: int = 150) -> pymupdf.Document:
    """PDF escaneado: cada página vira só uma imagem, sem texto."""
    novo = pymupdf.open()
    for p in origem:
        pix_ = p.get_pixmap(dpi=dpi)
        q = novo.new_page(width=p.rect.width, height=p.rect.height)
        q.insert_image(q.rect, stream=pix_.tobytes("jpeg"))
    return novo


def quebrar(texto: str, n: int = 62) -> list[str]:
    return [texto[i:i + n] for i in range(0, len(texto), n)]


def montar() -> dict[str, pymupdf.Document]:
    pdfs: dict[str, pymupdf.Document] = {}

    d = pymupdf.open()
    pagina(d, ["Operadora Horizonte", "Pagamento por Boleto", "Sua fatura referente ao mês de Novembro está em ABERTO", "R$ 119.99", "Vencimento: 11/12/2026", "",
               "Linha digitável:", linha_bancaria(BANCO)])
    pdfs["01-texto-boleto-de-banco.pdf"] = d

    d = pymupdf.open()
    pagina(d, CABECALHO + ["Consumo R$ 146,55", "Multa R$ 2,00", "Juros R$ 0,35", "Total a pagar R$ 148,90", "Vencimento 30/11/2026", "", linha_arrecadacao(ENERGIA)])
    pdfs["02-texto-boleto-de-arrecadacao.pdf"] = d

    d = pymupdf.open()
    pagina(d, CABECALHO + ["Total a pagar R$ 148,90", "Vencimento 30/11/2026", "", "Pague com o QR Code do Pix:"], qr=PIX_CNPJ, lado_qr=95, y_qr=640)
    pdfs["03-qr-code-pequeno.pdf"] = d

    d = pymupdf.open()
    pagina(d, CABECALHO + ["Total a pagar R$ 148,90", "", "Pix copia e cola:"] + quebrar(PIX_ESTATICO))
    pdfs["04-pix-copia-e-cola-em-texto.pdf"] = d

    d = pymupdf.open()
    pagina(d, CABECALHO + ["Demonstrativo de consumo", "Leitura anterior: 26/10/2026", "Leitura atual: 26/11/2026"])
    pagina(d, ["Ficha de pagamento", "Total a pagar R$ 148,90", "Vencimento 30/11/2026", "", linha_arrecadacao(ENERGIA)])
    pagina(d, ["Informações ao consumidor", "Em caso de dúvida, procure os canais de atendimento."])
    pdfs["05-codigo-na-segunda-pagina.pdf"] = d

    pdfs["06-escaneado-boleto.pdf"] = como_imagem(pdfs["02-texto-boleto-de-arrecadacao.pdf"])
    pdfs["07-escaneado-qr-code.pdf"] = como_imagem(pdfs["03-qr-code-pequeno.pdf"])

    d = pymupdf.open()
    pagina(d, CABECALHO + ["Valor total R$ 85,19", "Vencimento 06/12/2026", "", "Fatura com PIX Automático programado.",
                           "Certifique-se de que há saldo suficiente na conta cadastrada", "para que o pagamento da sua fatura seja confirmado."])
    pdfs["08-sem-codigo-pix-automatico.pdf"] = d

    d = pymupdf.open()
    recheio = [f"Item {n:03d} do demonstrativo: tarifa, tributos e encargos do período, sem valor a pagar por este item." for n in range(1, 95)]
    pagina(d, CABECALHO + recheio[:42], tamanho=8)
    pagina(d, ["Demonstrativo (continuação)"] + recheio[42:] + ["Total a pagar R$ 148,90", "Vencimento 30/11/2026", linha_arrecadacao(ENERGIA)], tamanho=8)
    pdfs["09-fatura-longa-codigo-no-fim.pdf"] = d

    d = pymupdf.open()
    pagina(d, CABECALHO + ["Total a pagar R$ 148,90", "Vencimento 30/11/2026", "", linha_arrecadacao(ENERGIA)])
    pdfs["10-com-senha.pdf"] = d
    return pdfs


if __name__ == "__main__":
    os.makedirs(DESTINO, exist_ok=True)
    for nome, doc in montar().items():
        destino = os.path.join(DESTINO, nome)
        if nome.startswith("10"):
            doc.save(destino, encryption=pymupdf.PDF_ENCRYPT_AES_256, user_pw="senha-de-teste", owner_pw="dono-de-teste")
        else:
            doc.save(destino, garbage=3, deflate=True)
        print(nome, "|", os.path.getsize(destino) // 1024, "KB")
