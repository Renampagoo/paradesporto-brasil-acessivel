"""Inicia o backend (API + frontend) do Paradesporto Brasil + Acessível.

    python -P backend/run.py                      # http://127.0.0.1:8765
    python -P backend/run.py --porta 8766
    python -P backend/run.py --host 0.0.0.0       # visível para outros aparelhos da rede local

Variáveis (opcionais): PD_USUARIO e PD_SENHA (senha HTTP Basic), PD_LIMITE_API (requisições/min por IP na API),
PD_PASTA_DADOS, PD_PASTA_FRONTEND, PD_ORIGEM_PDFS, PD_CONFIAR_PROXY. Veja backend/app/config.py.
"""
import argparse
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from werkzeug.serving import WSGIRequestHandler, run_simple  # noqa: E402


class Manipulador(WSGIRequestHandler):
    server_version = "Paradesporto"  # não revela Werkzeug nem a versão do Python
    sys_version = ""

    def version_string(self):
        return self.server_version


def main():
    ap = argparse.ArgumentParser(description="Backend do Paradesporto Brasil + Acessível (API + frontend).")
    ap.add_argument("--porta", type=int, default=int(os.environ.get("PD_PORTA", 8765)))
    ap.add_argument("--host", default=os.environ.get("PD_HOST", "127.0.0.1"),
                    help="127.0.0.1 (só este computador e o túnel, padrão) ou 0.0.0.0 (toda a rede local)")
    a = ap.parse_args()
    # ligado só em 127.0.0.1, quem chega é o próprio computador ou o túnel: dá para confiar no IP que o túnel informa
    if a.host == "127.0.0.1":
        os.environ.setdefault("PD_CONFIAR_PROXY", "1")

    from app import create_app
    app = create_app()
    front = Path(app.config["PASTA_FRONTEND"])
    if not (front / "index.html").exists():
        sys.exit(f"Não encontrei {front / 'index.html'}. Gere o site antes: python -P backend/gerador/build.py")
    print(f"Frontend: {front}")
    print(f"Dados:    {app.config['PASTA_DADOS']}")
    print(f"Abra http://localhost:{a.porta}/   (API em /api/saude)   Ctrl+C para parar")
    print("Senha: " + ("ativada (usuário " + app.config["USUARIO"] + ")" if app.config["SENHA"] else "desativada (site aberto)"))
    if a.host == "0.0.0.0":
        print("Atenção: o site está visível para outros aparelhos da rede local.")
    run_simple(a.host, a.porta, app, threaded=True, use_reloader=False, use_debugger=False, request_handler=Manipulador)


if __name__ == "__main__":
    main()
