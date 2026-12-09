"""Servidor local do site: `uv run serve [--port 8000] [--host 127.0.0.1] [--open]`.

Gera o site em dist/ ao iniciar e serve essa pasta. A cada página pedida,
confere se algo em conteudo/, templates/ ou assets/ mudou e, se mudou,
gera de novo — basta salvar o YAML e recarregar o navegador. Erros de
conteúdo aparecem na própria página.
"""

import argparse
import functools
import html
import socket
import sys
import threading
import webbrowser
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import unquote, urlsplit

from panorama.build import BASE_PATH, DIST, ErroConteudo, build, mtime_fontes


class Rebuilder:
    """Regera dist/ quando as fontes mudam; guarda o último erro."""

    def __init__(self):
        self.lock = threading.Lock()
        self.visto = -1.0
        self.erro: str | None = None

    def atualizar(self):
        with self.lock:
            atual = mtime_fontes()
            if atual == self.visto:
                return
            self.visto = atual
            try:
                n = build(silencioso=True)
                self.erro = None
                print(f"[build] site gerado · {n} livros")
            except ErroConteudo as e:
                self.erro = str(e)
                print(f"[build] erro no conteúdo:\n{e}")
            except Exception as e:  # erro de template etc.: mostra na página em vez de derrubar a conexão
                self.erro = f"{type(e).__name__}: {e}\n(se mudou código Python em src/, reinicie o serve)"
                print(f"[build] erro:\n{self.erro}")


REBUILDER = Rebuilder()


class SiteHandler(SimpleHTTPRequestHandler):
    # Garante UTF-8 explícito para o conteúdo em português.
    extensions_map = {
        **SimpleHTTPRequestHandler.extensions_map,
        ".html": "text/html; charset=utf-8",
        ".css": "text/css; charset=utf-8",
        ".js": "text/javascript; charset=utf-8",
    }

    def _pagina(self) -> bool:
        path = unquote(urlsplit(self.path).path)
        return path.endswith(("/", ".html"))

    def do_GET(self):
        if self._pagina():
            REBUILDER.atualizar()
            if REBUILDER.erro:
                self._mostrar_erro(REBUILDER.erro)
                return
        super().do_GET()

    def _mostrar_erro(self, msg: str):
        corpo = (
            '<!DOCTYPE html><html lang="pt-BR"><meta charset="UTF-8"><title>Erro no conteúdo</title>'
            '<body style="font-family:sans-serif;padding:24px;background:#efe4c8;color:#26221a">'
            "<h1>Erro no conteúdo</h1><p>Corrija o arquivo e recarregue a página.</p>"
            f'<pre style="white-space:pre-wrap;background:#f7f0dd;padding:16px">{html.escape(msg)}</pre>'
        ).encode("utf-8")
        self.send_response(500)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(corpo)))
        self.end_headers()
        self.wfile.write(corpo)

    def translate_path(self, path):
        # Aceita também o caminho do GitHub Pages (/biblia-estudo/...), usado pela 404.
        if path.startswith(BASE_PATH):
            path = "/" + path[len(BASE_PATH):]
        return super().translate_path(path)

    def send_error(self, code, message=None, explain=None):
        # Como no GitHub Pages: endereço inexistente mostra dist/404.html.
        pagina = DIST / "404.html"
        if code != 404 or not pagina.exists():
            return super().send_error(code, message, explain)
        corpo = pagina.read_bytes()
        self.send_response(404)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(corpo)))
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(corpo)

    def end_headers(self):
        # Em desenvolvimento, sempre buscar a versão mais nova dos arquivos.
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def log_message(self, format, *args):
        # Mostra só erros (4xx/5xx) para não poluir o terminal.
        if len(args) > 1 and str(args[1])[:1] in "45":
            super().log_message(format, *args)


class SiteServer(ThreadingHTTPServer):
    # No Windows, SO_REUSEADDR deixa dois processos escutarem a mesma porta
    # sem erro (as requisições se dividem entre eles). Desligamos isso para
    # falhar de forma clara quando a porta já estiver em uso.
    allow_reuse_address = False
    daemon_threads = True


def ip_local() -> str:
    """IP desta máquina na rede local (sem enviar nada: UDP não conecta de fato)."""
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        try:
            s.connect(("10.255.255.255", 1))
            return s.getsockname()[0]
        except OSError:
            return "127.0.0.1"


def main() -> None:
    parser = argparse.ArgumentParser(description="Serve o Panorama Bíblico localmente.")
    parser.add_argument("--host", default="127.0.0.1", help="endereço (use 0.0.0.0 para a rede local)")
    parser.add_argument("--port", "-p", type=int, default=8000)
    parser.add_argument("--open", action="store_true", help="abrir no navegador")
    args = parser.parse_args()

    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    busy = f"A porta {args.port} já está em uso. Tente: uv run serve --port {args.port + 1}"

    # O Windows permite ligar em 127.0.0.1 mesmo com outro processo em 0.0.0.0
    # na mesma porta; testar uma conexão antes evita esse conflito silencioso.
    with socket.socket() as probe:
        probe.settimeout(0.3)
        if probe.connect_ex(("127.0.0.1", args.port)) == 0:
            raise SystemExit(busy)

    REBUILDER.atualizar()
    if not DIST.exists():
        raise SystemExit("Não foi possível gerar dist/ (veja o erro acima).")

    handler = functools.partial(SiteHandler, directory=str(DIST))
    try:
        httpd = SiteServer((args.host, args.port), handler)
    except OSError:
        raise SystemExit(busy)
    with httpd:
        url = f"http://{'localhost' if args.host in ('127.0.0.1', '0.0.0.0') else args.host}:{args.port}/"
        print(f"Servindo dist/ em {url}  (Ctrl+C para parar)")
        if args.host == "0.0.0.0":
            print(f"Na rede local:    http://{ip_local()}:{args.port}/")
        if args.open:
            webbrowser.open(url)
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\nServidor parado.")


if __name__ == "__main__":
    main()
