"""
Corrige a base de referências do repositório (data/), conforme o plano aprovado em 21/11/2026.

    python -P backend/gerador/corrige_referencias.py              # correções + Crossref (usa cache)
    python -P backend/gerador/corrige_referencias.py --sem-crossref

Antes de alterar, copia a base para data/backup/<data>/. Gera:
  data/correcoes_aplicadas.csv     registro, campo, antes, depois, regra
  data/correcoes_pendentes.csv     o que precisa de decisão humana
  data/redirecionamentos.json      nº de registro removido (duplicata) -> nº que ficou
  data/crossref_cache.json         respostas do Crossref (para não consultar de novo)
Só altera a cópia offline (data/ e, depois do build, site/). O sistema original não é tocado.
"""
import argparse
import csv
import datetime
import json
import re
import shutil
import time
import unicodedata
import urllib.parse
import urllib.request
from collections import Counter, defaultdict
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data"
ARQS = ["trabalhos.json", "trabalhos.csv", "autores.csv", "trabalho_autor.csv", "trabalho_palavra_chave.csv"]

ap = argparse.ArgumentParser()
ap.add_argument("--sem-crossref", action="store_true")
args = ap.parse_args()

# ---------------------------------------------------------------- cópia de segurança
bk = DATA / "backup" / ("antes_correcao_" + datetime.date.today().strftime("%Y%m%d"))
if not bk.exists():
    bk.mkdir(parents=True)
    for a in ARQS:
        shutil.copy2(DATA / a, bk / a)
    print("Cópia de segurança em", bk)
else:
    # roda sempre sobre a base original guardada (o script pode ser repetido sem acumular efeitos)
    for a in ARQS:
        shutil.copy2(bk / a, DATA / a)
    print("Restaurada a base original de", bk, "antes de corrigir")

T = json.loads((DATA / "trabalhos.json").read_text(encoding="utf-8"))
with open(DATA / "autores.csv", encoding="utf-8-sig") as fh:
    AUT = {int(r["id"]): r for r in csv.DictReader(fh)}

LOG, PEND = [], []


def log(w, campo, antes, depois, regra):
    LOG.append([w["id"] if isinstance(w, dict) else w, campo, antes, depois, regra])


def pend(w, motivo):
    PEND.append([w["id"], (w.get("titulo") or "").strip(), motivo])


def ascii_up(s):
    return unicodedata.normalize("NFD", str(s or "")).encode("ascii", "ignore").decode().upper()


def norm(s):
    return re.sub(r"[^A-Z0-9]+", " ", ascii_up(s)).strip()


def chave_autor(s):
    return re.sub(r"[^A-Z,]", "", ascii_up(s)).rstrip(",")


def isbn13_ok(d):
    return len(d) == 13 and d.isdigit() and sum(int(c) * (1 if i % 2 == 0 else 3) for i, c in enumerate(d)) % 10 == 0


def isbn10_ok(d):
    return len(d) == 10 and re.fullmatch(r"\d{9}[\dX]", d) and sum((10 - i) * (10 if c == "X" else int(c)) for i, c in enumerate(d)) % 11 == 0


def preenchidos(w):
    return sum(1 for k in ("titulo", "autores", "publicado_por", "ano", "volume", "paginas", "cidade_pais", "isbn", "url", "arquivo")
               if str(w.get(k) or "").strip()) + len(w.get("palavras_chave_ids") or [])


# ---------------------------------------------------------------- 1. registros de teste
antes = len(T)
for w in [w for w in T if not (w.get("titulo") or "").strip() and any("HITMAN" in (a.get("nome") or "") for a in w.get("autores_lista") or [])]:
    log(w, "registro", "HITMAN (teste)", "removido", "registro de teste")
T = [w for w in T if not (not (w.get("titulo") or "").strip() and any("HITMAN" in (a.get("nome") or "") for a in w.get("autores_lista") or []))]
print("Registros de teste removidos:", antes - len(T))

