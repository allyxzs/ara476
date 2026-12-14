#!/usr/bin/env python3
"""Gera assets/print.png e assets/demo.gif (820×460) com PIL.

Os números desenhados vêm da saída real da demo (analisar_csv sobre o
CSV embutido) — nada é digitado à mão aqui além dos rótulos.
Uso: python3 tools/make_assets.py   (requer Pillow, só p/ os assets)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from analista_csv.core import DEMO_CSV, analisar_csv  # noqa: E402
from analista_csv.report import fmt  # noqa: E402

from PIL import Image, ImageDraw, ImageFont  # noqa: E402

RAIZ = Path(__file__).resolve().parents[1]
W, H = 820, 460
PAPEL, GRADE, MARGEM = (253, 246, 221), (185, 207, 224), (217, 106, 95)
TINTA, LAPIS_VERM, MADEIRA = (36, 64, 110), (179, 49, 42), (232, 201, 138)
SEPIA = (90, 74, 42)


def fonte(tamanho, negrito=False, mono=False):
    base = "/usr/share/fonts/truetype/dejavu/"
    nome = ("DejaVuSansMono-Bold.ttf" if negrito else "DejaVuSansMono.ttf") if mono else (
        "DejaVuSerif-Bold.ttf" if negrito else "DejaVuSerif.ttf")
    try:
        return ImageFont.truetype(base + nome, tamanho)
    except OSError:
        return ImageFont.load_default()


def pagina():
    img = Image.new("RGB", (W, H), PAPEL)
    d = ImageDraw.Draw(img)
    for x in range(0, W, 20):
        d.line([(x, 0), (x, H)], fill=GRADE)
    for y in range(0, H, 20):
        d.line([(0, y), (W, y)], fill=GRADE)
    d.line([(84, 0), (84, H)], fill=MARGEM, width=2)
    for cy in (90, 230, 370):
        d.ellipse([29, cy - 13, 55, cy + 13], fill=(233, 223, 196), outline=(201, 185, 138))
    # régua de madeira no topo
    d.rectangle([84, 12, 800, 46], fill=MADEIRA, outline=(185, 141, 79), width=2)
    for i in range(0, 701, 20):
        comp = 16 if i % 100 == 0 else 8
        d.line([(100 + i, 12), (100 + i, 12 + comp)], fill=(122, 90, 46), width=2)
        if i and i % 100 == 0:
            d.text((100 + i, 30), str(i // 100), font=fonte(11, mono=True),
                   fill=(122, 90, 46), anchor="ma")
    # lápis na diagonal, canto inferior direito
    d.polygon([(648, 428), (770, 352), (782, 372), (662, 448)], fill=(224, 163, 46),
              outline=(156, 111, 20))
    d.polygon([(770, 352), (798, 340), (782, 372)], fill=(240, 217, 168),
              outline=(156, 111, 20))
    d.polygon([(790, 344), (798, 340), (790, 354)], fill=(51, 51, 51))
    d.polygon([(648, 428), (662, 448), (640, 444), (628, 426)], fill=MARGEM,
              outline=(156, 111, 20))
    return img, d


def cabecalho(d, subtitulo):
    d.text((110, 58), "ARA 476 · Analista CSV", font=fonte(30, negrito=True), fill=TINTA)
    d.text((110, 96), subtitulo, font=fonte(16), fill=SEPIA)


def quadro_csv(r):
    img, d = pagina()
    cabecalho(d, "o lançamento: papelaria.csv chega ao livro")
    y = 140
    for linha in DEMO_CSV.strip().splitlines():
        cor = LAPIS_VERM if "1000" in linha else TINTA
        d.text((110, y), linha, font=fonte(17, mono=True), fill=cor)
        y += 26
    d.text((560, 392), "1000 réguas? conferir!", font=fonte(17), fill=LAPIS_VERM)
    return img


def quadro_perfil(r):
    img, d = pagina()
    cabecalho(d, f"{r['linhas']} linhas · {r['colunas']} colunas · {r['nulos']} nulo · "
                 f"{r['linhas_duplicadas']} duplicada · {r['outliers_total']} outliers")
    y = 142
    for c in r["perfil"]:
        e = c.get("estatisticas")
        detalhe = (f"min {fmt(e['min'])}  mediana {fmt(e['mediana'])}  max {fmt(e['max'])}"
                   f"  média {fmt(e['media'])}" if e else
                   f"top: {c['top'][0]['valor']}×{c['top'][0]['vezes']}")
        d.text((110, y), f"{c['nome']:<14}[{c['tipo']}]", font=fonte(17, mono=True), fill=TINTA)
        d.text((110, y + 24), f"    distintos {c['distintos']} · nulos {c['nulos']} · {detalhe}",
               font=fonte(15, mono=True), fill=SEPIA)
        y += 58
    return img


def quadro_conferencia(r):
    img, d = pagina()
    cabecalho(d, "a conferência a lápis vermelho")
    y = 150
    for c in r["perfil"]:
        for o in c.get("outliers", []):
            d.text((110, y), f"! outlier: {c['nome']} linha {o['linha']} = {fmt(o['valor'])}",
                   font=fonte(19, mono=True), fill=LAPIS_VERM)
            y += 34
    for g in r["grupos_duplicados"]:
        d.text((110, y), f"duplicada: linhas {', '.join(map(str, g['linhas']))} — "
                         f"{' | '.join(g['valores'])}",
               font=fonte(16, mono=True), fill=LAPIS_VERM)
        y += 40
    d.text((110, y + 6), "correlação de Pearson", font=fonte(19, negrito=True), fill=TINTA)
    y += 42
    for c in r["correlacoes"]:
        d.text((110, y), f"{c['a']} × {c['b']}", font=fonte(16, mono=True), fill=TINTA)
        largura = int(abs(c["r"]) * 300)
        d.rectangle([400, y + 2, 400 + largura, y + 18], fill=(127, 168, 201), outline=TINTA)
        d.text((408 + largura, y), f"r={fmt(round(c['r'], 4))}",
               font=fonte(16, mono=True), fill=SEPIA)
        y += 32
    d.text((110, 420), "tudo calculado nesta máquina — 127.0.0.1:4760",
           font=fonte(15), fill=SEPIA)
    return img


def main():
    r = analisar_csv(DEMO_CSV, nome="exemplo embutido (papelaria)")
    quadros = [quadro_csv(r), quadro_perfil(r), quadro_conferencia(r)]
    (RAIZ / "assets").mkdir(exist_ok=True)
    quadros[1].save(RAIZ / "assets" / "print.png")
    quadros[0].save(RAIZ / "assets" / "demo.gif", save_all=True,
                    append_images=quadros[1:], duration=[1400, 1800, 2000], loop=0)
    print(f"assets gerados: print.png e demo.gif ({W}×{H}, {len(quadros)} quadros) "
          f"— demo real: {r['linhas']} linhas, {r['nulos']} nulo, "
          f"{r['outliers_total']} outliers")


if __name__ == "__main__":
    main()
