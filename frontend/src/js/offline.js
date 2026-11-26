/* Gêmeo offline - paradesporto.unifesp.br
 * Substitui js/js.js do original: troca de idioma (antes via sessão PHP) e modal da Produção.
 */
(function () {
  var SUF = { 'pt-br': '', 'en': '.en', 'es': '.es' };

  // lingua('en') -> mesma página no outro idioma (index.html -> index.en.html), mantendo ?query
  window.lingua = function (lang) {
    try { localStorage.setItem('gemeo_lang', lang); } catch (e) { /* sem storage */ }
    var path = location.pathname;
    var file = path.substring(path.lastIndexOf('/') + 1) || 'index.html';
    var base = file.replace(/(\.en|\.es)?\.html$/, '');
    location.href = base + SUF[lang] + '.html' + location.search + location.hash;
  };

  // Produção: preenche o modal PDF / ePUB / MP3 com arquivos locais
  function enableLink(span, link) {
    $(span).removeClass('img-inativo');
    $(link).removeAttr('aria-disabled');
  }
  $(function () {
    var $m = $('#mdlProducao');
    if (!$m.length) return;
    $m.on('show.bs.modal', function (event) {
      var t = $(event.relatedTarget);
      var map = { pdf: ['#aPdf', '#spPdf'], epub: ['#aEpub', '#spEpub'], mp3: ['#aMp3', '#spMp3'] };
      Object.keys(map).forEach(function (k) {
        var v = t.data(k);
        if (v) {
          $m.find(map[k][0]).attr('href', v);
          enableLink(map[k][1], map[k][0]);
        }
      });
    });
    $m.on('hide.bs.modal', function () {
      $m.find('.mySpan').addClass('img-inativo');
      $m.find('.myHref').attr({ 'aria-disabled': true, 'href': '' });
    });
  });
})();
