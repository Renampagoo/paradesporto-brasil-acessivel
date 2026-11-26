# Guia de design — Paradesporto Brasil + Acessível

Padrão visual e de escrita para todas as produções do projeto: site, slides, banners, manuais, posts e relatórios.
Os valores abaixo vêm do site (`frontend/src/tema/pd.css` e `backend/gerador/modelo_svg.py`). Se mudar algo lá, atualize aqui.

---

## 1. Princípios

1. **Acessível primeiro.** Tudo segue a WCAG 2.2 nível AA. Se uma escolha estética prejudica a leitura, a leitura vence.
2. **A pessoa no centro.** Fale de "pessoa com deficiência" e de caminhos possíveis, não de superação.
3. **Claro e direto.** Frases curtas, uma ideia por frase, voz ativa.
4. **Fiel ao modelo.** O Modelo de Desenvolvimento Paradesportivo (MDP) nunca é redesenhado nem simplificado (ver seção 7).

---

## 2. Cores

### Paleta principal

| Nome | Hex | Uso |
|---|---|---|
| Azul | `#004aad` | Cor de destaque principal, links, botões |
| Laranja | `#ec501b` | Destaques, chamadas, contorno de foco |
| Verde | `#339b74` | Destaques secundários, conteúdo digital |
| Oliva | `#6b8158` | Detalhes e apoio |
| Amarelo | `#ffdf00` | Detalhes pequenos; **nunca para texto** |
| Tinta (verde-noite) | `#0b2f08` | Texto principal, cabeçalho e rodapé |
| Papel | `#f0f1f6` | Fundo de seções alternadas |
| Branco | `#ffffff` | Fundo padrão |

### Versões para texto (contraste garantido sobre branco)

Use estas quando a cor for **texto** ou ícone pequeno:

| Cor | Para texto use | Contraste sobre branco |
|---|---|---|
| Laranja | `#B83A0E` | ≥ 4,5:1 |
| Azul | `#004aad` | ≥ 4,5:1 |
| Verde | `#23704F` | ≥ 4,5:1 |
| Oliva | `#566B45` | ≥ 4,5:1 |
| Cinza | `#4D4D4D` | ≥ 4,5:1 |

### Fundos claros (para cartões e etiquetas)

| Nome | Hex |
|---|---|
| Laranja-claro | `#FDEBE3` |
| Azul-claro | `#E1EAF6` |
| Verde-claro | `#E2F2EB` |
| Linha / divisória | `#DCDEE6` |
| Borda de campo de formulário | `#6B6B6B` |

### Regras

- Texto comum precisa de contraste **mínimo de 4,5:1**; texto grande (24 px, ou 18,7 px em negrito), de **3:1**.
- Nunca use só a cor para passar informação: junte um texto, um ícone ou um número.
- Amarelo e laranja puro (`#ec501b`) não servem para texto pequeno sobre branco.
- **Exceções:** logos de parceiros e o desenho do MDP mantêm as cores próprias.

---

## 3. Tipografia

| Papel | Fonte | Alternativas | Uso |
|---|---|---|---|
| Títulos | **Anton** | Impact, Arial Narrow | Títulos, números de destaque; sempre em MAIÚSCULAS |
| Texto | **Arimo** | Arial | Corpo, botões, legendas, tabelas |

Ambas são gratuitas (Google Fonts).

### Escala (site)

| Elemento | Tamanho |
|---|---|
| H1 | 38 a 68 px (cresce com a tela) |
| H2 | 28 a 44 px |
| H3 | 22 px |
| Texto | 16 a 18 px, entrelinha 1,6 |
| Legenda / etiqueta | 12 a 14 px, MAIÚSCULAS, espaçamento 0,1 em |

### Para impressos e slides

- Corpo de texto em impresso: **mínimo 11 pt**. Em slides: **mínimo 24 pt**.
- Linhas de até ~70 caracteres.
- Alinhe à esquerda; **não justifique** (cria buracos que atrapalham a leitura).
- Evite itálico em blocos longos e texto todo em maiúsculas fora dos títulos.

---

## 4. Forma e espaço

| Item | Valor |
|---|---|
| Cantos de cartões e caixas | 16 px |
| Cantos de botões e campos | 10 px |
| Etiquetas (pílulas) | totalmente arredondadas |
| Sombra leve | `0 1px 2px rgba(11,47,8,.06), 0 4px 16px rgba(11,47,8,.07)` |
| Largura máxima de conteúdo | 1200 px |
| Margem lateral no celular | 16 px |

---

## 5. Componentes

- **Botão principal:** fundo tinta ou azul, texto branco, cantos 10 px. Botão secundário: fundo branco com borda.
- **Etiqueta (pílula):** fundo claro da cor (ex.: azul-claro) + texto tinta, MAIÚSCULAS pequenas. Categorias: Conteúdo = azul, Digital = verde, Destaque = laranja.
- **Cartão:** fundo branco, cantos 16 px, sombra leve, ilustração no topo.
- **Seções:** alternam fundo branco e papel; seções de destaque podem usar faixa escura (tinta) com texto branco.
- **Números de destaque:** valor em Anton grande, rótulo em MAIÚSCULAS pequenas acima, explicação curta abaixo.

---

## 6. Ilustrações, ícones e imagens

