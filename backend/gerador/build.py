"""
Etapa 4 - Gera o site redesenhado em ../site a partir da base de dados ../data

    python -P backend/gerador/build.py

- Visual do Guia de Design Paradesporto (cores, Anton/Arimo, logos) com a organização do paralympic.org:
  cabeçalho escuro, faixas de seção com fundo claro na cor do tema, cartões limpos.
- Modelo de Desenvolvimento Paradesportivo em destaque na home e como 1ª seção da produção (data/modelo.json);
  página interativa MDP (data/mdp.json); repositório com busca no estilo PubMed / Scopus (offline/pd-repositorio.js).
- Acessibilidade WCAG 2.2 nível AA: link "pular para o conteúdo", landmarks, um <h1> por página,
  contraste conferido, foco visível, alvos >= 24px, formulários com rótulos/legendas,
  status de resultados em região "live", nada depende só de cor, respeita "reduzir movimento".
- Mesmas URLs do gêmeo (index.html, index.en.html, repositorio/titulo.html?l=A ...).
- Listas e detalhe do repositório rodam em JavaScript sobre os dados de GET /api/repositorio (backend/app),
  por isso o repositório precisa do backend rodando (as outras páginas ainda abrem direto do disco).
- PDFs dos trabalhos do repositório NÃO são baixados: o botão aponta para o site original
  (se um PDF existir localmente em site/repositorio/, o link local é usado).

O gerador que reproduz o visual ORIGINAL do site continua em backend/gerador/build_fiel.py.
"""
import csv
import datetime
import hashlib
import html
import json
import re
import unicodedata
import shutil
from collections import Counter
from pathlib import Path

from bs4 import BeautifulSoup

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))  # python -P não inclui a pasta do script
import modelo_svg  # noqa: E402  Modelo de Desenvolvimento Paradesportivo em HTML/SVG
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
SITE = ROOT.parent / "frontend" / "site"
FRONT_SRC = ROOT.parent / "frontend" / "src"  # fontes do frontend: tema (CSS, ilustrações, marca) e scripts
TEMA = FRONT_SRC / "tema"
OFFLINE = FRONT_SRC / "js"
LANGS = ["pt-br", "en", "es"]
SUFFIX = {"pt-br": "", "en": ".en", "es": ".es"}
HTML_LANG = {"pt-br": "pt-BR", "en": "en", "es": "es"}
LK = {"pt-br": "pt", "en": "en", "es": "es"}
LETRAS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
ORIGEM = "https://paradesporto.unifesp.br/"

E = lambda s: html.escape(str(s if s is not None else ""), quote=True)  # noqa: E731


def load_json(n):
    return json.loads((DATA / n).read_text(encoding="utf-8"))


def load_csv(n):
    with open(DATA / n, encoding="utf-8-sig") as fh:
        return list(csv.DictReader(fh))


I18N = load_json("i18n.json")
PAG = load_json("paginas.json")
PRODUCAO = load_json("producao.json")
TRAB = load_json("trabalhos.json")
AUTORES = load_csv("autores.csv")
PALAVRAS = load_csv("palavras_chave.csv")
MODALIDADES = load_json("modalidades.json")["modalidades"]
DEFICIENCIAS = load_json("deficiencias.json")["deficiencias"]
HISTORIA = load_json("historia.json")
TIPOS = load_csv("tipos_trabalho.csv")
MODELO = load_json("modelo.json")
MDP = load_json("mdp.json")  # conteúdo da página MDP (cap. 1 do livro Paradesporto: Caminhos e Possibilidades)
# versão dos arquivos do tema (evita que o navegador use CSS/JS antigos guardados em cache)
_TEMA_ARQS = [*TEMA.glob("*.css"), *OFFLINE.glob("*.js")]
VERSAO = "?v=" + format(int(max(f.stat().st_mtime for f in _TEMA_ARQS)), "x")  # transcrição dos banners do Modelo de Desenvolvimento Paradesportivo
SNAPSHOT = datetime.date.fromtimestamp((DATA / "trabalhos.json").stat().st_mtime).strftime("%d/%m/%Y")
EMAIL = (re.search(r"mailto:([^\"']+)", PAG["pt-br"]["contato"]["conteudo_html"]) or [None, ""])[1]

# ------------------------------------------------------------------ textos de interface (novos)
UI = {
    "pt-br": {
        "pular": "Pular para o conteúdo", "idioma": "Idioma", "menu": "Menu principal", "trilha": "Você está em",
        "nav": {"inicio": "Início", "projeto": "Sobre", "repositorio": "Repositório", "producao": "Produção",
                "projetos": "Projetos", "accessercise": "Accessercise", "contato": "Contato", "jogos": "Gamificação",
                "ppc": "Análise dos PPC"},
        "nova_aba": "(abre em nova aba)", "site": "Paradesporto Brasil + Acessível",
        "logo_alt": "Paradesporto Brasil + Acessível — página inicial",
        "unifesp_alt": "UNIFESP — Universidade Federal de São Paulo", "login": "Login", "trilhas": "Trilhas", "acesso": "Acesso",
        "educa_alt": "Educação Física UNIFESP", "ministerio_alt": "Ministério do Esporte — Governo do Brasil, do lado do povo brasileiro", "apoio_t": "Apoio", "apoio_lead": "Instituições que apoiam o projeto.", "fapesp_alt": "FAPESP — Fundação de Amparo à Pesquisa do Estado de São Paulo", "capes_alt": "CAPES — Coordenação de Aperfeiçoamento de Pessoal de Nível Superior",
        "redes": "Redes e contato", "offline": "Versão offline gerada em {d} a partir de",
        "h1a": "Paradesporto Brasil", "h1b": "+ Acessível", "etiqueta_home": "Projeto UNIFESP",
        "btn_repo": "Explorar o repositório", "btn_projeto": "Conheça o projeto",
        "numeros": "O projeto em números",
        "k_trab": "Trabalhos", "k_trab_s": "no repositório temático", "k_aut": "Autores", "k_aut_s": "na galeria",
        "k_ch": "Palavras-chave", "k_ch_s": "para navegar por tema", "k_pub": "Publicações", "k_pub_s": "manuais, livros e anais",
        "k_tipos": "Tipos de trabalho", "k_tipos_s": "artigos, teses, livros…", "k_pdf": "Com PDF", "k_pdf_s": "arquivo para leitura",
        "explore": "Explore", "explore_sub": "Conteúdo científico, publicações e os canais digitais do projeto.",
        "cat_conteudo": "Conteúdo", "cat_digital": "Digital", "acessar": "Acessar",
        "d_repositorio": "{n} trabalhos científicos sobre paradesporto.",
        "d_producao": "Manuais, livros, relatórios e anais em PDF, ePUB e áudio.",
        "d_projeto": "Objetivo, coordenação e equipe do projeto.",
        "d_podcast": "Episódios do podcast do projeto.", "d_youtube": "Vídeos do canal do projeto.",
        "d_instagram": "Novidades do projeto no Instagram.",
        "d_accessercise": "App de condicionamento físico para pessoas com deficiência.",
        "chamada": "Participe do projeto! Envie o seu trabalho.", "chamada_btn": "Enviar trabalho",
        "repo_h1": "Repositório temático",
        "repo_lead": "Trabalhos científicos sobre paradesporto reunidos pelo projeto. Busque por título, autor, palavra-chave ou tipo de trabalho.",
        "buscar_rot": "Buscar no título", "buscar": "Buscar", "buscar_ph": "Ex.: goalball",
        "r_titulo": "Título da obra", "r_autor": "Galeria de autores", "r_chave": "Palavras-chave", "r_tipo": "Tipos de trabalho",
        "rd_titulo": "Lista completa, com filtros por letra, tipo e ano.", "rd_autor": "Encontre os trabalhos de cada autor.",
        "rd_chave": "Navegue pelos temas do repositório.", "rd_tipo": "Artigos, resumos, livros, teses e mais.",
        "dica": "Como usar o repositório",
        "dica_itens": ["Digite uma palavra do título no campo de busca, ou escolha uma letra inicial.",
                       "Na Galeria de autores e em Palavras-chave, clique num nome para ver os trabalhos ligados a ele.",
                       "Na lista de títulos, combine filtros (tipo, ano, autor, palavra-chave). Cada filtro ativo aparece como uma etiqueta que pode ser removida.",
                       "Clique no título de um trabalho para ver a ficha completa e o link do PDF."],
        "g_tipo": "Trabalhos por tipo", "g_tipo_s": "Os 10 tipos com mais trabalhos. Clique num tipo para ver a lista.", "g_mais": "Para ver todos os anos, tipos e modalidades e cruzar os dados, abra o painel interativo.", "g_mod": "Trabalhos por modalidade esportiva", "g_mod_s": "As 20 modalidades com mais publicações no repositório. Clique numa coluna para ver os trabalhos.",
        "g_ano": "Trabalhos por ano de publicação", "g_ano_s": "Os 20 anos mais recentes. Clique numa coluna para ver os trabalhos daquele ano.",
        "g_max": "Ano com mais trabalhos", "g_outros": "Demais anos", "ate1999": "Até 1999", "sem_data": "Sem data",
        "g_nota": "Fonte: cópia de paradesporto.unifesp.br em {d}. Não aparecem no gráfico: {sd} trabalhos sem data e {fut} com ano posterior a {ano} (provável erro de cadastro).",
        "trab_n": "trabalhos", "trab_1": "trabalho",
        "titulo_lead": "Todos os trabalhos do repositório. Combine os filtros para encontrar o que procura.",
        "filtros": "Filtros", "f_tipo": "Tipo de trabalho", "f_ano": "Ano", "f_ordem": "Ordenar por", "todos": "Todos",
        "o_titulo": "Título (A–Z)", "o_recente": "Mais recentes", "o_antigo": "Mais antigos",
        "letra": "Letra inicial", "todas": "Todas", "resultados": "Resultados",
        "autor_lead": "{n} autores. Clique num nome para ver os trabalhos.", "filtrar_nomes": "Filtrar nomes",
        "chave_lead": "{n} palavras-chave. Clique numa palavra para ver os trabalhos.", "filtrar_chaves": "Filtrar palavras-chave",
        "tipo_lead": "Os trabalhos do repositório organizados por tipo.",
        "trab_h1": "Trabalho", "material_h1": "Envie seu trabalho",
        "material_lead": "Envie sua produção sobre paradesporto para fazer parte do repositório temático.",
        "contato_lead": "Fale com a equipe do projeto pelo formulário ou pelo e-mail",
        "obrig": "Campos marcados com * são obrigatórios.",
        "aviso_offline": "Versão offline: nada é enviado pela internet. O envio fica salvo neste navegador e pode ser baixado como arquivo JSON.",
        "remover_arq": "Remover arquivo", "chaves_escolhidas": "Palavras-chave escolhidas", "ex": "Ex.:",
        "dlg_t": "Envio registrado", "dlg_m": "Nada foi enviado ao servidor. Os dados ficaram guardados neste navegador.",
        "dlg_b": "Baixar JSON do envio", "dlg_f": "Fechar",
        "producao_lead": "Publicações do projeto para ler, baixar ou ouvir: PDF, ePUB e audiolivro (MP3).",
        "itens": "itens", "f_pdf": "PDF", "f_epub": "ePUB", "f_mp3": "Áudio (MP3)", "f_link": "Abrir PDF",
        "indisp": "Arquivo indisponível (também ausente no site original).",
        "congresso_lead": "Banners do modelo em vários idiomas, com versões em áudio e em Libras.",
        "congresso_et": "Congresso", "ir_para": "Ir para", "portugues": "Português",
        "banner_alt": "Banner do Modelo de Desenvolvimento Paradesportivo, versão {idioma}, parte {n}",
        "audio": "Áudio do banner {n}", "video": "Vídeo em Libras {n}",
        "parceiros": "Parceiros", "projeto_lead": "",
        "qr_alt": "QR Code que leva ao site accessercise.com", "loja_g": "Disponível no Google Play",
        "loja_a": "Disponível na App Store", "visitar": "Visitar o site",
        "app_alt": "Mão segurando um celular com o aplicativo Accessercise aberto",
        "js": "É preciso ativar o JavaScript para ver esta lista.",
    },
    "en": {
        "pular": "Skip to content", "idioma": "Language", "menu": "Main menu", "trilha": "You are here",
        "nav": {"inicio": "Home", "projeto": "About", "repositorio": "Repository", "producao": "Production",
                "projetos": "Projects", "accessercise": "Accessercise", "contato": "Contact", "jogos": "Gamification",
                "ppc": "Curriculum analysis"},
        "nova_aba": "(opens in a new tab)", "site": "Brazil Parasport + Accessible",
        "logo_alt": "Paradesporto Brasil + Acessível — home page",
        "unifesp_alt": "UNIFESP — Federal University of São Paulo", "login": "Login", "trilhas": "Trilhas", "acesso": "Access",
        "educa_alt": "Physical Education UNIFESP", "ministerio_alt": "Ministry of Sports — Government of Brazil", "apoio_t": "Support", "apoio_lead": "Institutions that support the project.", "fapesp_alt": "FAPESP — São Paulo Research Foundation", "capes_alt": "CAPES — Coordination for the Improvement of Higher Education Personnel",
        "redes": "Social media and contact", "offline": "Offline version generated on {d} from",
        "h1a": "Brazil Parasport", "h1b": "+ Accessible", "etiqueta_home": "UNIFESP project",
        "btn_repo": "Explore the repository", "btn_projeto": "About the project",
        "numeros": "The project in numbers",
        "k_trab": "Works", "k_trab_s": "in the thematic repository", "k_aut": "Authors", "k_aut_s": "in the gallery",
        "k_ch": "Keywords", "k_ch_s": "to browse by topic", "k_pub": "Publications", "k_pub_s": "manuals, books and proceedings",
        "k_tipos": "Types of work", "k_tipos_s": "articles, theses, books…", "k_pdf": "With PDF", "k_pdf_s": "file to read",
        "explore": "Explore", "explore_sub": "Scientific content, publications and the project's digital channels.",
        "cat_conteudo": "Content", "cat_digital": "Digital", "acessar": "Open",
        "d_repositorio": "{n} scientific works on parasport.",
        "d_producao": "Manuals, books, reports and proceedings in PDF, ePUB and audio.",
        "d_projeto": "Aim, coordination and team of the project.",
        "d_podcast": "Episodes of the project's podcast.", "d_youtube": "Videos from the project's channel.",
        "d_instagram": "Project news on Instagram.",
        "d_accessercise": "Fitness app for people with disabilities.",
        "chamada": "Join the project! Send us your work.", "chamada_btn": "Send your work",
        "repo_h1": "Thematic repository",
        "repo_lead": "Scientific works on parasport gathered by the project. Search by title, author, keyword or type of work.",
        "buscar_rot": "Search titles", "buscar": "Search", "buscar_ph": "e.g. goalball",
        "r_titulo": "Title of work", "r_autor": "Authors gallery", "r_chave": "Keywords", "r_tipo": "Types of work",
        "rd_titulo": "Full list, with filters by letter, type and year.", "rd_autor": "Find the works of each author.",
        "rd_chave": "Browse the repository by topic.", "rd_tipo": "Articles, abstracts, books, theses and more.",
        "dica": "How to use the repository",
        "dica_itens": ["Type a word from the title in the search field, or choose a first letter.",
                       "In the Authors gallery and Keywords, click a name to see the related works.",
                       "In the title list, combine filters (type, year, author, keyword). Each active filter shows as a tag you can remove.",
                       "Click a work title to see its full record and the PDF link."],
        "g_tipo": "Works by type", "g_tipo_s": "The 10 types with the most works. Click a type to see the list.", "g_mais": "To see every year, type and sport and cross-filter the data, open the interactive dashboard.", "g_mod": "Works by sport", "g_mod_s": "The 20 sports with the most publications in the repository. Click a column to see the works.",
        "g_ano": "Works by publication year", "g_ano_s": "The 20 most recent years. Click a column to see the works from that year.",
        "g_max": "Year with most works", "g_outros": "Other years", "ate1999": "Up to 1999", "sem_data": "Undated",
        "g_nota": "Source: copy of paradesporto.unifesp.br on {d}. Not shown in the chart: {sd} undated works and {fut} dated after {ano} (probably a data entry error).",
        "trab_n": "works", "trab_1": "work",
        "titulo_lead": "All works in the repository. Combine filters to find what you need.",
        "filtros": "Filters", "f_tipo": "Type of work", "f_ano": "Year", "f_ordem": "Sort by", "todos": "All",
        "o_titulo": "Title (A–Z)", "o_recente": "Newest first", "o_antigo": "Oldest first",
        "letra": "First letter", "todas": "All", "resultados": "Results",
        "autor_lead": "{n} authors. Click a name to see their works.", "filtrar_nomes": "Filter names",
        "chave_lead": "{n} keywords. Click a keyword to see the works.", "filtrar_chaves": "Filter keywords",
        "tipo_lead": "Repository works organised by type.",
        "trab_h1": "Work", "material_h1": "Send your work",
        "material_lead": "Send your work on parasport to become part of the thematic repository.",
        "contato_lead": "Contact the project team using the form or by e-mail at",
        "obrig": "Fields marked with * are required.",
        "aviso_offline": "Offline version: nothing is sent over the internet. Your submission is saved in this browser and can be downloaded as a JSON file.",
        "remover_arq": "Remove file", "chaves_escolhidas": "Selected keywords", "ex": "e.g.",
        "dlg_t": "Submission saved", "dlg_m": "Nothing was sent to the server. The data was saved in this browser.",
        "dlg_b": "Download submission JSON", "dlg_f": "Close",
        "producao_lead": "Project publications to read, download or listen to: PDF, ePUB and audiobook (MP3).",
        "itens": "items", "f_pdf": "PDF", "f_epub": "ePUB", "f_mp3": "Audio (MP3)", "f_link": "Open PDF",
        "indisp": "File unavailable (also missing on the original site).",
        "congresso_lead": "Banners of the model in several languages, with audio and Libras (Brazilian Sign Language) versions.",
        "congresso_et": "Congress", "ir_para": "Go to", "portugues": "Português",
        "banner_alt": "Banner of the Para Sports Development Model, {idioma} version, part {n}",
        "audio": "Banner audio {n}", "video": "Libras video {n}",
        "parceiros": "Partners", "projeto_lead": "",
        "qr_alt": "QR Code linking to accessercise.com", "loja_g": "Get it on Google Play",
        "loja_a": "Download on the App Store", "visitar": "Visit the website",
        "app_alt": "Hand holding a phone with the Accessercise app open",
        "js": "JavaScript is required to show this list.",
    },
    "es": {
        "pular": "Saltar al contenido", "idioma": "Idioma", "menu": "Menú principal", "trilha": "Usted está en",
        "nav": {"inicio": "Inicio", "projeto": "Sobre", "repositorio": "Repositorio", "producao": "Producción",
                "projetos": "Proyectos", "accessercise": "Accessercise", "contato": "Contacto", "jogos": "Gamificación",
                "ppc": "Análisis de los PPC"},
        "nova_aba": "(se abre en una pestaña nueva)", "site": "Paradeporte Brasil + Accesible",
        "logo_alt": "Paradesporto Brasil + Acessível — página de inicio",
        "unifesp_alt": "UNIFESP — Universidad Federal de São Paulo", "login": "Iniciar sesión", "trilhas": "Trilhas", "acesso": "Acceso",
        "educa_alt": "Educación Física UNIFESP", "ministerio_alt": "Ministerio del Deporte — Gobierno de Brasil", "apoio_t": "Apoyo", "apoio_lead": "Instituciones que apoyan el proyecto.", "fapesp_alt": "FAPESP — Fundación de Apoyo a la Investigación del Estado de São Paulo", "capes_alt": "CAPES — Coordinación de Perfeccionamiento de Personal de Nivel Superior",
        "redes": "Redes y contacto", "offline": "Versión sin conexión generada el {d} a partir de",
        "h1a": "Paradeporte Brasil", "h1b": "+ Accesible", "etiqueta_home": "Proyecto UNIFESP",
        "btn_repo": "Explorar el repositorio", "btn_projeto": "Conozca el proyecto",
        "numeros": "El proyecto en números",
        "k_trab": "Trabajos", "k_trab_s": "en el repositorio temático", "k_aut": "Autores", "k_aut_s": "en la galería",
        "k_ch": "Palabras clave", "k_ch_s": "para navegar por tema", "k_pub": "Publicaciones", "k_pub_s": "manuales, libros y anales",
        "k_tipos": "Tipos de trabajo", "k_tipos_s": "artículos, tesis, libros…", "k_pdf": "Con PDF", "k_pdf_s": "archivo para leer",
        "explore": "Explore", "explore_sub": "Contenido científico, publicaciones y los canales digitales del proyecto.",
        "cat_conteudo": "Contenido", "cat_digital": "Digital", "acessar": "Acceder",
        "d_repositorio": "{n} trabajos científicos sobre paradeporte.",
        "d_producao": "Manuales, libros, informes y anales en PDF, ePUB y audio.",
        "d_projeto": "Meta, coordinación y equipo del proyecto.",
        "d_podcast": "Episodios del pódcast del proyecto.", "d_youtube": "Videos del canal del proyecto.",
        "d_instagram": "Novedades del proyecto en Instagram.",
        "d_accessercise": "App de acondicionamiento físico para personas con discapacidad.",
        "chamada": "¡Participe del proyecto! Envíe su trabajo.", "chamada_btn": "Enviar trabajo",
        "repo_h1": "Repositorio temático",
        "repo_lead": "Trabajos científicos sobre paradeporte reunidos por el proyecto. Busque por título, autor, palabra clave o tipo de trabajo.",
        "buscar_rot": "Buscar en el título", "buscar": "Buscar", "buscar_ph": "Ej.: goalball",
        "r_titulo": "Título de trabajo", "r_autor": "Galería de autores", "r_chave": "Palabras clave", "r_tipo": "Tipos de trabajo",
        "rd_titulo": "Lista completa, con filtros por letra, tipo y año.", "rd_autor": "Encuentre los trabajos de cada autor.",
        "rd_chave": "Navegue por los temas del repositorio.", "rd_tipo": "Artículos, resúmenes, libros, tesis y más.",
        "dica": "Cómo usar el repositorio",
        "dica_itens": ["Escriba una palabra del título en el campo de búsqueda, o elija una letra inicial.",
                       "En la Galería de autores y en Palabras clave, haga clic en un nombre para ver los trabajos relacionados.",
                       "En la lista de títulos, combine filtros (tipo, año, autor, palabra clave). Cada filtro activo aparece como una etiqueta que se puede quitar.",
                       "Haga clic en el título de un trabajo para ver la ficha completa y el enlace al PDF."],
        "g_tipo": "Trabajos por tipo", "g_tipo_s": "Los 10 tipos con más trabajos. Haga clic en un tipo para ver la lista.", "g_mais": "Para ver todos los años, tipos y modalidades y cruzar los datos, abra el panel interactivo.", "g_mod": "Trabajos por modalidad deportiva", "g_mod_s": "Las 20 modalidades con más publicaciones en el repositorio. Haga clic en una columna para ver los trabajos.",
        "g_ano": "Trabajos por año de publicación", "g_ano_s": "Los 20 años más recientes. Haga clic en una columna para ver los trabajos de ese año.",
        "g_max": "Año con más trabajos", "g_outros": "Demás años", "ate1999": "Hasta 1999", "sem_data": "Sin fecha",
        "g_nota": "Fuente: copia de paradesporto.unifesp.br del {d}. No aparecen en el gráfico: {sd} trabajos sin fecha y {fut} con año posterior a {ano} (probable error de registro).",
        "trab_n": "trabajos", "trab_1": "trabajo",
        "titulo_lead": "Todos los trabajos del repositorio. Combine los filtros para encontrar lo que busca.",
        "filtros": "Filtros", "f_tipo": "Tipo de trabajo", "f_ano": "Año", "f_ordem": "Ordenar por", "todos": "Todos",
        "o_titulo": "Título (A–Z)", "o_recente": "Más recientes", "o_antigo": "Más antiguos",
        "letra": "Letra inicial", "todas": "Todas", "resultados": "Resultados",
        "autor_lead": "{n} autores. Haga clic en un nombre para ver sus trabajos.", "filtrar_nomes": "Filtrar nombres",
        "chave_lead": "{n} palabras clave. Haga clic en una palabra para ver los trabajos.", "filtrar_chaves": "Filtrar palabras clave",
        "tipo_lead": "Los trabajos del repositorio organizados por tipo.",
        "trab_h1": "Trabajo", "material_h1": "Envíe su trabajo",
        "material_lead": "Envíe su producción sobre paradeporte para formar parte del repositorio temático.",
        "contato_lead": "Hable con el equipo del proyecto por el formulario o por el correo",
        "obrig": "Los campos marcados con * son obligatorios.",
        "aviso_offline": "Versión sin conexión: no se envía nada por internet. El envío se guarda en este navegador y se puede descargar como archivo JSON.",
        "remover_arq": "Quitar archivo", "chaves_escolhidas": "Palabras clave elegidas", "ex": "Ej.:",
        "dlg_t": "Envío registrado", "dlg_m": "No se envió nada al servidor. Los datos quedaron guardados en este navegador.",
        "dlg_b": "Descargar JSON del envío", "dlg_f": "Cerrar",
        "producao_lead": "Publicaciones del proyecto para leer, descargar o escuchar: PDF, ePUB y audiolibro (MP3).",
        "itens": "ítems", "f_pdf": "PDF", "f_epub": "ePUB", "f_mp3": "Audio (MP3)", "f_link": "Abrir PDF",
        "indisp": "Archivo no disponible (también ausente en el sitio original).",
        "congresso_lead": "Banners del modelo en varios idiomas, con versiones en audio y en Libras (lengua de señas brasileña).",
        "congresso_et": "Congreso", "ir_para": "Ir a", "portugues": "Português",
        "banner_alt": "Banner del Modelo de Desarrollo Paradeportivo, versión {idioma}, parte {n}",
        "audio": "Audio del banner {n}", "video": "Video en Libras {n}",
        "parceiros": "Socios", "projeto_lead": "",
        "qr_alt": "Código QR que lleva al sitio accessercise.com", "loja_g": "Disponible en Google Play",
        "loja_a": "Descargar en la App Store", "visitar": "Visitar el sitio",
        "app_alt": "Mano sosteniendo un celular con la aplicación Accessercise abierta",
        "js": "Es necesario activar JavaScript para ver esta lista.",
    },
}

