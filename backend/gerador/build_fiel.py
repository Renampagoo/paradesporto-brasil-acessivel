"""
Etapa 4 - Gera o gêmeo offline em ../site a partir da base de dados ../data

    python -P backend/gerador/build.py

- Reproduz o markup/classes CSS do site original (Bootstrap 5.3 + CSS próprios).
- Um arquivo por página e idioma, na mesma estrutura de pastas do original:
      index.html (pt-br)   index.en.html   index.es.html
      repositorio/titulo.html, repositorio/titulo.en.html, ...
- Filtros das listagens (?l= letra, ?b= busca, ?a= autor, ?c= palavra-chave) e o
  detalhe do trabalho (repositorio/trabalho.html?ct=ID) rodam em JavaScript sobre
  site/data/*.js, que é gerado a partir de data/*.json.
- Funciona abrindo site/index.html direto no navegador (file://), sem servidor.
"""
import csv
import html
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
SITE = ROOT.parent / "frontend" / "site"
LANGS = ["pt-br", "en", "es"]
SUFFIX = {"pt-br": "", "en": ".en", "es": ".es"}
LETRAS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"

CDN_MAP = {
    "bootstrap.min.css": "vendor/bootstrap/bootstrap.min.css",
    "bootstrap.bundle.min.js": "vendor/bootstrap/bootstrap.bundle.min.js",
    "jquery.min.js": "vendor/jquery/jquery.min.js",
    "jquery.mask.js": "vendor/jquery/jquery.mask.js",
    "intlTelInput.css": "vendor/intl-tel-input/css/intlTelInput.css",
    "intlTelInput.min.js": "vendor/intl-tel-input/js/intlTelInput.min.js",
    "bootstrap-icons.min.css": "vendor/bootstrap-icons/bootstrap-icons.min.css",
}
# scripts do original que dependem do servidor (substituídos por offline/*.js)
DROP_JS = ("js/js.js", "rybena.js", "js-contato.js", "js-material.js")

E = lambda s: html.escape(str(s or ""), quote=True)  # noqa: E731


# ------------------------------------------------------------------ dados
def load_json(n):
    return json.loads((DATA / n).read_text(encoding="utf-8"))


def load_csv(n):
    with open(DATA / n, encoding="utf-8-sig") as fh:
        return list(csv.DictReader(fh))


I18N = load_json("i18n.json")
PAG = load_json("paginas.json")
LAYOUTS = {l["chave"]: l for l in load_json("layouts.json")}
PRODUCAO = load_json("producao.json")
TRAB = load_json("trabalhos.json")
AUTORES = load_csv("autores.csv")
PALAVRAS = load_csv("palavras_chave.csv")
TIPOS = load_csv("tipos_trabalho.csv")
LK = {"pt-br": "pt", "en": "en", "es": "es"}


# ------------------------------------------------------------------ helpers
def out_name(rel_php: str, lang: str) -> str:
    """'repositorio/titulo.php' -> 'repositorio/titulo.en.html'; 'producao/' -> 'producao/index.html'"""
    if rel_php.endswith("/") or rel_php == "":
        rel_php += "index.php"
    return re.sub(r"\.php$", "", rel_php) + SUFFIX[lang] + ".html"


def link(href: str, lang: str) -> str:
    """Converte links internos do original (.php) para as páginas geradas."""
    if re.match(r"^(https?:|mailto:|javascript:|#)", href):
        return href
    path, _, q = href.partition("?")
    if path.endswith("/") or path.endswith(".php") or path == "":
        path = out_name(path, lang)
    return path + ("?" + q if q else "")


