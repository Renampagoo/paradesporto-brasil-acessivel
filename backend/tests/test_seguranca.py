"""Testes de segurança das rotas (API e frontend)."""
import base64
from unittest import mock

from base import Caso

from app.seguranca import Limitador

ROTAS = ["/", "/index.html", "/api/saude", "/api/trabalhos", "/api/trabalhos/1", "/api/repositorio", "/api/autores",
         "/repositorio/", "/nao-existe", "/api/nao-existe"]


class TestCabecalhos(Caso):
    def test_cabecalhos_de_seguranca_em_todas_as_rotas(self):
        for url in ROTAS:
            h = self.c.get(url).headers
            self.assertEqual(h["X-Content-Type-Options"], "nosniff", url)
            self.assertEqual(h["X-Frame-Options"], "SAMEORIGIN", url)
            self.assertEqual(h["Referrer-Policy"], "strict-origin-when-cross-origin", url)
            self.assertIn("default-src 'self'", h["Content-Security-Policy"], url)
            self.assertIn("object-src 'none'", h["Content-Security-Policy"], url)
            self.assertIn("frame-ancestors 'self'", h["Content-Security-Policy"], url)
            self.assertIn("camera=()", h["Permissions-Policy"], url)
            self.assertEqual(h["Cross-Origin-Opener-Policy"], "same-origin", url)
            self.assertNotIn("Server", h, url)

    def test_sem_cors_aberto(self):
        r = self.c.get("/api/repositorio", headers={"Origin": "https://malicioso.example"})
        self.assertNotIn("Access-Control-Allow-Origin", r.headers)

    def test_api_nao_indexada(self):
        self.assertEqual(self.c.get("/api/saude").headers["X-Robots-Tag"], "noindex")


class TestMetodos(Caso):
    def test_so_get_e_head(self):
        for url in ("/api/trabalhos", "/api/trabalhos/1", "/index.html", "/repositorio/"):
            for metodo in ("post", "put", "patch", "delete", "options"):
                r = getattr(self.c, metodo)(url)
                self.assertEqual(r.status_code, 405, f"{metodo} {url}")
                self.assertEqual(r.headers["Allow"], "GET, HEAD")

    def test_trace_e_metodos_estranhos(self):
        for m in ("TRACE", "CONNECT", "PROPFIND"):
            self.assertEqual(self.c.open("/api/saude", method=m).status_code, 405, m)

    def test_corpo_grande_recusado(self):
        r = self.c.post("/api/trabalhos", data=b"x" * 100000)
        self.assertEqual(r.status_code, 405)


class TestTravessiaDeDiretorio(Caso):
    def test_nao_sai_da_pasta_do_frontend(self):
        for url in ("/../fora.txt", "/..%2ffora.txt", "/%2e%2e/fora.txt", "/%2e%2e%2ffora.txt", "/css/../../fora.txt",
                    "/repositorio/..%2f..%2ffora.txt", "/....//fora.txt", "/%252e%252e/fora.txt"):
            r = self.c.get(url)
            self.assertIn(r.status_code, (400, 404), url)
            self.assertNotIn(b"fora do site", r.data, url)

    def test_barra_invertida_e_caminho_absoluto(self):
        for url in ("/..%5cfora.txt", "/css%5c..%5c..%5cfora.txt", "/C:/Windows/win.ini", "/c:%5cwindows%5cwin.ini",
                    "//etc/passwd", "/etc/passwd"):
            r = self.c.get(url)
            self.assertIn(r.status_code, (400, 404), url)
            self.assertNotIn(b"fora do site", r.data, url)

    def test_byte_nulo(self):
        r = self.c.get("/index.html%00.pdf")
        self.assertIn(r.status_code, (400, 404))

    def test_arquivos_e_pastas_ocultos(self):
        for url in ("/.env", "/.oculto/x.txt", "/repositorio/../.env", "/%2eenv"):
            r = self.c.get(url)
            self.assertEqual(r.status_code, 404, url)
            self.assertNotIn(b"segredo", r.data, url)
            self.assertNotIn(b"oculto", r.data.replace(b"Oculto", b""), url)

    def test_api_nao_expoe_arquivos_da_pasta_de_dados(self):
        for url in ("/api/pdfs_cache.json", "/api/../dados/pdfs_cache.json", "/api/repositorio/../pdfs_cache",
                    "/dados/pdfs_cache.json", "/api/trabalhos/..%2f..%2fpdfs_cache.json"):
            r = self.c.get(url)
            self.assertNotIn(b"interno", r.data, url)


