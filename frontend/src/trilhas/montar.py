"""Monta as páginas da área de Trilhas (piloto).

Fonte:  frontend/src/trilhas/  (paginas/*.html, trilhas.css, trilhas.js)
Saída:  frontend/site/trilhas/

Uso (na raiz do projeto):  python -P frontend/src/trilhas/montar.py
O cabeçalho é próprio da área de Trilhas: menu das trilhas e botão laranja "Site",
que volta ao portal. O rodapé é copiado de frontend/site/trilhas.html.
"""
from pathlib import Path
import re
import shutil

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[2]
SAIDA = RAIZ / "frontend" / "site" / "trilhas"

# (arquivo, rótulo do menu, título da aba)
PAGINAS = [
    ("index.html", "Início", "Trilhas de aprendizagem"),
    ("conhecendo-o-paradesporto.html", "Trilha piloto", "Conhecendo o Paradesporto — Trilhas"),
    ("progresso.html", "Meu progresso", "Meu progresso — Trilhas"),
    ("metodologia.html", "Como construímos", "Como construímos — Trilhas"),
    ("validacao.html", "Avalie a proposta", "Avalie a proposta — Trilhas"),
]

ICONE_SITE = ('<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false">'
              '<path d="M3 11.5 12 4l9 7.5" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/>'
              '<path d="M5.5 10v9.5h13V10" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linejoin="round"/>'
              '<path d="M10 19.5v-5h4v5" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linejoin="round"/></svg>')
ICONE_LOGIN = ('<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false"><circle cx="12" cy="8" r="4" fill="none" stroke="currentColor" stroke-width="2.6"/>'
               '<path d="M4 21a8 8 0 0 1 16 0" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round"/></svg>')


def rodape():
    html = (RAIZ / "frontend" / "site" / "trilhas.html").read_text(encoding="utf-8")
    m = re.search(r'<footer class="rodape">.*?</footer>', html, re.S)
    assert m, "rodapé não encontrado em frontend/site/trilhas.html"
    # caminhos relativos passam a subir um nível (../)
    return re.sub(r'(src|href)="(?!https?:|mailto:|#|\.\./)([^"]+)"', r'\1="../\2"', m.group(0))


def versao(caminho):
    m = re.search(r'css/pd\.css\?v=([0-9a-f]+)', (RAIZ / "frontend" / "site" / "trilhas.html").read_text(encoding="utf-8"))
    return m.group(1) if m else "1"


def cabecalho(atual):
    itens = []
    for arq, rot, _ in PAGINAS:
        cur = ' aria-current="page"' if arq == atual else ""
        itens.append(f'<li><a href="{arq}"{cur}>{rot}</a></li>')
    return f'''<header class="topo">
  <div class="wrap">
    <div class="topo__linha">
      <a class="topo__logo" href="index.html"><img src="../img/marca/AF_PARADESPORTO_Logo_Opcionalal_Colorida_Branco.png" alt="Paradesporto Brasil + Acessível — início das Trilhas" width="1096" height="175"></a>
      <div class="topo__dir">
        <nav class="topo__acoes" aria-label="Acesso"><ul>
          <li><a class="botao botao--claro botao--mini" href="../login.html">{ICONE_LOGIN}Login</a></li>
          <li><a class="botao botao--mini botao--trilhas" href="../index.html">{ICONE_SITE}Site<span class="sr-only"> — voltar ao portal Paradesporto</span></a></li>
        </ul></nav>
      </div>
    </div>
    <nav class="menu" id="menu" aria-label="Menu das Trilhas"><button type="button" class="menu__botao" aria-expanded="true" aria-controls="menuLista" hidden><svg viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path d="M4 7h16M4 12h16M4 17h16" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"/></svg>Menu</button><ul id="menuLista">{"".join(itens)}</ul></nav>
  </div>
</header>'''


def main():
    SAIDA.mkdir(parents=True, exist_ok=True)
    v = versao(None)
    pe = rodape()
    for arq in ("trilhas.css", "trilhas.js"):
        shutil.copy2(AQUI / arq, SAIDA / arq)
    for arq, _, titulo in PAGINAS:
        corpo = (AQUI / "paginas" / arq).read_text(encoding="utf-8")
        html = f'''<!DOCTYPE html>
<html lang="pt-BR" data-lang="pt-br">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="generator" content="frontend/src/trilhas/montar.py">
<title>{titulo} — Paradesporto Brasil + Acessível</title>
<link rel="icon" href="../img/head/paradesporto-icon.png" type="image/png">
<link rel="stylesheet" href="../vendor/fonts/anton.css">
<link rel="stylesheet" href="../vendor/fonts/arimo.css">
<link rel="stylesheet" href="../css/pd.css?v={v}">
<link rel="stylesheet" href="trilhas.css">
<script src="../offline/pd.js" defer></script>
<script src="trilhas.js" defer></script>
</head>
<body data-suf="" data-root="../" data-arquivo="trilhas/{arq}">
<a class="pular" href="#conteudo">Pular para o conteúdo</a>
{cabecalho(arq)}
<main id="conteudo" tabindex="-1">
{corpo}
</main>
{pe}
</body>
</html>
'''
        tmp = SAIDA / (arq + ".novo")
        tmp.write_text(html, encoding="utf-8")
        tmp.replace(SAIDA / arq)
        print("ok", arq)


if __name__ == "__main__":
    main()
