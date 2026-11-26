"""Completa volume/páginas, ISBN, ano e páginas irregulares com MÉTODOS NOVOS (não repete completa_internet.py).

    python -P backend/gerador/completa_campos.py

Métodos (todos novos em relação a data/pendentes_internet.csv):
  1. DOI que já está no link do registro -> Crossref /works/{doi} e OpenAlex /works/doi:{doi} (fonte mais segura)
  2. título SEM subtítulo + sobrenome do 1º autor + ano (OpenAlex e Crossref)
  3. ISBN: título sem subtítulo no Google Books e Open Library (livro; capítulo usa o título do livro em publicado_por)
Critério: título >= 90% (ou >= 95% contra o título curto), ano ±1 e 1º autor conferindo. Só preenche campos vazios,
exceto páginas irregulares/invertidas, que são substituídas pelo valor da fonte do DOI.
Saídas: data/correcoes_campos.csv, data/pendentes_campos.csv, cache em data/campos_cache.json.
"""
import csv
import difflib
import json
import re
import sys
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from dados_io import DATA, UA, backup, carrega, grava, grava_log  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
CARQ = DATA / "campos_cache.json"
CACHE = json.loads(CARQ.read_text(encoding="utf-8")) if CARQ.exists() else {}
LOG, PEND = [], []


def ascii_up(s):
    return unicodedata.normalize("NFD", str(s or "")).encode("ascii", "ignore").decode().upper()


def norm(s):
    return re.sub(r"[^A-Z0-9]+", " ", ascii_up(s)).strip()


def sim(a, b):
    a, b = norm(a), norm(b)
    return difflib.SequenceMatcher(None, a, b).ratio() if a and b else 0.0


OA_KEY = ""
for _l in (DATA.parent / ".env").read_text(encoding="utf-8").splitlines():
    if _l.startswith("OPENALEX_API_KEY="):
        OA_KEY = _l.split("=", 1)[1].strip()


def transitorio(d):
    e = d.get("_erro") if isinstance(d, dict) else None
    return e is not None and (not isinstance(e, int) or e == 429 or e >= 500)


OA_OFF = False


def get(url):
    global OA_OFF
    if url in CACHE and not transitorio(CACHE[url]):
        return CACHE[url]
    if OA_OFF and "api.openalex.org" in url:
        return {"_erro": "openalex desligado"}
    real = url + ("&" if "?" in url else "?") + "api_key=" + OA_KEY if OA_KEY and "api.openalex.org" in url else url
    d = {"_erro": "?"}
    for t in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(real, headers={"User-Agent": UA}), timeout=30) as r:
                d = json.loads(r.read().decode("utf-8", "replace"))
            break
        except urllib.error.HTTPError as e:
            d = {"_erro": e.code}
            if "api.openalex.org" in url and e.code in (429, 503) and t >= 1:
                OA_OFF = True
                print("OpenAlex sem cota: seguindo pelos outros caminhos", flush=True)
                break
            if e.code == 429 and "googleapis" in url:
                break  # cota do Google Books esgotada: segue sem esperar
            if e.code in (429, 500, 502, 503):
                time.sleep(10 * (t + 1))
                continue
            break
        except Exception as e:  # noqa: BLE001
            d = {"_erro": str(e)[:80]}
            time.sleep(3)
    if not transitorio(d):
        CACHE[url] = d
    if len(CACHE) % 40 == 0:
        CARQ.write_text(json.dumps(CACHE, ensure_ascii=False), encoding="utf-8")
    time.sleep(0.8)
    return d


def sobrenome(w):
    a = w.get("autores_lista") or []
    return norm(a[0]["nome"].split(",")[0]) if a and a[0].get("nome") else ""


def autor_ok(w, nomes):
    s = sobrenome(w)
    if not s:
        return None
    alvo = " ".join(norm(n) for n in nomes[:4]).split()
    return any(p in alvo for p in s.split() if len(p) > 2)


def ano_ok(w, ano):
    a = str(w.get("ano") or "")
    return not a.isdigit() or not ano or abs(int(a) - int(ano)) <= 1


def curto(t):
    p = re.split(r"\s*[:?]\s+|\s+[-–]\s+|\.\s+", t.strip(), maxsplit=1)
    return p[0] if len(p) > 1 and len(p[0]) >= 15 else ""


def confere(w, titulo, ano, nomes, alvo=None):
    alvo = alvo or w["titulo"]
    s = sim(alvo, titulo)
    sc = sim(curto(alvo), titulo) if curto(alvo) else 0
    au = autor_ok(w, nomes)
    return (s >= 0.9 or (sc >= 0.95 and au)) and ano_ok(w, ano) and au is not False and (au or s >= 0.96)


