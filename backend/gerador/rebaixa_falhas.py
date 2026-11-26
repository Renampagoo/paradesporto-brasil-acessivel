"""Tenta de novo os PDFs que falharam em baixa_pdfs.py (streaming, tempo maior). python -P backend/gerador/rebaixa_falhas.py"""
import csv, time, urllib.request
from pathlib import Path
RAIZ = Path(__file__).resolve().parent.parent
SITE = RAIZ.parent / "frontend" / "site" / "repositorio"
BASE = "https://paradesporto.unifesp.br/repositorio/"
UA = "ParadesportoOffline/1.0 (copia offline do repositorio)"
rel = list(csv.DictReader(open(RAIZ / "data/pdfs_download.csv", encoding="utf-8-sig")))
for r in rel:
    if not r["status"].startswith("falha"):
        continue
    dst = SITE / r["arquivo"]
    if dst.exists() and dst.stat().st_size > 0:
        r["status"] = "baixado (2a tentativa)"; continue
    tmp = dst.with_suffix(".part")
    try:
        req = urllib.request.Request(BASE + r["arquivo"], headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=180) as resp, open(tmp, "wb") as fh:
            ctype = resp.headers.get("Content-Type", "")
            while True:
                b = resp.read(1 << 20)
                if not b: break
                fh.write(b)
        ini = tmp.read_bytes()[:4]
        ok = ini == b"%PDF" or (r["arquivo"].endswith(".epub") and ini[:2] == b"PK")
        if not ok:
            raise ValueError(f"resposta não é PDF ({ctype}, começa com {ini!r})")
        tmp.replace(dst); r["status"] = "baixado (2a tentativa)"; r["bytes"] = dst.stat().st_size
    except Exception as e:
        tmp.unlink(missing_ok=True); r["status"] = f"falha 2a tentativa: {str(e)[:90]}"
    print(r["id"], r["status"], flush=True)
    time.sleep(2)
with open(RAIZ / "data/pdfs_download.csv", "w", encoding="utf-8-sig", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=["id", "arquivo", "status", "bytes"]); w.writeheader(); w.writerows(rel)