# ---------------------------------------------------------------- 2. ISBN dos capítulos
ISBN_LIVRO = {"978859968814": "978-85-99688-14-4", "978650063082": "978-65-00-63082-4", "978650120757": "978-65-01-20757-5"}
for w in T:
    v = (w.get("isbn") or "").strip()
    if not v:
        continue
    d = re.sub(r"[^0-9Xx]", "", v).upper()
    if not d:
        if not (w.get("cidade_pais") or "").strip():
            log(w, "cidade_pais", "", v, "texto no campo ISBN movido para cidade")
            w["cidade_pais"] = v
        log(w, "isbn", v, "", "texto no campo ISBN movido para cidade")
        w["isbn"] = ""
        continue
    certo = ISBN_LIVRO.get(d[:12])
    if certo and v != certo:
        log(w, "isbn", v, certo, "ISBN do livro (capítulo tinha número a mais)")
        w["isbn"] = certo
    elif not certo and not (isbn13_ok(d) or isbn10_ok(d)):
        pend(w, f"ISBN inválido: {v}")

# ---------------------------------------------------------------- 3. links
for w in T:
    u = (w.get("url") or "").strip()
    if not u or re.fullmatch(r"https?://\S+\.\S+", u):
        continue
    novo = u
    if re.match(r"^10\.\d{4,9}/", u):
        novo = "https://doi.org/" + u
    elif re.match(r"^(www\.|doi\.org/|[a-z0-9-]+\.[a-z]{2,}\S*/)", u, re.I):
        novo = "https://" + u
    novo = novo.replace(" ", "-")
    if re.fullmatch(r"https?://\S+\.\S+", novo):
        log(w, "url", u, novo, "link sem https:// ou com espaço")
        w["url"] = novo
    else:
        pend(w, f"link malformado: {u}")

# ---------------------------------------------------------------- 4. páginas
for w in T:
    p = (w.get("paginas") or "").strip()
    if not p:
        continue
    n = re.sub(r"^(pp?\.?\s*)", "", p, flags=re.I)
    n = re.sub(r"[.,;]+$", "", n).strip()
    m = re.fullmatch(r"(\d+)\s*([pf])\.?", n, re.I)
    if m:
        n = f"{m.group(1)} {m.group(2).lower()}."
    if n != p:
        log(w, "paginas", p, n, "formato de páginas")
        w["paginas"] = n

# ---------------------------------------------------------------- 5. nomes de autor (tabela de autores)
INST = re.compile(r"^[^,]+$")


def corrige_nome(n):
    o = n
    n = re.sub(r"\s+", " ", n.strip())
    n = re.sub(r"\.{2,}", ".", n)
    if "/" in n or ";" in n:
        return o, "duas pessoas no mesmo nome"
    if "," not in n:
        m = re.fullmatch(r"(.+?[A-ZÀ-Ý]{2,}.*?)\s+((?:[A-Z]\.?\s?){1,4})", n)
        if m and len(m.group(1)) > 1:
            ini = "".join(c + "." for c in re.sub(r"[^A-Z]", "", m.group(2)))
            n = f"{m.group(1)}, {ini}"
        else:
            return n, None  # instituição ou nome sem iniciais: mantém
    sob, _, resto = n.partition(",")
    resto = resto.strip()
    if "," in resto:
        if re.fullmatch(r"[A-Z](\s*,\s*[A-Z])+\.?", resto):
            resto = re.sub(r"\s*,\s*", ".", resto)
        else:
            return o, "vírgula a mais no nome"
    resto = re.sub(r"\s+", "", resto) if re.fullmatch(r"([A-ZÀ-Ý]\.?\s*)+", resto) else resto
    if re.fullmatch(r"([A-ZÀ-Ý]\.)*[A-ZÀ-Ý]", resto):
        resto += "."
    if re.fullmatch(r"[A-ZÀ-Ý]{2,4}", resto) and len(resto) <= 3:
        resto = "".join(c + "." for c in resto)
    return f"{sob.strip()}, {resto}", None