class TestRedirecionamentoAberto(Caso):
    def test_nao_redireciona_para_outro_site(self):
        for url in ("//malicioso.example", "//malicioso.example/", "/%2f%2fmalicioso.example", "/\\malicioso.example",
                    "/%5c%5cmalicioso.example", "//repositorio"):
            r = self.c.get(url)
            loc = r.headers.get("Location", "")
            self.assertFalse(loc.startswith("//") or "malicioso" in loc, f"{url} -> {loc}")

    def test_redirecionamento_de_pasta_e_sempre_local(self):
        r = self.c.get("/repositorio?x=//malicioso.example")
        self.assertTrue(r.headers["Location"].startswith("/repositorio/?"))


class TestEntradas(Caso):
    def test_url_longa_414(self):
        self.assertEqual(self.c.get("/api/trabalhos?q=" + "a" * 3000).status_code, 414)

    def test_busca_longa_400(self):
        r = self.c.get("/api/trabalhos?q=" + "a" * 201)
        self.assertEqual(r.status_code, 400)

    def test_injecao_na_busca_nao_e_refletida_como_html(self):
        for q in ("<script>alert(1)</script>", "' OR 1=1 --", "${7*7}", "{{7*7}}", "../../etc/passwd", "%00"):
            r = self.c.get("/api/trabalhos", query_string={"q": q})
            self.assertEqual(r.status_code, 200, q)
            self.assertEqual(r.mimetype, "application/json", q)
            self.assertEqual(r.get_json()["total"], 0, q)
            self.assertNotIn(b"<script>", r.data)

    def test_caractere_invisivel_vira_busca_vazia(self):
        # U+202E (invers\u00e3o de texto) n\u00e3o tem letras: equivale a buscar tudo, sem erro
        r = self.c.get("/api/trabalhos", query_string={"q": "\u202e"})
        self.assertEqual((r.status_code, r.get_json()["total"]), (200, 3))

    def test_caracteres_de_controle_removidos(self):
        r = self.c.get("/api/trabalhos", query_string={"q": "goal\x00ball\x1b"})
        self.assertEqual(r.status_code, 200)

    def test_parametros_repetidos_e_desconhecidos(self):
        r = self.c.get("/api/trabalhos?tipo=1&tipo=2&xyz=1&__proto__=1")
        self.assertEqual(r.status_code, 200)

    def test_erro_interno_nao_vaza_detalhes(self):
        with mock.patch("app.dados.Base.busca_trabalhos", side_effect=RuntimeError("C:/segredo/caminho.py linha 42")), \
                self.assertLogs(self.app.logger, "ERROR") as log:
            r = self.c.get("/api/trabalhos")
        self.assertIn("segredo", "\n".join(log.output))  # o detalhe fica só no log do servidor
        self.assertEqual(r.status_code, 500)
        self.assertEqual(r.get_json(), {"erro": "Erro interno.", "status": 500})
        self.assertNotIn(b"segredo", r.data)
        self.assertNotIn(b"Traceback", r.data)


