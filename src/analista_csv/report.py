"""Relatório em texto (pt-BR) do perfil — o lançamento no livro-caixa."""
from __future__ import annotations


def fmt(x) -> str:
    """Número curto e estável: inteiro sem casas, senão até 4 casas."""
    if x is None:
        return "—"
    if isinstance(x, int):
        return str(x)
    if float(x).is_integer() and abs(x) < 1e15:
        return str(int(x))
    return f"{x:.4f}".rstrip("0").rstrip(".")


def relatorio(r: dict) -> str:
    linhas = [
        "ARA 476 ANALISTA CSV — perfil local de CSV",
        "Cada coluna, lançada à mão no livro-caixa",
        f"Origem: {r['nome']}",
        f"Linhas: {r['linhas']} · Colunas: {r['colunas']} · Células: {r['celulas']}",
        f"Nulos: {r['nulos']} · Linhas duplicadas: {r['linhas_duplicadas']} · "
        f"Outliers (IQR): {r['outliers_total']} · Irregulares: {r['linhas_irregulares']}",
        "",
        "COLUNAS",
    ]
    for c in r["perfil"]:
        linhas.append(
            f"- {c['nome']} [{c['tipo']}] distintos={c['distintos']} "
            f"nulos={c['nulos']} ({fmt(c['pct_nulos'])}%)"
        )
        if "estatisticas" in c:
            e = c["estatisticas"]
            linhas.append(
                f"    min={fmt(e['min'])} q1={fmt(e['q1'])} mediana={fmt(e['mediana'])} "
                f"q3={fmt(e['q3'])} max={fmt(e['max'])} media={fmt(e['media'])} "
                f"desvio={fmt(e['desvio_padrao'])} soma={fmt(e['soma'])}"
            )
            for o in c.get("outliers", []):
                linhas.append(f"    ! outlier na linha {o['linha']}: {fmt(o['valor'])} "
                              f"(cercas {fmt(e['cerca_inferior'])} a {fmt(e['cerca_superior'])})")
        elif c["top"]:
            topo = ", ".join(f"{t['valor']}×{t['vezes']}" for t in c["top"][:3])
            linhas.append(f"    mais frequentes: {topo}")
    if r["grupos_duplicados"]:
        linhas += ["", "LINHAS DUPLICADAS"]
        for g in r["grupos_duplicados"]:
            linhas.append(f"- linhas {', '.join(map(str, g['linhas']))}: "
                          f"{' | '.join(g['valores'])}")
    if r["correlacoes"]:
        linhas += ["", "CORRELAÇÃO (Pearson)"]
        for c in r["correlacoes"]:
            linhas.append(f"- {c['a']} × {c['b']}: r={fmt(round(c['r'], 4))} "
                          f"({c['pares']} pares)")
    linhas += ["", "Tudo foi calculado nesta máquina; nenhum dado saiu daqui."]
    return "\n".join(linhas) + "\n"