nomes_pend = {}
NOME_ORIG = {aid: a["nome"] for aid, a in AUT.items()}
for aid, a in AUT.items():
    novo, problema = corrige_nome(a["nome"])
    if problema:
        nomes_pend[aid] = problema
    if novo != a["nome"]:
        log(f"autor {aid}", "nome", a["nome"], novo, "formato do nome de autor")
        a["nome"] = novo

# ---------------------------------------------------------------- 6. cadastros de autor duplicados
uso = Counter(x["id"] for w in T for x in (w.get("autores_lista") or []) if x.get("id"))
grupos = defaultdict(list)
for aid, a in AUT.items():
    if chave_autor(a["nome"]) and "," in a["nome"]:
        grupos[chave_autor(a["nome"])].append(aid)
troca = {}
for k, ids in grupos.items():
    if len(ids) < 2:
        continue
    ids.sort(key=lambda i: (-uso.get(i, 0), i))
    fica = ids[0]
    for i in ids[1:]:
        # nomes idênticos já no original são homônimos separados de propósito: só une variações de grafia
        if NOME_ORIG[i].strip() == NOME_ORIG[fica].strip():
            continue
        troca[i] = fica
        log(f"autor {i}", "cadastro", AUT[i]["nome"], f"unido ao autor {fica} ({AUT[fica]['nome']})", "autor cadastrado em dobro")
for w in T:
    for x in w.get("autores_lista") or []:
        if x.get("id") in troca:
            x["id"] = troca[x["id"]]
        if x.get("id") in AUT:
            x["nome"] = AUT[x["id"]]["nome"]
for i in troca:
    AUT.pop(i, None)
print("Cadastros de autor unidos:", len(troca))

# ---------------------------------------------------------------- 7. autor repetido no mesmo trabalho
for w in T:
    lista = w.get("autores_lista") or []
    vistos, nova = set(), []
    for x in lista:
        k = x.get("id") or chave_autor(x.get("nome"))
        if k in vistos:
            continue
        vistos.add(k)
        nova.append(x)
    if len(nova) != len(lista):
        if w["id"] == 3465:
            pend(w, "LI, H. aparece duas vezes: podem ser duas pessoas")
            continue
        log(w, "autores", " | ".join(x["nome"] for x in lista), " | ".join(x["nome"] for x in nova), "autor repetido")
        w["autores_lista"] = nova
    for aid in {x.get("id") for x in w.get("autores_lista") or []}:
        if aid in nomes_pend:
            pend(w, f"{nomes_pend[aid]}: {AUT[aid]['nome']}")
    w["autores"] = " | ".join(x["nome"] for x in w.get("autores_lista") or [])

# ---------------------------------------------------------------- 8. duplicatas
grupos = defaultdict(list)
for w in T:
    if (w.get("titulo") or "").strip():
        prim = (w.get("autores_lista") or [{}])[0].get("nome", "") if w.get("autores_lista") else ""
        grupos[(norm(w["titulo"]), str(w.get("ano") or ""), chave_autor(prim))].append(w)
redir, remover = {}, set()
for k, ws in grupos.items():
    if len(ws) < 2:
        continue
    ws.sort(key=lambda w: (-preenchidos(w), w["id"]))
    fica = ws[0]
    for o in ws[1:]:
        for campo in ("publicado_por", "volume", "paginas", "cidade_pais", "isbn", "url", "arquivo"):
            a, b = str(fica.get(campo) or "").strip(), str(o.get(campo) or "").strip()
            if not a and b:
                log(fica, campo, "", b, f"completado com a duplicata nº {o['id']}")
                fica[campo] = o[campo]
            elif a and b and norm(a) != norm(b):
                pend(fica, f"duplicata nº {o['id']} tinha {campo} diferente: '{b}' (ficou '{a}')")
        if len(o.get("autores_lista") or []) > len(fica.get("autores_lista") or []):
            log(fica, "autores", fica.get("autores", ""), o.get("autores", ""), f"lista de autores mais completa da duplicata nº {o['id']}")
            fica["autores_lista"], fica["autores"] = o["autores_lista"], o["autores"]
        uni = list(dict.fromkeys((fica.get("palavras_chave_ids") or []) + (o.get("palavras_chave_ids") or [])))
        if uni != (fica.get("palavras_chave_ids") or []):
            log(fica, "palavras_chave_ids", fica.get("palavras_chave_ids"), uni, f"palavras-chave somadas da duplicata nº {o['id']}")
            fica["palavras_chave_ids"] = uni
        if fica.get("tipo_id") != o.get("tipo_id"):
            pend(fica, f"duplicata nº {o['id']} tinha outro tipo de trabalho ({o.get('tipo_id')})")
        log(o, "registro", o["titulo"][:80], f"unido ao nº {fica['id']}", "duplicata")
        redir[o["id"]] = fica["id"]
        remover.add(o["id"])