def doi_de(u):
    m = re.search(r"(10\.\d{4,9}/[^\s?#;&]+)", urllib.parse.unquote(u or ""))
    return m.group(1).rstrip(".,)").lower() if m else ""


def log(w, campo, valor, fonte, motivo, substitui=False):
    valor = str(valor or "").strip()
    if not valor or (str(w.get(campo) or "").strip() and not substitui) or str(w.get(campo) or "").strip() == valor:
        return False
    LOG.append([w["id"], campo, w.get(campo) or "", valor, fonte, motivo])
    w[campo] = valor
    return True


def crossref_doi(doi):
    d = get(f"https://api.crossref.org/works/{urllib.parse.quote(doi)}")
    return d.get("message") if isinstance(d, dict) and d.get("message") else None


def openalex_doi(doi):
    d = get(f"https://api.openalex.org/works/doi:{urllib.parse.quote(doi)}")
    return d if isinstance(d, dict) and d.get("id") else None


def pag_openalex(b):
    if not b.get("first_page"):
        return ""
    return b["first_page"] + (f'-{b["last_page"]}' if b.get("last_page") and b["last_page"] != b["first_page"] else "")


def busca_variacoes(w):
    """Título sem subtítulo / 1º autor + ano: devolve ('openalex'|'crossref', registro) ou (None, None)."""
    tc = curto(w["titulo"]) or w["titulo"]
    ano = str(w.get("ano") or "")
    q = urllib.parse.quote(re.sub(r"[,:;!?()\"']", " ", tc)[:200])
    filtro = f"title.search:{q}" + (f",publication_year:{int(ano) - 1}-{int(ano) + 1}" if ano.isdigit() else "")
    d = get(f"https://api.openalex.org/works?filter={filtro}&per-page=8")
    for r in d.get("results", []) if isinstance(d, dict) else []:
        nomes = [a.get("author", {}).get("display_name", "") for a in r.get("authorships") or []]
        if confere(w, r.get("title") or "", r.get("publication_year"), nomes):
            return "openalex", r
    sb = sobrenome(w)
    params = {"query.bibliographic": tc[:200], "rows": 5,
              "select": "DOI,title,volume,issue,page,ISBN,issued,author,container-title"}
    if sb:
        params["query.author"] = sb
    if ano.isdigit():
        params["filter"] = f"from-pub-date:{int(ano) - 1},until-pub-date:{int(ano) + 1}"
    d = get("https://api.crossref.org/works?" + urllib.parse.urlencode(params))
    for it in (d.get("message", {}).get("items", []) if isinstance(d, dict) else []):
        nomes = [a.get("family", "") for a in it.get("author") or []]
        a = (it.get("issued", {}).get("date-parts") or [[None]])[0][0]
        if confere(w, (it.get("title") or [""])[0], a, nomes):
            return "crossref", it
    return None, None


def preenche_de(w, tipo, r, campos, substitui_pag=False):
    ok = False
    if tipo == "openalex":
        fonte = "OpenAlex " + r.get("id", "")
        b = r.get("biblio") or {}
        if "volume" in campos and b.get("volume"):
            ok |= log(w, "volume", b["volume"] + (f' ({b["issue"]})' if b.get("issue") else ""), fonte, "volume da revista")
        if "paginas" in campos:
            ok |= log(w, "paginas", pag_openalex(b), fonte, "páginas", substitui_pag)
        if "ano" in campos and r.get("publication_year"):
            ok |= log(w, "ano", r["publication_year"], fonte, "ano de publicação")
    else:
        fonte = "Crossref https://doi.org/" + r.get("DOI", "")
        if "volume" in campos and r.get("volume"):
            ok |= log(w, "volume", r["volume"] + (f' ({r["issue"]})' if r.get("issue") else ""), fonte, "volume da revista")
        if "paginas" in campos:
            ok |= log(w, "paginas", r.get("page"), fonte, "páginas", substitui_pag)
        if "ano" in campos:
            a = (r.get("issued", {}).get("date-parts") or [[None]])[0][0]
            ok |= log(w, "ano", a, fonte, "ano de publicação")
        if "isbn" in campos and r.get("ISBN"):
            ok |= log(w, "isbn", r["ISBN"][0], fonte, "ISBN")
    return ok


