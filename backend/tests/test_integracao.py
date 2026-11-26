"""Integração com a base real (backend/data) e o frontend gerado (frontend/site). Pulado se não existirem."""
import json
import sys
import unittest
from pathlib import Path

BACKEND = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND))

from app import create_app  # noqa: E402

DADOS = BACKEND / "data"
FRONT = BACKEND.parent / "frontend" / "site"


@unittest.skipUnless((DADOS / "trabalhos.json").exists() and (FRONT / "index.html").exists(), "base real ausente")
class TestBaseReal(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c = create_app({"TESTING": True, "PASTA_DADOS": DADOS, "PASTA_FRONTEND": FRONT, "LIMITE_API": 0,
                            "USUARIO": "", "SENHA": ""}).test_client()
        cls.trabs = json.loads((DADOS / "trabalhos.json").read_text(encoding="utf-8"))

    def test_repositorio_tem_todos_os_trabalhos(self):
        j = self.c.get("/api/repositorio").get_json()
        self.assertEqual(len(j["trabalhos"]), len(self.trabs))
        # o frontend (pd-repositorio.js) depende destes campos
        for w in j["trabalhos"][:200]:
            self.assertIsInstance(w["id"], int)
            self.assertIsInstance(w["t"], str)
            self.assertIsInstance(w["a"], list)
        self.assertGreater(len(j["autores"]), 1000)
        self.assertTrue(j["origem"].startswith("https://"))

    def test_paginas_do_repositorio_usam_a_api_e_nao_ha_dados_no_frontend(self):
        for p in ("repositorio/titulo.html", "repositorio/trabalho.html", "repositorio/autor.html"):
            html = (FRONT / p).read_text(encoding="utf-8")
            self.assertIn("pd-dados.js", html, p)
            self.assertNotIn("data/trabalhos.js", html, p)
        self.assertFalse((FRONT / "data").exists(), "frontend/site/data não deveria existir")
        self.assertEqual(list(FRONT.rglob("*.csv")), [])

    def test_todas_as_paginas_principais_respondem(self):
        for p in ("/", "/index.en.html", "/index.es.html", "/mdp.html", "/producao/", "/repositorio/", "/projeto.html",
                  "/contato.html", "/offline/pd-dados.js", "/offline/pd-repositorio.js", "/css/pd.css"):
            self.assertEqual(self.c.get(p).status_code, 200, p)

    def test_busca_real(self):
        j = self.c.get("/api/trabalhos?q=goalball&por_pagina=5").get_json()
        self.assertGreater(j["total"], 10)
        self.assertEqual(len(j["itens"]), 5)


if __name__ == "__main__":
    unittest.main()
