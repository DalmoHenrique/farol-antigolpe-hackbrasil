"""Gera prints fictícios em vários formatos de tela, para testar a leitura no aparelho.

O que muda de um para o outro é o jeito como o código aparece: balão de conversa claro ou escuro, SMS,
e-mail, texto sublinhado como link, linha quebrada pelo celular e imagem em baixa resolução.
Nada aqui é de verdade. Uso: python api/tests/gerar_modelos.py  (grava em api/tests/amostras/modelos)
"""
import os
import sys
from datetime import date

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import pix  # noqa: E402
from gerar_massas import arrecadacao, bancario  # noqa: E402

DESTINO = os.path.join(os.path.dirname(__file__), "amostras", "modelos")
PIX_TELEFONE = pix.montar("+5511900001234", "Marina Souza", "Sao Paulo", 100.00, txid="daqr17690692760694")
PIX_ALEATORIA = pix.montar("7d9f0a2b-5c1e-4a3f-9b8d-2e6c4f1a0b3d", "LOJA HORIZONTE LTDA", "CURITIBA", 259.90, txid="PED20261130X77")
PIX_CPF = pix.montar("52998224725", "ENERGIA SUL", "SAO PAULO")


def linha_bancaria(barras: str) -> str:
    """Linha digitável (47 dígitos, com pontos e espaços) a partir do código de barras de um boleto de banco."""
    from boleto import mod10
    c1, c2, c3 = barras[0:4] + barras[19:24], barras[24:34], barras[34:44]
    c1, c2, c3 = c1 + str(mod10(c1)), c2 + str(mod10(c2)), c3 + str(mod10(c3))
    return f"{c1[:5]}.{c1[5:]} {c2[:5]}.{c2[5:]} {c3[:5]}.{c3[5:]} {barras[4]} {barras[5:19]}"


def linha_arrecadacao(barras: str) -> str:
    from boleto import mod10
    return " ".join(f"{barras[i:i + 11]}-{mod10(barras[i:i + 11])}" for i in range(0, 44, 11))


def fonte(tamanho: int, negrito: bool = False, mono: bool = False):
    nomes = ("consola.ttf", "DejaVuSansMono.ttf") if mono else (("segoeuib.ttf", "arialbd.ttf", "DejaVuSans-Bold.ttf") if negrito else ("segoeui.ttf", "arial.ttf", "DejaVuSans.ttf"))
    for nome in nomes:
        try:
            return ImageFont.truetype(nome, tamanho)
        except OSError:
            continue
    return ImageFont.load_default()


def quebrar(d: ImageDraw.ImageDraw, texto: str, f, largura: int, hifen: bool) -> list[str]:
    """Quebra como um celular: por palavra; palavra maior que a linha é cortada no meio (com hífen depois de '-', se pedido)."""
    linhas, atual = [], ""
    for palavra in texto.split(" "):
        tentativa = (atual + " " + palavra).strip()
        if d.textlength(tentativa, font=f) <= largura:
            atual = tentativa
            continue
        if atual:
            linhas.append(atual)
        atual = palavra
        while d.textlength(atual, font=f) > largura:
            corte = max(i for i in range(1, len(atual) + 1) if d.textlength(atual[:i], font=f) <= largura)
            pedaco = atual[:corte]
            if hifen and not pedaco.endswith("-") and corte > 12:
                pedaco = atual[:corte - 1] + "-"  # hífen que o celular acrescenta ao quebrar
                corte -= 1
            linhas.append(pedaco)
            atual = atual[corte:]
    return linhas + ([atual] if atual else [])


TEMAS = {
    "whatsapp-claro": dict(fundo="#EFE7DD", balao="#D9FDD3", texto="#111B21", elo="#027EB5", largura=1080, tam=44),
    "whatsapp-escuro": dict(fundo="#0B141A", balao="#005C4B", texto="#E9EDEF", elo="#53BDEB", largura=1080, tam=44),
    "whatsapp-recebido": dict(fundo="#EFE7DD", balao="#FFFFFF", texto="#111B21", elo="#027EB5", largura=1080, tam=44),
    "sms": dict(fundo="#FFFFFF", balao="#E9E9EB", texto="#000000", elo="#0A60FF", largura=1170, tam=46),
    "email": dict(fundo="#FFFFFF", balao="#FFFFFF", texto="#202124", elo="#202124", largura=1280, tam=30),
}


def conversa(tema: str, mensagem: str, codigo: str, sublinhado: bool = True, hifen: bool = False, mono: bool = False, escala: float = 1.0) -> Image.Image:
    t = TEMAS[tema]
    f, fc = fonte(t["tam"]), fonte(t["tam"], mono=mono)
    rascunho = ImageDraw.Draw(Image.new("RGB", (10, 10)))
    largura_texto = t["largura"] - 220
    linhas = [(l, False) for l in quebrar(rascunho, mensagem, f, largura_texto, False)] + [("", False)] + \
             [(l, True) for l in quebrar(rascunho, codigo, fc, largura_texto, hifen)]
    passo = int(t["tam"] * 1.38)
    altura = 260 + passo * len(linhas) + 300
    img = Image.new("RGB", (t["largura"], altura), t["fundo"])
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, t["largura"], 150), fill="#F6F6F6" if "escuro" not in tema else "#1F2C34")
    d.text((120, 50), "Contato" if tema != "email" else "Cobrança - Caixa de entrada", font=fonte(44, True), fill=t["texto"] if "escuro" in tema else "#111111")
    d.rounded_rectangle((60, 210, t["largura"] - 60, 250 + passo * len(linhas) + 40), radius=36, fill=t["balao"])
    y = 240
    for texto, e_codigo in linhas:
        cor = t["elo"] if e_codigo else t["texto"]
        d.text((110, y), texto, font=fc if e_codigo else f, fill=cor)
        if e_codigo and sublinhado and texto:
            d.line((110, y + t["tam"] + 6, 110 + d.textlength(texto, font=fc), y + t["tam"] + 6), fill=cor, width=3)
        y += passo
    d.text((t["largura"] - 230, y + 4), "18:13", font=fonte(30), fill="#667781")
    if escala != 1.0:
        img = img.resize((round(img.width * escala), round(img.height * escala)), Image.LANCZOS)
    return img