# textos da versão 2 (layout limpo + destaque do Modelo)
UI2 = {
    "pt-br": {
        "menu_btn": "Menu", "destaque_et": "Em destaque", "atalhos": "Nesta página",
        "modelo_ver": "Ver o modelo completo", "modelo_pub": "Publicações sobre o modelo",
        "modelo_extra": "Banners em 6 idiomas, com áudio e vídeos em Libras.",
        "modelo_fases": "Fases do percurso", "modelo_base": "Base de todo o percurso:",
        "modelo_marcos": "Marcos do percurso:", "modelo_etapas": "{rotulo}: {n} etapas",
        "modelo_alt": "Diagrama do {titulo}, versão {traj}. As etapas estão descritas em texto nesta página.",
        "modelo_fig": "Banner oficial do modelo, versão {traj}.",
        "modelo_texto": "O modelo em texto", "versao": "Versão",
        "modelo_lead": "Percurso em etapas do paradesporto, para deficiência congênita e adquirida. Banners em 6 idiomas, com áudio e vídeos em Libras.",
        "conteudo_h": "Conteúdo", "conteudo_sub": "Pesquisa, publicações e a equipe por trás do projeto.",
        "digital_h": "Canais digitais", "digital_sub": "Acompanhe o projeto no podcast, no YouTube, no Instagram e no app.",
        "numeros_h": "Em números", "chamada_sub": "Sua pesquisa sobre paradesporto pode fazer parte do repositório temático.",
        "categoria": "Categoria",
        "banner_alt2": "Banner do Modelo de Desenvolvimento Paradesportivo em {idioma}, versão {traj}. As etapas estão descritas em texto no início desta página.",
    },
    "en": {
        "menu_btn": "Menu", "destaque_et": "Featured", "atalhos": "On this page",
        "modelo_ver": "See the full model", "modelo_pub": "Publications about the model",
        "modelo_extra": "Banners in 6 languages, with audio and Libras (Brazilian Sign Language) videos.",
        "modelo_fases": "Pathway phases", "modelo_base": "Foundation of the whole pathway:",
        "modelo_marcos": "Pathway milestones:", "modelo_etapas": "{rotulo}: {n} stages",
        "modelo_alt": "Diagram of the {titulo}, {traj} version. The stages are described as text on this page.",
        "modelo_fig": "Official banner of the model, {traj} version.",
        "modelo_texto": "The model as text", "versao": "Version",
        "modelo_lead": "A step-by-step para sport pathway for congenital and acquired disability. Banners in 6 languages, with audio and Libras videos.",
        "conteudo_h": "Content", "conteudo_sub": "Research, publications and the team behind the project.",
        "digital_h": "Digital channels", "digital_sub": "Follow the project on the podcast, YouTube, Instagram and the app.",
        "numeros_h": "In numbers", "chamada_sub": "Your para sport research can become part of the thematic repository.",
        "categoria": "Category",
        "banner_alt2": "Banner of the Para Sports Development Model in {idioma}, {traj} version. The stages are described as text at the top of this page.",
    },
    "es": {
        "menu_btn": "Menú", "destaque_et": "Destacado", "atalhos": "En esta página",
        "modelo_ver": "Ver el modelo completo", "modelo_pub": "Publicaciones sobre el modelo",
        "modelo_extra": "Banners en 6 idiomas, con audio y videos en Libras (lengua de señas brasileña).",
        "modelo_fases": "Fases del recorrido", "modelo_base": "Base de todo el recorrido:",
        "modelo_marcos": "Hitos del recorrido:", "modelo_etapas": "{rotulo}: {n} etapas",
        "modelo_alt": "Diagrama del {titulo}, versión {traj}. Las etapas están descritas en texto en esta página.",
        "modelo_fig": "Banner oficial del modelo, versión {traj}.",
        "modelo_texto": "El modelo en texto", "versao": "Versión",
        "modelo_lead": "Recorrido por etapas del para-deporte, para discapacidad congénita y adquirida. Banners en 6 idiomas, con audio y videos en Libras.",
        "conteudo_h": "Contenido", "conteudo_sub": "Investigación, publicaciones y el equipo detrás del proyecto.",
        "digital_h": "Canales digitales", "digital_sub": "Siga el proyecto en el podcast, YouTube, Instagram y la app.",
        "numeros_h": "En números", "chamada_sub": "Su investigación sobre para-deporte puede formar parte del repositorio temático.",
        "categoria": "Categoría",
        "banner_alt2": "Banner del Modelo de Desarrollo Para-Deportivo en {idioma}, versión {traj}. Las etapas están descritas en texto al inicio de esta página.",
    },
}
for _l in UI:
    UI[_l].update(UI2[_l])
    UI[_l]["nav"]["mdp"] = "MDP"

NOMES_IDIOMA = {"pt-br": ("PT", "Português (Brasil)"), "en": ("EN", "English"), "es": ("ES", "Español")}
NAV = [("inicio", "index.php"), ("mdp", "mdp.php"), ("projeto", "projeto.php"), ("repositorio", "repositorio/"),
       ("producao", "producao/"), ("projetos", "projetos.php"), ("contato", "contato.php")]

# ------------------------------------------------------------------ ícones (SVG em linha, decorativos)
def svg(body, vb="0 0 24 24", cls=""):
    c = f' class="{cls}"' if cls else ""
    return f'<svg{c} viewBox="{vb}" aria-hidden="true" focusable="false">{body}</svg>'


I_ALVO = svg('<circle cx="12" cy="12" r="10" fill="#fff" stroke="#0b2f08" stroke-width="2.5"/>'
             '<circle cx="12" cy="12" r="5.5" fill="#ec501b" stroke="#0b2f08" stroke-width="2.5"/>'
             '<circle cx="12" cy="12" r="1.6" fill="#0b2f08"/>')
I_SETA = svg('<path d="M4 12h15M13 6l6 6-6 6" fill="none" stroke="currentColor" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round"/>')
I_EXT = svg('<path d="M14 4h6v6M20 4l-9 9M18 14v5a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V7a1 1 0 0 1 1-1h5" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/>', cls="icone-ext")
I_USUARIO = svg('<circle cx="12" cy="8" r="4" fill="none" stroke="currentColor" stroke-width="2.6"/><path d="M4 21a8 8 0 0 1 16 0" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round"/>')
I_TRILHA = svg('<path d="M7 7h10a5 5 0 0 1 4.9 6l-.8 4a2.5 2.5 0 0 1-4.3 1.2L14.5 16h-5l-2.3 2.2A2.5 2.5 0 0 1 2.9 17l-.8-4A5 5 0 0 1 7 7z" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linejoin="round"/><path d="M8 10.5v3M6.5 12h3" stroke="currentColor" stroke-width="2" stroke-linecap="round"/><circle cx="15.5" cy="11" r="1.2" fill="currentColor"/><circle cx="17.5" cy="13" r="1.2" fill="currentColor"/>')
I_LUPA = svg('<circle cx="10.5" cy="10.5" r="6.5" fill="none" stroke="currentColor" stroke-width="2.8"/><path d="M15.5 15.5 21 21" stroke="currentColor" stroke-width="2.8" stroke-linecap="round"/>')
I_LAMPADA = svg('<path d="M9 18h6M10 21h4M12 3a6 6 0 0 0-3.5 10.9c.6.5 1 1.2 1 2V16h5v-.1c0-.8.4-1.5 1-2A6 6 0 0 0 12 3z" fill="#fff" stroke="#0b2f08" stroke-width="2.2" stroke-linejoin="round"/>')
I_INFO = svg('<circle cx="12" cy="12" r="10" fill="#fff" stroke="#0b2f08" stroke-width="2.4"/><path d="M12 11v6" stroke="#0b2f08" stroke-width="2.6" stroke-linecap="round"/><circle cx="12" cy="7.5" r="1.6" fill="#0b2f08"/>')
I_DOC = svg('<path d="M6 2h8l5 5v14a1 1 0 0 1-1 1H6a1 1 0 0 1-1-1V3a1 1 0 0 1 1-1z" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linejoin="round"/><path d="M14 2v5h5M8.5 13h7M8.5 17h7" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"/>')
I_FONE = svg('<path d="M4 14v-2a8 8 0 0 1 16 0v2" fill="none" stroke="currentColor" stroke-width="2.4"/><rect x="3" y="14" width="5" height="7" rx="1.5" fill="none" stroke="currentColor" stroke-width="2.4"/><rect x="16" y="14" width="5" height="7" rx="1.5" fill="none" stroke="currentColor" stroke-width="2.4"/>')
I_LIVRO = svg('<path d="M4 4h6a2 2 0 0 1 2 2v14a2 2 0 0 0-2-2H4zM20 4h-6a2 2 0 0 0-2 2v14a2 2 0 0 1 2-2h6z" fill="none" stroke="currentColor" stroke-width="2.3" stroke-linejoin="round"/>')
ESTRELA = ('<svg class="estrela" viewBox="0 0 44 44" aria-hidden="true" focusable="false">'
           '<path d="M22 2C23.6 14 30 20.4 42 22 30 23.6 23.6 30 22 42 20.4 30 14 23.6 2 22 14 20.4 20.4 14 22 2z" '
           'fill="#ec501b"/></svg>')
I_MENU = svg('<path d="M4 7h16M4 12h16M4 17h16" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"/>')


# ------------------------------------------------------------------ helpers
def fmt(n, lang):
    s = f"{n:,}"
    return s if lang == "en" else s.replace(",", ".")


def tpl(s, **kw):
    for k, v in kw.items():
        s = s.replace("{" + k + "}", str(v))
    return s


def out_name(rel_php: str, lang: str) -> str:
    """'repositorio/titulo.php' -> 'repositorio/titulo.en.html'; 'producao/' -> 'producao/index.html'"""
    if rel_php.endswith("/") or rel_php == "":
        rel_php += "index.php"
    return re.sub(r"\.php$", "", rel_php) + SUFFIX[lang] + ".html"


def link(href: str, lang: str, root: str = "") -> str:
    """Links internos do original (.php, pastas) -> páginas geradas, relativos a `root`."""
    if re.match(r"^(https?:|mailto:|javascript:|#)", href):
        return href
    path, _, q = href.partition("?")
    if path.endswith("/") or path.endswith(".php") or path == "":
        path = out_name(path, lang)
    return root + path + ("?" + q if q else "")


def ext(href, texto, lang, cls="", icone=True):
    c = f' class="{cls}"' if cls else ""
    return (f'<a{c} href="{E(href)}" target="_blank" rel="noopener">{texto}'
            f'{I_EXT if icone else ""}<span class="sr-only"> {E(UI[lang]["nova_aba"])}</span></a>')


_SIZES = {}


def wh(rel):
    """width/height de uma imagem em site/ (evita salto de layout)."""
    if rel not in _SIZES:
        try:
            if rel.endswith(".svg"):
                m = re.search(r'viewBox="0 0 ([\d.]+) ([\d.]+)"', (SITE / rel).read_text(encoding="utf-8"))
                _SIZES[rel] = (int(float(m[1])), int(float(m[2])))
            else:
                with Image.open(SITE / rel) as im:
                    _SIZES[rel] = im.size
        except Exception:
            _SIZES[rel] = None
    s = _SIZES[rel]
    return f' width="{s[0]}" height="{s[1]}"' if s else ""


_VER_IMG = {}


def versao_img(rel):
    """?v=<hash do conteúdo>: quando a imagem muda, o navegador baixa a nova em vez de usar a cópia guardada."""
    if rel.startswith("http"):
        return ""
    if rel not in _VER_IMG:
        try:
            _VER_IMG[rel] = "?v=" + hashlib.md5((SITE / rel).read_bytes()).hexdigest()[:8]
        except OSError:
            _VER_IMG[rel] = ""
    return _VER_IMG[rel]


def img(rel, alt, root="", cls="", extra=""):
    c = f' class="{cls}"' if cls else ""
    oculta = ' aria-hidden="true"' if not alt else ""  # decorativa: leitor de tela ignora
    return f'<img src="{E(root + rel)}{versao_img(rel)}" alt="{E(alt)}"{oculta}{wh(rel)}{c}{extra}>'


def numero(rotulo, valor, sub, cor, lang):
    v = fmt(valor, lang)
    return (f'<div class="numero numero--{cor}"><span class="numero__rotulo">{E(rotulo)}</span>'
            f'<span class="numero__valor" data-contar="{valor}" aria-hidden="true">{v}</span>'
            f'<span class="sr-only">{v}</span><small>{E(sub)}</small></div>')


def write(rel, content):
    p = SITE / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(content, encoding="utf-8")


