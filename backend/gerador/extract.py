"""
Etapa 3 - Extração: HTML bruto (../raw) -> base de dados simples em ../data (JSON + CSV)

    python -P backend/gerador/extract.py

Arquivos gerados (ver data/LEIAME_DADOS.md):
    trabalhos.json / trabalhos.csv        repositório (1 linha por trabalho)
    autores.csv, trabalho_autor.csv       autores e vínculo N:N
    palavras_chave.csv, trabalho_palavra_chave.csv
    tipos_trabalho.csv
    producao.json / producao.csv          publicações da página Produção
    equipe.csv                            equipe da página Projeto
    paginas.json                          conteúdo das páginas institucionais (pt-br/en/es)
    i18n.json                             textos de interface (pt-br/en/es)
    formularios.json                      esquema dos formulários (contato, envio de material)
    layouts.json                          mapa de páginas: URL, template, CSS/JS, estrutura
"""
import csv
import json
import re
from collections import defaultdict
from pathlib import Path

from bs4 import BeautifulSoup, Comment

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "raw"
DATA = ROOT / "data"
LANGS = ["pt-br", "en", "es"]
BASE = "https://paradesporto.unifesp.br/"

# rótulo (pt-br) do detalhe do trabalho -> chave do campo
FIELD_KEYS = {
    "Título:": "titulo",
    "Autor(es):": "autores",
    "Publicado Por:": "publicado_por",
    "ISBN:": "isbn",
    "Ano de Publicação:": "ano",
    "Volume:": "volume",
    "Páginas:": "paginas",
    "Cidade ou País:": "cidade_pais",
    "URL:": "url",
    "Arquivo:": "arquivo",
}


# ----------------------------------------------------------------- utilidades
def soup(lang, rel):
    p = RAW / lang / rel
    return BeautifulSoup(p.read_text(encoding="utf-8"), "html.parser")


def T(el):
    return re.sub(r"\s+", " ", el.get_text(" ", strip=True)).strip() if el else ""


