"""Gera as massas de teste do farol antigolpe: oito prints de cobrança, um por cenário.

Nada aqui é de verdade: a "Energia Sul" não existe, os CPFs e CNPJs são de teste e os códigos foram
montados para o teste (não existem em banco nenhum). Uso: python api/tests/gerar_massas.py

Cada imagem vai para public/exemplos/massas/ e tem, em MASSAS, o tipo de cobrança a escolher e o
resultado esperado.
"""
import os
import sys
from datetime import date

import qrcode
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import pix  # noqa: E402
from boleto import BASE_NOVA, mod10, mod11_bancario  # noqa: E402
from gerar_print import fonte  # noqa: E402

DESTINO = os.path.join(os.path.dirname(__file__), "..", "..", "public", "exemplos", "massas")
CPF, CNPJ = "52998224725", "11222333000181"  # números de teste, com dígitos válidos


def arrecadacao(setor: str, valor: float, convenio: str = "0789") -> str:
    corpo = ("8" + setor + "6" + f"{round(valor * 100):011d}" + convenio + "20261130" + "0" * 17)[:43]
    return corpo[:3] + str(mod10(corpo)) + corpo[3:]


def bancario(valor: float, banco: str = "341", livre: str = "1090000098765432109876543", vencimento: date = date(2026, 11, 30)) -> str:
    fator = (vencimento - BASE_NOVA).days  # por padrão, o vencimento escrito nas mensagens: 30/11/2026
    corpo = banco + "9" + f"{fator:04d}" + f"{round(valor * 100):010d}" + livre
    return corpo[:4] + str(mod11_bancario(corpo)) + corpo[4:]


def em_blocos(barras: str) -> list[str]:
    b = [barras[i:i + 11] for i in range(0, 44, 11)]
    return [" ".join(b[:2]), " ".join(b[2:])]


AVISO = [("Sua fatura está em atraso.", 28, False), ("Valor: R$ 148,90", 28, False), ("Vencimento: 30/11/2026", 28, False),
         ("Pague hoje para evitar o corte.", 28, False), ("", 14, False)]
BOLETO_BANCO = bancario(1489.00)
# (arquivo, título, linhas da mensagem, código do boleto ou None, código Pix ou None, tipo a escolher, resultado esperado)
MASSAS = [
    ("massa-1-pix-cpf-sem-valor.png", "Energia Sul", AVISO, None, pix.montar(CPF, "ENERGIA SUL", "SAO PAULO"), "Luz", "Sinais de golpe"),
    ("massa-2-pix-dinamico-cnpj.png", "Energia Sul", AVISO, None, pix.montar(CNPJ, "ENERGIA SUL SA", "SAO PAULO", 148.90, dinamico=True), "Luz", "Não foi possível verificar"),
    ("massa-3-pix-servico-mesma-chave.png", "João Pinturas", [("Orçamento aprovado. Obrigado!", 28, False), ("Valor: R$ 120,00", 28, False), ("", 14, False)],
     None, pix.montar(CPF, "JOAO PINTURAS", "SAO PAULO", 120.00), "Serviço avulso ou profissional", "Não foi possível verificar (com alerta depois da massa 1)"),
    ("massa-4-boleto-energia-confere.png", "Energia Sul", AVISO, arrecadacao("3", 148.90), None, "Luz", "Sem sinais de golpe"),
    ("massa-5-boleto-outro-setor-valor-maior.png", "Energia Sul", AVISO, arrecadacao("4", 1489.00), None, "Luz", "Sinais de golpe"),
    ("massa-6-conta-de-luz-em-boleto-de-banco.png", "Energia Sul", AVISO, BOLETO_BANCO, None, "Luz", "Sinais de golpe"),
    ("massa-7-compra-no-mesmo-boleto-de-banco.png", "Loja Horizonte", [("Seu pedido foi aprovado.", 28, False), ("Valor: R$ 1.489,00", 28, False), ("Vencimento: 30/11/2026", 28, False), ("", 14, False)],
     BOLETO_BANCO, None, "Compra online ou em loja", "Não foi possível verificar (com alerta depois da massa 6)"),
    ("massa-8-boleto-sem-valor-escrito.png", "Energia Sul", [("Segue o código da sua fatura.", 28, False), ("", 14, False)],
     arrecadacao("3", 148.90, convenio="0456"), None, "Luz", "Não foi possível verificar"),
]


def desenhar(titulo: str, linhas: list, boleto: str | None, codigo_pix: str | None) -> Image.Image:
    corpo = [(titulo, 40, True), ("", 14, False)] + list(linhas)
    if boleto:
        corpo += [("Código do boleto:", 26, True)] + [(b, 30, False) for b in em_blocos(boleto)]
    if codigo_pix:
        corpo += [("Pague com o QR Code do Pix:", 26, True)]
    altura = 160 + sum(t + 16 for _, t, _ in corpo) + (600 if codigo_pix else 40)
    img = Image.new("RGB", (900, altura), "#ECE5DD")
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((40, 60, 860, altura - 60), radius=28, fill="white")
    y = 100
    for texto, tamanho, negrito in corpo:
        if texto:
            d.text((80, y), texto, font=fonte(tamanho, negrito), fill="#111111")
        y += tamanho + 16
    if codigo_pix:
        qr = qrcode.QRCode(border=3, box_size=9, error_correction=qrcode.constants.ERROR_CORRECT_M)
        qr.add_data(codigo_pix)
        qr.make(fit=True)
        figura = qr.make_image(fill_color="black", back_color="white").convert("RGB")
        lado = figura.width * max(1, 520 // figura.width)  # módulos com número inteiro de pixels
        img.paste(figura.resize((lado, lado), Image.NEAREST), ((900 - lado) // 2, y + 10))
    return img


if __name__ == "__main__":
    os.makedirs(DESTINO, exist_ok=True)
    for arquivo, titulo, linhas, boleto, codigo_pix, tipo, esperado in MASSAS:
        desenhar(titulo, linhas, boleto, codigo_pix).save(os.path.join(DESTINO, arquivo), optimize=True)
        print(f"{arquivo} | tipo: {tipo} | esperado: {esperado}")
