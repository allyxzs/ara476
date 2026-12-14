# Changelog

## 1.0.0 — 2026-12-14

- Lançamento do ARA 476 Analista CSV: perfil local e privado de CSV
  (tipos, nulos, duplicados, estatísticas, outliers por IQR e
  correlação de Pearson), só com a stdlib do Python.
- CLI `demo` / `analisar` / `serve` / `grafico` / `help`, com demo
  determinística embutida (papelaria: 10 linhas, 1 nulo, 1 duplicada,
  2 outliers).
- Livro-caixa web em `127.0.0.1:4760`: papel quadriculado, régua,
  lápis e margem vermelha; API JSON com 200/400/404/405.
- `assets/grafico.svg` gerado pelo próprio código e conferido byte a
  byte nos testes e no CI; `demo.gif`/`print.png` gerados da demo real.
