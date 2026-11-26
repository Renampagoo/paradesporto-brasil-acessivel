/* Paradesporto Brasil + Acessível — repositório, navegação no estilo PubMed / Scopus
 * Páginas:
 *   titulo.html   busca e resultados
 *                 ?q= termo  ?campo= titulo|autor|chave|fonte  ?av= busca avançada (op|campo|termo~...)
 *                 filtros: ?t= tipos  ?a= autores  ?c= palavras-chave  ?f= fontes (listas separadas por ",")
 *                 ?de= ?ate= anos  ?pdf=1  ?l= letra inicial  ?ord=  ?por=  ?p=
 *                 compatível com os links antigos: ?b= (busca no título)  ?ano= (ano, -1999, s/d)
 *   autor.html    galeria (?b= ?l= ?p=) ou perfil do autor (?a=ID)
 *   palavra-chave.html  lista filtrável (?b= ?l=)
 *   trabalho.html ficha (?ct=ID), com citar, exportar, semelhantes e navegação entre resultados
 * Dados: window.DB_TRABALHOS / DB_TIPOS / DB_CHAVES / DB_ORIGEM / DB_REDIR / DB_AUTORES,
 *        preenchidos por pd-dados.js com a resposta de GET /api/repositorio (backend)
 * Textos: window.PD_UI (gerado por backend/gerador/build.py no idioma da página)
 */