# ------------------------------------------------------------------ casca da página
def shell(lang, rel_php, titulo, corpo, secao=None, trilha=None, js=(), css=(), ui_js=None):
    U = UI[lang]
    root = "../" * rel_php.count("/")
    arq = out_name(rel_php, lang)
    nome_arq = arq.rsplit("/", 1)[-1]
    titulo_doc = f"{titulo} — {U['site']}" if titulo else U["site"]

    idiomas = "".join(
        f'<li><a href="{out_name(rel_php, L).rsplit("/", 1)[-1]}" lang="{HTML_LANG[L]}" hreflang="{HTML_LANG[L]}"'
        f'{" aria-current=\"true\"" if L == lang else ""}><span aria-hidden="true">{NOMES_IDIOMA[L][0]}</span>'
        f'<span class="sr-only">{NOMES_IDIOMA[L][1]}</span></a></li>' for L in LANGS)
    menu = "".join(
        f'<li><a href="{link(href, lang, root)}"{" aria-current=\"page\"" if k == secao else ""}>{E(U["nav"][k])}</a></li>'
        for k, href in NAV)
    tr = ""
    if trilha:
        itens = [(U["nav"]["inicio"], link("index.php", lang, root))] + trilha
        lis = "".join(
            f'<li><a href="{E(h)}">{E(t)}</a></li>' if h else f'<li><span aria-current="page">{E(t)}</span></li>'
            for t, h in itens)
        tr = f'<nav class="trilha" aria-label="{E(U["trilha"])}"><ol>{lis}</ol></nav>\n'
    corpo = corpo.replace("{{ROOT}}", root)
    # a trilha fica dentro da faixa do herói (marcador {{TRILHA}}); sem herói, ganha faixa própria
    if "{{TRILHA}}" in corpo:
        corpo = corpo.replace("{{TRILHA}}", tr)
    elif tr:
        corpo = f'<div class="faixa faixa--papel faixa--compacta" style="padding-bottom:0"><div class="wrap">{tr}</div></div>\n' + corpo
    tr = ""

    links_css = "".join(f'\n<link rel="stylesheet" href="{root}{c}">' for c in
                        ["vendor/fonts/anton.css", "vendor/fonts/arimo.css", *css, "css/pd.css" + VERSAO])
    scripts = "".join(f'\n<script src="{root}{s}{VERSAO if s.startswith("offline/") else ""}" defer></script>'
                      for s in [*js, "offline/pd.js"])
    ui = (f'\n<script>window.PD_UI={json.dumps(ui_js, ensure_ascii=False)};</script>' if ui_js else "")

    pd_logo = "img/marca/AF_PARADESPORTO_Logo_Opcionalal_Colorida_Branco.png"  # versão para fundo escuro
    pd_logo_b = "img/marca/AF_PARADESPORTO_Logo_Principal_Colorida_Branco.png"
    ins = PAG[lang]["index"]["instagram"]
    cards = {c["href"]: c for c in PAG[lang]["index"]["cards"]}
    pod = next(h for h in cards if "spotify" in h)
    yt = next(h for h in cards if "youtube" in h)
    redes = (f'<li>{ext(ins["href"], "Instagram " + E(ins["rotulo"]), lang)}</li>'
             f'<li>{ext(yt, "YouTube", lang)}</li><li>{ext(pod, "Podcast", lang)}</li>'
             f'<li><a href="mailto:{E(EMAIL)}">{E(EMAIL)}</a></li>')
    t = I18N[lang]
    return f"""<!DOCTYPE html>
<html lang="{HTML_LANG[lang]}" data-lang="{lang}">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="generator" content="backend/gerador/build.py — paradesporto.unifesp.br (versão redesenhada)">
<title>{E(titulo_doc)}</title>
<link rel="icon" href="{root}img/head/paradesporto-icon.png" type="image/png">{links_css}{ui}{scripts}
</head>
<body data-suf="{SUFFIX[lang]}" data-root="{root}" data-arquivo="{E(nome_arq)}">
<a class="pular" href="#conteudo">{E(U['pular'])}</a>
<header class="topo">
  <div class="wrap">
    <div class="topo__linha">
      <a class="topo__logo" href="{link('index.php', lang, root)}">{img(pd_logo, U['logo_alt'], root)}</a>
      <div class="topo__dir">
        <nav class="idiomas" aria-label="{E(U['idioma'])}"><span class="idiomas__rotulo" aria-hidden="true">{E(U['idioma'])}</span><ul>{idiomas}</ul></nav>
        <nav class="topo__acoes" aria-label="{E(U['acesso'])}"><ul>
          <li><a class="botao botao--claro botao--mini" href="{link('login.php', lang, root)}"{' aria-current="page"' if rel_php == 'login.php' else ''}>{I_USUARIO}{E(U['login'])}</a></li>
          <li><a class="botao botao--mini botao--trilhas" href="{link('trilhas.php', lang, root)}"{' aria-current="page"' if rel_php == 'trilhas.php' else ''}>{I_TRILHA}{E(U['trilhas'])}</a></li>
        </ul></nav>
      </div>
    </div>
    <nav class="menu" id="menu" aria-label="{E(U['menu'])}"><button type="button" class="menu__botao" aria-expanded="true" aria-controls="menuLista" hidden>{I_MENU}{E(U['menu_btn'])}</button><ul id="menuLista">{menu}</ul></nav>
  </div>
</header>
<main id="conteudo" tabindex="-1">
{tr}{corpo}
</main>
<footer class="rodape">
  <div class="wrap">
    <div class="rodape__grade">
      <div><a class="rodape__logo" href="{link('index.php', lang, root)}">{img(pd_logo_b, U['logo_alt'], root)}</a></div>
      <div><span class="rodape__rotulo">{E(t['rodape_realizacao'])}</span>
        <div class="rodape__logos">{img('img/marca/logo-educa-branco.png', U['educa_alt'], root, 'alto')}{img('img/marca/Unifesp_oficial_negativo.png', U['unifesp_alt'], root)}</div></div>
      <div><span class="rodape__rotulo">{E(t['rodape_apoio'])}</span>
        <div class="rodape__logos">{img('img/marca/capes_branco.png', U['capes_alt'], root)}{img('img/marca/fapesp_branco.svg', U['fapesp_alt'], root)}{img('img/marca/ministerio_gov_branco.png', U['ministerio_alt'], root, 'largo')}</div></div>
      <div><span class="rodape__rotulo">{E(U['redes'])}</span><ul>{redes}</ul></div>
    </div>
    <div class="rodape__base"><p class="mb-0">{E(tpl(U['offline'], d=SNAPSHOT))} {ext(ORIGEM, 'paradesporto.unifesp.br', lang)}.</p></div>
  </div>
</footer>
</body>
</html>
"""


def page(lang, rel_php, titulo, corpo, **kw):
    write(out_name(rel_php, lang), shell(lang, rel_php, titulo, corpo, **kw))


def heroi(titulo_h1, lead="", etiqueta="", extra="", h1_html=None, tema="azul", ilustra=None, root=None):
    """Faixa de abertura da página, com a cor de fundo do tema (azul = conteúdo, verde = digital,
    laranja = Modelo/destaque, papel = neutro). `ilustra` = nome de img/ilustra/*.svg (decorativa)."""
    et = ""  # etiqueta acima do título removida a pedido (o parâmetro continua aceito)
    ld = f'<p class="lead">{lead}</p>' if lead else ""
    texto = f"{et}<h1>{h1_html or E(titulo_h1)}</h1>{ld}{extra}"
    if ilustra:
        r = root if root is not None else "{{ROOT}}"
        texto = (f'<div class="heroi__grade"><div>{texto}</div>'
                 f'<div class="heroi__ilustra">{img(f"img/ilustra/{ilustra}.svg", "", r)}</div></div>')
    return f"""<div class="faixa faixa--{tema} heroi"><div class="wrap">
  {{{{TRILHA}}}}{texto}
</div></div>
"""


def faixa(conteudo, tema="branco", rotulo_id=None, extra_cls="", tag="section", id_=None):
    lab = f' aria-labelledby="{rotulo_id}"' if rotulo_id and tag == "section" else ""
    idt = f' id="{id_}"' if id_ else ""
    return f'<{tag} class="faixa faixa--{tema} {extra_cls}"{idt}{lab}><div class="wrap">\n{conteudo}\n</div></{tag}>\n'


def modelo_interativo(code, lang, uid, root=""):
    """Modelo desenhado em HTML/SVG, interativo (backend/gerador/modelo_svg.py + offline/pd-modelo.js)."""
    return modelo_svg.componente(code, lang, uid, root, UI[lang]["nova_aba"], MDP[lang]["rot"]["ler_cap"])


def modelo_bloco(lang, root="", hid="hModelo", nivel="h2", completo=False, link_ver=True, titulo_txt=None, uid="mi-home"):
    """Destaque do Modelo de Desenvolvimento Paradesportivo: texto + o modelo interativo em HTML/SVG."""
    U = UI[lang]
    M = MODELO[lang]
    bc = {"pt-br": "pt", "en": "en", "es": "es"}[lang]
    botoes = ""
    if link_ver:
        botoes = (f'<div class="botoes mt-1"><a class="botao botao--escuro" href="{link("mdp.php", lang, root)}">'
                  f'{E(U["modelo_ver"])} {I_SETA}</a>'
                  f'<a class="botao" href="{link("producao/", lang, root)}#modelo">{E(U["modelo_pub"])}</a></div>')
    titulo = (f'<{nivel} id="{hid}">{E(titulo_txt or M["titulo"])}</{nivel}>')
    et = ""  # etiqueta "Em destaque" removida a pedido
    return f"""<div class="modelo modelo--interativo">
  <div class="modelo__texto">
    {et}{titulo}
    <p class="lead">{E(M['resumo'])}</p>
    {botoes}
  </div>
  {modelo_svg.componente_idiomas(lang, uid, root, U["nova_aba"], MDP[lang]["rot"]["ler_cap"])}
</div>"""


# ------------------------------------------------------------------ páginas institucionais
def destino(href, cor, cat, titulo, desc, imagem, lang, root, externo=False, img_root=None, destaque=False):
    U = UI[lang]
    alvo = ' target="_blank" rel="noopener"' if externo else ""
    nova = f'<span class="sr-only"> {E(U["nova_aba"])}</span>' if externo else ""
    seta = I_EXT if externo else I_SETA
    im = img(imagem, "", img_root if img_root is not None else root) if imagem else ""
    cls = f"destino destino--{cor}" + (" destino--destaque" if destaque else "")
    return f"""<li><a class="{cls}" href="{E(href)}"{alvo}>
  <span class="destino__img">{im}</span>
  <span class="destino__corpo">
    <span><span class="pilula pilula--{cor}"><span class="ponto ponto--{cor}" aria-hidden="true"></span><span class="sr-only">{E(U['categoria'])}: </span>{E(cat)}</span></span>
    <h3>{E(titulo)}</h3>
    <p>{E(desc)}</p>
    <span class="destino__seta">{E(U['acessar'])} {seta}{nova}</span>
  </span>
</a></li>"""


def build_home(lang):
    U = UI[lang]
    P = PAG[lang]["index"]
    proj = PAG[lang]["projeto"]
    n_pdf = sum(1 for w in TRAB if w.get("arquivo"))
    nums = "".join([
        numero(U["k_trab"], len(TRAB), U["k_trab_s"], "laranja", lang),
        numero(U["k_aut"], len(AUTORES), U["k_aut_s"], "azul", lang),
        numero(U["k_ch"], len(PALAVRAS), U["k_ch_s"], "verde", lang),
        numero(U["k_pub"], len(PRODUCAO), U["k_pub_s"], "tinta", lang),
    ])
    cards = {c["href"]: c for c in P["cards"]}
    conteudo = [("projeto.php", "d_projeto", "projeto"), ("repositorio/", "d_repositorio", "repositorio"),
                ("producao/", "d_producao", "producao")]
    lis = ""
    for href, dk, il in conteudo:
        c = cards[href]
        lis += destino(link(href, lang), "azul", U["cat_conteudo"], U["nav"][il] if il in U["nav"] else c["rotulo"],
                       tpl(U[dk], n=fmt(len(TRAB), lang)), f"img/ilustra/{il}.svg", lang, "")
    lis += "<!--digital-->"
    # canais digitais: cada canal com a sua cor, em destaque sobre a faixa verde
    for key, il, cor in (("spotify", "podcast", "azul"), ("youtube", "youtube", "laranja")):
        h = next(x for x in cards if key in x)
        c = cards[h]
        lis += destino(h, cor, U["cat_digital"], c["rotulo"], U["d_podcast" if key == "spotify" else "d_youtube"],
                       f"img/ilustra/{il}.svg", lang, "", externo=True, destaque=True)
    ins, acc = P["instagram"], P["accessercise"]
    lis += destino(ins["href"], "amarelo", U["cat_digital"], ins["rotulo"], U["d_instagram"], "img/ilustra/instagram.svg",
                   lang, "", externo=True, destaque=True)
    lis += destino(link(acc["href"], lang), "roxo", U["cat_digital"], "Accessercise", U["d_accessercise"],
                   "img/ilustra/accessercise.svg", lang, "", destaque=True)

    lis_cont, lis_dig = lis.split("<!--digital-->")
    alt_inicio = {"pt": "Mapa do Brasil formado por uma rede de pontos conectados, com o símbolo internacional de acessibilidade no centro.",
                  "en": "Map of Brazil formed by a network of connected points, with the International Symbol of Accessibility at its center.",
                  "es": "Mapa de Brasil formado por una red de puntos conectados, con el símbolo internacional de accesibilidad en el centro."}
    heroi_home = f"""<div class="faixa faixa--branco heroi"><div class="wrap">
  <div class="heroi__grade"><div>
  <h1>{E(U['h1a'])} <span class="destaque">{E(U['h1b'])}</span></h1>
  <p class="lead">{E(proj['objetivo_paragrafos'][0])}</p>
  <div class="botoes">
    <a class="botao botao--azul" href="{link('repositorio/', lang)}">{I_LUPA}{E(U['btn_repo'])}</a>
    <a class="botao" href="{link('projeto.php', lang)}">{E(U['btn_projeto'])}</a>
  </div>
  </div>
  <div class="heroi__ilustra heroi__ilustra--inicio">{img("img/ilustra/inicio.svg", alt_inicio.get(lang[:2], alt_inicio["pt"]))}</div></div>
</div></div>
"""
    corpo = (heroi_home
             + faixa(modelo_bloco(lang), "laranja", "hModelo", id_="modelo")
             + faixa(f"""<div class="secao__cab"><h2 id="hConteudo">{E(U['conteudo_h'])}</h2><p>{E(U['conteudo_sub'])}</p></div>
  <ul class="grade grade--3 lista-limpa">{lis_cont}</ul>""", "branco", "hConteudo")
             + faixa(f"""<div class="secao-ilustrada">
  <div><div class="secao__cab"><h2 id="hNumeros">{E(U['numeros_h'])}</h2></div>
  <div class="numeros numeros--2">{nums}</div></div>
  <div class="secao-ilustrada__img">{img("img/ilustra/numeros.svg", "")}</div></div>""", "azul", "hNumeros")
             + faixa(f"""<div class="secao-ilustrada secao-ilustrada--topo">
  <div class="secao__cab"><h2 id="hDigital">{E(U['digital_h'])}</h2><p>{E(U['digital_sub'])}</p></div>
  <div class="secao-ilustrada__img">{img("img/ilustra/digital.svg", "")}</div></div>
  <ul class="grade lista-limpa">{lis_dig}</ul>""", "verde", "hDigital")
             + faixa(f"""<div class="chamada"><div><h2 id="hChamada">{E(U['chamada'])}</h2><p>{E(U['chamada_sub'])}</p></div>
    <a class="botao botao--laranja" href="{link('repositorio/material.php', lang)}">{E(U['chamada_btn'])} {I_SETA}</a></div>""",
                     "escura", "hChamada"))
    page(lang, "index.php", "", corpo, secao="inicio", js=("offline/pd-libras.js", "offline/pd-modelo.js"))


APOIO = (("https://www.gov.br/capes", "img/marca/capes_cor.png", "capes_alt"),  # ordem alfabética
         ("https://fapesp.br", "img/marca/fapesp_cor.svg", "fapesp_alt"),
         ("https://www.gov.br/esporte", "img/marca/ministerio_cor.png", "ministerio_alt"))


def build_projeto(lang):
    U = UI[lang]
    P = PAG[lang]["projeto"]
    tt = P["titulos"] + ["", "", ""]
    H = HISTORIA[lang]
    paras = "".join(f"<p>{E(p)}</p>" for p in P["objetivo_paragrafos"])
    parc = "".join(f'<li>{ext(l["href"], E(l["texto"]), lang, "pilula pilula--azul")}</li>' for l in P["links_parceiros"])
    grupos = ""
    for g in P["equipe"]:
        membros = ""
        for m in g["membros"]:
            papel = f'<span class="pilula">{E(m["funcao"])}</span>' if m["funcao"] else ""
            membros += f"<li>{papel}<span>{E(m['nome'])}</span></li>"
        grupos += f'<li class="cartao"><h3>{E(g["grupo"])}</h3><ul class="equipe">{membros}</ul></li>'
    corpo = (heroi(U["nav"]["projeto"], lead=E(P["objetivo_paragrafos"][0]), etiqueta=U["site"], ilustra="projeto")
             + faixa(f"""<div class="grade grade--2">
    <section aria-labelledby="hObj"><h2 id="hObj">{E(tt[0])}</h2>{"".join(f"<p>{E(p)}</p>" for p in P["objetivo_paragrafos"][1:]) or paras}
      <h3 class="mt-2" style="font-size:1.125rem">{E(U['parceiros'])}</h3><ul class="parceiros">{parc}</ul></section>
    <section class="cartao cartao--azul" aria-labelledby="hCoord" style="align-self:start">
      <h2 id="hCoord">{E(tt[1])}</h2><p class="lead mb-0"><strong>{E(P['coordenacao'])}</strong></p>
      <p class="mt-1 mb-0"><a href="#hCiro">{E(H['ciro_cargo'])}: {E(H['ciro_h'])}</a></p></section>
  </div>""", "branco", tag="div")
             + historia_html(lang, H)
             + faixa(f"""<h2 id="hEquipe">{E(tt[2])}</h2>
  <ul class="grade lista-limpa mt-1">{grupos}</ul>""", "papel", "hEquipe")
             + faixa(f"""<h2 id="hApoio">{E(U['apoio_t'])}</h2><p>{E(U['apoio_lead'])}</p>
  <ul class="apoio lista-limpa">{"".join(f'<li>{ext(h, img(src, U[alt]), lang, "apoio__link", icone=False)}</li>' for h, src, alt in APOIO)}</ul>""", "branco", "hApoio"))
    page(lang, "projeto.php", U["nav"]["projeto"], corpo, secao="projeto",
         trilha=[(U["nav"]["projeto"], None)])


def historia_html(lang, H):
    """Seções da aba Sobre com a história do projeto (backend/data/historia.json)."""
    paras = "".join(f"<p>{E(p)}</p>" for p in H["historia"])
    tempo = "".join(f'<li><span class="linha-tempo__ano">{E(a)}</span><p>{E(t)}</p></li>' for a, t in H["tempo"])
    cong = ""
    for i, c in enumerate(H["congressos"]):
        itens = "".join(f"<li>{E(x)}</li>" for x in c["itens"])
        cong += (f'<li class="cartao congresso"><span class="pilula pilula--laranja">{E(c["quando"])}</span>'
                 f'<h3>{E(c["titulo"])}</h3><p class="congresso__onde">{E(c["onde"])}</p><ul class="congresso__itens">{itens}</ul></li>')
    n_res, n_ufs = 44 + 82, 25  # trabalhos submetidos (2022: 44; 2024: 82) e UFs dos inscritos de 2024
    nums = "".join([
        numero(H["n_trab"][0], len(TRAB), H["n_trab"][1], "laranja", lang),
        numero(H["n_aut"][0], len(AUTORES), H["n_aut"][1], "azul", lang),
        numero(H["n_pub"][0], len(PRODUCAO), H["n_pub"][1], "verde", lang),
        numero(H["n_cong"][0], len(H["congressos"]), H["n_cong"][1], "tinta", lang),
        numero(H["n_resumos"][0], n_res, H["n_resumos"][1], "laranja", lang),
        numero(H["n_ufs"][0], n_ufs, H["n_ufs"][1], "azul", lang),
    ])
    parc = "".join(f'<li class="parcerias__grupo"><h3>{E(g)}</h3><ul class="lista-limpa parcerias__lista">'
                   + "".join(f'<li class="pilula pilula--azul">{E(n)}</li>' for n in nomes) + "</ul></li>"
                   for g, nomes in H["parcerias"])
    dest = "".join(f'<li><strong>{E(a)}</strong><span>{E(b)}</span></li>' for a, b in H["ciro_destaques"])
    ciro = "".join(f"<p>{E(p)}</p>" for p in H["ciro"])
    return (faixa(f"""<div class="grade grade--2 historia">
  <div><h2 id="hHistoria">{E(H['historia_h'])}</h2>{paras}</div>
  <div><h3 class="historia__h3">{E(H['tempo_h'])}</h3><ol class="linha-tempo lista-limpa">{tempo}</ol></div>
</div>""", "papel", "hHistoria")
            + faixa(f"""<div class="secao__cab"><h2 id="hCongressos">{E(H['congressos_h'])}</h2><p>{E(H['congressos_lead'])}</p></div>
  <ul class="grade grade--2 lista-limpa">{cong}</ul>""", "branco", "hCongressos")
            + faixa(f"""<div class="secao__cab"><h2 id="hNumerosProj">{E(H['numeros_h'])}</h2><p>{E(H['numeros_lead'])}</p></div>
  <div class="numeros numeros--3">{nums}</div>""", "azul", "hNumerosProj")
            + faixa(f"""<div class="ciro">
  <div class="ciro__cab"><h2 id="hCiro">{E(H['ciro_h'])}</h2>
    <ul class="ciro__destaques lista-limpa">{dest}</ul></div>
  <div class="ciro__texto">{ciro}<p class="texto-cinza"><small>{E(H['ciro_fonte'])}</small></p></div>
</div>""", "papel", "hCiro")
            + faixa(f"""<div class="secao__cab"><h2 id="hParcerias">{E(H['parcerias_h'])}</h2><p>{E(H['parcerias_lead'])}</p></div>
  <ul class="parcerias lista-limpa">{parc}</ul>""", "branco", "hParcerias"))