def head(lang, layout_key, root, extra_js=()):
    lay = LAYOUTS[layout_key]
    t = I18N[lang]
    css, js = [], []
    for href in lay["css"]:
        base = href.split("?")[0].rsplit("/", 1)[-1]
        if "fonts.googleapis.com" in href:
            fam = re.search(r"family=([A-Za-z]+)", href).group(1).lower()
            css.append(f"{root}vendor/fonts/{fam}.css")
        elif href.startswith("http"):
            css.append(root + CDN_MAP[base])
        else:
            css.append(href)
    for src in lay["js"]:
        base = src.split("?")[0].rsplit("/", 1)[-1]
        if src.startswith("http"):
            js.append(root + CDN_MAP[base])
        elif not any(d in src for d in DROP_JS):
            js.append(src)
    js.append(f"{root}offline/offline.js")
    js += [root + x for x in extra_js]
    # ordem do original: bootstrap css, js, jquery..., css próprios
    links = "\n".join(f'    <link href="{E(c)}" rel="stylesheet">' for c in css)
    scripts = "\n".join(f'    <script src="{E(s)}"></script>' for s in js)
    return f"""<!DOCTYPE html>
<html lang="{E(t['html_lang'])}">
<head>
    <meta charset="UTF-8">
    <meta http-equiv="X-UA-Compatible" content="IE=edge">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <meta name="generator" content="gemeo-offline paradesporto.unifesp.br">
    <link rel="icon" href="{root}img/head/paradesporto-icon.png" sizes="16x16" type="image/png">
{links}
{scripts}
    <title>{E(lay['titulo_html'] if lang == 'pt-br' else t['titulo_site'])}</title>
</head>
<body data-lang="{lang}" data-root="{root}">
"""


def header(lang, root, variant, logo_href):
    t = I18N[lang]
    flag = {"pt-br": "lang-pt", "en": "lang-en", "es": "lang-es"}
    menu = "".join(
        f'\n\t\t\t\t\t\t<li><a class="dropdown-item" href="javascript:lingua(\'{c}\');">'
        f'<img src="{root}img/head/{flag[c]}.png" class="bandeira">{E(t["menu_idiomas"][c])}</a></li>'
        for c in ["en", "es", "pt-br"])
    if variant == "home":
        right = f"""
					<div class="">
						<a href="https://www.unifesp.br"><img src="{root}img/head/logo-unifesp.png" alt='{E(t['logo_unifesp_alt'])}' style="width:120px; height:auto;"></a>
						<br>
						<a href="{link('contato.php', lang)}" class="btn btnVerde contato" role="button">
							{E(t['botao_contato'])}
						</a>
					</div>"""
    else:
        right = f"""
					<div class="text-center">
						<a href="javascript: history.go(-1)" class="textoLinkCabec">
							<img src="{root}img/head/voltar.png" style="width:130px; height:auto;"><br>
							<strong class="text-center">{E(t['botao_voltar_cabecalho'])}</strong>
						</a>
					</div>
					<div class="">
						<a href="https://www.unifesp.br"><img src="{root}img/head/logo-unifesp.png" alt='{E(t['logo_unifesp_alt'])}' style="width:120px; height:auto;"></a>
					</div>"""
    return f"""	<div class="container cabec">
		<div class="row">
			<div class="col-12 btnDireito">
				<div class="dropdown">
					<button class="btn btnVerde btn-sm dropdown-toggle" type="button" data-bs-toggle="dropdown" aria-expanded="false">
						<img src="{root}img/head/{flag[lang]}.png" class="bandeira">{E(t['idioma_atual'])}
					</button>
					<ul class="dropdown-menu">{menu}
					</ul>
				</div>
			</div>
			<div class="col-sm-8 logo">
				<p class="text-center">
					<a href="{logo_href}"><img src="{root}img/head/logo.png" alt='{E(t['logo_alt'])}'></a>
				</p>
			</div>
			<div class="col-sm-4 ">
				<div class="d-flex logo-head logo">{right}
				</div>
			</div>
		</div>
	</div>
"""


def nav(titulo=""):
    span = f"<span class='navbar-brand mb-0 h1 nomeMenu'>{E(titulo)}</span>" if titulo else ""
    return f"""    <nav class="navbar navbar-expand corVerde">
        <div class="container-fluid">
            <div class="collapse navbar-collapse justify-content-center">
                {span}
            </div>
        </div>
    </nav>
"""


def footer(lang, root):
    t = I18N[lang]
    alts = t["rodape_alts"] + ["", "", ""]
    return f"""<footer class="corVerde">
    <div class="logo-foot justify-content-between espTop8">
        <div class="text-center">
            <strong>{E(t['rodape_realizacao'])}</strong>
            <br>
            <div class="espTop2">
                <img src="{root}img/foot/logo-educa.png" style="width:90px; height:auto; margin-left: 10px;" alt="{E(alts[0])}">
                <img src="{root}img/foot/logo_unifesp_branco.png" style="width:130px; height:auto;" alt="{E(alts[1])}">
            </div>
        </div>
        <div class="d-flex logo-head">
            <div class="text-center" style="max-width:330px;">
                <strong>{E(t['rodape_apoio'])}</strong>
                <br>
                <img src="{root}img/foot/ministerio-esporte.png" style="width:100%; height:auto;" alt="{E(alts[2])}">
            </div>
        </div>
    </div>
</footer>
</body>
</html>
"""