- Ilustrações planas, com as cores da paleta e contorno simples.
- Ícones de traço arredondado, espessura uniforme.
- Fotos e ilustrações de pessoas mostram pessoas com deficiência como protagonistas, em ação, com diversidade.
- **Texto alternativo é obrigatório** em toda imagem com conteúdo:
  - descreva o que importa (quem, o quê, texto escrito na imagem);
  - se o texto da imagem estiver em outro idioma, diga isso (ex.: "título em português");
  - imagens só decorativas ficam sem descrição (`alt=""`).
- Capas de publicação: proporção ~0,72 (largura ÷ altura).

---

## 7. O Modelo de Desenvolvimento Paradesportivo (MDP)

O desenho do modelo é parte do conteúdo científico. **Não altere estrutura, posições ou cores.**

### Cores do desenho

| Parte | Hex |
|---|---|
| "P" — Paradesporto de participação | `#F0B800` |
| Letramento motor | `#D23F28` |
| Iniciação paradesportiva | `#0878C8` |
| Excelência paradesportiva | `#00A810` |
| Reabilitação (barra) | `#E04830` |
| Desenvolvimento motor (barra) | `#F0B800` |
| Primeiro contato (barra) | `#FFFFFF` |
| Classificação paradesportiva (barra) | `#2E3236` |
| Rótulos (fundo) / texto escuro | `#1C1F23` |

### Regras do desenho

- **Versões:** congênita (8 etapas) e adquirida (7 etapas). Sempre indique qual é.
- **Trilha amarela** começa na bola da etapa 1 e termina na última bola.
- **"Alinhado a uma etapa"** = sobre a reta que vai do número da etapa até o centro do P.
- **Adquirida** (4 barras, de fora para dentro):
  - Reabilitação: etapa 1 → 7, cor constante, sem degradê.
  - Primeiro contato: etapa 1 → 7, do mais denso para o menos denso.
  - Classificação paradesportiva: etapa 4 → 7, do menos denso para o mais denso.
  - Desenvolvimento motor: etapa 1 → 7, do menos denso para o mais denso.
- **Congênita** (2 barras):
  - Primeiro contato: etapa 1 → 8, do mais denso para o menos denso.
  - Classificação paradesportiva: etapa 4 → 8, do menos denso para o mais denso.
- "Iniciação paradesportiva" fica inteira dentro do azul, em no máximo 2 linhas.
- Rótulos: retângulo escuro com texto branco, mesmo espaço à esquerda e à direita.
- Textos brancos sobre o amarelo levam contorno escuro, para manter a leitura.
- Use o modelo o maior possível no espaço disponível.
- Fonte: Anton em todo o desenho.

### Nomes oficiais

| Português | Inglês | Espanhol |
|---|---|---|
| Paradesporto de participação | Participation para sport | Participación en para-deporte |
| Letramento motor | Motor literacy | Alfabetización motriz |
| Iniciação paradesportiva | Para sports initiation | Iniciación para-deportiva |
| Excelência paradesportiva | Para sports excellence | Excelencia para-deportiva |
| Primeiro contato | First involvement | Primer contacto |
| Classificação paradesportiva | Para sport classification | Clasificación para-deportiva |
| Deficiência precoce / tardia | Early / Late disability | Discapacidad precoz / tardía |

---

## 8. Escrita

- **Termos:** "pessoa com deficiência" (nunca "portador", "deficiente" como substantivo ou "pessoa especial"); "paradesporto"; "atleta" só quando a pessoa compete — no geral, "pessoa".
- **Tom:** acolhedor, técnico sem jargão, sem tom de superação ou pena.
- **Formato:** frases curtas; listas para passos; títulos que dizem o conteúdo.
- **Siglas:** escreva por extenso na primeira vez — Modelo de Desenvolvimento Paradesportivo (MDP).
- **Idiomas:** produções principais em português, inglês e espanhol. O modelo também existe em francês, guarani e Libras.
- **Datas e números:** 22/11/2026; milhar com ponto (6.573).

---

## 9. Acessibilidade (checklist rápido — WCAG 2.2 AA)

- [ ] Contraste de texto ≥ 4,5:1 (texto grande ≥ 3:1).
- [ ] Informação nunca só pela cor.
- [ ] Toda imagem com conteúdo tem texto alternativo.
- [ ] Títulos em ordem (H1 → H2 → H3), um único H1 por página/documento.
- [ ] Links e botões com nome claro ("Abrir PDF — título", não "clique aqui").
- [ ] Áreas clicáveis com pelo menos 24 × 24 px.
- [ ] Funciona no teclado, com foco visível (contorno laranja).
- [ ] Conteúdo cabe em 320 px de largura sem rolar para o lado.
- [ ] Vídeos com legenda ou Libras; áudio com transcrição.
- [ ] PDFs com marcação (tags), idioma definido e ordem de leitura correta.
- [ ] Idioma declarado em cada trecho de outro idioma.

---

## 10. Marcas e apoio

- Logo do projeto: Paradesporto Brasil + Acessível, sempre com área de respiro ao redor e sem distorcer.
- Logos de apoio em **ordem alfabética**: CAPES, FAPESP, Ministério do Esporte.
- Realização: Unifesp.
- Em fundo escuro, use as versões brancas dos logos; em fundo claro, as coloridas.
