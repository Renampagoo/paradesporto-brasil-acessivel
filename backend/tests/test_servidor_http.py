"""Segurança no servidor HTTP real (o mesmo de run.py), com requisições cruas: o caminho chega exatamente como enviado,
sem a normalização do cliente de teste do Flask."""
import http.client
import socket
import sys
import threading
from pathlib import Path

from base import Caso
from werkzeug.serving import make_server

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import run  # noqa: E402


class Silencioso(run.Manipulador):
    def log_message(self, *a):  # sem registro de acesso na saída dos testes
        pass


class TestServidorHttp(Caso):
    def setUp(self):
        super().setUp()
        self.srv = make_server("127.0.0.1", 0, self.app, threaded=True, request_handler=Silencioso)
        self.porta = self.srv.server_port
        self.t = threading.Thread(target=self.srv.serve_forever, daemon=True)
        self.t.start()

    def tearDown(self):
        self.srv.shutdown()
        self.srv.server_close()

    def cru(self, linha, cabecalhos=b""):
        """Envia uma requisição HTTP montada à mão e devolve (status, cabeçalhos+corpo em texto)."""
        with socket.create_connection(("127.0.0.1", self.porta), timeout=5) as s:
            s.sendall(linha + b"\r\nHost: localhost\r\nConnection: close\r\n" + cabecalhos + b"\r\n")
            dados = b""
            while True:
                b = s.recv(65536)
                if not b:
                    break
                dados += b
        status = int(dados.split(b" ", 2)[1]) if dados.startswith(b"HTTP/") else 0
        return status, dados.decode("utf-8", "replace")

    def test_cabecalho_server_nao_revela_versoes(self):
        c = http.client.HTTPConnection("127.0.0.1", self.porta, timeout=5)
        c.request("GET", "/api/saude")
        r = c.getresponse()
        self.assertEqual(r.status, 200)
        server = r.getheader("Server", "")
        self.assertNotIn("Werkzeug", server)
        self.assertNotIn("Python", server)
        c.close()

    def test_travessia_com_caminho_cru(self):
        for alvo in (b"/../fora.txt", b"/../../fora.txt", b"/css/../../fora.txt", b"/%2e%2e/fora.txt", b"/..%2ffora.txt",
                     b"/..\\fora.txt", b"/%2e%2e%5cfora.txt", b"/.env", b"/.oculto/x.txt", b"/%2eenv"):
            st, txt = self.cru(b"GET " + alvo + b" HTTP/1.1")
            self.assertIn(st, (400, 404), alvo)
            self.assertNotIn("fora do site", txt, alvo)
            self.assertNotIn("segredo", txt, alvo)

    def test_metodos_crus(self):
        for m in (b"POST", b"PUT", b"DELETE", b"TRACE", b"OPTIONS"):
            st, txt = self.cru(m + b" /api/saude HTTP/1.1", b"Content-Length: 0\r\n")
            self.assertEqual(st, 405, m)
            self.assertIn("Allow: GET, HEAD", txt, m)

    def test_requisicao_malformada_nao_derruba(self):
        for linha in (b"GET", b"\x00\x01\x02", b"GET /" + b"a" * 70000 + b" HTTP/1.1", b"GET / HTTP/9.9"):
            try:
                self.cru(linha)
            except OSError:
                pass  # o servidor pode fechar a conexão: o que importa é continuar no ar
        st, _ = self.cru(b"GET /api/saude HTTP/1.1")
        self.assertEqual(st, 200)

    def test_cabecalho_host_estranho_nao_gera_redirecionamento_externo(self):
        with socket.create_connection(("127.0.0.1", self.porta), timeout=5) as s:
            s.sendall(b"GET /repositorio HTTP/1.1\r\nHost: malicioso.example\r\nConnection: close\r\n\r\n")
            resp = s.recv(65536).decode("latin-1")
        loc = [l for l in resp.split("\r\n") if l.lower().startswith("location:")]
        self.assertTrue(loc and loc[0].split(":", 1)[1].strip().startswith("/repositorio/"), resp[:300])
