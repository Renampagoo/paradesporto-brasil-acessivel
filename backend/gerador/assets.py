"""
Etapa 2 - Download dos arquivos estáticos (imagens, CSS, JS, fontes) e mídias.

Lê o HTML bruto das páginas fixas em ../raw/<idioma>/ e baixa tudo o que elas
referenciam para ../site/ (mesma estrutura de pastas do site original).
Bibliotecas de CDN (Bootstrap, jQuery, ícones, fontes Google) vão para ../site/vendor/.

    python -P backend/gerador/assets.py            # imagens/CSS/JS/fontes
    python -P backend/gerador/assets.py --media    # + PDFs, MP3, MP4 (centenas de MB)
    python -P backend/gerador/assets.py --trabalhos  # PDFs anexados aos trabalhos (~2,7 GB)
"""
import argparse
import concurrent.futures as cf
import json
import re
from pathlib import Path
from urllib.parse import urljoin, urlparse, unquote

import requests

BASE = "https://paradesporto.unifesp.br/"
ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "raw"
SITE = ROOT.parent / "frontend" / "site"
VENDOR = SITE / "vendor"
UA_FONTS = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
            "(KHTML, like Gecko) Chrome/124.0 Safari/537.36")
MEDIA_EXT = {".pdf", ".mp3", ".mp4", ".mpeg", ".epub"}

CDN = {
    "https://cdn.jsdelivr.net/npm/bootstrap@5.3.0-alpha1/dist/css/bootstrap.min.css": "bootstrap/bootstrap.min.css",
    "https://cdn.jsdelivr.net/npm/bootstrap@5.3.0-alpha1/dist/js/bootstrap.bundle.min.js": "bootstrap/bootstrap.bundle.min.js",
    "https://ajax.googleapis.com/ajax/libs/jquery/3.6.0/jquery.min.js": "jquery/jquery.min.js",
    "https://cdnjs.cloudflare.com/ajax/libs/jquery.mask/1.14.11/jquery.mask.js": "jquery/jquery.mask.js",
    "https://cdn.jsdelivr.net/npm/intl-tel-input@18.1.1/build/css/intlTelInput.css": "intl-tel-input/css/intlTelInput.css",
    "https://cdn.jsdelivr.net/npm/intl-tel-input@18.1.1/build/js/intlTelInput.min.js": "intl-tel-input/js/intlTelInput.min.js",
    "https://cdn.jsdelivr.net/npm/intl-tel-input@18.1.1/build/js/utils.js": "intl-tel-input/js/utils.js",
    "https://cdn.jsdelivr.net/npm/bootstrap-icons@1.11.3/font/bootstrap-icons.min.css": "bootstrap-icons/bootstrap-icons.min.css",
}
GOOGLE_FONTS = {"Arimo": "Arimo:400,700", "Ubuntu": "Ubuntu", "Anton": "Anton"}

S = requests.Session()
S.headers["User-Agent"] = UA_FONTS


def get(url, dest: Path, overwrite=False):
    if dest.exists() and dest.stat().st_size > 0 and not overwrite:
        return "cached", dest.stat().st_size
    r = S.get(url, timeout=120, stream=True)
    if r.status_code != 200:
        return f"HTTP {r.status_code}", 0
    # o servidor responde 200 com a home para arquivos inexistentes ("soft 404")
    if "text/html" in r.headers.get("content-type", "") and dest.suffix.lower() not in (".html", ".htm"):
        r.close()
        return "soft404", 0
    dest.parent.mkdir(parents=True, exist_ok=True)
    n = 0
    with open(dest, "wb") as fh:
        for chunk in r.iter_content(1 << 16):
            fh.write(chunk)
            n += len(chunk)
    return "ok", n


