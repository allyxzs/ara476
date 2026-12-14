"""Servidor web só em 127.0.0.1:4760 (http.server da stdlib)."""
from __future__ import annotations

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from .core import AGENTE, DEMO_CSV, PORTA, ErroCSV, analisar_csv
from .grafico import grafico_svg
from .web import pagina


class Manipulador(BaseHTTPRequestHandler):
    server_version = "ARA476/1.0"

    def log_message(self, *args):  # silêncio: livro-caixa não grita
        pass

    def _enviar(self, codigo: int, corpo: bytes, tipo: str):
        self.send_response(codigo)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(len(corpo)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(corpo)

    def _json(self, codigo: int, dados: dict):
        self._enviar(codigo, json.dumps(dados, ensure_ascii=False).encode(),
                     "application/json; charset=utf-8")

    def _erro(self, codigo: int, mensagem: str):
        self._json(codigo, {"erro": mensagem})

    def do_GET(self):
        rota = self.path.split("?", 1)[0]
        if rota == "/":
            self._enviar(200, pagina().encode(), "text/html; charset=utf-8")
        elif rota == "/api/health":
            self._json(200, {"ok": True, "agente": AGENTE, "porta": PORTA})
        elif rota == "/api/demo":
            self._json(200, analisar_csv(DEMO_CSV, nome="exemplo embutido (papelaria)"))
        elif rota == "/api/grafico.svg":
            self._enviar(200, grafico_svg().encode(), "image/svg+xml; charset=utf-8")
        elif rota == "/api/analisar":
            self._erro(405, "use POST /api/analisar com {\"csv\": \"...\"}")
        else:
            self._erro(404, f"rota não encontrada: {rota}")

    def do_POST(self):
        rota = self.path.split("?", 1)[0]
        if rota != "/api/analisar":
            if rota in ("/", "/api/health", "/api/demo", "/api/grafico.svg"):
                self._erro(405, f"método não permitido em {rota}")
            else:
                self._erro(404, f"rota não encontrada: {rota}")
            return
        try:
            tamanho = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            tamanho = 0
        bruto = self.rfile.read(tamanho) if tamanho > 0 else b""
        tipo = (self.headers.get("Content-Type") or "").lower()
        nome = "csv colado"
        if "application/json" in tipo:
            try:
                dados = json.loads(bruto.decode("utf-8"))
            except (ValueError, UnicodeDecodeError):
                self._erro(400, "JSON inválido: esperado {\"csv\": \"...\"}")
                return
            if not isinstance(dados, dict) or "csv" not in dados:
                self._erro(400, "faltou o campo \"csv\" no JSON")
                return
            texto, nome = dados["csv"], str(dados.get("nome") or nome)
            if not isinstance(texto, str):
                self._erro(400, "o campo \"csv\" precisa ser texto")
                return
        else:  # corpo cru: text/csv e afins
            try:
                texto = bruto.decode("utf-8-sig")
            except UnicodeDecodeError:
                self._erro(400, "corpo não é texto UTF-8")
                return
        try:
            self._json(200, analisar_csv(texto, nome=nome))
        except ErroCSV as exc:
            self._erro(400, str(exc))

    def _metodo_nao_permitido(self):
        self._erro(405, f"método {self.command} não permitido")

    do_PUT = _metodo_nao_permitido
    do_DELETE = _metodo_nao_permitido
    do_PATCH = _metodo_nao_permitido


def servir(porta: int = PORTA) -> None:
    servidor = ThreadingHTTPServer(("127.0.0.1", porta), Manipulador)
    print(f"{AGENTE} — livro-caixa aberto em http://127.0.0.1:{porta} (Ctrl+C fecha)")
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        print("\nlivro fechado.")
    finally:
        servidor.server_close()
