"""Monta data/decisoes_para_revisar.csv (nada é aplicado). python -P backend/gerador/prepara_decisoes.py"""
import csv, json, re, sys, unicodedata
from collections import defaultdict
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from dados_io import DATA, RAIZ, carrega
sys.stdout.reconfigure(encoding="utf-8")
T, _ = carrega(); I = {w["id"]: w for w in T}
TIP = {int(r["id"]): r["pt"] for r in csv.DictReader(open(DATA / "tipos_trabalho.csv", encoding="utf-8-sig"))}
V = {int(r["id"]): r for r in csv.DictReader(open(DATA / "verificacao_referencias.csv", encoding="utf-8-sig"))}
def n(s): return re.sub(r"[^A-Z0-9]+", " ", unicodedata.normalize("NFD", str(s or "")).encode("ascii","ignore").decode().upper()).strip()
def aut(w): return {n(a["nome"].split(",")[0]) for a in w.get("autores_lista") or []}
def resumo(w): return f'{TIP.get(w["tipo_id"])}; {w.get("ano")}; {(w.get("autores") or "")[:70]}; {(w.get("publicado_por") or "")[:50]}; vol {w.get("volume") or "-"}; p {w.get("paginas") or "-"}; {"PDF" if w.get("arquivo") else "sem PDF"}'
L = []
# 1) títulos repetidos / prováveis duplicatas
g = defaultdict(list)
for i, r in V.items():
    if set(r["codigos"].split()) & {"A10", "E12"}:
        g[n(I[i]["titulo"])].append(I[i])
for k, ws in g.items():
    ws.sort(key=lambda w: w["id"])
    a0 = ws[0]
    for w in ws[1:]:
        comum = aut(a0) & aut(w); uni = aut(a0) | aut(w)
        jac = len(comum) / max(1, len(uni))
        mesmo_ano = str(a0.get("ano")) == str(w.get("ano"))
        if jac >= 0.5 and mesmo_ano and a0["tipo_id"] == w["tipo_id"]:
            rec, mot = "UNIR (duplicata real)", "mesmos autores, mesmo ano e mesmo tipo"
        elif jac >= 0.5:
            rec, mot = "MANTER os dois (mesma pesquisa, publicações diferentes)", "mesmos autores, mas ano ou tipo diferente (ex.: resumo de congresso e artigo)"
        elif not comum and len(n(a0["titulo"])) < 40:
            rec, mot = "MANTER os dois (trabalhos diferentes)", "título genérico e autores diferentes"
        elif not comum:
            rec, mot = "MANTER os dois (trabalhos diferentes)", "nenhum autor em comum"
        else:
            rec, mot = "REVISAR", f"autores em parte iguais ({len(comum)} de {len(uni)})"
        L.append(["título repetido", f'{a0["id"]} x {w["id"]}', a0["titulo"][:120], f'nº {a0["id"]}: {resumo(a0)} || nº {w["id"]}: {resumo(w)}', rec, mot])
# 2) títulos curtos
for i, r in V.items():
    if "A08" in r["codigos"].split():
        w = I[i]
        rec = "MANTER (é o título do capítulo/verbete dentro do livro)" if w["tipo_id"] == 5 else "COMPLETAR o título a partir do PDF/fonte"
        L.append(["título muito curto", i, w["titulo"], resumo(w), rec, f'fonte: {(w.get("publicado_por") or "")[:80]}'])
# 3) erros
for i, r in V.items():
    w = I[i]; c = set(r["codigos"].split())
    if "E06" in c: L.append(["ano impossível", i, w["titulo"][:120], resumo(w), "CONFERIR no documento; se for edição prevista, usar o ano da publicação atual ou deixar s/d", f'ano {w.get("ano")}'])
    if "E07" in c: L.append(["páginas invertidas", i, w["titulo"][:120], resumo(w), "CORRIGIR pelas páginas do DOI (se a busca achar) ou trocar para 680-975", f'páginas {w.get("paginas")}'])
    if "E08" in c: L.append(["ISBN inválido", i, w["titulo"][:120], resumo(w), "APAGAR o ISBN (978-99-40000-000 é um número de preenchimento, não existe)", w.get("isbn")])
    if "A11" in c: L.append(["páginas irregulares", i, w["titulo"][:120], resumo(w), "CONFERIR no PDF/DOI; '669.2-669' e similares parecem erro de digitação (sugestão: manter só o intervalo numérico)", f'páginas {w.get("paginas")}'])
    if "A12" in c: L.append(["arquivo não é PDF", i, w["titulo"][:120], resumo(w), "MANTER o .epub (é o arquivo original; foi baixado) e aceitar .epub no verificador", w.get("arquivo")])
    if "E03" in c: L.append(["sem autor", i, w["titulo"][:120], resumo(w), "BUSCAR o autor no PDF/fonte; se for documento institucional, usar a instituição como autor", ""])
    if "E12" in c and not any(x[1].startswith(str(i)) or x[1].endswith(str(i)) for x in L): pass