T = [w for w in T if w["id"] not in remover]
print("Duplicatas unidas:", len(remover))

# pendências sem correção automática
for w in T:
    a = str(w.get("ano") or "")
    if a.isdigit() and int(a) > 2026:
        pend(w, f"ano no futuro: {a}")
    p = w.get("paginas") or ""
    nums = re.findall(r"\d+", p)
    if len(nums) == 2 and re.search(r"[-–]", p) and not re.search(r"[A-Za-z]", p):
        i, f = nums
        if len(f) < len(i):
            f = i[:len(i) - len(f)] + f
        if int(i) > int(f):
            pend(w, f"páginas invertidas: {p}")
    if not w.get("autores_lista"):
        pend(w, "trabalho sem autor")
    if (w.get("arquivo") or "").lower().endswith(".epub") or "EPUB" in (w.get("titulo") or ""):
        pend(w, "parece ser o mesmo livro em outro formato (ePUB)")

# ---------------------------------------------------------------- 9. Crossref (só preenche campos vazios)
cache_arq = DATA / "crossref_cache.json"
cache = json.loads(cache_arq.read_text(encoding="utf-8")) if cache_arq.exists() else {}
n_cr = 0
if not args.sem_crossref:
    alvo = []
    for w in T:
        m = re.search(r"10\.\d{4,9}/[^\s?#]+", w.get("url") or "")
        if not m:
            continue
        falta_art = w.get("tipo_id") == 1 and not (str(w.get("volume") or "").strip() and str(w.get("paginas") or "").strip())
        falta_isbn = w.get("tipo_id") in (4, 5, 6) and not (w.get("isbn") or "").strip()
        if falta_art or falta_isbn:
            alvo.append((w, m.group(0).rstrip(".,;)")))
    print("Consultas ao Crossref:", len(alvo), "(", sum(1 for _, d in alvo if d.lower() in cache), "em cache )")
    for w, doi in alvo:
        k = doi.lower()
        if k not in cache:
            url = "https://api.crossref.org/works/" + urllib.parse.quote(doi, safe="/")
            req = urllib.request.Request(url, headers={"User-Agent": "gemeo-offline-repositorio/1.0 (verificacao de referencias)"})
            try:
                with urllib.request.urlopen(req, timeout=20) as r:
                    msg = json.loads(r.read().decode("utf-8"))["message"]
                cache[k] = {c: msg.get(c) for c in ("title", "volume", "issue", "page", "ISBN", "container-title", "published")}
            except Exception as e:  # DOI inexistente no Crossref (outra agência) ou falha de rede
                cache[k] = {"erro": str(e)[:120]}
            time.sleep(0.25)
        c = cache[k]
        if "erro" in c:
            continue
        t_cr = norm((c.get("title") or [""])[0])
        t_db = norm(w.get("titulo"))
        if not t_cr or (t_cr[:40] not in t_db and t_db[:40] not in t_cr):
            pend(w, f"DOI {doi} aponta para outro título no Crossref: {(c.get('title') or [''])[0][:80]}")
            continue
        if w.get("tipo_id") == 1:
            if not str(w.get("volume") or "").strip() and c.get("volume"):
                v = c["volume"] + (f" ({c['issue']})" if c.get("issue") else "")
                log(w, "volume", "", v, f"Crossref (DOI {doi})")
                w["volume"] = v
                n_cr += 1
            if not str(w.get("paginas") or "").strip() and c.get("page"):
                log(w, "paginas", "", c["page"], f"Crossref (DOI {doi})")
                w["paginas"] = c["page"]
                n_cr += 1
        elif not (w.get("isbn") or "").strip() and c.get("ISBN"):
            log(w, "isbn", "", c["ISBN"][0], f"Crossref (DOI {doi})")
            w["isbn"] = c["ISBN"][0]
            n_cr += 1
    cache_arq.write_text(json.dumps(cache, ensure_ascii=False, indent=0), encoding="utf-8")
    print("Campos preenchidos pelo Crossref:", n_cr)