BOLETO_BANCO = bancario(350.00, livre="1090000055544433322211100")
BOLETO_ENERGIA = arrecadacao("3", 148.90, convenio="0321")
BOLETO_APP = bancario(119.99, livre="1090000077788899900011122", vencimento=date(2026, 12, 11))
MODELOS = [
    # (arquivo, imagem, formato esperado)
    ("01-whatsapp-claro-pix-telefone.png", lambda: conversa("whatsapp-claro", "Oi, pode me pagar por pix. São 100 reais", PIX_TELEFONE, hifen=True), "pix"),
    ("02-whatsapp-escuro-pix-telefone.png", lambda: conversa("whatsapp-escuro", "Segue o pix do aluguel, R$ 100,00", PIX_TELEFONE, hifen=True), "pix"),
    ("03-whatsapp-recebido-pix-aleatoria.png", lambda: conversa("whatsapp-recebido", "Loja Horizonte: seu pedido de R$ 259,90 aguarda pagamento.", PIX_ALEATORIA), "pix"),
    ("04-sms-pix-cpf.png", lambda: conversa("sms", "ENERGIA SUL: fatura de R$ 148,90 em atraso. Pague pelo Pix:", PIX_CPF, sublinhado=False), "pix"),
    ("05-whatsapp-claro-pix-baixa-resolucao.png", lambda: conversa("whatsapp-claro", "Pix da rifa, 100 reais", PIX_TELEFONE, hifen=True, escala=0.68), "pix"),
    ("06-email-pix-fonte-fixa.png", lambda: conversa("email", "Prezado cliente, segue o código Pix da sua fatura de R$ 259,90:", PIX_ALEATORIA, sublinhado=False, mono=True), "pix"),
    ("07-whatsapp-claro-boleto-banco.png", lambda: conversa("whatsapp-claro", "Boleto da mensalidade, R$ 350,00, vence 30/11/2026", linha_bancaria(BOLETO_BANCO), sublinhado=False), "boleto"),
    ("08-whatsapp-escuro-boleto-banco.png", lambda: conversa("whatsapp-escuro", "Boleto da mensalidade, R$ 350,00, vence 30/11/2026", linha_bancaria(BOLETO_BANCO)), "boleto"),
    ("09-sms-boleto-energia.png", lambda: conversa("sms", "ENERGIA SUL: fatura de R$ 148,90 vence em 30/11/2026. Linha:", linha_arrecadacao(BOLETO_ENERGIA), sublinhado=False), "boleto"),
    ("10-whatsapp-recebido-boleto-energia-so-digitos.png", lambda: conversa("whatsapp-recebido", "Sua conta de luz de R$ 148,90:", BOLETO_ENERGIA, hifen=True), "boleto"),
    ("11-email-boleto-banco-baixa-resolucao.png", lambda: conversa("email", "Segue a linha digitável do boleto de R$ 350,00:", linha_bancaria(BOLETO_BANCO), sublinhado=False, mono=True, escala=0.75), "boleto"),
    ("12-whatsapp-escuro-pix-aleatoria-baixa-resolucao.png", lambda: conversa("whatsapp-escuro", "Pagamento do pedido, R$ 259,90", PIX_ALEATORIA, escala=0.68), "pix"),
    # valor e vencimento escritos de jeitos diferentes
    ("13-aplicativo-fatura-valor-com-ponto.png", lambda: conversa("email", "Sua fatura referente ao mês de Novembro está em ABERTO R$ 119.99 Vencimento: 11/12/2026", linha_bancaria(BOLETO_APP), sublinhado=False), "boleto"),
    ("14-fatura-com-varios-valores.png", lambda: conversa("email", "Consumo R$ 146,55 Multa R$ 2,00 Juros R$ 0,35 Total a pagar R$ 148,90 Vencimento 30/11/2026", linha_arrecadacao(BOLETO_ENERGIA), sublinhado=False), "boleto"),
    ("15-sms-valor-por-extenso-data-por-extenso.png", lambda: conversa("sms", "Mensalidade de 350 reais, vence em 30 de novembro de 2026.", linha_bancaria(BOLETO_BANCO), sublinhado=False), "boleto"),
    ("16-whatsapp-escuro-valor-sem-centavos.png", lambda: conversa("whatsapp-escuro", "Pix do presente: R$ 100", PIX_TELEFONE, hifen=True), "pix"),
]

if __name__ == "__main__":
    os.makedirs(DESTINO, exist_ok=True)
    for arquivo, montar, formato in MODELOS:
        montar().save(os.path.join(DESTINO, arquivo), optimize=True)
        print(arquivo, "|", formato)
