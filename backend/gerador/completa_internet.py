"""
Completa dados faltantes das referências consultando bases públicas (plano aprovado em 21/11/2026).

    python -P backend/gerador/completa_internet.py            # todos os registros com aviso
    python -P backend/gerador/completa_internet.py --amostra 40

Fontes: OpenAlex, Crossref, Open Library, Google Books e BDTD (IBICT).
Só preenche campos VAZIOS e só aceita um resultado quando o título bate (>= 90%), o ano bate (±1)
e o sobrenome do primeiro autor confere. Dúvidas vão para data/pendentes_internet.csv.
Saídas: data/correcoes_internet.csv (campo, valor, fonte) e data/internet_cache.json (respostas guardadas).
Rode DEPOIS de corrige_referencias.py (aquele parte sempre da cópia original da base).
"""
import argparse
import csv
import datetime
import difflib
import json
import re
import shutil
import sys
import time
import unicodedata
import urllib.parse
import urllib.request
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data"
UA = {"User-Agent": "gemeo-offline-repositorio/1.0 (verificacao de referencias academicas)"}
ap = argparse.ArgumentParser()
ap.add_argument("--amostra", type=int, default=0)
args = ap.parse_args()

T = json.loads((DATA / "trabalhos.json").read_text(encoding="utf-8"))
cache_arq = DATA / "internet_cache.json"
CACHE = json.loads(cache_arq.read_text(encoding="utf-8")) if cache_arq.exists() else {}
LOG, PEND = [], []
n_req = 0


def ascii_up(s):
    return unicodedata.normalize("NFD", str(s or "")).encode("ascii", "ignore").decode().upper()


def norm(s):
    return re.sub(r"[^A-Z0-9]+", " ", ascii_up(s)).strip()


def sim(a, b):
    a, b = norm(a), norm(b)
    if not a or not b:
        return 0.0
    return difflib.SequenceMatcher(None, a, b).ratio()


def obter(url):
    """GET com cache e ritmo educado (~2 por segundo)."""
    global n_req
    if url in CACHE:
        return CACHE[url]
    dados = {"_erro": "limite de consultas (429)"}
    for tentativa in range(3):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=25) as r:
                dados = json.loads(r.read().decode("utf-8", "replace"))
            break
        except urllib.error.HTTPError as e:
            if e.code == 429:
                time.sleep(5 * (tentativa + 1))
                continue
            dados = {"_erro": e.code}
            break
        except Exception as e:  # rede, tempo esgotado, resposta inválida
            dados = {"_erro": str(e)[:80]}
            time.sleep(2)
    CACHE[url] = dados
    n_req += 1
    if n_req % 50 == 0:
        cache_arq.write_text(json.dumps(CACHE, ensure_ascii=False), encoding="utf-8")
        print(f"  ... {n_req} consultas", flush=True)
    time.sleep(0.45)
    return dados


def sobrenome(w):
    a = (w.get("autores_lista") or [{}])
    n = a[0].get("nome", "") if a else ""
    return norm(n.split(",")[0]) if n else ""


def autor_ok(w, nomes_fonte):
    s = sobrenome(w)
    if not s:
        return None  # sem autor para comparar
    alvo = " ".join(norm(n) for n in nomes_fonte[:3])
    return any(p in alvo.split() for p in s.split() if len(p) > 2)


def ano_ok(w, ano):
    a = str(w.get("ano") or "")
    if not a.isdigit() or not ano:
        return True
    return abs(int(a) - int(ano)) <= 1


def aceita(w, titulo, ano, nomes):
    s = sim(w["titulo"], titulo)
    au = autor_ok(w, nomes)
    if s >= 0.9 and ano_ok(w, ano) and au is not False and (au or s >= 0.96):
        return True, s
    return False, s


def preenche(w, campo, valor, fonte, motivo):
    if not str(valor or "").strip():
        return False
    if str(w.get(campo) or "").strip() and campo != "paginas_irregular":
        return False
    if campo == "paginas_irregular":
        campo = "paginas"
    LOG.append([w["id"], campo, w.get(campo) or "", valor, fonte, motivo])
    w[campo] = valor
    return True