def build_accessercise(lang):
    U = UI[lang]
    P = PAG[lang]["accessercise"]
    paras = "".join(f"<p>{E(p)}</p>" for p in P["paragrafos"])
    lojas = ""
    for l in P["lojas"]:
        alt = U["loja_g"] if "google" in l["href"] else U["loja_a"]
        lojas += f'<li>{ext(l["href"], img(l["imagem"], alt + " " + U["nova_aba"]), lang, icone=False)}</li>'
    lojas = lojas.replace(f'<span class="sr-only"> {E(U["nova_aba"])}</span>', "")  # já no alt
    corpo = heroi(P["titulo"], etiqueta="Accessercise · " + U["cat_digital"], tema="verde", ilustra="accessercise-icone") + faixa(f"""<div class="app">
    <div class="app__img">{img('img/ilustra/accessercise-app.svg', '')}</div>
    <div>
      {paras}
      <div class="botoes">{ext(P['site'], E(U['visitar']) + ': accessercise.com', lang, 'botao botao--azul')}</div>
      <ul class="lojas">{lojas}</ul>
      <div class="qr">{img(P['qr'], U['qr_alt'])}<p class="mb-0 texto-cinza">accessercise.com</p></div>
    </div>
  </div>""", "branco", tag="div")
    page(lang, "accessercise.php", "Accessercise", corpo, secao="projetos",
         trilha=[(U["nav"]["projetos"], link("projetos.php", lang)), ("Accessercise", None)])


# ------------------------------------------------------------------ formulários acessíveis
def form_acessivel(fragment, lang, kind):
    """Fragmento do formulário original -> formulário acessível e offline (mesmos campos/nomes)."""
    U = UI[lang]
    soup = BeautifulSoup(fragment, "html.parser")
    form = soup.find("form")
    for a in ("method", "onsubmit"):
        form.attrs.pop(a, None)
    form["class"] = ["form", "form-offline"]
    form["id"] = "form-" + kind

    for a in form.select('a[href^="mailto:"]'):
        (a.find_parent("div") or a).decompose()
    for el in form.select(".progress, .invalid-feedback"):
        el.decompose()
    for br in form.find_all("br"):
        br.decompose()
    for h in form.find_all("h4"):
        h.name = "h2"
        h["class"] = ["form__secao"]
        par = h.parent
        if par is not form and par.name == "div" and len(par.find_all(True)) == 1:
            par.unwrap()
    for s in form.select("span.req"):
        s.string = "*"
        s["aria-hidden"] = "true"
    for inp in form.find_all("input"):
        if inp.get("type") == "mail":
            inp["type"] = "email"
        ac = {"txtNome": "name", "txtMail": "email", "phone": "tel"}.get(inp.get("id"))
        if ac:
            inp["autocomplete"] = ac
        if inp.get("type") == "number":
            inp["inputmode"] = "numeric"
            inp.attrs.pop("maxlength", None)
    # obrigatórios (asterisco no rótulo) -> atributo required
    for lab in form.find_all("label"):
        if lab.find("span", class_="req") and lab.get("for"):
            ctl = form.find(id=lab["for"])
            if ctl is not None and ctl.get("id") != "cmbPcd":
                ctl["required"] = ""

    def descreve(ctl, texto, sufixo):
        hid = f"ajuda-{ctl.get('id')}-{sufixo}"
        sp = soup.new_tag("span", attrs={"class": "ajuda", "id": hid})
        sp.string = texto
        ctl.insert_after(sp)
        ctl["aria-describedby"] = (ctl.get("aria-describedby", "") + " " + hid).strip()

    for ic in form.select("i.bi-info-circle-fill"):
        tip = ic.get("title", "")
        lab = ic.find_parent("label")
        ic.decompose()
        ctl = form.find(id=lab.get("for")) if lab else None
        if ctl is not None and tip:
            descreve(ctl, tip, "info")
    for inp in form.find_all("input", placeholder=True):
        ph = inp["placeholder"]
        del inp["placeholder"]
        if ph:
            descreve(inp, f"{U['ex']} {ph}", "ex")

    # grupo de botões de opção -> fieldset + legend
    vistos = set()
    for r in form.find_all("input", type="radio"):
        if r["name"] in vistos:
            continue
        vistos.add(r["name"])
        cont = r.find_parent("div", class_=lambda c: bool(c) and c.startswith("col"))
        pergunta = cont.find("label", recursive=False)
        fs = soup.new_tag("fieldset", attrs={"class": "campo " + span_de(cont)})
        lg = soup.new_tag("legend")
        for ch in list(pergunta.contents):
            lg.append(ch.extract())
        pergunta.decompose()
        fs.append(lg)
        opc = soup.new_tag("div", attrs={"class": "opcoes"})
        for fc in cont.select(".form-check"):
            fc["class"] = ["opcao"]
            opc.append(fc.extract())
        fs.append(opc)
        cont.replace_with(fs)
    for d in form.select(".classePcd"):
        d["class"] = ["subgrupo", "classePcd"]
        d["hidden"] = ""
        inner = d.find("div", class_="container")
        if inner:
            inner.unwrap()
    for d in form.find_all("div"):
        cls = d.get("class") or []
        if any(re.match(r"col(-\w+)?-\d+$", c) for c in cls):
            d["class"] = ["campo", span_de(d)]
    lixo = {"form-control", "form-select", "form-label", "form-check-input", "form-check-label", "mb-3",
            "top10", "top20", "direita", "form-check", "form-check-inline"}
    for el in form.find_all(class_=True):
        el["class"] = [c for c in el["class"] if c not in lixo]
        if not el["class"]:
            del el["class"]
    for el in form.find_all(style=True):
        if el.name == "div" and el.get("id") not in ("divNomeTrabalho",):
            del el["style"]

    chk = form.find(id="divChkChave")
    if chk is not None:
        chk["role"] = "group"
        chk["aria-label"] = U["chaves_escolhidas"]
        chk["aria-live"] = "polite"
        chk["class"] = ["opcoes"]
    nome = form.find(id="divNomeTrabalho")
    if nome is not None:
        nome.clear()
        nome["hidden"] = ""
        del nome["style"]
        nome["class"] = ["arquivo-escolhido"]
        nome.append(BeautifulSoup(
            f'<input id="hdnNameTrabalho" name="hdnNameTrabalho" type="hidden"><span id="txtUpado"></span>'
            f'<button type="button" id="btnExclui" class="botao botao--mini">{E(U["remover_arq"])}</button>',
            "html.parser"))
    sub = form.find("input", type="submit")
    if sub is not None:
        cont = sub.parent
        novo = BeautifulSoup(
            f'<div class="form__enviar"><button type="submit" id="btnEnviaForm" class="botao botao--azul">'
            f'{E(sub.get("value", "Enviar"))}</button></div>', "html.parser")
        if cont is form:
            sub.replace_with(novo)
        else:
            cont.replace_with(novo)
    for wrap in soup.find_all("div"):
        if wrap.find("form") is not None:
            wrap.unwrap()

    aviso = (f'<p id="notaObrig" class="texto-cinza">{E(U["obrig"])}</p>'
             f'<div class="aviso">{I_INFO}<p class="mb-0">{E(U["aviso_offline"])}</p></div>')
    dialogo = f"""<dialog class="dialogo" id="dlgEnvio" aria-labelledby="dlgTitulo">
  <h2 id="dlgTitulo">{E(U['dlg_t'])}</h2>
  <p>{E(U['dlg_m'])}</p>
  <form method="dialog" class="botoes"><a class="botao botao--azul" id="dlgBaixar" href="#" download="envio.json">{E(U['dlg_b'])}</a>
  <button class="botao" type="submit">{E(U['dlg_f'])}</button></form>
</dialog>"""
    return aviso + '<div class="mt-1"></div>' + str(soup.find("form")) + dialogo


def span_de(tag):
    cls = tag.get("class") or []
    nums = {}
    for c in cls:
        m = re.match(r"col(?:-(sm|md|lg|xl))?-(\d+)$", c)
        if m:
            nums[m.group(1) or "xs"] = int(m.group(2))
    for bp in ("md", "lg", "sm", "xl", "xs"):
        if bp in nums:
            return f"span-{nums[bp]}"
    return "span-12"


FORM_JS = ("vendor/jquery/jquery.min.js", "vendor/jquery/jquery.mask.js",
           "vendor/intl-tel-input/js/intlTelInput.min.js", "offline/pd-form.js")
FORM_CSS = ("vendor/intl-tel-input/css/intlTelInput.css",)


JOGOS_TXT = {
    "pt-br": {"lead": "Em breve: uma área gamificada para aprender sobre paradesporto jogando.",
              "h": "Em construção", "p": "Esta área está sendo preparada. Enquanto isso, explore o Modelo de Desenvolvimento Paradesportivo e o repositório.",
              "b1": "Ver o Modelo", "b2": "Explorar o repositório"},
    "en": {"lead": "Coming soon: a gamified area to learn about parasport by playing.",
           "h": "Under construction", "p": "This area is being prepared. Meanwhile, explore the Parasport Development Model and the repository.",
           "b1": "See the Model", "b2": "Explore the repository"},
    "es": {"lead": "Próximamente: un área gamificada para aprender sobre paradeporte jugando.",
           "h": "En construcción", "p": "Esta área se está preparando. Mientras tanto, explore el Modelo de Desarrollo Paradeportivo y el repositorio.",
           "b1": "Ver el Modelo", "b2": "Explorar el repositorio"},
}


def build_jogos(lang):
    U = UI[lang]
    J = JOGOS_TXT[lang]
    corpo = (heroi(U["nav"]["jogos"], lead=E(J["lead"]), etiqueta=U["nav"]["projetos"], ilustra="gamificacao")
             + faixa(f"""<div class="cartao" style="max-width:60ch"><h2 id="hJogos">{E(J['h'])}</h2><p>{E(J['p'])}</p>
  <div class="botoes mt-1"><a class="botao botao--escuro" href="{link('mdp.php', lang)}">{E(J['b1'])} {I_SETA}</a>
  <a class="botao" href="{link('repositorio/', lang)}">{E(J['b2'])}</a></div></div>""", "papel", "hJogos"))
    page(lang, "gamificacao.php", U["nav"]["jogos"], corpo, secao="projetos",
         trilha=[(U["nav"]["projetos"], link("projetos.php", lang)), (U["nav"]["jogos"], None)])
    redireciona(lang, "jogos.php", "gamificacao.php")

PROJETOS_TXT = {
    "pt-br": {"lead": "Iniciativas do Paradesporto Brasil + Acessível que levam o conhecimento sobre paradesporto para a prática.",
              "h": "Nossos projetos", "sub": "Escolha um projeto para conhecer.", "cat": "Projeto", "breve": "Em construção",
              "acc": "App de condicionamento físico para pessoas com deficiência.",
              "gam": "Uma área gamificada para aprender sobre paradesporto jogando.",
              "ppc_t": "Cenário brasileiro da Educação Física: desafios do atendimento à pessoa com deficiência",
              "ppc": "Análise dos Projetos Pedagógicos de Curso (PPC) dos cursos de Educação Física pelo Brasil.",
              "ppc_lead": "Análise dos Projetos Pedagógicos de Curso (PPC) dos cursos de Educação Física no Brasil, com foco na formação para o atendimento à pessoa com deficiência.",
              "ppc_p": "Esta pesquisa está em andamento. Em breve, aqui estarão os objetivos, o método e os resultados da análise.",
              "voltar": "Ver todos os projetos"},
    "en": {"lead": "Paradesporto Brasil + Acessível initiatives that bring parasport knowledge into practice.",
           "h": "Our projects", "sub": "Choose a project to learn more.", "cat": "Project", "breve": "Under construction",
           "acc": "Fitness app for people with disabilities.",
           "gam": "A gamified area to learn about parasport by playing.",
           "ppc_t": "The Brazilian Physical Education landscape: challenges in serving people with disabilities",
           "ppc": "Analysis of the Course Pedagogical Projects (PPC) of Physical Education programs across Brazil.",
           "ppc_lead": "Analysis of the Course Pedagogical Projects (PPC) of Physical Education programs in Brazil, focusing on training to serve people with disabilities.",
           "ppc_p": "This research is ongoing. Soon you will find its objectives, method and results here.",
           "voltar": "See all projects"},
    "es": {"lead": "Iniciativas de Paradesporto Brasil + Acessível que llevan el conocimiento sobre paradeporte a la práctica.",
           "h": "Nuestros proyectos", "sub": "Elija un proyecto para conocerlo.", "cat": "Proyecto", "breve": "En construcción",
           "acc": "App de acondicionamiento físico para personas con discapacidad.",
           "gam": "Un área gamificada para aprender sobre paradeporte jugando.",
           "ppc_t": "Escenario brasileño de la Educación Física: desafíos de la atención a la persona con discapacidad",
           "ppc": "Análisis de los Proyectos Pedagógicos de Curso (PPC) de las carreras de Educación Física en Brasil.",
           "ppc_lead": "Análisis de los Proyectos Pedagógicos de Curso (PPC) de las carreras de Educación Física en Brasil, con foco en la formación para atender a la persona con discapacidad.",
           "ppc_p": "Esta investigación está en curso. Pronto encontrará aquí los objetivos, el método y los resultados del análisis.",
           "voltar": "Ver todos los proyectos"},
}


CONSTRUCAO_TXT = {
    "pt-br": {"login_lead": "Área de acesso para participantes e equipe do projeto.",
              "trilhas_lead": "Conheça as Trilhas do Paradesporto Brasil + Acessível.",
              "h": "Em construção", "p": "Esta página está sendo preparada e estará disponível em breve.",
              "b1": "Voltar ao início", "b2": "Explorar o repositório"},
    "en": {"login_lead": "Access area for participants and the project team.",
           "trilhas_lead": "Discover the Paradesporto Brasil + Acessível Trilhas.",
           "h": "Under construction", "p": "This page is being prepared and will be available soon.",
           "b1": "Back to home", "b2": "Explore the repository"},
    "es": {"login_lead": "Área de acceso para participantes y equipo del proyecto.",
           "trilhas_lead": "Conozca las Trilhas de Paradesporto Brasil + Acessível.",
           "h": "En construcción", "p": "Esta página se está preparando y estará disponible pronto.",
           "b1": "Volver al inicio", "b2": "Explorar el repositorio"},
}


def build_construcao(lang, rel_php, chave, ilustra):
    U = UI[lang]
    T = CONSTRUCAO_TXT[lang]
    hid = "h" + chave.capitalize()
    corpo = (heroi(U[chave], lead=E(T[chave + "_lead"]), etiqueta=U["site"], ilustra=ilustra)
             + faixa(f"""<div class="cartao" style="max-width:60ch"><h2 id="{hid}">{E(T['h'])}</h2><p>{E(T['p'])}</p>
  <div class="botoes mt-1"><a class="botao botao--escuro" href="{link('index.php', lang)}">{E(T['b1'])} {I_SETA}</a>
  <a class="botao" href="{link('repositorio/', lang)}">{E(T['b2'])}</a></div></div>""", "papel", hid))
    page(lang, rel_php, U[chave], corpo, trilha=[(U[chave], None)])


def redireciona(lang, de, para):
    """Endereço antigo -> novo (mantém links já compartilhados funcionando)."""
    alvo = out_name(para, lang).rsplit("/", 1)[-1]
    (SITE / out_name(de, lang)).write_text(
        f'<!DOCTYPE html><html lang="{HTML_LANG[lang]}"><meta charset="utf-8"><title>{E(alvo)}</title>'
        f'<meta http-equiv="refresh" content="0; url={alvo}"><link rel="canonical" href="{alvo}">'
        f'<p><a href="{alvo}">{E(alvo)}</a></p></html>', encoding="utf-8")


def build_projetos(lang):
    U = UI[lang]
    T = PROJETOS_TXT[lang]
    itens = [("accessercise.php", "roxo", T["cat"], "Accessercise", T["acc"], "accessercise"),
             ("gamificacao.php", "laranja", T["breve"], U["nav"]["jogos"], T["gam"], "gamificacao"),
             ("ppc.php", "azul", T["breve"], T["ppc_t"], T["ppc"], "ppc")]
    # ordem alfabética pelo título no idioma da página (sem considerar acentos)
    itens.sort(key=lambda x: unicodedata.normalize("NFKD", x[3]).encode("ascii", "ignore").decode().lower())
    lis = "".join(destino(link(h, lang), c, cat, t, d, f"img/ilustra/{il}.svg", lang, "") for h, c, cat, t, d, il in itens)
    corpo = (heroi(U["nav"]["projetos"], lead=E(T["lead"]), etiqueta=U["site"], ilustra="projetos")
             + faixa(f"""<div class="secao__cab"><h2 id="hProjetos">{E(T['h'])}</h2><p>{E(T['sub'])}</p></div>
  <ul class="grade grade--3 lista-limpa">{lis}</ul>""", "branco", "hProjetos"))
    page(lang, "projetos.php", U["nav"]["projetos"], corpo, secao="projetos", trilha=[(U["nav"]["projetos"], None)])


def build_ppc(lang):
    U = UI[lang]
    T = PROJETOS_TXT[lang]
    corpo = (heroi(T["ppc_t"], lead=E(T["ppc_lead"]), etiqueta=U["nav"]["projetos"] + " · " + U["nav"]["ppc"], ilustra="ppc")
             + faixa(f"""<div class="cartao" style="max-width:60ch"><h2 id="hPpc">{E(T['breve'])}</h2><p>{E(T['ppc_p'])}</p>
  <div class="botoes mt-1"><a class="botao botao--escuro" href="{link('projetos.php', lang)}">{E(T['voltar'])} {I_SETA}</a>
  <a class="botao" href="{link('repositorio/', lang)}">{E(U['nav']['repositorio'])}</a></div></div>""", "papel", "hPpc"))
    page(lang, "ppc.php", U["nav"]["ppc"], corpo, secao="projetos",
         trilha=[(U["nav"]["projetos"], link("projetos.php", lang)), (U["nav"]["ppc"], None)])



