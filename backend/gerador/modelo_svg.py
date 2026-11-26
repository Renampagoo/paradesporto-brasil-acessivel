"""
Modelo de Desenvolvimento Paradesportivo desenhado em HTML/SVG (sem imagem), com etapas e marcos
interativos e acessíveis (WCAG 2.2 AA). Usado por backend/gerador/build.py.

  componente(...)  bloco completo: troca Congênita/Adquirida, desenho e painel de explicação
  svg(...)         só o desenho (usado na página MDP, onde as abas já fazem a navegação)

O comportamento (teclado, cliques, painel) está em backend/gerador/offline/pd-modelo.js.
"""
import html
import json
import math
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data"
BAN = json.loads((DATA / "modelo_banners.json").read_text(encoding="utf-8"))
MDP = json.loads((DATA / "mdp.json").read_text(encoding="utf-8"))
E = lambda s: html.escape(str(s if s is not None else ""), quote=True)  # noqa: E731

# cores: tons escuros da paleta do guia, para o texto branco passar no contraste AA em qualquer tamanho
# cores do banner original; o vermelho foi escurecido o mínimo para o texto branco passar AA (4,69:1),
# o azul original já passa (4,63:1) e no verde o rótulo usa tinta escura (5,21:1)
COR = {"amarelo": "#F0B800", "letramento": "#D23F28", "iniciacao": "#0878C8", "excelencia": "#00A810",
       "tinta": "#1C1F23", "trilha": "#F0B800", "reab": "#E04830", "desenv": "#F0B800"}
FONTE = "Anton, Impact, 'Arial Narrow', sans-serif"
CX, CY, R = 470, 395, 262
LANG_DESC = {"pt": "pt-br", "en": "en", "es": "es"}
FASE_IDX = {"letramento": "letramento", "iniciacao": "iniciacao", "excelencia": "excelencia"}


FS_MARCO = 21  # letra dos rótulos dos marcos (a altura da etiqueta continua a de 18)
LIM_DIR = 1000  # os rótulos das etapas podem passar um pouco da borda do "P" (até aqui), para a letra crescer
R_REAB, R_CT, R_CL, R_DES = 212, 188, 164, 140  # adquirida
R_CT_C, R_CL_C = 200, 176  # congênita  # barras internas do P (de fora para dentro)


def _pt(a, r):
    return CX + r * math.cos(math.radians(a)), CY + r * math.sin(math.radians(a))


def _arco(r, a0, a1):
    x0, y0 = _pt(a0, r)
    x1, y1 = _pt(a1, r)
    grande = 1 if abs(a1 - a0) > 180 else 0
    return f"M{x0:.1f} {y0:.1f} A{r} {r} 0 {grande} 1 {x1:.1f} {y1:.1f}"


def _linhas(txt, max_c=15):
    """quebra em até 2 linhas, no espaço mais perto do meio."""
    if len(txt) <= max_c or " " not in txt:
        return [txt]
    meio = len(txt) / 2
    esp = [i for i, c in enumerate(txt) if c == " "]
    i = min(esp, key=lambda k: abs(k - meio))
    return [txt[:i], txt[i + 1:]]


# largura de uma letra MAIÚSCULA larga da Anton (em); usada quando a letra não está em _LARG_ESP
LARG_LETRA = 0.49
ESP_LETRA = 1  # espaçamento entre letras dos rótulos (px do desenho)


# largura de cada letra da Anton, em em (medida no navegador com canvas, fonte de site/vendor/fonts);
# letra fora da tabela usa LARG_LETRA
_LARG_ESP = {
    '0': 0.49, '1': 0.33, '2': 0.49, '3': 0.49, '4': 0.49, '5': 0.49, '6': 0.49, '7': 0.49, '8': 0.49, '9': 0.49,
    ' ': 0.23, "'": 0.21, '-': 0.31, '.': 0.23, '/': 0.41, ',': 0.24, 'A': 0.49, 'B': 0.48, 'C': 0.47, 'D': 0.49,
    'E': 0.41, 'F': 0.4, 'G': 0.48, 'H': 0.5, 'I': 0.23, 'J': 0.47, 'K': 0.47, 'L': 0.4, 'M': 0.75, 'N': 0.5,
    'O': 0.49, 'P': 0.47, 'Q': 0.49, 'R': 0.48, 'S': 0.46, 'T': 0.4, 'U': 0.47, 'V': 0.47, 'W': 0.71, 'X': 0.48,
    'Y': 0.45, 'Z': 0.41, 'Á': 0.49, 'Ã': 0.49, 'Ç': 0.47, 'È': 0.41, 'É': 0.41, 'Ê': 0.41, 'Í': 0.23, 'Î': 0.23,
    'Ñ': 0.5, 'Ó': 0.49, 'Ũ': 0.47, 'Â': 0.49, 'Ô': 0.49, 'Õ': 0.49, 'Ú': 0.47, 'Ü': 0.47, 'À': 0.49, 'Ẽ': 0.41,
    'Ỹ': 0.45
}


def _larg_txt(txt, fs, esp=ESP_LETRA):
    return sum(fs * _LARG_ESP.get(c, LARG_LETRA) + esp for c in txt.upper())