# ---------------------------------------------------------------- fontes
def openalex(w):
    q = urllib.parse.quote(re.sub(r"[,:;!?()\"']", " ", w["titulo"])[:200])
    d = obter(f"https://api.openalex.org/works?filter=title.search:{q}&per-page=5")
    melhor = None
    for r in d.get("results", []) if isinstance(d, dict) else []:
        nomes = [a.get("author", {}).get("display_name", "") for a in r.get("authorships") or []]
        ok, s = aceita(w, r.get("title") or "", r.get("publication_year"), nomes)
        if ok and (not melhor or s > melhor[1]):
            melhor = (r, s)
        elif s >= 0.9 and not ok:
            PEND.append([w["id"], w["titulo"][:120], f"OpenAlex achou título parecido mas ano/autor não conferem: {r.get('id')}"])
    return melhor[0] if melhor else None


def crossref(w):
    q = urllib.parse.quote(f'{w["titulo"][:200]} {sobrenome(w)}')
    d = obter(f"https://api.crossref.org/works?query.bibliographic={q}&rows=3&select=DOI,title,volume,issue,page,ISBN,issued,author,container-title")
    for it in (d.get("message", {}).get("items", []) if isinstance(d, dict) else []):
        nomes = [f'{a.get("family", "")}' for a in it.get("author") or []]
        ano = (it.get("issued", {}).get("date-parts") or [[None]])[0][0]
        ok, _ = aceita(w, (it.get("title") or [""])[0], ano, nomes)
        if ok:
            return it
    return None


def isbn_livro(w):
    titulo = w["titulo"] if w.get("tipo_id") != 5 else (w.get("publicado_por") or w["titulo"])
    q = urllib.parse.urlencode({"title": titulo[:150], "author": sobrenome(w), "limit": 5})
    d = obter(f"https://openlibrary.org/search.json?{q}")
    for doc in d.get("docs", []) if isinstance(d, dict) else []:
        if sim(titulo, doc.get("title", "")) >= 0.9 and doc.get("isbn"):
            isbns = sorted(doc["isbn"], key=lambda x: -len(x))
            return isbns[0], "Open Library " + ("https://openlibrary.org" + doc.get("key", ""))
    q = urllib.parse.quote(f'intitle:{titulo[:120]}' + (f' inauthor:{sobrenome(w)}' if sobrenome(w) else ""))
    d = obter(f"https://www.googleapis.com/books/v1/volumes?q={q}&maxResults=5")
    for it in d.get("items", []) if isinstance(d, dict) else []:
        v = it.get("volumeInfo", {})
        ids = {x["type"]: x["identifier"] for x in v.get("industryIdentifiers", [])}
        if sim(titulo, v.get("title", "")) >= 0.9 and (ids.get("ISBN_13") or ids.get("ISBN_10")):
            return ids.get("ISBN_13") or ids.get("ISBN_10"), "Google Books " + v.get("infoLink", "")
    return None, None


def bdtd(w):
    q = urllib.parse.urlencode({"lookfor": w["titulo"][:200], "type": "Title", "limit": 5})
    d = obter(f"https://bdtd.ibict.br/vufind/api/v1/search?{q}")
    for r in d.get("records", []) if isinstance(d, dict) else []:
        nomes = list((r.get("authors") or {}).get("primary", {}).keys()) if isinstance(r.get("authors"), dict) else []
        ok, _ = aceita(w, r.get("title", ""), (r.get("publicationDates") or [None])[0], nomes)
        if ok:
            urls = [u.get("url") for u in r.get("urls") or [] if u.get("url")]
            if urls:
                return urls[0]
    return None


# ---------------------------------------------------------------- alvos
def alvos():
    out = []
    for w in T:
        if not (w.get("titulo") or "").strip():
            continue
        tp = w.get("tipo_id")
        falta = []
        if tp == 1 and not (str(w.get("volume") or "").strip() and str(w.get("paginas") or "").strip()):
            falta.append("artigo")
        if not (w.get("url") or "").strip() and not (w.get("arquivo") or "").strip():
            falta.append("link")
        if tp in (4, 5, 6) and not (w.get("isbn") or "").strip():
            falta.append("isbn")
        if not str(w.get("ano") or "").isdigit():
            falta.append("ano")
        p = (w.get("paginas") or "").strip()
        if p and re.search(r"[^\d\s\-–—A-Za-z]", p.replace(".", "")) or re.search(r"\d\.\d", p):
            falta.append("paginas")
        if falta:
            out.append((w, falta))
    return out