def build_contato(lang):
    U = UI[lang]
    lead = f'{E(U["contato_lead"])} <a href="mailto:{E(EMAIL)}">{E(EMAIL)}</a>.'
    corpo = heroi(U["nav"]["contato"], lead=lead, etiqueta=U["site"], tema="papel") + faixa(
        f"""<div style="max-width:860px">{form_acessivel(PAG[lang]['contato']['conteudo_html'], lang, 'contato')}</div>""",
        "branco", tag="div")
    page(lang, "contato.php", U["nav"]["contato"], corpo, secao="contato", trilha=[(U["nav"]["contato"], None)],
         js=FORM_JS, css=FORM_CSS, ui_js={"root": ""})


# ------------------------------------------------------------------ MDP (página interativa do modelo)
MDP_COR = {"letramento": "#D7571E", "iniciacao": "#206FB0", "excelencia": "#1A9D6F"}

def build_mdp(lang):
    U = UI[lang]
    D = MDP[lang]
    R = D["rot"]
    pdf, off = MDP["pdf"], MDP["pdf_offset"]
    nova = f'<span class="sr-only"> {E(U["nova_aba"])}</span>'
    pag_cap = {c["id"]: c["pag"] for c in MDP["capitulos"]}

    def link_cap(cid, texto):
        p = pag_cap[cid]
        return (f'<a href="{pdf}#page={p + off}" target="_blank" rel="noopener">{E(texto)} {I_EXT}{nova}</a>')

    # seletor de caminho
    opcoes = "".join(
        f'<div class="mdp-opcao"><input type="radio" name="traj" id="traj-{k}" value="{k}"{" checked" if k == "c" else ""}>'
        f'<label for="traj-{k}">{E(R[k])}</label></div>' for k in ("c", "ap", "at"))
    notas = "".join(f'<p class="mdp-nota__t" data-nota="{k}"><strong>{E(R[k])}.</strong> {E(D["trajetorias"][k])}</p>'
                    for k in ("c", "ap", "at"))
    conjuntos = ""
    for traj in ("c", "a"):
        etapas = MDP["etapas_c" if traj == "c" else "etapas_a"]
        n = len(etapas)
        abas, paineis = "", ""
        for k, et in enumerate(etapas, 1):
            info = D["etapas"][et["id"]]
            texto = info.get(traj) or info["c"]
            cor = MDP_COR[et["fase"]]
            fase_cls = {"letramento": "laranja", "iniciacao": "azul", "excelencia": "verde"}[et["fase"]]
            idt = f"mdp-{traj}-{k}"
            abas += (f'<button type="button" role="tab" class="mdp-aba" id="{idt}-aba" aria-controls="{idt}" '
                     f'aria-selected="{"true" if k == 1 else "false"}"{"" if k == 1 else " tabindex=\"-1\""}>'
                     f'<span class="mdp-aba__n" style="--cor:{cor}" aria-hidden="true">{k}</span>'
                     f'<span>{E(info["nome"])}</span></button>')
            antes = ""
            if traj == "a" and k == 1:
                antes = (f'<div class="mdp-antes"><p class="rotulo">{E(R["antes"])}</p><ul>'
                         + "".join(f"<li>{E(x)}</li>" for x in D["antes_a"]) + "</ul></div>")
            paineis += (f'<div class="mdp-painel" role="tabpanel" id="{idt}" aria-labelledby="{idt}-aba" tabindex="0">'
                        f'<p class="mdp-painel__n">{E(tpl(R["etapa_n"], n=k, total=n))}</p>'
                        f'<h3>{E(info["nome"])}</h3>'
                        f'<p><span class="pilula pilula--{fase_cls}"><span class="ponto ponto--{fase_cls}" aria-hidden="true"></span>'
                        f'<span class="sr-only">{E(R["fase"])}: </span>{E(D["fases"][et["fase"]])}</span></p>'
                        f'{antes}<p>{E(texto)}</p></div>')
        conjuntos += f"""<div class="mdp-conjunto" data-traj="{traj}">
  <h3 class="sr-only">{E(R["c"] if traj == "c" else R["ap"] + " / " + R["at"])}</h3>
  <figure class="mdp-fig">{modelo_svg.svg_idiomas(lang, traj)}<figcaption class="sr-only">{E(R["diagrama_desc"])}</figcaption></figure>
  <div class="mdp-nav">
    <div class="mdp-passos botoes" hidden><button type="button" class="botao botao--mini" data-passo="-1">‹ {E(R["anterior"])}</button>
    <button type="button" class="botao botao--mini botao--escuro" data-passo="1">{E(R["proxima"])} ›</button></div>
    <div class="mdp-abas" role="tablist" aria-orientation="vertical" aria-label="{E(R["etapas_lista"])}" hidden>{abas}</div>
    <div class="mdp-paineis">{paineis}</div>
    <p class="sr-only" aria-live="polite" data-anuncio></p>
  </div>
  <div class="mdp-lb" hidden>{modelo_svg.bloco_libras(lang, "")}</div>
</div>"""

    # "Deficiência precoce ou tardia" vira dois itens, com os mesmos textos do desenho do modelo
    lista_m = []
    for k, m in enumerate(D["marcos"]):
        if k == 2 and lang in modelo_svg.PRECOCE_TARDIA:
            nm = modelo_svg.BAN[{"pt-br": "pt"}.get(lang, lang)]["marcos"]["a"]
            lista_m += [{"nome": nm[c], "texto": modelo_svg.PRECOCE_TARDIA[lang][c]} for c in ("precoce", "tardia")]
        else:
            lista_m.append(m)
    marcos = "".join(f'<li class="cartao"><h3>{E(m["nome"])}</h3><p>{E(m["texto"])}</p></li>' for m in lista_m)
    C = D["comparar"]
    tabela = ('<div class="tabela-wrap" role="region" tabindex="0" aria-label="' + E(R["comparar_h"]) + '"><table class="tabela"><caption class="sr-only">' + E(R["comparar_h"]) + '</caption><thead><tr>'
              + "".join(f'<th scope="col">{E(c)}</th>' if c else '<td></td>' for c in C["cols"]) + "</tr></thead><tbody>"
              + "".join("<tr>" + f'<th scope="row">{E(l[0])}</th>' + "".join(f"<td>{E(x)}</td>" for x in l[1:]) + "</tr>"
                        for l in C["linhas"]) + "</tbody></table></div>")
    glos = "".join(f'<details class="dica"><summary>{E(t)}</summary><div class="dica__corpo"><p class="mb-0">{E(d)}</p></div></details>'
                   for t, d in D["glossario"])
    caps = "".join(f'<li>{link_cap(c["id"], D["capitulos"][c["id"]])} <span class="texto-cinza">· {E(tpl(R["pag"], p=c["pag"]))}</span></li>'
                   for c in MDP["capitulos"])
    CT = modelo_svg.CAMADAS_TXT[lang]
    camadas = modelo_svg.lista_camadas(lang)
    atalhos = [("mdpPercurso", R["percurso"]), ("mdpCamadas", CT["mdp_h"]), ("mdpMarcos", R["marcos_h"]),
               ("mdpComparar", R["comparar_h"]), ("mdpGlossario", R["glossario_h"]), ("mdpLivro", R["livro_h"])]
    nav = (f'<nav class="heroi__atalhos" aria-label="{E(U["atalhos"])}"><p class="rotulo">{E(U["atalhos"])}</p><ul class="parceiros">'
           + "".join(f'<li><a class="pilula pilula--laranja" href="#{a}">{E(t)}</a></li>' for a, t in atalhos) + "</ul></nav>")
    intro = "".join(f"<p>{E(p)}</p>" for p in D["intro"])
    corpo = (heroi(D["titulo"], lead=E(D["lead"]), etiqueta="MDP", tema="laranja",
                   extra=f'<p class="texto-cinza mt-1" style="font-size:.9375rem">{E(D["autoria"])}</p>{nav}')
             + faixa(f'<div class="lead-bloco" style="max-width:72ch">{intro}</div>', "branco", tag="div")
             + faixa(f"""<div class="secao__cab"><h2 id="mdpPercurso">{E(R['percurso'])}</h2><p>{E(R['percurso_ajuda'])}</p></div>
<div class="mdp" data-mdp>
  <fieldset class="mdp-caminho"><legend>{E(R['escolha'])}</legend><p class="texto-cinza" id="mdpCaminhoAjuda">{E(R['escolha_ajuda'])}</p>
    <div class="mdp-opcoes">{opcoes}</div></fieldset>
  <div class="mdp-nota" aria-live="polite">{notas}</div>
  {modelo_svg.botoes_idioma(lang, "data-mdp-idiomas")}
  {conjuntos}
</div>""", "papel", "mdpPercurso", id_="percurso")
             + faixa(f"""<div class="secao__cab"><h2 id="mdpCamadas">{E(CT['mdp_h'])}</h2><p>{E(CT['mdp_sub'])}</p></div>
{camadas}""", "branco", "mdpCamadas", id_="camadas")
             + faixa(f"""<div class="secao__cab"><h2 id="mdpMarcos">{E(R['marcos_h'])}</h2><p>{E(R['marcos_sub'])}</p></div>
<ul class="grade grade--3 lista-limpa">{marcos}</ul>""", "papel", "mdpMarcos")
             + faixa(f"""<div class="secao__cab"><h2 id="mdpComparar">{E(R['comparar_h'])}</h2><p>{E(R['comparar_sub'])}</p></div>{tabela}""",
                     "branco", "mdpComparar")
             + faixa(f"""<h2 id="mdpGlossario">{E(R['glossario_h'])}</h2><div class="glossario">{glos}</div>""", "papel", "mdpGlossario")
             + faixa(f"""<div class="secao__cab"><h2 id="mdpLivro">{E(R['livro_h'])}</h2><p>{E(R['livro_sub'])}</p></div>
<ol class="capitulos">{caps}</ol>
<p class="mt-2"><a class="botao" href="{pdf}" target="_blank" rel="noopener">{I_DOC}{E(R['baixar_livro'])}{nova}</a></p>""", "branco", "mdpLivro"))
    page(lang, "mdp.php", "MDP — " + D["titulo"], corpo, secao="mdp", trilha=[("MDP", None)],
         js=("offline/pd-libras.js", "offline/pd-mdp.js"))


LIBRAS_VIDEOS = (("F2C7jCs5cDU", "c"), ("RhBtoLa9acQ", "a"))
LIBRAS_TXT = {
    "pt-br": {"h": "O Modelo em Libras", "sub": "Tradução do Modelo de Desenvolvimento Paradesportivo para a Língua Brasileira de Sinais.",
              "c": "Modelo para deficiência congênita, em Libras", "a": "Modelo para deficiência adquirida, em Libras",
              "yt": "Assistir no YouTube", "play": "Reproduzir vídeo"},
    "en": {"h": "The Model in Libras", "sub": "The Parasport Development Model translated into Brazilian Sign Language (Libras).",
           "c": "Model for congenital disability, in Libras", "a": "Model for acquired disability, in Libras",
           "yt": "Watch on YouTube", "play": "Play video"},
    "es": {"h": "El Modelo en Libras", "sub": "Traducción del Modelo de Desarrollo Paradeportivo a la Lengua Brasileña de Señas (Libras).",
           "c": "Modelo para discapacidad congénita, en Libras", "a": "Modelo para discapacidad adquirida, en Libras",
           "yt": "Ver en YouTube", "play": "Reproducir video"},
}


def bloco_libras(lang):
    L = LIBRAS_TXT[lang]
    vids = "".join(
        f'<figure class="video-libras"><div class="video-libras__quadro">'
        # capa + botão: o player do YouTube (modo sem cookies) só carrega quando a pessoa pede
        f'<a class="video-libras__capa" href="https://www.youtube.com/watch?v={v}" data-yt="{v}" data-titulo="{E(L[t])}" '
        f'target="_blank" rel="noopener"><img src="https://i.ytimg.com/vi/{v}/hqdefault.jpg" alt="" width="480" height="360" loading="lazy">'
        f'<span class="video-libras__play" aria-hidden="true"></span><span class="sr-only">{E(L["play"])}: {E(L[t])}</span></a></div>'
        f'<figcaption>{E(L[t])} · {ext("https://www.youtube.com/watch?v=" + v, E(L["yt"]), lang)}</figcaption></figure>'
        for v, t in LIBRAS_VIDEOS)
    return faixa(f"""<div class="secao__cab"><h2 id="mdpLibras">{E(L['h'])}</h2><p>{E(L['sub'])}</p></div>
<div class="grade grade--2">{vids}</div>""", "branco", "mdpLibras", id_="libras")


def build_congresso(lang):
    U = UI[lang]
    root = "../"
    blocos, nav = "", ""
    audios = {}
    M = MODELO[lang]
    traj_rot = {t["id"]: t["rotulo"].lower() for t in M["trajetorias"]}
    for nb, b in enumerate(PAG[lang]["congresso"]["blocos"]):
        nome = b["titulo"] or U["portugues"]
        idioma_attr = {"pt": "pt-BR", "en": "en", "es": "es", "fr": "fr", "gr": "gn"}.get(b["id"], "")
        lang_attr = f' lang="{idioma_attr}"' if idioma_attr else ""
        nav += f'<li><a class="pilula" href="#{E(b["id"])}"{lang_attr}>{E(nome)}</a></li>'
        figs = ""
        for i, it in enumerate(b["itens"], 1):
            if it["video"]:
                ok = (SITE / "congresso" / it["video"]).exists()
                media = (f'<video src="{E(it["video"])}" controls preload="metadata" aria-label="{E(tpl(U["video"], n=i))}"></video>'
                         if ok else "")
                cap = E(tpl(U["video"], n=i)) + ("" if ok else f'<span class="indisponivel">{E(U["indisp"])}</span>')
                figs += f'<figure class="midia">{media}<figcaption>{cap}</figcaption></figure>'
            else:
                tid = "a" if it["imagem"].endswith("-a.jpg") else "c"
                if it["audio"]:
                    ok = (SITE / "congresso" / it["audio"]).exists()
                    rot_a = f'{tpl(U["audio"], n=i)} — {traj_rot[tid]}'
                    figs += (f'<li class="mi-audio"><span>{E(rot_a)}</span>' +
                             (f'<audio src="{E(it["audio"])}" controls preload="none" aria-label="{E(rot_a)}"></audio>'
                              if ok else f'<span class="indisponivel">{E(U["indisp"])}</span>') + "</li>")
        if b["id"] in ("pt", "en", "es", "fr", "gr"):
            # um único Modelo com botões de idioma; os áudios de cada idioma acompanham o botão
            audios[b["id"]] = f'<ul class="mi-audios lista-limpa">{figs}</ul>' if figs else ""
            nav = nav.replace(f'<li><a class="pilula" href="#{E(b["id"])}"{lang_attr}>{E(nome)}</a></li>', "")
            continue
        figs = f'<div class="midias">{figs}</div>'
        blocos += faixa(f"""<h2 class="titulo-secao" id="h-{E(b['id'])}"{lang_attr}>{E(nome)}</h2>
  {figs}""", "papel" if nb % 2 == 0 else "branco", f"h-{E(b['id'])}", id_=E(b["id"]),
                        extra_cls="faixa--compacta")
    R = MDP[lang]["rot"]
    bloco_modelo = faixa(f"""<h2 class="titulo-secao" id="h-modelo">{E(M["titulo"])}</h2>
  {modelo_svg.componente_idiomas(lang, "mi-ban", root, U["nova_aba"], R["ler_cap"], audios)}""", "papel", "h-modelo", id_="modelo",
                         extra_cls="faixa--compacta")
    nav = f'<li><a class="pilula" href="#modelo">{E(M["titulo"])}</a></li>' + nav
    blocos = bloco_modelo + blocos
    titulo = R["banners_h"]
    voltar = (f'<p class="mt-1"><a class="botao botao--escuro" href="{link("mdp.php", lang, root)}">'
              f'{E(U["modelo_ver"])} {I_SETA}</a></p>')
    atalhos = f"""<nav aria-label="{E(U['ir_para'])}" class="heroi__atalhos"><p class="rotulo">{E(U['ir_para'])}</p>
    <ul class="parceiros">{nav}</ul></nav>"""
    corpo = (heroi(titulo, lead=E(R["banners_t"]) + " " + E(M["titulo"]) + ".", etiqueta="MDP", tema="laranja",
                   extra=voltar + atalhos)
             + blocos)
    page(lang, "congresso/banner.php", titulo + " — MDP", corpo, secao="mdp", js=("offline/pd-libras.js", "offline/pd-modelo.js"),
         trilha=[("MDP", link("mdp.php", lang, root)), (titulo, None)])