def write(rel, content):
    p = SITE / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(content, encoding="utf-8")


def page(lang, key, rel_php, body, variant="interna", logo_href=None, extra_js=(), menu=None):
    depth = rel_php.count("/")
    root = "../" * depth
    if logo_href is None:
        logo_href = link(root + "index.php", lang) if depth else link("index.php", lang)
    titulo_menu = I18N[lang]["menu_paginas"].get(menu or key, "") if (menu or key) else ""
    doc = (head(lang, key, root, extra_js) + header(lang, root, variant, logo_href) +
           nav(titulo_menu) + body + footer(lang, root))
    write(out_name(rel_php, lang), doc)


# ------------------------------------------------------------------ páginas institucionais
def build_home(lang):
    P = PAG[lang]["index"]
    cards = ""
    for c in P["cards"]:
        tgt = ' target="_blank"' if c["nova_aba"] else ""
        cls = "card text-center cardHome responsive-bord h-100" if c["nova_aba"] and "anchor" in c["href"] \
            else "card text-center cardHome responsive-bord rounded-4 h-100"
        cards += f"""
        <div class="col">
            <a href="{E(link(c['href'], lang))}"{tgt}>
                <div class="{cls}">
                    <div class="card-body responsive-bory-card">
                        <img class="card-img-top" src="{E(c['imagem'])}" alt="{E(c['alt'])}">
                        <strong class="responsive-font-example">{E(c['rotulo'])}</strong>
                    </div>
                </div>
            </a>
        </div>"""
    ins, acc = P["instagram"], P["accessercise"]
    body = f"""    <div class="container">
    <div class="row row row-cols-1 row-cols-md-5 g-4 top40">{cards}
    </div>
    <div class="container text-center my-4">
        <div class="row justify-content-center align-items-center g-3">
            <div class="col-12 col-sm-auto">
                <div class="divInsta">
                    <a href="{E(ins['href'])}" target="_blank" class="d-inline-flex align-items-center gap-2 text-decoration-none">
                        <img src="{E(ins['imagem'])}" alt="Instagram">
                        <strong>{E(ins['rotulo'])}</strong>
                    </a>
                </div>
            </div>
            <div class="col-12 col-sm-auto">
                <div class="divAccess">
                    <a href="{E(link(acc['href'], lang))}">
                        <img src="{E(acc['imagem'])}" alt="{E(acc['alt'])}">
                    </a>
                </div>
            </div>
        </div>
    </div>
</div>
<br>
"""
    page(lang, "index", "index.php", body, variant="home", menu="__none__")


def build_projeto(lang):
    P = PAG[lang]["projeto"]
    tt = P["titulos"] + ["", "", ""]
    paras = "\n            <br>\n".join(f'            <p class="h5">{E(p)}</p>' for p in P["objetivo_paragrafos"])
    links = "\n".join(f'            <p class="h5"><a href="{E(l["href"])}" target="_blank">{E(l["texto"])}</a></p>'
                      for l in P["links_parceiros"])
    grupos = ""
    for g in P["equipe"]:
        membros = ""
        for m in g["membros"]:
            label = f"<strong>{E(m['funcao'])}</strong> - {E(m['nome'])}" if m["funcao"] else E(m["nome"])
            membros += f"""
                <div class="form-check">
                    <label class="form-check-label">{label}</label>
                </div>"""
        grupos += f"""
        <fieldset class="row mb-3">
            <legend class="col-form-label col-sm-2 pt-0"><strong>{E(g['grupo'])}</strong></legend>
            <div class="col-sm-10">{membros}
            </div>
        </fieldset>"""
    body = f"""    <div class="container">
        <div class="text-center">
            <br>
            <h3>{E(tt[0])}</h3>
{paras}
            <br>
{links}
            <br>
            <h3>{E(tt[1])}</h3>
            <h5>{E(P['coordenacao'])}</h5>
            <br>
            <h3>{E(tt[2])}</h3>
        </div>{grupos}
    </div>
    <br>
"""
    page(lang, "projeto", "projeto.php", body)


