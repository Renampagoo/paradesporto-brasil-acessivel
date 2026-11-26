"""Passada extra para registros sem DOI: título no Crossref -> DOI -> Unpaywall / página do trabalho.

    python -P backend/gerador/busca_crossref_titulo.py [N]   # N = limite (teste); sem N roda tudo. Retomável.

Usado enquanto a cota diária do OpenAlex está esgotada (busca por título era só no OpenAlex).
Aceita o resultado do Crossref só com os critérios de busca_pdfs.aceita (título >= 90%, ano ±1, 1º autor).
Grava no mesmo relatório data/pdfs_busca_nova.csv e marca "Crossref-título tentado" em obs.
"""
import sys
import urllib.parse
from collections import Counter
from pathlib import Path

lim = int(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].isdigit() else 0
sys.argv = sys.argv[:1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import busca_pdfs as B  # noqa: E402

MARCA = "Crossref-título tentado"


def crossref_titulo(w):
    q = {"query.title": w["titulo"][:250], "rows": 5, "select": "DOI,title,author,issued,link"}
    sob = B.sobrenome(w)
    if sob:
        q["query.author"] = sob
    d = B.get_json("https://api.crossref.org/works?" + urllib.parse.urlencode(q), 0.5,
                   chave="crossref-tit:" + w["titulo"][:250] + "|" + (sob or ""))
    for it in ((d.get("message") or {}).get("items") or []) if isinstance(d, dict) else []:
        tit = " ".join(it.get("title") or [])
        ano = ((it.get("issued") or {}).get("date-parts") or [[None]])[0][0]
        nomes = [f'{a.get("family", "")}, {a.get("given", "")}' for a in it.get("author") or []]
        if B.aceita(w, tit, ano, nomes):
            return it
    return None


def main():
    T, _ = B.carrega()
    I = {str(w["id"]): w for w in T}
    rel = B.le_rel()
    alvo = [r for r in rel.values() if r["status"] in ("não encontrado",) and not r.get("doi")
            and MARCA not in (r.get("obs") or "")]
    if lim:
        alvo = alvo[:lim]
    print("Alvos:", len(alvo), flush=True)
    novos = Counter()
    for k, r in enumerate(alvo, 1):
        w = I[r["id"]]
        it = crossref_titulo(w)
        if it:
            doi = it["DOI"].lower()
            w2 = dict(w, url=((w.get("url") or "") + " https://doi.org/" + doi).strip())
            res = B.procura(w2, {})
            if res.get("local"):
                res = {}
            r["doi"] = doi
            if res.get("arquivo"):
                r.update({"status": "encontrado", "arquivo": res["arquivo"], "url": res["url"], "bytes": res.get("bytes", ""),
                          "fonte": "Crossref (título → DOI) + " + res["fonte"], "pagina": res.get("pagina", "")})
                novos["encontrado"] += 1
            elif res.get("status") == "paywall":
                r.update({"status": "paywall", "fonte": "Crossref (título → DOI) + " + res["fonte"]})
                novos["paywall"] += 1
            elif res.get("status") == "só página" and res.get("pagina"):
                r.update({"status": "só página", "pagina": res["pagina"], "fonte": "Crossref (título → DOI) + " + res["fonte"]})
                novos["só página"] += 1
            else:
                novos["DOI achado, sem PDF"] += 1
        else:
            novos["sem DOI no Crossref"] += 1
        r["obs"] = ((r.get("obs") or "") + " | " + MARCA).strip(" |")
        if k % 25 == 0 or k == len(alvo):
            B.grava_rel(rel)
            B.salva_cache()
            print(f"{k}/{len(alvo)}  {dict(novos)}", flush=True)
    B.grava_rel(rel)
    B.salva_cache()
    print("FIM", flush=True)


if __name__ == "__main__":
    main()
