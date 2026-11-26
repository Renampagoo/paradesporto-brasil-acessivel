# Prompts das imagens do site — versão 2 (Google AI Studio)

Esta versão é mais simples que a anterior, que deixou as imagens poluídas:
- **sem pessoas**;
- **sem círculos coloridos atrás**;
- **fundo branco liso**;
- **mesmo estilo da imagem do Início** (mapa do Brasil em rede).

A imagem do Início já está pronta. As imagens do Accessercise ficam com a marca real do app e não serão geradas.

## Como usar no Google AI Studio

1. **Modelo:** Gemini 3 Pro Image ("Nano Banana Pro"). **Proporção:** 16:9. **Resolução:** 2K.
2. **System instructions:** cole o **bloco de estilo** abaixo.
3. **Referência:** em **todo** pedido, anexe o arquivo [referencia-estilo.png](referencia-estilo.png) (é a imagem do
   Início sem os círculos) e cole o prompt da imagem. Todos os prompts já começam com *"Same style as the reference
   image"*.
4. **Variações:** gere 2 a 4 e baixe a melhor em PNG, com pelo menos 1600 px de largura.
5. **Nome do arquivo:** salve com o nome indicado (ex.: `repositorio.png`) e me envie.

**Se vier errado, peça:**
- poluída ou com muita coisa: *"Simpler: fewer elements, bigger main object, more empty white space."*
- com pessoas ou mãos: *"Remove all people, faces, hands and human figures."*
- com círculos ou manchas no fundo: *"Plain pure white background, no circles, no blobs, no shapes behind."*
- com texto: *"Remove all text, letters, numbers and logos."*

---

## Bloco de estilo (cole em System instructions)

```
You create minimal flat vector illustrations for an accessible Brazilian university website about parasport.
Always match the style of the attached reference image (a map of Brazil covered by a network of nodes).

STYLE
- Flat vector, simple geometric shapes, no gradients, no shadows, no 3D, no textures, no glow.
- Main shapes filled with ONE solid color and outlined in dark green-black #0b2f08 with a uniform, rounded stroke.
- Signature motif: a light network of small round nodes (blue #004aad, green #339b74, orange #ec501b, with a thin
  light outline) connected by thin straight lines, plus a few tiny yellow #ffdf00 dots. Keep the network subtle.
- Palette ONLY: #004aad, #ec501b, #339b74, #23704F, #6b8158, small #ffdf00 accents, #0b2f08, white.

COMPOSITION
- Landscape 16:9. ONE large main object, centered, plus at most two or three small supporting elements.
- Minimal and clean: at least 40% empty space, wide safe margins on all sides.
- Background: plain pure white (#FFFFFF). NO circles, NO blobs, NO decorative shapes, NO patterns behind.

STRICTLY FORBIDDEN
- No people, no faces, no hands, no bodies, no human silhouettes or figures of any kind.
- No text, letters, numbers or readable labels. No logos or brand marks (no YouTube, Instagram, Spotify, university
  logos). No flags. No watermark.
```

---

## 1. Sobre: `projeto.png`
**Onde aparece:** topo da aba Sobre e card "Sobre" no Início. **Cor dominante:** azul.
**Ideia:** o projeto como rede do conhecimento pelo Brasil.

```
Same style as the reference image. Main object: a large clipboard with a blank document (only lines, no text),
filled in blue #004aad with dark green-black outline. Supporting elements: a small graduation cap on the top corner
of the clipboard, and a small simplified map of Brazil in green #23704F beside it, with a few network nodes on the
map connected by thin lines to the clipboard. Plain white background, no people.
```
**Texto alternativo (opcional):** "Prancheta do projeto ligada por uma rede de pontos a um pequeno mapa do Brasil."

## 2. Repositório: `repositorio.png`
**Onde aparece:** topo do Repositório e card "Repositório" no Início. **Cor dominante:** azul.
**Ideia:** biblioteca digital organizada.

```
Same style as the reference image. Main object: a stylized bookshelf with about eight upright books of different
heights, filled in blue #004aad and green #339b74 with dark green-black outlines. Two book spines show a tiny simple
pictogram: a goalball ball and a boccia ball. Supporting elements: a large magnifying glass leaning on the right side
of the shelf, and small network nodes rising from the top of the books, connected by thin lines, as if the books
became data. Plain white background, no people.
```
**Texto alternativo (opcional):** "Estante de livros com lupa; dos livros sai uma rede de pontos conectados."

## 3. Produção: `producao.png`
**Onde aparece:** topo da Produção e card "Produção" no Início. **Cor dominante:** laranja.
**Ideia:** livros e formatos acessíveis.

```
Same style as the reference image. Main object: a large open book, pages white with simple lines, cover in orange
#ec501b with dark green-black outline. Supporting elements, small and connected to the book by thin network lines:
a pair of headphones (audio description), a document icon with a folded corner (no letters on it), and a small
video screen with a play button (accessible video). Plain white background, no people, no hands.
```
**Texto alternativo (opcional):** "Livro aberto ligado a ícones de fones de ouvido, documento e vídeo."

