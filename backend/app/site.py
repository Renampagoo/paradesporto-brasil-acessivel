"""Entrega dos arquivos do frontend (frontend/site): páginas, CSS, JS, imagens, PDFs e vídeos.

- caminhos com '..', pastas/arquivos ocultos (.algo) ou fora da pasta do frontend: 404
- pasta sem barra no fim: redireciona para a barra (sempre para um caminho local, nunca para outro site)
- pasta: entrega o index.html dela
- pedidos parciais (Range) para o vídeo de Libras pular ao trecho de cada etapa
"""
import mimetypes
from pathlib import Path

from flask import Blueprint, Response, current_app, redirect, request, send_from_directory
from werkzeug.exceptions import NotFound
from werkzeug.security import safe_join

# tipos que o Windows às vezes registra errado (ex.: .js como text/plain), o que quebra os scripts
for _ext, _tipo in {".js": "text/javascript", ".mjs": "text/javascript", ".css": "text/css", ".svg": "image/svg+xml",
                    ".json": "application/json", ".woff2": "font/woff2", ".woff": "font/woff", ".mp3": "audio/mpeg",
                    ".mp4": "video/mp4", ".pdf": "application/pdf", ".epub": "application/epub+zip", ".webp": "image/webp"}.items():
    mimetypes.add_type(_tipo, _ext)

bp = Blueprint("site", __name__)

PAGINA_404 = ("<!DOCTYPE html><html lang=\"pt-BR\"><meta charset=\"utf-8\"><title>Página não encontrada</title>"
              "<body style=\"font-family:Arial,sans-serif;max-width:40rem;margin:4rem auto;padding:0 1rem;color:#333\">"
              "<h1>Página não encontrada</h1><p>O endereço não existe neste site.</p>"
              "<p><a href=\"/index.html\">Ir para a página inicial</a></p></body></html>")
CACHE_LONGO = ("/img/", "/video/", "/vendor/", "/congresso/img/", "/producao/img")


def pagina_404():
    return Response(PAGINA_404, status=404, mimetype="text/html")


@bp.route("/", defaults={"caminho": ""}, methods=["GET", "HEAD"])
@bp.route("/<path:caminho>", methods=["GET", "HEAD"])
def arquivo(caminho):
    raiz = Path(current_app.config["PASTA_FRONTEND"])
    partes = [p for p in caminho.split("/") if p]
    if any(p.startswith(".") for p in partes):
        return pagina_404()
    alvo = safe_join(str(raiz), *partes) if partes else str(raiz)
    if alvo is None:
        return pagina_404()
    alvo = Path(alvo)
    if alvo.is_dir():
        if caminho and not caminho.endswith("/"):
            # destino montado só com as partes validadas: nunca vira "//outro-site"
            q = request.query_string.decode("latin-1")
            return redirect("/" + "/".join(partes) + "/" + ("?" + q if q else ""), 301)
        partes = partes + ["index.html"]
        if not (alvo / "index.html").is_file():
            return pagina_404()
    try:
        r = send_from_directory(raiz, "/".join(partes), conditional=True, max_age=None)
    except NotFound:
        return pagina_404()
    if "?v=" in request.full_path or request.path.startswith(CACHE_LONGO):
        r.headers["Cache-Control"] = "public, max-age=3600"
    else:
        r.headers["Cache-Control"] = "no-cache"
    r.headers["Accept-Ranges"] = "bytes"
    return r