def build_producao(lang):
    U = UI[lang]
    lk = LK[lang]
    sfx = "" if lang == "pt-br" else "_" + lang
    secoes = []
    do_modelo = []  # publicações do Modelo de Desenvolvimento Paradesportivo vão para a 1ª seção
    for it in PRODUCAO:
        if "modelo" in it["titulo_pt"].lower():
            do_modelo.append(it)
            continue
        if not secoes or secoes[-1][0] != it["secao_ordem"]:
            secoes.append((it["secao_ordem"], it[f"secao_{lk}"], []))
        secoes[-1][2].append(it)

    # mesma obra em idiomas diferentes vira um cartão só: capa e 1º botão no idioma da página
    por_id = {it["id"]: it for it in PRODUCAO}
    TRADUCOES = {19: {"pt-br": 19, "en": 24, "es": 23}, 20: {"pt-br": 20, "es": 25}, 28: {"pt-br": 28, "en": 29}}
    oculta = {i for g in TRADUCOES.values() for l, i in g.items() if l != "pt-br"}
    NOME_LG = {"pt-br": {"pt-br": "português", "en": "inglês", "es": "espanhol"},
               "en": {"pt-br": "Portuguese", "en": "English", "es": "Spanish"},
               "es": {"pt-br": "portugués", "en": "inglés", "es": "español"}}[lang]
    ABRIR_EM = {"pt-br": "PDF em {l}", "en": "PDF in {l}", "es": "PDF en {l}"}[lang]

    def cartao_traduzido(it, com_secao):
        g = TRADUCOES[it["id"]]
        ordem = [lang] + [l for l in ("pt-br", "en", "es") if l != lang]
        ordem = [l for l in ordem if l in g]
        prin = por_id[g[ordem[0]]]
        titulo, alt = prin["titulo_pt"], prin[f"alt_{lk}"]
        acoes = ""
        for n, l in enumerate(ordem):
            arq = por_id[g[l]]["link_direto"]
            if not (SITE / "producao" / arq).exists():
                continue
            hl = {"pt-br": "pt-BR", "en": "en", "es": "es"}[l]
            acoes += (f'<a class="botao botao--mini {"botao--azul" if n == 0 else ""}" href="{E(arq)}" hreflang="{hl}" target="_blank" rel="noopener">'
                      f'{I_DOC}{E(ABRIR_EM.format(l=NOME_LG[l]))}<span class="sr-only"> — {E(por_id[g[l]]["titulo_pt"])} {E(U["nova_aba"])}</span></a>')
        sec = f'<span><span class="pilula">{E(it[f"secao_{lk}"])}</span></span>' if com_secao else ""
        return f"""<li class="obra">
  <div class="obra__capa">{img(capa_web(prin["imagem"]), alt, '../', extra=' loading="lazy"')}</div>
  <div class="obra__corpo">{sec}<h3 lang="{ {"pt-br": "pt-BR", "en": "en", "es": "es"}[ordem[0]] }">{E(titulo)}</h3><div class="obra__acoes">{acoes}</div></div>
</li>"""

    def cartoes(itens, com_secao=False):
        cards = ""
        for it in itens:
            if it["id"] in oculta:
                continue
            if it["id"] in TRADUCOES:
                cards += cartao_traduzido(it, com_secao)
                continue
            capa = it.get("imagem" + sfx) or it["imagem"]
            titulo, alt = it[f"titulo_{lk}"], it[f"alt_{lk}"]
            acoes = ""
            fmts = [("pdf", U["f_pdf"], I_DOC, "botao--azul"), ("epub", U["f_epub"], I_LIVRO, ""),
                    ("mp3", U["f_mp3"], I_FONE, "")]
            tem = False
            for k, rot, ic, cls in fmts:
                arq = it.get(k + sfx) or ""
                if not arq:
                    continue
                tem = True
                if (SITE / "producao" / arq).exists():
                    acoes += (f'<a class="botao botao--mini {cls}" href="{E(arq)}" target="_blank" rel="noopener">{ic}{E(rot)}'
                              f'<span class="sr-only"> — {E(titulo)} {E(U["nova_aba"])}</span></a>')
            if not tem:
                arq = it.get("link_direto" + sfx) or it["link_direto"]
                if arq and (SITE / "producao" / arq).exists():
                    acoes += (f'<a class="botao botao--mini botao--azul" href="{E(arq)}" target="_blank" rel="noopener">{I_DOC}{E(U["f_link"])}'
                              f'<span class="sr-only"> — {E(titulo)} {E(U["nova_aba"])}</span></a>')
                elif arq.startswith("http"):
                    acoes += ext(arq, E(U["acessar"]), lang, "botao botao--mini botao--azul")
            if not acoes:
                acoes = f'<span class="indisponivel">{E(U["indisp"])}</span>'
            sec = f'<span><span class="pilula">{E(it[f"secao_{lk}"])}</span></span>' if com_secao else ""
            cards += f"""<li class="obra">
  <div class="obra__capa">{img(capa_web(capa), alt, '../', extra=' loading="lazy"')}</div>
  <div class="obra__corpo">{sec}<h3>{E(titulo)}</h3><div class="obra__acoes">{acoes}</div></div>
</li>"""
        return cards

    M = MODELO[lang]
    bc = {"pt-br": "pt", "en": "en", "es": "es"}[lang]
    t0 = M["trajetorias"][0]
    sec_modelo = faixa(f"""<div class="modelo modelo--interativo">
  <div class="modelo__texto">
    <h2 id="secModelo">{E(M['titulo'])}</h2>
    <p class="lead">{E(M['resumo'])}</p>
    <p class="texto-cinza">{E(U['modelo_extra'])}</p>
    <div class="botoes mt-1"><a class="botao botao--escuro" href="{link('mdp.php', lang, '../')}">{E(U['modelo_ver'])} {I_SETA}</a></div>
  </div>
  {modelo_svg.componente_idiomas(lang, "mi-producao", "../", U["nova_aba"], MDP[lang]["rot"]["ler_cap"])}
</div>
<h3 class="titulo-secao mt-2" style="font-size:1.5rem">{E(U['modelo_pub'])} <span class="qtd">{len(do_modelo)} {E(U['itens'])}</span></h3>
<ul class="grade lista-limpa">{cartoes(do_modelo, True)}</ul>""", "laranja", "secModelo", id_="modelo")
    html_sec = ""
    atalhos = f'<li><a class="pilula pilula--laranja" href="#modelo">{E(M["titulo"])}</a></li>'
    for n, (ordem, nome, itens) in enumerate(secoes):
        destaque = " pilula--laranja" if ordem == 1 else ""  # Manuais em destaque, como o Modelo
        atalhos += f'<li><a class="pilula{destaque}" href="#sec{ordem}">{E(nome)}</a></li>'
        html_sec += faixa(f"""<h2 class="titulo-secao" id="sec{ordem}">{E(nome)} <span class="qtd">{sum(1 for i in itens if i["id"] not in oculta)} {E(U['itens'])}</span></h2>
  <ul class="grade lista-limpa">{cartoes(itens)}</ul>""", "branco" if n % 2 == 0 else "papel", f"sec{ordem}")
    nav = (f'<nav class="heroi__atalhos" aria-label="{E(U["atalhos"])}"><p class="rotulo">{E(U["atalhos"])}</p>'
           f'<ul class="parceiros">{atalhos}</ul></nav>')
    corpo = heroi(U["nav"]["producao"], lead=E(U["producao_lead"]), etiqueta=U["site"], extra=nav, ilustra="producao") + sec_modelo + html_sec
    page(lang, "producao/", U["nav"]["producao"], corpo, secao="producao", trilha=[(U["nav"]["producao"], None)],
         js=("offline/pd-libras.js", "offline/pd-modelo.js"))


# ------------------------------------------------------------------ repositório
# textos da navegação no estilo PubMed / Scopus (busca por campo, filtros com contagem, citar, exportar, perfil)
REPO2 = {
    "pt-br": {
        "busca_h": "Buscar no repositório", "campo": "Buscar em", "c_todos": "Todos os campos", "c_titulo": "Título",
        "c_autor": "Autor", "c_chave": "Palavra-chave", "c_fonte": "Fonte (revista, evento, editora)",
        "avancada": "Busca avançada", "av_ajuda": "Combine termos em campos diferentes. As linhas são aplicadas em ordem, de cima para baixo.",
        "av_add": "Adicionar linha", "av_rem": "Remover linha {n}", "av_op": "Operador da linha {n}", "av_campo": "Campo da linha {n}",
        "av_termo": "Termo da linha {n}", "op_e": "E", "op_ou": "OU", "op_nao": "NÃO", "av_limpar": "Limpar",
        "av_chip": "Busca avançada", "historico": "Histórico de buscas", "hist_vazio": "Nenhuma busca ainda neste navegador.",
        "hist_limpar": "Limpar histórico", "hist_nota": "Fica salvo só neste navegador.", "hist_res": "{n} resultados",
        "filtros_h": "Filtrar resultados", "filtros_btn": "Filtros", "f_ano": "Ano de publicação", "de": "De", "ate": "Até",
        "aplicar": "Aplicar", "f_texto": "Texto disponível", "com_pdf": "Com PDF", "f_tipo": "Tipo de trabalho",
        "f_autor": "Autor", "f_chave": "Palavra-chave", "f_fonte": "Fonte", "f_modalidade": "Modalidade esportiva", "f_deficiencia": "Deficiência", "mais": "Mostrar mais", "menos": "Mostrar menos", "fb_rot": "Pesquisar em {f}", "fb_ph": "Digite para filtrar", "fb_nada": "Nenhum item encontrado.", "fb_mostrando": "Mostrando {m} de {n}. Continue digitando para refinar.", "fb_achados": "{n} itens encontrados em {f}",
        "ordenar": "Ordenar por", "o_rel": "Relevância", "o_recente": "Mais recentes", "o_antigo": "Mais antigos",
        "o_titulo": "Título (A–Z)", "o_autor": "Primeiro autor (A–Z)", "por_pag": "Por página",
        "sel_pagina": "Selecionar todos desta página", "sel_n": "{n} selecionados", "sel_1": "1 selecionado", "sel_0": "Nenhum selecionado",
        "sel_limpar": "Limpar seleção", "citar_sel": "Citar selecionados", "exp_sel": "Exportar selecionados",
        "exp_todos": "Exportar todos os resultados", "formato": "Formato", "selecionar": "Selecionar",
        "analisar": "Analisar resultados", "an_ano": "Por ano", "an_tipo": "Por tipo", "an_autor": "Autores com mais trabalhos",
        "an_fonte": "Fontes com mais trabalhos", "an_nota": "Calculado sobre os {n} resultados da busca atual. Clique numa barra para filtrar.",
        "citar": "Citar", "citar_h": "Citar trabalho", "citar_h_n": "Citar {n} trabalhos", "copiar": "Copiar", "copiado": "Copiado",
        "fechar": "Fechar", "baixar": "Baixar", "copiar_link": "Copiar link", "link_copiado": "Link copiado",
        "semelhantes": "Trabalhos semelhantes", "sem_ajuda": "Com palavras-chave em comum.", "mais_autores": "Mais destes autores",
        "res_ant": "Resultado anterior", "res_prox": "Próximo resultado", "res_voltar": "Voltar aos resultados",
        "res_pos": "Resultado {i} de {n}", "acoes": "Ações", "exportar_ref": "Exportar referência",
        "perfil": "Perfil do autor", "p_trab": "trabalhos", "p_periodo": "período", "p_coaut": "coautores",
        "p_anos": "Trabalhos por ano", "p_tipos": "Tipos de trabalho", "p_coautores": "Coautores frequentes",
        "p_chaves": "Palavras-chave principais", "p_lista": "Trabalhos mais recentes", "p_ver_todos": "Ver todos os trabalhos na busca",
        "p_naoenc": "Autor não encontrado.", "ver_perfil": "ver perfil", "letra_chip": "Título começa com",
        "sem_data_chip": "Sem data", "resultados_h": "Resultados", "voltar_galeria": "Galeria de autores",
        "dados_nota": "Referências geradas a partir dos dados do repositório. Confira antes de usar.",
    },
    "en": {
        "busca_h": "Search the repository", "campo": "Search in", "c_todos": "All fields", "c_titulo": "Title",
        "c_autor": "Author", "c_chave": "Keyword", "c_fonte": "Source (journal, event, publisher)",
        "avancada": "Advanced search", "av_ajuda": "Combine terms in different fields. Rows are applied in order, from top to bottom.",
        "av_add": "Add row", "av_rem": "Remove row {n}", "av_op": "Operator for row {n}", "av_campo": "Field for row {n}",
        "av_termo": "Term for row {n}", "op_e": "AND", "op_ou": "OR", "op_nao": "NOT", "av_limpar": "Clear",
        "av_chip": "Advanced search", "historico": "Search history", "hist_vazio": "No searches yet in this browser.",
        "hist_limpar": "Clear history", "hist_nota": "Saved only in this browser.", "hist_res": "{n} results",
        "filtros_h": "Filter results", "filtros_btn": "Filters", "f_ano": "Publication year", "de": "From", "ate": "To",
        "aplicar": "Apply", "f_texto": "Text availability", "com_pdf": "With PDF", "f_tipo": "Type of work",
        "f_autor": "Author", "f_chave": "Keyword", "f_fonte": "Source", "f_modalidade": "Sport", "f_deficiencia": "Impairment", "mais": "Show more", "menos": "Show less", "fb_rot": "Search in {f}", "fb_ph": "Type to filter", "fb_nada": "No items found.", "fb_mostrando": "Showing {m} of {n}. Keep typing to narrow down.", "fb_achados": "{n} items found in {f}",
        "ordenar": "Sort by", "o_rel": "Relevance", "o_recente": "Newest", "o_antigo": "Oldest",
        "o_titulo": "Title (A–Z)", "o_autor": "First author (A–Z)", "por_pag": "Per page",
        "sel_pagina": "Select all on this page", "sel_n": "{n} selected", "sel_1": "1 selected", "sel_0": "None selected",
        "sel_limpar": "Clear selection", "citar_sel": "Cite selected", "exp_sel": "Export selected",
        "exp_todos": "Export all results", "formato": "Format", "selecionar": "Select",
        "analisar": "Analyze results", "an_ano": "By year", "an_tipo": "By type", "an_autor": "Authors with most works",
        "an_fonte": "Sources with most works", "an_nota": "Calculated on the {n} results of the current search. Click a bar to filter.",
        "citar": "Cite", "citar_h": "Cite work", "citar_h_n": "Cite {n} works", "copiar": "Copy", "copiado": "Copied",
        "fechar": "Close", "baixar": "Download", "copiar_link": "Copy link", "link_copiado": "Link copied",
        "semelhantes": "Similar works", "sem_ajuda": "Sharing keywords.", "mais_autores": "More by these authors",
        "res_ant": "Previous result", "res_prox": "Next result", "res_voltar": "Back to results",
        "res_pos": "Result {i} of {n}", "acoes": "Actions", "exportar_ref": "Export reference",
        "perfil": "Author profile", "p_trab": "works", "p_periodo": "period", "p_coaut": "co-authors",
        "p_anos": "Works per year", "p_tipos": "Types of work", "p_coautores": "Frequent co-authors",
        "p_chaves": "Main keywords", "p_lista": "Most recent works", "p_ver_todos": "See all works in search",
        "p_naoenc": "Author not found.", "ver_perfil": "see profile", "letra_chip": "Title starts with",
        "sem_data_chip": "No date", "resultados_h": "Results", "voltar_galeria": "Author gallery",
        "dados_nota": "References generated from the repository data. Check them before use.",
    },
    "es": {
        "busca_h": "Buscar en el repositorio", "campo": "Buscar en", "c_todos": "Todos los campos", "c_titulo": "Título",
        "c_autor": "Autor", "c_chave": "Palabra clave", "c_fonte": "Fuente (revista, evento, editorial)",
        "avancada": "Búsqueda avanzada", "av_ajuda": "Combine términos en campos distintos. Las filas se aplican en orden, de arriba abajo.",
        "av_add": "Añadir fila", "av_rem": "Quitar fila {n}", "av_op": "Operador de la fila {n}", "av_campo": "Campo de la fila {n}",
        "av_termo": "Término de la fila {n}", "op_e": "Y", "op_ou": "O", "op_nao": "NO", "av_limpar": "Limpiar",
        "av_chip": "Búsqueda avanzada", "historico": "Historial de búsquedas", "hist_vazio": "Aún no hay búsquedas en este navegador.",
        "hist_limpar": "Borrar historial", "hist_nota": "Se guarda solo en este navegador.", "hist_res": "{n} resultados",
        "filtros_h": "Filtrar resultados", "filtros_btn": "Filtros", "f_ano": "Año de publicación", "de": "Desde", "ate": "Hasta",
        "aplicar": "Aplicar", "f_texto": "Texto disponible", "com_pdf": "Con PDF", "f_tipo": "Tipo de trabajo",
        "f_autor": "Autor", "f_chave": "Palabra clave", "f_fonte": "Fuente", "f_modalidade": "Modalidad deportiva", "f_deficiencia": "Discapacidad", "mais": "Mostrar más", "menos": "Mostrar menos", "fb_rot": "Buscar en {f}", "fb_ph": "Escriba para filtrar", "fb_nada": "No se encontraron elementos.", "fb_mostrando": "Mostrando {m} de {n}. Siga escribiendo para afinar.", "fb_achados": "{n} elementos encontrados en {f}",
        "ordenar": "Ordenar por", "o_rel": "Relevancia", "o_recente": "Más recientes", "o_antigo": "Más antiguos",
        "o_titulo": "Título (A–Z)", "o_autor": "Primer autor (A–Z)", "por_pag": "Por página",
        "sel_pagina": "Seleccionar todos en esta página", "sel_n": "{n} seleccionados", "sel_1": "1 seleccionado", "sel_0": "Ninguno seleccionado",
        "sel_limpar": "Quitar selección", "citar_sel": "Citar seleccionados", "exp_sel": "Exportar seleccionados",
        "exp_todos": "Exportar todos los resultados", "formato": "Formato", "selecionar": "Seleccionar",
        "analisar": "Analizar resultados", "an_ano": "Por año", "an_tipo": "Por tipo", "an_autor": "Autores con más trabajos",
        "an_fonte": "Fuentes con más trabajos", "an_nota": "Calculado sobre los {n} resultados de la búsqueda actual. Haga clic en una barra para filtrar.",
        "citar": "Citar", "citar_h": "Citar trabajo", "citar_h_n": "Citar {n} trabajos", "copiar": "Copiar", "copiado": "Copiado",
        "fechar": "Cerrar", "baixar": "Descargar", "copiar_link": "Copiar enlace", "link_copiado": "Enlace copiado",
        "semelhantes": "Trabajos similares", "sem_ajuda": "Con palabras clave en común.", "mais_autores": "Más de estos autores",
        "res_ant": "Resultado anterior", "res_prox": "Resultado siguiente", "res_voltar": "Volver a los resultados",
        "res_pos": "Resultado {i} de {n}", "acoes": "Acciones", "exportar_ref": "Exportar referencia",
        "perfil": "Perfil del autor", "p_trab": "trabajos", "p_periodo": "período", "p_coaut": "coautores",
        "p_anos": "Trabajos por año", "p_tipos": "Tipos de trabajo", "p_coautores": "Coautores frecuentes",
        "p_chaves": "Palabras clave principales", "p_lista": "Trabajos más recientes", "p_ver_todos": "Ver todos los trabajos en la búsqueda",
        "p_naoenc": "Autor no encontrado.", "ver_perfil": "ver perfil", "letra_chip": "El título empieza por",
        "sem_data_chip": "Sin fecha", "resultados_h": "Resultados", "voltar_galeria": "Galería de autores",
        "dados_nota": "Referencias generadas a partir de los datos del repositorio. Revíselas antes de usarlas.",
    },
}


def form_busca(lang, action, U, R, id_sufixo="", grande=False, valor=""):
    """Caixa de busca com escolha de campo (estilo Scopus)."""
    campos = [("", R["c_todos"]), ("titulo", R["c_titulo"]), ("autor", R["c_autor"]), ("chave", R["c_chave"]), ("fonte", R["c_fonte"])]
    opts = "".join(f'<option value="{v}">{E(t)}</option>' for v, t in campos)
    g = " busca--grande" if grande else ""
    return f"""<form class="form-busca" id="formBusca{id_sufixo}" action="{action}" role="search">
  <div class="busca-campos{g}">
    <div class="busca-campos__campo"><label class="rotulo" for="campo{id_sufixo}">{E(R['campo'])}</label>
      <select id="campo{id_sufixo}" name="campo">{opts}</select></div>
    <div class="busca-campos__termo"><label class="rotulo" for="q{id_sufixo}">{E(U['buscar'])}</label>
      <input id="q{id_sufixo}" name="q" type="search" placeholder="{E(U['buscar_ph'])}" autocomplete="off" value="{E(valor)}"></div>
    <button class="botao botao--azul" type="submit">{I_LUPA}{E(U['buscar'])}</button>
  </div>
</form>"""