def _max_c(txt, espaco, fs):
    """quantas letras cabem numa linha: o nome inteiro, se couber; senão o limite para quebrar em 2 linhas."""
    if _larg_txt(txt, fs) <= espaco:
        return len(txt)
    return max(12, int(espaco / (fs * LARG_LETRA + ESP_LETRA)))


def _rotulo(x, y, txt, ancora="start", fs=20, max_c=15, fs_base=None):
    """etiqueta escura com texto branco (contraste 16:1), como as legendas do banner.
    fs_base: tamanho que define a ALTURA do retângulo; a letra (fs) pode ser maior sem a etiqueta crescer
    na vertical: ela cresce só na horizontal."""
    fs_base = fs_base or fs
    ls = _linhas(txt, max_c)
    larg = max(_larg_txt(l, fs) for l in ls) + 22
    alt = len(ls) * (fs_base + 6) + 16  # +4 de folga: alvo de clique >= 24px (WCAG 2.5.8)
    x0 = x if ancora == "start" else x - larg
    y0 = y - alt / 2
    tx = x0 + 11
    out = [f'<rect x="{x0:.1f}" y="{y0:.1f}" width="{larg:.1f}" height="{alt:.1f}" rx="10" fill="{COR["tinta"]}" fill-opacity=".9"/>']
    for i, l in enumerate(ls):
        ty = y0 + 8 + (fs_base + 6) * i + (fs_base + 6) / 2
        out.append(f'<text x="{tx:.1f}" y="{ty:.1f}" dominant-baseline="central" font-size="{fs:g}" font-weight="400" letter-spacing="{ESP_LETRA}" fill="#fff">{E(l.upper())}</text>')
    return "".join(out)


