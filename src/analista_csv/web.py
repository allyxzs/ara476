"""Página única offline: livro-caixa de papel quadriculado.

Margem vermelha, furos do fichário, régua de madeira no topo, lápis
desenhado em SVG e lançamentos em tinta azul — CSS/SVG à mão, fontes
do sistema, nenhum CDN. O CSV colado só vai para 127.0.0.1.
"""
from __future__ import annotations

from .core import DEMO_CSV

_CSS = """
*{box-sizing:border-box}
body{margin:0;color:#24406e;font-family:Georgia,'Times New Roman',serif;
 background:#e9dfc4;background-image:radial-gradient(#d8c9a0 1px,transparent 1px);
 background-size:22px 22px;padding:26px 14px 44px}
.livro{max-width:980px;margin:0 auto;position:relative;background:#fdf6dd;
 background-image:linear-gradient(#b9cfe0 1px,transparent 1px),
 linear-gradient(90deg,#b9cfe0 1px,transparent 1px);
 background-size:20px 20px;border:1px solid #c9b98a;
 box-shadow:6px 8px 0 rgba(90,74,42,.25),inset 0 0 60px rgba(201,185,138,.35);
 padding:0 34px 40px 118px}
.livro:before{content:"";position:absolute;left:84px;top:0;bottom:0;width:2px;background:#d96a5f}
.furo{position:absolute;left:30px;width:26px;height:26px;border-radius:50%;
 background:#e9dfc4;border:1px solid #c9b98a;box-shadow:inset 2px 2px 4px rgba(90,74,42,.4)}
.regua{margin:0 -34px 6px -34px;height:38px;background:linear-gradient(#f0d49a,#e2bd76);
 border-bottom:2px solid #b98d4f;position:relative;overflow:hidden}
.regua i{position:absolute;top:0;width:2px;background:#7a5a2e}
.regua b{position:absolute;top:20px;font:11px monospace;color:#7a5a2e;transform:translateX(-50%)}
h1{font-size:34px;margin:14px 0 2px;letter-spacing:.5px}
.slogan{font-style:italic;color:#5a4a2a;margin:0 0 4px}
.carimbo{display:inline-block;border:2px solid #b3312a;color:#b3312a;border-radius:4px;
 padding:2px 10px;transform:rotate(-3deg);font:700 13px monospace;letter-spacing:2px;margin:8px 0}
h2{font-size:20px;border-bottom:2px solid #24406e;padding-bottom:2px;margin:26px 0 10px}
textarea{width:100%;min-height:150px;background:rgba(255,255,255,.55);color:#1d3357;
 border:1.5px solid #7fa8c9;font:14px/20px ui-monospace,Menlo,Consolas,monospace;padding:10px}
button{font:700 15px Georgia,serif;background:#24406e;color:#fdf6dd;border:0;
 padding:10px 20px;cursor:pointer;box-shadow:3px 3px 0 rgba(90,74,42,.45)}
button.secundario{background:#fdf6dd;color:#24406e;border:1.5px solid #24406e}
button:active{transform:translate(2px,2px);box-shadow:1px 1px 0 rgba(90,74,42,.45)}
.acoes{display:flex;gap:12px;flex-wrap:wrap;align-items:center;margin:12px 0}
table{border-collapse:collapse;width:100%;background:rgba(255,255,255,.45);
 font:14px ui-monospace,Menlo,Consolas,monospace}
th,td{border-bottom:1px solid #7fa8c9;padding:6px 8px;text-align:left;vertical-align:top}
th{border-bottom:2.5px solid #24406e;color:#24406e}
.nota{color:#b3312a;font-style:italic}
.resumo{display:flex;gap:26px;flex-wrap:wrap;font-size:17px;margin:10px 0}
.resumo b{font-size:26px;display:block}
.barra{display:flex;align-items:center;gap:10px;font:13px monospace;margin:3px 0}
.barra span{width:190px;text-align:right;color:#5a4a2a}
.barra i{display:block;height:16px;background:repeating-linear-gradient(45deg,#7fa8c9 0 6px,#6b97bb 6px 12px);
 border:1.5px solid #24406e}
.lapis{position:absolute;right:18px;top:64px;transform:rotate(24deg);pointer-events:none}
.rodape{margin-top:30px;color:#5a4a2a;font-style:italic;font-size:14px}
@media(max-width:640px){.livro{padding-left:96px}.lapis{display:none}h1{font-size:26px}}
"""

