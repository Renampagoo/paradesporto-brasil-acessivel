# AGENTS.md — instruções para agentes de IA neste projeto

Site **Paradesporto Brasil + Acessível** (UNIFESP). Leia este arquivo inteiro antes de mudar qualquer coisa.
Antes de mexer em visual, leia também [agents/DESIGN.md](agents/DESIGN.md). Antes de mexer em HTML, CSS ou JS,
leia [agents/ACESSIBILIDADE.md](agents/ACESSIBILIDADE.md).

## 1. Regras de ouro (nunca quebre)

1. **O site está no ar e não pode cair.** Ele é público por um túnel cloudflared que aponta para `127.0.0.1:8765`.
   - Nunca pare, reinicie nem ocupe a porta **8765** sem autorização explícita do usuário. Se o túnel reiniciar, o
     endereço público muda.
   - Teste sempre no backend de teste, na porta **8766**.
   - Não use `preview_start` com o nome `gemeo-offline`, porque ele sobe na 8765. Neste ambiente, `preview_start`
     por nome já chegou a iniciar a configuração de outro projeto na 8765. Depois de usar, confira a porta e o processo.
2. **Tudo fica local.** Não faça `git init`, commit nem push, e não publique nada fora daqui sem o usuário pedir.
3. **Em dúvida, pergunte.** O usuário prefere ser consultado a receber algo que não pediu. Não invente conteúdo
   institucional: nomes, números, datas, parcerias e cargos precisam vir dos dados ou do usuário.
4. **Responda em português do Brasil**, em linguagem simples.
5. **Privacidade:**
   - nunca abra `documentos_historico/**/Senhas*` nem arquivos de credenciais;
   - não copie dados pessoais (CPF, telefone, e-mail, dados bancários, listas de contato) para o site ou para respostas.

## 2. Estrutura

```
backend/            Python: API Flask, servidor, gerador do site e BASE DE DADOS
  app/              API (/api/...), entrega dos arquivos, segurança
  data/             JSON/CSV — fonte da verdade do conteúdo (ver backend/data/LEIAME_DADOS.md)
  gerador/build.py  gera as páginas em frontend/site a partir de backend/data + frontend/src
  tests/            testes (unittest): rode depois de mexer no backend
frontend/
  src/tema/pd.css   CSS único do site
  src/tema/ilustra/ ilustrações SVG (copiadas para frontend/site/img/ilustra)
  src/js/pd*.js     scripts (pd-repositorio.js = busca, filtros e ficha do repositório)
  site/             SAÍDA GERADA: nunca edite à mão
site/               CÓPIA CONGELADA que o servidor antigo (porta 8765) entrega hoje
servidor/           servidor antigo, túneis, scripts de início e de troca para o backend
documentos_historico/  arquivo do projeto (cerca de 20 GB, só leitura; ignore vídeo, áudio e imagens)
```

- **Conteúdo e textos:** em `backend/data/*.json` (ex.: `historia.json`, `modalidades.json`, `mdp.json`) ou nos
  dicionários de texto de `build.py` (`UI`, `ui_repo`, `PROJETOS_TXT`, `CONSTRUCAO_TXT`…). Todo texto existe em
  **pt-br, en e es**. Ao mudar um, mude os três.
- **Páginas geradas:** `index.html`, `index.en.html`, `index.es.html` (sufixo do idioma antes de `.html`).

## 3. Fluxo de trabalho padrão

1. Edite a **fonte**: `backend/data`, `backend/gerador/build.py`, `frontend/src/...`.
2. Gere o site: `python -P backend/gerador/build.py` (escreve em `frontend/site`; não afeta a cópia no ar).
3. Confira no navegador em `http://127.0.0.1:8766/...`, com `?r=N` no fim da URL para fugir do cache. Leia o console
   e veja o resultado no computador e no celular (375 px), sem rolagem horizontal.
4. Se mexeu no backend: `cd backend/tests && python -m unittest discover -s . -p "test_*.py"` (precisa passar tudo).
5. **Leve ao site no ar** só se o usuário pediu, ou se a tarefa é uma mudança visível que ele espera ver publicada.
   Siga a seção 4.