def build_accessercise(lang):
    P = PAG[lang]["accessercise"]
    paras = "\n".join(f'                <p class="h5">{E(p)}</p>' for p in P["paragrafos"])
    lojas = "\n".join(f'''                    <a href="{E(l['href'])}" target="_blank">
                        <img src="{E(l['imagem'])}" alt="{E(l['alt'])}" class="img-fluid" style="max-height:60px;">
                    </a>''' for l in P["lojas"])
    body = f"""    <div class="container my-5">
        <div class="row align-items-center">
            <div class="col-12 col-md-4 text-center mb-4 mb-md-0">
                <img src="{E(P['imagem_app'])}" alt="{E(P['imagem_app_alt'])}" class="img-fluid">
            </div>
            <div class="col-12 col-md-8 text-center">
                <img src="{E(P['qr'])}" alt="QR Code" style="width:150px;">
                <div class="divAccess my-3">
                    <a href="{E(P['site'])}" target="_blank" class="h4 d-block">{E(P['site'])}</a>
                </div>
                <h3>{E(P['titulo'])}</h3>
{paras}
                <div class="d-flex justify-content-center gap-3 mt-4 flex-wrap">
{lojas}
                </div>
            </div>
        </div>
    </div>
    <br>
"""
    page(lang, "accessercise", "accessercise.php", body)


def offline_form(fragment, lang):
    """Fragmento de formulário salvo do original -> versão offline (sem POST ao servidor)."""
    f = re.sub(r'\s(method="post"|onsubmit="[^"]*")', "", fragment)
    f = f.replace('<form class="row g-3"', '<form class="row g-3 form-offline"', 1)
    return f + "\n<br>\n"


def build_contato(lang):
    body = offline_form(PAG[lang]["contato"]["conteudo_html"], lang)
    page(lang, "contato", "contato.php", body, extra_js=("offline/form.js",))


def build_congresso(lang):
    blocos = ""
    for b in PAG[lang]["congresso"]["blocos"]:
        itens = []
        for it in b["itens"]:
            if it["video"]:
                itens.append(f'<div class="pag">\n<video src="{E(it["video"])}" type="audio/mpeg" controls="controls"></video>\n</div>')
            else:
                aud = (f'\n<div class="centro">\n<audio src="{E(it["audio"])}" type="audio/mpeg" controls="controls"></audio>\n</div>'
                       if it["audio"] else "")
                itens.append(f'<div class="pag">\n<img src="{E(it["imagem"])}">{aud}\n</div>')
        h4 = f"<h4>{E(b['titulo'])}</h4>\n" if b["titulo"] else ""
        blocos += f'<div id="{E(b["id"])}">\n{h4}' + "\n<br>\n".join(itens) + "\n</div>\n<br>\n"
    body = f"""    <div class="container">
        <div class="divMed">
            <div data-bs-spy="scroll" data-bs-target="#navScroll" data-bs-root-margin="0px 0px -40%" data-bs-smooth-scroll="true" class="bg-body-tertiary p-3 rounded-2" tabindex="0">
{blocos}
            </div>
        </div>
    </div>
    <br>
"""
    page(lang, "congresso", "congresso/banner.php", body)


