"""Testes unitários da entrega dos arquivos do frontend."""
from base import Caso


class TestSite(Caso):
    def test_pagina_inicial(self):
        r = self.c.get("/")
        self.assertEqual(r.status_code, 200)
        self.assertIn(b"<h1>In", r.data)
        self.assertEqual(r.mimetype, "text/html")
        self.assertEqual(r.headers["Cache-Control"], "no-cache")

    def test_pasta_redireciona_para_barra_e_entrega_index(self):
        r = self.c.get("/repositorio")
        self.assertEqual(r.status_code, 301)
        self.assertEqual(r.headers["Location"], "/repositorio/")
        r = self.c.get("/repositorio/")
        self.assertEqual((r.status_code, b"Reposit" in r.data), (200, True))

    def test_redireciono_mantem_parametros(self):
        r = self.c.get("/repositorio?q=goalball")
        self.assertEqual(r.headers["Location"], "/repositorio/?q=goalball")

    def test_pasta_sem_index_404(self):
        self.assertEqual(self.c.get("/css/").status_code, 404)

    def test_tipos_de_arquivo(self):
        self.assertEqual(self.c.get("/offline/pd.js").mimetype, "text/javascript")
        self.assertEqual(self.c.get("/css/pd.css").mimetype, "text/css")
        self.assertEqual(self.c.get("/repositorio/trabalhos/oa_1.pdf").mimetype, "application/pdf")

    def test_cache_longo_para_arquivos_versionados_e_midia(self):
        self.assertEqual(self.c.get("/css/pd.css?v=abc").headers["Cache-Control"], "public, max-age=3600")
        self.assertEqual(self.c.get("/video/libras.mp4").headers["Cache-Control"], "public, max-age=3600")
        self.assertEqual(self.c.get("/css/pd.css").headers["Cache-Control"], "no-cache")

    def test_range_parcial(self):
        r = self.c.get("/video/libras.mp4", headers={"Range": "bytes=10-19"})
        self.assertEqual(r.status_code, 206)
        self.assertEqual(r.data, bytes(range(10, 20)))
        self.assertEqual(r.headers["Content-Range"], "bytes 10-19/1024")
        self.assertEqual(r.headers["Accept-Ranges"], "bytes")

    def test_range_do_fim(self):
        r = self.c.get("/video/libras.mp4", headers={"Range": "bytes=-4"})
        self.assertEqual((r.status_code, r.data), (206, bytes([252, 253, 254, 255])))

    def test_range_invalido_416(self):
        r = self.c.get("/video/libras.mp4", headers={"Range": "bytes=5000-6000"})
        self.assertEqual(r.status_code, 416)

    def test_condicional_304(self):
        r = self.c.get("/css/pd.css")
        r2 = self.c.get("/css/pd.css", headers={"If-None-Match": r.headers["ETag"]})
        self.assertEqual(r2.status_code, 304)

    def test_404_em_html(self):
        r = self.c.get("/nao-existe.html")
        self.assertEqual(r.status_code, 404)
        self.assertEqual(r.mimetype, "text/html")
        self.assertIn("Página não encontrada".encode(), r.data)

    def test_head(self):
        r = self.c.head("/index.html")
        self.assertEqual((r.status_code, r.data), (200, b""))
