"""
Verifica a qualidade dos dados das referências do repositório (data/trabalhos.json).

    python -P backend/gerador/verifica_referencias.py

Saídas:
  data/verificacao_referencias.csv   uma linha por registro com problema (id, status, problemas)
  data/verificacao_resumo.json       contagens e exemplos por regra (usado no painel)

Não acessa a internet: confere o conteúdo dos campos, não se os links/PDFs respondem.
"""
import csv
import json
import re
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data"
T = json.loads((DATA / "trabalhos.json").read_text(encoding="utf-8"))
with open(DATA / "tipos_trabalho.csv", encoding="utf-8-sig") as fh:
    TIPOS = {int(r["id"]): r["pt"] for r in csv.DictReader(fh)}
with open(DATA / "palavras_chave.csv", encoding="utf-8-sig") as fh:
    CHAVES = {int(r["id"]) for r in csv.DictReader(fh)}
ANO_ATUAL = 2026

# (código, gravidade, nome, explicação)
REGRAS = [
    ("E01", "erro", "Sem título", "O campo título está vazio."),
    ("E02", "erro", "Registro de teste", "Título ou autor indica cadastro de teste (ex.: HITMAN, TESTE)."),
    ("E03", "erro", "Sem autor", "Nenhum autor cadastrado."),
    ("E04", "erro", "Autores divergentes", "A lista de autores do registro não bate com o texto de autores."),
    ("E05", "erro", "Autor repetido", "O mesmo autor aparece duas vezes no registro."),
    ("E06", "erro", "Ano impossível", "Ano no futuro ou anterior a 1950."),
    ("E07", "erro", "Páginas invertidas", "Página inicial maior que a final (ex.: 120-35)."),
    ("E08", "erro", "ISBN inválido", "O dígito verificador ou o tamanho do ISBN não confere."),
    ("E09", "erro", "Link malformado", "O endereço não começa com http(s):// ou tem espaços."),
    ("E10", "erro", "Tipo inexistente", "O tipo de trabalho não existe na tabela de tipos."),
    ("E11", "erro", "Palavra-chave inexistente", "Uma palavra-chave ligada ao registro não existe na tabela."),
    ("E12", "erro", "Provável duplicata", "Mesmo título, mesmo ano e mesmo primeiro autor de outro registro."),
    ("E13", "erro", "Caracteres corrompidos", "Texto com acentuação quebrada (ex.: Ã§, Ã£, �)."),
    ("A01", "aviso", "Sem data", "Ano vazio ou s/d."),
    ("A02", "aviso", "Sem palavra-chave", "Nenhuma palavra-chave: o trabalho não aparece na navegação por tema."),
    ("A03", "aviso", "Sem fonte", "Campo 'publicado por' (revista, evento, editora) vazio."),
    ("A04", "aviso", "Artigo sem volume ou páginas", "Artigo de revista sem volume e/ou páginas."),
    ("A05", "aviso", "Livro sem ISBN", "Livro ou capítulo sem ISBN (manuais e itens conferidos como 'sem ISBN, não se aplica' não entram)."),
    ("A06", "aviso", "Sem link e sem PDF", "Não há como acessar o texto a partir do repositório."),
    ("A07", "aviso", "Nome de autor fora do padrão", "Nome não segue 'SOBRENOME, I.' (ex.: falta vírgula ou iniciais)."),
    ("A08", "aviso", "Título muito curto", "Título com menos de 12 caracteres."),
    ("A09", "aviso", "Espaços extras", "Espaços no início/fim ou duplicados em título, fonte ou autores."),
    ("A10", "aviso", "Título repetido", "Mesmo título de outro registro, com ano ou autor diferente."),
    ("A11", "aviso", "Páginas em formato irregular", "Páginas com texto fora do padrão (ex.: 'p.', letras)."),
    ("A12", "aviso", "Arquivo não é PDF", "O arquivo anexado não termina em .pdf."),
]
INFO = {r[0]: r for r in REGRAS}
MOJIBAKE = re.compile(r"Ã[\x80-\xbf§£¡©³ª¢º]|Â[\xa0-\xbf]|�|â€")
# SOBRENOME, I.  /  SOBRENOME, I.J.  /  SOBRENOME, I. J.  (qualquer letra maiúscula, inclusive Ş, Š, Ł...)
NOME_OK = re.compile(r"^[^\W\d_][^,;/]*,\s*(?:[^\W\d_]{1,3}\.\s?-?\s?)+(?:\s*(?:JR|JUNIOR|FILHO|NETO|SOBRINHO)\.?)?$")
# cadastro de teste: título ou sobrenome que é só uma palavra de teste (não pega "teste de agilidade")
TESTE = re.compile(r"^\s*(HITMAN|TESTE|TEST|ASDF|XXX+|LOREM.*|AAA+)\s*[.,]?\s*$")
# páginas de revistas eletrônicas e suplementos: e31, e381-e388, S5-S10, A66-A67
PAG_ELETR = re.compile(r"^[A-Za-z]?\d+(\s*[-–—]\s*[A-Za-z]?\d+)?$")