def svg(code, traj, uid, modo="completo", rotulos_desc=None):
    """Desenho de uma versão (c = congênita, a = adquirida) num idioma de banner (pt, en, es, fr, gr).
    modo 'completo': etapas e marcos são botões (role=button), com navegação por setas (pd-modelo.js).
    modo 'mdp': desenho decorativo sincronizado com as abas da página MDP (pd-mdp.js)."""
    B = BAN[code]
    nomes = B["etapas"][traj]
    ids = [e["id"] for e in MDP["etapas_c" if traj == "c" else "etapas_a"]]
    fases = [e["fase"] for e in MDP["etapas_c" if traj == "c" else "etapas_a"]]
    n = len(nomes)
    ang = [-72 + k * 144 / (n - 1) for k in range(n)]
    interativo = modo == "completo"
    d = rotulos_desc or {}
    p = []
    clip = f"mi-clip-{uid}-{traj}"
    p.append(f'<defs><clipPath id="{clip}"><path d="M240 72 H600 C790 72 878 220 878 400 C878 560 800 640 640 668 '
             f'C540 686 470 690 430 722 H240 Q195 722 195 677 V117 Q195 72 240 72 Z"/></clipPath></defs>')
    deco = []
    # "P" amarelo: paradesporto de participação (base de todo o percurso)
    deco.append(f'<path d="M100 22 H600 C820 22 975 190 975 410 C975 630 820 772 600 772 H330 V958 Q330 990 298 990 '
                f'H100 Q68 990 68 958 V54 Q68 22 100 22 Z" fill="{COR["amarelo"]}" data-lb-parte="participacao"/>')
    deco.append(f'<g clip-path="url(#{clip})"><rect x="0" y="0" width="1000" height="443" fill="{COR["letramento"]}" data-lb-parte="letramento"/>'
                f'<rect x="275" y="155" width="760" height="320" rx="40" fill="{COR["iniciacao"]}" data-lb-parte="iniciacao"/>'
                f'<rect x="0" y="443" width="1000" height="600" fill="{COR["excelencia"]}" data-lb-parte="excelencia"/></g>')
    # rótulos das fases (verticais) e da base
    def vertical(x, y, txt, fs, cor, max_c=None, parte=""):
        ls = _linhas(txt, max_c) if max_c else [txt]
        out = []
        for i, l in enumerate(ls):
            dx = (i - (len(ls) - 1) / 2) * (fs + 4)
            out.append(f'<text transform="translate({x + dx:.1f} {y}) rotate(-90)" text-anchor="middle" dominant-baseline="central" '
                       f'font-size="{fs}" font-weight="400" letter-spacing="{ESP_LETRA}" fill="{cor}" class="mi-txt-contorno" data-lb-parte="{parte}">{E(l.upper())}</text>')
        return "".join(out)
    # tamanhos maiores para leitura; o da participação se ajusta ao comprimento do nome (cabe entre o topo e a versão)
    np_ = len(B["participacao"])
    faixas = [("participacao", 130, 396, B["participacao"], min(46, int((560 - np_ * ESP_LETRA) / _larg_txt(B["participacao"], 1, 0))), None),
              ("letramento", 235, 258, B["fases"]["letramento"], 32, 18),
              ("iniciacao", 303, 314, B["fases"]["iniciacao"], 26, 14),
              ("excelencia", 250, 582, B["fases"]["excelencia"], 31, 14)]
    camadas_alvo = []
    for ch, fx, fy, ftxt, ffs, fmax in faixas:
        txt = vertical(fx, fy, ftxt, ffs, "#fff", fmax, ch)
        if not interativo:
            deco.append(txt)
            continue
        # área de clique e de foco em volta do nome (girado): largura = linhas, altura = comprimento do texto
        ls = _linhas(ftxt, fmax) if fmax else [ftxt]
        w = len(ls) * (ffs + 4) + 14
        h = max(_larg_txt(l, ffs) for l in ls) + 24
        caixa = f'x="{fx - w / 2:.1f}" y="{fy - h / 2:.1f}" width="{w:.1f}" height="{h:.1f}" rx="12"'
        corpo = (f'<rect class="mi-camada__area" {caixa} fill="#000" fill-opacity="0"/>'
                 f'<rect class="mi-camada__foco" {caixa} fill="none"/><rect class="mi-camada__foco2" {caixa} fill="none"/>' + txt)
        camadas_alvo.append(("camada", ch, corpo, fx, fy))
    # versão (no pé do P) e título
    vt = B["versao"][traj]
    fs_v = min(48, int((236 - len(vt) * ESP_LETRA) / _larg_txt(vt, 1, 0)))
    deco.append(f'<text x="199" y="922" text-anchor="middle" dominant-baseline="central" font-size="{fs_v}" font-weight="400" letter-spacing="{ESP_LETRA}" fill="#fff" class="mi-txt-contorno" data-lb-parte="intro">{E(vt)}</text>')
    for i, l in enumerate(B["titulo"]):
        deco.append(f'<text x="348" y="{840 + i * 66}" font-family="Anton, Impact, sans-serif" font-size="66" fill="{COR["tinta"]}" data-lb-parte="intro">{E(l)}</text>')
    # trilha das etapas
    deco.append(f'<path d="{_arco(R, ang[0], ang[-1])}" fill="none" stroke="{COR["trilha"]}" stroke-width="9" stroke-linecap="round"/>')
    # linhas dos marcos
    # barras internas alinhadas às etapas (reta do número da etapa até o centro do P)
    # degradê: "denso" = cor cheia; "leve" = quase transparente
    a1, a4, a_fim = ang[0], ang[3], ang[-1]
    a_ini = a1
    defs = []
    def barra(chave, cor, r, a0, af, deg=None):
        if deg:
            gid = f"mi-g{chave[:3]}-{uid}-{traj}"
            y0, y1 = _pt(a0, r)[1], _pt(af, r)[1]
            o0, o1 = (1, .12) if deg == "denso-leve" else (.12, 1)
            defs.append(f'<linearGradient id="{gid}" gradientUnits="userSpaceOnUse" x1="0" y1="{y0:.1f}" x2="0" y2="{y1:.1f}">'
                        f'<stop offset="0" stop-color="{cor}" stop-opacity="{o0}"/><stop offset="1" stop-color="{cor}" stop-opacity="{o1}"/></linearGradient>')
            cor = f"url(#{gid})"
        deco.append(f'<path d="{_arco(r, a0, af)}" fill="none" stroke="{cor}" stroke-width="18" stroke-linecap="butt" data-lb-parte="m-{chave}"/>')
    if traj == "a":
        barra("reabilitacao", COR["reab"], R_REAB, a1, a_fim)
        barra("desenvolvimento", COR["desenv"], R_DES, a1, a_fim, "leve-denso")
    r_ct, r_cl = (R_CT, R_CL) if traj == "a" else (R_CT_C, R_CL_C)
    barra("contato", "#fff", r_ct, a1, a_fim, "denso-leve")
    barra("classificacao", "#2E3236", r_cl, a4, a_fim, "leve-denso")
    p.append("<defs>" + "".join(defs) + "</defs>")
    p.append(f'<g aria-hidden="true" font-family="{FONTE}">' + "".join(deco) + "</g>")

    # marcos (posição do ponto, lado do rótulo, deslocamento vertical)
    M = B["marcos"][traj]
    if traj == "c":
        marcos = [("contato", r_ct, a_ini, "end", 0), ("classificacao", r_cl, a_fim, "end", 0)]
    else:
        marcos = [("reabilitacao", R_REAB, a1, "end", -14), ("contato", r_ct, a_ini, "end", 22),
                  ("desenvolvimento", R_DES, a_fim, "end", -10), ("classificacao", R_CL, a_fim, "end", 34)]
    alvos = []
    for chave, r, a, anc, dy in marcos:
        x, y = _pt(a, r)
        rx = x - 8 if chave == "contato" else x - 26
        # na adquirida o rótulo do primeiro contato vai em 2 linhas, abaixo do ponto, longe de "Iniciação paradesportiva"
        mc = 30 if chave == "contato" else 16
        rot = _rotulo(rx, y + dy, M[chave], anc, FS_MARCO, mc, 18)
        alvos.append(("marco", chave, f'<circle cx="{x:.1f}" cy="{y:.1f}" r="7" fill="#fff" stroke="{COR["tinta"]}" stroke-width="3"/>' + rot, x, y + dy))
    if traj == "a":
        for chave, y in (("precoce", 296), ("tardia", 344)):
            alvos.append(("marco", chave, _rotulo(600, y, M[chave], "end", FS_MARCO, 30, 18), 520, y))
    # etapas: uma só letra para todos os rótulos, a maior (até 25) em que todos cabem numa linha até a borda direita;
    # se algum nome não couber nem em 19 (tamanho antigo), ele quebra em 2 linhas como antes
    pos = [_pt(a, R) for a in ang]
    # largura em 1px de letra: _larg_txt(nome, fs) = fs * em + n * ESP_LETRA
    cabe = [(LIM_DIR - (x + 36) - 22 - len(nome) * ESP_LETRA) / (_larg_txt(nome, 1, 0)) for nome, (x, y) in zip(nomes, pos)]
    fs_e = max(19, min(25, int(min(cabe))))
    for k, (nome, a) in enumerate(zip(nomes, ang)):
        x, y = _pt(a, R)
        corpo = (f'<circle class="mi-no__anel" cx="{x:.1f}" cy="{y:.1f}" r="35" fill="none" stroke="{COR["tinta"]}" stroke-width="6"/>'
                 f'<circle class="mi-no__c" cx="{x:.1f}" cy="{y:.1f}" r="27" fill="#fff" stroke="{COR["tinta"]}" stroke-width="3.5"/>'
                 f'<text class="mi-no__n" x="{x:.1f}" y="{y:.1f}" text-anchor="middle" dominant-baseline="central" font-size="30" font-weight="400" letter-spacing=".5" fill="{COR["tinta"]}">{k + 1}</text>'
                 + _rotulo(x + 36, y, nome, "start", fs_e, _max_c(nome, LIM_DIR - (x + 36) - 22, fs_e), 19))
        alvos.append(("etapa", k, corpo, x, y))

    # ordem de navegação: etapas na sequência, depois os marcos
    etapas = [a for a in alvos if a[0] == "etapa"]
    marcos_a = [a for a in alvos if a[0] == "marco"]
    total_m = len(marcos_a)
    # ordem: as camadas da base para o topo, depois as etapas e os marcos
    for idx, (tipo, chave, corpo, x, y) in enumerate(camadas_alvo + etapas + marcos_a):
        if interativo:
            if tipo == "camada":
                rot = d["camada"].format(n=CAMADAS.index(chave) + 1, total=len(CAMADAS), nome=d["camadas"][chave])
                info = f"{uid}-{traj}-{chave}"
            elif tipo == "etapa":
                rot = d.get("etapa", "{nome}").format(n=chave + 1, total=n, nome=nomes[chave], fase=d.get("fases", {}).get(fases[chave], ""))
                info = f"{uid}-{traj}-e{chave + 1}"
            else:
                rot = d.get("marco", "{nome}").format(nome=M[chave])
                info = f"{uid}-{traj}-m-{chave}"
            dc = f' data-camada="{chave}"' if tipo == "camada" else ""
            p.append(f'<g class="mi-alvo mi-{tipo}" role="button" tabindex="{0 if idx == 0 else -1}" aria-pressed="false" '
                     f'aria-label="{E(rot)}" aria-controls="{uid}-painel" data-info="{info}"{dc} font-family="{FONTE}">{corpo}</g>')
        else:
            extra = f' class="mdp-no mi-etapa" data-i="{chave}"' if tipo == "etapa" else f' class="mi-marco" data-lb-parte="m-{chave}"'
            p.append(f'<g{extra} font-family="{FONTE}">{corpo}</g>')
    if interativo:
        grupo = d.get("grupo", "{titulo}").format(titulo=" ".join(B["titulo"]).title(), versao=B["versao"][traj].lower(), n=n, m=total_m)
        # os nomes dos botões misturam o texto da explicação ("Etapa 1 de 8…"): o idioma é o dessa explicação
        attrs = f'role="group" aria-label="{E(grupo)}" lang="{d.get("lang", B["lang"])}"'
    else:
        attrs = 'aria-hidden="true" focusable="false"'
    return (f'<svg class="mi-svg" data-traj="{traj}" viewBox="60 14 946 982" {attrs}>' + "".join(p) + "</svg>")