def ui_repo(lang):
    U = UI[lang]
    rot = {k: v.rstrip(": ").strip() for k, v in I18N[lang]["trabalho_rotulos"].items()}
    base = {
        "locale": HTML_LANG[lang], "lang": lang, "site": U["site"],
        "pt-br": {
            "n_trab": "{n} trabalhos encontrados", "um_trab": "1 trabalho encontrado", "mostrando": "mostrando {a}–{b}",
            "nenhum": "Nenhum trabalho encontrado com esses filtros.", "anterior": "Anterior", "proxima": "Próxima",
            "pagina": "Página {n}", "remover": "remover filtro", "filtros_ativos": "Filtros ativos:",
            "limpar": "Limpar filtros", "autor": "Autor", "chave": "Palavra-chave", "letra": "Letra", "busca": "Busca",
            "tipo": "Tipo", "ano": "Ano", "n_aut": "{n} autores", "um_aut": "1 autor", "nenhum_aut": "Nenhum autor encontrado.",
            "n_ch": "{n} palavras-chave", "um_ch": "1 palavra-chave", "nenhum_ch": "Nenhuma palavra-chave encontrada.",
            "abrir_pdf": "Abrir PDF", "pdf_nota": "O arquivo está no site original paradesporto.unifesp.br.",
            "pdf_local": "Arquivo disponível nesta cópia.", "acessar_url": "Acessar link", "voltar": "Voltar à lista",
            "nao_encontrado": "Trabalho não encontrado", "nao_encontrado_t": "Não existe trabalho com o código {ct}.",
            "rot_tipo": "Tipo de trabalho", "rot_chaves": "Palavras-chave", "et_al": "et al.",
            "trab_1": "trabalho", "trab_n": "trabalhos", "sem_titulo": "(sem título, registro nº {id})"},
        "en": {
            "n_trab": "{n} works found", "um_trab": "1 work found", "mostrando": "showing {a}–{b}",
            "nenhum": "No works found with these filters.", "anterior": "Previous", "proxima": "Next",
            "pagina": "Page {n}", "remover": "remove filter", "filtros_ativos": "Active filters:",
            "limpar": "Clear filters", "autor": "Author", "chave": "Keyword", "letra": "Letter", "busca": "Search",
            "tipo": "Type", "ano": "Year", "n_aut": "{n} authors", "um_aut": "1 author", "nenhum_aut": "No authors found.",
            "n_ch": "{n} keywords", "um_ch": "1 keyword", "nenhum_ch": "No keywords found.",
            "abrir_pdf": "Open PDF", "pdf_nota": "The file is on the original site paradesporto.unifesp.br.",
            "pdf_local": "File available in this copy.", "acessar_url": "Open link", "voltar": "Back to the list",
            "nao_encontrado": "Work not found", "nao_encontrado_t": "There is no work with code {ct}.",
            "rot_tipo": "Type of work", "rot_chaves": "Keywords", "et_al": "et al.",
            "trab_1": "work", "trab_n": "works", "sem_titulo": "(untitled, record no. {id})"},
        "es": {
            "n_trab": "{n} trabajos encontrados", "um_trab": "1 trabajo encontrado", "mostrando": "mostrando {a}–{b}",
            "nenhum": "No se encontraron trabajos con esos filtros.", "anterior": "Anterior", "proxima": "Siguiente",
            "pagina": "Página {n}", "remover": "quitar filtro", "filtros_ativos": "Filtros activos:",
            "limpar": "Limpiar filtros", "autor": "Autor", "chave": "Palabra clave", "letra": "Letra", "busca": "Búsqueda",
            "tipo": "Tipo", "ano": "Año", "n_aut": "{n} autores", "um_aut": "1 autor", "nenhum_aut": "No se encontraron autores.",
            "n_ch": "{n} palabras clave", "um_ch": "1 palabra clave", "nenhum_ch": "No se encontraron palabras clave.",
            "abrir_pdf": "Abrir PDF", "pdf_nota": "El archivo está en el sitio original paradesporto.unifesp.br.",
            "pdf_local": "Archivo disponible en esta copia.", "acessar_url": "Abrir enlace", "voltar": "Volver a la lista",
            "nao_encontrado": "Trabajo no encontrado", "nao_encontrado_t": "No existe ningún trabajo con el código {ct}.",
            "rot_tipo": "Tipo de trabajo", "rot_chaves": "Palabras clave", "et_al": "et al.",
            "trab_1": "trabajo", "trab_n": "trabajos", "sem_titulo": "(sin título, registro n.º {id})"},
    }
    d = dict(base[lang])
    d.update(REPO2[lang])
    d.update({"pt-br": {"carregando": "Carregando os dados do repositório…",
                        "erro_dados": "Não foi possível carregar os dados do repositório. Atualize a página ou tente mais tarde."},
              "en": {"carregando": "Loading the repository data…",
                     "erro_dados": "The repository data could not be loaded. Reload the page or try again later."},
              "es": {"carregando": "Cargando los datos del repositorio…",
                     "erro_dados": "No fue posible cargar los datos del repositorio. Actualice la página o inténtelo más tarde."}}[lang])
    mods = sorted(MODALIDADES, key=lambda m: unicodedata.normalize("NFKD", m[lang]).encode("ascii", "ignore").decode().lower())
    d["modalidades"] = [[m["id"], m[lang], m["palavras_chave"], m["titulo"]] for m in mods]
    d["deficiencias"] = [[m["id"], m[lang], m["palavras_chave"], m["titulo"]] for m in DEFICIENCIAS]
    d.update({"locale": HTML_LANG[lang], "lang": lang, "site": U["site"], "rotulos": rot,
              "nova_aba": U["nova_aba"], "ate1999": U["ate1999"], "sem_data": U["sem_data"]})
    return d


PAINEL_TXT = {
    "pt-br": {"painel_h": "Painel do repositório", "painel_card": "Indicadores e gráficos interativos: clique para cruzar os dados.",
              "abrir": "Abrir o painel interativo",
              "lead": "Explore o acervo como num painel: clique numa coluna para filtrar todos os gráficos ao mesmo tempo. Clique de novo para desfazer.",
              "filtros": "Filtros ativos", "sem_filtro": "Nenhum filtro: mostrando todo o acervo.", "limpar": "Limpar seleção",
              "ver_busca": "Ver estes trabalhos na busca", "remover": "remover filtro",
              "resumo_n": "{n} trabalhos na seleção.", "resumo_1": "1 trabalho na seleção.",
              "k_trab": "Trabalhos", "k_trab_s": "na seleção", "k_pdf": "Com PDF", "k_pdf_s": "{n} com texto completo",
              "k_aut": "Autores", "k_aut_s": "diferentes", "k_mod": "Modalidades", "k_mod_s": "esportivas citadas",
              "k_per": "Período", "k_per_s": "das publicações",
              "g_ano": "Evolução por ano", "g_ano_s": "Clique num ano para filtrar.",
              "g_mod": "Modalidades esportivas", "g_mod_s": "As 20 com mais trabalhos.",
              "g_def": "Tipo de deficiência", "g_def_s": "Pelas palavras-chave e títulos.",
              "g_tipo": "Tipo de trabalho", "g_tipo_s": "Artigos, resumos, teses…",
              "g_pdf": "Texto completo", "g_pdf_s": "Trabalhos com PDF disponível.",
              "g_chave": "Palavras-chave mais frequentes", "g_chave_s": "As 15 mais usadas.",
              "com_pdf": "Com PDF", "sem_pdf": "Sem PDF", "rosca_alt": "{p}% dos trabalhos da seleção têm PDF.",
              "ver_tabela": "Ver como tabela", "item": "Item", "qtd": "Trabalhos", "vazio": "Nenhum trabalho com estes filtros.",
              "ate1999": "Até 1999", "f_ano": "Ano", "f_tipo": "Tipo", "f_mod": "Modalidade", "f_def": "Deficiência", "f_chave": "Palavra-chave",
              "nota": "Modalidade e tipo de deficiência são identificados automaticamente pelas palavras-chave e pelo título; um trabalho pode estar em mais de um grupo.",
              "noscript": "O painel precisa de JavaScript. Use a busca do repositório."},
    "en": {"painel_h": "Repository dashboard", "painel_card": "Indicators and interactive charts: click to cross-filter the data.",
           "abrir": "Open the interactive dashboard",
           "lead": "Explore the collection like a dashboard: click a column to filter every chart at once. Click again to undo.",
           "filtros": "Active filters", "sem_filtro": "No filters: showing the whole collection.", "limpar": "Clear selection",
           "ver_busca": "See these works in the search", "remover": "remove filter",
           "resumo_n": "{n} works in the selection.", "resumo_1": "1 work in the selection.",
           "k_trab": "Works", "k_trab_s": "in the selection", "k_pdf": "With PDF", "k_pdf_s": "{n} with full text",
           "k_aut": "Authors", "k_aut_s": "distinct", "k_mod": "Sports", "k_mod_s": "mentioned",
           "k_per": "Period", "k_per_s": "of the publications",
           "g_ano": "Evolution by year", "g_ano_s": "Click a year to filter.",
           "g_mod": "Sports", "g_mod_s": "The 20 with the most works.",
           "g_def": "Type of impairment", "g_def_s": "From keywords and titles.",
           "g_tipo": "Type of work", "g_tipo_s": "Articles, abstracts, theses…",
           "g_pdf": "Full text", "g_pdf_s": "Works with an available PDF.",
           "g_chave": "Most frequent keywords", "g_chave_s": "The 15 most used.",
           "com_pdf": "With PDF", "sem_pdf": "Without PDF", "rosca_alt": "{p}% of the selected works have a PDF.",
           "ver_tabela": "View as table", "item": "Item", "qtd": "Works", "vazio": "No works with these filters.",
           "ate1999": "Up to 1999", "f_ano": "Year", "f_tipo": "Type", "f_mod": "Sport", "f_def": "Impairment", "f_chave": "Keyword",
           "nota": "Sport and type of impairment are identified automatically from keywords and titles; a work may be in more than one group.",
           "noscript": "The dashboard needs JavaScript. Use the repository search."},
    "es": {"painel_h": "Panel del repositorio", "painel_card": "Indicadores y gráficos interactivos: haga clic para cruzar los datos.",
           "abrir": "Abrir el panel interactivo",
           "lead": "Explore el acervo como en un panel: haga clic en una columna para filtrar todos los gráficos a la vez. Haga clic de nuevo para deshacer.",
           "filtros": "Filtros activos", "sem_filtro": "Sin filtros: se muestra todo el acervo.", "limpar": "Limpiar selección",
           "ver_busca": "Ver estos trabajos en la búsqueda", "remover": "quitar filtro",
           "resumo_n": "{n} trabajos en la selección.", "resumo_1": "1 trabajo en la selección.",
           "k_trab": "Trabajos", "k_trab_s": "en la selección", "k_pdf": "Con PDF", "k_pdf_s": "{n} con texto completo",
           "k_aut": "Autores", "k_aut_s": "distintos", "k_mod": "Modalidades", "k_mod_s": "deportivas citadas",
           "k_per": "Período", "k_per_s": "de las publicaciones",
           "g_ano": "Evolución por año", "g_ano_s": "Haga clic en un año para filtrar.",
           "g_mod": "Modalidades deportivas", "g_mod_s": "Las 20 con más trabajos.",
           "g_def": "Tipo de discapacidad", "g_def_s": "Por palabras clave y títulos.",
           "g_tipo": "Tipo de trabajo", "g_tipo_s": "Artículos, resúmenes, tesis…",
           "g_pdf": "Texto completo", "g_pdf_s": "Trabajos con PDF disponible.",
           "g_chave": "Palabras clave más frecuentes", "g_chave_s": "Las 15 más usadas.",
           "com_pdf": "Con PDF", "sem_pdf": "Sin PDF", "rosca_alt": "El {p}% de los trabajos seleccionados tiene PDF.",
           "ver_tabela": "Ver como tabla", "item": "Ítem", "qtd": "Trabajos", "vazio": "Ningún trabajo con estos filtros.",
           "ate1999": "Hasta 1999", "f_ano": "Año", "f_tipo": "Tipo", "f_mod": "Modalidad", "f_def": "Discapacidad", "f_chave": "Palabra clave",
           "nota": "La modalidad y el tipo de discapacidad se identifican automáticamente por las palabras clave y el título; un trabajo puede estar en más de un grupo.",
           "noscript": "El panel necesita JavaScript. Use la búsqueda del repositorio."},
}


def build_painel(lang):
    """Painel interativo do repositório (estilo Power BI): frontend/src/js/pd-painel.js desenha tudo."""
    U = UI[lang]
    T = PAINEL_TXT[lang]
    root = "../"
    js_ui = ui_repo(lang)
    js_ui["painel"] = T
    js_ui["alvo"] = "pd-painel.js"
    rtr = [(U["nav"]["repositorio"], link("repositorio/", lang, root))]
    corpo = (heroi(T["painel_h"], lead=E(T["lead"]), etiqueta=U["nav"]["repositorio"], ilustra="numeros")
             + faixa(f"""<noscript><p class="aviso-dados">{E(T['noscript'])}</p></noscript>
<div class="painel" id="painel" hidden>
  <div class="numeros painel__kpis" id="pKpis"></div>
  <section class="painel__barra" aria-labelledby="hFiltrosP">
    <h2 id="hFiltrosP" class="painel__h">{E(T['filtros'])}</h2>
    <div class="painel__chips" id="pChips"></div>
    <div class="painel__acoes">
      <button type="button" class="botao botao--mini" id="pLimpar" hidden>{E(T['limpar'])}</button>
      <a class="botao botao--mini botao--azul" id="pBusca" href="{link('titulo.php', lang)}">{I_LUPA}{E(T['ver_busca'])}</a>
    </div>
    <p class="sr-only" id="pResumo" role="status" aria-live="polite"></p>
  </section>
  <div class="painel__grade" id="pGraficos"></div>
  <p class="texto-cinza mt-1" style="font-size:.9375rem">{E(T['nota'])}</p>
</div>""", "papel", "hFiltrosP", tag="div"))
    page(lang, "repositorio/painel.php", T["painel_h"], corpo, secao="repositorio",
         trilha=rtr + [(T["painel_h"], None)], js=("offline/pd-dados.js",), ui_js=js_ui)


def colunas_html(serie, U, lang, curto=False, verticais=False):
    """Gráfico de colunas verticais (padrão do repositório). serie = [(rótulo, href, valor)]; colunas largas, todas em azul."""
    vmax = max([v for _, _, v in serie] or [1]) or 1
    cols = ""
    for rot, href, v in serie:
        h = round(170 * v / vmax) if v else 0
        cols += (f'<li><a href="{href}" aria-label="{E(rot)}: {fmt(v, lang)} {E(U["trab_n"] if v != 1 else U["trab_1"])}">'
                 f'<span class="colunas__valor" aria-hidden="true">{fmt(v, lang)}</span>'
                 f'<span class="colunas__barra" style="height:{h}px" aria-hidden="true"></span>'
                 f'<span class="colunas__ano" aria-hidden="true" title="{E(rot)}">{E(rot)}</span></a></li>')
    mod = ("" if curto else " colunas--longas") + (" colunas--verticais" if verticais else "")
    return f'<div class="colunas-wrap"><ul class="colunas colunas--cheias{mod}">{cols}</ul></div>'


def modalidades_contagem():
    """Trabalhos por modalidade (mesma regra do filtro em pd-repositorio.js: palavra-chave OU termo no título)."""
    def norm(t):
        return unicodedata.normalize("NFD", t or "").encode("ascii", "ignore").decode().upper()
    regras = []
    for m in MODALIDADES:
        rx = re.compile(r"(^|[^A-Z0-9])(" + "|".join(re.escape(t) for t in m["titulo"]) + r")($|[^A-Z0-9])") if m["titulo"] else None
        regras.append((m["id"], set(int(k) for k in m["palavras_chave"]), rx))
    ct = {m["id"]: 0 for m in MODALIDADES}
    for w in TRAB:
        t = norm(w.get("titulo"))
        ks = set(int(k) for k in (w.get("palavras_chave_ids") or []))
        for mid, chaves, rx in regras:
            if (ks & chaves) or (rx and rx.search(t)):
                ct[mid] += 1
    return ct


def letras_html(pagina, lang, U):
    todas = f'<li><a href="{link(pagina, lang)}" data-l="">{E(U["todas"])}</a></li>'
    ls = "".join(f'<li><a href="{link(pagina, lang)}?l={c}" data-l="{c}">{c}</a></li>' for c in LETRAS)
    return (f'<div><span class="rotulo" id="lblLetra">{E(U["letra"])}</span>'
            f'<ul class="letras" aria-labelledby="lblLetra">{todas}{ls}</ul></div>')


def anos_contagem():
    c = Counter()
    for w in TRAB:
        y = str(w.get("ano") or "")
        c[y] += 1
    return c


