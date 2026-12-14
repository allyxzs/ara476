"""ARA 476 Analista CSV — núcleo: perfil local de CSV (só stdlib).

Tipos, nulos, duplicados, estatísticas descritivas, outliers pelo
critério do intervalo interquartil (IQR) e correlação de Pearson.
Nada sai da máquina: este módulo só recebe texto e devolve dicts.
"""
from __future__ import annotations

import csv
import io
import math
import re
from collections import Counter
from datetime import datetime

AGENTE = "ARA 476 Analista CSV"
SLOGAN = "Cada coluna, lançada à mão no livro-caixa."
PORTA = 4760

# Exemplo embutido da demo: determinístico, igual dentro e fora de um
# clone git (não depende de mtime, blame nem de arquivo externo).
# Contém de propósito: 1 nulo (desconto_pct do caderno em mar),
# 1 linha duplicada (lapis em abr) e 1 outlier (1000 réguas em mai).
DEMO_CSV = (
    "mes,produto,quantidade,preco,desconto_pct\n"
    "jan,caneta,10,2.50,0\n"
    "jan,caderno,5,20.00,10\n"
    "fev,caneta,20,2.50,0\n"
    "fev,caderno,8,20.00,5\n"
    "mar,caneta,30,3.00,0\n"
    "mar,caderno,12,22.00,\n"
    "abr,lapis,40,1.50,0\n"
    "abr,lapis,40,1.50,0\n"
    "mai,regua,1000,4.00,0\n"
    "jun,regua,15,4.00,20\n"
)

NULOS = {"", "null", "none", "na", "n/a", "nan", "-", "--"}
_BOOLEANOS = {"true", "false", "sim", "nao", "não", "yes", "no"}
_RE_INTEIRO = re.compile(r"^[+-]?\d+$")
_RE_DECIMAL = re.compile(r"^[+-]?(\d+[.,]\d*|[.,]\d+|\d+)([eE][+-]?\d+)?$")
_FORMATOS_DATA = ("%Y-%m-%d", "%d/%m/%Y", "%Y-%m-%d %H:%M:%S", "%d/%m/%Y %H:%M")


class ErroCSV(ValueError):
    """CSV vazio ou sem cabeçalho utilizável."""


def eh_nulo(valor: str) -> bool:
    return valor.strip().lower() in NULOS


def _numero(valor: str):
    """float do valor, ou None. Aceita vírgula decimal (1.234,56 e 2,5)."""
    v = valor.strip().replace(" ", "")
    if not v:
        return None
    if "," in v and "." in v:  # 1.234,56 -> 1234.56
        v = v.replace(".", "").replace(",", ".")
    elif "," in v:
        v = v.replace(",", ".")
    if not _RE_DECIMAL.match(v):
        return None
    try:
        n = float(v)
    except ValueError:
        return None
    return n if math.isfinite(n) else None


def _eh_data(valor: str) -> bool:
    v = valor.strip()
    for fmt in _FORMATOS_DATA:
        try:
            datetime.strptime(v, fmt)
            return True
        except ValueError:
            continue
    return False


def tipo_da_coluna(valores: list[str]) -> str:
    """Tipo inferido dos valores não-nulos: inteiro, decimal, booleano,
    data, texto ou vazio (coluna só de nulos)."""
    uteis = [v.strip() for v in valores if not eh_nulo(v)]
    if not uteis:
        return "vazio"
    if all(_RE_INTEIRO.match(v) for v in uteis):
        return "inteiro"
    if all(_numero(v) is not None for v in uteis):
        return "decimal"
    if all(v.lower() in _BOOLEANOS for v in uteis):
        return "booleano"
    if all(_eh_data(v) for v in uteis):
        return "data"
    return "texto"


def quantil(ordenados: list[float], q: float) -> float:
    """Quantil por interpolação linear (método 'type 7', o do numpy)."""
    if not ordenados:
        raise ValueError("quantil de lista vazia")
    if len(ordenados) == 1:
        return ordenados[0]
    pos = q * (len(ordenados) - 1)
    baixo = math.floor(pos)
    alto = math.ceil(pos)
    if baixo == alto:
        return ordenados[int(pos)]
    return ordenados[baixo] + (ordenados[alto] - ordenados[baixo]) * (pos - baixo)


def estatisticas(numeros: list[float]) -> dict:
    """Estatísticas descritivas. Desvio-padrão POPULACIONAL (perfil do
    arquivo inteiro, não estimativa de amostra)."""
    ordenados = sorted(numeros)
    n = len(ordenados)
    media = sum(ordenados) / n
    variancia = sum((x - media) ** 2 for x in ordenados) / n
    q1, mediana, q3 = quantil(ordenados, 0.25), quantil(ordenados, 0.5), quantil(ordenados, 0.75)
    iqr = q3 - q1
    return {
        "min": ordenados[0],
        "max": ordenados[-1],
        "media": media,
        "mediana": mediana,
        "q1": q1,
        "q3": q3,
        "iqr": iqr,
        "desvio_padrao": math.sqrt(variancia),
        "soma": sum(ordenados),
        "cerca_inferior": q1 - 1.5 * iqr,
        "cerca_superior": q3 + 1.5 * iqr,
    }


def pearson(xs: list[float], ys: list[float]):
    """Correlação de Pearson; None se <2 pares ou variância zero."""
    n = len(xs)
    if n < 2:
        return None
    mx, my = sum(xs) / n, sum(ys) / n
    sxy = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    sxx = sum((x - mx) ** 2 for x in xs)
    syy = sum((y - my) ** 2 for y in ys)
    if sxx == 0 or syy == 0:
        return None
    return sxy / math.sqrt(sxx * syy)


