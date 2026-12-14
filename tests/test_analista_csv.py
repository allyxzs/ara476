"""Testes do ARA 476 — estatísticas conferidas à mão num CSV pequeno."""
import json
import sys
import threading
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from analista_csv.cli import main as cli_main
from analista_csv.core import (DEMO_CSV, ErroCSV, analisar_csv, estatisticas,
                               histograma, pearson, quantil, tipo_da_coluna)
from analista_csv.grafico import grafico_svg
from analista_csv.report import relatorio
from analista_csv.server import Manipulador

RAIZ = Path(__file__).resolve().parents[1]


def coluna(r, nome):
    return next(c for c in r["perfil"] if c["nome"] == nome)


class TestEstatisticasAMao(unittest.TestCase):
    def test_classico_2_4_4_4_5_5_7_9(self):
        # exemplo clássico: média 5, desvio populacional 2, soma 40
        e = estatisticas([2, 4, 4, 4, 5, 5, 7, 9])
        self.assertEqual(e["media"], 5)
        self.assertEqual(e["desvio_padrao"], 2)
        self.assertEqual(e["soma"], 40)
        self.assertEqual(e["mediana"], 4.5)
        self.assertEqual(e["q1"], 4)
        self.assertEqual(e["q3"], 5.5)
        self.assertEqual((e["min"], e["max"]), (2, 9))

    def test_quantil_interpolacao_linear(self):
        self.assertEqual(quantil([10, 20, 30, 40], 0.25), 17.5)
        self.assertEqual(quantil([7], 0.75), 7)

    def test_pearson_perfeita_e_inversa(self):
        self.assertAlmostEqual(pearson([1, 2, 3], [2, 4, 6]), 1.0)
        self.assertAlmostEqual(pearson([1, 2, 3], [6, 4, 2]), -1.0)
        self.assertIsNone(pearson([1, 1, 1], [2, 3, 4]))  # variância zero
        self.assertIsNone(pearson([1], [2]))

    def test_histograma_inclui_maximo(self):
        faixas = histograma([0, 1, 2, 3, 10], faixas=5)
        self.assertEqual(sum(f["vezes"] for f in faixas), 5)
        self.assertEqual(faixas[-1]["vezes"], 1)
        self.assertEqual(histograma([4, 4]), [{"inicio": 4, "fim": 4, "vezes": 2}])


class TestTiposENulos(unittest.TestCase):
    def test_tipos(self):
        self.assertEqual(tipo_da_coluna(["1", "-2", "30"]), "inteiro")
        self.assertEqual(tipo_da_coluna(["1,5", "2.75"]), "decimal")
        self.assertEqual(tipo_da_coluna(["sim", "não", "SIM"]), "booleano")
        self.assertEqual(tipo_da_coluna(["2026-01-31", "2026-02-01"]), "data")
        self.assertEqual(tipo_da_coluna(["01/02/2026", "03/02/2026"]), "data")
        self.assertEqual(tipo_da_coluna(["caneta", "lapis"]), "texto")
        self.assertEqual(tipo_da_coluna(["", "null", "-"]), "vazio")
        self.assertEqual(tipo_da_coluna(["1", "dois"]), "texto")

    def test_nulos_e_pct(self):
        r = analisar_csv("a,b\n1,\n2,null\n3,NA\n4,5\n")
        b = coluna(r, "b")
        self.assertEqual((b["nulos"], b["pct_nulos"]), (3, 75.0))
        self.assertEqual(r["nulos"], 3)

    def test_virgula_decimal_com_ponto_e_virgula(self):
        r = analisar_csv("item;valor\ncaneta;1.234,56\nlapis;2,50\n")
        self.assertEqual(r["delimitador"], ";")
        v = coluna(r, "valor")
        self.assertEqual(v["tipo"], "decimal")
        self.assertAlmostEqual(v["estatisticas"]["soma"], 1237.06)

    def test_tab_e_pipe(self):
        self.assertEqual(analisar_csv("a\tb\n1\t2\n")["delimitador"], "\t")
        self.assertEqual(analisar_csv("a|b\n1|2\n")["delimitador"], "|")

    def test_vazio_levanta(self):
        for texto in ("", "   \n\n", None):
            with self.assertRaises(ErroCSV):
                analisar_csv(texto)

    def test_so_cabecalho(self):
        r = analisar_csv("a,b\n")
        self.assertEqual((r["linhas"], r["colunas"]), (0, 2))
        self.assertEqual(coluna(r, "a")["tipo"], "vazio")

    def test_linha_irregular_e_cabecalho_repetido(self):
        r = analisar_csv("a,a\n1\n2,3,4\n")
        self.assertEqual(r["linhas_irregulares"], 2)
        self.assertEqual([c["nome"] for c in r["perfil"]], ["a", "a_2"])
        self.assertEqual(coluna(r, "a_2")["nulos"], 1)


