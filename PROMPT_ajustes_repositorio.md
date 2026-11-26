# Ajustes no repositório do site Paradesporto Brasil + Acessível

Você vai trabalhar no projeto em `C:\Users\Renan\Documents\CLAUDE\siteCiro`. É uma cópia offline e redesenhada de paradesporto.unifesp.br. O site é gerado por `python -P scraper/build.py` na pasta `site/`. Ele é servido por `servidor/servidor.py` (porta 8765) e publicado por um túnel ngrok em https://wildly-repeater-maritime.ngrok-free.dev.

## Regras do projeto (obrigatórias)
1. **Plano antes de agir.** Antes de alterar dados ou rodar o build, mostre o plano e espere a minha aprovação.
2. **Site sempre no ar.** O servidor e o túnel rodam em janelas próprias do PowerShell. Não feche essas janelas. O build não precisa derrubar o site. Depois de cada mudança, confirme que o endereço público responde 200 com `curl -H "ngrok-skip-browser-warning: 1"`.
3. **Backup antes de mudar dados.** Copie os arquivos para `data/backup/` antes de alterar qualquer coisa.
4. **Rastreabilidade.** Toda correção precisa ser registrada num CSV com estas colunas: registro, campo, antes, depois, fonte, motivo. Nada pode ser inventado. Se não houver fonte confiável, o item fica como pendente.
5. **Privacidade.** Não envie meu e-mail nem dados pessoais para serviços externos. Use um User-Agent genérico, como "ParadesportoOffline/1.0", e não finja ser um navegador.
6. **Downloads.** Faça pausas entre as requisições. Confira se o arquivo baixado é mesmo um PDF (começa com `%PDF`). Respeite paywalls: baixe só arquivos em acesso aberto.
7. **Acessibilidade.** Qualquer mudança visual precisa seguir a WCAG 2.2 AA.

## Arquivos importantes
- `data/trabalhos.json` e `data/trabalhos.csv`: os 6.573 registros. Os campos são id, titulo, autores, publicado_por, ano, volume, paginas, cidade_pais, isbn, url, arquivo, tipo_id, palavras_chave_ids e autores_lista.
- `scraper/verifica_referencias.py`: o verificador. Ele gera `data/verificacao_referencias.csv` (problemas por registro) e `data/verificacao_resumo.json`.
- `data/correcoes_aplicadas.csv`, `data/correcoes_internet.csv`: o que já foi corrigido. Não refaça essas correções.
- `data/pendentes_internet.csv`: 1.284 registros que a busca automática (OpenAlex e Crossref) não encontrou com segurança.
- `data/correcoes_pendentes.csv`: 120 casos que precisam de decisão humana.
- `scraper/completa_internet.py`: a busca automática anterior, com cache em `data/internet_cache.json` e `data/crossref_cache.json`.
- `scraper/baixa_pdfs.py` e `data/pdfs_download.csv`: o download de PDFs do site original. Dos 1.675 PDFs, 1.661 estão em `site/repositorio/trabalhos/` e 14 falharam.
- `painel_repositorio.html`: o painel de antes e agora. Atualize os números no final.
- `data/LEIAME_DADOS.md`: a documentação dos dados. Atualize no final.

## Situação atual (21/11/2026)
- **Status dos registros:** 5.126 OK, 1.436 com aviso, 11 com erro.
- **Pendências por tipo:**
  - Artigo sem volume ou páginas: 553.
  - Sem link e sem PDF: 375.
  - Livro/manual sem ISBN: 365.
  - Nome de autor fora do padrão: 87.
  - Título repetido: 72.
  - Sem data: 31.
  - Páginas em formato irregular: 25.
  - Título muito curto: 11.
  - Sem autor: 7.
  - Um caso de cada: páginas invertidas, ISBN inválido, ano impossível, "arquivo não é PDF", autor repetido e espaços extras.