# ---------------------------------------------------------------- camadas do modelo (da base para o topo)
CAMADAS = ("participacao", "letramento", "iniciacao", "excelencia")
COR_CAMADA = {"participacao": COR["amarelo"], "letramento": COR["letramento"], "iniciacao": COR["iniciacao"], "excelencia": COR["excelencia"]}
# fundo do círculo numerado (número sempre branco, sem contorno): as cores do desenho onde o branco já passa AA
# (vermelho 4,69:1, azul 4,63:1); amarelo e verde escurecidos só no círculo (4,63:1 e 4,62:1). A faixa do cartão usa a cor oficial.
COR_NUM_CAMADA = {"participacao": "#946F00", "letramento": COR["letramento"], "iniciacao": COR["iniciacao"], "excelencia": "#007E14"}
# textos escritos a partir do capítulo 1 (descrições das etapas, glossário e "participação e excelência" de data/mdp.json)
CAMADAS_TXT = {
    "pt-br": {
        "nomes": {"participacao": "Paradesporto de participação", "letramento": "Letramento motor",
                  "iniciacao": "Iniciação paradesportiva", "excelencia": "Excelência paradesportiva"},
        "textos": {
            "participacao": "Base de todo o modelo. Reúne atividades com ênfase em lazer, saúde e inclusão, abertas a todas as pessoas, independentemente de habilidade ou nível. Em qualquer etapa do percurso, a pessoa pode seguir para o paradesporto de participação.",
            "letramento": "Primeira camada do percurso esportivo. A pessoa explora diferentes formas de movimento, em brincadeiras e atividades mediadas, e adquire as habilidades motoras fundamentais, base para todo o desenvolvimento esportivo.",
            "iniciacao": "A prática fica orientada e estruturada. A pessoa aprende modalidades de forma diversificada, começa a treinar de forma sistemática e a participar de competições, primeiro com regras flexíveis. Nesta camada pode começar a classificação paradesportiva.",
            "excelencia": "O caminho do alto rendimento: competições nacionais e internacionais, em busca de resultados, medalhas e títulos. Depende de fatores pessoais e de oportunidades do ambiente, por isso poucas pessoas chegam a esse patamar. Inclui também o pós-carreira, quando o atleta inspira e se reinventa."},
        "lista": "Camadas do modelo, da base para o topo", "n": "Camada {n} de {total}", "base": "Base de todo o percurso",
        "e1": "etapa {a}", "e2": "etapas {a} e {b}", "en": "etapas {a} a {b}", "rotulo": "Camada {n} de {total}: {nome}",
        "mdp_h": "As camadas do modelo", "mdp_sub": "O modelo se organiza em camadas, da base para o topo. Cada uma tem sua cor no desenho."},
    "en": {
        "nomes": {"participacao": "Participation para sport", "letramento": "Motor literacy",
                  "iniciacao": "Para sports initiation", "excelencia": "Para sports excellence"},
        "textos": {
            "participacao": "The base of the whole model. It brings together activities focused on leisure, health and inclusion, open to everyone regardless of ability or level. At any stage of the pathway, the person can move on to participation para sport.",
            "letramento": "The first layer of the sport pathway. The person explores different ways of moving, through play and guided activities, and acquires fundamental motor skills, the basis for all sport development.",
            "iniciacao": "Practice becomes guided and structured. The person learns a variety of sports, starts systematic training and takes part in competitions, at first with flexible rules. Para sport classification may begin in this layer.",
            "excelencia": "The high-performance pathway: national and international competitions, in pursuit of results, medals and titles. It depends on personal factors and on opportunities in the environment, so few people reach this level. It also includes the post-career, when the athlete inspires others and reinvents themselves."},
        "lista": "Layers of the model, from the base up", "n": "Layer {n} of {total}", "base": "Base of the whole pathway",
        "e1": "stage {a}", "e2": "stages {a} and {b}", "en": "stages {a} to {b}", "rotulo": "Layer {n} of {total}: {nome}",
        "mdp_h": "The layers of the model", "mdp_sub": "The model is organized in layers, from the base up. Each one has its own colour in the drawing."},
    "es": {
        "nomes": {"participacao": "Participación en para-deporte", "letramento": "Alfabetización motriz",
                  "iniciacao": "Iniciación para-deportiva", "excelencia": "Excelencia para-deportiva"},
        "textos": {
            "participacao": "Base de todo el modelo. Reúne actividades con énfasis en el ocio, la salud y la inclusión, abiertas a todas las personas, independientemente de su habilidad o nivel. En cualquier etapa del recorrido, la persona puede pasar al para-deporte de participación.",
            "letramento": "Primera capa del recorrido deportivo. La persona explora diferentes formas de movimiento, en juegos y actividades mediadas, y adquiere las habilidades motoras fundamentales, base de todo el desarrollo deportivo.",
            "iniciacao": "La práctica se vuelve orientada y estructurada. La persona aprende deportes de forma diversificada, empieza a entrenar de manera sistemática y a participar en competiciones, al principio con reglas flexibles. En esta capa puede comenzar la clasificación para-deportiva.",
            "excelencia": "El camino del alto rendimiento: competiciones nacionales e internacionales, en busca de resultados, medallas y títulos. Depende de factores personales y de las oportunidades del entorno, por eso pocas personas llegan a este nivel. Incluye también el post-carrera, cuando el atleta inspira y se reinventa."},
        "lista": "Capas del modelo, de la base hacia arriba", "n": "Capa {n} de {total}", "base": "Base de todo el recorrido",
        "e1": "etapa {a}", "e2": "etapas {a} y {b}", "en": "etapas {a} a {b}", "rotulo": "Capa {n} de {total}: {nome}",
        "mdp_h": "Las capas del modelo", "mdp_sub": "El modelo se organiza en capas, de la base hacia arriba. Cada una tiene su color en el dibujo."},
}