def build_repositorio(lang):
    U = UI[lang]
    lk = LK[lang]
    root = "../"
    rtr = [(U["nav"]["repositorio"], link("repositorio/", lang, root))]
    js_ui = ui_repo(lang)

    # ---------- índice do repositório
    tipos_ct = Counter(str(w["tipo_id"]) for w in TRAB if w["tipo_id"])
    n_pdf = sum(1 for w in TRAB if w.get("arquivo"))
    nums = "".join([
        numero(U["k_trab"], len(TRAB), U["k_trab_s"], "laranja", lang),
        numero(U["k_aut"], len(AUTORES), U["k_aut_s"], "azul", lang),
        numero(U["k_ch"], len(PALAVRAS), U["k_ch_s"], "verde", lang),
        numero(U["k_tipos"], len(TIPOS), U["k_tipos_s"], "azul", lang),
        numero(U["k_pdf"], n_pdf, U["k_pdf_s"], "tinta", lang),
    ])
    navs = [("titulo.php", "r_titulo", "rd_titulo", "azul", "img/home/paradesporto.png"),
            ("autor.php", "r_autor", "rd_autor", "azul", ""),
            ("palavra-chave.php", "r_chave", "rd_chave", "verde", ""),
            ("tipos-de-trabalhos.php", "r_tipo", "rd_tipo", "verde", ""),
            ("painel.php", "painel_h", "painel_card", "laranja", "")]
    cards = ""
    for href, tk, dk, cor, _ in navs:
        cards += f"""<li><a class="destino destino--{cor}" href="{link(href, lang)}">
  <span class="destino__corpo"><span class="titulo" style="font-size:1.625rem;margin:0">{E(REPO2[lang]["busca_h"] if href == "titulo.php" else (PAINEL_TXT[lang][tk] if href == "painel.php" else U[tk]))}</span>
  <p>{E(REPO2[lang]["filtros_h"] + " · " + REPO2[lang]["citar"] + " · " + REPO2[lang]["exp_todos"].split()[0] if href == "titulo.php" else (PAINEL_TXT[lang][dk] if href == "painel.php" else U[dk]))}</p><span class="destino__seta">{E(U['acessar'])} {I_SETA}</span></span></a></li>"""

    serie_tipo = [(tp[lk], f'{link("titulo.php", lang)}?t={tp["id"]}', tipos_ct.get(tp["id"], 0))
                  for tp in sorted(TIPOS, key=lambda x: -tipos_ct.get(x["id"], 0)) if tipos_ct.get(tp["id"], 0)]
    cols_tipo = colunas_html(serie_tipo[:10], U, lang)
    mods = modalidades_contagem()
    nome_m = {m["id"]: m[lang] for m in MODALIDADES}
    serie_mod = [(nome_m[k], f'{link("titulo.php", lang)}?m={k}', v) for k, v in sorted(mods.items(), key=lambda x: (-x[1], nome_m[x[0]])) if v]
    cols_mod = colunas_html(serie_mod[:20], U, lang, verticais=True)

    anos = anos_contagem()
    ano_max = datetime.date.today().year
    serie = [(str(y), str(y), anos.get(str(y), 0)) for y in range(ano_max - 19, ano_max + 1)]  # os 20 anos mais recentes
    vmax = max(v for _, _, v in serie)
    sem_data = anos.get("s/d", 0) + anos.get("", 0)
    futuro = sum(v for k, v in anos.items() if k.isdigit() and int(k) > ano_max)
    cols = colunas_html([(rot, f'{link("titulo.php", lang)}?ano={val}', v) for rot, val, v in serie], U, lang, curto=True)
    dica = "".join(f"<li>{E(x)}</li>" for x in U["dica_itens"])
    R2 = REPO2[lang]
    busca = f"""<div class="mt-2" style="max-width:820px">{form_busca(lang, link('titulo.php', lang), U, R2, grande=True)}
<p class="mt-1 mb-0"><a href="{link('titulo.php', lang)}#avancada">{E(R2['avancada'])}</a></p></div>
<details class="dica mt-1" style="max-width:820px">
  <summary>{I_LAMPADA}{E(U['dica'])}</summary>
  <div class="dica__corpo"><ul>{dica}</ul></div>
</details>"""
    corpo = (heroi(U["repo_h1"], lead=E(U["repo_lead"]), etiqueta=U["nav"]["repositorio"], extra=busca, ilustra="repositorio")
             + faixa(f"""<h2 id="hNum" class="sr-only">{E(U['numeros'])}</h2>
  <div class="numeros">{nums}</div>""", "branco", "hNum")
             + faixa(f"""<h2 id="hNav" class="sr-only">{E(U['explore'])}</h2>
  <ul class="grade lista-limpa">{cards}</ul>""", "papel", "hNav")
             + faixa(f"""<section aria-labelledby="hgAno">
    <h2 id="hgAno">{E(U['g_ano'])}</h2><p class="texto-cinza">{E(U['g_ano_s'])}</p>
    {cols}
    <p class="texto-cinza mt-1 mb-0" style="font-size:.9375rem">{E(tpl(U['g_nota'], d=SNAPSHOT, sd=sem_data, fut=futuro, ano=ano_max))}</p>
  </section>
  <section aria-labelledby="hgTipo" style="margin-top:4rem">
    <h2 id="hgTipo">{E(U['g_tipo'])}</h2><p class="texto-cinza">{E(U['g_tipo_s'])}</p>
    {cols_tipo}
  </section>
  <section aria-labelledby="hgMod" style="margin-top:4rem">
    <h2 id="hgMod">{E(U['g_mod'])}</h2><p class="texto-cinza">{E(U['g_mod_s'])}</p>
    {cols_mod}
  </section>
  <p class="mt-2 texto-cinza">{E(U['g_mais'])}</p>
  <p><a class="botao botao--azul" href="{link('painel.php', lang)}">{E(PAINEL_TXT[lang]['abrir'])} {I_SETA}</a></p>""", "branco", tag="div")
             + faixa(f"""<div class="chamada"><div><h2 id="hChamada">{E(U['chamada'])}</h2><p>{E(U['chamada_sub'])}</p></div>
    <a class="botao botao--laranja" href="{link('material.php', lang)}">{E(U['chamada_btn'])} {I_SETA}</a></div>""",
                     "escura", "hChamada"))
    page(lang, "repositorio/", U["repo_h1"], corpo, secao="repositorio", trilha=[(U["nav"]["repositorio"], None)])

    # ---------- busca e resultados (estilo PubMed / Scopus; renderizada por JS sobre os dados da API /api/repositorio)
    R2 = REPO2[lang]
    campos_av = [("", R2["c_todos"]), ("titulo", R2["c_titulo"]), ("autor", R2["c_autor"]), ("chave", R2["c_chave"]), ("fonte", R2["c_fonte"])]
    avancada = f"""<details class="dica avancada" id="avancada">
  <summary>{I_LUPA}{E(R2['avancada'])}</summary>
  <div class="dica__corpo">
    <p class="texto-cinza">{E(R2['av_ajuda'])}</p>
    <form id="formAvancada" class="av-form">
      <ol class="av-linhas lista-limpa" id="avLinhas"></ol>
      <div class="botoes mt-1">
        <button type="button" class="botao botao--mini" id="avAdd">+ {E(R2['av_add'])}</button>
        <button type="submit" class="botao botao--mini botao--azul">{I_LUPA}{E(U['buscar'])}</button>
        <button type="button" class="link-limpar" id="avLimpar">{E(R2['av_limpar'])}</button>
      </div>
    </form>
  </div>
</details>
<template id="tplCampos">{"".join(f'<option value="{v}">{E(t)}</option>' for v, t in campos_av)}</template>"""
    historico = f"""<details class="dica" id="historico">
  <summary>{I_LAMPADA}{E(R2['historico'])}</summary>
  <div class="dica__corpo"><p class="texto-cinza" style="font-size:.9375rem">{E(R2['hist_nota'])}</p>
    <ol class="historico lista-limpa" id="listaHistorico"></ol>
    <button type="button" class="link-limpar" id="histLimpar">{E(R2['hist_limpar'])}</button></div>
</details>"""
    topo_busca = f"""{form_busca(lang, link('titulo.php', lang), U, R2)}
<div class="busca-extras">{avancada}{historico}</div>"""
    corpo = heroi(R2["busca_h"], etiqueta=U["repo_h1"], extra=topo_busca) + f"""<div class="faixa faixa--branco faixa--compacta"><div class="wrap">
  <div class="chips" id="chips" hidden></div>
  <div class="resultados" id="resultados">
    <aside class="facetas" aria-labelledby="hFacetas">
      <button type="button" class="botao botao--mini facetas__botao" id="btnFacetas" aria-expanded="false" aria-controls="facetasCorpo" hidden>{E(R2['filtros_btn'])}</button>
      <div id="facetasCorpo" class="facetas__corpo">
        <h2 id="hFacetas" class="facetas__h">{E(R2['filtros_h'])}</h2>
        <div id="facetas"></div>
      </div>
    </aside>
    <section class="res" aria-labelledby="hResultados">
      <h2 id="hResultados" class="sr-only" tabindex="-1">{E(R2['resultados_h'])}</h2>
      <div class="res__barra">
        <p class="status" id="status" role="status"></p>
        <div class="res__opcoes">
          <div><label class="rotulo" for="fOrd">{E(R2['ordenar'])}</label><select id="fOrd">
            <option value="relevancia">{E(R2['o_rel'])}</option><option value="recente">{E(R2['o_recente'])}</option>
            <option value="antigo">{E(R2['o_antigo'])}</option><option value="titulo">{E(R2['o_titulo'])}</option>
            <option value="autor">{E(R2['o_autor'])}</option></select></div>
          <div><label class="rotulo" for="fPor">{E(R2['por_pag'])}</label><select id="fPor">
            <option value="20">20</option><option value="50">50</option><option value="100">100</option></select></div>
        </div>
      </div>
      <div class="res__acoes">
        <label class="res__sel"><input type="checkbox" id="selPagina"> {E(R2['sel_pagina'])}</label>
        <span id="selInfo" class="texto-cinza"></span>
        <button type="button" class="botao botao--mini" id="btnCitarSel">{E(R2['citar_sel'])}</button>
        <div class="res__exp"><label class="sr-only" for="fFormato">{E(R2['formato'])}</label>
          <select id="fFormato"><option value="ris">RIS</option><option value="bib">BibTeX</option><option value="csv">CSV</option></select>
          <button type="button" class="botao botao--mini" id="btnExpSel">{E(R2['exp_sel'])}</button>
          <button type="button" class="botao botao--mini" id="btnExpTodos">{E(R2['exp_todos'])}</button></div>
        <button type="button" class="link-limpar" id="btnLimparSel" hidden>{E(R2['sel_limpar'])}</button>
      </div>
      <details class="dica analise" id="analise"><summary>{I_INFO}{E(R2['analisar'])}</summary><div class="dica__corpo" id="analiseCorpo"></div></details>
      <ol class="trabalhos" id="listaTrabalhos"></ol>
      <nav class="paginacao" id="paginacao" aria-label="{E(js_ui['pagina'].replace('{n}', '').strip())}"></nav>
      <noscript><p class="cartao">{E(U['js'])}</p></noscript>
    </section>
  </div>
</div></div>
<dialog class="dialogo dialogo--largo" id="dlgCitar" aria-labelledby="dlgCitarT">
  <h2 id="dlgCitarT">{E(R2['citar_h'])}</h2>
  <div id="dlgCitarCorpo"></div>
  <p class="texto-cinza" style="font-size:.875rem">{E(R2['dados_nota'])}</p>
  <form method="dialog" class="botoes"><button class="botao" type="submit">{E(R2['fechar'])}</button></form>
</dialog>
"""
    page(lang, "repositorio/titulo.php", R2["busca_h"], corpo, secao="repositorio", trilha=rtr + [(R2["busca_h"], None)],
         js=("offline/pd-dados.js",), ui_js=js_ui)

    # ---------- galeria de autores (?b= ?l=) e perfil do autor (?a=ID, estilo Scopus)
    corpo = heroi(U["r_autor"], lead=E(tpl(U["autor_lead"], n=fmt(len(AUTORES), lang))), etiqueta=U["repo_h1"]) + f"""<div class="faixa faixa--branco faixa--compacta"><div class="wrap">
  <div id="galeria">
  <section class="cartao filtros" aria-labelledby="hFiltros"><h2 id="hFiltros" class="sr-only">{E(U['filtros'])}</h2>
    <form id="formFiltros" role="search"><label class="rotulo" for="b">{E(U['filtrar_nomes'])}</label>
      <div class="busca"><input id="b" name="b" type="search" autocomplete="off"></div></form>
    {letras_html('autor.php', lang, U)}
  </section>
  <p class="status" id="status" role="status"></p>
  <h2 id="hResultados" class="sr-only" tabindex="-1">{E(U['resultados'])}</h2>
  <ul class="nuvem" id="listaAutores"></ul>
  <nav class="paginacao" id="paginacao" aria-label="{E(js_ui['pagina'].replace('{n}', '').strip())}"></nav>
  </div>
  <article id="perfil" class="perfil" hidden></article>
  <noscript><p class="cartao">{E(U['js'])}</p></noscript>
</div></div>
"""
    page(lang, "repositorio/autor.php", U["r_autor"], corpo, secao="repositorio", trilha=rtr + [(U["r_autor"], None)],
         js=("offline/pd-dados.js",), ui_js=js_ui)

    # ---------- palavras-chave (lista estática filtrável)
    kws = sorted(PALAVRAS, key=lambda k: k[lk])
    pk = "".join(
        f'<li><a href="{link("titulo.php", lang)}?c={k["id"]}">{E(k[lk])} <span class="qtd">{fmt(int(k["total"] or 0), lang)}'
        f'<span class="sr-only"> {E(U["trab_n"] if k["total"] != "1" else U["trab_1"])}</span></span></a></li>' for k in kws)
    corpo = heroi(U["r_chave"], lead=E(tpl(U["chave_lead"], n=fmt(len(PALAVRAS), lang))), etiqueta=U["repo_h1"]) + f"""<div class="faixa faixa--branco faixa--compacta"><div class="wrap">
  <section class="cartao filtros" aria-labelledby="hFiltros"><h2 id="hFiltros" class="sr-only">{E(U['filtros'])}</h2>
    <form id="formFiltros" role="search"><label class="rotulo" for="b">{E(U['filtrar_chaves'])}</label>
      <div class="busca"><input id="b" name="b" type="search" autocomplete="off"></div></form>
    {letras_html('palavra-chave.php', lang, U)}
  </section>
  <p class="status" id="status" role="status"></p>
  <ul class="nuvem nuvem--chaves" id="listaChaves">{pk}</ul>
</div></div>
"""
    page(lang, "repositorio/palavra-chave.php", U["r_chave"], corpo, secao="repositorio",
         trilha=rtr + [(U["r_chave"], None)], js=("offline/pd-repositorio.js",), ui_js=js_ui)

    # ---------- tipos de trabalho
    tcards = ""
    for tp in sorted(TIPOS, key=lambda x: -tipos_ct.get(x["id"], 0)):
        n = tipos_ct.get(tp["id"], 0)
        tcards += f"""<li><a class="destino destino--azul" href="{link('titulo.php', lang)}?t={tp['id']}">
  <span class="destino__corpo"><h2 style="font-size:1.5rem;margin:0">{E(tp[lk])}</h2>
  <span class="numero__valor" style="color:var(--pd-azul)">{fmt(n, lang)}</span>
  <p>{E(U['trab_n'] if n != 1 else U['trab_1'])}</p>
  <span class="destino__seta">{E(U['acessar'])} {I_SETA}</span></span></a></li>"""
    corpo = heroi(U["r_tipo"], lead=E(U["tipo_lead"]), etiqueta=U["repo_h1"]) + f"""<div class="faixa faixa--branco faixa--compacta"><div class="wrap">
  <ul class="grade grade--estreita lista-limpa">{tcards}</ul>
</div></div>
"""
    page(lang, "repositorio/tipos-de-trabalhos.php", U["r_tipo"], corpo, secao="repositorio",
         trilha=rtr + [(U["r_tipo"], None)])

    # ---------- envio de material
    corpo = heroi(U["material_h1"], lead=E(U["material_lead"]), etiqueta=U["repo_h1"]) + f"""<div class="faixa faixa--branco faixa--compacta"><div class="wrap">
  <div class="cartao" style="max-width:960px">{form_acessivel(PAG[lang]['material']['conteudo_html'], lang, 'material')}</div>
</div></div>
"""
    page(lang, "repositorio/material.php", U["material_h1"], corpo, secao="repositorio",
         trilha=rtr + [(U["material_h1"], None)], js=FORM_JS, css=FORM_CSS, ui_js={"root": root})

    # ---------- ficha do trabalho
    corpo = f"""<div class="faixa faixa--papel faixa--compacta"><div class="wrap">
  <nav class="ficha-nav" id="fichaNav" aria-label="{E(R2['res_voltar'])}" hidden></nav>
  <div class="ficha-grade">
    <article class="cartao ficha" id="ficha" aria-labelledby="fichaTitulo">
      <p class="ficha__ref" id="fichaRef"></p>
      <h1 id="fichaTitulo">{E(U['trab_h1'])}</h1>
      <p class="etiqueta mb-0"><span id="fichaTipo">{E(U['trab_h1'])}</span></p>
      <div id="fichaCorpo"></div>
    </article>
    <aside class="ficha-acoes" aria-labelledby="hAcoes" id="fichaAcoes" hidden>
      <h2 id="hAcoes" class="rotulo">{E(R2['acoes'])}</h2>
      <div id="fichaBotoes" class="ficha-acoes__lista"></div>
    </aside>
  </div>
  <section class="ficha-rel" aria-labelledby="hSemelhantes" id="fichaRel" hidden>
    <h2 id="hSemelhantes">{E(R2['semelhantes'])}</h2><p class="texto-cinza">{E(R2['sem_ajuda'])}</p>
    <ol class="trabalhos" id="listaSemelhantes"></ol>
  </section>
  <section class="ficha-rel" aria-labelledby="hMaisAutores" id="fichaMais" hidden>
    <h2 id="hMaisAutores">{E(R2['mais_autores'])}</h2>
    <ol class="trabalhos" id="listaMais"></ol>
  </section>
  <noscript><p class="cartao mt-1">{E(U['js'])}</p></noscript>
</div></div>
<dialog class="dialogo dialogo--largo" id="dlgCitar" aria-labelledby="dlgCitarT">
  <h2 id="dlgCitarT">{E(R2['citar_h'])}</h2>
  <div id="dlgCitarCorpo"></div>
  <p class="texto-cinza" style="font-size:.875rem">{E(R2['dados_nota'])}</p>
  <form method="dialog" class="botoes"><button class="botao" type="submit">{E(R2['fechar'])}</button></form>
</dialog>
"""
    page(lang, "repositorio/trabalho.php", U["trab_h1"], corpo, secao="repositorio",
         trilha=rtr + [(R2["busca_h"], link("titulo.php", lang)), (U["trab_h1"], None)],
         js=("offline/pd-dados.js",), ui_js=js_ui)


# ------------------------------------------------------------------ dados p/ o navegador
CAPA_W, CAPA_H = 432, 600  # proporção 0,72 = mediana das capas da produção


def capa_web(rel_producao):
    """caminho (a partir de site/) da capa recortada sob medida."""
    return "img/capas/" + Path(rel_producao).stem + ".jpg"


def gera_capas():
    """Capas da produção no formato único 0,72. Capas quase nesse formato: recorte central leve.
    Capas de outro formato (ex.: quadradas): imagem inteira sobre fundo da cor da borda da própria capa."""
    dst_dir = SITE / "img" / "capas"
    dst_dir.mkdir(parents=True, exist_ok=True)
    feitos = set()
    for it in PRODUCAO:
        for k in ("imagem", "imagem_en", "imagem_es"):
            rel = it.get(k)
            if not rel or rel in feitos or not (SITE / "producao" / rel).exists():
                continue
            feitos.add(rel)
            with Image.open(SITE / "producao" / rel) as im:
                im = im.convert("RGB")
                alvo = CAPA_W / CAPA_H
                r = im.width / im.height
                if abs(r - alvo) <= 0.07:
                    if r > alvo:
                        nw = round(im.height * alvo); x0 = (im.width - nw) // 2
                        im = im.crop((x0, 0, x0 + nw, im.height))
                    else:
                        nh = round(im.width / alvo); y0 = (im.height - nh) // 2
                        im = im.crop((0, y0, im.width, y0 + nh))
                    out = im.resize((CAPA_W, CAPA_H), Image.LANCZOS)
                else:
                    borda = [im.getpixel((x, y)) for x in range(0, im.width, max(1, im.width // 40)) for y in (0, im.height - 1)]
                    borda += [im.getpixel((x, y)) for y in range(0, im.height, max(1, im.height // 40)) for x in (0, im.width - 1)]
                    cor = tuple(sorted(c[i] for c in borda)[len(borda) // 2] for i in range(3))
                    out = Image.new("RGB", (CAPA_W, CAPA_H), cor)
                    im.thumbnail((CAPA_W, CAPA_H), Image.LANCZOS)
                    out.paste(im, ((CAPA_W - im.width) // 2, (CAPA_H - im.height) // 2))
                out.save(dst_dir / (Path(rel).stem + ".jpg"), quality=85, optimize=True, progressive=True)


def copy_assets():
    """tema (CSS, logos oficiais) e scripts -> site/; versões leves das imagens grandes do rodapé."""
    (SITE / "css").mkdir(parents=True, exist_ok=True)
    shutil.copy2(TEMA / "pd.css", SITE / "css" / "pd.css")
    marca = SITE / "img" / "marca"
    marca.mkdir(parents=True, exist_ok=True)
    for f in (TEMA / "marca").glob("*.png"):
        shutil.copy2(f, marca / f.name)
    web = SITE / "img" / "web"
    web.mkdir(parents=True, exist_ok=True)
    for src, larg in (("img/foot/logo-educa.png", 260), ("img/foot/ministerio-esporte.png", 640)):
        dst = web / Path(src).name
        if not dst.exists():
            with Image.open(SITE / src) as im:
                im.thumbnail((larg, larg * 4))
                im.save(dst, optimize=True)
    # vídeos da intérprete de Libras (recortados e comprimidos a partir dos originais, 560x720 H.264)
    vid = SITE / "video"
    vid.mkdir(parents=True, exist_ok=True)
    for f in (TEMA / "video").glob("*.mp4"):
        if not (vid / f.name).exists() or (vid / f.name).stat().st_size != f.stat().st_size:
            shutil.copy2(f, vid / f.name)
    # ilustrações e ícones próprios (SVG, paleta do guia)
    ilu = SITE / "img" / "ilustra"
    ilu.mkdir(parents=True, exist_ok=True)
    for f in (TEMA / "ilustra").glob("*.svg"):
        shutil.copy2(f, ilu / f.name)
    # banners do Modelo sem a logo do projeto e o bloco "Apoio / Governo Federal" (originais intactos em congresso/img/banner)
    mod = SITE / "img" / "modelo"
    mod.mkdir(parents=True, exist_ok=True)
    for f in (TEMA / "modelo").glob("*.jpg"):
        shutil.copy2(f, mod / f.name)
    # versão leve (congênita) para os destaques da home e da produção
    for bc in ("pt", "en", "es"):
        with Image.open(TEMA / "modelo" / f"{bc}-c.jpg") as im:
            im = im.convert("RGB")
            im.thumbnail((900, 925))
            im.save(web / f"modelo-{bc}-c.jpg", quality=84, optimize=True, progressive=True)
    gera_capas()
    dst = SITE / "offline"
    dst.mkdir(parents=True, exist_ok=True)
    for f in OFFLINE.glob("*.js"):
        shutil.copy2(f, dst / f.name)


def main():
    copy_assets()
    # os dados do repositório ficam só no backend (GET /api/repositorio); apaga a pasta antiga de dados do frontend
    if (SITE / "data").is_dir():
        shutil.rmtree(SITE / "data")
    for lang in LANGS:
        build_home(lang)
        build_projeto(lang)
        build_accessercise(lang)
        build_contato(lang)
        build_jogos(lang)
        build_projetos(lang)
        build_ppc(lang)
        build_construcao(lang, 'login.php', 'login', 'projeto')
        build_construcao(lang, 'trilhas.php', 'trilhas', 'producao')
        build_mdp(lang)
        # a página de banners foi retirada (o modelo em 6 idiomas e a Libras já estão na MDP);
        # o endereço antigo continua funcionando e leva para a MDP
        alvo = "../" + out_name("mdp.php", lang)
        (SITE / "congresso").mkdir(exist_ok=True)
        (SITE / out_name("congresso/banner.php", lang)).write_text(
            f'<!DOCTYPE html><html lang="{HTML_LANG[lang]}"><meta charset="utf-8"><title>MDP</title>'
            f'<meta http-equiv="refresh" content="0; url={alvo}"><link rel="canonical" href="{alvo}">'
            f'<p><a href="{alvo}">MDP</a></p></html>', encoding="utf-8")
        build_producao(lang)
        build_repositorio(lang)
        build_painel(lang)
    n_local = sum(1 for w in TRAB if w.get("arquivo") and (SITE / "repositorio" / w["arquivo"]).is_file())
    print(f"Site redesenhado gerado em {SITE}  (17 páginas x 3 idiomas; "
          f"{n_local} PDFs de trabalhos locais, os demais abrem no site original; dados em /api/repositorio)")


if __name__ == "__main__":
    main()