def page_url(raw_file: Path) -> str:
    """raw/pt-br/repositorio/titulo.php.html -> https://.../repositorio/titulo.php"""
    rel = raw_file.relative_to(RAW).parts[1:]
    rel = "/".join(rel)[:-5]  # tira .html
    rel = rel.split("__")[0]
    if rel.endswith("index.php"):
        rel = rel[: -len("index.php")]
    return urljoin(BASE, rel)


def local_refs():
    """Coleta referências locais (mesmo host) de todas as páginas fixas."""
    refs = set()
    for f in RAW.glob("*/**/*.html"):
        if "__" in f.name and not re.search(r"ct=(422|1667).", f.name):
            continue  # páginas de listagem/detalhe não trazem assets novos
        html = f.read_text(encoding="utf-8", errors="replace")
        base = page_url(f)
        cands = re.findall(r"""(?:src|href)\s*=\s*["']([^"'#]+)["']""", html)
        for c in re.findall(r"""data-(?:pdf|epub)\s*=\s*["']([^"']+)["']""", html):
            cands.append("conteudo/" + c)
        for c in re.findall(r"""data-mp3\s*=\s*["']([^"']+)["']""", html):
            cands.append("conteudo/" + c)  # baixarArquivo.php?arquivo=X serve conteudo/X
        for c in cands:
            if c.startswith(("javascript:", "mailto:", "tel:")) or not c.strip():
                continue
            u = urljoin(base, c.strip())
            p = urlparse(u)
            if p.netloc != urlparse(BASE).netloc:
                continue
            path = unquote(p.path)
            ext = Path(path).suffix.lower()
            if ext in ("", ".php") or path.endswith("/"):
                continue
            refs.add(path.lstrip("/"))
    return sorted(refs)


def css_urls(css_text, css_url):
    out = []
    for m in re.findall(r"url\(\s*['\"]?([^'\")]+)['\"]?\s*\)", css_text):
        if m.startswith("data:"):
            continue
        out.append(urljoin(css_url, m))
    return out