def _detectar_delimitador(texto: str) -> str:
    primeira = next((l for l in texto.splitlines() if l.strip()), "")
    candidatos = {d: primeira.count(d) for d in (",", ";", "\t", "|")}
    melhor = max(candidatos, key=candidatos.get)
    return melhor if candidatos[melhor] > 0 else ","


def analisar_csv(texto: str, nome: str = "csv") -> dict:
    """Perfil completo do CSV. Levanta ErroCSV se vazio/sem cabeçalho."""
    if texto is None or not str(texto).strip():
        raise ErroCSV("CSV vazio: nada para lançar no livro.")
    texto = str(texto).lstrip("\ufeff")
    delimitador = _detectar_delimitador(texto)
    leitor = csv.reader(io.StringIO(texto), delimiter=delimitador)
    linhas_brutas = [l for l in leitor if any(c.strip() for c in l)]
    if not linhas_brutas:
        raise ErroCSV("CSV vazio: nada para lançar no livro.")
    cabecalho = [c.strip() or f"coluna_{i + 1}" for i, c in enumerate(linhas_brutas[0])]
    # nomes repetidos ganham sufixo para não colidirem no relatório
    vistos: Counter = Counter()
    nomes = []
    for c in cabecalho:
        vistos[c] += 1
        nomes.append(c if vistos[c] == 1 else f"{c}_{vistos[c]}")
    largura = len(nomes)
    dados, irregulares = [], 0
    for linha in linhas_brutas[1:]:
        if len(linha) != largura:
            irregulares += 1
            linha = (linha + [""] * largura)[:largura]
        dados.append([c.strip() for c in linha])

    colunas = []
    numericas: dict[str, list] = {}  # nome -> [(linha_1based, valor)]
    for idx, nome_col in enumerate(nomes):
        valores = [l[idx] for l in dados]
        nulos = sum(1 for v in valores if eh_nulo(v))
        tipo = tipo_da_coluna(valores)
        contagem = Counter(v for v in valores if not eh_nulo(v))
        coluna = {
            "nome": nome_col,
            "tipo": tipo,
            "linhas": len(valores),
            "nulos": nulos,
            "pct_nulos": round(100.0 * nulos / len(valores), 2) if valores else 0.0,
            "distintos": len(contagem),
            "top": [{"valor": v, "vezes": c} for v, c in
                    sorted(contagem.items(), key=lambda kv: (-kv[1], kv[0]))[:5]],
        }
        if tipo in ("inteiro", "decimal"):
            pares = [(i + 1, _numero(v)) for i, v in enumerate(valores) if not eh_nulo(v)]
            pares = [(i, x) for i, x in pares if x is not None]
            numeros = [x for _, x in pares]
            if numeros:
                est = estatisticas(numeros)
                coluna["estatisticas"] = est
                coluna["outliers"] = [
                    {"linha": i, "valor": x} for i, x in pares
                    if x < est["cerca_inferior"] or x > est["cerca_superior"]
                ]
                numericas[nome_col] = pares
        colunas.append(coluna)

    # linhas duplicadas (exatas, após strip): grupos e cópias extras
    grupos: dict[tuple, list[int]] = {}
    for i, linha in enumerate(dados):
        grupos.setdefault(tuple(linha), []).append(i + 1)
    duplicadas = [{"linhas": ls, "valores": list(chave)}
                  for chave, ls in sorted(grupos.items(), key=lambda kv: kv[1][0])
                  if len(ls) > 1]
    extras = sum(len(d["linhas"]) - 1 for d in duplicadas)

    correlacoes = []
    nomes_num = [c["nome"] for c in colunas if c["nome"] in numericas]
    for a in range(len(nomes_num)):
        for b in range(a + 1, len(nomes_num)):
            mapa_b = dict(numericas[nomes_num[b]])
            pares = [(x, mapa_b[i]) for i, x in numericas[nomes_num[a]] if i in mapa_b]
            r = pearson([p[0] for p in pares], [p[1] for p in pares])
            if r is not None:
                correlacoes.append({"a": nomes_num[a], "b": nomes_num[b],
                                    "r": r, "pares": len(pares)})
    correlacoes.sort(key=lambda c: (-abs(c["r"]), c["a"], c["b"]))

    total_nulos = sum(c["nulos"] for c in colunas)
    return {
        "agente": AGENTE,
        "nome": nome,
        "delimitador": delimitador,
        "linhas": len(dados),
        "colunas": len(nomes),
        "celulas": len(dados) * largura,
        "nulos": total_nulos,
        "linhas_irregulares": irregulares,
        "linhas_duplicadas": extras,
        "grupos_duplicados": duplicadas,
        "perfil": colunas,
        "correlacoes": correlacoes,
        "outliers_total": sum(len(c.get("outliers", [])) for c in colunas),
    }


def histograma(numeros: list[float], faixas: int = 8) -> list[dict]:
    """Histograma de faixas iguais; a última faixa inclui o máximo."""
    if not numeros:
        return []
    lo, hi = min(numeros), max(numeros)
    if lo == hi:
        return [{"inicio": lo, "fim": hi, "vezes": len(numeros)}]
    largura = (hi - lo) / faixas
    contagem = [0] * faixas
    for x in numeros:
        i = min(int((x - lo) / largura), faixas - 1)
        contagem[i] += 1
    return [{"inicio": lo + i * largura, "fim": lo + (i + 1) * largura,
             "vezes": contagem[i]} for i in range(faixas)]