- **Acesso aos documentos:** 1.661 têm PDF local. Desses, 1.530 também têm link. Outros 4.523 têm só link. 375 não têm link nem PDF.

## Tarefas

### 1. Padronização automática (sem consulta externa)
- Corrija os nomes de autor fora do padrão (87), as páginas em formato irregular (25), os espaços extras e o autor repetido.
- Siga o padrão já usado no repositório ("SOBRENOME, N. N.").

### 2. Procurar PDFs para quem ainda não tem
Isso vale para os registros sem `arquivo` local: os 14 que falharam e todos os outros sem PDF, com prioridade para os 375 sem link e sem PDF.

**Onde procurar, nesta ordem:**
1. Unpaywall, usando o DOI. O Unpaywall pede um e-mail, então me pergunte qual usar antes de rodar.
2. OpenAlex (`best_oa_location` / `oa_url`).
3. Crossref (links de texto completo).
4. CORE.
5. SciELO.
6. Repositórios institucionais brasileiros e Google Scholar, só quando houver página pública.
7. Para teses e dissertações: BDTD e os repositórios das universidades.

**Como salvar e registrar:**
- Salve cada PDF em `site/repositorio/trabalhos/<nome>.pdf` e preencha o campo `arquivo` do registro.
- Gere o relatório `data/pdfs_busca_nova.csv` com as colunas id, título, status (encontrado / só página / não encontrado / paywall), url e fonte.
- Quando achar só a página do trabalho, e não o PDF, preencha o `url` em vez do `arquivo`.

### 3. Completar o que falta (busca manual e assistida)
- **Artigos sem volume ou páginas (553):** procure pelo título e pelos autores, na revista, no SciELO ou no DOI.
- **Livros e manuais sem ISBN (365):** procure no ISBN Brasil, no Google Books, no WorldCat e no catálogo da editora.
  - Muitos manuais e documentos oficiais **não têm ISBN**. Nesses casos, marque como "sem ISBN (não se aplica)" em vez de deixar pendente.
  - Proponha que o verificador pare de cobrar ISBN desses tipos.
- **Sem data (31) e sem autor (7):** busque na fonte original.
- **Itens já tentados:** use `data/pendentes_internet.csv` para não repetir buscas que já falharam com o mesmo método. Tente variações, como título sem subtítulo, título em outro idioma ou primeiro autor mais ano.

### 4. Decisão humana: preparar, não decidir sozinho
- **Títulos repetidos (72):** compare os registros e diga se é duplicata real (mesmo trabalho) ou se são trabalhos diferentes com título igual.
- **Outros casos:** os títulos muito curtos (11), os erros (páginas invertidas, ISBN inválido, ano impossível, arquivo que não é PDF) e os 120 casos de `correcoes_pendentes.csv`.
- **Como entregar:** monte uma lista com a sua recomendação em `data/decisoes_para_revisar.csv` e me mostre antes de aplicar.

### 5. Finalizar
1. Rode `python -P scraper/verifica_referencias.py` e depois `python -P scraper/build.py`.
2. Atualize `painel_repositorio.html` com as colunas "antes do scraping", "antes deste trabalho" e "agora". Atualize também `data/LEIAME_DADOS.md`.
3. Abra uma página de trabalho com PDF novo no navegador, por exemplo `http://localhost:8765/repositorio/trabalho.html?ct=ID`. Confira se o download funciona, inclusive pelo endereço público.
4. Faça um resumo final com números de antes e depois, quantos PDFs novos foram encontrados, o que ficou pendente e por quê.

## Observações
- **Tarefas longas** (buscas e downloads) devem rodar numa aba do Terminal, para não pararem se a sessão terminar. Elas também precisam poder ser retomadas: pulam o que já foi feito e usam cache.
- **Espaço em disco:** os PDFs ocupam cerca de 3 GB hoje. Avise se o total for passar muito disso.
- **Comece por aqui:** leia os arquivos acima e me mostre o plano com a estimativa de tempo de cada etapa, antes de executar.