def download_vendor(report):
    for url, rel in CDN.items():
        st, n = get(url, VENDOR / rel)
        report.append({"tipo": "vendor", "url": url, "arquivo": f"vendor/{rel}", "status": st, "bytes": n})
    # fontes do bootstrap-icons referenciadas no CSS
    bi_css = VENDOR / "bootstrap-icons/bootstrap-icons.min.css"
    if bi_css.exists():
        css_url = [u for u, r in CDN.items() if r.startswith("bootstrap-icons")][0]
        for u in css_urls(bi_css.read_text(encoding="utf-8"), css_url):
            clean = u.split("?")[0]
            rel = "bootstrap-icons/" + clean.split("/font/")[-1]
            st, n = get(clean, VENDOR / rel)
            report.append({"tipo": "vendor", "url": clean, "arquivo": f"vendor/{rel}", "status": st, "bytes": n})
    # imagens referenciadas pelo CSS do intl-tel-input (bandeiras)
    itl = [u for u, r in CDN.items() if r.endswith("intlTelInput.css")][0]
    css_file = VENDOR / CDN[itl]
    if css_file.exists():
        for u in css_urls(css_file.read_text(encoding="utf-8"), itl):
            rel = "intl-tel-input/" + u.split("/build/")[-1]
            st, n = get(u, VENDOR / rel)
            report.append({"tipo": "vendor", "url": u, "arquivo": f"vendor/{rel}", "status": st, "bytes": n})
    # Google Fonts: baixa CSS + woff2 e reescreve para caminhos locais
    for fam, spec in GOOGLE_FONTS.items():
        css = S.get(f"https://fonts.googleapis.com/css?family={spec}", timeout=60).text
        for i, u in enumerate(re.findall(r"url\((https://[^)]+)\)", css)):
            fname = f"{fam.lower()}-{i}{Path(urlparse(u).path).suffix}"
            st, n = get(u, VENDOR / "fonts" / fname)
            css = css.replace(u, fname)
            report.append({"tipo": "fonte", "url": u, "arquivo": f"vendor/fonts/{fname}", "status": st, "bytes": n})
        (VENDOR / "fonts").mkdir(parents=True, exist_ok=True)
        (VENDOR / "fonts" / f"{fam.lower()}.css").write_text(css, encoding="utf-8")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--media", action="store_true", help="baixa também PDFs/MP3/MP4")
    ap.add_argument("--trabalhos", action="store_true",
                    help="baixa os ~1.680 PDFs anexados aos trabalhos do repositório (~2,7 GB; requer data/trabalhos.json)")
    ap.add_argument("--workers", type=int, default=4)
    a = ap.parse_args()

    if a.trabalhos:
        trab = json.loads((ROOT / "data" / "trabalhos.json").read_text(encoding="utf-8"))
        arqs = sorted({w["arquivo"] for w in trab if w.get("arquivo")})
        def job_t(rel):
            return get(urljoin(BASE, "repositorio/" + rel), SITE / "repositorio" / rel)
        ok = 0
        with cf.ThreadPoolExecutor(a.workers) as ex:
            for i, (st, n) in enumerate(ex.map(job_t, arqs), 1):
                ok += st in ("ok", "cached")
                if i % 50 == 0 or i == len(arqs):
                    print(f"trabalhos {i}/{len(arqs)}  ok={ok}", flush=True)
        print("Rode backend/gerador/build.py de novo para o gêmeo apontar para os PDFs locais.")
        return

    report = []
    download_vendor(report)

    refs = local_refs()
    small = [r for r in refs if Path(r).suffix.lower() not in MEDIA_EXT]
    media = [r for r in refs if Path(r).suffix.lower() in MEDIA_EXT]
    todo = small + (media if a.media else [])

    def job(rel):
        url = urljoin(BASE, rel)
        if rel.startswith("producao/conteudo/mp3-"):
            # MP3 é entregue pelo script baixarArquivo.php
            url = urljoin(BASE, "producao/baixarArquivo.php?arquivo=" + rel.split("/")[-1])
        st, n = get(url, SITE / rel)
        tipo = "midia" if Path(rel).suffix.lower() in MEDIA_EXT else "asset"
        return {"tipo": tipo, "url": url, "arquivo": rel, "status": st, "bytes": n}

    with cf.ThreadPoolExecutor(a.workers) as ex:
        for i, res in enumerate(ex.map(job, todo), 1):
            report.append(res)
            if i % 25 == 0 or i == len(todo):
                print(f"{i}/{len(todo)}", flush=True)

    # CSS locais podem referenciar imagens via url()
    for css in list(SITE.rglob("*.css")):
        if VENDOR in css.parents:
            continue
        rel = css.relative_to(SITE).as_posix()
        for u in css_urls(css.read_text(encoding="utf-8", errors="replace"), urljoin(BASE, rel)):
            p = urlparse(u)
            if p.netloc == urlparse(BASE).netloc:
                r2 = unquote(p.path).lstrip("/")
                st, n = get(u, SITE / r2)
                report.append({"tipo": "asset", "url": u, "arquivo": r2, "status": st, "bytes": n})

    for m in media if not a.media else []:
        f = SITE / m
        ok = f.exists() and f.stat().st_size > 0
        report.append({"tipo": "midia", "url": urljoin(BASE, m), "arquivo": m,
                       "status": "cached" if ok else "nao_baixado", "bytes": f.stat().st_size if ok else 0})

    (ROOT / "data").mkdir(exist_ok=True)
    (ROOT / "data" / "_assets_manifest.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    bad = [r for r in report if r["status"] not in ("ok", "cached", "nao_baixado")]
    print(f"Arquivos: {len(report)}  falhas: {len(bad)}  bytes: {sum(r['bytes'] for r in report):,}")
    for b in bad:
        print("  FALHA", b["status"], b["url"])


if __name__ == "__main__":
    main()
