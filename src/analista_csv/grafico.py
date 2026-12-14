"""assets/grafico.svg desenhado pelo próprio código (determinístico).

Página de livro-caixa: papel quadriculado, margem vermelha, régua no
topo, histograma da primeira coluna numérica riscado a lápis azul e
anotação a lápis vermelho dos outliers. Sem fontes externas.
"""
from __future__ import annotations

import html

from .core import DEMO_CSV, analisar_csv, histograma
from .report import fmt


def _primeira_numerica(r: dict):
    for c in r["perfil"]:
        if "estatisticas" in c:
            return c
    return None


def grafico_svg(resultado: dict | None = None, numeros: list[float] | None = None) -> str:
    r = resultado or analisar_csv(DEMO_CSV, nome="exemplo embutido (papelaria)")
    coluna = _primeira_numerica(r)
    if numeros is None:
        # reconstrói os números da coluna a partir do CSV da demo só
        # quando nenhum dado foi passado (caminho do `grafico` padrão)
        numeros = []
        if coluna is not None:
            from .core import _numero, eh_nulo
            import csv as _csv
            import io as _io
            linhas = list(_csv.reader(_io.StringIO(DEMO_CSV)))
            idx = linhas[0].index(coluna["nome"])
            numeros = [_numero(l[idx]) for l in linhas[1:] if not eh_nulo(l[idx])]
    faixas = histograma([x for x in numeros if x is not None], faixas=8) if numeros else []
    nome_col = coluna["nome"] if coluna else "—"
    maior = max((f["vezes"] for f in faixas), default=1) or 1

    W, H = 820, 460
    x0, y0, largura, altura = 110, 110, 620, 250  # área do gráfico
    partes = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" '
        f'viewBox="0 0 {W} {H}" role="img" aria-label="Histograma de {html.escape(nome_col)}">',
        "<defs>"
        '<pattern id="quadricula" width="20" height="20" patternUnits="userSpaceOnUse">'
        '<path d="M20 0H0V20" fill="none" stroke="#b9cfe0" stroke-width="0.7"/></pattern>'
        "</defs>",
        f'<rect width="{W}" height="{H}" fill="#fdf6dd"/>',
        f'<rect width="{W}" height="{H}" fill="url(#quadricula)"/>',
        # margem vermelha do livro-caixa e furos do fichário
        f'<line x1="84" y1="0" x2="84" y2="{H}" stroke="#d96a5f" stroke-width="2"/>',
    ]
    for cy in (70, 230, 390):
        partes.append(f'<circle cx="42" cy="{cy}" r="13" fill="#f3e9c8" stroke="#c9b98a"/>')
    # régua de madeira no topo, com marcas a cada 20px e números a cada 100
    partes.append('<rect x="84" y="14" width="700" height="34" fill="#e8c98a" stroke="#b98d4f"/>')
    for i in range(0, 701, 20):
        comp = 16 if i % 100 == 0 else (11 if i % 50 == 0 else 7)
        partes.append(f'<line x1="{84 + i}" y1="14" x2="{84 + i}" y2="{14 + comp}" '
                      f'stroke="#7a5a2e" stroke-width="1.4"/>')
        if i % 100 == 0 and i > 0:
            partes.append(f'<text x="{84 + i}" y="44" font-family="monospace" font-size="11" '
                          f'fill="#7a5a2e" text-anchor="middle">{i // 100}</text>')
    partes.append(
        f'<text x="110" y="84" font-family="Georgia,serif" font-size="25" fill="#24406e">'
        f'ARA 476 · Analista CSV</text>'
        f'<text x="110" y="104" font-family="Georgia,serif" font-size="15" font-style="italic" '
        f'fill="#5a4a2a">histograma de {html.escape(nome_col)} — {r["linhas"]} linhas, '
        f'{r["nulos"]} nulo(s), {r["outliers_total"]} outlier(s)</text>'
    )
    # eixos riscados a lápis
    partes.append(f'<line x1="{x0}" y1="{y0 + altura}" x2="{x0 + largura}" y2="{y0 + altura}" '
                  f'stroke="#24406e" stroke-width="2.4"/>')
    partes.append(f'<line x1="{x0}" y1="{y0}" x2="{x0}" y2="{y0 + altura}" '
                  f'stroke="#24406e" stroke-width="2.4"/>')
    if faixas:
        bw = largura / len(faixas)
        for i, f in enumerate(faixas):
            bh = altura * f["vezes"] / maior
            x = x0 + i * bw + 4
            y = y0 + altura - bh
            partes.append(
                f'<rect x="{x:.1f}" y="{y:.1f}" width="{bw - 8:.1f}" height="{bh:.1f}" '
                f'fill="#7fa8c9" fill-opacity="0.75" stroke="#24406e" stroke-width="1.6"/>'
                f'<text x="{x + (bw - 8) / 2:.1f}" y="{y - 6:.1f}" font-family="monospace" '
                f'font-size="14" fill="#24406e" text-anchor="middle">{f["vezes"]}</text>'
                f'<text x="{x + (bw - 8) / 2:.1f}" y="{y0 + altura + 20}" font-family="monospace" '
                f'font-size="11" fill="#5a4a2a" text-anchor="middle">{fmt(round(f["inicio"], 1))}</text>'
            )
    # lápis desenhado à mão, na diagonal do canto inferior direito
    partes.append(
        '<g transform="rotate(-32 730 400)">'
        '<rect x="660" y="388" width="130" height="17" fill="#e0a32e" stroke="#9c6f14"/>'
        '<rect x="660" y="388" width="16" height="17" fill="#d96a5f" stroke="#9c6f14"/>'
        '<polygon points="790,388 822,396.5 790,405" fill="#f0d9a8" stroke="#9c6f14"/>'
        '<polygon points="810,393.5 822,396.5 810,399.5" fill="#333"/>'
        "</g>"
    )
    if coluna and coluna.get("outliers"):
        o = coluna["outliers"][0]
        partes.append(
            f'<text x="110" y="428" font-family="Georgia,serif" font-size="16" '
            f'font-style="italic" fill="#b3312a">conferir: linha {o["linha"]} tem '
            f'{fmt(o["valor"])} — fora das cercas do IQR!</text>'
        )
    partes.append("</svg>")
    return "\n".join(partes) + "\n"
