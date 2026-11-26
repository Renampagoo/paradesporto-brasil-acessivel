/* Paradesporto Brasil + Acessível — intérprete de Libras ao lado do Modelo
 * Um vídeo por versão (congênita / adquirida). Ao escolher um item do desenho, toca só o trecho
 * em que a intérprete sinaliza aquele item e pausa no fim. Nunca começa sozinho ao abrir a página.
 * Uso: var lb = PDLibras(elemento [data-libras]); lb.versao('c'|'a'); lb.toca('e3'); lb.parar();
 */
(function () {
  'use strict';
  window.PDLibras = function (el) {
    if (!el) return null;
    if (el._lb) return el._lb;
    var dados = JSON.parse(el.getAttribute('data-libras'));
    var v = el.querySelector('video');
    var nome = el.querySelector('[data-lb-nome]');
    var rep = el.querySelector('[data-lb-repetir]');
    var partes = Array.prototype.slice.call(el.querySelectorAll('[data-lb-parte]'));
    var dicaTxt = nome ? nome.textContent : '';
    var traj = null, atual = null, fim = null;

    function marcaParte(k) {
      partes.forEach(function (b) { b.setAttribute('aria-pressed', b.getAttribute('data-lb-parte') === k ? 'true' : 'false'); });
    }
    function parar() { if (!v.paused) v.pause(); }
    function versao(t) {
      if (t === traj && v.getAttribute('src')) return;
      traj = t; atual = null; fim = null;
      parar();
      v.setAttribute('src', el.getAttribute('data-src-' + t) + '#t=1');
      v.load();
      if (nome) nome.textContent = dicaTxt;
      if (rep) rep.disabled = true;
      marcaParte(null);
      partes.forEach(function (b) { b.hidden = b.getAttribute('data-traj') !== t; });
    }
    function toca(k) {
      var tr = dados.trechos[traj][k];
      if (!tr) return;
      atual = k; fim = tr[1];
      if (nome) nome.textContent = dados.nomes[traj][k] || '';
      if (rep) rep.disabled = false;
      marcaParte(k);
      var ir = function () {
        try { v.currentTime = tr[0]; } catch (e) { /* metadados ainda não carregados */ }
        var p = v.play(); if (p && p.catch) p.catch(function () {});
      };
      if (v.readyState >= 1) ir(); else v.addEventListener('loadedmetadata', ir, { once: true });
    }
    // pausa no fim do trecho (se a pessoa arrastar a barra para fora do trecho, deixa tocar livre)
    v.addEventListener('timeupdate', function () {
      if (fim !== null && v.currentTime >= fim && v.currentTime < fim + 1.5) { v.pause(); fim = null; }
    });
    v.addEventListener('seeking', function () {
      if (atual && fim !== null) {
        var tr = dados.trechos[traj][atual];
        if (v.currentTime < tr[0] - .5 || v.currentTime > tr[1] + .5) fim = null;
      }
    });
    if (rep) rep.addEventListener('click', function () { if (atual) toca(atual); });
    partes.forEach(function (b) { b.addEventListener('click', function () { toca(b.getAttribute('data-lb-parte')); }); });
    el._lb = { versao: versao, toca: toca, parar: parar };
    return el._lb;
  };
})();
