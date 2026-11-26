"""Procura PDFs em acesso aberto para os trabalhos sem PDF local (plano aprovado em 21/11/2026).

    python -P backend/gerador/busca_pdfs.py            # busca (pode ser interrompida e retomada)
    python -P backend/gerador/busca_pdfs.py --aplica   # grava arquivo/url em trabalhos.json e registra em correcoes_pdfs.csv

Ordem: link que já é PDF -> Unpaywall (DOI) -> OpenAlex -> Crossref -> página do trabalho (meta citation_pdf_url:
SciELO, revistas OJS, repositórios DSpace) -> BDTD (teses, dissertações e monografias).
Só guarda arquivos que começam com %PDF; não contorna login nem paywall.
Saídas: site/repositorio/trabalhos/oa_*.pdf, data/pdfs_busca_nova.csv, data/pdfs_cache.json.
O e-mail do Unpaywall vem de UNPAYWALL_EMAIL no .env e só é enviado ao Unpaywall.
"""
import argparse
import csv
import difflib
import hashlib
import html
import json
import os
import re
import shutil
import sys
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from dados_io import DATA, RAIZ, UA, backup, carrega, grava, grava_log  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--aplica", action="store_true")
ap.add_argument("--limite", type=int, default=0)
args = ap.parse_args()
sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)

try:  # usa o pacote de certificados do certifi (verificação continua ligada; só completa as CAs que faltam no Windows)
    import ssl
    import certifi
    urllib.request.install_opener(urllib.request.build_opener(
        urllib.request.HTTPSHandler(context=ssl.create_default_context(cafile=certifi.where()))))
except ImportError:
    pass

TRAB_DIR = RAIZ.parent / "frontend" / "site" / "repositorio" / "trabalhos"
REL = DATA / "pdfs_busca_nova.csv"
COLS = ["id", "titulo", "status", "url", "fonte", "arquivo", "pagina", "doi", "bytes", "obs"]
CACHE_ARQ = DATA / "pdfs_cache.json"
CACHE = json.loads(CACHE_ARQ.read_text(encoding="utf-8")) if CACHE_ARQ.exists() else {}
OLD = DATA / "internet_cache.json"
OLD_CACHE = json.loads(OLD.read_text(encoding="utf-8")) if OLD.exists() else {}
EMAIL = ""
for linha in (RAIZ / ".env").read_text(encoding="utf-8").splitlines() if (RAIZ / ".env").exists() else []:
    if linha.startswith("UNPAYWALL_EMAIL="):
        EMAIL = linha.split("=", 1)[1].strip()
EMAIL = os.environ.get("UNPAYWALL_EMAIL", EMAIL)
OA_KEY = ""
for linha in (RAIZ / ".env").read_text(encoding="utf-8").splitlines() if (RAIZ / ".env").exists() else []:
    if linha.startswith("OPENALEX_API_KEY="):
        OA_KEY = linha.split("=", 1)[1].strip()


def com_chave(url):
    if OA_KEY and "api.openalex.org" in url:
        return url + ("&" if "?" in url else "?") + "api_key=" + OA_KEY
    return url


def transitorio(d):
    e = d.get("_erro") if isinstance(d, dict) else None
    return e is not None and (not isinstance(e, int) or e == 429 or e >= 500)
# sites que exigem login/assinatura ou bloqueiam robôs: não adianta abrir a página
BLOQ = ("scopus.com", "researchgate.net", "academia.edu", "sciencedirect.com", "tandfonline.com", "onlinelibrary.wiley.com",
        "journals.sagepub.com", "link.springer.com", "springer.com", "routledge.com", "semanticscholar.org", "google.", "jstor.org")
ULTIMO = {}


def host(u):
    return urllib.parse.urlsplit(u).netloc.lower()


def espera(u, s):
    h = host(u)
    dt = time.time() - ULTIMO.get(h, 0)
    if dt < s:
        time.sleep(s - dt)
    ULTIMO[h] = time.time()


def salva_cache():
    tmp = CACHE_ARQ.with_suffix(".tmp")
    tmp.write_text(json.dumps(CACHE, ensure_ascii=False), encoding="utf-8")
    tmp.replace(CACHE_ARQ)


OA_OFF = False  # vira True se o OpenAlex esgotar a cota: segue pelos outros caminhos


FALHAS = {}       # host -> falhas transitórias seguidas
FORA = set()      # hosts desligados nesta rodada (registros afetados voltam para a fila na próxima)


