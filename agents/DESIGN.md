# Design — instruções para agentes

O guia completo é o [DESIGN.md](../DESIGN.md) da raiz. Este arquivo resume o que um agente precisa seguir e as
decisões que o usuário já tomou. **Não reverta essas decisões sem ele pedir.**

## 1. Tokens: use sempre as variáveis de `frontend/src/tema/pd.css`

| Uso | Variável | Hex |
|---|---|---|
| Azul (destaque principal, links, botões) | `--pd-azul` / `--pd-azul-texto` | `#004aad` |
| Laranja (chamadas, destaque, foco) | `--pd-laranja` · texto: `--pd-laranja-texto` | `#ec501b` · `#B83A0E` |
| Verde | `--pd-verde` · texto: `--pd-verde-texto` | `#339b74` · `#23704F` |
| Oliva | `--pd-oliva` · texto: `--pd-oliva-texto` | `#6b8158` · `#566B45` |
| Roxo (Accessercise) | `--pd-roxo` · texto: `--pd-roxo-texto` | `#8054E6` · `#6B3FD4` |
| Amarelo (só detalhes; **nunca texto**) | `--pd-amarelo` | `#ffdf00` |
| Tinta / verde-noite (texto, cabeçalho, rodapé) | `--pd-tinta`, `--pd-noite` | `#0b2f08` |
| Fundos claros | `--pd-azul-claro`, `--pd-verde-claro`, `--pd-laranja-claro`, `--pd-roxo-claro`, `--pd-amarelo-claro`, `--pd-papel` | — |

- **Cor como texto ou ícone pequeno:** use a versão `-texto`. A cor "viva" fica para barras, bordas, pontos e áreas.
- **Hex solto:** não crie hex novo sem necessidade. Se precisar de uma cor nova, crie a variável em `:root`, com um
  comentário dizendo o contraste.

## 2. Tipografia

- **Títulos:** Anton, peso **400** (nunca 700: fica com negrito falso), em MAIÚSCULAS, na cor `--pd-tinta`.
- **Texto:** Arimo.
- **Títulos do Modelo (MDP):** mesma fonte e cor dos `h2`, em preto (`--pd-tinta`).

## 3. Componentes e padrões já existentes (reaproveite)

- **Faixas de seção:** `faixa(conteudo, tema)` em `build.py`, com os temas `branco`, `papel`, `azul`, `verde`,
  `laranja` e `escura`. Alterne as cores e evite duas faixas iguais seguidas, salvo `branco`, que ganha linha divisória.
- **Topo da página:** `heroi(...)`, com ilustração decorativa opcional (`ilustra=`).
- **Cartão-link:** `destino(...)`. Com `destaque=True` ganha borda e etiqueta na cor do cartão (usado nos Canais
  digitais).
- **Números de destaque:** `numero(rotulo, valor, sub, cor, lang)`, dentro de `.numeros`.
- **Outros:** botões `.botao`, `.botao--azul`, `.botao--laranja`, `.botao--claro`, `.botao--mini`; etiqueta
  `.pilula` + `.pilula--cor`; cartão `.cartao`.
- **Páginas "Em construção":** `build_construcao(...)` (Login, Trilhas) ou o mesmo padrão de `build_jogos`.

## 4. Decisões do usuário (respeite)

- **Início:**
  - topo com **fundo branco** e a imagem `ilustra/inicio.svg` (mapa do Brasil em rede com o símbolo de
    acessibilidade), sem fundo próprio;
  - a imagem aparece também no celular.
- **Canais digitais:** cada cartão com cor própria: Podcast azul, YouTube laranja, Instagram amarelo e Accessercise
  **roxo/lilás**, a cor da marca do app. As ilustrações seguem a cor do cartão.
- **Cabeçalho:**
  - não tem o símbolo da UNIFESP, que fica só no rodapé;
  - tem os botões **Login** (contorno) e **Trilhas** (laranja, em destaque, com ícone de controle de videogame);
  - o nome é só "Trilhas".
- **Repositório:**
  - os títulos dos filtros ficam **todos iguais: faixa azul (`--pd-azul`) com letra branca**;
  - cada filtro de lista tem campo de pesquisa;
  - existe o filtro "Modalidade esportiva".
- **Modelo (MDP):**
  - o desenho é conteúdo científico: não altere estrutura, posições nem cores (ver DESIGN.md §7);
  - os selos numerados ficam brancos, sem contorno preto;
  - as camadas são clicáveis.
- **Removido a pedido:** submenu em Produção, lista lateral das camadas, "Camada N de 4", links "Ler o capítulo"
  (o livro só aparece no fim da página MDP) e a seção "Participação e excelência". **Não recoloque.**

## 5. Ilustrações

- **Estilo:** plano, com cores da paleta, traço arredondado de espessura uniforme, sem degradê e sem sombra.
- **SVGs de `frontend/src/tema/ilustra/`:**
  - geralmente têm um `<rect>` de fundo e círculos decorativos; ao mudar a cor do cartão, mude também o fundo e os
    detalhes do SVG;
  - o `viewBox` deve começar em `0 0`, para o gerador pôr `width` e `height`.
- **Imagem decorativa** recebe `alt=""`. Imagem com conteúdo precisa de texto alternativo nos 3 idiomas.
- **Logos de parceiros e o desenho do MDP** mantêm as cores originais.

## 6. Layout

- **Larguras:** testar em 375 px (celular), 800 px e desktop; nunca deixar rolagem horizontal.
- **Grades:** usar `grade`, `grade--2` e `grade--3` e as classes existentes antes de criar CSS novo.
- **CSS novo:** perto do componente relacionado em `pd.css`, depois da regra base que ele modifica.
