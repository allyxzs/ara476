![ARA 476 Analista CSV em ação](assets/demo.gif)

# ARA 476 · Analista CSV

<img src="assets/logo.svg" width="110" align="right" alt="Livro-caixa quadriculado com régua e lápis">

**Cada coluna, lançada à mão no livro-caixa.**

Perfil **local e privado** de arquivos CSV, da família ARA 4xx:
ferramentas de dev que rodam na sua máquina, sem mandar dados pra
nuvem. O Analista CSV abre o arquivo como quem abre um livro-caixa de
papel quadriculado — régua no topo, margem vermelha, lápis na mão — e
confere coluna por coluna: **tipo inferido, nulos, distintos, valores
mais frequentes, estatísticas, outliers e correlação**. Só stdlib do
Python, zero dependências, nenhum byte sai da máquina.

![Página do livro-caixa com o perfil da papelaria](assets/print.png)

## O que ele confere

- **Tipos** por coluna: `inteiro`, `decimal` (aceita `2,50` e
  `1.234,56`), `booleano` (sim/não, true/false), `data`
  (`2026-01-31`, `31/01/2026`), `texto` e `vazio`;
- **Nulos**: vazio, `null`, `NA`, `n/a`, `nan`, `-`… com contagem e %;
- **Delimitador** detectado na primeira linha: `,` `;` tab ou `|`;
- **Estatísticas** das colunas numéricas: min, Q1, mediana, Q3, max,
  média, desvio-padrão **populacional** e soma (quartis por
  interpolação linear, o método "type 7");
- **Outliers** pelo critério clássico do IQR: fora de
  Q1 − 1,5·IQR … Q3 + 1,5·IQR, com a linha exata anotada a lápis
  vermelho;
- **Linhas duplicadas** exatas, agrupadas com os números das linhas;
- **Correlação de Pearson** entre todos os pares de colunas numéricas
  (só pares completos, sem nulo);
- Linhas irregulares (colunas a mais/a menos) são contadas e
  ajustadas, nunca derrubam a análise.

## Demo

O exemplo embutido é a papelaria: 10 lançamentos com um nulo de
propósito, uma linha duplicada e um pedido de 1000 réguas que cheira
a erro de digitação. A demo é determinística — o CSV vai embutido no
código, então sai igual dentro de um clone git, sem depender de
arquivo, mtime ou histórico.

```console
$ ./bin/ara476 demo
ARA 476 ANALISTA CSV — perfil local de CSV
Cada coluna, lançada à mão no livro-caixa
Origem: exemplo embutido (papelaria)
Linhas: 10 · Colunas: 5 · Células: 50
Nulos: 1 · Linhas duplicadas: 1 · Outliers (IQR): 2 · Irregulares: 0

COLUNAS
- mes [texto] distintos=6 nulos=0 (0%)
    mais frequentes: abr×2, fev×2, jan×2
- produto [texto] distintos=4 nulos=0 (0%)
    mais frequentes: caderno×3, caneta×3, lapis×2
- quantidade [inteiro] distintos=9 nulos=0 (0%)
    min=5 q1=10.5 mediana=17.5 q3=37.5 max=1000 media=118 desvio=294.2479 soma=1180
    ! outlier na linha 9: 1000 (cercas -30 a 78)
- preco [decimal] distintos=6 nulos=0 (0%)
    min=1.5 q1=2.5 mediana=3.5 q3=16 max=22 media=8.1 desvio=8.2819 soma=81
- desconto_pct [inteiro] distintos=4 nulos=1 (10%)
    min=0 q1=0 mediana=0 q3=5 max=20 media=3.8889 desvio=6.5734 soma=35
    ! outlier na linha 10: 20 (cercas -7.5 a 12.5)

LINHAS DUPLICADAS
- linhas 7, 8: abr | lapis | 40 | 1.50 | 0

CORRELAÇÃO (Pearson)
- preco × desconto_pct: r=0.3517 (9 pares)
- quantidade × desconto_pct: r=-0.2279 (9 pares)
- quantidade × preco: r=-0.1924 (10 pares)

Tudo foi calculado nesta máquina; nenhum dado saiu daqui.
```

Valores conferidos à mão: quantidades 5, 8, 10, 12, 15, 20, 30, 40,
40, 1000 somam 1180 (média 118, mediana 17,5, Q1 10,5, Q3 37,5, cerca
superior 78 — as 1000 réguas da linha 9 ficam de fora). O segundo
outlier é o desconto de 20% da linha 10 (cerca superior 12,5). O
mesmo CSV está em [`exemplo/papelaria.csv`](exemplo/papelaria.csv):
`./bin/ara476 analisar exemplo/papelaria.csv` reproduz o perfil.

