# Base de dados — Paradesporto Brasil + Acessível

Extraída de https://paradesporto.unifesp.br/ em 20/11/2026. Fonte da verdade do gêmeo offline:
edite estes arquivos e rode `python -P backend/gerador/build.py` para regenerar o site em `frontend/site`
(`backend/gerador/build_fiel.py` gera a versão com o visual original). O navegador não lê estes arquivos:
os dados chegam pela API do backend (`GET /api/repositorio` e as demais rotas em `backend/app/api.py`),
que relê um arquivo sozinha quando ele muda, sem reiniciar o servidor.

CSV em UTF-8 com BOM (abre direto no Excel). Idiomas: `pt` / `pt-br`, `en`, `es`.

## Repositório temático

| Arquivo | Linhas | Conteúdo |
|---|---|---|
| `trabalhos.json` / `trabalhos.csv` | 6.606 | 1 linha por trabalho |
| `autores.csv` | 13.568 | autores da "Galeria de Autores" |
| `trabalho_autor.csv` | 23.273 | vínculo trabalho ↔ autor (com ordem de autoria) |
| `palavras_chave.csv` | 304 | palavra-chave nos 3 idiomas |
| `trabalho_palavra_chave.csv` | 15.990 | vínculo trabalho ↔ palavra-chave |
| `tipos_trabalho.csv` | 15 | Artigo, Resumo, Livro, Tese... nos 3 idiomas |

### `trabalhos` — campos
| Campo | Descrição |
|---|---|
| `id` | o `ct` do site original (`repositorio/trabalho.php?ct=ID`) |
| `titulo`, `autores` | como exibidos (autores separados por ` \| `) |
| `publicado_por` | revista / editora / instituição |
| `ano`, `volume`, `paginas`, `cidade_pais`, `isbn`, `url` | metadados (vazios quando o site não exibe) |
| `arquivo` | PDF anexado, relativo a `repositorio/` (1.681 trabalhos têm) |
| `tipo_id` | → `tipos_trabalho.id` |
| `palavras_chave_ids` | → `palavras_chave.id` (no CSV separados por `;`) |
| `ordem_titulo` | posição na listagem alfabética do site |
| `autores_lista` (só JSON) | `[{id, nome}]` → `autores.id` |

`autores.homonimos` > 0 indica nomes iguais com ids diferentes no site (3 pares); o vínculo
correto foi resolvido consultando a página de cada autor.

## Páginas e conteúdo institucional

| Arquivo | Conteúdo |
|---|---|
| `paginas.json` | por idioma: home (cards, Instagram, Accessercise), projeto (objetivo, parceiros, coordenação, equipe), accessercise, congresso (banners/áudio/vídeo), contato e envio de material (HTML do formulário) |
| `producao.json` / `producao.csv` | 32 publicações da página Produção: seção, título, capa, texto alternativo, PDF/ePUB/MP3 (com variações por idioma) |
| `equipe.csv` | equipe do projeto em formato de tabela |
| `i18n.json` | textos de interface (menus, botões, rótulos dos campos, rodapé) nos 3 idiomas |
| `formularios.json` | esquema dos formulários (campos, tipos, obrigatoriedade, opções) |
| `layouts.json` | mapa do site: URL original, template, CSS/JS usados, cabeçalho, componentes Bootstrap |
| `_assets_manifest.json` | todos os arquivos estáticos/mídias baixados (URL de origem, caminho local, tamanho) |
| `_estatisticas.json` | contagens da última extração |

## Problemas do site original (preservados/registrados)
- 404 no próprio site: `congresso/midia/pt-a.mpeg`, `pt-c.mpeg`, `vd-a.mp4`, `vd-c.mp4` e
  `producao/conteudo/Anais_do_II_Congresso_Brasileiro_de_Pedagogia_do_Paradesporto(01).pdf`.
- Na Produção, o PHP repete atributos `data-pdf/data-mp3` de um card no seguinte; a extração só considera
  os que abrem o modal.
- Algumas funções no espanhol não são traduzidas no original (ex.: "Coordenadora").
- Trabalhos 6607, 6608 e 6609 são registros de teste no banco original (autor "HITMAN", sem título nem ano);
  o site redesenhado os mostra como "(sem título, registro nº …)".
- Um trabalho tem ano 2028 e 31 estão como "s/d" (sem data).

## modalidades.json
Modalidades esportivas do filtro "Modalidade esportiva" do repositório (55), em pt-br, en e es. Cada uma lista
`palavras_chave` (ids de `palavras_chave.csv`) e `titulo` (termos procurados no título, sem acento, palavra inteira):
o trabalho entra na modalidade se tiver uma das palavras-chave **ou** se o título tiver um dos termos. Para ajustar,
edite este arquivo e rode o gerador. Também sai pela API em `GET /api/modalidades`.

## deficiencias.json
Tipos de deficiência usados no painel do repositório (`repositorio/painel.html`) e no filtro `?d=` da busca: visual,
auditiva/surdez, física, intelectual, TEA e múltiplas, em pt-br, en e es. Mesma regra de `modalidades.json`
(palavra-chave **ou** termo no título).

## modelo.json
Transcrição dos banners do Modelo de Desenvolvimento Paradesportivo (`site/congresso/img/banner/*-c.jpg` e `*-a.jpg`),
em pt-br, en e es. Para cada idioma: `titulo`, `resumo`, `base` (paradesporto de participação), `fases`
(letramento motor → iniciação → excelência) e `trajetorias` (`c` = deficiência congênita, 8 etapas; `a` = adquirida,
7 etapas), cada uma com `etapas` e `marcos`. É a alternativa em texto às imagens, usada na home, na produção e na página do modelo.

## mdp.json
Conteúdo da página MDP, resumido do Capítulo 1 do livro *Paradesporto: Caminhos e Possibilidades* (org. Ciro Winckler),
em pt-br, en e es. Raiz: `pdf` (caminho do livro em site/), `pdf_offset` (página impressa + 8 = página do PDF),
`capitulos` (id, página), `etapas_c` / `etapas_a` (sequência de etapas e fase de cada uma). Por idioma: textos da página
(`rot`), `fases`, `trajetorias` (c, ap, at), `antes_a`, `etapas` (nome e texto para congênita `c` e adquirida `a`),
`marcos`, `participacao`, `comparar` (tabela LTAD × CDA × MDP), `glossario` e `capitulos` (títulos).

