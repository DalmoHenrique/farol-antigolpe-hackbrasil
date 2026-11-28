"""Gera prints FICTÍCIOS de cobrança para testar o farol antigolpe.

Nada aqui é real: a 'Energia Sul' não existe, o CPF do texto tem dígito inválido de propósito e os
códigos foram montados para o teste. Uso: python api/tests/gerar_print.py

1. print-conta-de-luz.png: mensagem de "conta de luz" de R$ 148,90 cujo código de barras é de
   telefone e cobra R$ 1.489,00 (o caso da tela de resultado do protótipo).
2. print-pix.png: mensagem de "conta de luz" com QR Code de Pix estático para uma chave de CPF.
"""
import os
import sys

import qrcode
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import pix  # noqa: E402
from boleto import mod10  # noqa: E402

RAIZ = os.path.join(os.path.dirname(__file__), "..", "..")


def linha_de_arrecadacao(setor: str, valor: float) -> str:
    """Linha digitável (48 dígitos, em 4 blocos) de um boleto de arrecadação fictício."""
    corpo = ("8" + setor + "6" + f"{round(valor * 100):011d}" + "0123" + "20261122" + "0" * 17)[:43]
    barras = corpo[:3] + str(mod10(corpo)) + corpo[3:]
    blocos = [barras[i:i + 11] for i in range(0, 44, 11)]
    return " ".join(f"{b}-{mod10(b)}" for b in blocos)


LINHA = linha_de_arrecadacao("4", 1489.00)
CODIGO_PIX = pix.montar("11144477735", "ENERGIA SUL", "SAO PAULO")


def fonte(tamanho: int, negrito: bool = False) -> ImageFont.FreeTypeFont:
    for nome in (("arialbd.ttf", "DejaVuSans-Bold.ttf") if negrito else ("arial.ttf", "DejaVuSans.ttf")):
        try:
            return ImageFont.truetype(nome, tamanho)
        except OSError:
            continue
    return ImageFont.load_default()


def cartao(linhas: list[tuple[str, int, bool]], altura: int, qr: str | None = None) -> Image.Image:
    img = Image.new("RGB", (900, altura), "#ECE5DD")
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((40, 60, 860, altura - 60), radius=28, fill="white")
    y = 100
    for texto, tamanho, negrito in linhas:
        if texto:
            d.text((80, y), texto, font=fonte(tamanho, negrito), fill="#111111")
        y += tamanho + 16
    if qr:
        codigo = qrcode.QRCode(border=3, box_size=9, error_correction=qrcode.constants.ERROR_CORRECT_M)
        codigo.add_data(qr)
        codigo.make(fit=True)
        figura = codigo.make_image(fill_color="black", back_color="white").convert("RGB").resize((520, 520), Image.NEAREST)
        img.paste(figura, (190, y + 10))
    d.text((80, altura - 130), "EXEMPLO FICTÍCIO - NÃO PAGAR", font=fonte(30, True), fill="#B42318")
    return img


CABECALHO = [
    ("Energia Sul", 40, True), ("", 14, False),
    ("AVISO DE CORTE", 30, True),
    ("Sua fatura está em atraso.", 28, False),
    ("Valor: R$ 148,90", 28, False),
    ("Vencimento: 22/11/2026", 28, False),
    ("Pague hoje para evitar o corte.", 28, False), ("", 14, False),
    ("Titular: CPF 123.456.789-00", 26, False),
    ("Contato: (11) 90000-0000", 26, False), ("", 14, False),
]

if __name__ == "__main__":
    blocos = LINHA.split(" ")
    conta = cartao(CABECALHO + [("Código do boleto:", 26, True), (" ".join(blocos[:2]), 30, False), (" ".join(blocos[2:]), 30, False)], 1000)
    do_pix = cartao(CABECALHO + [("Pague com o QR Code do Pix:", 26, True)], 1420, qr=CODIGO_PIX)
    for nome, imagem in (("print-conta-de-luz.png", conta), ("print-pix.png", do_pix)):
        for pasta in (os.path.join(RAIZ, "api", "tests", "amostras"), os.path.join(RAIZ, "public", "exemplos")):
            os.makedirs(pasta, exist_ok=True)
            imagem.save(os.path.join(pasta, nome), optimize=True)
        print("gerado:", nome)
    print("linha:", LINHA)
    print("pix:", CODIGO_PIX)
