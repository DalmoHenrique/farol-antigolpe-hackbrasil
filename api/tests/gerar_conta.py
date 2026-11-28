"""Gera faturas de energia de exemplo, em layout de conta de verdade, para demonstrar o farol antigolpe.

Tudo é inventado: a "Energia Sul" não existe, o CNPJ não existe na Receita, a cliente e o endereço são
fictícios e o convênio do código de barras não é de nenhuma empresa. As imagens não levam marca de
"exemplo" para a demonstração ficar realista; por isso este aviso fica aqui e no README.

Saídas (em api/tests/amostras e public/exemplos):
- conta-energia-sul.png: a fatura mostra R$ 148,90, mas o código é de outro setor e cobra R$ 1.489,00.
- conta-energia-sul-correta.png: o mesmo layout, com código de energia e o mesmo valor impresso.
- conta-energia-sul-pix.png: a fatura traz um QR Code de Pix montado à mão, para uma chave de CPF e sem valor.
- conta-energia-sul-pix-correta.png: o QR Code é de cobrança gerada por sistema, com o valor da fatura.

Uso: python api/tests/gerar_conta.py
"""
import os
import sys

import qrcode
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import pix  # noqa: E402
from boleto import mod10  # noqa: E402

RAIZ = os.path.join(os.path.dirname(__file__), "..", "..")
VERDE, ESCURO, CINZA, CLARO, LINHA = "#0B6E4F", "#1B2B34", "#5F6C72", "#F3F6F5", "#D5DDDA"
VENCIMENTO, VALOR = "30/11/2026", 148.90
PADROES = {"0": "NNWWN", "1": "WNNNW", "2": "NWNNW", "3": "WWNNN", "4": "NNWNW",
           "5": "WNWNN", "6": "NWWNN", "7": "NNNWW", "8": "WNNWN", "9": "NWNWN"}


def codigo_de_barras(setor: str, valor: float) -> str:
    """44 dígitos de um boleto de arrecadação (valor em reais, módulo 10), com convênio inventado."""
    corpo = ("8" + setor + "6" + f"{round(valor * 100):011d}" + "0123" + "20261130" + "0004471902" + "0" * 7)[:43]
    return corpo[:3] + str(mod10(corpo)) + corpo[3:]


def linha_digitavel(barras: str) -> list[str]:
    return [f"{barras[i:i + 11]}-{mod10(barras[i:i + 11])}" for i in range(0, 44, 11)]


def fonte(tamanho: int, negrito: bool = False) -> ImageFont.FreeTypeFont:
    for nome in (("arialbd.ttf", "DejaVuSans-Bold.ttf") if negrito else ("arial.ttf", "DejaVuSans.ttf")):
        try:
            return ImageFont.truetype(nome, tamanho)
        except OSError:
            continue
    return ImageFont.load_default()


def desenhar_barras(d: ImageDraw.ImageDraw, x: int, y: int, barras: str, altura: int = 110, fino: int = 2, largo: int = 5) -> None:
    """Código de barras no padrão Intercalado 2 de 5 (o dos boletos): cada par de dígitos vira 5 barras e 5 espaços."""
    larguras = [fino, fino, fino, fino]  # início: barra, espaço, barra, espaço
    for i in range(0, len(barras), 2):
        a, b = PADROES[barras[i]], PADROES[barras[i + 1]]
        for k in range(5):
            larguras += [largo if a[k] == "W" else fino, largo if b[k] == "W" else fino]
    larguras += [largo, fino, fino]  # fim
    for i, w in enumerate(larguras):
        if i % 2 == 0:
            d.rectangle((x, y, x + w - 1, y + altura), fill="black")
        x += w