def norm(s):
    s = unicodedata.normalize("NFD", str(s or "")).encode("ascii", "ignore").decode().upper()
    return re.sub(r"[^A-Z0-9]+", " ", s).strip()


def isbn_ok(s):
    d = re.sub(r"[^0-9Xx]", "", s or "").upper()
    if len(d) == 10:
        if not re.fullmatch(r"\d{9}[\dX]", d):
            return False
        soma = sum((10 - i) * (10 if c == "X" else int(c)) for i, c in enumerate(d))
        return soma % 11 == 0
    if len(d) == 13 and d.isdigit():
        soma = sum(int(c) * (1 if i % 2 == 0 else 3) for i, c in enumerate(d))
        return soma % 10 == 0
    return False


achados = defaultdict(list)       # id -> [(código, detalhe)]
por_regra = defaultdict(list)     # código -> [(id, título, detalhe)]


def marca(w, cod, detalhe=""):
    achados[w["id"]].append((cod, detalhe))
    por_regra[cod].append((w["id"], (w.get("titulo") or "").strip()[:110], detalhe))


chave_dup = defaultdict(list)
chave_tit = defaultdict(list)
for w in T:
    tit = w.get("titulo") or ""
    aut_lista = [a for a in (w.get("autores_lista") or []) if a.get("nome")]
    nomes = [a["nome"] for a in aut_lista]
    ano = str(w.get("ano") or "").strip()
    tp = w.get("tipo_id")
    if not tit.strip():
        marca(w, "E01")
    candidatos = [tit] + [a.get("nome", "").split(",")[0] for a in (w.get("autores_lista") or [])]
    m = next((c for c in candidatos if c and TESTE.match(c.upper())), None)
    if m:
        marca(w, "E02", m.strip())
    if not aut_lista:
        marca(w, "E03")
    else:
        txt = [x.strip() for x in (w.get("autores") or "").split("|") if x.strip()]
        if txt and [norm(x) for x in txt] != [norm(x) for x in nomes]:
            marca(w, "E04", f"texto tem {len(txt)}, lista tem {len(nomes)}")
        rep = [n for n, c in Counter(norm(x) for x in nomes).items() if c > 1]
        if rep:
            marca(w, "E05", ", ".join(rep))
        # sem vírgula e sem iniciais no fim = autor institucional (CPB, BRITISH CANOEING...): aceito
        fora = [n for n in nomes if (not NOME_OK.match(n.strip()) or n != n.upper() or ".." in n)
                and not ("," not in n and not re.search(r"\s([A-Z]\.?){1,4}$", n.strip()))]
        if fora:
            marca(w, "A07", "; ".join(fora[:3]))
    if not ano or ano.lower() in ("s/d", "sd", "s.d."):
        marca(w, "A01")
    elif not ano.isdigit() or int(ano) > ANO_ATUAL or int(ano) < 1950:
        marca(w, "E06", ano)
    pag = (w.get("paginas") or "").strip()
    if pag:
        nums = re.findall(r"\d+", pag)
        # total de folhas/páginas ("55 f.", "157 p.") é válido em tese, livro, manual etc. (não em artigo)
        if tp != 1 and re.fullmatch(r"\d+\s*[fp]\.?", pag):
            pass
        elif not PAG_ELETR.match(pag) and re.search(r"[^\d\s\-–—/,;]", pag):
            marca(w, "A11", pag)
        elif len(nums) == 2 and re.search(r"[-–—]", pag) and not re.search(r"[eES]", pag):
            ini, fim = nums
            # "441-51" é a forma abreviada de 441-451 (estilo Vancouver): expande antes de comparar
            if len(fim) < len(ini):
                fim = ini[:len(ini) - len(fim)] + fim
            if int(ini) > int(fim):
                marca(w, "E07", pag)
    isbn = (w.get("isbn") or "").strip()
    if isbn and not isbn_ok(isbn):
        marca(w, "E08", isbn)
    url = (w.get("url") or "").strip()
    if url and not re.fullmatch(r"https?://[^\s]+\.[^\s]+", url):
        marca(w, "E09", url[:80])
    if tp not in TIPOS:
        marca(w, "E10", str(tp))
    ruins = [c for c in (w.get("palavras_chave_ids") or []) if c not in CHAVES]
    if ruins:
        marca(w, "E11", ", ".join(map(str, ruins)))
    for campo in ("titulo", "autores", "publicado_por", "cidade_pais"):
        v = w.get(campo) or ""
        mm = MOJIBAKE.search(v)
        if mm:
            marca(w, "E13", f"{campo}: …{v[max(0, mm.start() - 15):mm.end() + 15]}…")
            break
    if not (w.get("palavras_chave_ids") or []):
        marca(w, "A02")
    if not (w.get("publicado_por") or "").strip():
        marca(w, "A03")
    if tp == 1:
        faltam = [n for n, c in (("volume", "volume"), ("páginas", "paginas")) if not (w.get(c) or "").strip()]
        if faltam:
            marca(w, "A04", "sem " + " e ".join(faltam))
    # Manual não cobra ISBN (muitos são documentos oficiais sem ISBN); "nao_se_aplica" = conferido que não tem
    if tp in (4, 5) and not isbn and w.get("isbn_status") != "nao_se_aplica":
        marca(w, "A05", TIPOS.get(tp, ""))
    if not url and not (w.get("arquivo") or "").strip():
        marca(w, "A06")
    if tit.strip() and len(tit.strip()) < 12:
        marca(w, "A08", tit.strip())
    for campo in ("titulo", "publicado_por", "autores"):
        v = w.get(campo) or ""
        if v and (v != v.strip() or "  " in v):
            marca(w, "A09", campo)
            break
    arq = (w.get("arquivo") or "").strip()
    if arq and not arq.lower().endswith(".pdf"):
        marca(w, "A12", arq[-40:])
    if tit.strip():
        nt = norm(tit)
        chave_dup[(nt, ano, norm(nomes[0]) if nomes else "")].append(w)
        chave_tit[nt].append(w)