def build_producao(lang):
    t = I18N[lang]
    lk = LK[lang]
    sfx = "" if lang == "pt-br" else "_" + lang
    secoes = []
    for it in PRODUCAO:
        if not secoes or secoes[-1][0] != it["secao_ordem"]:
            secoes.append((it["secao_ordem"], it[f"secao_{lk}"], []))
        secoes[-1][2].append(it)
    opc = t["producao_modal_opcoes"] + ["PDF", "ePUB", "MP3"]
    html_sec = ""
    for _, nome, itens in secoes:
        cards = ""
        for it in itens:
            img = it.get("imagem" + sfx) or it["imagem"]
            titulo, alt = it[f"titulo_{lk}"], it[f"alt_{lk}"]
            pdf = it.get("pdf" + sfx) or ""
            mp3 = it.get("mp3" + sfx) or ""
            epub = it.get("epub" + sfx) or ""
            direto = it.get("link_direto" + sfx) or it["link_direto"]
            inner = f"""                        <div class="card text-center cardHome bord-card rounded-4 h-100">
                            <div class="card-body">
                                <img class="card-img-top" src="{E(img)}" alt="{E(alt)}"{{attrs}}>
                                <strong class="font-example">{E(titulo)}</strong>
                            </div>
                        </div>"""
            if pdf or mp3 or epub:
                attrs = (f' data-bs-toggle="modal" data-bs-target="#mdlProducao" data-epub="{E(epub)}"'
                         f' data-pdf="{E(pdf)}" data-mp3="{E(mp3)}" style="cursor:pointer"')
                cards += f'\n                <div class="col">\n{inner.replace("{attrs}", attrs)}\n                </div>'
            else:
                cards += (f"\n                <div class=\"col\">\n                    <a href='{E(direto)}' target='_blank' class='contaDownload'>"
                          f"\n{inner.replace('{attrs}', '')}\n                    </a>\n                </div>")
        html_sec += f"""
        <div class="text-center" style="width:100%;">
            <h3>{E(nome)}</h3>
        </div>
        <div class="centro row row-cols-xxl-6 row-cols-xl-5 row-cols-lg-4 row-cols-md-3 row-cols-sm-2 row-cols-1 g-4">{cards}
        </div>
        <br>
        <hr class="hrCustom">"""
    P = PAG[lang]["producao"]
    body = f"""    <div class="modal fade" id="mdlProducao" tabindex="-1" aria-labelledby="mdlProducaoLabel" aria-hidden="true">
    <div class="modal-dialog modal-sm">
        <div class="modal-content">
            <div class="modal-header">
                <h5 class="modal-title" id="txtTitulo">{E(t['producao_modal_titulo'])}</h5>
                <button type="button" class="btn-close" data-bs-dismiss="modal" aria-label="Close"></button>
            </div>
            <div class="modal-body">
                <div class="container text-center">
                    <div class="row">
                        <div class="col-4">
                            <span class="mySpan img-inativo" id="spPdf">
                                <a id="aPdf" class="myHref" href='' target='_blank' aria-disabled="true"><img src='../admin/img/pdf.png' width='auto' height='50px'></a>
                                <br><strong>{E(opc[0])}</strong>
                            </span>
                        </div>
                        <div class="col-4">
                            <span class="mySpan img-inativo" id="spEpub">
                                <a id="aEpub" class="myHref" href='' target='_blank' aria-disabled="true"><img src='../admin/img/epub.png' width='auto' height='50px'></a>
                                <br><strong>{E(opc[1])}</strong>
                            </span>
                        </div>
                        <div class="col-4">
                            <span class="mySpan img-inativo" id="spMp3">
                                <a id="aMp3" class="myHref" href='' target='_blank' aria-disabled="true"><img src='../admin/img/audio.png' width='auto' height='50px'></a>
                                <br><strong>{E(opc[2])}</strong>
                            </span>
                        </div>
                    </div>
                </div>
            </div>
        </div>
    </div>
</div>
<div class="container">
    <br>{html_sec}
    <br>
    <div class=" centro">
        <a href="{E(link(P['botao_congresso_href'], lang))}">
            <button type="button" class="btn btn-azul">{E(P['botao_congresso'])}</button>
        </a>
    </div>
    <br>
</div>
<br>
"""
    page(lang, "producao", "producao/", body)


# ------------------------------------------------------------------ repositório
def letras(pagina, lang):
    t = I18N[lang]
    ls = " ".join(f"<a href='{link(pagina, lang)}?l={c}'>{c}</a>" for c in LETRAS)
    return f"""    <div class="row justify-content-md-center">
        <div class="col-md-auto">{E(t['repo_buscar_por'])} {ls}
        </div>
    </div>
    <br>
"""


def busca(action, lang):
    t = I18N[lang]
    act = f' action="{link(action, lang)}"' if action else ""
    return f"""        <form{act} class="form-busca">
            <div class="input-group mb-3">
                <input type="text" name="b" class="form-control bordLaranja" placeholder="{E(t['repo_pesquisar_placeholder'])}" aria-label="{E(t['repo_pesquisar_placeholder'])}" aria-describedby="btnBusca">
                <button class="btn btnLaranja" type="submit" id="btnBusca"><img src="img/lupa.png" id="btnLupa"></button>
            </div>
        </form>
"""


def voltar(lang):
    return f"""    <br>
    <div style="text-align: center;">
        <input type="button" id='btnVoltar' class="btn btnLaranja btn-lg" value="{E(I18N[lang]['botao_voltar_rodape'])}" onClick="history.go(-1)">
    </div>
"""


