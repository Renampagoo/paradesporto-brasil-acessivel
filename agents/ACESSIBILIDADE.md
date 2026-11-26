# Acessibilidade — instruções para agentes

O site segue a **WCAG 2.2 nível AA**. Este é um projeto sobre pessoas com deficiência: acessibilidade não é opcional.
Toda mudança de HTML, CSS ou JS passa por esta lista antes de ser dada como pronta.

## 1. Contraste (1.4.3 e 1.4.11)

- **Texto comum:** pelo menos **4,5:1**. Texto grande (24 px, ou 18,7 px em negrito): pelo menos **3:1**.
- **Componentes e ícones que transmitem informação** (borda de campo, foco, ícone sem texto): pelo menos **3:1**.
- **Combinações já aprovadas:**
  - branco sobre `--pd-azul`, `--pd-laranja-texto`, `--pd-verde-texto`, `--pd-roxo-texto` ou `--pd-noite`;
  - `--pd-tinta` sobre amarelo ou sobre qualquer fundo claro;
  - versões `-texto` sobre branco ou sobre o fundo claro da mesma cor.
- **Combinações reprovadas:**
  - branco sobre laranja vivo `#ec501b` em texto pequeno (3,6:1);
  - texto amarelo;
  - cinza claro de placeholder (use `#616161`).
- **Estados:** confira o contraste também no `:hover` e no `:focus`, e não só no estado normal.
- **Verificação:** com `getComputedStyle` no navegador. Ao criar uma cor, deixe o contraste num comentário no CSS.

## 2. Teclado e foco (2.1.1, 2.4.3, 2.4.7, 2.4.11)

- **Teclado:** tudo que funciona com o mouse precisa funcionar com Tab, Enter, Espaço e Esc.
- **Foco visível:** use o padrão do site (`:focus-visible`, contorno de 3 px). Nunca use `outline: none` sem substituto.
- **Ao redesenhar parte da página com JS** (filtros, listas), devolva o foco ao mesmo elemento. Veja `desenhaFacetas`
  em `pd-repositorio.js`.
- **Esc** limpa campos de pesquisa dos filtros. **Enter** não deve enviar formulário por engano.

## 3. Semântica e leitores de tela (1.3.1, 4.1.2)

- **Títulos em ordem:** um `h1` por página, depois `h2` e `h3`, sem pular níveis. Toda `faixa` com título usa
  `aria-labelledby`.
- **Elementos nativos:** `<button>` para ações, `<a>` para navegação, `<fieldset>`/`<legend>` para grupos de filtros
  e `<label for>` em todo campo.
- **Rótulos:** se o rótulo não pode aparecer, use `class="sr-only"` (como nos campos "Pesquisar em Autor").
- **Estados:**
  - `aria-expanded` em botões que abrem e fecham;
  - `aria-pressed` em botões de alternar;
  - `aria-current="page"` no item de menu ou botão da página atual.
- **Mudanças dinâmicas** (contagem de resultados, itens encontrados): anuncie numa região
  `role="status" aria-live="polite"`, com atraso (debounce) para não falar a cada tecla.
- **Ícones SVG decorativos:** `aria-hidden="true" focusable="false"`.
- **Links que abrem em nova aba:** `target="_blank" rel="noopener"` e o aviso
  `<span class="sr-only"> (abre em nova aba)</span>`, nos 3 idiomas.

## 4. Imagens e mídia (1.1.1, 1.2)

- **Imagem decorativa:** `alt=""`; o gerador põe `aria-hidden`.
- **Imagem com conteúdo:** `alt` descrevendo o que importa, **nos 3 idiomas**. Ex.: a imagem do Início, "Mapa do
  Brasil formado por uma rede de pontos conectados, com o símbolo internacional de acessibilidade no centro."
- **Texto dentro de imagem:** a informação precisa existir também em texto (o Modelo tem a alternativa em texto em
  `modelo.json`).
- **Vídeos e áudios:** legendas, Libras ou transcrição quando houver; não remova as versões acessíveis existentes.

## 5. Tamanho, toque e reflow (1.4.4, 1.4.10, 1.4.12, 2.5.8)

- **Alvos de toque:** pelo menos **24×24 px** (botões do site: 40 a 48 px de altura; caixas de seleção: 24 px).
- **Reflow:** sem rolagem horizontal em **320 a 375 px**. Textos longos quebram linha (`overflow-wrap`), e etiquetas
  (`.pilula`) quebram no celular.
- **Unidades:** use `rem` para fontes. Não fixe altura em caixas de texto, para não cortar com zoom de 200%.

## 6. Cor e informação (1.4.1)

- **A cor nunca é o único sinal.** Filtros ativos têm texto ("Modalidade esportiva: Bocha"), e estados têm ícone ou
  texto além da cor.

## 7. Idioma e texto (3.1)

- **Idioma da página:** `<html lang>` correto (pt-BR, en, es). Trechos em outro idioma, quando relevante, levam `lang`.
- **Linguagem:** simples e direta. Siglas são explicadas na primeira vez (ex.: "Comitê Paralímpico Brasileiro (CPB)").
- **Termos:** "pessoa com deficiência" (nunca "portador" ou "deficiente" como substantivo); "paradesporto" e
  "paralímpico" (sem "o").

## 8. Movimento (2.3.3)

- **Animações** (contagem de números, transições) respeitam `prefers-reduced-motion`. O CSS já trata isso; mantenha
  ao criar animações novas.

## 9. Checklist rápido antes de entregar

- [ ] Contraste AA em todos os estados (normal, hover, foco).
- [ ] Navegação completa por teclado, com foco visível e sem armadilha de foco.
- [ ] Rótulos em todos os campos; `alt` correto em todas as imagens.
- [ ] Títulos em ordem; ARIA só onde o HTML nativo não resolve.
- [ ] Sem rolagem horizontal em 375 px; zoom de 200% sem cortar texto.
- [ ] Textos novos em pt-br, en e es, incluindo `alt`, `aria-label` e `sr-only`.
- [ ] Mudanças dinâmicas anunciadas (`aria-live`) quando o usuário precisa saber.