def isbn_variacoes(w):
    titulo = (w.get("publicado_por") if w.get("tipo_id") == 5 else w["titulo"]) or w["titulo"]
    for t in [x for x in (curto(titulo), titulo) if x]:
        q = urllib.parse.quote(f"intitle:{t[:120]}")
        d = get(f"https://www.googleapis.com/books/v1/volumes?q={q}&maxResults=8")
        for it in d.get("items", []) if isinstance(d, dict) else []:
            v = it.get("volumeInfo", {})
            ids = {x["type"]: x["identifier"] for x in v.get("industryIdentifiers", [])}
            isbn = ids.get("ISBN_13") or ids.get("ISBN_10")
            vt = v.get("title", "") + (": " + v["subtitle"] if v.get("subtitle") else "")
            if isbn and (sim(titulo, vt) >= 0.9 or sim(titulo, v.get("title", "")) >= 0.95) \
                    and ano_ok(w, (v.get("publishedDate") or "")[:4] or None) and autor_ok(w, v.get("authors") or []) is not False:
                return isbn, "Google Books " + v.get("infoLink", "")
        q = urllib.parse.urlencode({"title": t[:150], "limit": 8})
        d = get(f"https://openlibrary.org/search.json?{q}")
        for doc in d.get("docs", []) if isinstance(d, dict) else []:
            vt = doc.get("title", "") + (": " + doc["subtitle"] if doc.get("subtitle") else "")
            if doc.get("isbn") and (sim(titulo, vt) >= 0.9 or sim(titulo, doc.get("title", "")) >= 0.95) \
                    and autor_ok(w, doc.get("author_name") or []) is not False \
                    and ano_ok(w, doc.get("first_publish_year")):
                return sorted(doc["isbn"], key=lambda x: -len(x))[0], "Open Library https://openlibrary.org" + doc.get("key", "")
    return None, None


def main():
    T, AUT = carrega()
    backup("antes_campos_20261121")
    v = {r["id"]: set(r["codigos"].split()) for r in csv.DictReader(open(DATA / "verificacao_referencias.csv", encoding="utf-8-sig"))}
    alvo = [w for w in T if v.get(str(w["id"]), set()) & {"A04", "A05", "A01", "A11", "E07", "E05"}]
    print("Registros:", len(alvo))
    for k, w in enumerate(alvo, 1):
        c = v[str(w["id"])]
        campos = set()
        if "A04" in c:
            campos |= {x for x in ("volume", "paginas") if not str(w.get(x) or "").strip()}
        if "A01" in c:
            campos.add("ano")
        irregular = bool(c & {"A11", "E07"})
        if irregular:
            campos.add("paginas")
        achou = False
        doi = doi_de(w.get("url"))
        if doi and campos:
            cr = crossref_doi(doi)
            if cr and sim(w["titulo"], (cr.get("title") or [""])[0]) >= 0.8:
                achou |= preenche_de(w, "crossref", cr, campos, irregular)
            falta = {x for x in campos if not str(w.get(x) or "").strip()} | ({"paginas"} if irregular and not achou else set())
            if falta:
                oa = openalex_doi(doi)
                if oa and sim(w["titulo"], oa.get("title") or "") >= 0.8:
                    achou |= preenche_de(w, "openalex", oa, falta, irregular)
            if "E05" in c and cr:
                nomes = [f'{a.get("family", "")}, {a.get("given", "")}' for a in cr.get("author") or []]
                PEND.append([w["id"], w["titulo"][:120], "autor repetido: Crossref lista " + " | ".join(nomes), "DOI " + doi])
        if campos and not achou and not irregular:
            tipo, r = busca_variacoes(w)
            if r:
                achou |= preenche_de(w, tipo, r, campos)
        if "A05" in c and not str(w.get("isbn") or "").strip():
            isbn, fonte = isbn_variacoes(w)
            if isbn:
                achou |= log(w, "isbn", isbn, fonte, "ISBN (busca por título sem subtítulo)")
        if not achou:
            PEND.append([w["id"], w["titulo"][:120], "não encontrado com segurança: " + " ".join(sorted(c & {"A04", "A05", "A01", "A11", "E07"})),
                         "DOI direto no Crossref/OpenAlex; título sem subtítulo + autor + ano; Google Books/Open Library"])
        if k % 50 == 0:
            print(f"{k}/{len(alvo)}  {len(LOG)} campos", flush=True)
    CARQ.write_text(json.dumps(CACHE, ensure_ascii=False), encoding="utf-8")
    grava(T)
    grava_log("correcoes_campos.csv", LOG)
    grava_log("pendentes_campos.csv", PEND, ["registro", "titulo", "situação", "métodos tentados"])
    from collections import Counter
    print(json.dumps({"campos": len(LOG), "registros": len({l[0] for l in LOG}), "por_campo": Counter(l[1] for l in LOG)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