class TestSenha(Caso):
    extra = {"USUARIO": "equipe", "SENHA": "s3nh@-forte"}

    def auth(self, u, s):
        return {"Authorization": "Basic " + base64.b64encode(f"{u}:{s}".encode()).decode()}

    def test_sem_credencial_401(self):
        for url in ("/", "/api/saude", "/repositorio/trabalhos/oa_1.pdf"):
            r = self.c.get(url)
            self.assertEqual(r.status_code, 401, url)
            self.assertIn("Basic", r.headers["WWW-Authenticate"])
            self.assertNotIn(b"In\xc3\xadcio", r.data)

    def test_credencial_errada_ou_malformada_401(self):
        for h in (self.auth("equipe", "errada"), self.auth("outro", "s3nh@-forte"), self.auth("", ""),
                  {"Authorization": "Basic nao-e-base64!!"}, {"Authorization": "Bearer abc"}, {"Authorization": "Basic "},
                  {"Authorization": "Basic " + base64.b64encode(b"\xff\xfe").decode()}):
            self.assertEqual(self.c.get("/api/saude", headers=h).status_code, 401, h)

    def test_credencial_certa_200(self):
        self.assertEqual(self.c.get("/api/saude", headers=self.auth("equipe", "s3nh@-forte")).status_code, 200)
        self.assertEqual(self.c.get("/", headers=self.auth("equipe", "s3nh@-forte")).status_code, 200)

    def test_senha_com_dois_pontos(self):
        app = self.novo_app(SENHA="a:b:c")
        r = app.test_client().get("/api/saude", headers=self.auth("equipe", "a:b:c"))
        self.assertEqual(r.status_code, 200)

    def test_senha_sem_usuario_recusada(self):
        with self.assertRaises(RuntimeError):
            self.novo_app(USUARIO="", SENHA="x")


class TestLimiteDeRequisicoes(Caso):
    def test_429_depois_do_limite_e_so_na_api(self):
        c = self.novo_app(LIMITE_API=3, JANELA_LIMITE=60).test_client()
        self.assertEqual([c.get("/api/saude").status_code for _ in range(3)], [200, 200, 200])
        r = c.get("/api/saude")
        self.assertEqual(r.status_code, 429)
        self.assertGreaterEqual(int(r.headers["Retry-After"]), 1)
        self.assertEqual(r.get_json()["status"], 429)
        self.assertEqual(c.get("/index.html").status_code, 200)  # páginas e arquivos não entram no limite

    def test_ip_do_proxy_so_quando_configurado(self):
        # sem confiar no proxy, trocar o cabeçalho não escapa do limite
        c = self.novo_app(LIMITE_API=1, CONFIAR_PROXY=False).test_client()
        c.get("/api/saude", headers={"X-Forwarded-For": "1.1.1.1"})
        self.assertEqual(c.get("/api/saude", headers={"X-Forwarded-For": "2.2.2.2"}).status_code, 429)
        # atrás do túnel, cada visitante tem seu próprio limite
        c = self.novo_app(LIMITE_API=1, CONFIAR_PROXY=True).test_client()
        self.assertEqual(c.get("/api/saude", headers={"CF-Connecting-IP": "1.1.1.1"}).status_code, 200)
        self.assertEqual(c.get("/api/saude", headers={"CF-Connecting-IP": "2.2.2.2"}).status_code, 200)
        self.assertEqual(c.get("/api/saude", headers={"CF-Connecting-IP": "1.1.1.1"}).status_code, 429)

    def test_limitador_janela_deslizante(self):
        lim = Limitador(2, 10)
        self.assertTrue(lim.permite("a", 0)[0])
        self.assertTrue(lim.permite("a", 1)[0])
        ok, espera = lim.permite("a", 2)
        self.assertFalse(ok)
        self.assertEqual(espera, 9)
        self.assertTrue(lim.permite("a", 10.5)[0])  # a primeira saiu da janela
        self.assertTrue(lim.permite("b", 2)[0])  # outro IP tem limite próprio

    def test_limite_zero_desliga(self):
        lim = Limitador(0, 10)
        self.assertTrue(all(lim.permite("a", t)[0] for t in range(50)))
