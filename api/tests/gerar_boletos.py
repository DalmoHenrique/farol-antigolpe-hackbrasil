"""Gera boletos FICTÍCIOS (PNG e PDF) para testar a análise. Nenhum é pagável."""
from __future__ import annotations

import sys
from datetime import date
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from boleto import BASE_NOVA, mod10, mod11_bancario  # noqa: E402

SAIDA = Path(__file__).parent / "amostras"
FONTE = "C:/Windows/Fonts/arial.ttf"
FONTE_B = "C:/Windows/Fonts/arialbd.ttf"


def montar_linha(banco: str, valor: float, venc: date, livre: str) -> str:
    fator = f"{(venc - BASE_NOVA).days:04d}"
    val = f"{round(valor * 100):010d}"
    sem_dv = banco + "9" + fator + val + livre
    barras = sem_dv[:4] + str(mod11_bancario(sem_dv)) + sem_dv[4:]
    c1 = barras[0:4] + barras[19:24]
    c2 = barras[24:34]
    c3 = barras[34:44]
    return (c1 + str(mod10(c1)) + c2 + str(mod10(c2)) + c3 + str(mod10(c3))
            + barras[4] + barras[5:19])


ITF = {"0": "nnwwn", "1": "wnnnw", "2": "nwnnw", "3": "wwnnn", "4": "nnwnw",
       "5": "wnwnn", "6": "nwwnn", "7": "nnnww", "8": "wnnwn", "9": "nwnwn"}


def desenhar_itf(d: ImageDraw.ImageDraw, codigo: str, x: int, y: int, altura: int, n: int = 3, w: int = 8) -> None:
    """Interleaved 2 of 5 (padrão dos boletos): pares de dígitos, barras e espaços intercalados."""
    modulos = "nnnn"  # start: barra, espaço, barra, espaço estreitos
    for i in range(0, len(codigo), 2):
        a, b = ITF[codigo[i]], ITF[codigo[i + 1]]
        modulos += "".join(a[k] + b[k] for k in range(5))
    modulos += "wnn"  # stop
    barra = True
    for m in modulos:
        largura = w if m == "w" else n
        if barra:
            d.rectangle([x, y, x + largura - 1, y + altura], fill="black")
        x += largura
        barra = not barra


def linha_para_barras(l: str) -> str:
    return l[0:4] + l[32] + l[33:47] + l[4:9] + l[10:20] + l[21:31]


def formatar_linha(l: str) -> str:
    return f"{l[0:5]}.{l[5:10]} {l[10:15]}.{l[15:21]} {l[21:26]}.{l[26:32]} {l[32]} {l[33:47]}"


def desenhar(caminho_base: str, banco_nome: str, banco_cod: str, linha: str,
             beneficiario: str, cnpj: str, valor: str, venc: str, barras: str | None = None) -> None:
    barras = barras or linha_para_barras(linha)
    img = Image.new("RGB", (1400, 800), "white")
    d = ImageDraw.Draw(img)
    f, fb, fg = ImageFont.truetype(FONTE, 26), ImageFont.truetype(FONTE_B, 30), ImageFont.truetype(FONTE_B, 22)
    d.text((40, 40), banco_nome, font=fb, fill="black")
    d.line([(360, 30), (360, 90)], fill="black", width=3)
    d.text((380, 40), banco_cod, font=fb, fill="black")
    d.line([(520, 30), (520, 90)], fill="black", width=3)
    d.text((540, 44), formatar_linha(linha), font=f, fill="black")
    d.line([(30, 100), (1370, 100)], fill="black", width=3)
    campos = [
        ("Local de pagamento", "Pagável em qualquer banco até o vencimento"),
        ("Beneficiário", beneficiario),
        ("CNPJ do beneficiário", cnpj),
        ("Pagador", "CLIENTE EXEMPLO (FICTÍCIO)"),
        ("Vencimento", venc),
        ("(=) Valor do documento", valor),
    ]
    y = 120
    for rotulo, texto in campos:
        d.text((40, y), rotulo, font=fg, fill="#555")
        d.text((40, y + 28), texto, font=f, fill="black")
        d.line([(30, y + 68), (1370, y + 68)], fill="#999", width=1)
        y += 80
    desenhar_itf(d, barras, 60, 620, 120)
    d.text((40, 755), "EXEMPLO FICTÍCIO - NÃO PAGAR", font=fb, fill="#c00")
    img.save(f"{caminho_base}.png")
    img.save(f"{caminho_base}.pdf", "PDF", resolution=150)


def main() -> None:
    SAIDA.mkdir(exist_ok=True)
    venc = date(2026, 11, 30)
    livre = "1234567890123456789012345"

    # 1. Legítimo: banco, valor e CNPJ coerentes
    l1 = montar_linha("237", 159.90, venc, livre)
    desenhar(str(SAIDA / "legitimo"), "Banco Bradesco", "237-2", l1,
             "TELEFONICA BRASIL S.A.", "02.558.157/0001-62", "R$ 159,90", "30/11/2026")

    # 2. Golpe: impresso diz Bradesco, mas o código de barras é de outro banco (260);
    #    o valor do código é diferente do impresso e o CNPJ impresso é inválido.
    l2 = montar_linha("260", 1590.00, venc, livre)
    desenhar(str(SAIDA / "golpe"), "Banco Bradesco", "237-2", l2,
             "TELEFONICA BRASIL S.A.", "12.345.678/0001-00", "R$ 159,90", "30/11/2026")

    # 3. Golpe "silencioso": tudo impresso é legítimo, mas as barras foram trocadas (banco 260)
    desenhar(str(SAIDA / "golpe_barras"), "Banco Bradesco", "237-2", l1,
             "TELEFONICA BRASIL S.A.", "02.558.157/0001-62", "R$ 159,90", "30/11/2026",
             barras=linha_para_barras(l2))

    print("legitimo:", l1)
    print("golpe:   ", l2)


if __name__ == "__main__":
    main()