# 3b) sem data: evidências achadas no PDF local (texto ou metadado de criação do arquivo)
EVID = {2736: "Crossref (DOI 10.5212/PraxEduc.v.12i2.0005): Souza, J. V.; Munster, M. A.; Leiberman, L.; Costa, M. P. R. -> SOUZA, J.V. | VAN MUNSTER, M.A. | LIEBERMAN, L. | COSTA, M.P.R.",
        4641: "capa do PDF: 'Regras Oficiais ... 2017-2020 / Janeiro 2018 - CBVD' -> autor institucional CONFEDERAÇÃO BRASILEIRA DE VOLEIBOL PARA DEFICIENTES",
        4642: "capa do PDF: 'Regras Oficiais de Voleibol Sentado / Janeiro 2022 - CBVD' -> autor institucional CONFEDERAÇÃO BRASILEIRA DE VOLEIBOL PARA DEFICIENTES",
        2718: "mesmo livro de 'Pedagogia do Paradesporto' (versão epub) -> copiar autores do registro do PDF",
        4590: "texto: comissão 'constituida el 16 de Noviembre del 2017'; PDF criado em 12/2017 -> sugerir 2017",
        4855: "texto cita Pequim 2008; PDF criado em 11/2009 -> sugerir [2009?] (data provável, ABNT)"}
for i, r in V.items():
    c = set(r["codigos"].split())
    if "A01" in c:
        w = I[i]; ev = EVID.get(i, "")
        if not ev and w.get("arquivo"):
            try:
                import pypdf, logging; logging.disable(logging.CRITICAL)
                d = (pypdf.PdfReader(RAIZ.parent / "frontend" / "site" / "repositorio" / w["arquivo"]).metadata or {}).get("/CreationDate", "")
                ev = f"só metadado do PDF: criado em {d[2:6]}" if d else ""
            except Exception: pass
        L.append(["sem data", i, w["titulo"][:120], resumo(w), "usar data provável entre colchetes [AAAA?] (ABNT) se houver evidência; senão manter s/d", ev or "nenhuma evidência no registro"])
for i in (2736, 4641, 4642, 2718):
    for x in L:
        if x[0] == "sem autor" and x[1] == i: x[5] = EVID[i]; x[4] = "APLICAR o autor indicado na evidência"
# 4) nomes ambíguos
for r in csv.DictReader(open(DATA / "padronizacao_para_decidir.csv", encoding="utf-8-sig")):
    nome = r["nome"]
    rec = {"PRADO, JUNIOR, M.V.": "PRADO JUNIOR, M.V.", "CAMPOS, FILHO, O.": "CAMPOS FILHO, O.", "ACCO, JÚNIOR, J.": "ACCO JÚNIOR, J.",
           "ALIPOUR, BANAEI, H.": "ALIPOUR BANAEI, H. (sobrenome composto)", "HARNISCH, ALMEIDA, J.J.G.": "conferir: HARNISCH, G.S. + ALMEIDA, J.J.G.?",
           "DIJK, J-WV.": "VAN DIJK, J.-W.", "NZ, PARALYMPIC": "PARALYMPICS NEW ZEALAND (autor institucional)",
           "TEJERO, J.P. (ED)": "TEJERO, J.P. (Ed.)", "ET AL.": "REMOVER e buscar os autores reais", "N. F.": "REMOVER e buscar o autor real",
           "MCKEEMAN/HOPKINS, V.": "dividir em dois autores (conferir iniciais na fonte)", "RAVACHE, ": "completar as iniciais pela fonte (PDF local)"}.get(nome, "dividir nos autores corretos, na ordem da fonte")
    L.append(["nome de autor", r["registro"], I[int(r["registro"])]["titulo"][:120], nome, rec, r["motivo"]])
# 5) PDFs que o site original não entrega
for r in csv.DictReader(open(DATA / "pdfs_download.csv", encoding="utf-8-sig")):
    if r["status"].startswith("falha"):
        L.append(["PDF quebrado no site original", r["id"], I[int(r["id"])]["titulo"][:120], r["arquivo"], "ver resultado da busca nova; se não achar, limpar o campo arquivo (link quebrado)", r["status"][:80]])
# 6) os 120 de correcoes_pendentes
for r in csv.DictReader(open(DATA / "correcoes_pendentes.csv", encoding="utf-8-sig")):
    o = r["o que decidir"]
    if o.startswith("duplicata"): rec = "MANTER o valor do registro que ficou; copiar o campo da duplicata só se o atual estiver vazio"
    elif o.startswith("parece ser o mesmo livro"): rec = "MANTER separados se ISBN diferente (impresso x e-book); citar o outro na descrição"
    elif o.startswith("vírgula a mais"): rec = "juntar partícula ao sobrenome (ex.: PRADO JUNIOR, M.V.)"
    elif o.startswith("trabalho sem autor"): rec = "ver item 'sem autor'"
    else: rec = "REVISAR"
    L.append(["pendente anterior", r["registro"], r["titulo"][:120], o, rec, "data/correcoes_pendentes.csv"])
with open(DATA / "decisoes_para_revisar.csv", "w", encoding="utf-8-sig", newline="") as fh:
    wr = csv.writer(fh); wr.writerow(["categoria", "registros", "titulo", "dados", "recomendação", "motivo"]); wr.writerows(L)
from collections import Counter
print(len(L), Counter(x[0] for x in L)); print(Counter(x[4].split(" (")[0] for x in L if x[0]=="título repetido"))