def lista_camadas(lang):
    """Cartões das camadas (página MDP), da base para o topo, com a cor de cada uma."""
    T = CAMADAS_TXT[lang]
    itens = ""
    for n, ch in enumerate(CAMADAS, 1):
        # o número fica visível no círculo; para o leitor de tela, a lista ordenada já diz a posição
        itens += (f'<li class="mi-camada cartao" style="--cor:{COR_CAMADA[ch]}">'
                  f'<span class="mi-camada__n" style="--cor-n:{COR_NUM_CAMADA[ch]}" aria-hidden="true">{n}</span><div class="mi-camada__txt">'
                  f'<h3 class="mi-camada__nome">{E(T["nomes"][ch])}</h3><p>{E(T["textos"][ch])}</p></div></li>')
    return f'<ol class="mi-camadas-mdp lista-limpa">{itens}</ol>'


# textos próprios de cada marco (antes os dois repetiam a mesma frase)
PRECOCE_TARDIA = {
    "pt-br": {"precoce": "Deficiência adquirida antes do fim da puberdade, quando as habilidades motoras ainda não estão consolidadas. O desenvolvimento motor acontece já com a deficiência, e a intervenção apoia esse processo.",
              "tardia": "Deficiência adquirida depois da puberdade, com as habilidades motoras já consolidadas. A pessoa pode aproveitar experiências esportivas anteriores, e a intervenção ajuda a adaptá-las à nova condição."},
    "en": {"precoce": "Disability acquired before the end of puberty, when motor skills are not yet consolidated. Motor development takes place with the disability, and the intervention supports this process.",
           "tardia": "Disability acquired after puberty, with motor skills already consolidated. The person can draw on previous sport experiences, and the intervention helps adapt them to the new condition."},
    "es": {"precoce": "Discapacidad adquirida antes del final de la pubertad, cuando las habilidades motoras aún no están consolidadas. El desarrollo motor ocurre ya con la discapacidad, y la intervención apoya ese proceso.",
           "tardia": "Discapacidad adquirida después de la pubertad, con las habilidades motoras ya consolidadas. La persona puede aprovechar experiencias deportivas anteriores, y la intervención ayuda a adaptarlas a la nueva condición."},
}


