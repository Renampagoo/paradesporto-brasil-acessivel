"""Testes unitários das rotas da API (/api/...)."""
import gzip
import json

from base import Caso


class TestRotasApi(Caso):
    def get(self, url, **kw):
        r = self.c.get(url, **kw)
        return r, (r.get_json(silent=True) if r.mimetype == "application/json" else None)

    def test_saude(self):
        r, j = self.get("/api/saude")
        self.assertEqual((r.status_code, j), (200, {"status": "ok"}))

    def test_modalidades(self):
        r = self.c.get("/api/modalidades")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.get_json()[0]["id"], "natacao")
        self.assertEqual(r.get_json()[0]["palavras_chave"], [10])

    def test_repositorio_json(self):
        r, j = self.get("/api/repositorio")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(len(j["trabalhos"]), 3)
        self.assertTrue(r.headers["ETag"])
        self.assertEqual(r.headers["Cache-Control"], "no-cache")

    def test_repositorio_gzip(self):
        r = self.c.get("/api/repositorio", headers={"Accept-Encoding": "gzip, br"})
        self.assertEqual(r.headers["Content-Encoding"], "gzip")
        self.assertEqual(len(json.loads(gzip.decompress(r.data))["trabalhos"]), 3)
        self.assertIn("Accept-Encoding", r.headers["Vary"])

    def test_repositorio_304_com_etag(self):
        etag = self.c.get("/api/repositorio").headers["ETag"]
        r = self.c.get("/api/repositorio", headers={"If-None-Match": etag})
        self.assertEqual(r.status_code, 304)
        self.assertEqual(r.data, b"")

    def test_trabalhos_busca_e_filtros(self):
        r, j = self.get("/api/trabalhos?q=handebol")
        self.assertEqual((r.status_code, j["total"], j["itens"][0]["id"]), (200, 1, 1))
        self.assertEqual(self.get("/api/trabalhos?tipo=1&pdf=1")[1]["total"], 1)
        self.assertEqual(self.get("/api/trabalhos?autor=101&ano=2020")[1]["total"], 1)
        self.assertEqual(self.get("/api/trabalhos?chave=20")[1]["total"], 2)
        _, j = self.get("/api/trabalhos?por_pagina=1&pagina=2")
        self.assertEqual((j["pagina"], j["por_pagina"], len(j["itens"])), (2, 1, 1))

    def test_trabalhos_resumo_tem_campos(self):
        _, j = self.get("/api/trabalhos?q=goalball")
        self.assertEqual(set(j["itens"][0]), {"id", "titulo", "ano", "tipo_id", "autores", "publicado_por", "pdf"})

    def test_trabalhos_parametros_invalidos(self):
        for url in ("/api/trabalhos?pagina=0", "/api/trabalhos?pagina=-1", "/api/trabalhos?pagina=abc",
                    "/api/trabalhos?por_pagina=101", "/api/trabalhos?tipo=1.5", "/api/trabalhos?ano=99",
                    "/api/trabalhos?pdf=talvez", "/api/trabalhos?autor=1e3", "/api/trabalhos?pagina=9999999999"):
            r, j = self.get(url)
            self.assertEqual(r.status_code, 400, url)
            self.assertEqual(j["status"], 400)
            self.assertIn("erro", j)

    def test_trabalho_por_id(self):
        r, j = self.get("/api/trabalhos/1")
        self.assertEqual((r.status_code, j["id"], j["pdf_url"]), (200, 1, "/repositorio/trabalhos/oa_1.pdf"))
        self.assertEqual(j["palavras_chave_ids"], [10, 20])
        self.assertEqual(j["autores"][0], {"id": 100, "nome": "SILVA, A."})

    def test_trabalho_redirecionado(self):
        r, j = self.get("/api/trabalhos/99")
        self.assertEqual((r.status_code, j["id"], j["redirecionado_de"]), (200, 2, 99))

    def test_trabalho_inexistente_e_id_invalido(self):
        r, j = self.get("/api/trabalhos/4040")
        self.assertEqual((r.status_code, j["status"]), (404, 404))
        r, j = self.get("/api/trabalhos/abc")
        self.assertEqual(r.status_code, 404)
        self.assertEqual(r.mimetype, "application/json")

    def test_autores(self):
        r, j = self.get("/api/autores?q=lima")
        self.assertEqual((r.status_code, j["total"], j["itens"][0]["nome"]), (200, 1, "LIMA, C."))
        r, j = self.get("/api/autores/100")
        self.assertEqual((j["nome"], len(j["trabalhos"])), ("SILVA, A.", 1))
        self.assertEqual(self.get("/api/autores/9")[0].status_code, 404)

    def test_listas_e_conteudos(self):
        self.assertEqual(self.get("/api/tipos")[1][0]["pt-br"], "Artigo")
        self.assertEqual(self.get("/api/palavras-chave")[1][1]["es"], "INCLUSIÓN")
        self.assertEqual(self.get("/api/producao")[1][0]["titulo_pt"], "Manual")
        self.assertEqual(self.get("/api/mdp")[1]["pt-br"]["titulo"], "Modelo")
        self.assertEqual(self.get("/api/modelo")[0].status_code, 200)

    def test_rota_inexistente_da_api_responde_json(self):
        for url in ("/api", "/api/", "/api/nao-existe", "/api/trabalhos/1/extra"):
            r, j = self.get(url)
            self.assertEqual(r.status_code, 404, url)
            self.assertEqual(j["status"], 404, url)

    def test_head_funciona(self):
        r = self.c.head("/api/saude")
        self.assertEqual((r.status_code, r.data), (200, b""))

    def test_dados_ausentes_viram_503_sem_detalhes(self):
        app = self.novo_app(PASTA_DADOS=self.dados / "nao_existe")
        r = app.test_client().get("/api/trabalhos")
        self.assertEqual(r.status_code, 503)
        self.assertNotIn("nao_existe", r.get_data(as_text=True))  # não revela caminhos internos

    def test_json_em_utf8_sem_escape(self):
        r = self.c.get("/api/trabalhos/3")
        self.assertIn("EDUCAÇÃO".encode("utf-8"), r.data)
