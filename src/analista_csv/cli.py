"""CLI do ARA 476: demo, analisar, serve, grafico, help."""
from __future__ import annotations

import json
import sys
from pathlib import Path

from .core import AGENTE, DEMO_CSV, PORTA, SLOGAN, ErroCSV, analisar_csv
from .grafico import grafico_svg
from .report import relatorio
from .server import servir

AJUDA = f"""{AGENTE} — {SLOGAN}
Perfil local e privado de CSV: tipos, nulos, duplicados, estatísticas,
outliers (IQR) e correlação de Pearson. Só stdlib, nada sai da máquina.

Uso:
  ara476 demo [--json]            exemplo embutido da papelaria
  ara476 analisar <arquivo.csv> [--json]
  ara476 serve [porta]            livro-caixa web em 127.0.0.1:{PORTA}
  ara476 grafico [saida.svg]      histograma SVG (padrão: assets/grafico.svg)
  ara476 help                     esta ajuda
"""


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    comando = args[0] if args else "help"
    resto = args[1:]

    if comando in ("help", "--help", "-h"):
        print(AJUDA, end="")
        return 0
    if comando == "demo":
        resultado = analisar_csv(DEMO_CSV, nome="exemplo embutido (papelaria)")
        print(json.dumps(resultado, ensure_ascii=False, indent=2)
              if "--json" in resto else relatorio(resultado), end="")
        return 0
    if comando == "analisar":
        arquivos = [a for a in resto if not a.startswith("--")]
        if not arquivos:
            print("uso: ara476 analisar <arquivo.csv> [--json]", file=sys.stderr)
            return 2
        caminho = Path(arquivos[0])
        try:
            texto = caminho.read_text(encoding="utf-8-sig")
        except OSError as exc:
            print(f"não consegui ler {caminho}: {exc.strerror or exc}", file=sys.stderr)
            return 2
        try:
            resultado = analisar_csv(texto, nome=caminho.name)
        except ErroCSV as exc:
            print(str(exc), file=sys.stderr)
            return 2
        print(json.dumps(resultado, ensure_ascii=False, indent=2)
              if "--json" in resto else relatorio(resultado), end="")
        return 0
    if comando == "serve":
        porta = PORTA
        if resto:
            try:
                porta = int(resto[0])
            except ValueError:
                print(f"porta inválida: {resto[0]}", file=sys.stderr)
                return 2
        servir(porta)
        return 0
    if comando == "grafico":
        destino = Path(resto[0]) if resto else Path("assets/grafico.svg")
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_text(grafico_svg(), encoding="utf-8")
        print(f"gráfico lançado em {destino}")
        return 0
    print(f"comando desconhecido: {comando}\n\n{AJUDA}", file=sys.stderr, end="")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
