"""Leitura e gravação da base (trabalhos.json/.csv, autores.csv, trabalho_autor.csv) e registro de correções.

Usado pelos scripts de ajuste de 21/11/2026 (padroniza_nomes.py, busca_pdfs.py, completa_campos.py).
"""
import csv
import json
import shutil
import unicodedata
from collections import Counter
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
DATA = RAIZ / "data"
UA = "ParadesportoOffline/1.0 (copia offline do repositorio paradesporto.unifesp.br)"
COLS = ["id", "titulo", "autores", "publicado_por", "ano", "volume", "paginas", "cidade_pais", "isbn", "url", "arquivo",
        "tipo_id", "palavras_chave_ids", "ordem_titulo"]
LOG_COLS = ["registro", "campo", "antes", "depois", "fonte", "motivo"]


def ascii_up(s):
    return unicodedata.normalize("NFD", str(s or "")).encode("ascii", "ignore").decode().upper()


def carrega():
    T = json.loads((DATA / "trabalhos.json").read_text(encoding="utf-8"))
    with open(DATA / "autores.csv", encoding="utf-8-sig") as fh:
        AUT = {int(r["id"]): r for r in csv.DictReader(fh)}
    return T, AUT


def backup(nome):
    bk = DATA / "backup" / nome
    if not bk.exists():
        bk.mkdir(parents=True)
        for a in ("trabalhos.json", "trabalhos.csv", "autores.csv", "trabalho_autor.csv"):
            shutil.copy2(DATA / a, bk / a)
    return bk


def grava(T, AUT=None):
    (DATA / "trabalhos.json").write_text(json.dumps(T, ensure_ascii=False, indent=1), encoding="utf-8")
    with open(DATA / "trabalhos.csv", "w", encoding="utf-8-sig", newline="") as fh:
        wr = csv.writer(fh)
        wr.writerow(COLS + ["isbn_status"])
        for w in T:
            wr.writerow([";".join(map(str, w.get(c) or [])) if c == "palavras_chave_ids" else ("" if w.get(c) is None else w.get(c))
                         for c in COLS + ["isbn_status"]])
    if AUT is None:
        return
    with open(DATA / "trabalho_autor.csv", "w", encoding="utf-8-sig", newline="") as fh:
        wr = csv.writer(fh)
        wr.writerow(["trabalho_id", "ordem", "autor_id", "nome"])
        for w in T:
            for i, x in enumerate(w.get("autores_lista") or [], 1):
                wr.writerow([w["id"], i, x.get("id") or "", x.get("nome")])
    tot = Counter(x["id"] for w in T for x in (w.get("autores_lista") or []) if x.get("id"))
    with open(DATA / "autores.csv", "w", encoding="utf-8-sig", newline="") as fh:
        wr = csv.writer(fh)
        wr.writerow(["id", "nome", "total_trabalhos", "homonimos"])
        for aid, a in sorted(AUT.items(), key=lambda kv: ascii_up(kv[1]["nome"])):
            if tot.get(aid):
                wr.writerow([aid, a["nome"], tot[aid], a.get("homonimos", 0)])


def grava_log(nome, linhas, cols=LOG_COLS, acrescenta=False):
    arq = DATA / nome
    novo = not (acrescenta and arq.exists())
    with open(arq, "w" if novo else "a", encoding="utf-8-sig" if novo else "utf-8", newline="") as fh:
        wr = csv.writer(fh)
        if novo:
            wr.writerow(cols)
        wr.writerows(linhas)