6. Confira pelo endereço público, que está em `servidor/endereco-publico.txt`. O arquivo tem **BOM UTF-8**; remova
   antes de usar: `sed 's/^\xEF\xBB\xBF//' servidor/endereco-publico.txt`.

## 4. Atualizar o site no ar sem derrubar

O servidor da 8765 entrega a pasta `site/`, uma cópia congelada da estrutura antiga. Nela, o repositório lê os dados
de `site/data/*.js`, e não da API. A troca definitiva para o backend é feita por `servidor/trocar-para-backend.ps1`,
**só com autorização**.

Para publicar uma mudança:

- **Copie só os arquivos alterados** de `frontend/site/X` para `site/X`, de forma atômica: copie para `X.novo` e
  depois use `os.replace`.
- **Nunca copie `frontend/site` inteiro por cima de `site/`.** As páginas novas do repositório usam `pd-dados.js` e a
  API, que a cópia antiga não tem.
- **Cabeçalho mudou?** Substitua só o bloco `<header class="topo">…</header>` em todas as páginas de `site/`,
  pegando o bloco da página correspondente em `frontend/site`.
- **Textos do repositório mudaram?** Substitua só o `<script>window.PD_UI=…</script>` das páginas de
  `site/repositorio/` que carregam `pd-repositorio.js`, e copie `offline/pd-repositorio.js`.
- **Painel do repositório** (`repositorio/painel*.html`): na cópia antiga, troque o `<script src="../offline/pd-dados.js…">`
  por `../data/autores.js`, `../data/trabalhos.js` e `../offline/pd-painel.js`, porque lá não existe API.
- **CSS ou JS mudou?** Atualize o `?v=` em **todas** as páginas de `site/`: `css/pd.css?v=` e `pd-repositorio.js?v=`.
  Sem isso, quem já visitou continua com o arquivo antigo no cache do navegador.
- **Não mexa nas pastas grandes da cópia:** `site/repositorio/trabalhos`, `site/producao/conteudo` e `site/video`
  são junções para `frontend/site`.

## 5. Erros que já aconteceram (não repita)

| Erro | Como evitar |
|---|---|
| Regra nova em `pd.css` não fez efeito porque `.botao` vem depois no arquivo | Coloque modificadores (ex.: `.botao--x`) **depois** da regra base; confira com `getComputedStyle` |
| SVG novo sem `width`/`height` no `<img>` | `wh()` só lê `viewBox="0 0 L A"`; deixe o viewBox começando em `0 0` |
| Ilustração com fundo embutido se misturou com a faixa da seção | Os SVGs de `ilustra/` têm `<rect>` de fundo próprio; ajuste a cor dele junto com o cartão |
| Regex em JS corrompido ao editar com heredoc Python | Para texto com `\`, use a ferramenta Edit, ou confira com `repr()` depois de escrever |
| Navegador mostrando versão antiga | Acrescente `?r=N` na URL e confirme o `?v=` novo no HTML |
| Endereço público inválido no curl | Remova o BOM de `endereco-publico.txt` |
| Substituição em lote (`replace`) estragou trechos | Use `assert texto.count(antigo) == 1` antes de cada troca |
| Mudança feita só em pt | Sempre pt-br, en e es |
| Recurso que o usuário não pediu (submenu, lista lateral, textos extras) | Faça só o pedido; para coisa a mais, pergunte antes |

## 6. Testes e verificação mínima antes de dizer "pronto"

- O build rodou sem erro.
- A página abre em 8766 sem erro no console (erros antigos de CSP sobre `trabalho.html` em iframe já existiam).
- O visual foi conferido com screenshot ou `getComputedStyle`, e o contraste passa no AA (ver ACESSIBILIDADE).
- Testes do backend passando, quando o backend mudou.
- Se publicou: o endereço público responde 200 com a mudança e o repositório continua carregando.
- Diga ao usuário o que **não** foi verificado.
