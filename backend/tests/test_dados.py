"""Testes unitários da camada de dados (app/dados.py)."""
import json
import os
import time

from base import Caso

from app.dados import Base, DadoAusente, normaliza


class TestNormaliza(Caso):
    def test_tira_acentos_e_poe_maiusculas(self):
        self.assertEqual(normaliza("Educação Física"), "EDUCACAO FISICA")

    def test_none_vira_vazio(self):
        self.assertEqual(normaliza(None), "")


class TestBase(Caso):
    def setUp(self):
        self.b = Base(self.dados, self.front, "https://origem.test/repositorio/")

    def test_repositorio_formato_compacto(self):
        r = self.b.repositorio()
        self.assertEqual(set(r), {"trabalhos", "tipos", "chaves", "origem", "redir", "autores"})
        # ordenado pela ordem alfabética do site (ordem_titulo)
        self.assertEqual([w["id"] for w in r["trabalhos"]], [2, 1, 3])
        w1 = next(w for w in r["trabalhos"] if w["id"] == 1)
        self.assertEqual(w1["t"], "CORRELAÇÃO ENTRE TESTES DE AGILIDADE NO HANDEBOL")
        self.assertEqual(w1["a"], [100, 101])
        self.assertEqual(w1["y"], "2012")
        self.assertEqual(w1["c"], [10, 20])
        self.assertEqual(w1["loc"], 1)  # o PDF existe no frontend
        w2 = next(w for w in r["trabalhos"] if w["id"] == 2)
        self.assertNotIn("loc", w2)  # PDF só no site original
        w3 = next(w for w in r["trabalhos"] if w["id"] == 3)
        self.assertNotIn("y", w3)  # campos vazios não são enviados
        self.assertEqual(r["autores"][0], [100, "SILVA, A.", 1])
        self.assertEqual(r["redir"], {"99": 2})
        self.assertEqual(r["tipos"][1]["en"], "Article")

    def test_repositorio_bytes_gzip_e_etag(self):
        import gzip
        corpo, comp, etag = self.b.repositorio_bytes()
        self.assertEqual(gzip.decompress(comp), corpo)
        self.assertEqual(json.loads(corpo)["origem"], "https://origem.test/repositorio/")
        self.assertEqual(len(etag), 32)

    def test_cache_relido_quando_arquivo_muda(self):
        self.assertEqual(len(self.b.trabalhos()), 3)
        p = self.dados / "trabalhos.json"
        original = p.read_text(encoding="utf-8")
        try:
            dados = json.loads(original)[:1]
            p.write_text(json.dumps(dados), encoding="utf-8")
            st = p.stat()
            os.utime(p, ns=(st.st_atime_ns, st.st_mtime_ns + 1_000_000_000))
            self.assertEqual(len(self.b.trabalhos()), 1)
            self.assertEqual(len(self.b.repositorio()["trabalhos"]), 1)
        finally:
            p.write_text(original, encoding="utf-8")
            os.utime(p, ns=(time.time_ns(), time.time_ns() + 2_000_000_000))

    def test_cache_reaproveitado(self):
        self.assertIs(self.b.trabalhos(), self.b.trabalhos())

    def test_busca_sem_acento_e_por_varios_termos(self):
        r = self.b.busca_trabalhos("educacao fisica")
        self.assertEqual([w["id"] for w in r["itens"]], [3])
        r = self.b.busca_trabalhos("souza goalball")
        self.assertEqual([w["id"] for w in r["itens"]], [2])

    def test_busca_filtros(self):
        self.assertEqual(self.b.busca_trabalhos(tipo=1)["total"], 2)
        self.assertEqual(self.b.busca_trabalhos(ano=2020)["total"], 1)
        self.assertEqual(self.b.busca_trabalhos(autor=101)["total"], 2)
        self.assertEqual(self.b.busca_trabalhos(chave=10)["total"], 1)
        self.assertEqual(self.b.busca_trabalhos(pdf=False)["total"], 1)
        self.assertEqual(self.b.busca_trabalhos(q="nada que exista")["total"], 0)

    def test_busca_paginacao(self):
        r = self.b.busca_trabalhos(pagina=2, por_pagina=2)
        self.assertEqual((r["total"], r["pagina"], len(r["itens"])), (3, 2, 1))
        self.assertEqual(self.b.busca_trabalhos(pagina=9, por_pagina=2)["itens"], [])

    def test_trabalho_e_redirecionamento(self):
        w, antigo = self.b.trabalho(1)
        self.assertEqual((w["id"], antigo), (1, None))
        w, antigo = self.b.trabalho(99)  # duplicata unida ao registro 2
        self.assertEqual((w["id"], antigo), (2, 99))
        self.assertEqual(self.b.trabalho(12345), (None, None))

    def test_detalhe_pdf_local_ou_remoto(self):
        self.assertEqual(self.b.detalhe_trabalho(self.b.trabalho(1)[0])["pdf_url"], "/repositorio/trabalhos/oa_1.pdf")
        self.assertEqual(self.b.detalhe_trabalho(self.b.trabalho(2)[0])["pdf_url"], "https://origem.test/repositorio/trabalhos/remoto.pdf")
        self.assertIsNone(self.b.detalhe_trabalho(self.b.trabalho(3)[0])["pdf_url"])

    def test_autores(self):
        self.assertEqual(self.b.busca_autores("souza")["itens"][0]["id"], 101)
        a = self.b.autor(101)
        self.assertEqual(a["nome"], "SOUZA, B.")
        self.assertEqual({w["id"] for w in a["trabalhos"]}, {1, 2})
        self.assertIsNone(self.b.autor(555))

    def test_dado_ausente(self):
        b = Base(self.dados / "nao_existe", self.front)
        with self.assertRaises(DadoAusente):
            b.trabalhos()

    def test_sem_redirecionamentos_nao_quebra(self):
        b = Base(self.tmp, self.front)  # pasta sem redirecionamentos.json
        self.assertEqual(b.redirecionamentos(), {})
