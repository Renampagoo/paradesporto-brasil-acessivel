"""Dados e frontend de teste, pequenos e isolados numa pasta temporária (os testes não tocam na base real)."""
import csv
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

BACKEND = Path(__file__).resolve().parent.parent
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))

from flask.testing import FlaskClient  # noqa: E402

from app import create_app  # noqa: E402


class Cliente(FlaskClient):
    """Lê a resposta inteira e fecha o arquivo (evita avisos de arquivo aberto com send_file)."""

    def open(self, *a, **k):
        k.setdefault("buffered", True)
        return super().open(*a, **k)

TRABALHOS = [
    {"id": 1, "titulo": "CORRELAÇÃO ENTRE TESTES DE AGILIDADE NO HANDEBOL", "autores": "SILVA, A. | SOUZA, B.",
     "publicado_por": "Revista da Sobama", "ano": "2012", "volume": "13", "paginas": "43-48", "cidade_pais": "", "isbn": "",
     "url": "https://exemplo.org/1", "arquivo": "trabalhos/oa_1.pdf", "tipo_id": 1, "palavras_chave_ids": [10, 20],
     "ordem_titulo": 2, "autores_lista": [{"id": 100, "nome": "SILVA, A."}, {"id": 101, "nome": "SOUZA, B."}]},
    {"id": 2, "titulo": "GOALBALL E INCLUSÃO ESCOLAR", "autores": "SOUZA, B.", "publicado_por": "Anais do Congresso",
     "ano": "2020", "arquivo": "trabalhos/remoto.pdf", "tipo_id": 2, "palavras_chave_ids": [20], "ordem_titulo": 1,
     "autores_lista": [{"id": 101, "nome": "SOUZA, B."}]},
    {"id": 3, "titulo": "EDUCAÇÃO FÍSICA ADAPTADA", "autores": "LIMA, C.", "publicado_por": "", "ano": "",
     "tipo_id": 1, "palavras_chave_ids": [], "ordem_titulo": 3, "autores_lista": [{"id": 102, "nome": "LIMA, C."}]},
]
AUTORES = [("100", "SILVA, A.", "1", "0"), ("101", "SOUZA, B.", "2", "0"), ("102", "LIMA, C.", "1", "0")]
TIPOS = [("1", "Artigo", "Article", "Artículo", "2"), ("2", "Anais", "Proceedings", "Actas", "1")]
CHAVES = [("10", "HANDEBOL", "HANDBALL", "BALONMANO", "1"), ("20", "INCLUSÃO", "INCLUSION", "INCLUSIÓN", "2")]


def _csv(p, cab, linhas):
    with open(p, "w", encoding="utf-8-sig", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(cab)
        w.writerows(linhas)


def cria_ambiente(raiz):
    raiz = Path(raiz)
    dados, front = raiz / "dados", raiz / "frontend"
    dados.mkdir()
    (dados / "trabalhos.json").write_text(json.dumps(TRABALHOS, ensure_ascii=False), encoding="utf-8")
    _csv(dados / "autores.csv", ["id", "nome", "total_trabalhos", "homonimos"], AUTORES)
    _csv(dados / "tipos_trabalho.csv", ["id", "pt", "en", "es", "total"], TIPOS)
    _csv(dados / "palavras_chave.csv", ["id", "pt", "en", "es", "total"], CHAVES)
    (dados / "modalidades.json").write_text(json.dumps({"modalidades": [
        {"id": "natacao", "pt-br": "Natação", "en": "Swimming", "es": "Natación", "palavras_chave": [10], "titulo": ["NATACAO"]}]},
        ensure_ascii=False), encoding="utf-8")
    (dados / "redirecionamentos.json").write_text('{"99": 2}', encoding="utf-8")
    (dados / "producao.json").write_text('[{"id": 1, "titulo_pt": "Manual"}]', encoding="utf-8")
    (dados / "mdp.json").write_text('{"pt-br": {"titulo": "Modelo"}}', encoding="utf-8")
    (dados / "modelo.json").write_text('{"pt-br": {"titulo": "Modelo"}}', encoding="utf-8")
    # arquivo interno da pasta de dados que NUNCA deve sair pela API
    (dados / "pdfs_cache.json").write_text('{"segredo": "interno"}', encoding="utf-8")

    (front / "repositorio" / "trabalhos").mkdir(parents=True)
    (front / "css").mkdir()
    (front / "offline").mkdir()
    (front / "video").mkdir()
    (front / ".oculto").mkdir()
    (front / "index.html").write_text("<!DOCTYPE html><title>Início</title><h1>Início</h1>", encoding="utf-8")
    (front / "repositorio" / "index.html").write_text("<!DOCTYPE html><h1>Repositório</h1>", encoding="utf-8")
    (front / "repositorio" / "trabalhos" / "oa_1.pdf").write_bytes(b"%PDF-1.4 teste")
    (front / "css" / "pd.css").write_text("body{color:#000}", encoding="utf-8")
    (front / "offline" / "pd.js").write_text("console.log(1)", encoding="utf-8")
    (front / "video" / "libras.mp4").write_bytes(bytes(range(256)) * 4)  # 1024 bytes
    (front / ".env").write_text("SENHA=segredo", encoding="utf-8")
    (front / ".oculto" / "x.txt").write_text("oculto", encoding="utf-8")
    # arquivo fora do frontend: travessia de diretório não pode alcançá-lo
    (raiz / "fora.txt").write_text("fora do site", encoding="utf-8")
    return dados, front


class Caso(unittest.TestCase):
    """Cria um ambiente limpo por classe de teste e um app com limite de requisições desligado (salvo se o teste mudar)."""
    extra = {}

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix="pd_teste_")
        cls.dados, cls.front = cria_ambiente(cls.tmp)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def novo_app(self, **conf):
        c = {"TESTING": True, "PASTA_DADOS": self.dados, "PASTA_FRONTEND": self.front, "ORIGEM_PDFS": "https://origem.test/repositorio/",
             "LIMITE_API": 0, "USUARIO": "", "SENHA": "", "CONFIAR_PROXY": False}
        c.update(self.extra)
        c.update(conf)
        app = create_app(c)
        app.test_client_class = Cliente
        return app

    def setUp(self):
        self.app = self.novo_app()
        self.c = self.app.test_client()
