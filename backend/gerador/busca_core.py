"""Segunda passada de busca de PDFs no CORE (core.ac.uk) para o que busca_pdfs.py não achou.

    python -P backend/gerador/busca_core.py      # rodar DEPOIS de busca_pdfs.py terminar (usa o mesmo relatório)

Busca por título (e DOI, quando houver); aceita com os mesmos critérios (título >= 90%, ano ±1, 1º autor).
Só baixa downloadUrl que comece com %PDF. Chave em CORE_API_KEY no .env. Retomável (cache em pdfs_cache.json).
"""
import json
import os
import sys
import time
import urllib.parse
import urllib.request
from collections import Counter
from pathlib import Path

sys.argv = sys.argv[:1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import busca_pdfs as B  # noqa: E402

KEY = os.environ.get("CORE_API_KEY", "")
for linha in (B.RAIZ / ".env").read_text(encoding="utf-8").splitlines():
    if linha.startswith("CORE_API_KEY=") and not KEY:
        KEY = linha.split("=", 1)[1].strip()


MANTER = {"id", "title", "authors", "yearPublished", "doi", "downloadUrl", "links", "sourceFulltextUrls"}


def core(q):
    url = "https://api.core.ac.uk/v3/search/works/?" + urllib.parse.urlencode({"q": q, "limit": 5})
    k = "core:" + q
    if k in B.CACHE:
        return B.CACHE[k]
    d = {"_erro": "?"}
    for t in range(4):
        B.espera(url, 1.2)
        try:
            req = urllib.request.Request(url, headers={"User-Agent": B.UA, "Authorization": "Bearer " + KEY})
            with urllib.request.urlopen(req, timeout=40) as r:
                d = json.loads(r.read().decode("utf-8", "replace"))
            # guarda só o necessário (fullText/abstract/references deixavam o cache com centenas de MB)
            d = {"results": [{c: v for c, v in it.items() if c in MANTER} for it in d.get("results", [])]}
            break
        except urllib.error.HTTPError as e:
            d = {"_erro": e.code}
            if e.code in (429, 500, 502, 503, 504):
                time.sleep(15 * (t + 1))
                continue
            break
        except Exception as e:  # noqa: BLE001
            d = {"_erro": str(e)[:80]}
            time.sleep(5)
    B.CACHE[k] = d
    return d


def main():
    if not KEY:
        sys.exit("CORE_API_KEY não definido no .env")
    T, _ = B.carrega()
    I = {str(w["id"]): w for w in T}
    rel = B.le_rel()
    alvo = [r for r in rel.values() if r["status"] in ("não encontrado", "paywall") and "CORE2" not in (r.get("obs") or "")]
    print("Alvos CORE:", len(alvo))
    for k, r in enumerate(alvo, 1):
        w = I[r["id"]]
        tit = B.re.sub(r'["\\:()\[\]]', " ", w["titulo"])[:250]
        consultas = ([f'doi:"{r["doi"]}"'] if r.get("doi") else []) + [f'title:"{tit}"']
        achou = None
        for q in consultas:
            d = core(q)
            for it in d.get("results", []) if isinstance(d, dict) else []:
                nomes = [a.get("name", "") for a in it.get("authors") or []]
                bate_doi = r.get("doi") and (it.get("doi") or "").lower() == r["doi"]
                if not (bate_doi or B.aceita(w, it.get("title") or "", it.get("yearPublished"), nomes)):
                    continue
                # core.ac.uk/download fica atrás de verificação anti-robô (Cloudflare): usa os links do repositório de origem
                cand = list(it.get("sourceFulltextUrls") or []) + [it.get("downloadUrl")] + [l.get("url") for l in it.get("links") or [] if l.get("type") == "download"]
                urls = []
                for u in cand:
                    if not u or "core.ac.uk" in u or u in urls:
                        continue
                    urls.append(u)
                    if not u.lower().split("?")[0].endswith(".pdf"):
                        urls += [x for x in B.meta_pdf(u).get("pdf", []) if x not in urls]
                for u in urls:
                    dst = B.TRAB_DIR / f"oa_{w['id']}.pdf"
                    n, obs = B.baixa(u, dst)
                    if n:
                        achou = {"status": "encontrado", "arquivo": "trabalhos/" + dst.name, "url": u, "bytes": n,
                                 "fonte": f"CORE https://core.ac.uk/works/{it.get('id')}"}
                        break
                if achou:
                    break
            if achou:
                break
        if achou:
            r.update(achou)
        r["obs"] = ((r.get("obs") or "") + " | CORE2 tentado (links de origem)").strip(" |")
        if k % 25 == 0 or k == len(alvo):
            B.grava_rel(rel)
            B.salva_cache()
            print(f"{k}/{len(alvo)}  {dict(Counter(x['status'] for x in rel.values()))}", flush=True)
    B.grava_rel(rel)
    B.salva_cache()


if __name__ == "__main__":
    main()