def repo_page(lang, key, rel_php, inner, extra_js=("offline/repositorio.js",)):
    body = f"""    <div class="container">
    <div class="col-xl-8 col-lg-10 col-md-11 col-sm-12 divCentro">
{inner}
    </div>
    </div>
    <br>
"""
    page(lang, key, rel_php, body, logo_href=link("index.php", lang), menu="repositorio", extra_js=extra_js)


def work_form(w, lang, espaco="espTop4"):
    a_ids = " ".join(str(x["id"]) for x in w["autores_lista"] if x["id"])
    c_ids = " ".join(map(str, w["palavras_chave_ids"]))
    return (f"            <form action='{link('trabalho.php', lang)}' method=get class='item-trabalho' "
            f"data-a='{a_ids}' data-c='{c_ids}' data-t='{w['tipo_id'] or ''}'>\n"
            f"                <input type='hidden' name='ct' value='{w['id']}'>\n"
            f"                <input type='submit' class='btn btnAzul btn-md divMax bordAzul {espaco}' value='{E(w['titulo'])}'>\n"
            f"            </form>\n")


def build_repositorio(lang):
    t = I18N[lang]
    cards = t["repo_cards"]
    order = [("palavra-chave", "palavra-chave.php"), ("titulo", "titulo.php"),
             ("autor", "autor.php"), ("tipos-de-trabalhos", "tipos-de-trabalhos.php")]
    cs = "".join(f"""
        <div class="col-md-3 col-6 top20">
            <a href="{link(href, lang)}" class="cardColor">
                <div class="card text-center bordAzul" style="height: 8rem;">
                    <div class="card-body flex-box">{E(cards[k])}</div>
                </div>
            </a>
        </div>""" for k, href in order)
    inner = f"""        <div class="row">
            <div class="col-md-12">
                <a class="btn btnVerde btnMaterial bordVerde" href="{link('material.php', lang)}" role="button">{E(t['repo_btn_material'])}</a>
            </div>
        </div>
        <div class="row">{cs}
        </div>"""
    repo_page(lang, "repositorio", "repositorio/", inner, extra_js=())

    trabs = sorted(TRAB, key=lambda w: (w["ordem_titulo"] is None, w["ordem_titulo"] or 0))
    # Título da obra (lista completa, filtrável por ?l ?b ?a ?c)
    lista = "".join(work_form(w, lang) for w in trabs)
    inner = busca("titulo.php", lang) + letras("titulo.php", lang) + \
        f'    <div id="listaTrabalhos" data-filtro="titulo">\n{lista}    </div>\n' + \
        '    <p id="semResultados" class="text-center" style="display:none">—</p>\n' + voltar(lang)
    repo_page(lang, "repo-titulo", "repositorio/titulo.php", inner)

    # Galeria de autores
    autores = " ".join(f"<a class='btn btnAzul bordAzul espTop4 item-autor' href='{link('titulo.php', lang)}?a={a['id']}'>{E(a['nome'])}</a>"
                       for a in AUTORES)
    inner = busca("", lang) + letras("autor.php", lang) + \
        f'    <div id="listaAutores" data-filtro="nome">\n    {autores}\n    </div>\n' + voltar(lang)
    repo_page(lang, "repo-autor", "repositorio/autor.php", inner)

    # Palavras-chave (ordem alfabética no idioma)
    lk = LK[lang]
    kws = sorted(PALAVRAS, key=lambda k: k[lk])
    pk = " ".join(f"<a class='btn btnAzul bordAzul espTop4 contaChave item-chave' href='{link('titulo.php', lang)}?c={k['id']}'>{E(k[lk])}</a>"
                  for k in kws)
    inner = busca("", lang) + letras("palavra-chave.php", lang) + \
        f'    <div id="listaChaves" data-filtro="nome">\n    {pk}\n    </div>\n' + voltar(lang)
    repo_page(lang, "repo-palavra-chave", "repositorio/palavra-chave.php", inner)

    # Tipos de trabalho (accordion)
    itens = ""
    for tp in sorted(TIPOS, key=lambda x: int(x["id"])):
        tid = tp["id"]
        ws = "".join(work_form(w, lang, "espTop") for w in trabs if str(w["tipo_id"]) == tid)
        itens += f"""
                <div class="accordion-item item-tipo" data-nome="{E(tp[lk])}">
                    <h2 class="accordion-header" id="pnlTipo{tid}">
                        <button class="accordion-button collapsed" type="button" data-bs-toggle="collapse" data-bs-target="#pnlAbertoTipo{tid}" aria-expanded="false" aria-controls="pnlAbertoTipo{tid}">
                            {E(tp[lk])}
                        </button>
                    </h2>
                    <div id="pnlAbertoTipo{tid}" class="accordion-collapse collapse" aria-labelledby="pnlTipo{tid}" data-bs-parent="#acdTipoTrabalho">
                        <div class="accordion-body">
{ws}                        </div>
                    </div>
                </div>"""
    inner = busca("", lang) + f'        <div class="accordion accordion-flush" id="acdTipoTrabalho">\n' + \
        letras("tipos-de-trabalhos.php", lang) + itens + "\n        </div>\n" + voltar(lang)
    repo_page(lang, "repo-tipos", "repositorio/tipos-de-trabalhos.php", inner)

    # Envio de material (formulário do original, sem envio ao servidor)
    inner = offline_form(PAG[lang]["material"]["conteudo_html"], lang)
    page(lang, "repo-material", "repositorio/material.php", inner, logo_href=link("index.php", lang),
         menu="repositorio", extra_js=("offline/form.js",))

    # Detalhe do trabalho (renderizado por JS a partir de data/trabalhos.js)
    rot = dict(t["trabalho_rotulos"])
    inner = f"""        <div id="detalheTrabalho" data-rotulos='{E(json.dumps(rot, ensure_ascii=False))}' data-info-publicado="{E(t['trabalho_info_publicado'])}"></div>
        <div style="text-align: center;">
            <input type="button" id='btnVoltar' class="btn btnLaranja btn-lg" value="{E(t['botao_voltar_rodape'])}" onClick="history.go(-1)">
        </div>
        <noscript><p class="text-center">JavaScript é necessário para exibir o detalhe do trabalho.</p></noscript>"""
    repo_page(lang, "repo-trabalho", "repositorio/trabalho.php", inner,
              extra_js=("data/trabalhos.js", "offline/repositorio.js"))


