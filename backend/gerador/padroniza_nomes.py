"""Padronização local (sem internet) de nomes de autor e páginas — plano aprovado em 21/11/2026.

    python -P backend/gerador/padroniza_nomes.py

Só corrige o que não tem ambiguidade; o resto vai para data/padronizacao_para_decidir.csv.
Saída: data/correcoes_padronizacao.csv (registro, campo, antes, depois, fonte, motivo).
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from dados_io import ascii_up, backup, carrega, grava, grava_log

T, AUT = carrega()
POR_NOME = {}
for aid, a in AUT.items():
    POR_NOME.setdefault(ascii_up(a["nome"]).strip(), []).append(aid)
LOG, DEC = [], []
FONTE = "padronização local"


def limpa(n):
    """Devolve (nome_corrigido, motivo) ou (None, None)."""
    o = n
    n = n.strip()
    n = re.sub(r"\s+", " ", n)
    m = []
    if re.search(r"\s*ETAL\.?$", n) and "," in n:
        n = re.sub(r"\s*ETAL\.?$", "", n)
        n = n if n.endswith(".") else n + "."
        m.append("'et al.' colado ao nome removido")
    if ",," in n:
        n = n.replace(",,", ",")
        m.append("vírgula duplicada")
    if "," in n:
        sob, ini = n.split(",", 1)
        ini0 = ini
        if "," in ini and re.fullmatch(r"\s*[A-Z][A-Z.,\s]*", ini) and len(re.findall(r"[A-Z]", ini)) <= 4:
            ini = re.sub(r"[,.]", "", ini.strip())
            ini = " " + ".".join(ini) + "."
        if ini != ini0:
            m.append("vírgula no lugar de ponto nas iniciais")
        ini1 = ini
        # iniciais com hífen no padrão ABNT: J-W. -> J.-W.
        if re.fullmatch(r"\s*[A-Z](\.?[A-Z])*\.?(-[A-Z]\.?)+([A-Z]\.?)*\s*", ini) and not re.search(r"-[A-Z]{2}", ini):
            ini = re.sub(r"(?<=[A-Z])\.?-(?=[A-Z])", ".-", ini.strip())
            ini = " " + (ini if ini.endswith(".") else ini + ".")
        if ini != ini1:
            m.append("iniciais com hífen no padrão ABNT (J.-W.)")
        n = sob.strip() + "," + ini
    elif re.fullmatch(r"[A-Z]{2,} ([A-Z]\.){1,3}", n):
        n = re.sub(r" ", ", ", n, count=1)
        m.append("vírgula entre sobrenome e iniciais")
    if n != o and n.strip() == o.strip() and not m:
        m.append("espaços extras")
    return (n, "; ".join(m) or "espaços extras") if n != o else (None, None)


def divide(n):
    """'A, B. ; C, D.' num só autor -> lista de nomes que já existem na base, ou None."""
    partes = [p.strip() for p in re.split(r";|:\s|,\.\s|\.,\s|\.\s(?=[A-Z]{2,},)", n) if p.strip()]
    if len(partes) < 2:
        m = re.fullmatch(r"([^,]+,\s*(?:[A-Z]\.)+),\s*([^,]+,\s*(?:[A-Z]\.)+)", n.strip())
        partes = list(m.groups()) if m else []
    if len(partes) < 2:
        return None
    out = []
    for p in partes:
        p2 = limpa(p)[0] or p
        p2 = p2 if p2.endswith(".") else p2 + "."
        if not POR_NOME.get(ascii_up(p2)):
            return None
        out.append(p2)
    return out


NOME_OK = re.compile(r"^[^\W\d_][^,;/]*,\s*(?:[^\W\d_]{1,3}\.\s?-?\s?)+(?:\s*(?:JR|JUNIOR|FILHO|NETO|SOBRINHO)\.?)?$")


def fora_padrao(n):  # mesma regra do verificador (A07)
    return ((not NOME_OK.match(n.strip()) or n != n.upper() or ".." in n)
            and not ("," not in n and not re.search(r"\s([A-Z]\.?){1,4}$", n.strip())))


AMBIGUO = re.compile(r"/|\(ED\)|^ET AL|^N\. F\.$|^NZ, PARALYMPIC$|,\s*$|, *(JUNIOR|JÚNIOR|FILHO|NETO),|^[^,]+,[^,]+,[^,]+$|,.*-[A-Z]{2}")
for w in T:
    lista = w.get("autores_lista") or []
    nova, mudou = [], False
    for a in lista:
        nome = a.get("nome") or ""
        if ";" in nome or re.search(r",\s*[A-Z.]+\.,\s*[A-Z]", nome) or ": " in nome or re.search(r"[A-Z],\.\s", nome):
            d = divide(nome)
            if d:
                for p in d:
                    nova.append({"id": POR_NOME[ascii_up(p)][0], "nome": p})
                LOG.append([w["id"], "autores", nome, " | ".join(d), FONTE, "dois ou mais autores num só nome, separados (nomes já existentes na base)"])
                mudou = True
                continue
            DEC.append([w["id"], nome, "vários autores num só nome e algum não existe na base"])
            nova.append(a)
            continue
        novo, motivo = limpa(nome)
        if novo and not fora_padrao(nome) and nome == nome.strip():
            novo = None  # já está no padrão: não mexe
        if novo and AMBIGUO.search(novo.strip()):
            novo = None
        if not novo:
            if fora_padrao(nome) or nome != nome.strip():
                DEC.append([w["id"], nome, "nome ambíguo (exige decisão humana)"])
            nova.append(a)
            continue
        LOG.append([w["id"], "autores", nome, novo, FONTE, motivo])
        mudou = True
        aid = a.get("id")
        existe = [i for i in POR_NOME.get(ascii_up(novo), []) if i != aid]
        if existe:  # já há um autor com o nome certo: liga a ele
            nova.append({"id": existe[0], "nome": novo})
        else:
            if aid in AUT and AUT[aid]["nome"] == nome:
                AUT[aid]["nome"] = novo
                POR_NOME.setdefault(ascii_up(novo), []).append(aid)
            nova.append({"id": aid, "nome": novo})
    if mudou:
        w["autores_lista"] = nova
        w["autores"] = " | ".join(x["nome"] for x in nova)
    # páginas: "n/a" não é número de página
    p = (w.get("paginas") or "")
    if p.strip().lower() in ("n/a", "na", "s/p"):
        LOG.append([w["id"], "paginas", p, "", FONTE, "'n/a' não é página: campo esvaziado"])
        w["paginas"] = ""
    elif p and p != p.strip():
        LOG.append([w["id"], "paginas", p, p.strip(), FONTE, "espaços extras"])
        w["paginas"] = p.strip()
    for campo in ("titulo", "publicado_por"):
        v = w.get(campo) or ""
        v2 = re.sub(r"\s{2,}", " ", v).strip()
        if v2 != v:
            LOG.append([w["id"], campo, v, v2, FONTE, "espaços extras"])
            w[campo] = v2

sys.stdout.reconfigure(encoding="utf-8")
backup("antes_ajustes_20261121")
grava(T, AUT)
grava_log("correcoes_padronizacao.csv", LOG)
grava_log("padronizacao_para_decidir.csv", DEC, ["registro", "nome", "motivo"])
print(f"{len(LOG)} correções, {len(DEC)} para decidir")
