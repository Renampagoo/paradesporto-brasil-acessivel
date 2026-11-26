"""
Etapa 1 - Coleta (crawl) do site https://paradesporto.unifesp.br/

Baixa o HTML bruto de todas as páginas para ../raw/<idioma>/<caminho>.
É retomável: arquivos já baixados são pulados (use --force para rebaixar).

Uso:
    python -I backend/gerador/crawl.py            # tudo
    python -I backend/gerador/crawl.py --only static
    python -I backend/gerador/crawl.py --workers 4 --delay 0.15
"""
import argparse
import concurrent.futures as cf
import json
import re
import sys
import threading
import time
from pathlib import Path
from urllib.parse import urljoin, urlparse, parse_qs

import requests

BASE = "https://paradesporto.unifesp.br/"
ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "raw"
UA = "Mozilla/5.0 (offline-archive crawler; educational mirror)"

LANGS = ["pt-br", "en", "es"]

# Páginas "fixas" (institucionais + índices do repositório), baixadas nos 3 idiomas
STATIC_PAGES = [
    "index.php",
    "projeto.php",
    "contato.php",
    "accessercise.php",
    "producao/",
    "congresso/banner.php",
    "repositorio/",
    "repositorio/autor.php",
    "repositorio/titulo.php",
    "repositorio/palavra-chave.php",
    "repositorio/tipos-de-trabalhos.php",
    "repositorio/material.php",
    "repositorio/trabalho.php?ct=422",  # amostras para rótulos traduzidos
    "repositorio/trabalho.php?ct=1667",
]

_lock = threading.Lock()
_local = threading.local()


def log(*a):
    with _lock:
        print(*a, flush=True)


def url_to_path(lang: str, rel: str) -> Path:
    """Converte uma URL relativa ao site em um caminho de arquivo em raw/."""
    p = urlparse(rel)
    path = p.path.lstrip("/")
    if path == "" or path.endswith("/"):
        path += "index.php"
    if p.query:
        q = re.sub(r"[^A-Za-z0-9=_-]+", "_", p.query)
        path = f"{path}__{q}"
    return RAW / lang / (path + ".html")


def new_session(lang: str) -> requests.Session:
    s = requests.Session()
    s.headers["User-Agent"] = UA
    s.get(BASE, timeout=30)
    if lang != "pt-br":
        # o site guarda o idioma na sessão PHP (mesmo que o botão do cabeçalho)
        s.post(urljoin(BASE, "config/lingua.php"), data={"lang": lang}, timeout=30)
    return s


def session_for(lang):
    key = f"s_{lang}"
    s = getattr(_local, key, None)
    if s is None:
        s = new_session(lang)
        setattr(_local, key, s)
    return s


def fetch(lang, rel, delay, force=False):
    out = url_to_path(lang, rel)
    if out.exists() and out.stat().st_size > 0 and not force:
        return out, "cached"
    s = session_for(lang)
    last = None
    for attempt in range(5):
        try:
            r = s.get(urljoin(BASE, rel), timeout=60)
            r.raise_for_status()
            r.encoding = "utf-8"
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(r.text, encoding="utf-8")
            time.sleep(delay)
            return out, "ok"
        except Exception as e:  # noqa
            last = e
            time.sleep(2 ** attempt)
    return out, f"ERRO {last}"


def run_batch(lang, rels, workers, delay, force, label):
    total = len(rels)
    done = 0
    errors = []
    t0 = time.time()
    with cf.ThreadPoolExecutor(max_workers=workers) as ex:
        futs = {ex.submit(fetch, lang, r, delay, force): r for r in rels}
        for f in cf.as_completed(futs):
            done += 1
            path, status = f.result()
            if status.startswith("ERRO"):
                errors.append((futs[f], status))
            if done % 200 == 0 or done == total:
                el = time.time() - t0
                log(f"[{label}/{lang}] {done}/{total}  {el:.0f}s  erros={len(errors)}")
    return errors


def ids_from(html, pattern):
    return sorted({int(x) for x in re.findall(pattern, html)})


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--delay", type=float, default=0.15)
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--only", choices=["static", "keywords", "works", "all"], default="all")
    a = ap.parse_args()

    errors = []
    if a.only in ("static", "all"):
        for lang in LANGS:
            errors += run_batch(lang, STATIC_PAGES, 2, a.delay, a.force, "static")

    titulo = url_to_path("pt-br", "repositorio/titulo.php").read_text(encoding="utf-8")
    kw = url_to_path("pt-br", "repositorio/palavra-chave.php").read_text(encoding="utf-8")
    work_ids = ids_from(titulo, r"name='ct' value='(\d+)'")
    kw_ids = ids_from(kw, r"titulo\.php\?c=(\d+)")
    log(f"Trabalhos: {len(work_ids)}  Palavras-chave: {len(kw_ids)}")

    if a.only in ("keywords", "all"):
        rels = [f"repositorio/titulo.php?c={i}" for i in kw_ids]
        errors += run_batch("pt-br", rels, a.workers, a.delay, a.force, "palavras")

    if a.only in ("works", "all"):
        rels = [f"repositorio/trabalho.php?ct={i}" for i in work_ids]
        errors += run_batch("pt-br", rels, a.workers, a.delay, a.force, "trabalhos")

    if a.only in ("keywords", "works", "all"):
        # autores homônimos (mesmo nome, ids diferentes): a página do autor resolve a ambiguidade
        autor = url_to_path("pt-br", "repositorio/autor.php").read_text(encoding="utf-8")
        por_nome = {}
        for aid, nome in re.findall(r"href='titulo\.php\?a=(\d+)'>([^<]+)</a>", autor):
            por_nome.setdefault(re.sub(r"\s+", " ", nome).strip().upper(), []).append(int(aid))
        hom = sorted(i for ids in por_nome.values() if len(ids) > 1 for i in ids)
        rels = [f"repositorio/titulo.php?a={i}" for i in hom]
        errors += run_batch("pt-br", rels, a.workers, a.delay, a.force, "homonimos")

    (RAW / "_crawl_errors.json").write_text(json.dumps(errors, ensure_ascii=False, indent=1), encoding="utf-8")
    log(f"Concluído. Erros: {len(errors)}")
    return 0 if not errors else 1


if __name__ == "__main__":
    sys.exit(main())
