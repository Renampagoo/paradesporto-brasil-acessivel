"""Backend do Paradesporto Brasil + Acessível (Flask).

    from app import create_app
    app = create_app()                       # usa app/config.py (variáveis PD_*)
    app = create_app({"PASTA_DADOS": ...})   # nos testes
"""
from flask import Flask, jsonify, request

from . import api, seguranca, site
from .config import Config
from .dados import Base


def create_app(sobrescreve=None):
    app = Flask(__name__, static_folder=None)
    app.config.from_object(Config)
    if sobrescreve:
        app.config.update(sobrescreve)
    if app.config["SENHA"] and not app.config["USUARIO"]:
        raise RuntimeError("PD_SENHA foi definida sem PD_USUARIO.")
    app.json.ensure_ascii = False
    app.json.sort_keys = False
    app.url_map.strict_slashes = False
    app.extensions["pd_dados"] = Base(app.config["PASTA_DADOS"], app.config["PASTA_FRONTEND"], app.config["ORIGEM_PDFS"])

    seguranca.instalar(app)
    app.register_blueprint(api.bp)
    app.register_blueprint(site.bp)

    @app.errorhandler(404)
    def _404(e):
        if seguranca.eh_api():
            return jsonify(erro="Rota não encontrada.", status=404), 404
        return site.pagina_404()

    @app.errorhandler(405)
    def _405(e):
        return seguranca.erro(405, "Método não permitido.", Allow="GET, HEAD")

    @app.errorhandler(413)
    def _413(e):
        return seguranca.erro(413, "Requisição grande demais.")

    @app.errorhandler(500)
    def _500(e):
        # nunca mostra detalhes internos (pilha, caminhos) para quem acessa
        app.logger.exception("erro interno em %s", request.path)
        return seguranca.erro(500, "Erro interno.")

    return app