class TestDuplicadosOutliersCorrelacao(unittest.TestCase):
    def test_duplicados(self):
        r = analisar_csv("a,b\n1,x\n2,y\n1,x\n1,x\n")
        self.assertEqual(r["linhas_duplicadas"], 2)  # cópias extras
        self.assertEqual(r["grupos_duplicados"][0]["linhas"], [1, 3, 4])

    def test_outlier_iqr(self):
        # 10..17 e 500: q1=12, q3=16, IQR=4, cerca superior=22
        csv = "v\n" + "\n".join(str(x) for x in [10, 11, 12, 13, 14, 15, 16, 17, 500]) + "\n"
        v = coluna(analisar_csv(csv), "v")
        self.assertEqual(v["estatisticas"]["cerca_superior"], 22)
        self.assertEqual(v["outliers"], [{"linha": 9, "valor": 500.0}])

    def test_correlacao_no_perfil(self):
        r = analisar_csv("x,y,z\n1,2,9\n2,4,7\n3,6,5\n4,8,3\n")
        pares = {(c["a"], c["b"]): c["r"] for c in r["correlacoes"]}
        self.assertAlmostEqual(pares[("x", "y")], 1.0)
        self.assertAlmostEqual(pares[("x", "z")], -1.0)

    def test_top_valores(self):
        r = analisar_csv("fruta\nmaca\npera\nmaca\nuva\nmaca\npera\n")
        self.assertEqual(coluna(r, "fruta")["top"][0], {"valor": "maca", "vezes": 3})


class TestDemo(unittest.TestCase):
    """Âncoras da demo, conferidas à mão a partir do CSV embutido."""

    @classmethod
    def setUpClass(cls):
        cls.r = analisar_csv(DEMO_CSV, nome="exemplo embutido (papelaria)")

    def test_dimensoes_e_contagens(self):
        r = self.r
        self.assertEqual((r["linhas"], r["colunas"], r["celulas"]), (10, 5, 50))
        self.assertEqual((r["nulos"], r["linhas_duplicadas"], r["outliers_total"]), (1, 1, 2))
        self.assertEqual(r["grupos_duplicados"][0]["linhas"], [7, 8])

    def test_quantidade_a_mao(self):
        # 5,8,10,12,15,20,30,40,40,1000 → soma 1180, média 118, mediana 17,5
        e = coluna(self.r, "quantidade")["estatisticas"]
        self.assertEqual((e["soma"], e["media"], e["mediana"]), (1180, 118, 17.5))
        self.assertEqual((e["q1"], e["q3"], e["cerca_superior"]), (10.5, 37.5, 78))
        self.assertEqual(coluna(self.r, "quantidade")["outliers"],
                         [{"linha": 9, "valor": 1000.0}])

    def test_preco_e_desconto_a_mao(self):
        preco = coluna(self.r, "preco")
        self.assertEqual(preco["tipo"], "decimal")
        self.assertEqual((preco["estatisticas"]["soma"], preco["estatisticas"]["media"]), (81, 8.1))
        desc = coluna(self.r, "desconto_pct")
        self.assertEqual((desc["nulos"], desc["pct_nulos"]), (1, 10.0))
        self.assertEqual(desc["outliers"], [{"linha": 10, "valor": 20.0}])

    def test_correlacoes_demo(self):
        pares = {(c["a"], c["b"]): c for c in self.r["correlacoes"]}
        self.assertEqual(len(pares), 3)
        self.assertAlmostEqual(pares[("preco", "desconto_pct")]["r"], 0.3517, places=4)
        self.assertEqual(pares[("preco", "desconto_pct")]["pares"], 9)

    def test_exemplo_em_disco_igual_ao_embutido(self):
        self.assertEqual((RAIZ / "exemplo" / "papelaria.csv").read_text(encoding="utf-8"),
                         DEMO_CSV)

    def test_relatorio_e_grafico(self):
        texto = relatorio(self.r)
        self.assertIn("Linhas: 10", texto)
        self.assertIn("outlier na linha 9: 1000", texto)
        svg = grafico_svg()
        self.assertEqual(svg, (RAIZ / "assets" / "grafico.svg").read_text(encoding="utf-8"))
        self.assertIn("histograma de quantidade", svg)

    def test_cli_demo_e_help(self):
        self.assertEqual(cli_main(["demo"]), 0)
        self.assertEqual(cli_main(["help"]), 0)
        self.assertEqual(cli_main(["nada"]), 2)
        self.assertEqual(cli_main(["analisar"]), 2)


