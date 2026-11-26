/* Gêmeo offline - Repositório
 * - Filtros que no original eram feitos pelo servidor PHP:
 *     ?l=A (letra inicial)  ?b=texto (busca)  ?a=ID (autor)  ?c=ID (palavra-chave)
 * - Detalhe do trabalho (trabalho.html?ct=ID) a partir de window.DB_TRABALHOS (data/trabalhos.js)
 */
(function () {
  function params() {
    var o = {};
    location.search.replace(/^\?/, '').split('&').forEach(function (kv) {
      if (!kv) return;
      var p = kv.split('=');
      o[decodeURIComponent(p[0])] = decodeURIComponent((p[1] || '').replace(/\+/g, ' '));
    });
    return o;
  }
  function norm(s) {
    return (s || '').normalize('NFD').replace(/[̀-ͯ]/g, '').toUpperCase();
  }
  function inicial(s) {
    // como o LIKE 'X%' do servidor: ignora acento, mas não ignora aspas/pontuação inicial
    return norm(s).charAt(0);
  }
  function esc(s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  }

  function filtrar() {
    var q = params();
    if (q.b) $('input[name=b]').val(q.b);
    var L = (q.l || '').toUpperCase(), B = norm(q.b || '');

    // Título da obra
    var $t = $('#listaTrabalhos .item-trabalho');
    if ($t.length && (L || B || q.a || q.c)) {
      var vis = 0;
      $t.each(function () {
        var tit = this.querySelector('input[type=submit]').value;
        var ok = true;
        if (L) ok = inicial(tit) === L;
        if (ok && B) ok = norm(tit).indexOf(B) >= 0;
        if (ok && q.a) ok = (' ' + this.getAttribute('data-a') + ' ').indexOf(' ' + q.a + ' ') >= 0;
        if (ok && q.c) ok = (' ' + this.getAttribute('data-c') + ' ').indexOf(' ' + q.c + ' ') >= 0;
        this.style.display = ok ? '' : 'none';
        if (ok) vis++;
      });
      if (!vis) $('#semResultados').show();
    }

    // Galeria de autores / palavras-chave
    $('#listaAutores .item-autor, #listaChaves .item-chave').each(function () {
      var nome = this.textContent, ok = true;
      if (L) ok = inicial(nome) === L;
      if (ok && B) ok = norm(nome).indexOf(B) >= 0;
      this.style.display = ok ? '' : 'none';
    });

    // Tipos de trabalho: letra filtra o tipo; busca filtra os títulos dentro dos tipos
    $('.item-tipo').each(function () {
      var ok = !L || inicial(this.getAttribute('data-nome')) === L;
      var n = 0;
      $(this).find('.item-trabalho').each(function () {
        var tit = this.querySelector('input[type=submit]').value;
        var m = !B || norm(tit).indexOf(B) >= 0;
        this.style.display = m ? '' : 'none';
        if (m) n++;
      });
      if (B && !n) ok = false;
      this.style.display = ok ? '' : 'none';
    });
  }

  function detalhe() {
    var box = document.getElementById('detalheTrabalho');
    if (!box) return;
    var ct = params().ct, w = (window.DB_TRABALHOS || {})[ct];
    var R = JSON.parse(box.getAttribute('data-rotulos') || '{}');
    var info = box.getAttribute('data-info-publicado') || '';
    if (!w) {
      box.innerHTML = '<p class="text-center">Trabalho não encontrado (ct=' + esc(ct) + ').</p>';
      return;
    }
    var lang = document.body.getAttribute('data-lang') || 'pt-br';
    var ordem = ['titulo', 'autores', 'publicado_por', 'isbn', 'ano', 'volume', 'paginas', 'cidade_pais', 'url', 'arquivo'];
    var sempre = { titulo: 1, autores: 1, publicado_por: 1, ano: 1, paginas: 1, url: 1 };
    var html = '';
    ordem.forEach(function (k) {
      var v = w[k];
      if (!v && !sempre[k]) return;
      var leg = esc(R[k] || k);
      if (k === 'publicado_por' && info) leg += ' <i class="bi bi-info-circle-fill" title="' + esc(info) + '"></i>';
      var val, extra = '';
      if (k === 'url') {
        extra = ' quebraLink ';
        val = v ? '<a target="_blank" href="' + esc(v) + '">' + esc(v) + '</a>' : '';
      } else if (k === 'arquivo') {
        var href = w.arquivo_local ? v : (window.DB_ORIGEM + v);
        var titulo = w.arquivo_local ? '' : ' title="arquivo não baixado: abre no site original"';
        val = ' <a class="contaDownload" target="_blank" href="' + esc(href) + '"' + titulo +
              '><img src="img/pdf.png" width="30px" height="30px"></a> ';
      } else {
        val = esc(v);
      }
      html += '<fieldset class="row mb-3">' +
        '<legend class="col-form-label col-sm-2 pt-0">' + leg + '</legend>' +
        '<div class="col-sm-10"><div class="form-check' + extra + '">' +
        '<label class="form-check-label">' + val + '</label></div></div></fieldset>';
    });
    box.innerHTML = html;
    document.title = (w.titulo || '') + ' - ' + document.title;
  }

  $(function () { filtrar(); detalhe(); });
})();
