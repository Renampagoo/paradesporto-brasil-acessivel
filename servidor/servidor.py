"""
Servidor local do site Paradesporto Brasil + Acessível (pasta site/).

    python -P servidor/servidor.py                 # http://127.0.0.1:8765
    python -P servidor/servidor.py --porta 9000
    python -P servidor/servidor.py --host 0.0.0.0  # acessível por outros aparelhos da rede local

Senha opcional (recomendada quando o site for exposto por um túnel ngrok):
defina as variáveis de ambiente PD_USUARIO e PD_SENHA antes de iniciar. O navegador pede
usuário e senha (HTTP Basic). Sem essas variáveis, o site fica aberto.

Só usa a biblioteca padrão do Python 3.8+.
"""
import argparse
import base64
import hmac
import mimetypes
import os
import sys
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent / "site"

# tipos que o Windows às vezes registra errado (ex.: .js como text/plain), o que quebra os scripts
for ext, tipo in {".js": "text/javascript", ".mjs": "text/javascript", ".css": "text/css", ".svg": "image/svg+xml",
                  ".json": "application/json", ".woff2": "font/woff2", ".woff": "font/woff", ".mpeg": "audio/mpeg",
                  ".mp3": "audio/mpeg", ".mp4": "video/mp4", ".pdf": "application/pdf", ".epub": "application/epub+zip",
                  ".webp": "image/webp"}.items():
    mimetypes.add_type(tipo, ext)


class Manipulador(SimpleHTTPRequestHandler):
    usuario = ""
    senha = ""
    server_version = "Paradesporto"
    sys_version = ""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(RAIZ), **kwargs)

    # ---------------------------------------------------------------- senha opcional
    def autorizado(self):
        if not self.senha:
            return True
        cab = self.headers.get("Authorization", "")
        if not cab.startswith("Basic "):
            return False
        try:
            usuario, _, senha = base64.b64decode(cab[6:]).decode("utf-8").partition(":")
        except Exception:
            return False
        return hmac.compare_digest(usuario, self.usuario) and hmac.compare_digest(senha, self.senha)

    def pede_senha(self):
        corpo = "Acesso restrito. Informe usuário e senha.".encode("utf-8")
        self.send_response(401)
        self.send_header("WWW-Authenticate", 'Basic realm="Paradesporto", charset="UTF-8"')
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(corpo)))
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(corpo)

    def do_GET(self):
        if not self.autorizado():
            return self.pede_senha()
        if self.headers.get("Range", "").startswith("bytes="):
            return self.envia_trecho()
        return super().do_GET()

    # ---------------------------------------------------------------- pedidos parciais (Range)
    # necessários para o vídeo de Libras pular direto para o trecho de cada etapa
    def envia_trecho(self):
        caminho = self.translate_path(self.path)
        if not os.path.isfile(caminho):
            return super().do_GET()
        tam = os.path.getsize(caminho)
        try:
            ini_s, _, fim_s = self.headers["Range"][6:].split(",")[0].strip().partition("-")
            if ini_s:
                ini = int(ini_s); fim = int(fim_s) if fim_s else tam - 1
            else:
                ini = max(0, tam - int(fim_s)); fim = tam - 1
            fim = min(fim, tam - 1)
            if ini > fim or ini >= tam:
                raise ValueError
        except Exception:
            self.send_response(416)
            self.send_header("Content-Range", f"bytes */{tam}")
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        n = fim - ini + 1
        self.send_response(206)
        self.send_header("Content-Type", self.guess_type(caminho))
        self.send_header("Content-Range", f"bytes {ini}-{fim}/{tam}")
        self.send_header("Content-Length", str(n))
        self.end_headers()
        with open(caminho, "rb") as fh:
            fh.seek(ini)
            while n > 0:
                bloco = fh.read(min(65536, n))
                if not bloco:
                    break
                try:
                    self.wfile.write(bloco)
                except (BrokenPipeError, ConnectionResetError):
                    break
                n -= len(bloco)

    def do_HEAD(self):
        if not self.autorizado():
            return self.pede_senha()
        return super().do_HEAD()

    # ---------------------------------------------------------------- cabeçalhos
    def end_headers(self):
        caminho = self.path.split("?", 1)[0]
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "strict-origin-when-cross-origin")
        self.send_header("X-Frame-Options", "SAMEORIGIN")
        self.send_header("Accept-Ranges", "bytes")
        # cache só para o que não muda sem trocar de endereço: CSS/JS do tema (levam ?v=...), imagens e bibliotecas.
        # Páginas e dados (data/*.js) são revalidados sempre, para refletir um novo build na hora.
        if "?v=" in self.path or caminho.startswith(("/img/", "/video/", "/vendor/", "/congresso/img/", "/producao/img")):
            self.send_header("Cache-Control", "public, max-age=3600")
        else:
            self.send_header("Cache-Control", "no-cache")
        super().end_headers()

    def send_error(self, code, message=None, explain=None):
        if code == 404 and (RAIZ / "index.html").exists():
            corpo = ("<!DOCTYPE html><html lang=\"pt-BR\"><meta charset=\"utf-8\"><title>Página não encontrada</title>"
                     "<body style=\"font-family:Arial,sans-serif;max-width:40rem;margin:4rem auto;padding:0 1rem;color:#333\">"
                     "<h1>Página não encontrada</h1><p>O endereço não existe nesta cópia do site.</p>"
                     "<p><a href=\"/index.html\">Ir para a página inicial</a></p></body></html>").encode("utf-8")
            self.send_response(404)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(corpo)))
            self.end_headers()
            if self.command != "HEAD":
                self.wfile.write(corpo)
            return
        super().send_error(code, message, explain)

    def log_message(self, fmt, *args):
        sys.stderr.write("%s  %s\n" % (self.log_date_time_string(), fmt % args))


def main():
    ap = argparse.ArgumentParser(description="Servidor local do site Paradesporto (pasta site/).")
    ap.add_argument("--porta", type=int, default=int(os.environ.get("PD_PORTA", 8765)))
    ap.add_argument("--host", default=os.environ.get("PD_HOST", "127.0.0.1"),
                    help="127.0.0.1 (só este computador, padrão) ou 0.0.0.0 (toda a rede local)")
    a = ap.parse_args()
    if not (RAIZ / "index.html").exists():
        sys.exit(f"Não encontrei {RAIZ / 'index.html'}. Gere o site antes: python -P scraper/build.py")
    Manipulador.usuario = os.environ.get("PD_USUARIO", "")
    Manipulador.senha = os.environ.get("PD_SENHA", "")
    if Manipulador.senha and not Manipulador.usuario:
        sys.exit("PD_SENHA foi definida sem PD_USUARIO.")
    srv = ThreadingHTTPServer((a.host, a.porta), partial(Manipulador))
    srv.daemon_threads = True
    endereco = "localhost" if a.host in ("127.0.0.1", "0.0.0.0") else a.host
    print(f"Servindo {RAIZ}")
    print(f"Abra http://{endereco}:{a.porta}/   (Ctrl+C para parar)")
    print("Senha: " + ("ativada (usuário " + Manipulador.usuario + ")" if Manipulador.senha else "desativada (site aberto)"))
    if a.host == "0.0.0.0":
        print("Atenção: o site está visível para outros aparelhos da rede local.")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("\nServidor parado.")
    finally:
        srv.server_close()


if __name__ == "__main__":
    main()