def write_csv(name, rows, fields):
    with open(DATA / name, "w", newline="", encoding="utf-8-sig") as fh:
        w = csv.DictWriter(fh, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow(r)


def write_json(name, obj):
    (DATA / name).write_text(json.dumps(obj, ensure_ascii=False, indent=1), encoding="utf-8")


def main_fragment(b):
    """HTML do conteúdo principal (entre o <nav> e o <footer>), sem comentários."""
    nav = b.find("nav")
    parts = []
    for sib in nav.find_next_siblings():
        if sib.name == "footer":
            break
        parts.append(sib)
    for p in parts:
        for c in p.find_all(string=lambda s: isinstance(s, Comment)):
            c.extract()
    return "\n".join(str(p) for p in parts)


# ------------------------------------------------------------ textos de UI
def extract_i18n():
    out = {}
    for L in LANGS:
        home = soup(L, "index.php.html")
        proj = soup(L, "projeto.php.html")
        repo = soup(L, "repositorio/index.php.html")
        tit = soup(L, "repositorio/titulo.php.html")
        prod = soup(L, "producao/index.php.html")
        t1667 = soup(L, "repositorio/trabalho.php__ct=1667.html")
        pt1667 = soup("pt-br", "repositorio/trabalho.php__ct=1667.html")

        langs_menu = {}
        for a in home.select(".dropdown-menu a"):
            code = re.search(r"lingua\('([^']+)'\)", a["href"]).group(1)
            langs_menu[code] = T(a)
        foot = [T(s) for s in home.select("footer strong")]
        labels = {}
        for fs_l, fs_pt in zip(t1667.select("fieldset"), pt1667.select("fieldset")):
            labels[FIELD_KEYS[T(fs_pt.legend)]] = T(fs_l.legend)
        info = t1667.select_one("fieldset i.bi")
        busca = tit.select_one(".col-md-auto")
        repo_cards = [T(c) for c in repo.select(".cardColor .card-body")]

        out[L] = {
            "html_lang": home.html.get("lang", L),
            "titulo_site": home.title.string.strip() if home.title else "",
            "idioma_atual": T(home.select_one(".dropdown-toggle")),
            "menu_idiomas": langs_menu,
            "botao_contato": T(home.select_one("a.contato")),
            "botao_voltar_cabecalho": T(proj.select_one(".textoLinkCabec strong")),
            "botao_voltar_rodape": t1667.select_one("#btnVoltar")["value"],
            "rodape_realizacao": foot[0] if foot else "",
            "rodape_apoio": foot[1] if len(foot) > 1 else "",
            "logo_alt": home.select_one(".logo a[href='index.php'] img").get("alt", ""),
            "logo_unifesp_alt": home.select_one("a[href='https://www.unifesp.br'] img").get("alt", ""),
            "rodape_alts": [i.get("alt", "") for i in home.select("footer img")],
            "repo_buscar_por": busca.contents[0].strip() if busca else "",
            "repo_pesquisar_placeholder": tit.select_one("input[name=b]").get("placeholder", ""),
            "repo_btn_material": T(repo.select_one(".btnMaterial")),
            "repo_cards": {"palavra-chave": repo_cards[0], "titulo": repo_cards[1],
                           "autor": repo_cards[2], "tipos-de-trabalhos": repo_cards[3]},
            "trabalho_rotulos": labels,
            "trabalho_info_publicado": info.get("title", "") if info else "",
            "producao_modal_titulo": T(prod.select_one("#txtTitulo")),
            "producao_modal_opcoes": [T(s) for s in prod.select("#mdlProducao strong")],
        }
        # títulos da barra verde (nav) de cada página
        menus = {}
        for key, rel in [("index", "index.php.html"), ("projeto", "projeto.php.html"),
                         ("contato", "contato.php.html"), ("accessercise", "accessercise.php.html"),
                         ("producao", "producao/index.php.html"), ("congresso", "congresso/banner.php.html"),
                         ("repositorio", "repositorio/index.php.html")]:
            menus[key] = T(soup(L, rel).select_one("nav .nomeMenu"))
        out[L]["menu_paginas"] = menus
    write_json("i18n.json", out)
    return out


# ------------------------------------------------------------ páginas fixas
def extract_paginas():
    pags = {}
    for L in LANGS:
        P = {}
        # HOME
        b = soup(L, "index.php.html")
        cards = []
        for a in b.select(".container > .row a"):
            card = a.select_one(".card")
            if not card:
                continue
            img = a.select_one("img")
            cards.append({
                "href": a["href"], "nova_aba": a.get("target") == "_blank",
                "imagem": img["src"], "alt": img.get("alt", ""), "rotulo": T(a.select_one("strong")),
            })
        insta = b.select_one(".divInsta a")
        acc = b.select_one(".divAccess a")
        P["index"] = {
            "cards": cards,
            "instagram": {"href": insta["href"], "rotulo": T(insta), "imagem": insta.img["src"]},
            "accessercise": {"href": acc["href"], "imagem": acc.img["src"], "alt": acc.img.get("alt", "")},
            "card_congresso_oculto": {"href": "congresso/", "imagem": "img/home/congresso.png",
                                      "obs": "card comentado no HTML original (não exibido)"},
        }
        # PROJETO
        b = soup(L, "projeto.php.html")
        c = b.select_one("nav").find_next_sibling("div")
        top = c.select_one(".text-center")
        hs = top.find_all("h3")
        paras = [T(p) for p in top.find_all("p") if not p.find("a")]
        links = [{"texto": T(a), "href": a["href"]} for a in top.select("p a")]
        grupos = []
        for fs in c.select("fieldset"):
            membros = []
            for lab in fs.select("label"):
                st = lab.find("strong")
                funcao = T(st) if st else ""
                nome = T(lab).replace(funcao, "", 1).strip(" -") if funcao else T(lab)
                membros.append({"funcao": funcao, "nome": nome})
            grupos.append({"grupo": T(fs.legend), "membros": membros})
        P["projeto"] = {
            "titulos": [T(h) for h in hs],
            "objetivo_paragrafos": paras,
            "links_parceiros": links,
            "coordenacao": T(top.find("h5")),
            "equipe": grupos,
        }
        # ACCESSERCISE
        b = soup(L, "accessercise.php.html")
        c = b.select_one("nav").find_next_sibling("div")
        P["accessercise"] = {
            "imagem_app": c.select_one("img.img-fluid")["src"],
            "imagem_app_alt": c.select_one("img.img-fluid").get("alt", ""),
            "qr": c.select_one("img[src*=Qr]")["src"],
            "site": c.select_one(".divAccess a")["href"],
            "titulo": T(c.find("h3")),
            "paragrafos": [T(p) for p in c.select("p.h5")],
            "lojas": [{"href": a["href"], "imagem": a.img["src"], "alt": a.img.get("alt", "")}
                      for a in c.select(".gap-3 a")],
        }
        # CONGRESSO (banner)
        b = soup(L, "congresso/banner.php.html")
        blocos = []
        for d in b.select("[data-bs-spy] > div[id]"):
            itens = []
            for pag in d.select(".pag"):
                img, aud, vid = pag.find("img"), pag.find("audio"), pag.find("video")
                itens.append({"imagem": img["src"] if img else "",
                              "audio": aud["src"] if aud else "",
                              "video": vid["src"] if vid else ""})
            blocos.append({"id": d["id"], "titulo": T(d.find("h4")), "itens": itens})
        P["congresso"] = {"blocos": blocos}
        # PRODUÇÃO: botão do rodapé da página (cards ficam em producao.json)
        b = soup(L, "producao/index.php.html")
        btn = b.select_one("a[href*='banner.php'] button")
        P["producao"] = {"botao_congresso": T(btn), "botao_congresso_href": "../congresso/banner.php"}
        # CONTATO e MATERIAL: guardamos o fragmento HTML (formulários complexos)
        P["contato"] = {"conteudo_html": main_fragment(soup(L, "contato.php.html"))}
        P["material"] = {"conteudo_html": main_fragment(soup(L, "repositorio/material.php.html"))}
        pags[L] = P
    write_json("paginas.json", pags)

    rows = []
    for gi, g in enumerate(pags["pt-br"]["projeto"]["equipe"]):
        g_en = pags["en"]["projeto"]["equipe"][gi]
        g_es = pags["es"]["projeto"]["equipe"][gi]
        for mi, m in enumerate(g["membros"]):
            rows.append({"grupo_ordem": gi + 1, "grupo_pt": g["grupo"], "grupo_en": g_en["grupo"],
                         "grupo_es": g_es["grupo"], "ordem": mi + 1, "nome": m["nome"],
                         "funcao_pt": m["funcao"], "funcao_en": g_en["membros"][mi]["funcao"],
                         "funcao_es": g_es["membros"][mi]["funcao"]})
    rows.insert(0, {"grupo_ordem": 0, "grupo_pt": "Coordenação", "grupo_en": pags["en"]["projeto"]["titulos"][1],
                    "grupo_es": pags["es"]["projeto"]["titulos"][1], "ordem": 1,
                    "nome": pags["pt-br"]["projeto"]["coordenacao"], "funcao_pt": "Coordenador",
                    "funcao_en": "Coordinator", "funcao_es": "Coordinador"})
    write_csv("equipe.csv", rows, list(rows[0].keys()))
    return pags


# ------------------------------------------------------------ formulários
def extract_forms():
    forms = {}
    for key, rel in [("contato", "contato.php.html"), ("material", "repositorio/material.php.html")]:
        per_lang = {}
        for L in LANGS:
            b = soup(L, rel)
            f = b.select_one("form.row")
            campos = []
            for el in f.find_all(["input", "select", "textarea"]):
                if el.get("type") in ("submit",):
                    continue
                lab = f.find("label", attrs={"for": el.get("id")}) if el.get("id") else None
                c = {"tag": el.name, "nome": el.get("name"), "id": el.get("id"),
                     "tipo": el.get("type", el.name), "obrigatorio": el.has_attr("required"),
                     "rotulo": T(lab).replace(" *", "").strip() if lab else "",
                     "placeholder": el.get("placeholder", ""), "maxlength": el.get("maxlength", ""),
                     "valor": el.get("value", "") if el.get("type") in ("hidden", "radio") else ""}
                if el.name == "select":
                    c["opcoes"] = [{"valor": o.get("value"), "texto": T(o)} for o in el.find_all("option")]
                campos.append(c)
            per_lang[L] = {"metodo": f.get("method", "get"), "acao": f.get("action", rel.replace(".html", "")),
                           "campos": campos}
        forms[key] = per_lang
    write_json("formularios.json", forms)


# ------------------------------------------------------------ produção
def extract_producao():
    per_lang = {}
    for L in LANGS:
        b = soup(L, "producao/index.php.html")
        itens = []
        for h3 in b.select(".container h3"):
            secao = T(h3)
            grid = h3.find_parent("div").find_next_sibling("div")
            for col in grid.select(".col"):
                img = col.select_one("img")
                a = col.find("a")
                # o PHP original repete data-* do card anterior em cards sem modal;
                # só valem quando data-bs-toggle="modal"
                modal = img.get("data-bs-toggle") == "modal"
                itens.append({
                    "secao": secao, "titulo": T(col.select_one("strong")),
                    "imagem": img["src"], "alt": img.get("alt", ""),
                    "pdf": img.get("data-pdf", "") if modal else "",
                    "epub": img.get("data-epub", "") if modal else "",
                    "mp3": img.get("data-mp3", "") if modal else "",
                    "link_direto": a["href"] if a and a.get("href") else "",
                })
        per_lang[L] = itens
    rows = []
    for i, it in enumerate(per_lang["pt-br"]):
        en, es = per_lang["en"][i], per_lang["es"][i]
        # os cards são alinhados por posição (a capa/PDF pode mudar por idioma)
        if len(per_lang["en"]) != len(per_lang["pt-br"]) or len(per_lang["es"]) != len(per_lang["pt-br"]):
            raise SystemExit("producao: quantidade de cards difere entre idiomas")
        secoes_pt = list(dict.fromkeys(x["secao"] for x in per_lang["pt-br"]))
        rows.append({
            "id": i + 1, "secao_ordem": secoes_pt.index(it["secao"]) + 1,
            "secao_pt": it["secao"], "secao_en": en["secao"], "secao_es": es["secao"],
            "titulo_pt": it["titulo"], "titulo_en": en["titulo"], "titulo_es": es["titulo"],
            "imagem": it["imagem"], "imagem_en": en["imagem"], "imagem_es": es["imagem"], "alt_pt": it["alt"], "alt_en": en["alt"], "alt_es": es["alt"],
            "pdf": it["pdf"] and "conteudo/" + it["pdf"], "epub": it["epub"] and "conteudo/" + it["epub"],
            "mp3": it["mp3"] and "conteudo/" + it["mp3"], "link_direto": it["link_direto"],
            # alguns idiomas apontam para versões traduzidas do PDF
            "pdf_en": en["pdf"] and "conteudo/" + en["pdf"], "pdf_es": es["pdf"] and "conteudo/" + es["pdf"],
            "mp3_en": en["mp3"] and "conteudo/" + en["mp3"], "mp3_es": es["mp3"] and "conteudo/" + es["mp3"],
            "epub_en": en["epub"] and "conteudo/" + en["epub"], "epub_es": es["epub"] and "conteudo/" + es["epub"],
            "link_direto_en": en["link_direto"], "link_direto_es": es["link_direto"],
        })
    write_json("producao.json", rows)
    write_csv("producao.csv", rows, list(rows[0].keys()))
    return rows


# ------------------------------------------------------------ repositório
def extract_repositorio():
    # tipos (accordion) nos 3 idiomas
    tipos, tipo_de = [], {}
    tb = {L: soup(L, "repositorio/tipos-de-trabalhos.php.html") for L in LANGS}
    for item in tb["pt-br"].select(".accordion-item"):
        btn = item.select_one(".accordion-button")
        tid = int(re.search(r"(\d+)$", btn["data-bs-target"]).group(1))
        nomes = {}
        for L in LANGS:
            bl = tb[L].select_one(f"button[data-bs-target='#pnlAbertoTipo{tid}']")
            nomes[L] = T(bl)
        cts = [int(i["value"]) for i in item.select("input[name=ct]")]
        for ct in cts:
            tipo_de[ct] = tid
        tipos.append({"id": tid, "pt": nomes["pt-br"], "en": nomes["en"], "es": nomes["es"], "total": len(cts)})

    # palavras-chave nos 3 idiomas
    kw = {}
    for L in LANGS:
        for a in soup(L, "repositorio/palavra-chave.php.html").select("a[href^='titulo.php?c=']"):
            cid = int(a["href"].split("=")[1])
            kw.setdefault(cid, {"id": cid})[L if L != "pt-br" else "pt"] = T(a)
    kw_de = defaultdict(list)
    for cid in kw:
        b = soup("pt-br", f"repositorio/titulo.php__c={cid}.html")
        cts = [int(i["value"]) for i in b.select("input[name=ct]")]
        kw[cid]["total"] = len(cts)
        for ct in cts:
            kw_de[ct].append(cid)

    # autores (nome -> ids)
    autores = []
    por_nome = defaultdict(list)
    for a in soup("pt-br", "repositorio/autor.php.html").select("a[href^='titulo.php?a=']"):
        aid = int(a["href"].split("=")[1])
        nome = T(a)
        autores.append({"id": aid, "nome": nome})
        por_nome[nome.upper()].append(aid)

    _cache_autor = {}

    def obras_do_autor(aid):
        if aid not in _cache_autor:
            p = RAW / "pt-br" / f"repositorio/titulo.php__a={aid}.html"
            html = p.read_text(encoding="utf-8") if p.exists() else ""
            _cache_autor[aid] = {int(x) for x in re.findall(r"name='ct' value='(\d+)'", html)}
        return _cache_autor[aid]

    # ordem de exibição da listagem "Título" (ordem alfabética do servidor)
    ordem = {int(i["value"]): n for n, i in
             enumerate(soup("pt-br", "repositorio/titulo.php.html").select("input[name=ct]"))}

    trabalhos, ta, tk = [], [], []
    sem_autor_id = defaultdict(int)
    for f in sorted(RAW.glob("pt-br/repositorio/trabalho.php__ct=*.html"),
                    key=lambda p: int(re.search(r"ct=(\d+)", p.name).group(1))):
        ct = int(re.search(r"ct=(\d+)", f.name).group(1))
        b = BeautifulSoup(f.read_text(encoding="utf-8"), "html.parser")
        w = {"id": ct}
        for fs in b.select(".divCentro fieldset"):
            key = FIELD_KEYS.get(T(fs.legend))
            val = fs.select_one(".col-sm-10")
            if key == "url":
                a = val.find("a")
                w[key] = a["href"] if a else T(val)
            elif key == "arquivo":
                a = val.find("a")
                w[key] = a["href"] if a else ""
            elif key:
                w[key] = T(val)
        nomes = [n.strip() for n in w.get("autores", "").split("|") if n.strip()]
        w["autores_lista"] = []
        for pos, n in enumerate(nomes, 1):
            ids = por_nome.get(n.upper(), [])
            aid = ids[0] if ids else None
            if len(ids) > 1:  # homônimos: usa a página do autor baixada pelo crawler
                for cand in ids:
                    if ct in obras_do_autor(cand):
                        aid = cand
                        break
            if not ids:
                sem_autor_id[n] += 1
            w["autores_lista"].append({"id": aid, "nome": n})
            ta.append({"trabalho_id": ct, "ordem": pos, "autor_id": aid or "", "nome": n})
        w["tipo_id"] = tipo_de.get(ct)
        w["palavras_chave_ids"] = sorted(kw_de.get(ct, []))
        for cid in w["palavras_chave_ids"]:
            tk.append({"trabalho_id": ct, "palavra_chave_id": cid})
        w["ordem_titulo"] = ordem.get(ct)
        trabalhos.append(w)

    cont = defaultdict(int)
    for r in ta:
        if r["autor_id"]:
            cont[r["autor_id"]] += 1
    for a in autores:
        a["total_trabalhos"] = cont.get(a["id"], 0)
        a["homonimos"] = len(por_nome[a["nome"].upper()]) - 1

    campos = ["id", "titulo", "autores", "publicado_por", "ano", "volume", "paginas",
              "cidade_pais", "isbn", "url", "arquivo", "tipo_id", "palavras_chave_ids", "ordem_titulo"]
    out = []
    for w in trabalhos:
        o = {k: w.get(k, "") for k in campos}
        o["autores_lista"] = w["autores_lista"]
        out.append(o)
    write_json("trabalhos.json", out)
    flat = [{**o, "palavras_chave_ids": ";".join(map(str, o["palavras_chave_ids"])),
             "tipo_id": o["tipo_id"] or ""} for o in out]
    write_csv("trabalhos.csv", flat, campos)
    write_csv("autores.csv", autores, ["id", "nome", "total_trabalhos", "homonimos"])
    write_csv("trabalho_autor.csv", ta, ["trabalho_id", "ordem", "autor_id", "nome"])
    kws = sorted(kw.values(), key=lambda x: x["id"])
    write_csv("palavras_chave.csv", kws, ["id", "pt", "en", "es", "total"])
    write_csv("trabalho_palavra_chave.csv", tk, ["trabalho_id", "palavra_chave_id"])
    write_csv("tipos_trabalho.csv", tipos, ["id", "pt", "en", "es", "total"])
    return {"trabalhos": len(out), "autores": len(autores), "palavras_chave": len(kws), "tipos": len(tipos),
            "vinculos_autor": len(ta), "autores_sem_id": len(sem_autor_id),
            "vinculos_palavra": len(tk), "trabalhos_sem_tipo": sum(1 for o in out if not o["tipo_id"]),
            "trabalhos_com_arquivo": sum(1 for o in out if o["arquivo"])}


# ------------------------------------------------------------ layouts / mapa
PAGES = [
    ("index", "index.php", "index.php.html", "home"),
    ("projeto", "projeto.php", "projeto.php.html", "interna"),
    ("contato", "contato.php", "contato.php.html", "interna"),
    ("accessercise", "accessercise.php", "accessercise.php.html", "interna"),
    ("producao", "producao/", "producao/index.php.html", "interna"),
    ("congresso", "congresso/banner.php", "congresso/banner.php.html", "interna"),
    ("repositorio", "repositorio/", "repositorio/index.php.html", "repositorio"),
    ("repo-titulo", "repositorio/titulo.php", "repositorio/titulo.php.html", "repositorio"),
    ("repo-autor", "repositorio/autor.php", "repositorio/autor.php.html", "repositorio"),
    ("repo-palavra-chave", "repositorio/palavra-chave.php", "repositorio/palavra-chave.php.html", "repositorio"),
    ("repo-tipos", "repositorio/tipos-de-trabalhos.php", "repositorio/tipos-de-trabalhos.php.html", "repositorio"),
    ("repo-material", "repositorio/material.php", "repositorio/material.php.html", "repositorio"),
    ("repo-trabalho", "repositorio/trabalho.php?ct={id}", "repositorio/trabalho.php__ct=1667.html", "repositorio"),
]


def extract_layouts():
    lay = []
    for key, url, rel, tpl in PAGES:
        b = soup("pt-br", rel)
        head = b.head
        css = [l["href"] for l in head.find_all("link", rel="stylesheet")]
        js = [s["src"] for s in head.find_all("script", src=True)]
        main = b.select_one("nav").find_next_sibling()
        cabec = b.select_one(".cabec")
        lay.append({
            "chave": key, "url_original": BASE + url, "template": tpl,
            "titulo_html": b.title.string.strip() if b.title else "",
            "titulo_barra": T(b.select_one("nav .nomeMenu")),
            "css": css, "js": js,
            "cabecalho": "botao_contato" if cabec.select_one("a.contato") else "botao_voltar",
            "container_principal": " ".join(main.get("class", [])) if main else "",
            "componentes": sorted({c for el in main.find_all(class_=True) for c in el["class"]
                                   if c.startswith(("card", "accordion", "modal", "form", "btn", "row-cols", "col-"))}),
            "formularios": [{"action": f.get("action", ""), "method": f.get("method", "get")}
                            for f in main.find_all("form")][:3],
        })
    write_json("layouts.json", lay)


def main():
    DATA.mkdir(exist_ok=True)
    extract_i18n()
    extract_paginas()
    extract_forms()
    prod = extract_producao()
    stats = extract_repositorio()
    extract_layouts()
    stats["producao"] = len(prod)
    write_json("_estatisticas.json", stats)
    print(json.dumps(stats, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
