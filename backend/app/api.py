"""Rotas da API (/api/...): só leitura, sempre JSON.

  GET /api/saude                       situação do serviço
  GET /api/repositorio                 dados completos usados pelas páginas do repositório (ETag + gzip)
  GET /api/trabalhos                   busca paginada: ?q= &tipo= &ano= &autor= &chave= &pdf=0|1 &pagina= &por_pagina=
  GET /api/trabalhos/<id>              ficha de um trabalho (ids antigos de duplicatas levam ao registro que ficou)
  GET /api/autores                     busca paginada: ?q= &pagina= &por_pagina=
  GET /api/autores/<id>                autor e seus trabalhos
  GET /api/tipos                       tipos de trabalho
  GET /api/palavras-chave              palavras-chave
  GET /api/modalidades                 modalidades esportivas (filtro do repositório)
  GET /api/producao                    publicações do projeto
  GET /api/mdp                         conteúdo do Modelo de Desenvolvimento Paradesportivo
  GET /api/modelo                      resumo do modelo
"""
import re

from flask import Blueprint, Response, current_app, jsonify, request

from .dados import DadoAusente

bp = Blueprint("api", __name__, url_prefix="/api")
_CONTROLE = re.compile(r"[\x00-\x1f\x7f]")


class Invalido(Exception):
    pass


def base():
    return current_app.extensions["pd_dados"]


def inteiro(nome, padrao=None, minimo=None, maximo=None):
    v = request.args.get(nome)
    if v is None or v == "":
        return padrao
    if not re.fullmatch(r"\d{1,9}", v):
        raise Invalido(f"Parâmetro '{nome}' deve ser um número inteiro positivo.")
    n = int(v)
    if (minimo is not None and n < minimo) or (maximo is not None and n > maximo):
        raise Invalido(f"Parâmetro '{nome}' fora do intervalo permitido.")
    return n


def texto(nome):
    v = request.args.get(nome, "")
    if len(v) > current_app.config["MAX_BUSCA"]:
        raise Invalido(f"Parâmetro '{nome}' longo demais.")
    return _CONTROLE.sub(" ", v).strip()


def paginacao():
    return inteiro("pagina", 1, 1, 100000), inteiro("por_pagina", 20, 1, current_app.config["MAX_POR_PAGINA"])


@bp.errorhandler(Invalido)
def _invalido(e):
    return jsonify(erro=str(e), status=400), 400


@bp.errorhandler(DadoAusente)
def _ausente(e):
    current_app.logger.error("arquivo de dados ausente: %s", e)
    return jsonify(erro="Dados indisponíveis no momento.", status=503), 503


@bp.get("/saude")
def saude():
    return jsonify(status="ok")


@bp.get("/repositorio")
def repositorio():
    corpo, comprimido, etag = base().repositorio_bytes()
    if request.if_none_match and etag in request.if_none_match:
        r = Response(status=304)
    else:
        usa_gzip = "gzip" in request.headers.get("Accept-Encoding", "").lower()
        r = Response(comprimido if usa_gzip else corpo, mimetype="application/json")
        if usa_gzip:
            r.headers["Content-Encoding"] = "gzip"
    r.set_etag(etag)
    r.headers["Vary"] = "Accept-Encoding"
    r.headers["Cache-Control"] = "no-cache"
    return r


@bp.get("/trabalhos")
def trabalhos():
    pagina, por_pagina = paginacao()
    pdf = request.args.get("pdf")
    if pdf not in (None, "", "0", "1"):
        raise Invalido("Parâmetro 'pdf' deve ser 0 ou 1.")
    return jsonify(base().busca_trabalhos(
        q=texto("q"), tipo=inteiro("tipo"), ano=inteiro("ano", None, 1000, 2999), autor=inteiro("autor"),
        chave=inteiro("chave"), pdf=None if pdf in (None, "") else pdf == "1", pagina=pagina, por_pagina=por_pagina))


@bp.get("/trabalhos/<int:tid>")
def trabalho(tid):
    w, antigo = base().trabalho(tid)
    if w is None:
        return jsonify(erro="Trabalho não encontrado.", status=404), 404
    d = base().detalhe_trabalho(w)
    if antigo is not None:
        d["redirecionado_de"] = antigo
    return jsonify(d)


@bp.get("/autores")
def autores():
    pagina, por_pagina = paginacao()
    return jsonify(base().busca_autores(texto("q"), pagina, por_pagina))


@bp.get("/autores/<int:aid>")
def autor(aid):
    a = base().autor(aid)
    if a is None:
        return jsonify(erro="Autor não encontrado.", status=404), 404
    return jsonify(a)


@bp.get("/tipos")
def tipos():
    return jsonify(base().tipos())


@bp.get("/palavras-chave")
def palavras_chave():
    return jsonify(base().palavras_chave())


@bp.get("/modalidades")
def modalidades():
    return jsonify(base().modalidades())


@bp.get("/producao")
def producao():
    return jsonify(base().producao())


@bp.get("/mdp")
def mdp():
    return jsonify(base().mdp())


@bp.get("/modelo")
def modelo():
    return jsonify(base().modelo())


@bp.route("/", defaults={"resto": ""}, methods=["GET", "HEAD"])
@bp.route("/<path:resto>", methods=["GET", "HEAD"])
def nao_existe(resto):
    return jsonify(erro="Rota não encontrada.", status=404), 404
