"""ISBN lido do próprio PDF (ficha catalográfica / verso da folha de rosto) para livros e capítulos sem ISBN.

    python -P backend/gerador/isbn_dos_pdfs.py            # só relatório: data/isbn_dos_pdfs.csv
    python -P backend/gerador/isbn_dos_pdfs.py --aplica   # grava em trabalhos.json (backup + correcoes_campos.csv)

Regras: lê as 8 primeiras e as 2 últimas páginas com pdftotext; aceita só ISBN com dígito verificador válido,
precedido da palavra ISBN; se o PDF tiver mais de um ISBN distinto (ex.: impresso e e-book), usa o primeiro
e anota os outros. Nada é inventado: sem ISBN no PDF, o registro continua pendente.
"""
import csv
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from dados_io import DATA, RAIZ, backup, carrega, grava, grava_log  # noqa: E402

TRAB = RAIZ.parent / "frontend" / "site" / "repositorio"
PAD = re.compile(r"ISBN(?:[- ]?1[03])?\s*(?:\(?[a-zA-Z.\- ]{0,20}\)?)?\s*[:.]?\s*((?:97[89][\s-]?)?(?:\d[\s-]?){9}[\dXx])")


def valido(d):
    if len(d) == 10:
        s = sum((10 - i) * (10 if c in "Xx" else int(c)) for i, c in enumerate(d))
        return s % 11 == 0
    if len(d) == 13 and d.isdigit():
        return sum((1 if i % 2 == 0 else 3) * int(c) for i, c in enumerate(d)) % 10 == 0
    return False


def texto(pdf, ini, fim):
    try:
        r = subprocess.run(["pdftotext", "-q", "-f", str(ini), "-l", str(fim), str(pdf), "-"],
                           capture_output=True, timeout=60)
        return r.stdout.decode("utf-8", "replace")
    except Exception:  # noqa: BLE001
        return ""


def paginas(pdf):
    try:
        r = subprocess.run(["pdfinfo", str(pdf)], capture_output=True, timeout=30)
        m = re.search(rb"Pages:\s+(\d+)", r.stdout)
        return int(m.group(1)) if m else 0
    except Exception:  # noqa: BLE001
        return 0


def isbns(pdf):
    t = texto(pdf, 1, 8)
    n = paginas(pdf)
    if n > 10:
        t += "\n" + texto(pdf, n - 1, n)
    out = []
    for m in PAD.finditer(t):
        d = re.sub(r"[\s-]", "", m.group(1)).upper()
        if valido(d) and d not in out:
            out.append(d)
    return sorted(out, key=lambda x: len(x) != 13)  # ISBN-13 primeiro, mantendo a ordem do PDF


def main():
    aplica = "--aplica" in sys.argv
    sys.stdout.reconfigure(encoding="utf-8")
    T, _ = carrega()
    alvo = [w for w in T if w.get("tipo_id") in (4, 5) and not str(w.get("isbn") or "").strip()
            and w.get("isbn_status") != "nao_se_aplica" and w.get("arquivo")
            and (TRAB / w["arquivo"]).exists() and (TRAB / w["arquivo"]).suffix.lower() == ".pdf"]
    print("livros/capítulos sem ISBN com PDF local:", len(alvo), flush=True)
    rel, log = [], []
    for k, w in enumerate(alvo, 1):
        achados = isbns(TRAB / w["arquivo"])
        rel.append([w["id"], w["titulo"][:120], w["arquivo"], achados[0] if achados else "", " ".join(achados[1:])])
        if achados:
            obs = f"; outros ISBN no PDF: {', '.join(achados[1:])}" if achados[1:] else ""
            log.append([w["id"], "isbn", "", achados[0], f"PDF do próprio trabalho ({w['arquivo']})",
                        "ISBN impresso no PDF (ficha catalográfica), dígito verificador conferido" + obs])
            if aplica:
                w["isbn"] = achados[0]
        if k % 50 == 0:
            print(f"{k}/{len(alvo)}  com ISBN: {len(log)}", flush=True)
    with open(DATA / "isbn_dos_pdfs.csv", "w", encoding="utf-8-sig", newline="") as fh:
        wr = csv.writer(fh)
        wr.writerow(["registro", "titulo", "arquivo", "isbn", "outros_isbn"])
        wr.writerows(rel)
    print(f"FIM. {len(log)} de {len(alvo)} com ISBN no PDF", flush=True)
    if aplica and log:
        backup("antes_isbn_pdfs_20261122")
        grava(T)
        grava_log("correcoes_campos.csv", log, acrescenta=True)
        print("gravado em trabalhos.json e correcoes_campos.csv")


if __name__ == "__main__":
    main()