def get_json(url, pausa=0.7, chave=None):
    global OA_OFF
    chave = chave or url
    h = host(url)
    if h in FORA and chave not in CACHE:
        return {"_erro": "fora nesta rodada"}
    if OA_OFF and "api.openalex.org" in url and chave not in CACHE:
        return {"_erro": "openalex desligado"}
    if chave in CACHE:
        return CACHE[chave]
    if url in OLD_CACHE and not transitorio(OLD_CACHE[url]):
        return OLD_CACHE[url]
    dados = {"_erro": "?"}
    for t in range(3):
        espera(url, pausa)
        try:
            with urllib.request.urlopen(urllib.request.Request(com_chave(url), headers={"User-Agent": UA}), timeout=30) as r:
                dados = json.loads(r.read().decode("utf-8", "replace"))
            break
        except urllib.error.HTTPError as e:
            dados = {"_erro": e.code}
            if "api.openalex.org" in url and e.code in (429, 503) and t >= 1:
                OA_OFF = True
                print("OpenAlex sem cota: seguindo pelos outros caminhos", flush=True)
                break
            if e.code in (429, 500, 502, 503) and t == 0:
                time.sleep(5)
                continue
            break
        except Exception as e:  # noqa: BLE001
            dados = {"_erro": str(e)[:80]}
            if t == 0:
                time.sleep(3)
                continue
            break
    if transitorio(dados):
        FALHAS[h] = FALHAS.get(h, 0) + 1
        if FALHAS[h] >= 3 and h not in FORA:
            FORA.add(h)
            print(f"{h} falhou 3 vezes seguidas: desligado nesta rodada, seguindo pelos outros caminhos", flush=True)
    else:
        FALHAS[h] = 0
    if not transitorio(dados):
        CACHE[chave] = dados
    return dados