def fatura(barras: str = "", codigo_pix: str = "") -> Image.Image:
    L, A = 1080, (2130 if codigo_pix else 1960)  # a versão com QR Code precisa de mais altura
    img = Image.new("RGB", (L, A), "white")
    d = ImageDraw.Draw(img)
    # cabeçalho
    d.rectangle((0, 0, L, 150), fill=VERDE)
    d.ellipse((48, 40, 118, 110), fill="white")
    d.polygon([(88, 48), (66, 82), (82, 82), (76, 104), (100, 68), (84, 68)], fill=VERDE)
    d.text((140, 38), "Energia Sul", font=fonte(46, True), fill="white")
    d.text((142, 94), "Distribuidora de Energia S.A.", font=fonte(22), fill="#D8F0E6")
    d.text((L - 48, 46), "Fatura de energia elétrica", font=fonte(26, True), fill="white", anchor="ra")
    d.text((L - 48, 86), "2ª via · Novembro/2026", font=fonte(22), fill="#D8F0E6", anchor="ra")

    # cliente
    y = 190
    d.text((48, y), "CLIENTE", font=fonte(18, True), fill=CINZA)
    d.text((48, y + 28), "MARIA APARECIDA DE SOUZA", font=fonte(28, True), fill=ESCURO)
    d.text((48, y + 66), "Rua das Acácias, 120 · Jardim Primavera", font=fonte(23), fill=ESCURO)
    d.text((48, y + 96), "Vila Nova · SP", font=fonte(23), fill=ESCURO)
    d.text((48, y + 132), "CPF ***.456.789-**", font=fonte(21), fill=CINZA)
    d.text((L - 48, y), "Nº DA INSTALAÇÃO", font=fonte(18, True), fill=CINZA, anchor="ra")
    d.text((L - 48, y + 28), "4471902", font=fonte(28, True), fill=ESCURO, anchor="ra")
    d.text((L - 48, y + 76), "CLASSE", font=fonte(18, True), fill=CINZA, anchor="ra")
    d.text((L - 48, y + 104), "Residencial monofásico", font=fonte(22), fill=ESCURO, anchor="ra")

    # destaque: vencimento e total
    y = 380
    d.rounded_rectangle((48, y, L - 48, y + 190), radius=22, fill=CLARO, outline=LINHA, width=2)
    d.text((80, y + 30), "Vencimento", font=fonte(22, True), fill=CINZA)
    d.text((80, y + 66), VENCIMENTO, font=fonte(52, True), fill=ESCURO)
    d.text((80, y + 138), "Mês de referência: 11/26", font=fonte(21), fill=CINZA)
    d.line((L // 2, y + 26, L // 2, y + 164), fill=LINHA, width=2)
    d.text((L // 2 + 40, y + 30), "Total a pagar", font=fonte(22, True), fill=CINZA)
    d.text((L // 2 + 40, y + 66), "R$ " + f"{VALOR:,.2f}".replace(",", "X").replace(".", ",").replace("X", "."), font=fonte(52, True), fill=VERDE)
    d.text((L // 2 + 40, y + 138), "Evite o corte: pague até o vencimento", font=fonte(21), fill=CINZA)

    # consumo
    y = 610
    d.text((48, y), "CONSUMO DO MÊS", font=fonte(18, True), fill=CINZA)
    for i, (rot, val) in enumerate((("Leitura anterior (24 out)", "18.412"), ("Leitura atual (24 nov)", "18.586"),
                                    ("Consumo", "174 kWh"), ("Dias de consumo", "31"))):
        x = 48 + i * 248
        d.text((x, y + 34), rot, font=fonte(19), fill=CINZA)
        d.text((x, y + 62), val, font=fonte(30, True), fill=ESCURO)
    base = y + 250
    d.line((48, base, L - 48, base), fill=LINHA, width=2)
    for i, (mes, kwh) in enumerate((("jun", 148), ("jul", 162), ("ago", 155), ("set", 139), ("out", 168), ("nov", 174))):
        x = 110 + i * 160
        alt = int(kwh * 0.62)
        d.rounded_rectangle((x, base - alt, x + 70, base), radius=8, fill=VERDE if mes == "nov" else "#A9CFC0")
        d.text((x + 35, base - alt - 8), str(kwh), font=fonte(18, True), fill=ESCURO, anchor="mb")
        d.text((x + 35, base + 10), mes, font=fonte(19), fill=CINZA, anchor="ma")

    # itens
    y = 920
    d.text((48, y), "DESCRIÇÃO DA FATURA", font=fonte(18, True), fill=CINZA)
    itens = (("Energia elétrica · 174 kWh", "121,34"), ("Bandeira tarifária verde", "0,00"),
             ("Contribuição de iluminação pública", "14,80"), ("Tributos (ICMS, PIS e Cofins)", "12,76"))
    for i, (rot, val) in enumerate(itens):
        yy = y + 40 + i * 50
        d.text((48, yy), rot, font=fonte(23), fill=ESCURO)
        d.text((L - 48, yy), val, font=fonte(23), fill=ESCURO, anchor="ra")
        d.line((48, yy + 38, L - 48, yy + 38), fill=LINHA, width=1)
    yy = y + 40 + len(itens) * 50 + 8
    d.text((48, yy), "Total", font=fonte(26, True), fill=ESCURO)
    d.text((L - 48, yy), "148,90", font=fonte(26, True), fill=ESCURO, anchor="ra")

    # aviso de corte
    y = 1240
    d.rounded_rectangle((48, y, L - 48, y + 120), radius=18, fill="#FFF4E5", outline="#F2C48D", width=2)
    d.text((76, y + 22), "Aviso de débito", font=fonte(24, True), fill="#8A4B00")
    d.text((76, y + 62), "Há fatura em atraso. O fornecimento pode ser suspenso após o vencimento.", font=fonte(21), fill="#8A4B00")

    # ficha de pagamento
    y = 1410
    d.line((48, y, L - 48, y), fill=LINHA, width=2)
    for x in range(48, L - 48, 26):
        d.line((x, y - 22, x + 13, y - 22), fill=CINZA, width=1)
    d.text((48, y + 22), "PAGAMENTO", font=fonte(18, True), fill=CINZA)
    if codigo_pix:
        d.text((48, y + 52), "Pague com Pix", font=fonte(30, True), fill=ESCURO)
        qr = qrcode.QRCode(border=3, box_size=1, error_correction=qrcode.constants.ERROR_CORRECT_M)
        qr.add_data(codigo_pix)
        qr.make(fit=True)
        modulos = qr.modules_count + 6
        qr.box_size = max(4, 400 // modulos)  # cada quadradinho com um número inteiro de pixels, sem borrar
        figura = qr.make_image(fill_color="black", back_color="white").convert("RGB")
        lado = figura.size[0]
        d.rounded_rectangle((48, y + 104, 48 + lado + 24, y + 104 + lado + 24), radius=18, outline=LINHA, width=2)
        img.paste(figura, (60, y + 116))
        x = 60 + lado + 44
        for n, (titulo, texto) in enumerate((("1", "Abra o app do seu banco"), ("2", "Escolha pagar com Pix QR Code"), ("3", "Aponte a câmera para o código"))):
            yy = y + 124 + n * 72
            d.ellipse((x, yy, x + 44, yy + 44), fill=VERDE)
            d.text((x + 22, yy + 22), titulo, font=fonte(22, True), fill="white", anchor="mm")
            d.text((x + 62, yy + 8), texto, font=fonte(24), fill=ESCURO)
        d.text((x, y + 350), "Pix copia e cola", font=fonte(19, True), fill=CINZA)
        d.rounded_rectangle((x, y + 380, L - 48, y + 440), radius=12, fill=CLARO, outline=LINHA, width=1)
        d.text((x + 18, y + 396), codigo_pix[:20] + "…", font=fonte(21), fill=ESCURO)
        d.text((48, y + 116 + lado + 44), "O pagamento por Pix é confirmado na hora.", font=fonte(21), fill=CINZA)
    else:
        d.text((48, y + 52), "Código para pagamento", font=fonte(23, True), fill=ESCURO)
        blocos = linha_digitavel(barras)
        d.text((48, y + 96), "  ".join(blocos[:2]), font=fonte(34, True), fill=ESCURO)
        d.text((48, y + 146), "  ".join(blocos[2:]), font=fonte(34, True), fill=ESCURO)
        desenhar_barras(d, 48, y + 218, barras)
        d.text((48, y + 350), "Pague em bancos, lotéricas ou no app do seu banco.", font=fonte(21), fill=CINZA)

    # rodapé
    d.rectangle((0, A - 120, L, A), fill=CLARO)
    d.text((48, A - 98), "Energia Sul Distribuidora de Energia S.A. · CNPJ 99.999.998/0001-47", font=fonte(20), fill=CINZA)
    d.text((48, A - 64), "Atendimento 0800 000 0196 · www.energiasul.example", font=fonte(20), fill=CINZA)
    return img


if __name__ == "__main__":
    casos = {
        "conta-energia-sul.png": {"barras": codigo_de_barras("4", 1489.00)},
        "conta-energia-sul-correta.png": {"barras": codigo_de_barras("3", VALOR)},
        # Pix montado à mão: estático, chave de CPF, sem valor (quem paga digita). O nome no código é texto livre.
        "conta-energia-sul-pix.png": {"codigo_pix": pix.montar("00000000191", "ENERGIA SUL", "SAO PAULO")},
        # Pix gerado por sistema: dinâmico, com o endereço da cobrança na instituição e o valor da fatura.
        "conta-energia-sul-pix-correta.png": {"codigo_pix": pix.montar("", "ENERGIA SUL DISTRIBUIDORA", "SAO PAULO", VALOR,
                                                                         url="pix.energiasul.example/qr/v2/4471902112026")},
    }
    for nome, caso in casos.items():
        imagem = fatura(**caso)
        for pasta in (os.path.join(RAIZ, "api", "tests", "amostras"), os.path.join(RAIZ, "public", "exemplos")):
            os.makedirs(pasta, exist_ok=True)
            imagem.save(os.path.join(pasta, nome), optimize=True)
        print(nome, "|", " ".join(linha_digitavel(caso["barras"])) if "barras" in caso else caso["codigo_pix"])