# ---------------------------------------------------------------- gravação
(DATA / "trabalhos.json").write_text(json.dumps(T, ensure_ascii=False, indent=1), encoding="utf-8")
with open(DATA / "trabalhos.csv", "w", encoding="utf-8-sig", newline="") as fh:
    wr = csv.writer(fh)
    cols = ["id", "titulo", "autores", "publicado_por", "ano", "volume", "paginas", "cidade_pais", "isbn", "url", "arquivo",
            "tipo_id", "palavras_chave_ids", "ordem_titulo"]
    wr.writerow(cols)
    for w in T:
        wr.writerow([";".join(map(str, w.get(c) or [])) if c == "palavras_chave_ids" else ("" if w.get(c) is None else w.get(c)) for c in cols])
with open(DATA / "trabalho_autor.csv", "w", encoding="utf-8-sig", newline="") as fh:
    wr = csv.writer(fh)
    wr.writerow(["trabalho_id", "ordem", "autor_id", "nome"])
    for w in T:
        for i, x in enumerate(w.get("autores_lista") or [], 1):
            wr.writerow([w["id"], i, x.get("id") or "", x.get("nome")])
with open(DATA / "trabalho_palavra_chave.csv", "w", encoding="utf-8-sig", newline="") as fh:
    wr = csv.writer(fh)
    wr.writerow(["trabalho_id", "palavra_chave_id"])
    for w in T:
        for c in w.get("palavras_chave_ids") or []:
            wr.writerow([w["id"], c])
tot = Counter(x["id"] for w in T for x in (w.get("autores_lista") or []) if x.get("id"))
with open(DATA / "autores.csv", "w", encoding="utf-8-sig", newline="") as fh:
    wr = csv.writer(fh)
    wr.writerow(["id", "nome", "total_trabalhos", "homonimos"])
    for aid, a in sorted(AUT.items(), key=lambda kv: ascii_up(kv[1]["nome"])):
        if tot.get(aid):
            wr.writerow([aid, a["nome"], tot[aid], a.get("homonimos", 0)])
(DATA / "redirecionamentos.json").write_text(json.dumps({str(k): v for k, v in redir.items()}, indent=1), encoding="utf-8")
with open(DATA / "correcoes_aplicadas.csv", "w", encoding="utf-8-sig", newline="") as fh:
    wr = csv.writer(fh)
    wr.writerow(["registro", "campo", "antes", "depois", "regra"])
    wr.writerows([[a, b, json.dumps(c, ensure_ascii=False) if isinstance(c, list) else c,
                   json.dumps(d, ensure_ascii=False) if isinstance(d, list) else d, e] for a, b, c, d, e in LOG])
vistos = set()
with open(DATA / "correcoes_pendentes.csv", "w", encoding="utf-8-sig", newline="") as fh:
    wr = csv.writer(fh)
    wr.writerow(["registro", "titulo", "o que decidir"])
    for p in PEND:
        if tuple(p) not in vistos:
            vistos.add(tuple(p))
            wr.writerow(p)
regras = Counter(r[4] if not r[4].startswith(("Crossref", "completado", "palavras-chave somadas", "lista de autores mais")) else
                 ("Crossref" if r[4].startswith("Crossref") else "duplicata: dados complementados") for r in LOG)
print(json.dumps({"trabalhos": len(T), "autores": sum(1 for a in AUT if tot.get(a)), "correcoes": len(LOG),
                  "pendentes": len(vistos), "por_regra": regras}, ensure_ascii=False, indent=1))
