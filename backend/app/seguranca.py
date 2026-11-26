"""Camada de segurança aplicada a todas as rotas (API e arquivos do frontend).

- só GET e HEAD (o site é só leitura); o resto recebe 405
- senha opcional (HTTP Basic, comparação em tempo constante)
- limite de requisições por IP na API (429)
- URL longa demais (414), corpo de requisição recusado
- cabeçalhos: CSP, nosniff, frame, referrer, permissions, COOP; sem versão do servidor
"""
import base64
import hmac
import threading
import time
from collections import defaultdict, deque

from flask import Response, current_app, g, jsonify, request

METODOS = frozenset({"GET", "HEAD"})

# o site usa scripts e estilos em linha (textos da página em window.PD_UI, cores das camadas), vídeos do
# YouTube sem cookies e capas dos vídeos em i.ytimg.com; nada mais vem de fora
CSP = "; ".join([
    "default-src 'self'",
    "script-src 'self' 'unsafe-inline'",
    "style-src 'self' 'unsafe-inline'",
    "img-src 'self' data: https://i.ytimg.com",
    "font-src 'self'",
    "media-src 'self'",
    "connect-src 'self'",
    "frame-src 'self' https://www.youtube-nocookie.com",
    "object-src 'none'",
    "base-uri 'self'",
    "form-action 'self'",
    "frame-ancestors 'self'",
])


def eh_api():
    return request.path == "/api" or request.path.startswith("/api/")


def erro(status, mensagem, **cab):
    """Erro em JSON na API; nas páginas, texto simples (a 404 das páginas tem HTML próprio)."""
    if eh_api():
        r = jsonify(erro=mensagem, status=status)
    else:
        r = Response(mensagem, mimetype="text/plain")
    r.status_code = status
    for k, v in cab.items():
        r.headers[k.replace("_", "-")] = v
    return r


class Limitador:
    """Janela deslizante em memória: no máximo `maximo` requisições por `janela` segundos para cada IP."""

    def __init__(self, maximo, janela):
        self.maximo, self.janela = maximo, janela
        self._hist = defaultdict(deque)
        self._trava = threading.Lock()

    def permite(self, chave, agora=None):
        if self.maximo <= 0:
            return True, 0
        agora = time.monotonic() if agora is None else agora
        with self._trava:
            h = self._hist[chave]
            while h and h[0] <= agora - self.janela:
                h.popleft()
            if len(h) >= self.maximo:
                return False, max(1, int(h[0] + self.janela - agora) + 1)
            h.append(agora)
            if len(self._hist) > 10000:  # evita crescer sem fim com muitos IPs diferentes
                for k in [k for k, v in self._hist.items() if not v]:
                    del self._hist[k]
            return True, 0


def ip_cliente():
    if current_app.config["CONFIAR_PROXY"]:
        for cab in ("CF-Connecting-IP", "X-Forwarded-For"):
            v = request.headers.get(cab, "").split(",")[0].strip()
            if v:
                return v[:64]
    return request.remote_addr or "?"


def senha_ok():
    usuario, senha = current_app.config["USUARIO"], current_app.config["SENHA"]
    if not senha:
        return True
    cab = request.headers.get("Authorization", "")
    if not cab.startswith("Basic "):
        return False
    try:
        u, _, s = base64.b64decode(cab[6:], validate=True).decode("utf-8").partition(":")
    except Exception:
        return False
    # compara os dois sempre (sem curto-circuito), em tempo constante
    ok_u = hmac.compare_digest(u.encode(), usuario.encode())
    ok_s = hmac.compare_digest(s.encode(), senha.encode())
    return ok_u and ok_s


def instalar(app):
    limitador = Limitador(app.config["LIMITE_API"], app.config["JANELA_LIMITE"])
    app.extensions["pd_limitador"] = limitador

    @app.before_request
    def _antes():
        if request.method not in METODOS:
            return erro(405, "Método não permitido.", Allow="GET, HEAD")
        if len(request.full_path) > app.config["MAX_URL"]:
            return erro(414, "Endereço longo demais.")
        if "\x00" in request.full_path or "\\" in request.path:
            return erro(400, "Endereço inválido.")
        if not senha_ok():
            r = erro(401, "Acesso restrito. Informe usuário e senha.")
            r.headers["WWW-Authenticate"] = 'Basic realm="Paradesporto", charset="UTF-8"'
            return r
        if eh_api():
            ok, espera = limitador.permite(ip_cliente())
            if not ok:
                return erro(429, "Muitas requisições. Tente de novo em instantes.", Retry_After=str(espera))
        g.pd_ok = True

    @app.after_request
    def _cabecalhos(r):
        h = r.headers
        h["X-Content-Type-Options"] = "nosniff"
        h["X-Frame-Options"] = "SAMEORIGIN"
        h["Referrer-Policy"] = "strict-origin-when-cross-origin"
        h["Permissions-Policy"] = "camera=(), microphone=(), geolocation=(), payment=()"
        h["Cross-Origin-Opener-Policy"] = "same-origin"
        h["Content-Security-Policy"] = CSP
        h.pop("Server", None)
        if eh_api():
            h.setdefault("Cache-Control", "no-cache")
            h["X-Robots-Tag"] = "noindex"
        return r