## 4. Projetos: `projetos.png`
**Onde aparece:** topo da aba Projetos. **Cor dominante:** roxo, laranja e azul, em equilíbrio.

```
Same style as the reference image. Three medium-size icons in a horizontal row, evenly spaced: (1) a smartphone
whose screen shows a simple dumbbell symbol, filled purple #8054E6; (2) a game controller filled orange #ec501b;
(3) a document with a small bar chart, filled blue #004aad. All with dark green-black outlines. A thin network line
with small nodes connects the three icons. Plain white background, no people.
```

## 5. Gamificação: `gamificacao.png`
**Onde aparece:** topo da Gamificação e card na aba Projetos. **Cor dominante:** laranja.

```
Same style as the reference image. Main object: a large game controller filled orange #ec501b with dark green-black
outline and white buttons. Supporting elements: behind it, a winding path made of network nodes connected by thin
lines (like game levels), with one small star along the path and a small trophy at the end of the path. Plain white
background, no people.
```

## 6. PPC: `ppc.png`
**Onde aparece:** topo da página do PPC e card na aba Projetos. **Cor dominante:** azul.

```
Same style as the reference image. Main object: a large document (only lines, no text) filled white with blue
#004aad header area and dark green-black outline, with a large magnifying glass over it. Supporting elements: a small
simplified map of Brazil in green #23704F with a few network nodes (universities) connected by thin lines to the
document, and a small three-bar chart. Plain white background, no people.
```

## 7. Login: `login.png`
**Onde aparece:** topo da página Login. **Cor dominante:** azul.

```
Same style as the reference image. Main object: a large open padlock inside a shield shape, shield filled blue
#004aad, padlock white, both with dark green-black outlines. Supporting elements: a few network nodes around the
shield connected by thin lines, suggesting secure access to a network. Plain white background, no people.
```

## 8. Trilhas: `trilhas.png`
**Onde aparece:** topo da página Trilhas. **Cor dominante:** laranja.

```
Same style as the reference image. Main object: a winding trail drawn as a thick line from bottom left to top right,
made of network nodes (blue, green, orange) connected by line segments, like a game level map. At the start of the
trail, a medium game controller icon filled orange #ec501b; at the end, a small flag on a pole. Plain white
background, no people.
```

## 9. Canais digitais: `digital.png`
**Onde aparece:** ilustração da seção "Canais digitais" no Início. **Cor dominante:** verde.

```
Same style as the reference image. Main object: a large smartphone filled green #339b74 with dark green-black
outline and a white screen. On the screen, four simple generic icons in a 2x2 grid: a microphone, a play button, a
photo camera and a dumbbell. Small network nodes come out of the phone, connected by thin lines. No brand logos.
Plain white background, no people.
```

## 10. Números: `numeros.png`
**Onde aparece:** ilustração da seção de números no Início. **Cor dominante:** azul.

```
Same style as the reference image. Main object: a bar chart with four bars rising from left to right, filled blue
#004aad, green #339b74, orange #ec501b and olive #6b8158, with dark green-black outlines. A network node sits on top
of each bar and the nodes are connected by a thin line going up, ending in a small upward arrow. No numbers, no axis
labels. Plain white background, no people.
```

## 11. Card Podcast: `podcast.png`
**Onde aparece:** card "Podcast" no Início (cartão azul). **Cor dominante:** azul.

```
Same style as the reference image. A single large podcast microphone on a small stand, centered, filled blue #004aad
with dark green-black outline, with two curved sound waves on each side. Two small network nodes connected by a
thin line in one corner. Plain white background, no people, no logos.
```

## 12. Card YouTube: `youtube.png`
**Onde aparece:** card "Canal Paradesporto Acessível" no Início (cartão laranja). **Cor dominante:** laranja.

```
Same style as the reference image. A single large rounded video screen, centered, filled orange #ec501b with dark
green-black outline and a white play triangle in the middle (a generic video player, NOT the YouTube logo). Two small
network nodes connected by a thin line in one corner. Plain white background, no people.
```

## 13. Card Instagram: `instagram.png`
**Onde aparece:** card "@paradesporto_br" no Início (cartão amarelo). **Cor dominante:** amarelo/dourado.

```
Same style as the reference image. A single large simple photo camera, centered, body filled golden yellow #E0B000
with dark green-black outline, a round white lens with a dark green-black ring and a small flash dot (a generic
camera, NOT the Instagram logo). Two small network nodes connected by a thin line in one corner. Plain white
background, no people.
```

---

## Depois de gerar

Me envie os PNGs com os nomes acima. Eu vou:
- colocar os arquivos em `frontend/src/tema/ilustra/`;
- ajustar o gerador para usar PNG;
- criar o topo com imagem em Login e Trilhas;
- encaixar o fundo branco nas faixas coloridas;
- conferir no computador e no celular e publicar sem derrubar o site.
