"""Acesso aos dados (backend/data): leitura com cache e consultas usadas pela API.

Os arquivos são relidos sozinhos quando mudam no disco (por exemplo, depois de uma correção na base),
sem reiniciar o servidor. Só os conjuntos listados aqui são expostos; caches, logs e planilhas de
revisão da pasta data/ nunca saem pela API.
"""
import csv
import gzip
import hashlib
import json
import threading
import unicodedata
from pathlib import Path


class DadoAusente(Exception):
    """Um arquivo de dados necessário não existe."""


def normaliza(s):
    """Maiúsculas sem acentos, para buscar 'educacao' e achar 'EDUCAÇÃO'."""
    return unicodedata.normalize("NFD", str(s or "")).encode("ascii", "ignore").decode().upper()


def _int(v, padrao=None):
    try:
        return int(v)
    except (TypeError, ValueError):
        return padrao


class Base:
    def __init__(self, pasta_dados, pasta_frontend=None, origem_pdfs=""):
        self.pasta = Path(pasta_dados)
        self.front = Path(pasta_frontend) if pasta_frontend else None
        self.origem = origem_pdfs
        self._cache = {}
        self._trava = threading.Lock()

    # ---------------------------------------------------------------- leitura com cache
    def _mtime(self, nome):
        try:
            return (self.pasta / nome).stat().st_mtime_ns
        except FileNotFoundError:
            raise DadoAusente(nome) from None

    def _derivado(self, chave, arquivos, funcao):
        """Valor calculado a partir de `arquivos`, refeito só quando algum deles muda."""
        versao = tuple(self._mtime(a) for a in arquivos)
        with self._trava:
            c = self._cache.get(chave)
            if c and c[0] == versao:
                return c[1]
        valor = funcao()
        with self._trava:
            self._cache[chave] = (versao, valor)
        return valor

    def _json(self, nome):
        return self._derivado(("json", nome), (nome,), lambda: json.loads((self.pasta / nome).read_text(encoding="utf-8")))

    def _csv(self, nome):
        def ler():
            with open(self.pasta / nome, encoding="utf-8-sig", newline="") as fh:
                return list(csv.DictReader(fh))
        return self._derivado(("csv", nome), (nome,), ler)

    # ---------------------------------------------------------------- conjuntos
    def trabalhos(self):
        return self._json("trabalhos.json")

    def trabalhos_por_id(self):
        return self._derivado("trab_id", ("trabalhos.json",), lambda: {_int(w["id"]): w for w in self.trabalhos()})

    def redirecionamentos(self):
        try:
            return {str(k): int(v) for k, v in self._json("redirecionamentos.json").items()}
        except DadoAusente:
            return {}

    def autores(self):
        return self._derivado("autores", ("autores.csv",), lambda: [
            {"id": int(a["id"]), "nome": a["nome"], "total": _int(a.get("total_trabalhos"), 0)} for a in self._csv("autores.csv")])

    def autores_por_id(self):
        return self._derivado("aut_id", ("autores.csv",), lambda: {a["id"]: a for a in self.autores()})

    def tipos(self):
        return self._derivado("tipos", ("tipos_trabalho.csv",), lambda: [
            {"id": int(t["id"]), "pt-br": t["pt"], "en": t["en"], "es": t["es"], "total": _int(t.get("total"), 0)}
            for t in self._csv("tipos_trabalho.csv")])

    def palavras_chave(self):
        return self._derivado("chaves", ("palavras_chave.csv",), lambda: [
            {"id": int(k["id"]), "pt-br": k["pt"], "en": k["en"], "es": k["es"], "total": _int(k.get("total"), 0)}
            for k in self._csv("palavras_chave.csv")])

    def modalidades(self):
        """Modalidades esportivas do filtro do repositório (palavras-chave e termos de título de cada uma)."""
        try:
            return self._json("modalidades.json").get("modalidades", [])
        except DadoAusente:
            return []

    def producao(self):
        return self._json("producao.json")

    def mdp(self):
        return self._json("mdp.json")

    def modelo(self):
        return self._json("modelo.json")

    # ---------------------------------------------------------------- repositório (formato compacto do frontend)
    def _pdf_local(self, arquivo):
        return bool(arquivo and self.front and (self.front / "repositorio" / arquivo).is_file())

    def _compacto(self, w):
        """t=título a=ids de autores y=ano tp=tipo c=palavras-chave o=ordem alfabética pub vol pag cid isbn url arq loc"""
        d = {"id": _int(w["id"]), "t": w["titulo"], "a": [x["id"] for x in (w.get("autores_lista") or []) if x.get("id")],
             "o": _int(w.get("ordem_titulo"), 0) or 0}
        for src, dst in (("ano", "y"), ("tipo_id", "tp"), ("publicado_por", "pub"), ("isbn", "isbn"), ("volume", "vol"),
                         ("paginas", "pag"), ("cidade_pais", "cid"), ("url", "url"), ("arquivo", "arq")):
            if w.get(src):
                d[dst] = str(w[src]) if src == "ano" else w[src]
        if w.get("palavras_chave_ids"):
            d["c"] = w["palavras_chave_ids"]
        if self._pdf_local(w.get("arquivo")):
            d["loc"] = 1
        return d

    def repositorio(self):
        """Tudo o que as páginas do repositório usam (antes ficava em frontend/site/data/*.js)."""
        arquivos = ("trabalhos.json", "autores.csv", "tipos_trabalho.csv", "palavras_chave.csv")

        def montar():
            trabs = sorted(self.trabalhos(), key=lambda w: (w.get("ordem_titulo") is None, _int(w.get("ordem_titulo"), 0) or 0))
            return {
                "trabalhos": [self._compacto(w) for w in trabs],
                "tipos": {t["id"]: {k: t[k] for k in ("pt-br", "en", "es")} for t in self.tipos()},
                "chaves": {k["id"]: {c: k[c] for c in ("pt-br", "en", "es")} for k in self.palavras_chave()},
                "origem": self.origem,
                "redir": self.redirecionamentos(),
                "autores": [[a["id"], a["nome"], a["total"]] for a in self.autores()],
            }
        return self._derivado("repositorio", arquivos, montar)

    def repositorio_bytes(self):
        """(json, json gzip, etag) do repositório, prontos para enviar."""
        arquivos = ("trabalhos.json", "autores.csv", "tipos_trabalho.csv", "palavras_chave.csv")

        def montar():
            corpo = json.dumps(self.repositorio(), ensure_ascii=False, separators=(",", ":")).encode("utf-8")
            return corpo, gzip.compress(corpo, 6), hashlib.sha256(corpo).hexdigest()[:32]
        return self._derivado("repositorio_bytes", arquivos, montar)

    # ---------------------------------------------------------------- consultas
    def resumo(self, w):
        aut = self.autores_por_id()
        return {"id": _int(w["id"]), "titulo": w["titulo"], "ano": str(w["ano"]) if w.get("ano") else None,
                "tipo_id": _int(w.get("tipo_id")),
                "autores": [{"id": x.get("id"), "nome": (aut.get(x.get("id")) or {}).get("nome", x.get("nome"))}
                            for x in (w.get("autores_lista") or [])],
                "publicado_por": w.get("publicado_por") or None, "pdf": bool(w.get("arquivo"))}

    def _indice_busca(self):
        def montar():
            return [(w, normaliza(" ".join([w.get("titulo") or "", w.get("autores") or "", w.get("publicado_por") or ""])))
                    for w in sorted(self.trabalhos(), key=lambda w: _int(w.get("ordem_titulo"), 10 ** 9) or 10 ** 9)]
        return self._derivado("indice", ("trabalhos.json",), montar)

    def busca_trabalhos(self, q="", tipo=None, ano=None, autor=None, chave=None, pdf=None, pagina=1, por_pagina=20):
        termos = normaliza(q).split()
        res = []
        for w, texto in self._indice_busca():
            if termos and not all(t in texto for t in termos):
                continue
            if tipo is not None and _int(w.get("tipo_id")) != tipo:
                continue
            if ano is not None and str(w.get("ano") or "") != str(ano):
                continue
            if autor is not None and not any(x.get("id") == autor for x in (w.get("autores_lista") or [])):
                continue
            if chave is not None and chave not in (w.get("palavras_chave_ids") or []):
                continue
            if pdf is not None and bool(w.get("arquivo")) != pdf:
                continue
            res.append(w)
        ini = (pagina - 1) * por_pagina
        return {"total": len(res), "pagina": pagina, "por_pagina": por_pagina,
                "itens": [self.resumo(w) for w in res[ini:ini + por_pagina]]}

    def trabalho(self, tid):
        """(registro, id_original_se_redirecionado) ou (None, None)."""
        w = self.trabalhos_por_id().get(tid)
        if w is not None:
            return w, None
        novo = self.redirecionamentos().get(str(tid))
        if novo is not None and novo in self.trabalhos_por_id():
            return self.trabalhos_por_id()[novo], tid
        return None, None

    def detalhe_trabalho(self, w):
        d = self.resumo(w)
        d.update({k: w.get(k) or None for k in ("volume", "paginas", "cidade_pais", "isbn", "url")})
        d["palavras_chave_ids"] = list(w.get("palavras_chave_ids") or [])
        arq = w.get("arquivo")
        d["pdf_url"] = (f"/repositorio/{arq}" if self._pdf_local(arq) else self.origem + arq) if arq else None
        return d

    def busca_autores(self, q="", pagina=1, por_pagina=20):
        termos = normaliza(q).split()
        res = [a for a in self.autores() if not termos or all(t in normaliza(a["nome"]) for t in termos)]
        ini = (pagina - 1) * por_pagina
        return {"total": len(res), "pagina": pagina, "por_pagina": por_pagina, "itens": res[ini:ini + por_pagina]}

    def autor(self, aid):
        a = self.autores_por_id().get(aid)
        if not a:
            return None
        trabs = [self.resumo(w) for w in self.trabalhos() if any(x.get("id") == aid for x in (w.get("autores_lista") or []))]
        return {**a, "trabalhos": trabs}
