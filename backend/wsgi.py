"""Ponto de entrada WSGI para servidores de produção (gunicorn).

    gunicorn --chdir backend wsgi:app

Usa as mesmas variáveis PD_* de app/config.py. Compatível com Python 3.8+.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from app import create_app  # noqa: E402

app = create_app()