# ------------------------------------------------------------------ bundle de dados p/ o navegador
def build_data_js():
    """data/*.json -> site/data/*.js (window.DB...) para funcionar via file:// sem servidor."""
    (SITE / "data").mkdir(parents=True, exist_ok=True)
    local = set()
    for w in TRAB:
        if w["arquivo"] and (SITE / "repositorio" / w["arquivo"]).exists():
            local.add(w["id"])
    tipos = {t["id"]: {"pt-br": t["pt"], "en": t["en"], "es": t["es"]} for t in TIPOS}
    slim = {}
    for w in TRAB:
        d = {k: w[k] for k in ("titulo", "autores", "publicado_por", "isbn", "ano", "volume",
                               "paginas", "cidade_pais", "url", "arquivo") if w.get(k)}
        if w["id"] in local:
            d["arquivo_local"] = 1
        if w["tipo_id"]:
            d["tipo"] = w["tipo_id"]
        slim[w["id"]] = d
    js = ("/* gerado por backend/gerador/build.py a partir de data/trabalhos.json - não editar */\n"
          "window.DB_TRABALHOS=" + json.dumps(slim, ensure_ascii=False, separators=(",", ":")) + ";\n"
          "window.DB_TIPOS=" + json.dumps(tipos, ensure_ascii=False) + ";\n"
          "window.DB_ORIGEM='https://paradesporto.unifesp.br/repositorio/';\n")
    (SITE / "data" / "trabalhos.js").write_text(js, encoding="utf-8")
    return len(local)


def copy_offline_js():
    """backend/gerador/offline/*.js (código do gêmeo) -> site/offline/"""
    import shutil
    dst = SITE / "offline"
    dst.mkdir(parents=True, exist_ok=True)
    for f in (Path(__file__).parent / "offline").glob("*.js"):
        shutil.copy2(f, dst / f.name)


def main():
    copy_offline_js()
    n_local = build_data_js()
    for lang in LANGS:
        build_home(lang)
        build_projeto(lang)
        build_accessercise(lang)
        build_contato(lang)
        build_congresso(lang)
        build_producao(lang)
        build_repositorio(lang)
    n = len(list(SITE.rglob("*.html")))
    print(f"Gêmeo gerado em {SITE}  ({n} páginas HTML; {n_local} PDFs de trabalhos disponíveis localmente)")


if __name__ == "__main__":
    main()
