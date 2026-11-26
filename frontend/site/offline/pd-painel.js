/* Paradesporto Brasil + Acessível — painel interativo do repositório (estilo Power BI)
 * Indicadores, segmentadores e gráficos com filtro cruzado: clicar numa coluna filtra todos os outros gráficos.
 * Dados: window.DB_TRABALHOS / DB_TIPOS / DB_CHAVES / DB_AUTORES (API /api/repositorio via pd-dados.js, ou data/*.js).
 * Textos: window.PD_UI (painel, modalidades, deficiencias), gerado por backend/gerador/build.py.
 */
(function () {
  'use strict';
  var U = window.PD_UI || {};
  var P = U.painel || {};
  var LANG = U.lang || 'pt-br';
  var SUF = document.body.getAttribute('data-suf') || '';
  var NF = new Intl.NumberFormat(U.locale || 'pt-BR');
  var raiz = document.getElementById('painel');
  if (!raiz) return;

  function fmt(n) { return NF.format(n); }
  function tpl(s, o) { return String(s || '').replace(/\{(\w+)\}/g, function (_, k) { return o[k] != null ? o[k] : ''; }); }
  function norm(s) { return String(s || '').normalize('NFD').replace(/[̀-ͯ]/g, '').toUpperCase(); }
  function esc(s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  }
  function el(id) { return document.getElementById(id); }

  // ---------------------------------------------------------------- grupos (modalidade e deficiência)
  function regras(lista) {
    var r = { lista: [], nome: {} };
    (lista || []).forEach(function (m) {
      var termos = (m[3] || []).map(function (t) { return t.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'); });
      r.lista.push({ id: m[0], chaves: (m[2] || []).map(String), re: termos.length ? new RegExp('(^|[^A-Z0-9])(' + termos.join('|') + ')($|[^A-Z0-9])') : null });
      r.nome[m[0]] = m[1];
    });
    return r;
  }
  var MOD = regras(U.modalidades), DEF = regras(U.deficiencias);
  function grupos(R, w) {
    var cs = (w.c || []).map(String), out = [];
    R.lista.forEach(function (g) {
      if (g.chaves.some(function (c) { return cs.indexOf(c) >= 0; }) || (g.re && g.re.test(w._t))) out.push(g.id);
    });
    return out;
  }
  function nomeTipo(id) { var t = (window.DB_TIPOS || {})[id]; return t ? (t[LANG] || t['pt-br']) : id; }
  function nomeChave(id) { var c = (window.DB_CHAVES || {})[id]; return c ? (c[LANG] || c['pt-br']) : id; }

  // ---------------------------------------------------------------- dados
  var HOJE = new Date().getFullYear();
  var DB = (window.DB_TRABALHOS || []).map(function (w) {
    var x = { tp: String(w.tp || ''), c: (w.c || []).map(String), a: (w.a || []).map(String), pdf: !!w.arq, _t: norm(w.t) };
    var y = parseInt(w.y, 10) || 0;
    x.y = (y && y <= HOJE) ? y : 0;
    x.m = grupos(MOD, { c: x.c, _t: x._t });
    x.d = grupos(DEF, { c: x.c, _t: x._t });
    return x;
  });
  var YMIN = HOJE;
  DB.forEach(function (w) { if (w.y && w.y < YMIN) YMIN = w.y; });

  // ---------------------------------------------------------------- estado (filtros)
  var st = { t: [], d: [], m: [], c: [], pdf: '', de: '', ate: '' };
  function passa(w, exceto) {
    if (exceto !== 't' && st.t.length && st.t.indexOf(w.tp) < 0) return false;
    if (exceto !== 'd' && st.d.length && !w.d.some(function (v) { return st.d.indexOf(v) >= 0; })) return false;
    if (exceto !== 'm' && st.m.length && !w.m.some(function (v) { return st.m.indexOf(v) >= 0; })) return false;
    if (exceto !== 'c' && st.c.length && !w.c.some(function (v) { return st.c.indexOf(v) >= 0; })) return false;
    if (exceto !== 'pdf' && st.pdf) { if ((st.pdf === '1') !== w.pdf) return false; }
    if (exceto !== 'ano' && (st.de || st.ate)) {
      if (!w.y) return false;
      if (st.de && w.y < +st.de) return false;
      if (st.ate && w.y > +st.ate) return false;
    }
    return true;
  }
  function conta(k, fn) {
    var m = {};
    DB.forEach(function (w) { if (passa(w, k)) fn(w).forEach(function (v) { m[v] = (m[v] || 0) + 1; }); });
    return m;
  }
  function ordena(m, n) {
    return Object.keys(m).map(function (k) { return [k, m[k]]; }).sort(function (a, b) { return b[1] - a[1]; }).slice(0, n || 999);
  }
  function alterna(k, v) {
    var i = st[k].indexOf(v);
    if (i >= 0) st[k].splice(i, 1); else st[k].push(v);
  }
  function temFiltro() { return !!(st.t.length || st.d.length || st.m.length || st.c.length || st.pdf || st.de || st.ate); }

  // ---------------------------------------------------------------- desenho
  function kpi(rot, valor, sub, cor, extra) {
    return '<div class="numero numero--' + cor + (extra ? ' ' + extra : '') + '"><span class="numero__rotulo">' + esc(rot) + '</span>' +
      '<span class="numero__valor">' + esc(valor) + '</span><small>' + esc(sub) + '</small></div>';
  }
  function desenhaKpis(r) {
    var npdf = 0, aut = {}, mods = {}, y0 = 0, y1 = 0;
    r.forEach(function (w) {
      if (w.pdf) npdf++;
      w.a.forEach(function (a) { aut[a] = 1; });
      w.m.forEach(function (m) { mods[m] = 1; });
      if (w.y) { if (!y0 || w.y < y0) y0 = w.y; if (w.y > y1) y1 = w.y; }
    });
    var pct = r.length ? Math.round(100 * npdf / r.length) : 0;
    el('pKpis').innerHTML =
      kpi(P.k_trab, fmt(r.length), P.k_trab_s, 'laranja') +
      kpi(P.k_pdf, pct + '%', tpl(P.k_pdf_s, { n: fmt(npdf) }), 'verde') +
      kpi(P.k_aut, fmt(Object.keys(aut).length), P.k_aut_s, 'azul') +
      kpi(P.k_mod, fmt(Object.keys(mods).length), P.k_mod_s, 'tinta') +
      kpi(P.k_per, y0 ? (y0 === y1 ? String(y0) : y0 + '–' + y1) : '—', P.k_per_s, 'azul', 'numero--compacto');
  }

  // gráfico de colunas verticais (mesmo visual do repositório); cada coluna é um botão de filtro
  function colunas(id, titulo, sub, serie, k, nome, ativo, curto) {
    var vmax = 1;
    serie.forEach(function (p) { if (p[1] > vmax) vmax = p[1]; });
    var h = '<section class="painel__cartao" aria-labelledby="' + id + '"><h3 id="' + id + '">' + esc(titulo) + '</h3>' +
      '<p class="painel__sub">' + esc(sub) + '</p>';
    if (!serie.length) return h + '<p class="painel__vazio">' + esc(P.vazio) + '</p></section>';
    h += '<div class="colunas-wrap"><ul class="colunas colunas--painel' + (curto ? ' colunas--curtas' : ' colunas--longas') + '">';
    serie.forEach(function (p) {
      var on = ativo(p[0]), alt = Math.round(170 * p[1] / vmax);
      h += '<li><button type="button" data-k="' + k + '" data-v="' + esc(p[0]) + '" aria-pressed="' + (on ? 'true' : 'false') + '"' +
        (on ? ' class="ativo"' : '') + ' aria-label="' + esc(nome(p[0]) + ': ' + fmt(p[1]) + ' ' + (p[1] === 1 ? U.trab_1 : U.trab_n)) + '">' +
        '<span class="colunas__valor" aria-hidden="true">' + fmt(p[1]) + '</span>' +
        '<span class="colunas__barra" style="height:' + (p[1] ? Math.max(3, alt) : 0) + 'px" aria-hidden="true"></span>' +
        '<span class="colunas__ano" aria-hidden="true" title="' + esc(nome(p[0])) + '">' + esc(nome(p[0])) + '</span></button></li>';
    });
    h += '</ul></div>' + tabela(titulo, serie, nome) + '</section>';
    return h;
  }
  function tabela(titulo, serie, nome) {
    return '<details class="painel__tabela"><summary>' + esc(P.ver_tabela) + '</summary><table><caption class="sr-only">' + esc(titulo) +
      '</caption><thead><tr><th scope="col">' + esc(P.item) + '</th><th scope="col">' + esc(P.qtd) + '</th></tr></thead><tbody>' +
      serie.map(function (p) { return '<tr><th scope="row">' + esc(nome(p[0])) + '</th><td>' + fmt(p[1]) + '</td></tr>'; }).join('') +
      '</tbody></table></details>';
  }
  // rosca: com e sem PDF
  function rosca(r) {
    var m = conta('pdf', function (w) { return [w.pdf ? '1' : '0']; });
    var com = m['1'] || 0, sem = m['0'] || 0, tot = com + sem, pct = tot ? Math.round(100 * com / tot) : 0;
    var C = 2 * Math.PI * 42, arco = tot ? C * com / tot : 0;
    var nome = function (v) { return v === '1' ? P.com_pdf : P.sem_pdf; };
    var bt = function (v, n, cls) {
      var on = st.pdf === v;
      return '<li><button type="button" class="painel__leg ' + cls + (on ? ' ativo' : '') + '" data-k="pdf" data-v="' + v + '" aria-pressed="' + on + '">' +
        '<span class="painel__leg-cor" aria-hidden="true"></span>' + esc(nome(v)) + ' <strong>' + fmt(n) + '</strong></button></li>';
    };
    return '<section class="painel__cartao" aria-labelledby="pgPdf"><h3 id="pgPdf">' + esc(P.g_pdf) + '</h3><p class="painel__sub">' + esc(P.g_pdf_s) + '</p>' +
      '<div class="rosca"><svg viewBox="0 0 100 100" role="img" aria-label="' + esc(tpl(P.rosca_alt, { p: pct })) + '">' +
      '<circle cx="50" cy="50" r="42" fill="none" stroke="var(--pd-laranja-claro)" stroke-width="14"/>' +
      '<circle cx="50" cy="50" r="42" fill="none" stroke="var(--pd-verde)" stroke-width="14" stroke-dasharray="' + arco.toFixed(1) + ' ' + C.toFixed(1) + '" transform="rotate(-90 50 50)"/>' +
      '<text x="50" y="50" text-anchor="middle" dominant-baseline="central" class="rosca__pct">' + pct + '%</text></svg>' +
      '<ul class="lista-limpa painel__legenda">' + bt('1', com, 'painel__leg--com') + bt('0', sem, 'painel__leg--sem') + '</ul></div>' +
      tabela(P.g_pdf, [['1', com], ['0', sem]], nome) + '</section>';
  }
  function serieAnos() {
    var m = conta('ano', function (w) { return w.y ? [String(w.y)] : []; });
    var s = [], ate = 0, y;
    Object.keys(m).forEach(function (k) { if (+k <= 1999) ate += m[k]; });
    if (ate) s.push(['-1999', ate]);
    for (y = 2000; y <= HOJE; y++) s.push([String(y), m[y] || 0]);
    return s;
  }
  function nomeAno(v) { return v === '-1999' ? P.ate1999 : v; }
  function anoAtivo(v) {
    if (v === '-1999') return st.ate === '1999' && st.de === String(YMIN);
    return st.de === v && st.ate === v;
  }

  function desenha() {
    var r = DB.filter(function (w) { return passa(w, null); });
    desenhaKpis(r);
    var g = '';
    g += colunas('pgAno', P.g_ano, P.g_ano_s, serieAnos(), 'ano', nomeAno, anoAtivo, true);
    g += colunas('pgMod', P.g_mod, P.g_mod_s, ordena(conta('m', function (w) { return w.m; }), 20), 'm',
      function (v) { return MOD.nome[v] || v; }, function (v) { return st.m.indexOf(v) >= 0; });
    g += colunas('pgDef', P.g_def, P.g_def_s, ordena(conta('d', function (w) { return w.d; })), 'd',
      function (v) { return DEF.nome[v] || v; }, function (v) { return st.d.indexOf(v) >= 0; });
    g += colunas('pgTipo', P.g_tipo, P.g_tipo_s, ordena(conta('t', function (w) { return w.tp ? [w.tp] : []; })), 't',
      nomeTipo, function (v) { return st.t.indexOf(v) >= 0; });
    g += rosca(r);
    g += colunas('pgChave', P.g_chave, P.g_chave_s, ordena(conta('c', function (w) { return w.c; }), 15), 'c',
      nomeChave, function (v) { return st.c.indexOf(v) >= 0; });
    var foco = document.activeElement && el('pGraficos').contains(document.activeElement) ?
      [document.activeElement.getAttribute('data-k'), document.activeElement.getAttribute('data-v')] : null;
    el('pGraficos').innerHTML = g;
    // anos: começa mostrando os mais recentes (rolagem no fim)
    var wa = el('pGraficos').querySelector('#pgAno ~ .colunas-wrap');
    if (wa) wa.scrollLeft = wa.scrollWidth;
    if (foco && foco[0]) {
      var alvo = el('pGraficos').querySelector('[data-k="' + foco[0] + '"][data-v="' + (window.CSS && CSS.escape ? CSS.escape(foco[1]) : foco[1]) + '"]');
      if (alvo) alvo.focus();
    }
    desenhaSelecao(r);
  }

  // filtros ativos (chips), resumo para leitor de tela e link para a busca
  function desenhaSelecao(r) {
    var defs = [];
    if (st.de || st.ate) defs.push(['ano', '', P.f_ano + ': ' + (st.de === String(YMIN) && st.ate === '1999' ? P.ate1999 : (st.de === st.ate ? st.de : (st.de || '…') + '–' + (st.ate || '…')))]);
    st.t.forEach(function (v) { defs.push(['t', v, P.f_tipo + ': ' + nomeTipo(v)]); });
    st.m.forEach(function (v) { defs.push(['m', v, P.f_mod + ': ' + (MOD.nome[v] || v)]); });
    st.d.forEach(function (v) { defs.push(['d', v, P.f_def + ': ' + (DEF.nome[v] || v)]); });
    st.c.forEach(function (v) { defs.push(['c', v, P.f_chave + ': ' + nomeChave(v)]); });
    if (st.pdf) defs.push(['pdf', st.pdf, st.pdf === '1' ? P.com_pdf : P.sem_pdf]);
    el('pChips').innerHTML = defs.length ? defs.map(function (d) {
      return '<button type="button" class="chip" data-rem="' + d[0] + '" data-v="' + esc(d[1]) + '"><span>' + esc(d[2]) +
        '</span><span aria-hidden="true">×</span><span class="sr-only"> — ' + esc(P.remover) + '</span></button>';
    }).join('') : '<span class="texto-cinza">' + esc(P.sem_filtro) + '</span>';
    el('pLimpar').hidden = !temFiltro();
    el('pResumo').textContent = tpl(r.length === 1 ? P.resumo_1 : P.resumo_n, { n: fmt(r.length) });
    // link para a busca com os filtros que ela entende
    var q = [];
    ['t', 'm', 'd', 'c'].forEach(function (k) { if (st[k].length) q.push(k + '=' + encodeURIComponent(st[k].join(','))); });
    if (st.de) q.push('de=' + st.de);
    if (st.ate) q.push('ate=' + st.ate);
    if (st.pdf === '1') q.push('pdf=1');
    el('pBusca').href = 'titulo' + SUF + '.html' + (q.length ? '?' + q.join('&') : '');
  }

  // ---------------------------------------------------------------- eventos
  el('pGraficos').addEventListener('click', function (ev) {
    var b = ev.target.closest('button[data-k]'); if (!b) return;
    var k = b.getAttribute('data-k'), v = b.getAttribute('data-v');
    if (k === 'ano') {
      if (anoAtivo(v)) { st.de = ''; st.ate = ''; }
      else if (v === '-1999') { st.de = String(YMIN); st.ate = '1999'; }
      else { st.de = v; st.ate = v; }
    } else if (k === 'pdf') st.pdf = st.pdf === v ? '' : v;
    else alterna(k, v);
    desenha();
  });
  el('pChips').addEventListener('click', function (ev) {
    var b = ev.target.closest('[data-rem]'); if (!b) return;
    var k = b.getAttribute('data-rem'), v = b.getAttribute('data-v');
    if (k === 'ano') { st.de = ''; st.ate = ''; }
    else if (k === 'pdf') st.pdf = '';
    else alterna(k, v);
    desenha();
    el('pChips').querySelector('.chip') ? el('pChips').querySelector('.chip').focus() : el('pBusca').focus();
  });
  el('pLimpar').addEventListener('click', function () {
    st = { t: [], d: [], m: [], c: [], pdf: '', de: '', ate: '' };
    desenha(); el('pBusca').focus();
  });

  raiz.removeAttribute('hidden');
  var ns = el('pCarregando'); if (ns) ns.remove();
  desenha();
})();