def main():
    bk = DATA / "backup" / ("antes_internet_" + datetime.date.today().strftime("%Y%m%d"))
    if not bk.exists():
        bk.mkdir(parents=True)
        for a in ("trabalhos.json", "trabalhos.csv"):
            shutil.copy2(DATA / a, bk / a)
    lista = alvos()
    if args.amostra:
        lista = lista[:: max(1, len(lista) // args.amostra)][: args.amostra]
    print(f"Registros a completar: {len(lista)}", flush=True)
    for k, (w, falta) in enumerate(lista, 1):
        achou = False
        tp = w.get("tipo_id")
        if any(f in falta for f in ("artigo", "link", "ano", "paginas")):
            r = openalex(w)
            if r:
                b = r.get("biblio") or {}
                fonte = "OpenAlex " + (r.get("id") or "")
                if "artigo" in falta or "paginas" in falta:
                    if b.get("volume"):
                        achou |= preenche(w, "volume", b["volume"] + (f' ({b["issue"]})' if b.get("issue") else ""), fonte, "volume da revista")
                    pg = b.get("first_page") and (b["first_page"] + (f'-{b["last_page"]}' if b.get("last_page") and b["last_page"] != b["first_page"] else ""))
                    if pg:
                        achou |= preenche(w, "paginas_irregular" if "paginas" in falta else "paginas", pg, fonte, "páginas")
                if "link" in falta:
                    oa = (r.get("best_oa_location") or {})
                    url = r.get("doi") or oa.get("pdf_url") or oa.get("landing_page_url") or (r.get("primary_location") or {}).get("landing_page_url")
                    achou |= preenche(w, "url", url, fonte, "link (DOI ou acesso aberto)")
                if "ano" in falta and r.get("publication_year"):
                    achou |= preenche(w, "ano", str(r["publication_year"]), fonte, "ano de publicação")
            if not achou and ("artigo" in falta or "link" in falta):
                it = crossref(w)
                if it:
                    fonte = "Crossref https://doi.org/" + it.get("DOI", "")
                    if "artigo" in falta:
                        if it.get("volume"):
                            achou |= preenche(w, "volume", it["volume"] + (f' ({it["issue"]})' if it.get("issue") else ""), fonte, "volume da revista")
                        achou |= preenche(w, "paginas", it.get("page"), fonte, "páginas")
                    if "link" in falta and it.get("DOI"):
                        achou |= preenche(w, "url", "https://doi.org/" + it["DOI"], fonte, "link (DOI)")
            if not achou and "link" in falta and tp in (8, 9, 10):
                u = bdtd(w)
                if u:
                    achou |= preenche(w, "url", u, "BDTD https://bdtd.ibict.br", "link da tese/dissertação/monografia")
        if "isbn" in falta:
            isbn, fonte = isbn_livro(w)
            if isbn:
                achou |= preenche(w, "isbn", isbn, fonte, "ISBN")
        if not achou:
            PEND.append([w["id"], w["titulo"][:120], "não encontrado com segurança: " + ", ".join(falta)])
        if k % 100 == 0:
            print(f"{k}/{len(lista)} registros, {len(LOG)} campos preenchidos", flush=True)
    cache_arq.write_text(json.dumps(CACHE, ensure_ascii=False), encoding="utf-8")
    if not args.amostra:
        (DATA / "trabalhos.json").write_text(json.dumps(T, ensure_ascii=False, indent=1), encoding="utf-8")
        cols = ["id", "titulo", "autores", "publicado_por", "ano", "volume", "paginas", "cidade_pais", "isbn", "url", "arquivo",
                "tipo_id", "palavras_chave_ids", "ordem_titulo"]
        with open(DATA / "trabalhos.csv", "w", encoding="utf-8-sig", newline="") as fh:
            wr = csv.writer(fh)
            wr.writerow(cols)
            for w in T:
                wr.writerow([";".join(map(str, w.get(c) or [])) if c == "palavras_chave_ids" else ("" if w.get(c) is None else w.get(c)) for c in cols])
    sufixo = "_amostra" if args.amostra else ""
    with open(DATA / f"correcoes_internet{sufixo}.csv", "w", encoding="utf-8-sig", newline="") as fh:
        wr = csv.writer(fh)
        wr.writerow(["registro", "campo", "antes", "depois", "fonte", "o que foi"])
        wr.writerows(LOG)
    with open(DATA / f"pendentes_internet{sufixo}.csv", "w", encoding="utf-8-sig", newline="") as fh:
        wr = csv.writer(fh)
        wr.writerow(["registro", "titulo", "situação"])
        wr.writerows(PEND)
    regs = len({l[0] for l in LOG})
    print(json.dumps({"registros_alvo": len(lista), "registros_completados": regs, "campos": len(LOG), "consultas": n_req,
                      "por_campo": dict(__import__("collections").Counter(l[1] for l in LOG))}, ensure_ascii=False))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