for k, ws in chave_dup.items():
    if len(ws) > 1:
        ids = [w["id"] for w in ws]
        for w in ws:
            marca(w, "E12", "mesmo que nº " + ", ".join(str(i) for i in ids if i != w["id"]))
for k, ws in chave_tit.items():
    grupos = {(str(w.get("ano") or ""), norm((w.get("autores_lista") or [{"nome": ""}])[0].get("nome", "")) if w.get("autores_lista") else "") for w in ws}
    if len(ws) > 1 and len(grupos) > 1:
        ids = [w["id"] for w in ws]
        for w in ws:
            if not any(c == "E12" for c, _ in achados[w["id"]]):
                marca(w, "A10", "também nº " + ", ".join(str(i) for i in ids if i != w["id"])[:60])

# ---------------------------------------------------------------- saídas
status = {}
for w in T:
    cods = {c for c, _ in achados.get(w["id"], [])}
    status[w["id"]] = "erro" if any(c.startswith("E") for c in cods) else "aviso" if cods else "ok"
cont = Counter(status.values())
por_tipo = defaultdict(Counter)
for w in T:
    por_tipo[TIPOS.get(w.get("tipo_id"), "?")][status[w["id"]]] += 1
por_ano = defaultdict(Counter)
for w in T:
    a = str(w.get("ano") or "")
    faixa = "s/d" if not a.isdigit() else ("até 1999" if int(a) < 2000 else f"{int(a) // 5 * 5}–{int(a) // 5 * 5 + 4}")
    por_ano[faixa][status[w["id"]]] += 1
# campos preenchidos
campos = {"Título": "titulo", "Autores": "autores", "Ano": "ano", "Fonte": "publicado_por", "Volume": "volume",
          "Páginas": "paginas", "Cidade/país": "cidade_pais", "ISBN": "isbn", "Link": "url", "PDF": "arquivo"}
preench = {n: sum(1 for w in T if str(w.get(c) or "").strip() and str(w.get(c)).strip().lower() != "s/d") for n, c in campos.items()}
preench["Palavras-chave"] = sum(1 for w in T if w.get("palavras_chave_ids"))

resumo = {
    "total": len(T), "status": dict(cont), "registros_com_problema": len(achados),
    "regras": [{"cod": c, "grav": g, "nome": n, "explica": e, "n": len(por_regra[c]),
                "exemplos": [{"id": i, "t": t, "d": d} for i, t, d in por_regra[c][:12]]} for c, g, n, e in REGRAS],
    "por_tipo": {k: dict(v) for k, v in sorted(por_tipo.items(), key=lambda kv: -sum(kv[1].values()))},
    "por_ano": {k: dict(por_ano[k]) for k in sorted(por_ano, key=lambda x: ("0" if x == "até 1999" else "9" if x == "s/d" else x))},
    "preenchimento": preench,
}
(DATA / "verificacao_resumo.json").write_text(json.dumps(resumo, ensure_ascii=False, indent=1), encoding="utf-8")
idx = {w["id"]: w for w in T}
with open(DATA / "verificacao_referencias.csv", "w", encoding="utf-8-sig", newline="") as fh:
    wr = csv.writer(fh)
    wr.writerow(["id", "status", "titulo", "ano", "tipo", "codigos", "problemas"])
    for i in sorted(achados, key=lambda i: (status[i] != "erro", i)):
        w = idx[i]
        wr.writerow([i, status[i], (w.get("titulo") or "").strip(), w.get("ano"), TIPOS.get(w.get("tipo_id"), ""),
                     " ".join(sorted({c for c, _ in achados[i]})),
                     " | ".join(f"{INFO[c][2]}" + (f" ({d})" if d else "") for c, d in achados[i])])
print(json.dumps({"total": len(T), "status": dict(cont)}, ensure_ascii=False))
for r in resumo["regras"]:
    print(f'{r["cod"]} {r["grav"]:5} {r["n"]:5}  {r["nome"]}')
