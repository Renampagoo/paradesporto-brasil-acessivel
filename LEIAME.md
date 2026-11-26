# Paradesporto Brasil + Acessível — plataforma (frontend + backend)

Site **Paradesporto Brasil + Acessível** (UNIFESP) redesenhado, com o conteúdo numa base de dados em JSON/CSV,
seguindo o *Guia de Design Paradesporto* (`DESIGN.md`) e as normas **WCAG 2.2 nível AA**.

A plataforma é dividida em duas partes:

- **backend/** (Python): a API com os dados, o servidor que entrega o site, o gerador das páginas e a base de dados.
  Toda a parte de dados (JSON/CSV) fica aqui.
- **frontend/**: as fontes visuais (CSS, scripts, ilustrações, marcas) e o site gerado (`frontend/site`), que não
  guarda dados: as páginas do repositório buscam tudo na API.

## Como rodar

```powershell
python -m pip install -r backend\requirements.txt
.\servidor\iniciar-servidor.ps1 -Abrir
```

Abre em http://localhost:8765 (ou `python -P backend\run.py --porta 8765`). Opções do script: `-Porta 9000`,
`-Rede` (outros aparelhos da rede local acessam pelo IP deste computador), `-ComSenha` (pede usuário e senha).

As páginas institucionais (início, MDP, produção, projetos…) ainda abrem direto do disco (`frontend/site/index.html`),
mas o **repositório precisa do backend**, porque os trabalhos vêm de `GET /api/repositorio`.

## API (só leitura, JSON)

| Rota | O que devolve |
|---|---|
| `GET /api/saude` | situação do serviço |
| `GET /api/repositorio` | todos os dados que as páginas do repositório usam (ETag + gzip) |
| `GET /api/trabalhos?q=&tipo=&ano=&autor=&chave=&pdf=0\|1&pagina=&por_pagina=` | busca paginada (até 100 por página) |
| `GET /api/trabalhos/<id>` | ficha do trabalho (ids antigos de duplicatas levam ao registro que ficou) |
| `GET /api/autores?q=&pagina=&por_pagina=` e `GET /api/autores/<id>` | autores e os trabalhos de cada um |
| `GET /api/tipos`, `GET /api/palavras-chave` | listas de apoio, nos 3 idiomas |
| `GET /api/producao`, `GET /api/mdp`, `GET /api/modelo` | publicações e conteúdo do Modelo |

Caches, logs e planilhas de revisão de `backend/data/` nunca saem pela API.

## Segurança

- Só `GET` e `HEAD` (o resto: 405). Corpo de requisição recusado; URL acima de 2.048 caracteres: 414.
- Arquivos só de dentro de `frontend/site`: `..`, barra invertida, byte nulo e arquivos ocultos (`.env`, `.algo`) dão 404/400.
- Redirecionamento de pasta sempre para um caminho local (sem redirecionamento aberto).
- Cabeçalhos: Content-Security-Policy, `nosniff`, `X-Frame-Options`, `Referrer-Policy`, `Permissions-Policy`,
  `Cross-Origin-Opener-Policy`; o servidor não revela versões (`Server: Paradesporto`).
- Senha opcional (HTTP Basic, comparação em tempo constante) com `PD_USUARIO` e `PD_SENHA`.
- Limite de 300 requisições por minuto por visitante na API (`PD_LIMITE_API`); atrás do túnel, usa o IP real do visitante.
- Erros internos não mostram detalhes (pilha e caminhos ficam só no log do servidor).

## Testes

```powershell
cd backend\tests
python -m unittest discover -s . -p "test_*.py"
```

80 testes: unidade da camada de dados, rotas da API, entrega dos arquivos (Range, cache, 404), segurança
(métodos, travessia de diretório, arquivos ocultos, redirecionamento aberto, injeção na busca, senha, limite de
requisições, erros sem detalhes), servidor HTTP real com requisições cruas e integração com a base real.
Os testes usam dados próprios numa pasta temporária e não alteram a base.

## Troca do servidor no ar (migração)

Até a troca, o site público continua no servidor antigo (`servidor/servidor.py`), que entrega uma **cópia congelada**
em `site/` (os PDFs e vídeos dela são atalhos para `frontend/site`, sem duplicar arquivos). Para passar ao backend
(o site fica fora por 1 a 2 segundos; o endereço do túnel não muda):

```powershell
.\servidor\trocar-para-backend.ps1
```

O script roda os testes, troca o processo da porta 8765 e apaga a cópia `site/` com segurança (`-ManterCopia` a mantém).

## Publicar na internet com ngrok (túnel)
Duplo clique em `servidor\tunel-ngrok.bat`, ou:

```powershell
.\servidor\tunel-ngrok.ps1 -ComSenha
```

O script confere o ambiente, sobe o servidor local (se não estiver rodando), abre o túnel e mostra o endereço
público `https://….ngrok…`. Ctrl+C fecha o túnel e o servidor. Para só conferir se está tudo pronto, sem abrir o túnel,
use `-Verificar`.

**Configuração no arquivo `.env`** (raiz do projeto; modelo em `.env.example`). Basta colar o token depois de
`NGROK_AUTHTOKEN=`. Endereço público configurado: https://wildly-repeater-maritime.ngrok-free.dev

```
NGROK_AUTHTOKEN=seu-token-aqui
NGROK_DOMAIN=wildly-repeater-maritime.ngrok-free.dev
NGROK_MODO=agente
PD_PORTA=8765
```

O `.env` guarda um segredo: não compartilhe o arquivo (ele já está no `.gitignore`). Parâmetros passados na linha
de comando (`-Modo`, `-Dominio`, `-Porta`) valem mais que o `.env`.

- **Modo SSH:** usa o OpenSSH do Windows, sem programa extra. Comando:
  `ssh -R 443:localhost:8765 v2@connect.ngrok-agent.com http`. É preciso uma chave SSH
  (`ssh-keygen -t ed25519`) com a chave pública (`%USERPROFILE%\.ssh\id_ed25519.pub`) cadastrada em
  https://dashboard.ngrok.com/ssh-keys. Opções: `-Regiao sa` (ou us, eu, ap…), `-ChaveSsh caminho`.
- **Modo agente (padrão no `.env`):** usa o programa ngrok (`winget install ngrok.ngrok`) com o token do `.env`
  (token em https://dashboard.ngrok.com/get-started/your-authtoken). Painel de requisições em http://127.0.0.1:4040.
- **Domínio fixo:** vem de `NGROK_DOMAIN` no `.env`, ou de `-Dominio` na linha de comando.
- **Senha:** com `-ComSenha`, quem abrir o endereço público precisa de usuário e senha. A proteção é feita pelo
  servidor local, então funciona em qualquer plano do ngrok. Sem ela, qualquer pessoa com o endereço vê o site.

## Estrutura

```
backend/                       PYTHON: dados, API, servidor e gerador
  app/                         API + entrega do frontend (Flask)
    __init__.py                create_app()
    api.py                     rotas /api/...
    site.py                    arquivos do frontend (Range, cache, 404)
    seguranca.py               cabeçalhos, CSP, senha, limite, métodos
    dados.py                   leitura da base com cache e consultas
    config.py                  configuração (variáveis PD_*)
  run.py                       inicia o servidor
  requirements.txt             dependências
  tests/                       testes unitários, de segurança e de integração
  gerador/                     scripts (requests + beautifulsoup4 + Pillow)
    crawl.py                   1) baixa o HTML de todas as páginas (pt-br, en, es)  -> backend/raw/
    assets.py                  2) baixa imagens, CSS, JS, fontes e mídias           -> frontend/site/
    extract.py                 3) HTML bruto -> base de dados JSON/CSV              -> backend/data/
    build.py                   4) base de dados -> site REDESENHADO                 -> frontend/site/
    build_fiel.py              4b) alternativa: visual ORIGINAL do site (legado)    -> frontend/site/
    modelo_svg.py              Modelo de Desenvolvimento Paradesportivo em SVG
  data/                        BASE DE DADOS (ver backend/data/LEIAME_DADOS.md)
  raw/                         HTML original arquivado (snapshot de 20/11/2026)
frontend/
  src/tema/pd.css              tema visual (cores, fontes e componentes do guia)
  src/tema/marca/              logos oficiais (Paradesporto e UNIFESP)
  src/tema/ilustra/            ilustrações e ícones próprios (SVG)
  src/tema/modelo/             banners do Modelo sem as logos de apoio
  src/js/pd*.js                scripts (idioma, filtros, ficha, formulários, pd-dados.js = dados da API)
  site/                        o site gerado (sem dados)
servidor/                      scripts: iniciar-servidor.ps1/.bat, trocar-para-backend.ps1, túneis ngrok/cloudflare
```

`build.py` e `build_fiel.py` escrevem nos mesmos arquivos de `frontend/site/`: rode o que quiser ver por último.
`build_fiel.py` é legado e ainda grava `frontend/site/data/trabalhos.js`; o `build.py` apaga essa pasta.
Os PDFs (`frontend/site/repositorio/trabalhos`, `frontend/site/producao/conteudo`) ficam fora do git (`.gitignore`).

## Design (Guia de Design Paradesporto + organização do paralympic.org)
Versão 2, mais limpa (a primeira foi considerada poluída):
- **Cabeçalho e rodapé escuros** (`#1C1F23`), com o logo horizontal em versão branca e o logo UNIFESP negativo.
  Menu em texto com sublinhado laranja na página atual; no celular, o menu recolhe num botão "Menu".
- **Faixas de seção com fundo claro na cor do tema** (ideia do paralympic.org), e o título da faixa na mesma cor:
  laranja = destaque (Modelo de Desenvolvimento Paradesportivo, chamadas), azul = conteúdo (repositório, produção, projeto),
  verde = canais digitais (podcast, YouTube, Instagram, app), creme/branco = neutro. A cor sempre vem com texto.
- **Menos enfeite:** sem grade de pontos, sem bordas grossas nem sombras duras; cartões brancos com sombra suave,
  botões em pílula, estrela laranja só no item em destaque.
- **Cores oficiais:** Laranja `#D7571E`, Azul `#206FB0`, Verde `#1A9D6F`, Cinza `#333333` / `#4D4D4D`.
  Para texto pequeno sobre os fundos claros usamos tons mais escuros do mesmo matiz (laranja `#B5461A`,
  azul `#1A5E96`, verde `#127352`), todos com contraste ≥ 4,5:1.
- **Tipografia:** Anton em caixa alta para títulos e números, Arimo para textos. Nada em itálico.

### Modelo de Desenvolvimento Paradesportivo em destaque
- **Home:** segunda faixa da página (logo abaixo da abertura), em laranja: banner, resumo, fases, e as etapas em
  texto com abas "Congênita / Adquirida" (8 e 7 etapas). Botões para o modelo completo e para as publicações.
- **Produção:** primeira seção da página, com as 3 publicações do modelo (saíram das seções Manuais e Livros
  para não aparecerem duplicadas; cada cartão mostra a seção de origem).
- **Página MDP** com o modelo interativo (ver abaixo). Os banners por idioma ficam em `congresso/banner.html`, ligados ao MDP.
- O resumo e as etapas da home vêm de `backend/data/modelo.json`, transcrito dos banners.

### Imagens (versão 3)
- **Ilustrações próprias**, em vetor (SVG) e nas cores do guia, em `frontend/src/tema/ilustra/`: Projeto, Repositório,
  Produção, Em números e Canais digitais. Ícones novos para Podcast, YouTube e Instagram. O ícone do Accessercise foi
  redesenhado em vetor a partir do arquivo de `imagem/` (mesmas cores e formas), para ficar nítido em qualquer tamanho.
  Todas são decorativas (texto alternativo vazio), porque o texto ao lado já diz o que é.
- **Cartões** da home preenchem a área da imagem (16:9). Projeto, Repositório, Produção e Accessercise ganharam
  ilustração na abertura (escondida em telas pequenas).
- **Banners do Modelo** sem a logo do projeto e sem o bloco "Apoio / Governo Federal": cópias limpas em
  `frontend/src/tema/modelo/` → `frontend/site/img/modelo/`. Os originais continuam intactos em `frontend/site/congresso/img/banner/`.
- **Capas da produção** recortadas no formato único 0,72 (`frontend/site/img/capas/`): recorte central leve nas capas quase
  nesse formato; as capas quadradas aparecem inteiras sobre um fundo da cor da borda da própria capa.

### Modelo em HTML/SVG, sem imagem
O Modelo de Desenvolvimento Paradesportivo é desenhado em SVG dentro do HTML (`backend/gerador/modelo_svg.py`,
comportamento em `offline/pd-modelo.js`), na home, na produção, na página MDP e nos banners (PT, EN, ES, FR, Guarani;
rótulos em `backend/data/modelo_banners.json`). Os JPGs não são mais usados nas páginas.
- Etapas e marcos são botões: clique, Enter ou Espaço abre a explicação no painel ao lado (anunciada pelo leitor de tela);
  setas e Home/End passam de um item a outro; botões Congênita/Adquirida trocam o desenho.
- Texto branco sobre tons escuros da paleta (contraste AA em qualquer tamanho); etiquetas escuras sobre o amarelo.
- Imagens decorativas (ilustrações, ícones) têm `alt=""` e `aria-hidden="true"`: o leitor de tela as ignora.
- Nos banners em guarani, a versão adquirida troca os rótulos das linhas em relação à congênita; a transcrição segue o banner.

### Página MDP (`mdp.html`, item "MDP" no menu)
Conteúdo de `backend/data/mdp.json`, resumido do Capítulo 1 do livro *Paradesporto: Caminhos e Possibilidades* (traduzido para EN/ES).
- **Escolha o caminho:** congênita, adquirida precoce ou adquirida tardia (botões de opção num `fieldset`).
- **Percurso interativo:** diagrama em arco (inspirado no "P" do banner), colorido por fase, com os marcos;
  etapas em abas verticais (setas, Home/End), botões anterior/próxima e clique no diagrama. Cada etapa mostra a fase,
  o texto do livro e o link para o capítulo no PDF, aberto na página certa. O endereço guarda a escolha
  (`mdp.html?caminho=at&etapa=3`). Sem JavaScript, todas as etapas aparecem em lista.
- Marcos do percurso, participação × excelência, tabela LTAD × CDA × MDP, glossário que abre e fecha,
  os 12 capítulos do livro e link para os banners oficiais (que agora ficam sob o MDP).

### Repositório no estilo PubMed / Scopus
- **Busca com campo** (todos, título, autor, palavra-chave, fonte), com relevância: título pesa mais que autor
  e palavra-chave, que pesam mais que fonte. Aspas buscam a expressão exata.
- **Busca avançada** com linhas campo + termo + E / OU / NÃO, e **histórico de buscas** (só no navegador).
- **Filtros na lateral com contagem que se atualiza:** ano (histograma + de/até), sem data, com PDF, tipo, autor,
  palavra-chave e fonte (2.423 revistas e eventos). No celular, ficam num botão "Filtros".
- Resultados numerados com autores (link para o perfil), linha de referência, tipo, PDF e palavras-chave.
  Ordenar por relevância, data, título ou primeiro autor; 20, 50 ou 100 por página.
- **Citar** (ABNT, APA, Vancouver, com botão copiar) e **exportar** (RIS, BibTeX, CSV) um, vários selecionados ou todos.
- **Analisar resultados:** gráficos por ano, tipo, autor e fonte da busca atual; clicar numa barra filtra.
- **Ficha do trabalho:** coluna de ações (abrir PDF, link, citar, exportar, copiar link), anterior/próximo dentro
  da busca, trabalhos semelhantes (palavras-chave em comum) e mais dos mesmos autores.
- **Perfil do autor** (`autor.html?a=ID`): total, período, coautores, trabalhos por ano, tipos, coautores frequentes,
  palavras-chave principais e trabalhos recentes.
- Os links antigos continuam funcionando (`titulo.html?l=A`, `?a=108`, `?c=`, `?t=`, `?ano=`, `?b=`).
- As citações são montadas com os dados do repositório (títulos em caixa alta, como no cadastro): conferir antes de usar.

### Ideias aproveitadas do *Painel Geral de Cursos CPB*
- Linha de **números-chave** (KPIs) na home e no repositório.
- **Gráficos clicáveis**: trabalhos por tipo e por ano. Cada barra abre a lista já filtrada.
- **Filtros combináveis** na lista de títulos (busca, letra, tipo, ano, autor, palavra-chave). Cada filtro ativo
  aparece como **etiqueta removível**, com botão "Limpar filtros".
- **Contagem de resultados** e **paginação** (50 por página).
- Caixa **"Como usar"** (equivalente à 💡 do painel), aberta e fechada por teclado.
- **Nota de transparência** nos gráficos: fonte, data da cópia e registros que ficaram fora.

## Acessibilidade (WCAG 2.2 AA)
- Link "Pular para o conteúdo", marcos (`header`, `nav`, `main`, `footer`), trilha de navegação, um `<h1>` por página
  e hierarquia de títulos sem saltos.
- Contraste: texto `#333`/`#4D4D4D` sobre branco/creme (≥ 7:1). Branco sobre azul (5,3:1). Branco sobre laranja só em
  texto grande e negrito. Foco visível com contorno laranja de 4px (≥ 3:1 sobre qualquer fundo do site).
- Alvos de toque ≥ 24px (botões e links de letra com 40–48px). Layout sem rolagem lateral até 320px de largura.
- Idiomas com `lang`/`hreflang`; a troca de idioma mantém a busca atual.
- Links que abrem nova aba avisam isso aos leitores de tela. Logos e capas com texto alternativo.
- Formulários: todo campo com rótulo, grupos de opção em `fieldset`/`legend`, obrigatórios com `required`
  e aviso textual, dicas visíveis (antes eram só *tooltip* ou *placeholder*), `autocomplete` em nome, e-mail
  e telefone, e caixa de diálogo nativa (`<dialog>`) no envio.
- Resultados de busca anunciados em região `role="status"`. A paginação leva o foco aos resultados.
- Respeita "reduzir movimento" (sem animação dos números nem efeitos de passar o mouse) e o modo de alto contraste do Windows.
- **Verificação feita:**
  - Versão 1: axe-core (regras WCAG A/AA) em 15 das 39 páginas, sem violações depois das correções.
  - Versão 2: checagem estática nas 39 páginas, sem problemas (lang, título, um h1, alt e dimensões das imagens,
    rótulos, ids duplicados, alvos de aria-controls/aria-labelledby, links e botões vazios, saltos de título, seções sem nome).
  - Versão 2: contraste medido no navegador em todo texto visível de 6 páginas (home EN, produção ES, modelo,
    repositório, lista de títulos, projeto): nenhum abaixo de 4,5:1 (ou 3:1 em texto grande).
  - Abas do Modelo por teclado (setas, Home/End), menu recolhível no celular, sem rolagem lateral a 375px.
  - Versão 3: checagem estática nas 42 páginas, sem problemas. No navegador, depois do JavaScript, em 8 páginas
    (home, MDP em inglês, busca com filtros e análise aberta, ficha em espanhol, perfil de autor, produção,
    repositório, banners): contraste, ids duplicados, campos sem rótulo, links/botões vazios, imagens sem alt e
    alvos menores que 24px. Nenhum problema. Testados também: abas do MDP por teclado, filtros mantendo o foco,
    busca avançada (E/NÃO), caixa de citação e links antigos (letra A = 1.140, autor 108 = 12).
- **Pendências que dependem do projeto:**
  - Áudios e vídeos em Libras do Modelo faltam no próprio site original (a página avisa).
  - Conferir a transcrição em `backend/data/modelo.json`. Duas diferenças nos banners originais foram padronizadas:
    no banner espanhol "congénito" aparece "Rehabilitación" no lugar de "Primer contacto", e no banner português
    "congênita" aparece "Classificação Parasportiva" (nos demais, "Paradesportiva").
  - Guarani e francês: as etapas em texto estão só em PT/EN/ES (os banners nesses idiomas continuam como imagem).

## Repositório: arquivos PDF
Os PDFs anexados aos trabalhos (1.681 arquivos, ~2,7 GB) **não** são baixados. O botão "Abrir PDF" da ficha
abre o arquivo no site original (paradesporto.unifesp.br), em nova aba. Se um PDF existir em `frontend/site/repositorio/`,
o link local é usado. Hoje há 9 PDFs locais, que restaram de testes anteriores.
Para baixar todos, se um dia for preciso:
`python -P backend/gerador/assets.py --trabalhos` e depois `python -P backend/gerador/build.py`.

## Limitações
- O widget de Libras (Rybena) e o contador de visitas dependem de servidores externos e ficaram de fora.
- Links externos (YouTube, Instagram, podcast, revistas, PDFs do repositório) continuam exigindo internet.
- Formulários de Contato e Envio de material **não enviam nada**: o envio fica salvo no navegador e pode ser baixado em JSON.

## Atualizar a partir do site
```powershell
python -P backend/gerador/crawl.py
python -P backend/gerador/assets.py --media
python -P backend/gerador/extract.py
python -P backend/gerador/build.py
```
O crawler é retomável (pula o que já existe). Use `--force` para baixar tudo de novo.