(function () {
  'use strict';
  var U = window.PD_UI || {};
  var LANG = U.lang || 'pt-br';
  var SUF = document.body.getAttribute('data-suf') || '';
  var NF = new Intl.NumberFormat(U.locale || 'pt-BR');
  var LISTA = 'titulo' + SUF + '.html', FICHA = 'trabalho' + SUF + '.html', AUTOR = 'autor' + SUF + '.html';

  // ---------------------------------------------------------------- utilidades
  function fmt(n) { return NF.format(n); }
  function tpl(s, o) { return String(s || '').replace(/\{(\w+)\}/g, function (_, k) { return o[k] != null ? o[k] : ''; }); }
  function norm(s) { return String(s || '').normalize('NFD').replace(/[̀-ͯ]/g, '').toUpperCase(); }
  function esc(s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  }
  function params() {
    var o = {};
    location.search.replace(/^\?/, '').split('&').forEach(function (kv) {
      if (!kv) return;
      var i = kv.indexOf('='), k = i < 0 ? kv : kv.slice(0, i), v = i < 0 ? '' : kv.slice(i + 1);
      try { o[decodeURIComponent(k)] = decodeURIComponent(v.replace(/\+/g, ' ')); } catch (e) { o[k] = v; }
    });
    return o;
  }
  function qs(st, padrao) {
    var partes = [];
    Object.keys(st).forEach(function (k) {
      var v = st[k];
      if (Array.isArray(v)) v = v.join(',');
      if (v === '' || v == null || (padrao && String(v) === String(padrao[k]))) return;
      partes.push(encodeURIComponent(k) + '=' + encodeURIComponent(v));
    });
    return partes.length ? '?' + partes.join('&') : '';
  }
  function trocaURL(q) {
    try { history.replaceState(null, '', location.pathname + q + location.hash); } catch (e) { /* file:// */ }
    document.querySelectorAll('.idiomas a').forEach(function (a) {
      a.setAttribute('href', a.getAttribute('href').split(/[?#]/)[0] + q);
    });
  }
  function debounce(fn, ms) {
    var t; return function () { var a = arguments, s = this; clearTimeout(t); t = setTimeout(function () { fn.apply(s, a); }, ms); };
  }
  function guarda(tipo, chave, valor) {
    try { window[tipo].setItem(chave, JSON.stringify(valor)); } catch (e) { /* armazenamento indisponível */ }
  }
  function le(tipo, chave, padrao) {
    try { var v = window[tipo].getItem(chave); return v ? JSON.parse(v) : padrao; } catch (e) { return padrao; }
  }
  function nomeTipo(id) { var t = (window.DB_TIPOS || {})[id]; return t ? (t[LANG] || t['pt-br']) : ''; }
  function nomeChave(id) { var c = (window.DB_CHAVES || {})[id]; return c ? (c[LANG] || c['pt-br']) : ''; }
  var _aut = null;
  function autores() {
    if (!_aut) { _aut = {}; (window.DB_AUTORES || []).forEach(function (a) { _aut[a[0]] = a; }); }
    return _aut;
  }
  function nomeAutor(id) { var a = autores()[id]; return a ? a[1] : ''; }
  function tituloDe(w) { return (w.t && w.t.trim()) ? w.t : tpl(U.sem_titulo, { id: w.id }); }
  function plural(n, um, varios) { return tpl(n === 1 ? um : varios, { n: fmt(n) }); }
  var NOVA = ' <span class="sr-only">' + esc(U.nova_aba) + '</span>';
  var I_EXT = '<svg class="icone-ext" viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path d="M14 4h6v6M20 4l-9 9M18 14v5a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V7a1 1 0 0 1 1-1h5" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/></svg>';

  // índices normalizados (uma vez)
  var _prep = false, YMIN = 0, YMAX = 0;
  // modalidades esportivas (backend/data/modalidades.json, embutidas em PD_UI.modalidades):
  // o trabalho entra na modalidade se tiver uma das palavras-chave ou se o título tiver um dos termos
  var _mod = null;
  function modalidades() {
    if (!_mod) {
      _mod = { lista: [], nome: {} };
      (U.modalidades || []).forEach(function (m) {
        var termos = (m[3] || []).map(function (t) { return t.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'); });
        _mod.lista.push({ id: m[0], chaves: (m[2] || []).map(String), re: termos.length ? new RegExp('(^|[^A-Z0-9])(' + termos.join('|') + ')($|[^A-Z0-9])') : null });
        _mod.nome[m[0]] = m[1];
      });
    }
    return _mod;
  }
  function nomeModalidade(id) { return modalidades().nome[id] || id; }
  var _def = null;
  function deficiencias() {
    if (!_def) {
      _def = { lista: [], nome: {} };
      (U.deficiencias || []).forEach(function (m) {
        var termos = (m[3] || []).map(function (t) { return t.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'); });
        _def.lista.push({ id: m[0], chaves: (m[2] || []).map(String), re: termos.length ? new RegExp('(^|[^A-Z0-9])(' + termos.join('|') + ')($|[^A-Z0-9])') : null });
        _def.nome[m[0]] = m[1];
      });
    }
    return _def;
  }
  function deficienciasDe(w) {
    var cs = (w.c || []).map(String), r = [];
    deficiencias().lista.forEach(function (m) {
      if (m.chaves.some(function (c) { return cs.indexOf(c) >= 0; }) || (m.re && m.re.test(w._t))) r.push(m.id);
    });
    return r;
  }
  function modalidadesDe(w) {
    var cs = (w.c || []).map(String), r = [];
    modalidades().lista.forEach(function (m) {
      if (m.chaves.some(function (c) { return cs.indexOf(c) >= 0; }) || (m.re && m.re.test(w._t))) r.push(m.id);
    });
    return r;
  }
  function prepara() {
    if (_prep) return window.DB_TRABALHOS || [];
    _prep = true;
    var DB = window.DB_TRABALHOS || [];
    DB.forEach(function (w) {
      w._t = norm(w.t); w._i = w._t.charAt(0); w._y = parseInt(w.y, 10) || 0;
      w._au = norm((w.a || []).map(nomeAutor).join(' | '));
      w._k = norm((w.c || []).map(function (id) {
        var c = (window.DB_CHAVES || {})[id]; return c ? [c['pt-br'], c.en, c.es].join(' ') : '';
      }).join(' | '));
      w._f = norm(w.pub || '').replace(/\s+/g, ' ').trim();
      w._a1 = norm(nomeAutor((w.a || [])[0]) || '~');
      w._m = modalidadesDe(w);
      w._d = deficienciasDe(w);
    });
    // limites do filtro de ano: do trabalho mais antigo da base até o ano atual (anos futuros são impossíveis)
    var hoje = new Date().getFullYear();
    DB.forEach(function (w) { if (w._y && w._y <= hoje) { if (!YMIN || w._y < YMIN) YMIN = w._y; if (w._y > YMAX) YMAX = w._y; } });
    if (!YMIN) { YMIN = 1900; YMAX = hoje; }
    return DB;
  }

  // ---------------------------------------------------------------- busca (termos, campos, relevância)
  var PESO = { titulo: 5, autor: 3, chave: 3, fonte: 1 };
  function termos(q) {
    var out = [], m, re = /"([^"]+)"|(\S+)/g, s = norm(q);
    while ((m = re.exec(s))) { var t = (m[1] || m[2]).replace(/^[^\w]+|[^\w]+$/g, ''); if (t) out.push(t); }
    return out;
  }
  function campoTexto(w, campo) {
    return campo === 'titulo' ? w._t : campo === 'autor' ? w._au : campo === 'chave' ? w._k : w._f;
  }
  // devolve a pontuação (0 = não casa) de um termo composto num campo ('' = todos os campos)
  function casa(w, ts, campo) {
    if (!ts.length) return 1;
    var total = 0;
    for (var i = 0; i < ts.length; i++) {
      var t = ts[i], melhor = 0;
      (campo ? [campo] : ['titulo', 'autor', 'chave', 'fonte']).forEach(function (c) {
        var txt = campoTexto(w, c), p = txt.indexOf(t);
        if (p >= 0) {
          var v = PESO[c];
          if (p === 0 || /\W/.test(txt.charAt(p - 1))) v += 1; // começo de palavra
          if (v > melhor) melhor = v;
        }
      });
      if (!melhor) return 0;
      total += melhor;
    }
    return total;
  }
  function parseAv(s) {
    return String(s || '').split('~').map(function (r) {
      var p = r.split('|');
      return { op: p[0] || 'E', campo: p[1] || '', termo: p.slice(2).join('|') };
    }).filter(function (r) { return r.termo.trim(); });
  }
  function serializaAv(rows) {
    return rows.filter(function (r) { return r.termo.trim(); }).map(function (r) {
      return [r.op, r.campo, r.termo.replace(/~/g, ' ')].join('|');
    }).join('~');
  }

  // ---------------------------------------------------------------- citação e exportação
  function iniciais(s) { return s.replace(/\./g, '. ').replace(/\s+/g, ' ').trim(); }
  function partesNome(n) {
    var i = n.indexOf(','); if (i < 0) return { sob: n.trim(), ini: '' };
    return { sob: n.slice(0, i).trim(), ini: n.slice(i + 1).trim() };
  }
  function capital(s) {
    return s.toLowerCase().replace(/(^|[\s\-'])(\S)/g, function (_, a, b) { return a + b.toUpperCase(); });
  }
  function abnt(w) {
    var ns = (w.a || []).map(nomeAutor).filter(Boolean).map(function (n) { var p = partesNome(n); return p.sob.toUpperCase() + (p.ini ? ', ' + iniciais(p.ini) : ''); });
    var aut = ns.length > 3 ? ns[0] + ' et al.' : ns.join('; ');
    var r = (aut ? aut + (/\.$/.test(aut) ? ' ' : '. ') : '') + tituloDe(w).replace(/\.$/, '') + '. ';
    if (w.pub) r += w.pub + ', ';
    if (w.cid) r += w.cid + ', ';
    if (w.vol) r += 'v. ' + w.vol + ', ';
    if (w.pag) r += 'p. ' + w.pag + ', ';
    r += (w.y || 's.d.') + '.';
    if (w.url) r += ' ' + (LANG === 'en' ? 'Available at: ' : LANG === 'es' ? 'Disponible en: ' : 'Disponível em: ') + w.url + '.';
    return r.replace(/, \./g, '.');
  }
  function apa(w) {
    var ns = (w.a || []).map(nomeAutor).filter(Boolean).map(function (n) { var p = partesNome(n); return capital(p.sob) + (p.ini ? ', ' + iniciais(p.ini) : ''); });
    var aut = ns.length <= 1 ? (ns[0] || '') : ns.length <= 20 ? ns.slice(0, -1).join(', ') + ', & ' + ns[ns.length - 1] : ns.slice(0, 19).join(', ') + ', … ' + ns[ns.length - 1];
    var r = (aut ? aut + ' ' : '') + '(' + (w.y || 'n.d.') + '). ' + tituloDe(w).replace(/\.$/, '') + '.';
    if (w.pub) r += ' ' + w.pub + (w.vol ? ', ' + w.vol : '') + (w.pag ? ', ' + w.pag : '') + '.';
    if (w.url) r += ' ' + w.url;
    return r;
  }
  function vancouver(w) {
    var ns = (w.a || []).map(nomeAutor).filter(Boolean).map(function (n) { var p = partesNome(n); return capital(p.sob) + ' ' + p.ini.replace(/[.\s]/g, ''); });
    var aut = ns.length > 6 ? ns.slice(0, 6).join(', ') + ', et al' : ns.join(', ');
    var r = (aut ? aut + '. ' : '') + tituloDe(w).replace(/\.$/, '') + '. ';
    if (w.pub) r += w.pub + '. ';
    r += (w.y || '') + (w.vol ? ';' + w.vol : '') + (w.pag ? ':' + w.pag : '') + '.';
    return r.replace(/\. \./g, '.');
  }
  var RIS_TIPO = { 1: 'JOUR', 2: 'ABST', 3: 'CPAPER', 4: 'BOOK', 5: 'CHAP', 6: 'BOOK', 7: 'CONF', 8: 'THES', 9: 'THES', 10: 'THES', 11: 'RPRT', 12: 'GEN', 13: 'GEN', 14: 'JFULL', 15: 'PAMP' };
  var BIB_TIPO = { 1: 'article', 2: 'inproceedings', 3: 'inproceedings', 4: 'book', 5: 'incollection', 6: 'manual', 7: 'proceedings', 8: 'phdthesis', 9: 'mastersthesis', 10: 'misc', 11: 'techreport', 12: 'misc', 13: 'misc', 14: 'misc', 15: 'booklet' };
  function urlPdf(w) { return w.arq ? (w.loc ? w.arq : (window.DB_ORIGEM || '') + w.arq) : ''; }
  function ris(w) {
    var L = ['TY  - ' + (RIS_TIPO[w.tp] || 'GEN'), 'TI  - ' + tituloDe(w)];
    (w.a || []).forEach(function (id) { var n = nomeAutor(id); if (n) L.push('AU  - ' + n); });
    if (w.y) L.push('PY  - ' + w.y);
    if (w.pub) L.push((w.tp === 1 ? 'JO' : 'PB') + '  - ' + w.pub);
    if (w.vol) L.push('VL  - ' + w.vol);
    if (w.pag) { var pg = String(w.pag).split(/\s*[-–]\s*/); L.push('SP  - ' + pg[0]); if (pg[1]) L.push('EP  - ' + pg[1]); }
    if (w.cid) L.push('CY  - ' + w.cid);
    if (w.isbn) L.push('SN  - ' + w.isbn);
    if (w.url) L.push('UR  - ' + w.url);
    if (w.arq) L.push('L1  - ' + urlPdf(w));
    (w.c || []).forEach(function (id) { L.push('KW  - ' + nomeChave(id)); });
    L.push('ID  - PD' + w.id, 'ER  - ');
    return L.join('\r\n');
  }
  function bibEsc(s) { return String(s).replace(/[{}]/g, ''); }
  function bib(w) {
    var tipo = BIB_TIPO[w.tp] || 'misc';
    var campos = [['title', '{' + bibEsc(tituloDe(w)) + '}'],
      ['author', (w.a || []).map(nomeAutor).filter(Boolean).map(bibEsc).join(' and ')]];
    if (w.pub) campos.push([tipo === 'article' ? 'journal' : (tipo === 'inproceedings' || tipo === 'incollection') ? 'booktitle' : 'publisher', bibEsc(w.pub)]);
    if (w.y) campos.push(['year', w.y]);
    if (w.vol) campos.push(['volume', bibEsc(w.vol)]);
    if (w.pag) campos.push(['pages', bibEsc(String(w.pag).replace(/\s*[-–]\s*/, '--'))]);
    if (w.cid) campos.push(['address', bibEsc(w.cid)]);
    if (w.isbn) campos.push(['isbn', bibEsc(w.isbn)]);
    if (w.url) campos.push(['url', w.url]);
    if (w.c && w.c.length) campos.push(['keywords', w.c.map(nomeChave).map(bibEsc).join(', ')]);
    return '@' + tipo + '{pd' + w.id + ',\n' + campos.filter(function (c) { return c[1]; }).map(function (c) {
      return '  ' + c[0] + ' = {' + c[1] + '}';
    }).join(',\n') + '\n}';
  }
  function csvCel(s) { s = String(s == null ? '' : s); return /[",;\n]/.test(s) ? '"' + s.replace(/"/g, '""') + '"' : s; }
  function csv(lista) {
    var cab = ['id', 'titulo', 'autores', 'fonte', 'ano', 'tipo', 'volume', 'paginas', 'cidade_pais', 'isbn', 'url', 'pdf', 'palavras_chave'];
    return '﻿' + cab.join(',') + '\r\n' + lista.map(function (w) {
      return [w.id, tituloDe(w), (w.a || []).map(nomeAutor).join('; '), w.pub, w.y, nomeTipo(w.tp), w.vol, w.pag, w.cid,
        w.isbn, w.url, urlPdf(w), (w.c || []).map(nomeChave).join('; ')].map(csvCel).join(',');
    }).join('\r\n');
  }
  function baixa(lista, formato) {
    if (!lista.length) return;
    var txt = formato === 'bib' ? lista.map(bib).join('\n\n') : formato === 'csv' ? csv(lista) : lista.map(ris).join('\r\n\r\n');
    var tipo = formato === 'csv' ? 'text/csv' : formato === 'bib' ? 'application/x-bibtex' : 'application/x-research-info-systems';
    var a = document.createElement('a');
    a.href = URL.createObjectURL(new Blob([txt], { type: tipo + ';charset=utf-8' }));
    a.download = 'repositorio-paradesporto-' + lista.length + '.' + (formato === 'bib' ? 'bib' : formato);
    document.body.appendChild(a); a.click();
    setTimeout(function () { URL.revokeObjectURL(a.href); a.remove(); }, 1000);
  }
  function copia(texto, botao) {
    var ok = function () {
      var antes = botao.textContent; botao.textContent = U.copiado;
      setTimeout(function () { botao.textContent = antes; }, 1600);
    };
    if (navigator.clipboard && window.isSecureContext) navigator.clipboard.writeText(texto).then(ok, function () { copiaAntigo(texto); ok(); });
    else { copiaAntigo(texto); ok(); }
  }
  function copiaAntigo(texto) {
    var t = document.createElement('textarea'); t.value = texto; t.setAttribute('readonly', ''); t.style.position = 'absolute'; t.style.left = '-9999px';
    document.body.appendChild(t); t.select();
    try { document.execCommand('copy'); } catch (e) { /* sem suporte */ }
    t.remove();
  }
  function abreCitar(lista) {
    var dlg = document.getElementById('dlgCitar');
    if (!dlg || !lista.length) return;
    document.getElementById('dlgCitarT').textContent = lista.length === 1 ? U.citar_h : tpl(U.citar_h_n, { n: fmt(lista.length) });
    var estilos = [['ABNT', abnt], ['APA', apa], ['Vancouver', vancouver]];
    var h = estilos.map(function (e, i) {
      var txt = lista.map(e[1]).join('\n\n');
      return '<section class="citacao" aria-labelledby="cit' + i + '"><h3 id="cit' + i + '">' + e[0] + '</h3>' +
        '<p class="citacao__txt" id="citTxt' + i + '">' + esc(txt).replace(/\n\n/g, '<br><br>') + '</p>' +
        '<button type="button" class="botao botao--mini" data-copiar="' + i + '">' + esc(U.copiar) + '<span class="sr-only"> ' + e[0] + '</span></button></section>';
    }).join('');
    h += '<p class="rotulo mt-1">' + esc(U.exportar_ref) + '</p><div class="botoes">' +
      ['ris', 'bib', 'csv'].map(function (f) {
        return '<button type="button" class="botao botao--mini" data-exp="' + f + '">' + esc(U.baixar) + ' ' + (f === 'bib' ? 'BibTeX' : f.toUpperCase()) + '</button>';
      }).join('') + '</div>';
    var corpo = document.getElementById('dlgCitarCorpo');
    corpo.innerHTML = h;
    corpo.onclick = function (ev) {
      var b = ev.target.closest('[data-copiar]');
      if (b) { var i = +b.getAttribute('data-copiar'); copia(lista.map(estilos[i][1]).join('\n\n'), b); return; }
      var x = ev.target.closest('[data-exp]');
      if (x) baixa(lista, x.getAttribute('data-exp'));
    };
    if (dlg.showModal) dlg.showModal(); else dlg.setAttribute('open', '');
  }

  // ---------------------------------------------------------------- componentes comuns
  function marcaLetra(L) {
    document.querySelectorAll('.letras a').forEach(function (a) {
      if ((a.getAttribute('data-l') || '') === L) a.setAttribute('aria-current', 'true');
      else a.removeAttribute('aria-current');
    });
  }
  function paginacao(nav, p, paginas, ir) {
    if (!nav) return;
    if (paginas <= 1) { nav.innerHTML = ''; return; }
    var nums = [], i;
    for (i = 1; i <= paginas; i++) {
      if (i === 1 || i === paginas || Math.abs(i - p) <= 2) nums.push(i);
      else if (nums[nums.length - 1] !== '…') nums.push('…');
    }
    var h = '<ul>';
    h += '<li><button type="button" data-p="' + (p - 1) + '"' + (p === 1 ? ' disabled' : '') + '>‹ ' + esc(U.anterior) + '</button></li>';
    nums.forEach(function (n) {
      if (n === '…') { h += '<li class="reticencias" aria-hidden="true">…</li>'; return; }
      h += '<li><button type="button" data-p="' + n + '" aria-label="' + esc(tpl(U.pagina, { n: n })) + '"' +
        (n === p ? ' aria-current="page"' : '') + '>' + n + '</button></li>';
    });
    h += '<li><button type="button" data-p="' + (p + 1) + '"' + (p === paginas ? ' disabled' : '') + '>' + esc(U.proxima) + ' ›</button></li>';
    nav.innerHTML = h + '</ul>';
    nav.onclick = function (ev) {
      var b = ev.target.closest('button[data-p]');
      if (!b || b.disabled) return;
      ir(parseInt(b.getAttribute('data-p'), 10));
    };
  }
  function focaResultados() {
    var h = document.getElementById('hResultados');
    if (h) { h.focus({ preventScroll: true }); h.scrollIntoView({ block: 'start' }); window.scrollBy(0, -16); }
  }
  function refItem(w) {
    var p = [];
    if (w.pub) p.push(esc(w.pub));
    if (w.y) p.push(esc(w.y));
    if (w.vol) p.push('v. ' + esc(w.vol));
    if (w.pag) p.push('p. ' + esc(w.pag));
    return p.join(' · ');
  }
  function linhaAutores(w, max) {
    var ids = (w.a || []).filter(nomeAutor), m = max || 6;
    var h = ids.slice(0, m).map(function (id) { return '<a href="' + AUTOR + '?a=' + id + '">' + esc(nomeAutor(id)) + '</a>'; }).join('; ');
    return h + (ids.length > m ? ' ' + esc(U.et_al) : '');
  }
  function itemSimples(w) {
    return '<li class="trabalho"><a class="trabalho__titulo" href="' + FICHA + '?ct=' + w.id + '">' + esc(tituloDe(w)) + '</a>' +
      '<p class="trabalho__autores">' + linhaAutores(w, 4) + '</p><p class="trabalho__ref">' + refItem(w) + '</p></li>';
  }

  // ---------------------------------------------------------------- busca e resultados
  function initBusca() {
    var lista = document.getElementById('listaTrabalhos');
    if (!lista) return;
    var DB = prepara();
    var q0 = params();
    var PADRAO = { q: '', campo: '', av: '', t: '', m: '', d: '', a: '', c: '', f: '', de: '', ate: '', sd: '', pdf: '', l: '', ord: '', por: '20', p: 1 };
    var st = {};
    Object.keys(PADRAO).forEach(function (k) { st[k] = q0[k] != null ? q0[k] : PADRAO[k]; });
    // compatibilidade com os links antigos
    if (q0.b && !st.q) { st.q = q0.b; st.campo = 'titulo'; }
    if (q0.ano) {
      if (q0.ano === '-1999') st.ate = '1999';
      else if (q0.ano === 's/d') st.sd = '1';
      else { st.de = q0.ano; st.ate = q0.ano; }
    }
    if (q0.ord === 'titulo' || q0.ord === 'recente' || q0.ord === 'antigo') st.ord = q0.ord;
    ['t', 'm', 'd', 'a', 'c', 'f'].forEach(function (k) { st[k] = st[k] ? String(st[k]).split(',').filter(Boolean) : []; });
    st.l = String(st.l || '').toUpperCase(); st.p = parseInt(st.p, 10) || 1;
    if (['20', '50', '100'].indexOf(String(st.por)) < 0) st.por = '20';

    var el = function (id) { return document.getElementById(id); };
    var form = el('formBusca'), inQ = el('q'), sCampo = el('campo'), sOrd = el('fOrd'), sPor = el('fPor'),
      status = el('status'), chips = el('chips'), nav = el('paginacao'), facetas = el('facetas');
    var sel = le('sessionStorage', 'pd_sel', []);
    var abertos = {};
    var buscaF = {}, grupos = {};  // texto digitado na pesquisa de cada filtro e dados do último desenho
    var ultimo = [];

    function ordAtual() { return st.ord || (st.q || st.av ? 'relevancia' : 'titulo'); }
    function paraCampos() {
      inQ.value = st.q; sCampo.value = st.campo; sOrd.value = ordAtual(); sPor.value = st.por;
    }

    // ----- busca avançada (construtor de linhas)
    var avLinhas = el('avLinhas'), tplCampos = el('tplCampos');
    function linhaAv(r, i) {
      var n = i + 1;
      var op = i === 0 ? '<span class="av-op av-op--vazio" aria-hidden="true"></span>' :
        '<span class="av-op"><label class="sr-only" for="avOp' + n + '">' + esc(tpl(U.av_op, { n: n })) + '</label>' +
        '<select id="avOp' + n + '" data-k="op">' + ['E', 'OU', 'NAO'].map(function (o) {
          return '<option value="' + o + '"' + (r.op === o ? ' selected' : '') + '>' + esc(U[{ E: 'op_e', OU: 'op_ou', NAO: 'op_nao' }[o]]) + '</option>';
        }).join('') + '</select></span>';
      return '<li class="av-linha">' + op +
        '<span><label class="sr-only" for="avCampo' + n + '">' + esc(tpl(U.av_campo, { n: n })) + '</label>' +
        '<select id="avCampo' + n + '" data-k="campo">' + tplCampos.innerHTML + '</select></span>' +
        '<span class="av-termo"><label class="sr-only" for="avTermo' + n + '">' + esc(tpl(U.av_termo, { n: n })) + '</label>' +
        '<input id="avTermo' + n + '" data-k="termo" type="search" autocomplete="off" value="' + esc(r.termo) + '"></span>' +
        '<button type="button" class="botao botao--mini av-rem" data-rem="' + i + '" aria-label="' + esc(tpl(U.av_rem, { n: n })) + '">×</button></li>';
    }
    function desenhaAv(rows, focar) {
      if (!avLinhas) return;
      avLinhas.innerHTML = rows.map(linhaAv).join('');
      rows.forEach(function (r, i) { var s = avLinhas.querySelectorAll('select[data-k="campo"]')[i]; if (s) s.value = r.campo; });
      if (focar != null) { var f = el('avTermo' + (focar + 1)); if (f) f.focus(); }
    }
    function leAv() {
      return Array.prototype.map.call(avLinhas.querySelectorAll('.av-linha'), function (li, i) {
        var op = li.querySelector('[data-k="op"]');
        return { op: i === 0 ? 'E' : (op ? op.value : 'E'), campo: li.querySelector('[data-k="campo"]').value, termo: li.querySelector('[data-k="termo"]').value };
      });
    }
    if (avLinhas) {
      var iniRows = parseAv(st.av);
      desenhaAv(iniRows.length ? iniRows : [{ op: 'E', campo: '', termo: '' }, { op: 'E', campo: '', termo: '' }]);
      if (st.av || location.hash === '#avancada') el('avancada').open = true;
      el('avAdd').addEventListener('click', function () { var r = leAv(); r.push({ op: 'E', campo: '', termo: '' }); desenhaAv(r, r.length - 1); });
      el('avLimpar').addEventListener('click', function () { desenhaAv([{ op: 'E', campo: '', termo: '' }, { op: 'E', campo: '', termo: '' }], 0); st.av = ''; st.p = 1; render(false); });
      avLinhas.addEventListener('click', function (ev) {
        var b = ev.target.closest('[data-rem]'); if (!b) return;
        var r = leAv(); r.splice(+b.getAttribute('data-rem'), 1);
        if (!r.length) r.push({ op: 'E', campo: '', termo: '' });
        desenhaAv(r, Math.min(+b.getAttribute('data-rem'), r.length - 1));
      });
      el('formAvancada').addEventListener('submit', function (ev) {
        ev.preventDefault(); st.av = serializaAv(leAv()); st.p = 1; st.ord = ''; render(true); historico();
      });
    }

    // ----- filtragem
    var fontes = null;
    function fonteNome(k) {
      if (!fontes) { fontes = {}; DB.forEach(function (w) { if (w._f && !fontes[w._f]) fontes[w._f] = w.pub.trim(); }); }
      return fontes[k] || k;
    }
    function pontua(w) {
      var s = 1;
      if (st.q) { s = casa(w, termos(st.q), st.campo); if (!s) return 0; }
      if (st.av) {
        var rows = parseAv(st.av), ok = null, pts = 0;
        rows.forEach(function (r) {
          var m = casa(w, termos(r.termo), r.campo);
          if (ok === null) ok = !!m;
          else if (r.op === 'OU') ok = ok || !!m;
          else if (r.op === 'NAO') ok = ok && !m;
          else ok = ok && !!m;
          if (m && r.op !== 'NAO') pts += m;
        });
        if (ok === false) return 0;
        s += pts;
      }
      if (st.l && w._i !== st.l) return 0;
      return s;
    }
    // filtros de faceta; `exceto` ignora uma faceta (para contar as opções dela)
    function passa(w, exceto) {
      if (exceto !== 't' && st.t.length && st.t.indexOf(String(w.tp)) < 0) return false;
      if (exceto !== 'd' && st.d.length && !(w._d || []).some(function (id) { return st.d.indexOf(id) >= 0; })) return false;
      if (exceto !== 'm' && st.m.length && !(w._m || []).some(function (id) { return st.m.indexOf(id) >= 0; })) return false;
      if (exceto !== 'a' && st.a.length && !(w.a || []).some(function (id) { return st.a.indexOf(String(id)) >= 0; })) return false;
      if (exceto !== 'c' && st.c.length && !(w.c || []).some(function (id) { return st.c.indexOf(String(id)) >= 0; })) return false;
      if (exceto !== 'f' && st.f.length && st.f.indexOf(w._f) < 0) return false;
      if (exceto !== 'pdf' && st.pdf && !w.arq) return false;
      if (exceto !== 'ano') {
        if (st.sd) { if (w._y) return false; }
        else if (st.de || st.ate) {
          if (!w._y) return false;
          if (st.de && w._y < +st.de) return false;
          if (st.ate && w._y > +st.ate) return false;
        }
      }
      return true;
    }
    function ordena(r) {
      var o = ordAtual(), tit = function (x, y) { return x.o - y.o; };
      if (o === 'relevancia') r.sort(function (x, y) { return (y._s - x._s) || (y._y - x._y) || tit(x, y); });
      else if (o === 'recente') r.sort(function (x, y) { return (y._y - x._y) || tit(x, y); });
      else if (o === 'antigo') r.sort(function (x, y) { return ((x._y || 9999) - (y._y || 9999)) || tit(x, y); });
      else if (o === 'autor') r.sort(function (x, y) { return x._a1 < y._a1 ? -1 : x._a1 > y._a1 ? 1 : tit(x, y); });
      else r.sort(tit);
      return r;
    }

    // ----- facetas (contagem dinâmica)
    function conta(base, k, fn) {
      var m = {};
      base.forEach(function (w) { if (passa(w, k)) fn(w).forEach(function (v) { m[v] = (m[v] || 0) + 1; }); });
      return m;
    }
    function txtU(k, padrao) { return U[k] || padrao; }
    // lista de opções de um filtro: as marcadas ficam sempre visíveis (no topo); com texto na pesquisa
    // do filtro, mostra só as que contêm o texto (sem acento/maiúsculas), entre TODAS as opções
    function listaGrupo(k) {
      var g = grupos[k], ativos = st[k].map(String), termo = norm(buscaF[k] || '').trim();
      var itens = g.itens;
      if (termo) itens = itens.filter(function (it) { return ativos.indexOf(it[0]) >= 0 || norm(g.nome(it[0])).indexOf(termo) >= 0; });
      var total = itens.length, lim = g.limite || 8, n;
      if (termo) n = Math.min(total, Math.max(50, ativos.length));
      else n = abertos[k] ? Math.min(total, 50) : Math.min(total, Math.max(lim, ativos.length));
      var h = '<ul class="lista-limpa">';
      itens.slice(0, n).forEach(function (it, i) {
        var id = 'fx-' + k + '-' + String(it[0]).replace(/[^\w]/g, '_').slice(0, 40) + '-' + i;
        h += '<li><input type="checkbox" id="' + id + '" data-fk="' + k + '" value="' + esc(it[0]) + '"' + (ativos.indexOf(it[0]) >= 0 ? ' checked' : '') + '>' +
          '<label for="' + id + '"><span class="faceta__nome">' + esc(g.nome(it[0])) + '</span> <span class="faceta__n">' + fmt(it[1]) + '</span></label></li>';
      });
      h += '</ul>';
      var achados = termo ? itens.filter(function (it) { return ativos.indexOf(it[0]) < 0; }).length : 0;
      if (termo && !achados) h += '<p class="faceta__vazio">' + esc(txtU('fb_nada', 'Nenhum item encontrado.')) + '</p>';
      else if (termo && total > n) h += '<p class="faceta__vazio">' + esc(tpl(txtU('fb_mostrando', 'Mostrando {m} de {n}. Continue digitando para refinar.'), { m: fmt(n), n: fmt(total) })) + '</p>';
      if (!termo && total > lim) h += '<button type="button" class="link-limpar" data-mais="' + k + '" aria-expanded="' + (abertos[k] ? 'true' : 'false') + '">' + esc(abertos[k] ? U.menos : U.mais) + '</button>';
      return { html: h, achados: achados };
    }
    function grupo(k, titulo, contagem, nome, limite) {
      var ativos = st[k].map(String);
      var itens = Object.keys(contagem).map(function (v) { return [v, contagem[v]]; });
      ativos.forEach(function (v) { if (!contagem[v]) itens.push([v, 0]); });
      itens.sort(function (x, y) {
        var ax = ativos.indexOf(x[0]) >= 0, ay = ativos.indexOf(y[0]) >= 0;
        return (ay - ax) || (y[1] - x[1]) || (nome(x[0]) < nome(y[0]) ? -1 : 1);
      });
      if (!itens.length) return '';
      grupos[k] = { itens: itens, nome: nome, limite: limite, titulo: titulo };
      var idb = 'fb-' + k;
      return '<fieldset class="faceta" data-faceta="' + k + '"><legend>' + esc(titulo) + '</legend>' +
        '<div class="faceta__busca"><label class="sr-only" for="' + idb + '">' + esc(tpl(txtU('fb_rot', 'Pesquisar em {f}'), { f: titulo })) + '</label>' +
        '<input type="search" id="' + idb + '" data-busca="' + k + '" autocomplete="off" spellcheck="false" placeholder="' + esc(txtU('fb_ph', 'Digite para filtrar')) + '" value="' + esc(buscaF[k] || '') + '"></div>' +
        '<div data-lista="' + k + '">' + listaGrupo(k).html + '</div></fieldset>';
    }
    // aviso para leitor de tela (fora de #facetas, que é redesenhado)
    var avisoF = document.createElement('p');
    avisoF.className = 'sr-only'; avisoF.setAttribute('role', 'status'); avisoF.setAttribute('aria-live', 'polite');
    facetas.parentNode.insertBefore(avisoF, facetas.nextSibling);
    var anunciaF = debounce(function (k, n) {
      avisoF.textContent = buscaF[k] ? tpl(txtU('fb_achados', '{n} itens encontrados em {f}'), { n: fmt(n), f: grupos[k].titulo }) : '';
    }, 600);
    facetas.addEventListener('input', function (ev) {
      var k = ev.target.getAttribute('data-busca');
      if (!k || !grupos[k]) return;
      buscaF[k] = ev.target.value;
      var r = listaGrupo(k), caixa = facetas.querySelector('[data-lista="' + k + '"]');
      if (caixa) caixa.innerHTML = r.html;
      anunciaF(k, r.achados);
    });
    function desenhaFacetas(base) {
      var foco = document.activeElement && facetas.contains(document.activeElement) ? document.activeElement : null;
      var focoK = foco ? (foco.getAttribute('data-fk') + '|' + foco.value + '|' + (foco.getAttribute('data-mais') || '') + '|' + foco.id) : null;
      // anos
      var anos = conta(base, 'ano', function (w) { return w._y ? [w._y] : ['sd']; });
      var ys = Object.keys(anos).filter(function (y) { return y !== 'sd'; }).map(Number).sort(function (a, b) { return a - b; });
      var hist = '';
      if (ys.length) {
        var y0 = Math.max(ys[0], YMIN), y1 = Math.min(ys[ys.length - 1], YMAX), mx = 1, y;
        for (y = y0; y <= y1; y++) mx = Math.max(mx, anos[y] || 0);
        hist = '<div class="hist" aria-hidden="true">';
        for (y = y0; y <= y1; y++) {
          var v = anos[y] || 0, dentro = (!st.de || y >= +st.de) && (!st.ate || y <= +st.ate);
          hist += '<span class="hist__b' + (dentro ? '' : ' fora') + '" style="height:' + Math.max(v ? 6 : 0, Math.round(100 * v / mx)) + '%" title="' + y + ': ' + v + '"></span>';
        }
        hist += '</div><div class="hist__eixo" aria-hidden="true"><span>' + y0 + '</span><span>' + y1 + '</span></div>';
      }
      var h = '<fieldset class="faceta" data-faceta="ano"><legend>' + esc(U.f_ano) + '</legend>' + hist +
        '<div class="faceta-anos"><div><label for="fxDe">' + esc(U.de) + '</label><input id="fxDe" type="number" inputmode="numeric" min="' + YMIN + '" max="' + YMAX + '" value="' + esc(st.de) + '"></div>' +
        '<div><label for="fxAte">' + esc(U.ate) + '</label><input id="fxAte" type="number" inputmode="numeric" min="' + YMIN + '" max="' + YMAX + '" value="' + esc(st.ate) + '"></div>' +
        '<button type="button" class="botao botao--mini" id="fxAnos">' + esc(U.aplicar) + '</button></div>' +
        (anos.sd ? '<p class="faceta__sd"><input type="checkbox" id="fxSd"' + (st.sd ? ' checked' : '') + '><label for="fxSd">' + esc(U.sem_data_chip) + ' <span class="faceta__n">' + fmt(anos.sd) + '</span></label></p>' : '') +
        '</fieldset>';
      var npdf = 0; base.forEach(function (w) { if (w.arq && passa(w, 'pdf')) npdf++; });
      h += '<fieldset class="faceta" data-faceta="pdf"><legend>' + esc(U.f_texto) + '</legend><ul class="lista-limpa"><li><input type="checkbox" id="fxPdf"' + (st.pdf ? ' checked' : '') + '>' +
        '<label for="fxPdf"><span class="faceta__nome">' + esc(U.com_pdf) + '</span> <span class="faceta__n">' + fmt(npdf) + '</span></label></li></ul></fieldset>';
      h += grupo('t', U.f_tipo, conta(base, 't', function (w) { return [String(w.tp)]; }), nomeTipo, 15);
      // modalidade: sem filtro lateral (a pedido); o filtro ?m= continua valendo pelos links do gráfico
      h += grupo('a', U.f_autor, conta(base, 'a', function (w) { return (w.a || []).map(String); }), nomeAutor);
      h += grupo('c', U.f_chave, conta(base, 'c', function (w) { return (w.c || []).map(String); }), nomeChave);
      h += grupo('f', U.f_fonte, conta(base, 'f', function (w) { return w._f ? [w._f] : []; }), fonteNome);
      facetas.innerHTML = h;
      if (focoK) {
        var p = focoK.split('|'), alvo = p[3] ? el(p[3]) : null;
        if (!alvo && p[0] !== 'null') alvo = facetas.querySelector('input[data-fk="' + p[0] + '"][value="' + (window.CSS && CSS.escape ? CSS.escape(p[1]) : p[1]) + '"]');
        if (!alvo && p[2]) alvo = facetas.querySelector('[data-mais="' + p[2] + '"]');
        if (alvo) alvo.focus();
      }
    }
    facetas.addEventListener('change', function (ev) {
      var t = ev.target;
      if (t.id === 'fxPdf') st.pdf = t.checked ? '1' : '';
      else if (t.id === 'fxSd') { st.sd = t.checked ? '1' : ''; if (t.checked) { st.de = ''; st.ate = ''; } }
      else if (t.getAttribute('data-fk')) {
        var k = t.getAttribute('data-fk'), v = t.value, i = st[k].indexOf(v);
        if (t.checked && i < 0) st[k].push(v); else if (!t.checked && i >= 0) st[k].splice(i, 1);
      } else return;
      st.p = 1; render(false);
    });
    facetas.addEventListener('click', function (ev) {
      var m = ev.target.closest('[data-mais]');
      if (m) { var k = m.getAttribute('data-mais'); abertos[k] = !abertos[k]; render(false); return; }
      if (ev.target.id === 'fxAnos') aplicaAnos();
    });
    facetas.addEventListener('keydown', function (ev) {
      if (ev.key === 'Enter' && (ev.target.id === 'fxDe' || ev.target.id === 'fxAte')) { ev.preventDefault(); aplicaAnos(); }
      if (ev.target.getAttribute('data-busca')) {
        if (ev.key === 'Enter') ev.preventDefault();
        if (ev.key === 'Escape' && ev.target.value) { ev.preventDefault(); ev.target.value = ''; ev.target.dispatchEvent(new Event('input', { bubbles: true })); }
      }
    });
    function aplicaAnos() {
      var de = el('fxDe').value.trim(), ate = el('fxAte').value.trim();
      function lim(v) { if (!v || isNaN(+v)) return ''; return String(Math.min(YMAX, Math.max(YMIN, Math.round(+v)))); }
      de = lim(de); ate = lim(ate);
      if (de && ate && +de > +ate) { var x = de; de = ate; ate = x; }
      st.de = de; st.ate = ate; if (de || ate) st.sd = ''; st.p = 1; render(false);
    }

    // ----- chips (filtros ativos, removíveis)
    function desenhaChips() {
      var defs = [];
      if (st.q) defs.push(['q', '', (st.campo ? sCampo.querySelector('option[value="' + st.campo + '"]').textContent + ': ' : '') + '“' + st.q + '”']);
      if (st.av) defs.push(['av', '', U.av_chip + ': ' + parseAv(st.av).map(function (r, i) {
        return (i ? U[{ E: 'op_e', OU: 'op_ou', NAO: 'op_nao' }[r.op] || 'op_e'] + ' ' : '') + r.termo;
      }).join(' ')]);
      if (st.l) defs.push(['l', '', U.letra_chip + ': ' + st.l]);
      if (st.de || st.ate) defs.push(['anos', '', U.ano + ': ' + (st.de || '…') + '–' + (st.ate || '…')]);
      if (st.sd) defs.push(['sd', '', U.sem_data_chip]);
      if (st.pdf) defs.push(['pdf', '', U.com_pdf]);
      st.t.forEach(function (v) { defs.push(['t', v, U.tipo + ': ' + nomeTipo(v)]); });
      st.d.forEach(function (v) { defs.push(['d', v, (U.f_deficiencia || 'Deficiência') + ': ' + (deficiencias().nome[v] || v)]); });
      st.m.forEach(function (v) { defs.push(['m', v, (U.f_modalidade || 'Modalidade') + ': ' + nomeModalidade(v)]); });
      st.a.forEach(function (v) { defs.push(['a', v, U.autor + ': ' + nomeAutor(v)]); });
      st.c.forEach(function (v) { defs.push(['c', v, U.chave + ': ' + nomeChave(v)]); });
      st.f.forEach(function (v) { defs.push(['f', v, U.f_fonte + ': ' + fonteNome(v)]); });
      var h = defs.map(function (d) {
        return '<button type="button" class="chip" data-k="' + d[0] + '" data-v="' + esc(d[1]) + '"><span>' + esc(d[2]) +
          '</span><span aria-hidden="true">×</span><span class="sr-only"> — ' + esc(U.remover) + '</span></button>';
      }).join('');
      if (h) h = '<span class="chips__rotulo">' + esc(U.filtros_ativos) + '</span>' + h +
        '<button type="button" class="link-limpar" data-k="*">' + esc(U.limpar) + '</button>';
      chips.innerHTML = h; chips.hidden = !h;
    }
    chips.addEventListener('click', function (ev) {
      var b = ev.target.closest('button[data-k]');
      if (!b) return;
      var k = b.getAttribute('data-k'), v = b.getAttribute('data-v');
      if (k === '*') { Object.keys(PADRAO).forEach(function (x) { st[x] = PADRAO[x]; }); ['t', 'm', 'd', 'a', 'c', 'f'].forEach(function (x) { st[x] = []; }); if (avLinhas) desenhaAv([{ op: 'E', campo: '', termo: '' }, { op: 'E', campo: '', termo: '' }]); }
      else if (k === 'anos') { st.de = ''; st.ate = ''; }
      else if (['t', 'm', 'd', 'a', 'c', 'f'].indexOf(k) >= 0) st[k] = st[k].filter(function (x) { return x !== v; });
      else { st[k] = ''; if (k === 'q') st.campo = ''; if (k === 'av' && avLinhas) desenhaAv([{ op: 'E', campo: '', termo: '' }, { op: 'E', campo: '', termo: '' }]); }
      st.p = 1; paraCampos(); render(false); inQ.focus();
    });

    // ----- seleção
    function desenhaSel(fatia) {
      var n = sel.length;
      el('selInfo').textContent = n === 0 ? U.sel_0 : n === 1 ? U.sel_1 : tpl(U.sel_n, { n: fmt(n) });
      el('btnLimparSel').hidden = !n;
      var todos = fatia.length && fatia.every(function (w) { return sel.indexOf(w.id) >= 0; });
      el('selPagina').checked = !!todos;
      el('selPagina').indeterminate = !todos && fatia.some(function (w) { return sel.indexOf(w.id) >= 0; });
      guarda('sessionStorage', 'pd_sel', sel);
    }
    function porId(ids) {
      var m = {}; DB.forEach(function (w) { m[w.id] = w; });
      return ids.map(function (id) { return m[id]; }).filter(Boolean);
    }
    var fatiaAtual = [];
    lista.addEventListener('change', function (ev) {
      var c = ev.target.closest('input[data-sel]'); if (!c) return;
      var id = +c.getAttribute('data-sel'), i = sel.indexOf(id);
      if (c.checked && i < 0) sel.push(id); else if (!c.checked && i >= 0) sel.splice(i, 1);
      desenhaSel(fatiaAtual);
    });
    lista.addEventListener('click', function (ev) {
      var b = ev.target.closest('[data-citar]'); if (!b) return;
      abreCitar(porId([+b.getAttribute('data-citar')]));
    });
    el('selPagina').addEventListener('change', function () {
      var marcar = this.checked;
      fatiaAtual.forEach(function (w) {
        var i = sel.indexOf(w.id);
        if (marcar && i < 0) sel.push(w.id); else if (!marcar && i >= 0) sel.splice(i, 1);
      });
      lista.querySelectorAll('input[data-sel]').forEach(function (c) { c.checked = marcar; });
      desenhaSel(fatiaAtual);
    });
    el('btnLimparSel').addEventListener('click', function () {
      sel = []; lista.querySelectorAll('input[data-sel]').forEach(function (c) { c.checked = false; }); desenhaSel(fatiaAtual); el('selPagina').focus();
    });
    el('btnCitarSel').addEventListener('click', function () { abreCitar(porId(sel.length ? sel : fatiaAtual.map(function (w) { return w.id; }))); });
    el('btnExpSel').addEventListener('click', function () { baixa(porId(sel.length ? sel : fatiaAtual.map(function (w) { return w.id; })), el('fFormato').value); });
    el('btnExpTodos').addEventListener('click', function () { baixa(ultimo, el('fFormato').value); });

    // ----- analisar resultados (estilo Scopus)
    var analise = el('analise');
    function barras(titulo, pares, chave, nome) {
      if (!pares.length) return '';
      var mx = Math.max.apply(null, pares.map(function (p) { return p[1]; }).concat([1]));
      return '<section class="an-bloco"><h3>' + esc(titulo) + '</h3><ul class="barras">' + pares.map(function (p) {
        var rot = nome(p[0]);
        return '<li><a href="#" data-an="' + chave + '" data-v="' + esc(p[0]) + '"><span class="barras__nome">' + esc(rot) + '</span>' +
          '<span class="barras__trilho" aria-hidden="true"><span class="barras__barra" style="display:block;width:' + Math.max(2, 100 * p[1] / mx).toFixed(1) + '%"></span></span>' +
          '<span class="barras__valor">' + fmt(p[1]) + '<span class="sr-only"> ' + esc(p[1] === 1 ? U.trab_1 : U.trab_n) + '</span></span></a></li>';
      }).join('') + '</ul></section>';
    }
    function topo(r, fn, n) {
      var m = {}; r.forEach(function (w) { fn(w).forEach(function (v) { m[v] = (m[v] || 0) + 1; }); });
      return Object.keys(m).map(function (k) { return [k, m[k]]; }).sort(function (a, b) { return b[1] - a[1]; }).slice(0, n);
    }
    function desenhaAnalise() {
      if (!analise || !analise.open) return;
      var r = ultimo;
      // anos: os 15 mais recentes com trabalhos, do mais novo para o mais antigo
      var anos = topo(r, function (w) { return w._y ? [String(w._y)] : []; }, 400).sort(function (a, b) { return b[0] - a[0]; }).slice(0, 15);
      el('analiseCorpo').innerHTML = '<p class="texto-cinza">' + esc(tpl(U.an_nota, { n: fmt(r.length) })) + '</p><div class="an-grade">' +
        barras(U.an_ano, anos, 'ano', String) +
        barras(U.an_tipo, topo(r, function (w) { return [String(w.tp)]; }, 15), 't', nomeTipo) +
        barras(U.an_autor, topo(r, function (w) { return (w.a || []).map(String); }, 10), 'a', nomeAutor) +
        barras(U.an_fonte, topo(r, function (w) { return w._f ? [w._f] : []; }, 10), 'f', fonteNome) + '</div>';
    }
    if (analise) {
      analise.addEventListener('toggle', desenhaAnalise);
      el('analiseCorpo').addEventListener('click', function (ev) {
        var a = ev.target.closest('[data-an]'); if (!a) return;
        ev.preventDefault();
        var k = a.getAttribute('data-an'), v = a.getAttribute('data-v');
        if (k === 'ano') { st.de = v; st.ate = v; st.sd = ''; }
        else if (st[k].indexOf(v) < 0) st[k].push(v);
        st.p = 1; render(true);
      });
    }

    // ----- histórico (estilo PubMed; só neste navegador)
    function historico() {
      if (!st.q && !st.av) return;
      var h = le('localStorage', 'pd_hist', []);
      var url = LISTA + qs(estadoURL(), null);
      var rotulo = st.q ? (st.campo ? sCampo.querySelector('option[value="' + st.campo + '"]').textContent + ': ' : '') + st.q :
        parseAv(st.av).map(function (r) { return r.termo; }).join(' · ');
      h = h.filter(function (x) { return x.url !== url; });
      h.unshift({ url: url, rot: rotulo, n: ultimo.length, d: Date.now() });
      guarda('localStorage', 'pd_hist', h.slice(0, 20));
      desenhaHist();
    }
    function desenhaHist() {
      var ol = el('listaHistorico'); if (!ol) return;
      var h = le('localStorage', 'pd_hist', []);
      ol.innerHTML = h.length ? h.map(function (x) {
        return '<li><a href="' + esc(x.url) + '">' + esc(x.rot) + '</a> <span class="texto-cinza">· ' + esc(tpl(U.hist_res, { n: fmt(x.n) })) + '</span></li>';
      }).join('') : '<li class="texto-cinza">' + esc(U.hist_vazio) + '</li>';
      el('histLimpar').hidden = !h.length;
    }
    if (el('histLimpar')) {
      el('histLimpar').addEventListener('click', function () { guarda('localStorage', 'pd_hist', []); desenhaHist(); el('historico').querySelector('summary').focus(); });
      desenhaHist();
    }

    // ----- desenho principal
    function item(w, n) {
      var tipo = nomeTipo(w.tp), marc = sel.indexOf(w.id) >= 0;
      var chaves = (w.c || []).slice(0, 3).map(function (id) { return '<span class="pilula">' + esc(nomeChave(id)) + '</span>'; }).join('');
      return '<li class="trabalho trabalho--res"><div class="trabalho__sel"><input type="checkbox" id="sel' + w.id + '" data-sel="' + w.id + '"' + (marc ? ' checked' : '') + '>' +
        '<label for="sel' + w.id + '"><span class="sr-only">' + esc(U.selecionar) + ': ' + esc(tituloDe(w)) + '</span><span aria-hidden="true">' + n + '</span></label></div>' +
        '<div class="trabalho__corpo"><a class="trabalho__titulo" href="' + FICHA + '?ct=' + w.id + '">' + esc(tituloDe(w)) + '</a>' +
        ((w.a || []).length ? '<p class="trabalho__autores"><span class="sr-only">' + esc(U.rotulos.autores) + ': </span>' + linhaAutores(w, 6) + '</p>' : '') +
        '<p class="trabalho__ref">' + refItem(w) + '</p>' +
        '<div class="trabalho__meta">' + (tipo ? '<span class="pilula pilula--azul"><span class="sr-only">' + esc(U.tipo) + ': </span>' + esc(tipo) + '</span>' : '') +
        (w.arq ? '<span class="pilula pilula--laranja">PDF</span>' : '') + chaves +
        '<button type="button" class="botao botao--mini trabalho__citar" data-citar="' + w.id + '">' + esc(U.citar) + '<span class="sr-only">: ' + esc(tituloDe(w)) + '</span></button></div></div></li>';
    }
    function estadoURL() {
      var o = {}; Object.keys(PADRAO).forEach(function (k) { o[k] = st[k]; }); return o;
    }
    function render(focar) {
      var base = [];
      for (var i = 0; i < DB.length; i++) { var s = pontua(DB[i]); if (s) { DB[i]._s = s; base.push(DB[i]); } }
      var r = ordena(base.filter(function (w) { return passa(w, null); }));
      ultimo = r;
      var por = +st.por, total = r.length, paginas = Math.max(1, Math.ceil(total / por));
      if (st.p > paginas) st.p = paginas;
      if (st.p < 1) st.p = 1;
      var ini = (st.p - 1) * por, fatia = r.slice(ini, ini + por);
      fatiaAtual = fatia;
      lista.setAttribute('start', ini + 1);
      lista.innerHTML = fatia.map(function (w, k) { return item(w, ini + k + 1); }).join('');
      status.innerHTML = !total ? esc(U.nenhum) : esc(plural(total, U.um_trab, U.n_trab)) +
        ' <small>· ' + esc(tpl(U.mostrando, { a: fmt(ini + 1), b: fmt(ini + fatia.length) })) + '</small>';
      desenhaChips(); desenhaFacetas(base); desenhaSel(fatia); desenhaAnalise();
      paginacao(nav, st.p, paginas, function (p) { st.p = p; render(true); });
      var q = qs(estadoURL(), PADRAO);
      trocaURL(q);
      guarda('sessionStorage', 'pd_res', { ids: r.map(function (w) { return w.id; }), url: LISTA + q });
      if (focar) focaResultados();
    }
    form.addEventListener('submit', function (ev) {
      ev.preventDefault(); st.q = inQ.value.trim(); st.campo = sCampo.value; st.p = 1; st.ord = ''; render(false); historico();
    });
    sOrd.addEventListener('change', function () { st.ord = sOrd.value; st.p = 1; render(false); });
    sPor.addEventListener('change', function () { st.por = sPor.value; st.p = 1; render(false); });

    // filtros recolhíveis no celular
    var btnF = el('btnFacetas'), corpoF = el('facetasCorpo');
    if (btnF && window.matchMedia) {
      var mq = window.matchMedia('(max-width: 899px)');
      var ajusta = function () {
        btnF.hidden = !mq.matches;
        if (!mq.matches) { corpoF.hidden = false; return; }
        corpoF.hidden = btnF.getAttribute('aria-expanded') !== 'true';
      };
      btnF.addEventListener('click', function () {
        btnF.setAttribute('aria-expanded', btnF.getAttribute('aria-expanded') === 'true' ? 'false' : 'true'); ajusta();
      });
      if (mq.addEventListener) mq.addEventListener('change', ajusta); else if (mq.addListener) mq.addListener(ajusta);
      ajusta();
    }

    paraCampos();
    render(false);
    if (st.q || st.av) historico();
  }

  // ---------------------------------------------------------------- galeria de autores e perfil
  function initAutores() {
    var ul = document.getElementById('listaAutores');
    if (!ul) return;
    var q0 = params();
    if (q0.a && document.getElementById('perfil')) { perfil(q0.a); return; }
    var DB = window.DB_AUTORES || [];
    var N = DB.map(function (a) { return norm(a[1]); });
    var PADRAO = { b: '', l: '', p: 1 }, st = {};
    Object.keys(PADRAO).forEach(function (k) { st[k] = q0[k] != null ? q0[k] : PADRAO[k]; });
    st.l = String(st.l).toUpperCase(); st.p = parseInt(st.p, 10) || 1;
    var POR = 240, inB = document.getElementById('b'), status = document.getElementById('status'),
      nav = document.getElementById('paginacao');
    inB.value = st.b;
    function render(focar) {
      var B = norm(st.b), L = st.l, r = [];
      for (var i = 0; i < DB.length; i++) {
        if (L && N[i].charAt(0) !== L) continue;
        if (B && N[i].indexOf(B) < 0) continue;
        r.push(DB[i]);
      }
      var paginas = Math.max(1, Math.ceil(r.length / POR));
      if (st.p > paginas) st.p = paginas;
      var ini = (st.p - 1) * POR, fatia = r.slice(ini, ini + POR);
      ul.innerHTML = fatia.map(function (a) {
        return '<li><a href="' + AUTOR + '?a=' + a[0] + '">' + esc(a[1]) + ' <span class="qtd">' + fmt(a[2]) +
          '<span class="sr-only"> ' + esc(a[2] === 1 ? U.trab_1 : U.trab_n) + '</span></span></a></li>';
      }).join('');
      status.innerHTML = !r.length ? esc(U.nenhum_aut) : esc(plural(r.length, U.um_aut, U.n_aut)) +
        (paginas > 1 ? ' <small>· ' + esc(tpl(U.mostrando, { a: fmt(ini + 1), b: fmt(ini + fatia.length) })) + '</small>' : '');
      marcaLetra(st.l);
      paginacao(nav, st.p, paginas, function (p) { st.p = p; render(true); });
      trocaURL(qs(st, PADRAO));
      if (focar) focaResultados();
    }
    document.getElementById('formFiltros').addEventListener('submit', function (ev) { ev.preventDefault(); });
    inB.addEventListener('input', debounce(function () { st.b = inB.value.trim(); st.p = 1; render(false); }, 250));
    document.querySelector('.letras').addEventListener('click', function (ev) {
      var a = ev.target.closest('a[data-l]');
      if (!a) return;
      ev.preventDefault(); st.l = a.getAttribute('data-l'); st.p = 1; render(false);
    });
    render(false);
  }

  function perfil(idTxt) {
    var id = parseInt(idTxt, 10), box = document.getElementById('perfil'), DB = prepara();
    document.getElementById('galeria').hidden = true;
    box.hidden = false;
    var nome = nomeAutor(id);
    if (!nome) { box.innerHTML = '<p>' + esc(U.p_naoenc) + '</p><p><a href="' + AUTOR + '">' + esc(U.voltar_galeria) + '</a></p>'; return; }
    var ws = DB.filter(function (w) { return (w.a || []).indexOf(id) >= 0; });
    var anos = ws.map(function (w) { return w._y; }).filter(Boolean);
    var y0 = anos.length ? Math.min.apply(null, anos) : 0, y1 = anos.length ? Math.max.apply(null, anos) : 0;
    var co = {}, tipos = {}, ch = {}, porAno = {};
    ws.forEach(function (w) {
      (w.a || []).forEach(function (x) { if (x !== id) co[x] = (co[x] || 0) + 1; });
      tipos[w.tp] = (tipos[w.tp] || 0) + 1;
      (w.c || []).forEach(function (x) { ch[x] = (ch[x] || 0) + 1; });
      if (w._y) porAno[w._y] = (porAno[w._y] || 0) + 1;
    });
    function top(m, n) { return Object.keys(m).map(function (k) { return [k, m[k]]; }).sort(function (a, b) { return b[1] - a[1]; }).slice(0, n); }
    var mx = Math.max.apply(null, Object.keys(porAno).map(function (k) { return porAno[k]; }).concat([1]));
    var cols = '';
    if (anos.length) {
      for (var y = y0; y <= y1; y++) {
        var v = porAno[y] || 0;
        cols += '<li><a href="' + LISTA + '?a=' + id + '&de=' + y + '&ate=' + y + '" aria-label="' + y + ': ' + fmt(v) + ' ' + esc(v === 1 ? U.trab_1 : U.trab_n) + '">' +
          '<span class="colunas__valor" aria-hidden="true">' + (v || '') + '</span><span class="colunas__barra" style="height:' + Math.round(150 * v / mx) + 'px" aria-hidden="true"></span>' +
          '<span class="colunas__ano" aria-hidden="true">' + y + '</span></a></li>';
      }
    }
    var tiposH = top(tipos, 15).map(function (t) {
      return '<li><a href="' + LISTA + '?a=' + id + '&t=' + t[0] + '"><span class="barras__nome">' + esc(nomeTipo(t[0])) + '</span>' +
        '<span class="barras__trilho" aria-hidden="true"><span class="barras__barra" style="display:block;width:' + (100 * t[1] / ws.length).toFixed(1) + '%"></span></span>' +
        '<span class="barras__valor">' + fmt(t[1]) + '</span></a></li>';
    }).join('');
    var coH = top(co, 12).map(function (c) {
      return '<li><a href="' + AUTOR + '?a=' + c[0] + '">' + esc(nomeAutor(c[0])) + ' <span class="qtd">' + fmt(c[1]) + '<span class="sr-only"> ' + esc(c[1] === 1 ? U.trab_1 : U.trab_n) + '</span></span></a></li>';
    }).join('');
    var chH = top(ch, 12).map(function (c) {
      return '<li><a href="' + LISTA + '?a=' + id + '&c=' + c[0] + '">' + esc(nomeChave(c[0])) + ' <span class="qtd">' + fmt(c[1]) + '<span class="sr-only"> ' + esc(c[1] === 1 ? U.trab_1 : U.trab_n) + '</span></span></a></li>';
    }).join('');
    var recentes = ws.slice().sort(function (a, b) { return (b._y - a._y) || (a.o - b.o); }).slice(0, 10).map(itemSimples).join('');
    document.title = nome + ' — ' + U.site;
    box.innerHTML = '<h2 id="perfilNome" class="sr-only">' + esc(U.perfil) + ': ' + esc(nome) + '</h2>' +
      '<div class="numeros perfil__kpis">' +
      '<div class="numero numero--azul"><span class="numero__rotulo">' + esc(U.p_trab) + '</span><span class="numero__valor">' + fmt(ws.length) + '</span></div>' +
      (anos.length ? '<div class="numero numero--verde"><span class="numero__rotulo">' + esc(U.p_periodo) + '</span><span class="numero__valor">' + (y0 === y1 ? y0 : y0 + '–' + y1) + '</span></div>' : '') +
      '<div class="numero numero--laranja"><span class="numero__rotulo">' + esc(U.p_coaut) + '</span><span class="numero__valor">' + fmt(Object.keys(co).length) + '</span></div></div>' +
      '<p class="mt-2"><a class="botao botao--azul" href="' + LISTA + '?a=' + id + '">' + esc(U.p_ver_todos) + '</a> <a class="botao" href="' + AUTOR + '">' + esc(U.voltar_galeria) + '</a></p>' +
      '<div class="perfil__grade">' +
      (cols ? '<section aria-labelledby="pAnos" class="perfil__bloco perfil__bloco--largo"><h3 id="pAnos">' + esc(U.p_anos) + '</h3><div class="colunas-wrap"><ul class="colunas colunas--perfil">' + cols + '</ul></div></section>' : '') +
      '<section aria-labelledby="pTipos" class="perfil__bloco"><h3 id="pTipos">' + esc(U.p_tipos) + '</h3><ul class="barras">' + tiposH + '</ul></section>' +
      (coH ? '<section aria-labelledby="pCo" class="perfil__bloco"><h3 id="pCo">' + esc(U.p_coautores) + '</h3><ul class="nuvem">' + coH + '</ul></section>' : '') +
      (chH ? '<section aria-labelledby="pCh" class="perfil__bloco"><h3 id="pCh">' + esc(U.p_chaves) + '</h3><ul class="nuvem nuvem--chaves">' + chH + '</ul></section>' : '') +
      '</div><section aria-labelledby="pLista" class="mt-2"><h3 id="pLista">' + esc(U.p_lista) + '</h3><ol class="trabalhos">' + recentes + '</ol></section>';
    var h1 = document.querySelector('.heroi h1');
    if (h1) h1.textContent = nome;
    var lead = document.querySelector('.heroi .lead');
    if (lead) lead.textContent = U.perfil;
  }

  // ---------------------------------------------------------------- palavras-chave (lista estática)
  function initChaves() {
    var ul = document.getElementById('listaChaves');
    if (!ul) return;
    var itens = Array.prototype.map.call(ul.children, function (li) {
      return { li: li, n: norm(li.querySelector('a').firstChild.nodeValue.trim()) };
    });
    var PADRAO = { b: '', l: '' }, st = {}, q = params();
    Object.keys(PADRAO).forEach(function (k) { st[k] = q[k] != null ? q[k] : PADRAO[k]; });
    st.l = String(st.l).toUpperCase();
    var inB = document.getElementById('b'), status = document.getElementById('status');
    inB.value = st.b;
    function render() {
      var B = norm(st.b), vis = 0;
      itens.forEach(function (it) {
        var ok = (!st.l || it.n.charAt(0) === st.l) && (!B || it.n.indexOf(B) >= 0);
        it.li.hidden = !ok; if (ok) vis++;
      });
      status.textContent = !vis ? U.nenhum_ch : plural(vis, U.um_ch, U.n_ch);
      marcaLetra(st.l); trocaURL(qs(st, PADRAO));
    }
    document.getElementById('formFiltros').addEventListener('submit', function (ev) { ev.preventDefault(); });
    inB.addEventListener('input', debounce(function () { st.b = inB.value.trim(); render(); }, 200));
    document.querySelector('.letras').addEventListener('click', function (ev) {
      var a = ev.target.closest('a[data-l]');
      if (!a) return;
      ev.preventDefault(); st.l = a.getAttribute('data-l'); render();
    });
    render();
  }

  // ---------------------------------------------------------------- ficha do trabalho (estilo PubMed)
  function initFicha() {
    var box = document.getElementById('ficha');
    if (!box) return;
    var DB = prepara(), ct = params().ct, w = null;
    var redir = window.DB_REDIR || {};
    if (redir[ct]) ct = String(redir[ct]); // registro duplicado que foi unido a outro
    for (var i = 0; i < DB.length; i++) { if (String(DB[i].id) === String(ct)) { w = DB[i]; break; } }
    var h1 = document.getElementById('fichaTitulo'), corpo = document.getElementById('fichaCorpo');
    if (!w) {
      h1.textContent = U.nao_encontrado;
      corpo.innerHTML = '<p>' + esc(tpl(U.nao_encontrado_t, { ct: ct || '—' })) + '</p><p><a class="botao" href="' + LISTA + '">' + esc(U.voltar) + '</a></p>';
      return;
    }
    var R = U.rotulos || {};
    h1.textContent = tituloDe(w);
    document.title = tituloDe(w) + ' — ' + U.site;
    document.getElementById('fichaRef').innerHTML = refItem(w);
    var tipo = nomeTipo(w.tp);
    document.getElementById('fichaTipo').innerHTML = tipo ? '<a href="' + LISTA + '?t=' + w.tp + '">' + esc(tipo) + '</a>' : '';
    var linhas = [];
    function linha(rot, html) { if (html) linhas.push('<dt>' + esc(rot) + '</dt><dd>' + html + '</dd>'); }
    linha(R.autores, (w.a || []).length ? '<ul class="lista-autores">' + (w.a || []).filter(nomeAutor).map(function (id) {
      return '<li><a href="' + AUTOR + '?a=' + id + '">' + esc(nomeAutor(id)) + '</a></li>';
    }).join('') + '</ul>' : '');
    linha(R.publicado_por, w.pub ? '<a href="' + LISTA + '?f=' + encodeURIComponent(w._f) + '">' + esc(w.pub) + '</a>' : '');
    linha(R.ano, w.y ? (/^\d{4}$/.test(w.y) ? '<a href="' + LISTA + '?de=' + esc(w.y) + '&ate=' + esc(w.y) + '">' + esc(w.y) + '</a>' : esc(w.y)) : '');
    linha(R.volume, esc(w.vol));
    linha(R.paginas, esc(w.pag));
    linha(R.cidade_pais, esc(w.cid));
    linha(R.isbn, esc(w.isbn));
    linha(R.url, w.url ? '<a href="' + esc(w.url) + '" target="_blank" rel="noopener">' + esc(w.url) + NOVA + '</a>' : '');
    linha(U.rot_chaves, (w.c || []).map(function (id) {
      return '<a class="pilula pilula--verde" href="' + LISTA + '?c=' + id + '">' + esc(nomeChave(id)) + '</a>';
    }).join(' '));
    corpo.innerHTML = '<dl>' + linhas.join('') + '</dl>' +
      (w.arq ? '<p class="texto-cinza mt-1 mb-0">' + esc(w.loc ? U.pdf_local : U.pdf_nota) + '</p>' : '');

    // coluna de ações
    var acoes = '';
    if (w.arq) acoes += '<a class="botao botao--azul" href="' + esc(urlPdf(w)) + '" target="_blank" rel="noopener">' + esc(U.abrir_pdf) + NOVA + '</a>';
    if (w.url) acoes += '<a class="botao" href="' + esc(w.url) + '" target="_blank" rel="noopener">' + esc(U.acessar_url) + ' ' + I_EXT + NOVA + '</a>';
    acoes += '<button type="button" class="botao" id="btnCitar">' + esc(U.citar) + '</button>';
    acoes += '<div class="ficha-exp"><label class="sr-only" for="fFormato">' + esc(U.formato) + '</label><select id="fFormato"><option value="ris">RIS</option><option value="bib">BibTeX</option><option value="csv">CSV</option></select>' +
      '<button type="button" class="botao botao--mini" id="btnExp">' + esc(U.baixar) + '</button></div>';
    acoes += '<button type="button" class="botao" id="btnLink">' + esc(U.copiar_link) + '</button>';
    document.getElementById('fichaBotoes').innerHTML = acoes;
    document.getElementById('fichaAcoes').hidden = false;
    document.getElementById('btnCitar').addEventListener('click', function () { abreCitar([w]); });
    document.getElementById('btnExp').addEventListener('click', function () { baixa([w], document.getElementById('fFormato').value); });
    document.getElementById('btnLink').addEventListener('click', function () {
      var u = location.href.split('#')[0];
      copia(u, this);
    });

    // navegação entre resultados da última busca
    var res = le('sessionStorage', 'pd_res', null), nav = document.getElementById('fichaNav');
    if (res && res.ids) {
      var pos = res.ids.indexOf(w.id);
      if (pos >= 0) {
        var h = '<a href="' + esc(res.url) + '">‹ ' + esc(U.res_voltar) + '</a><span class="texto-cinza">' + esc(tpl(U.res_pos, { i: fmt(pos + 1), n: fmt(res.ids.length) })) + '</span><span class="ficha-nav__passos">';
        if (pos > 0) h += '<a class="botao botao--mini" href="' + FICHA + '?ct=' + res.ids[pos - 1] + '">‹ ' + esc(U.res_ant) + '</a>';
        if (pos < res.ids.length - 1) h += '<a class="botao botao--mini" href="' + FICHA + '?ct=' + res.ids[pos + 1] + '">' + esc(U.res_prox) + ' ›</a>';
        nav.innerHTML = h + '</span>';
        nav.hidden = false;
      }
    }

    // semelhantes (palavras-chave em comum) e mais dos autores
    var cs = w.c || [];
    if (cs.length) {
      var sim = [];
      DB.forEach(function (x) {
        if (x.id === w.id || !x.c) return;
        var com = 0; x.c.forEach(function (k) { if (cs.indexOf(k) >= 0) com++; });
        if (com) sim.push([x, com / (cs.length + x.c.length - com)]);
      });
      sim.sort(function (a, b) { return (b[1] - a[1]) || (b[0]._y - a[0]._y); });
      if (sim.length) {
        document.getElementById('listaSemelhantes').innerHTML = sim.slice(0, 5).map(function (s) { return itemSimples(s[0]); }).join('');
        document.getElementById('fichaRel').hidden = false;
      }
    }
    var as = w.a || [];
    if (as.length) {
      var mais = DB.filter(function (x) { return x.id !== w.id && (x.a || []).some(function (id) { return as.indexOf(id) >= 0; }); })
        .sort(function (a, b) { return b._y - a._y; }).slice(0, 5);
      if (mais.length) {
        document.getElementById('listaMais').innerHTML = mais.map(itemSimples).join('');
        document.getElementById('fichaMais').hidden = false;
      }
    }
  }

  // caixas de busca de outras páginas (índice do repositório): só preenchem a URL
  function iniciar() { initBusca(); initAutores(); initChaves(); initFicha(); }
  if (document.readyState !== 'loading') iniciar(); else document.addEventListener('DOMContentLoaded', iniciar);
})();