def componente(code, page_lang, uid, root, nova_aba, ler_cap_tpl, libras=False):
    """Bloco completo e interativo do modelo num idioma de banner.
    libras=True: desenho em português + coluna à direita com a intérprete de Libras (trecho de cada item)."""
    T = BAN["textos"][page_lang]
    lang_desc = LANG_DESC.get(code, page_lang)
    D = MDP[lang_desc]
    TD = BAN["textos"][lang_desc]
    B = BAN[code]
    CT = CAMADAS_TXT[lang_desc]
    rot = {"etapa": TD["etapa"], "marco": TD["marco"], "grupo": TD["grupo"], "fases": D["fases"],
           "camada": CT["rotulo"], "camadas": CT["nomes"], "lang": {"pt-br": "pt-BR", "en": "en", "es": "es"}[lang_desc]}
    lang_attr = f' lang="{BAN[code]["lang"]}"'
    desc_attr = f' lang="{ {"pt-br": "pt-BR", "en": "en", "es": "es"}[lang_desc] }"'
    infos = []
    marco_txt = {"reabilitacao": D["marcos"][0]["texto"], "contato": D["marcos"][1]["texto"], "precoce": PRECOCE_TARDIA.get(lang_desc, {}).get("precoce", D["marcos"][2]["texto"]),
                 "tardia": PRECOCE_TARDIA.get(lang_desc, {}).get("tardia", D["marcos"][2]["texto"]), "classificacao": D["marcos"][3]["texto"], "desenvolvimento": TD["desenvolvimento"]}
    for traj in ("c", "a"):
        for n, ch in enumerate(CAMADAS, 1):
            infos.append(
                f'<div class="mi-info" id="{uid}-{traj}-{ch}" data-traj="{traj}">'
                f'<h3 class="mi-info__t mi-info__t--camada" style="--cor:{COR_CAMADA[ch]}"{desc_attr}>{E(CT["nomes"][ch])}</h3>'
                f'<p{desc_attr}>{E(CT["textos"][ch])}</p></div>')
        lista = MDP["etapas_c" if traj == "c" else "etapas_a"]
        for k, e in enumerate(lista):
            info = D["etapas"][e["id"]]
            texto = info.get(traj) or info["c"]
            fase_cls = {"letramento": "laranja", "iniciacao": "azul", "excelencia": "verde"}[e["fase"]]
            infos.append(
                f'<div class="mi-info" id="{uid}-{traj}-e{k + 1}" data-traj="{traj}">'
                f'<p class="mi-info__n"{desc_attr}>{E(TD["etapa"].split(":")[0].format(n=k + 1, total=len(lista)))}</p>'
                f'<h3 class="mi-info__t"{lang_attr}>{E(B["etapas"][traj][k])}</h3>'
                f'<p><span class="pilula pilula--{fase_cls}"{desc_attr}><span class="ponto ponto--{fase_cls}" aria-hidden="true"></span>{E(D["fases"][e["fase"]])}</span></p>'
                f'<p{desc_attr}>{E(texto)}</p>'
                f'</div>')
        for chave, nome in B["marcos"][traj].items():
            infos.append(
                f'<div class="mi-info" id="{uid}-{traj}-m-{chave}" data-traj="{traj}">'
                f'<p class="mi-info__n"{desc_attr}>{E(TD["marco_t"])}</p>'
                f'<h3 class="mi-info__t"{lang_attr}>{E(nome)}</h3><p{desc_attr}>{E(marco_txt[chave])}</p></div>')
    aviso = ""
    if code not in LANG_DESC:
        aviso = f'<p class="mi-aviso">{E(T["nomes_em"].format(idioma=B["nome"]))}</p>'
    botoes = "".join(f'<button type="button" class="mi-versao" data-versao="{t}" aria-pressed="{"true" if t == "c" else "false"}">{E(T[t])}</button>'
                     for t in ("c", "a"))
    col_lb = bloco_libras(page_lang, root) if libras else ""
    cls_lb = " mi--libras" if libras else ""
    return f"""<div class="mi{cls_lb}" data-modelo id="{uid}">
  <div class="mi__versoes" role="group" aria-label="{E(T['versao'])}">{botoes}</div>
  <div class="mi__corpo">
    <div class="mi__fig">{svg(code, "c", uid, "completo", rot)}{svg(code, "a", uid, "completo", rot)}</div>
    <div class="mi__lado">
    <div class="mi-passos botoes" role="group" aria-label="{E(T['passos'])}" hidden>
      <button type="button" class="botao botao--mini" data-passo="-1" aria-controls="{uid}-painel">‹ {E(T['anterior'])}</button>
      <button type="button" class="botao botao--mini botao--escuro" data-passo="1" aria-controls="{uid}-painel">{E(T['proximo'])} ›</button>
    </div>
    <div class="mi__painel" id="{uid}-painel" aria-live="polite">
      <p class="mi-dica">{E(T['dica'])}</p>{aviso}
      {"".join(infos)}
    </div>
    </div>{col_lb}
  </div>
</div>"""