_JS = """
const $=s=>document.querySelector(s);
function fmt(x){if(x===null||x===undefined)return'—';
 return Number.isInteger(x)?String(x):String(Math.round(x*10000)/10000)}
function esc(s){return String(s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]))}
async function lancar(){
 const csv=$('#csv').value;
 const r=await fetch('/api/analisar',{method:'POST',
  headers:{'Content-Type':'application/json'},body:JSON.stringify({csv})});
 const d=await r.json();
 if(!r.ok){$('#resultado').innerHTML='<p class="nota">'+esc(d.erro||'erro')+'</p>';return}
 let h='<div class="resumo">'
  +'<div><b>'+d.linhas+'</b>linhas</div><div><b>'+d.colunas+'</b>colunas</div>'
  +'<div><b>'+d.nulos+'</b>nulos</div><div><b>'+d.linhas_duplicadas+'</b>duplicadas</div>'
  +'<div><b>'+d.outliers_total+'</b>outliers</div></div>';
 h+='<table><tr><th>coluna</th><th>tipo</th><th>distintos</th><th>nulos</th>'
   +'<th>min · mediana · max</th><th>média ± desvio</th></tr>';
 for(const c of d.perfil){const e=c.estatisticas;
  h+='<tr><td>'+esc(c.nome)+'</td><td>'+esc(c.tipo)+'</td><td>'+c.distintos+'</td>'
   +'<td>'+c.nulos+' ('+fmt(c.pct_nulos)+'%)</td><td>'
   +(e?fmt(e.min)+' · '+fmt(e.mediana)+' · '+fmt(e.max):esc((c.top[0]||{}).valor||'—'))
   +'</td><td>'+(e?fmt(e.media)+' ± '+fmt(e.desvio_padrao):'—')+'</td></tr>';
  for(const o of (c.outliers||[]))
   h+='<tr><td colspan="6" class="nota">conferir: '+esc(c.nome)+' na linha '
     +o.linha+' = '+fmt(o.valor)+' (fora das cercas do IQR)</td></tr>';}
 h+='</table>';
 if(d.correlacoes.length){h+='<h2>Correlações (Pearson)</h2>';
  for(const c of d.correlacoes){const w=Math.round(Math.abs(c.r)*320);
   h+='<div class="barra"><span>'+esc(c.a)+' × '+esc(c.b)+'</span><i style="width:'
     +w+'px"></i>r = '+fmt(Math.round(c.r*10000)/10000)+' ('+c.pares+' pares)</div>';}}
 if(d.grupos_duplicados.length){h+='<h2>Linhas duplicadas</h2>';
  for(const g of d.grupos_duplicados)
   h+='<p class="nota">linhas '+g.linhas.join(', ')+': '+esc(g.valores.join(' | '))+'</p>';}
 $('#resultado').innerHTML=h;
}
$('#lancar').addEventListener('click',lancar);
$('#exemplo').addEventListener('click',()=>{$('#csv').value=window.__demo;lancar()});
$('#arquivo').addEventListener('change',async e=>{
 const f=e.target.files[0]; if(!f)return;
 $('#csv').value=await f.text(); lancar();});
lancar();
"""


def pagina() -> str:
    marcas = "".join(
        f'<i style="left:{i}px;height:{16 if i % 100 == 0 else 8}px"></i>'
        + (f'<b style="left:{i}px">{i // 100}</b>' if i and i % 100 == 0 else "")
        for i in range(0, 980, 20)
    )
    lapis = (
        '<svg class="lapis" width="54" height="210" viewBox="0 0 54 210" aria-hidden="true">'
        '<rect x="14" y="34" width="26" height="140" fill="#e0a32e" stroke="#9c6f14"/>'
        '<rect x="14" y="34" width="26" height="20" fill="#d96a5f" stroke="#9c6f14"/>'
        '<rect x="14" y="54" width="26" height="8" fill="#b9b9b9" stroke="#777"/>'
        '<polygon points="14,174 40,174 27,208" fill="#f0d9a8" stroke="#9c6f14"/>'
        '<polygon points="23,194 31,194 27,208" fill="#333"/></svg>'
    )
    import json

    return f"""<!DOCTYPE html>
<html lang="pt-BR"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>ARA 476 · Analista CSV — livro-caixa</title><style>{_CSS}</style></head>
<body><main class="livro">
<div class="furo" style="top:120px"></div><div class="furo" style="top:46%"></div>
<div class="furo" style="bottom:70px"></div>
<div class="regua" aria-hidden="true">{marcas}</div>
{lapis}
<h1>ARA 476 · Analista CSV</h1>
<p class="slogan">Cada coluna, lançada à mão no livro-caixa.</p>
<span class="carimbo">100% LOCAL · 127.0.0.1:4760</span>
<p>Cole um CSV (ou abra um arquivo do disco) e o livro devolve tipos,
nulos, duplicados, estatísticas, outliers pelo IQR e correlação de
Pearson. Nada sai desta máquina.</p>
<h2>Lançamento</h2>
<textarea id="csv" spellcheck="false" aria-label="CSV para analisar">{DEMO_CSV}</textarea>
<div class="acoes">
<button id="lancar">Lançar no livro</button>
<button id="exemplo" class="secundario">Exemplo da papelaria</button>
<label>ou abrir arquivo: <input type="file" id="arquivo" accept=".csv,.tsv,.txt"></label>
</div>
<h2>Conferência</h2>
<div id="resultado"><p class="nota">conferindo o exemplo…</p></div>
<p class="rodape">Desvio-padrão populacional; quartis por interpolação
linear; outlier = fora de Q1 − 1,5·IQR … Q3 + 1,5·IQR. API em
<code>/api/demo</code>, <code>POST /api/analisar</code> e
<code>/api/grafico.svg</code>.</p>
</main>
<script>window.__demo={json.dumps(DEMO_CSV)};{_JS}</script>
</body></html>
"""
