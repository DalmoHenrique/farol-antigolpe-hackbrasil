"""Leitura determinística (sem IA): código de barras ITF e texto embutido do PDF."""
from __future__ import annotations

import io
import re

import pypdfium2 as pdfium
import zxingcpp
from PIL import Image, ImageOps

from boleto import so_digitos

MAX_PAGINAS = 3

# Linha bancária (47) com ou sem pontuação, e de arrecadação (48: 4 blocos de 11+1)
RE_LINHA_BANCARIA = re.compile(r"\d{5}\.?\d{5}\s*\d{5}\.?\d{6}\s*\d{5}\.?\d{6}\s*\d\s*\d{14}")
RE_LINHA_ARRECADACAO = re.compile(r"8\d{10}[\s-]*\d[\s]*\d{11}[\s-]*\d[\s]*\d{11}[\s-]*\d[\s]*\d{11}[\s-]*\d")


def _imagens(conteudo: bytes, mime: str) -> list[Image.Image]:
    if mime == "application/pdf":
        pdf = pdfium.PdfDocument(conteudo)
        try:
            return [pdf[i].render(scale=3).to_pil() for i in range(min(len(pdf), MAX_PAGINAS))]
        finally:
            pdf.close()
    try:
        img = Image.open(io.BytesIO(conteudo))
        return [ImageOps.exif_transpose(img).convert("RGB")]
    except Exception:  # noqa: BLE001 - HEIC e afins: fica só com a IA
        return []


def ler_codigos_barras(conteudo: bytes, mime: str) -> list[str]:
    """Códigos de barras de boleto (ITF, 44 dígitos) encontrados no documento."""
    achados: list[str] = []
    for img in _imagens(conteudo, mime):
        for variante in (img, img.rotate(90, expand=True)):
            for r in zxingcpp.read_barcodes(variante, formats=zxingcpp.BarcodeFormat.ITF):
                d = so_digitos(r.text)
                if len(d) == 44 and d not in achados:
                    achados.append(d)
            if achados:
                break
    return achados


def ler_linhas_texto_pdf(conteudo: bytes) -> list[str]:
    """Linhas digitáveis presentes na camada de texto do PDF (PDFs gerados por bancos)."""
    pdf = pdfium.PdfDocument(conteudo)
    try:
        texto = " ".join(pdf[i].get_textpage().get_text_range() for i in range(min(len(pdf), MAX_PAGINAS)))
    finally:
        pdf.close()
    linhas: list[str] = []
    for rx in (RE_LINHA_BANCARIA, RE_LINHA_ARRECADACAO):
        for m in rx.finditer(texto):
            d = so_digitos(m.group())
            if d not in linhas:
                linhas.append(d)
    return linhas


def ler_qr(conteudo: bytes, mime: str) -> list[str]:
    """Textos dos QR Codes do documento (ex.: Pix copia e cola). Usado só no plano B, com consentimento."""
    achados: list[str] = []
    for img in _imagens(conteudo, mime):
        for r in zxingcpp.read_barcodes(img, formats=zxingcpp.BarcodeFormat.QRCode):
            if r.text and r.text not in achados:
                achados.append(r.text)
    return achados