IDIOMAS = ("pt", "en", "es", "fr", "gr")


def componente_idiomas(page_lang, uid, root, nova_aba, ler_cap_tpl, extras=None):
    """Um único Modelo com botões de idioma lado a lado (sem menu suspenso).
    Sem JavaScript aparece só o idioma da página. extras: {código: html} mostrado junto com cada idioma (ex.: áudios)."""
    T = BAN["textos"][page_lang]
    atual = {"pt-br": "pt", "en": "en", "es": "es"}[page_lang]
    extras = extras or {}
    botoes, paineis = "", ""
    for c in IDIOMAS:
        B = BAN[c]
        botoes += (f'<button type="button" class="mi-idioma" data-idioma="{c}" lang="{B["lang"]}" '
                   f'aria-pressed="{"true" if c == atual else "false"}">{E(B["nome"])}</button>')
        oculto = "" if c == atual else " hidden"
        paineis += (f'<div class="mi-lingua" data-lingua="{c}"{oculto}>'
                    + componente(c, page_lang, f"{uid}-{c}", root, nova_aba, ler_cap_tpl) + extras.get(c, "") + "</div>")
    botoes += botao_libras()
    paineis += (f'<div class="mi-lingua" data-lingua="lb" hidden>'
                + componente("pt", page_lang, f"{uid}-lb", root, nova_aba, ler_cap_tpl, libras=True) + "</div>")
    return (f'<div class="mi-multi" data-mi-idiomas>'
            f'<div class="mi-idiomas" role="group" aria-label="{E(T["idioma_modelo"])}" hidden>{botoes}</div>'
            f'<p class="sr-only" aria-live="polite" data-mi-anuncio></p>{paineis}</div>')


def botoes_idioma(page_lang, attr="data-mi-botoes"):
    """Fileira de botões de idioma (lado a lado, aria-pressed). Fica oculta até o JavaScript carregar."""
    T = BAN["textos"][page_lang]
    atual = {"pt-br": "pt", "en": "en", "es": "es"}[page_lang]
    b = "".join(f'<button type="button" class="mi-idioma" data-idioma="{c}" lang="{BAN[c]["lang"]}" '
                f'aria-pressed="{"true" if c == atual else "false"}">{E(BAN[c]["nome"])}</button>' for c in IDIOMAS) + botao_libras()
    return f'<div class="mi-idiomas" role="group" aria-label="{E(T["idioma_modelo"])}" {attr} hidden>{b}</div>'


def svg_idiomas(page_lang, traj):
    """Desenho da página MDP (modo 'mdp') nos 5 idiomas; só o idioma da página aparece sem JavaScript."""
    atual = {"pt-br": "pt", "en": "en", "es": "es"}[page_lang]
    return "".join(f'<div class="mi-lingua" data-lingua="{c}"{"" if c == atual else " hidden"}>'
                   + svg(c, traj, f"mdp-{c}", "mdp") + "</div>" for c in IDIOMAS) +         f'<div class="mi-lingua" data-lingua="lb" hidden>' + svg("pt", traj, f"mdp-lb", "mdp") + "</div>"