class TestServidor(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.servidor = ThreadingHTTPServer(("127.0.0.1", 0), Manipulador)
        cls.base = f"http://127.0.0.1:{cls.servidor.server_address[1]}"
        cls.fio = threading.Thread(target=cls.servidor.serve_forever, daemon=True)
        cls.fio.start()

    @classmethod
    def tearDownClass(cls):
        cls.servidor.shutdown()
        cls.servidor.server_close()

    def _pedir(self, caminho, dados=None, metodo=None, tipo="application/json"):
        req = urllib.request.Request(
            self.base + caminho, data=dados, method=metodo,
            headers={"Content-Type": tipo} if dados else {})
        try:
            with urllib.request.urlopen(req, timeout=5) as resp:
                return resp.status, resp.read().decode()
        except urllib.error.HTTPError as exc:
            return exc.code, exc.read().decode()

    def test_pagina_livro_caixa(self):
        codigo, corpo = self._pedir("/")
        self.assertEqual(codigo, 200)
        self.assertIn("livro-caixa", corpo)
        self.assertIn("regua", corpo)
        self.assertNotIn("http://cdn", corpo)
        self.assertNotIn("https://", corpo)

    def test_health_e_demo(self):
        codigo, corpo = self._pedir("/api/health")
        self.assertEqual((codigo, json.loads(corpo)["porta"]), (200, 4760))
        codigo, corpo = self._pedir("/api/demo")
        dados = json.loads(corpo)
        self.assertEqual((codigo, dados["linhas"], dados["nulos"]), (200, 10, 1))

    def test_analisar_json_e_cru(self):
        codigo, corpo = self._pedir("/api/analisar",
                                     json.dumps({"csv": "a,b\n1,2\n3,4\n"}).encode())
        self.assertEqual((codigo, json.loads(corpo)["linhas"]), (200, 2))
        codigo, corpo = self._pedir("/api/analisar", b"a,b\n1,2\n", tipo="text/csv")
        self.assertEqual(codigo, 200)

    def test_erros_400_404_405(self):
        self.assertEqual(self._pedir("/api/analisar", b"{quebrado")[0], 400)
        self.assertEqual(self._pedir("/api/analisar", b"{}")[0], 400)
        self.assertEqual(self._pedir("/api/analisar",
                                     json.dumps({"csv": "  "}).encode())[0], 400)
        self.assertEqual(self._pedir("/api/nao-existe")[0], 404)
        self.assertEqual(self._pedir("/api/analisar")[0], 405)
        self.assertEqual(self._pedir("/", b"{}", metodo="POST")[0], 405)
        self.assertEqual(self._pedir("/api/demo", metodo="DELETE")[0], 405)

    def test_grafico_svg(self):
        codigo, corpo = self._pedir("/api/grafico.svg")
        self.assertEqual(codigo, 200)
        self.assertTrue(corpo.startswith("<svg"))


if __name__ == "__main__":
    unittest.main()
