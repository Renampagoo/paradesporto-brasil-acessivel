# Paradesporto Brasil + Acessível

Site do projeto **Paradesporto Brasil + Acessível** (UNIFESP). Ele reúne a história do paradesporto, as
modalidades, o **Modelo de Desenvolvimento Paradesportivo (MDP)**, a produção do grupo e um **repositório** com
milhares de trabalhos científicos, que podem ser pesquisados e filtrados. O site está em **português, inglês e
espanhol** e segue a **WCAG 2.2 nível AA**.

- **Produção (site novo):** https://paradesporto.unifesp.br:8443/
- **Regras para quem mexe no código (pessoas e agentes de IA):** [AGENTS.md](AGENTS.md)
- **Guia visual:** [DESIGN.md](DESIGN.md) e [agents/DESIGN.md](agents/DESIGN.md)
- **Acessibilidade:** [agents/ACESSIBILIDADE.md](agents/ACESSIBILIDADE.md)

## Tecnologias

| Camada | Tecnologia |
|---|---|
| Linguagem | Python 3.8+ (backend e gerador); HTML, CSS e JavaScript puros (sem framework) no frontend |
| API e entrega | [Flask](https://flask.palletsprojects.com/) 3, servido por [gunicorn](https://gunicorn.org/) 23 |
| Gerador do site | Python próprio (`backend/gerador/build.py`), que monta páginas estáticas a partir dos dados |
| Dados | Arquivos JSON e CSV versionados (sem banco de dados) |
| Desenhos | SVG gerado em Python (`modelo_svg.py`) para o Modelo MDP, além de ilustrações SVG |
| Coleta e manutenção | requests, Beautiful Soup, lxml, pypdf e Pillow (busca e padronização de referências e PDFs) |
| Testes | `unittest` (API, dados, segurança, site, integração) |
| Servidor (VPS) | Ubuntu, Nginx com HTTPS (Let's Encrypt/Certbot) → gunicorn em `127.0.0.1:8001`, systemd e UFW |
| Ambiente local | Servidor Python próprio (`servidor/`) e túnel Cloudflare (`cloudflared`) para acesso público |
| Fontes | Anton (títulos) e Arimo (texto) |

## Estrutura

```
backend/
  app/              API Flask (/api/...), entrega das páginas e PDFs, segurança (limite por IP, cabeçalhos)
  data/             BASE DE DADOS em JSON/CSV: trabalhos, autores, modalidades, história, MDP, textos (i18n)
                    → ver backend/data/LEIAME_DADOS.md
  gerador/          build.py gera frontend/site; modelo_svg.py desenha o MDP; demais scripts mantêm a base
  tests/            testes unittest
  requirements.txt  dependências
  run.py            sobe o backend localmente
  wsgi.py           ponto de entrada do gunicorn (VPS)
frontend/
  src/tema/         pd.css (CSS único), ilustrações SVG, marca, modelo e vídeos de Libras
  src/js/           scripts (pd-repositorio.js = busca, filtros e ficha do repositório; pd-mdp.js etc.)
  src/trilhas/      área "Trilhas" (em construção)
  site/             SAÍDA GERADA pelo build: não editar à mão
servidor/           servidor local, túneis e scripts de início
agents/             instruções de design e acessibilidade para agentes de IA
conteudo/, imagem/  material de apoio (textos e imagens de referência)
vendor/             bibliotecas Python usadas na VPS (Python 3.8, sem pip no sistema)
```

## Como rodar localmente

```bash
pip install -r backend/requirements.txt
python -P backend/gerador/build.py          # gera frontend/site a partir de backend/data + frontend/src
python -P backend/run.py --porta 8766       # abre em http://127.0.0.1:8766/
cd backend/tests && python -m unittest discover -s . -p "test_*.py"
```

Variáveis opcionais ficam num arquivo `.env` (modelo em [.env.example](.env.example)). Os detalhes estão em
`backend/app/config.py` e em [LEIAME.md](LEIAME.md).

## O que não está no git

Para manter o repositório leve e seguro, estes itens ficam fora (ver [.gitignore](.gitignore)):

- **PDFs e vídeos grandes** (cerca de 6 GB): `frontend/site/repositorio/trabalhos/`, `frontend/site/producao/conteudo/`
  e `frontend/site/video/*.mp4`. Eles ficam no servidor e precisam ser copiados à parte.
- **Caches e páginas brutas, que podem ser gerados de novo:** `backend/data/*_cache.json`, `backend/raw/` e `backend/data/backup/`.
- **Segredos:** `.env`, chaves, certificados e senhas.
- **Arquivo histórico e dados pessoais:** `documentos_historico/` e o painel de cursos.
