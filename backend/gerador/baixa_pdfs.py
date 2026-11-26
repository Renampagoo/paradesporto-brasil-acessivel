"""Baixa os PDFs dos trabalhos do repositório (site original) para site/repositorio/trabalhos/.

- só baixa o que ainda não existe localmente (pode ser interrompido e retomado)
- pausa entre downloads para não sobrecarregar o servidor da Unifesp
- confere se o arquivo baixado é mesmo um PDF
- relatório: data/pdfs_download.csv (id, arquivo, status, bytes)
"""
import csv
import json
import time
import urllib.request
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
SITE = RAIZ.parent / "frontend" / "site" / "repositorio"
BASE = "https://paradesporto.unifesp.br/repositorio/"
UA = "ParadesportoOffline/1.0 (copia offline do repositorio)"

T = json.loads((RAIZ / "data" / "trabalhos.json").read_text(encoding="utf-8"))
alvos = [(w["id"], w["arquivo"]) for w in T if w.get("arquivo")]
rel = []
ok = falha = ja = 0
for n, (wid, arq) in enumerate(alvos, 1):
    dst = SITE / arq
    if dst.exists() and dst.stat().st_size > 0:
        ja += 1
        rel.append((wid, arq, "ja_existia", dst.stat().st_size))
        continue
    dst.parent.mkdir(parents=True, exist_ok=True)
    try:
        req = urllib.request.Request(BASE + arq, headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=60) as r:
            dados = r.read()
        if not dados.startswith(b"%PDF"):
            raise ValueError("resposta não é PDF")
        dst.write_bytes(dados)
        ok += 1
        rel.append((wid, arq, "baixado", len(dados)))
    except Exception as e:  # noqa: BLE001
        falha += 1
        rel.append((wid, arq, f"falha: {e}", 0))
    if n % 50 == 0:
        print(f"{n}/{len(alvos)}  baixados {ok}  já existiam {ja}  falhas {falha}", flush=True)
    time.sleep(0.4)

with open(RAIZ / "data" / "pdfs_download.csv", "w", encoding="utf-8-sig", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["id", "arquivo", "status", "bytes"])
    w.writerows(rel)
print(json.dumps({"total": len(alvos), "baixados": ok, "ja_existiam": ja, "falhas": falha}, ensure_ascii=False))
