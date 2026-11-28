"""Gera os SVGs da marca JRND (símbolo e logotipo) a partir de parâmetros, para iterar visualmente."""
import math
import sys
from pathlib import Path

VIOLETA, OFFWHITE = "#7C41F5", "#F8F3F0"


def rot(p, ang):
    a = math.radians(ang)
    x, y = p
    return (x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a))


def petala(R=46, g=3.2, k=0.30, sag=0.10, ang=0):
    """Pétala do quadrante superior direito (em torno de 0,0), girada por 'ang'.
    A: ponta interna de cima (junto ao vão vertical), C: canto externo, B: ponta interna da direita.
    Borda A→C com leve 'barriga' (sag) para dar o giro de catavento; A↔B côncava (a estrela)."""
    A, B, C = (g, -R), (R, -g), (R, -R)
    r = R * 0.30  # arredondamento do canto externo
    c1 = (R - r, -R)  # antes do canto, na borda de cima
    c2 = (R, -R + r)  # depois do canto, na borda da direita
    # borda superior A -> c1 com barriga para baixo (catavento)
    s1 = (g + (R - g) * 0.35, -R + R * sag)
    s2 = (g + (R - g) * 0.70, -R + R * sag * 0.6)
    # curva côncava B -> A (estrela): controles perto do centro
    q1 = (R * k, -g - R * 0.02)
    q2 = (g + R * 0.02, -R * k)
    P = lambda p: "{:.2f},{:.2f}".format(*rot(p, ang))
    return (f"M{P(A)} C{P(s1)} {P(s2)} {P(c1)} Q{P(C)} {P(c2)} L{P(B)} "
            f"C{P(q1)} {P(q2)} {P(A)} Z")


# Pétalas traçadas sobre a referência (coordenadas da área 750x660 ampliada do símbolo)
PETALAS = [
    # superior esquerda
    "M398,62 Q398,40 375,40 L215,40 Q190,40 178,65 L85,308 C250,300 385,225 398,62 Z",
    # superior direita (borda de cima com barriga: efeito catavento)
    "M430,74 C445,122 540,142 655,158 Q692,165 694,200 L688,295 Q686,322 662,326 C520,322 430,262 430,74 Z",
    # inferior esquerda (borda de baixo com barriga)
    "M72,342 C250,350 328,460 328,590 C262,522 122,507 62,485 Q42,478 45,455 L62,365 Q66,343 72,342 Z",
    # inferior direita
    "M655,355 L572,595 Q562,620 535,620 L370,618 Q356,617 358,600 C380,452 500,360 655,355 Z",
]
VIEW_SIMBOLO = (30, 25, 680, 610)


def simbolo(cor=VIOLETA, caixa=100):
    """Símbolo encaixado numa caixa quadrada caixa x caixa."""
    x0, y0, w, h = VIEW_SIMBOLO
    esc = caixa / max(w, h)
    dx, dy = (caixa - w * esc) / 2, (caixa - h * esc) / 2
    return (f'<g transform="translate({dx:.2f} {dy:.2f}) scale({esc:.5f}) translate({-x0} {-y0})">'
            f'<path fill="{cor}" d="{" ".join(PETALAS)}"/></g>')


def logotipo(cor=OFFWHITE, s=22):
    """Letras JRND traçadas com linhas grossas (altura 100). Retorna (svg, largura)."""
    h = s / 2
    J, R, N, D, ESP = 62, 84, 86, 98, 18
    rb = (100 - s) / 2 - 6  # raio da barriga do R
    letras = [
        # J: haste à direita, curva larga embaixo indo para a esquerda
        (J, f"M{J-h},0 V{100-h-30} Q{J-h},{100-h} {J-h-30},{100-h} H0"),
        # R: haste, barriga e perna diagonal
        (R, f"M{h},100 V{h+14} Q{h},{h} {h+14},{h} H{R-h-rb} A{rb},{rb} 0 0 1 {R-h-rb},{h+2*rb} H{h} "
            f"M{R-h-rb-6},{h+2*rb} L{R-2},100"),
        # N: haste, diagonal e haste
        (N, f"M{h},100 V{h+10} Q{h},{h} {h+10},{h+8} L{N-h},{100-h-2} M{N-h},100 V0"),
        # D sem haste: barra de cima, arco, barra de baixo
        (D, f"M0,{h} H{D-h-(50-h)} A{50-h},{50-h} 0 0 1 {D-h-(50-h)},{100-h} H0"),
    ]
    x, partes = 0, []
    for larg, d in letras:
        partes.append(f'<path transform="translate({x} 0)" d="{d}" fill="none" stroke="{cor}" '
                      f'stroke-width="{s}" stroke-linejoin="round"/>')
        x += larg + ESP
    total = x - ESP
    # recorta na altura das letras (a perna do R e a diagonal do N não passam da linha de base)
    clip = f'<clipPath id="jrnd-clip"><rect x="-1" y="0" width="{total + 2}" height="100"/></clipPath>'
    return f'<defs>{clip}</defs><g clip-path="url(#jrnd-clip)">{"".join(partes)}</g>', total


def svg(conteudo, w, h, fundo=None):
    bg = f'<rect width="{w}" height="{h}" fill="{fundo}"/>' if fundo else ""
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}">{bg}{conteudo}</svg>'


if __name__ == "__main__" and "--projeto" not in sys.argv:
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    (out / "simbolo.svg").write_text(svg(simbolo(), 100, 100), encoding="utf-8")
    word, lw = logotipo()
    (out / "logotipo.svg").write_text(svg(word, lw, 100), encoding="utf-8")
    # lockup horizontal: símbolo + logotipo (como no topo da referência)
    lock = f'{simbolo(caixa=150)}<g transform="translate(180 25)">{word}</g>'
    (out / "lockup.svg").write_text(svg(lock, 180 + lw + 10, 150, "#0E0719"), encoding="utf-8")
    print("ok", lw)


def gerar_projeto(raiz: Path) -> None:
    """Gera os arquivos da marca usados pelo site em public/brand e o HTML dos ícones."""
    brand = raiz / "public" / "brand"
    brand.mkdir(parents=True, exist_ok=True)
    (brand / "jrnd-simbolo.svg").write_text(svg(simbolo(), 100, 100), encoding="utf-8")
    word, lw = logotipo()
    (brand / "jrnd-logotipo.svg").write_text(svg(word, lw, 100), encoding="utf-8")
    lock = f'{simbolo(caixa=100)}<g transform="translate(122 14) scale(.72)">{word}</g>'
    (brand / "jrnd-lockup.svg").write_text(svg(lock, 122 + round(lw * .72) + 4, 100), encoding="utf-8")
    # favicon: símbolo sobre quadrado escuro arredondado (igual ao ícone de app da referência)
    fav = f'<rect width="100" height="100" rx="22" fill="#140A23"/><g transform="translate(18 18) scale(.64)">{simbolo()}</g>'
    (raiz / "public" / "favicon.svg").write_text(svg(fav, 100, 100), encoding="utf-8")
    # ícone PWA (maskable: fundo cheio, símbolo dentro da zona segura de 60%)
    icone = f'<rect width="100" height="100" fill="#140A23"/><g transform="translate(20 20) scale(.6)">{simbolo()}</g>'
    (raiz / "docs" / "identidade-visual" / "icone.svg").write_text(svg(icone, 100, 100), encoding="utf-8")
    print("marca gerada em", brand)


if __name__ == "__main__" and len(sys.argv) > 2 and sys.argv[2] == "--projeto":
    gerar_projeto(Path(sys.argv[1]))