def meta_pdf(url):
    """Abre a página do trabalho e procura o PDF declarado (citation_pdf_url / link .pdf do DSpace)."""
    k = "meta:" + url
    if k in CACHE:
        return CACHE[k]
    out = {"pdf": [], "ok": False}
    try:
        espera(url, 1.5)
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=30) as r:
            ct = r.headers.get("Content-Type", "")
            final = r.geturl()
            corpo = r.read(800_000)
        if corpo[:4] == b"%PDF":
            out = {"pdf": [final], "ok": True}
        elif "html" in ct:
            t = corpo.decode("utf-8", "replace")
            achados = re.findall(r'<meta[^>]+name=["\']citation_pdf_url["\'][^>]+content=["\']([^"\']+)', t, re.I)
            achados += re.findall(r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+name=["\']citation_pdf_url', t, re.I)
            achados += re.findall(r'href=["\']([^"\']*/bitstream/[^"\']+\.pdf[^"\']*)', t, re.I)
            if "scielo" in host(final):
                achados += re.findall(r'href=["\']([^"\']*/a/[^"\']+\?format=pdf[^"\']*)', t, re.I)
            out = {"pdf": list(dict.fromkeys(urllib.parse.urljoin(final, html.unescape(a)) for a in achados))[:4], "ok": True}
    except Exception as e:  # noqa: BLE001
        out = {"pdf": [], "ok": False, "erro": str(e)[:80]}
    CACHE[k] = out
    return out


def baixa(url, destino):
    """Baixa só se for PDF de verdade. Devolve (bytes, obs)."""
    k = "pdf:" + url
    if CACHE.get(k, {}).get("falha"):
        return 0, CACHE[k]["falha"]
    if destino.exists() and destino.stat().st_size > 0:
        return destino.stat().st_size, "já baixado"
    tmp = destino.with_suffix(".part")
    try:
        espera(url, 1.5)
        req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/pdf,*/*"})
        with urllib.request.urlopen(req, timeout=120) as r, open(tmp, "wb") as fh:
            primeiro = r.read(1 << 16)
            if not primeiro.lstrip()[:4] == b"%PDF":
                raise ValueError("não é PDF (" + r.headers.get("Content-Type", "?")[:40] + ")")
            fh.write(primeiro.lstrip())
            while True:
                b = r.read(1 << 20)
                if not b:
                    break
                fh.write(b)
        tmp.replace(destino)
        return destino.stat().st_size, ""
    except Exception as e:  # noqa: BLE001
        tmp.unlink(missing_ok=True)
        msg = str(e)[:80]
        if not re.search(r"timed out|503|502|429|10060|10054", msg):
            CACHE[k] = {"falha": msg}
        return 0, msg


def ascii_up(s):
    return unicodedata.normalize("NFD", str(s or "")).encode("ascii", "ignore").decode().upper()


def norm(s):
    return re.sub(r"[^A-Z0-9]+", " ", ascii_up(s)).strip()


def sim(a, b):
    a, b = norm(a), norm(b)
    return difflib.SequenceMatcher(None, a, b).ratio() if a and b else 0.0


def sobrenome(w):
    a = w.get("autores_lista") or []
    return norm(a[0]["nome"].split(",")[0]) if a and a[0].get("nome") else ""


def aceita(w, titulo, ano, nomes):
    s = sim(w["titulo"], titulo)
    sb = sobrenome(w)
    alvo = " ".join(norm(n) for n in nomes[:3]).split()
    au = None if not sb else any(p in alvo for p in sb.split() if len(p) > 2)
    a = str(w.get("ano") or "")
    ano_ok = not a.isdigit() or not ano or abs(int(a) - int(ano)) <= 1
    return s >= 0.9 and ano_ok and au is not False and (au or s >= 0.96)


def doi_de(u):
    m = re.search(r"(10\.\d{4,9}/[^\s?#;&]+)", urllib.parse.unquote(u or ""))
    return m.group(1).rstrip(".,)").lower() if m else ""


def openalex_titulo(w):
    q = urllib.parse.quote(re.sub(r"[,:;!?()\"']", " ", w["titulo"])[:200])
    d = get_json(f"https://api.openalex.org/works?filter=title.search:{q}&per-page=5")
    for r in d.get("results", []) if isinstance(d, dict) else []:
        nomes = [a.get("author", {}).get("display_name", "") for a in r.get("authorships") or []]
        if aceita(w, r.get("title") or "", r.get("publication_year"), nomes):
            return r
    return None


def bdtd(w):
    q = urllib.parse.urlencode({"lookfor": w["titulo"][:200], "type": "Title", "limit": 5})
    d = get_json(f"https://bdtd.ibict.br/vufind/api/v1/search?{q}", 1.0)
    for r in d.get("records", []) if isinstance(d, dict) else []:
        nomes = list((r.get("authors") or {}).get("primary", {}).keys()) if isinstance(r.get("authors"), dict) else []
        if aceita(w, r.get("title", ""), (r.get("publicationDates") or [None])[0], nomes):
            return [u.get("url") for u in r.get("urls") or [] if u.get("url")]
    return []


def nome_arquivo(w, url, compartilhado):
    if compartilhado:
        return "trabalhos/oa_" + hashlib.sha1(url.encode()).hexdigest()[:12] + ".pdf"
    return f"trabalhos/oa_{w['id']}.pdf"


def procura(w, contagem_url):
    tit = w["titulo"]
    url = (w.get("url") or "").strip()
    links = [u.strip() for u in re.split(r"[;\s]+", url) if u.strip().startswith("http")]
    cand = []      # (pdf_url, fonte)
    paginas = []   # (landing, fonte)
    oa_conhecido = None
    # 1) o link do registro já é um PDF
    for u in links:
        if re.search(r"\.pdf($|[?#])|/download|bitstream|codigoArquivo|downloadpdf", u, re.I):
            cand.append((u, "link do registro (PDF direto)"))
    # cópia local dos anais do próprio site
    for u in links:
        m = re.match(r"https?://paradesporto\.unifesp\.br/producao/conteudo/([^?#]+\.pdf)$", u)
        if m and (RAIZ.parent / "frontend" / "site" / "producao" / "conteudo" / m.group(1)).exists():
            return {"local": RAIZ.parent / "frontend" / "site" / "producao" / "conteudo" / m.group(1), "url": u,
                    "fonte": "cópia local de site/producao/conteudo (mesmo arquivo do link)"}
    doi = next((doi_de(u) for u in links if doi_de(u)), "")
    oa = None
    if not doi or w.get("tipo_id") in (2, 3):
        oa = openalex_titulo(w) if not cand else None
        if oa and oa.get("doi"):
            doi = doi_de(oa["doi"])
    # 2) Unpaywall
    if doi and EMAIL:
        d = get_json(f"https://api.unpaywall.org/v2/{urllib.parse.quote(doi)}?email={urllib.parse.quote(EMAIL)}", 0.5,
                     chave="unpaywall:" + doi)
        if isinstance(d, dict) and "_erro" not in d:
            oa_conhecido = bool(d.get("is_oa"))
            for loc in [d.get("best_oa_location")] + (d.get("oa_locations") or []):
                if loc and loc.get("url_for_pdf"):
                    cand.append((loc["url_for_pdf"], "Unpaywall (" + (loc.get("host_type") or "") + ")"))
                if loc and loc.get("url_for_landing_page"):
                    paginas.append((loc["url_for_landing_page"], "Unpaywall"))
    # 3) OpenAlex
    if doi and not oa:
        oa = get_json(f"https://api.openalex.org/works/doi:{urllib.parse.quote(doi)}", 0.3, chave="openalex:" + doi)
        oa = oa if isinstance(oa, dict) and "_erro" not in oa else None
    if oa:
        if oa_conhecido is None:
            oa_conhecido = bool((oa.get("open_access") or {}).get("is_oa"))
        for loc in [oa.get("best_oa_location")] + (oa.get("locations") or []):
            if loc and loc.get("is_oa") and loc.get("pdf_url"):
                cand.append((loc["pdf_url"], "OpenAlex " + oa.get("id", "")))
            if loc and loc.get("is_oa") and loc.get("landing_page_url"):
                paginas.append((loc["landing_page_url"], "OpenAlex " + oa.get("id", "")))
        if (oa.get("open_access") or {}).get("oa_url"):
            paginas.append((oa["open_access"]["oa_url"], "OpenAlex oa_url"))
    # 4) Crossref
    if doi and not cand:
        c = get_json(f"https://api.crossref.org/works/{urllib.parse.quote(doi)}", 0.7, chave="crossref:" + doi)
        for l in ((c.get("message") or {}).get("link") or []) if isinstance(c, dict) else []:
            if "pdf" in (l.get("content-type") or "") and l.get("URL"):
                cand.append((l["URL"], "Crossref (link de texto completo)"))
    # 5) página do trabalho (SciELO, OJS, DSpace...)
    for u in links:
        if not any(b in host(u) for b in BLOQ) and not re.search(r"\.pdf($|[?#])", u, re.I):
            paginas.append((u, "página do link do registro"))
    # 6) BDTD
    if w.get("tipo_id") in (8, 9, 10) and not cand:
        for u in bdtd(w):
            paginas.append((u, "BDTD"))
    vistos = set()
    tentativas = []
    for u, f in cand:
        if u in vistos:
            continue
        vistos.add(u)
        tentativas.append((u, f))
    for u, f in tentativas:
        dst = TRAB_DIR / Path(nome_arquivo(w, u, contagem_url.get(u, 0) > 1)).name
        n, obs = baixa(u, dst)
        if n:
            return {"arquivo": "trabalhos/" + dst.name, "url": u, "fonte": f, "bytes": n, "doi": doi}
    for u, f in paginas:
        if u in vistos or any(b in host(u) for b in BLOQ):
            continue
        vistos.add(u)
        m = meta_pdf(u)
        for p in m.get("pdf", []):
            if p in vistos:
                continue
            vistos.add(p)
            dst = TRAB_DIR / Path(nome_arquivo(w, p, False)).name
            n, obs = baixa(p, dst)
            if n:
                return {"arquivo": "trabalhos/" + dst.name, "url": p, "fonte": f + " → PDF da página", "pagina": u, "bytes": n, "doi": doi}
    pag = next((u for u, f in paginas if u not in links), "")
    if pag and not url:
        return {"pagina": pag, "fonte": next(f for u, f in paginas if u == pag), "doi": doi, "status": "só página"}
    if doi and oa_conhecido is False:
        return {"status": "paywall", "doi": doi, "fonte": "Unpaywall/OpenAlex: sem versão em acesso aberto"}
    return {"status": "não encontrado", "doi": doi, "obs": f"{len(tentativas)} PDFs tentados, {len(paginas)} páginas"}


def le_rel():
    if not REL.exists():
        return {}
    with open(REL, encoding="utf-8-sig") as fh:
        return {r["id"]: r for r in csv.DictReader(fh)}


def grava_rel(rel):
    tmp = REL.with_suffix(".tmp")
    with open(tmp, "w", encoding="utf-8-sig", newline="") as fh:
        wr = csv.DictWriter(fh, fieldnames=COLS)
        wr.writeheader()
        for r in sorted(rel.values(), key=lambda r: int(r["id"])):
            wr.writerow({c: r.get(c, "") for c in COLS})
    tmp.replace(REL)


def alvos(T):
    out = []
    for w in T:
        arq = (w.get("arquivo") or "").strip()
        if arq and (RAIZ.parent / "frontend" / "site" / "repositorio" / arq).exists():
            continue
        sem_link = not (w.get("url") or "").strip()
        prio = 0 if sem_link else 1 if arq else 2 if w.get("tipo_id") in (8, 9, 10) else 3 if w.get("tipo_id") not in (2, 3) else 4
        out.append((prio, w["id"], w))
    return [w for _, _, w in sorted(out, key=lambda x: (x[0], x[1]))]


def aplica():
    T, AUT = carrega()
    backup("antes_pdfs_20261121")
    rel = le_rel()
    log = []
    for w in T:
        r = rel.get(str(w["id"]))
        if not r:
            continue
        if r["status"] == "encontrado" and r["arquivo"] and (RAIZ.parent / "frontend" / "site" / "repositorio" / r["arquivo"]).exists():
            if w.get("arquivo") != r["arquivo"]:
                log.append([w["id"], "arquivo", w.get("arquivo") or "", r["arquivo"], f'{r["fonte"]} {r["url"]}'.strip(),
                            "PDF em acesso aberto baixado e conferido (%PDF)"])
                w["arquivo"] = r["arquivo"]
        pag = r.get("pagina") or ""
        if r["status"] in ("encontrado", "só página") and pag and not (w.get("url") or "").strip():
            log.append([w["id"], "url", "", pag, r["fonte"], "página do trabalho encontrada"])
            w["url"] = pag
        elif r["status"] == "encontrado" and not (w.get("url") or "").strip() and r["url"]:
            log.append([w["id"], "url", "", r["url"], r["fonte"], "link do PDF em acesso aberto"])
            w["url"] = r["url"]
    grava(T)
    grava_log("correcoes_pdfs.csv", log, acrescenta=True)
    print(f"{len(log)} campos gravados em trabalhos.json (ver data/correcoes_pdfs.csv)")


def main():
    if not EMAIL:
        print("AVISO: UNPAYWALL_EMAIL não definido; Unpaywall será pulado.")
    T, _ = carrega()
    lista = alvos(T)
    contagem_url = {}
    for w in lista:
        for u in re.split(r"[;\s]+", w.get("url") or ""):
            contagem_url[u] = contagem_url.get(u, 0) + 1
    rel = le_rel()
    feitos = {i for i, r in rel.items() if r["status"] in ("encontrado", "só página", "paywall", "não encontrado")
              and "sem OpenAlex" not in (r.get("obs") or "")}
    pend = [w for w in lista if str(w["id"]) not in feitos]
    if args.limite:
        pend = pend[: args.limite]
    print(f"Alvos: {len(lista)}  já processados: {len(feitos)}  a fazer agora: {len(pend)}")
    t0 = time.time()
    for k, w in enumerate(pend, 1):
        try:
            r = procura(w, contagem_url)
        except Exception as e:  # noqa: BLE001
            r = {"status": "erro", "obs": str(e)[:100]}
        if "local" in r:
            dst = TRAB_DIR / ("oa_" + hashlib.sha1(r["url"].encode()).hexdigest()[:12] + ".pdf")
            if not dst.exists():
                shutil.copy2(r["local"], dst)
            r = {"arquivo": "trabalhos/" + dst.name, "url": r["url"], "fonte": r["fonte"], "bytes": dst.stat().st_size}
        r.setdefault("status", "encontrado" if r.get("arquivo") else "não encontrado")
        if (OA_OFF or FORA) and r["status"] != "encontrado":
            r["obs"] = (r.get("obs", "") + " | sem OpenAlex" + (" (fora: " + ", ".join(sorted(FORA)) + ")" if FORA else "")).strip(" |")
        rel[str(w["id"])] = {"id": w["id"], "titulo": w["titulo"][:200], **{c: r.get(c, "") for c in COLS[2:]}}
        if k % 20 == 0 or k == len(pend):
            grava_rel(rel)
            salva_cache()
            from collections import Counter
            c = Counter(x["status"] for x in rel.values())
            vel = k / max(1, time.time() - t0) * 3600
            print(f"{k}/{len(pend)}  {dict(c)}  ~{vel:.0f}/h  restam ~{(len(pend) - k) / max(vel, 1):.1f} h")
    grava_rel(rel)
    salva_cache()
    print("FIM. Para gravar na base: python -P backend/gerador/busca_pdfs.py --aplica")


if __name__ == "__main__":
    aplica() if args.aplica else main()