![Histograma de quantidade desenhado pelo próprio código](assets/grafico.svg)

O `assets/grafico.svg` acima é gerado pelo próprio código
(`./bin/ara476 grafico`) e conferido **byte a byte** nos testes e no
CI — se o desenho mudar, o teste acusa.

## Como rodar

Requer Python 3.10+ (só stdlib, zero dependências).

```console
./bin/ara476 demo [--json]               # exemplo embutido da papelaria
./bin/ara476 analisar <arquivo.csv> [--json]
./bin/ara476 serve                       # livro-caixa em http://127.0.0.1:4760
./bin/ara476 grafico [saida.svg]         # regenera assets/grafico.svg
./bin/ara476 help
make test                                # suíte unittest
make check                               # testes + demo + diff do gráfico
```

## Livro-caixa web e API

`serve` sobe **só em 127.0.0.1:4760** uma página de livro-caixa:
papel quadriculado, margem vermelha, furos do fichário, régua de
madeira com marcas e números no topo e um lápis desenhado em SVG.
Dá para colar um CSV ou abrir um arquivo do disco e lançar na hora —
o conteúdo só trafega para o seu próprio localhost. Página única,
offline, sem CDN nem fontes externas.

| Rota | Método | O que faz |
| --- | --- | --- |
| `/` | GET | o livro-caixa (UI) |
| `/api/health` | GET | `{"ok": true, "agente": ..., "porta": 4760}` |
| `/api/demo` | GET | perfil JSON do exemplo embutido |
| `/api/analisar` | POST | `{"csv": "..."}` ou corpo cru `text/csv` → perfil JSON |
| `/api/grafico.svg` | GET | histograma SVG da demo |

Erros em JSON: **400** para JSON inválido, campo `csv` ausente ou CSV
vazio; **404** para rota desconhecida; **405** para método errado.

```console
$ curl -s -X POST 127.0.0.1:4760/api/analisar -H 'Content-Type: text/csv' \
    --data-binary 'a,b
1,2
3,4'
{"agente": "ARA 476 Analista CSV", "nome": "csv colado", ... "linhas": 2, ...}
```

## Testes

```console
make test
```

A suíte (`tests/test_analista_csv.py`, unittest) confere as
estatísticas à mão num CSV pequeno (o clássico 2, 4, 4, 4, 5, 5, 7, 9:
média 5, desvio populacional 2), detecção de tipos e nulos, vírgula
decimal com `;`, duplicados, outlier por IQR, correlação ±1, as
âncoras da demo, o gráfico byte a byte e o servidor de verdade
(200/400/404/405) numa porta efêmera de localhost.

## Estrutura

```
bin/ara476                 lançador (sh → python3 -m analista_csv.cli)
src/analista_csv/
  core.py                  tipos, nulos, estatísticas, IQR, Pearson
  report.py                relatório em texto pt-BR
  grafico.py               histograma SVG determinístico
  web.py                   livro-caixa (HTML/CSS/JS à mão, offline)
  server.py                http.server só em 127.0.0.1:4760
  cli.py                   demo · analisar · serve · grafico · help
exemplo/papelaria.csv      o CSV da demo, para analisar pelo disco
assets/                    logo.svg · demo.gif · print.png · grafico.svg
tools/make_assets.py       gera print.png/demo.gif da demo real (Pillow)
tests/test_analista_csv.py suíte unittest
```

## Limitações honestas

- O arquivo inteiro é lido para a memória: ótimo para CSVs de
  trabalho, não é um motor de streaming para gigabytes.
- A primeira linha é sempre o cabeçalho; CSV sem cabeçalho ganha
  nomes de coluna inventados a partir da primeira linha de dados.
- O delimitador é farejado só na linha do cabeçalho — um `;` dentro
  de um nome de coluna pode confundir a detecção.
- Correlação de Pearson mede relação linear; `r` perto de 0 não
  prova independência, e outlier por IQR é um convite a conferir,
  não um veredito.
- Datas são reconhecidas, mas ainda não ganham estatísticas próprias
  (min/max de data ficam para uma próxima página do livro).

## Licença

MIT © 2026 allyxzs — veja [LICENSE](LICENSE).
