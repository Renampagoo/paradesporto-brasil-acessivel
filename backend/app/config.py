"""Configuração do backend. Tudo pode ser trocado por variáveis de ambiente (PD_*) ou, nos testes, por create_app(...)."""
import os
from pathlib import Path

BACKEND = Path(__file__).resolve().parent.parent
RAIZ = BACKEND.parent


def _bool(v, padrao=False):
    if v is None:
        return padrao
    return str(v).strip().lower() in ("1", "true", "sim", "yes", "on")


class Config:
    # pastas
    PASTA_DADOS = Path(os.environ.get("PD_PASTA_DADOS", BACKEND / "data"))
    PASTA_FRONTEND = Path(os.environ.get("PD_PASTA_FRONTEND", RAIZ / "frontend" / "site"))
    # onde ficam os PDFs que não estão nesta cópia (site original)
    ORIGEM_PDFS = os.environ.get("PD_ORIGEM_PDFS", "https://paradesporto.unifesp.br/repositorio/")

    # senha opcional (HTTP Basic), recomendada quando o site for exposto por túnel
    USUARIO = os.environ.get("PD_USUARIO", "")
    SENHA = os.environ.get("PD_SENHA", "")

    # limite de requisições à API por IP (janela deslizante); 0 desliga
    LIMITE_API = int(os.environ.get("PD_LIMITE_API", 300))
    JANELA_LIMITE = int(os.environ.get("PD_JANELA_LIMITE", 60))
    # atrás de um túnel (cloudflared/ngrok) o IP real chega em CF-Connecting-IP / X-Forwarded-For.
    # Só confie nesses cabeçalhos se o servidor estiver ligado em 127.0.0.1 (apenas o túnel local chega até ele).
    CONFIAR_PROXY = _bool(os.environ.get("PD_CONFIAR_PROXY"), False)

    # limites de entrada
    MAX_URL = 2048
    MAX_BUSCA = 200
    MAX_POR_PAGINA = 100
    MAX_CONTENT_LENGTH = 1024  # só há rotas GET/HEAD: corpo de requisição não é aceito

    JSON_SORT_KEYS = False
    PROPAGATE_EXCEPTIONS = False
    TESTING = False