# ---------------------------------------------------------------- Libras
# Trechos (segundos) dos vídeos da intérprete, localizados pela seta vermelha do vídeo original.
# chaves = sufixo do data-info do item (e1… = etapas, m-… = marcos) ou parte geral do desenho.
LIBRAS_TRECHOS = {
    "c": {"intro": [1, 15.5], "participacao": [15.5, 22.5], "letramento": [22.5, 30.5], "iniciacao": [30.5, 39],
          "m-contato": [39, 46.5], "excelencia": [46.5, 55], "m-classificacao": [55.5, 67.5],
          "e1": [67.5, 76], "e2": [76, 85.5], "e3": [86, 94], "e4": [94, 103.5], "e5": [103.5, 113],
          "e6": [113, 125], "e7": [125, 136.5], "e8": [136.5, 149]},
    "a": {"intro": [1, 17], "participacao": [17, 24.5], "letramento": [24.5, 32], "iniciacao": [32, 41],
          "m-reabilitacao": [41, 46], "m-contato": [46, 53], "m-desenvolvimento": [53.5, 69.5],
          "m-precoce": [69.5, 109.5], "m-tardia": [69.5, 109.5], "excelencia": [110, 118.5], "m-classificacao": [118.5, 130.5],
          "e1": [131, 136.5], "e2": [136.5, 143], "e3": [143, 150.5], "e4": [150.5, 158.5], "e5": [158.5, 171],
          "e6": [171, 180], "e7": [180, 191.5]},
}
LIBRAS_UI = {
    "pt-br": {"h": "Intérprete de Libras", "dica": "Escolha uma etapa ou um marco no desenho para ver a explicação em Libras.",
              "repetir": "Repetir trecho", "gerais": "Partes gerais e marcos do modelo", "intro": "Apresentação",
              "video": "Vídeo em Libras do Modelo de Desenvolvimento Paradesportivo", "agora": "Em Libras"},
    "en": {"h": "Libras interpreter", "dica": "Choose a stage or milestone in the drawing to see it explained in Libras (Brazilian Sign Language).",
           "repetir": "Replay segment", "gerais": "General parts and milestones of the model", "intro": "Introduction",
           "video": "Parasport Development Model video in Libras", "agora": "In Libras"},
    "es": {"h": "Intérprete de Libras", "dica": "Elija una etapa o un hito en el dibujo para ver la explicación en Libras (Lengua Brasileña de Señas).",
           "repetir": "Repetir fragmento", "gerais": "Partes generales e hitos del modelo", "intro": "Presentación",
           "video": "Video en Libras del Modelo de Desarrollo Paradeportivo", "agora": "En Libras"},
}


def botao_libras():
    return '<button type="button" class="mi-idioma" data-idioma="lb" lang="pt-BR" aria-pressed="false">Libras</button>'


def bloco_libras(page_lang, root, so_etapas=False):
    """Coluna da intérprete: um vídeo por versão; o JavaScript toca só o trecho do item escolhido."""
    L = LIBRAS_UI[page_lang]
    D = MDP[page_lang]
    B = BAN["pt"]
    partes = [("intro", L["intro"]), ("participacao", B["participacao"].capitalize()),
              ("letramento", D["fases"]["letramento"]), ("iniciacao", D["fases"]["iniciacao"]), ("excelencia", D["fases"]["excelencia"])]
    nomes = {"c": {}, "a": {}}
    for t in ("c", "a"):
        for k, n in enumerate(B["etapas"][t]):
            nomes[t][f"e{k + 1}"] = f"{k + 1}. {n}"
        for ch, n in B["marcos"][t].items():
            nomes[t][f"m-{ch}"] = n
        for ch, n in partes:
            nomes[t][ch] = n
    dados = E(json.dumps({"trechos": LIBRAS_TRECHOS, "nomes": nomes}, ensure_ascii=False))
    # partes na ordem do vídeo de cada versão: faixas do desenho + marcos (os marcos mudam entre congênita e adquirida)
    M = B["marcos"]
    ordem = {"c": [("intro", L["intro"]), ("participacao", partes[1][1]), ("letramento", partes[2][1]), ("iniciacao", partes[3][1]),
                   ("m-contato", M["c"]["contato"]), ("excelencia", partes[4][1]), ("m-classificacao", M["c"]["classificacao"])],
             "a": [("intro", L["intro"]), ("participacao", partes[1][1]), ("letramento", partes[2][1]), ("iniciacao", partes[3][1]),
                   ("m-reabilitacao", M["a"]["reabilitacao"]), ("m-contato", M["a"]["contato"]), ("m-desenvolvimento", M["a"]["desenvolvimento"]),
                   ("m-precoce", M["a"]["precoce"] + " / " + M["a"]["tardia"]), ("excelencia", partes[4][1]),
                   ("m-classificacao", M["a"]["classificacao"])]}
    nomes["a"]["m-precoce"] = nomes["a"]["m-tardia"] = M["a"]["precoce"] + " / " + M["a"]["tardia"]
    bts = "".join(f'<button type="button" class="mi-lb__parte" data-lb-parte="{ch}" data-traj="{t}" aria-pressed="false"{"" if t == "c" else " hidden"}>{E(n)}</button>'
                  for t in ("c", "a") for ch, n in ordem[t])
    return (f'<div class="mi-lb" data-libras="{dados}" data-src-c="{root}video/libras-c.mp4" data-src-a="{root}video/libras-a.mp4">'
            f'<p class="mi-lb__h">{E(L["h"])}</p>'
            f'<video class="mi-lb__v" src="{root}video/libras-c.mp4#t=1" preload="metadata" muted playsinline controls width="560" height="720" '
            f'aria-label="{E(L["video"])}"></video>'
            f'<p class="mi-lb__agora" aria-live="polite"><span class="sr-only">{E(L["agora"])}: </span><span data-lb-nome>{E(L["dica"])}</span></p>'
            f'<button type="button" class="botao botao--mini mi-lb__repetir" data-lb-repetir disabled>↻ {E(L["repetir"])}</button>'
            f'<div class="mi-lb__partes" role="group" aria-label="{E(L["gerais"])}"><p class="mi-lb__sub">{E(L["gerais"])}</p>{bts}</div></div>')
