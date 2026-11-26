/* Paradesporto Brasil + Acessível — Modelo de Desenvolvimento Paradesportivo em HTML/SVG
 * - botões Congênita / Adquirida trocam o desenho
 * - camadas (participação, letramento, iniciação, excelência), etapas e marcos são botões: clique, Enter ou Espaço
 *   abre a explicação no painel (anunciado pelo leitor de tela)
 * - setas (e Home/End) passam de um item a outro; só um item por desenho fica na ordem do Tab
 * - botões fixos Anterior / Próximo (acima da explicação) percorrem etapas e marcos na ordem do desenho;
 *   no início e no fim ficam indisponíveis (aria-disabled), sem sumir nem mudar de lugar
 * - botões de idioma lado a lado (Português, English, Español, Français, Guarani) trocam o idioma do
 *   desenho mantendo a versão (congênita/adquirida) e o item escolhido
 * - botão Libras: desenho em português + intérprete à direita, tocando o trecho do item escolhido (pd-libras.js)
 * Sem JavaScript, todas as explicações aparecem em lista ao lado do desenho.
 */
(function () {
  'use strict';

  function iniciar(box) {
    box.classList.add('mi--js');
    var versoes = Array.prototype.slice.call(box.querySelectorAll('.mi-versao'));
    var svgs = Array.prototype.slice.call(box.querySelectorAll('.mi-svg'));
    var infos = Array.prototype.slice.call(box.querySelectorAll('.mi-info'));
    var dica = box.querySelector('.mi-dica');
    var traj = 'c';
    var lbEl = box.querySelector('[data-libras]');
    var lb = lbEl && window.PDLibras ? window.PDLibras(lbEl) : null;
    var passos = box.querySelector('.mi-passos');
    var bAnt = passos && passos.querySelector('[data-passo="-1"]');
    var bProx = passos && passos.querySelector('[data-passo="1"]');
    function atual() { var l = alvos(); for (var i = 0; i < l.length; i++) if (l[i].classList.contains('sel')) return i; return -1; }
    function atualizaPassos() {
      if (!passos) return;
      var i = atual(), n = alvos().length;
      bAnt.setAttribute('aria-disabled', i <= 0 ? 'true' : 'false');
      bProx.setAttribute('aria-disabled', i >= n - 1 ? 'true' : 'false');
    }

    function alvos() {
      var s = box.querySelector('.mi-svg[data-traj="' + traj + '"]');
      return Array.prototype.slice.call(s.querySelectorAll('.mi-alvo'));
    }
    function mostra(info) {
      infos.forEach(function (i) { i.hidden = i.id !== info; });
      if (dica) dica.hidden = !!info;
    }
    function ativa(alvo, foco) {
      alvos().forEach(function (a) {
        var sel = a === alvo;
        a.classList.toggle('sel', sel);
        a.setAttribute('aria-pressed', sel ? 'true' : 'false');
        a.setAttribute('tabindex', sel ? '0' : '-1');
      });
      mostra(alvo.getAttribute('data-info'));
      atualizaPassos();
      if (lb) { var inf = alvo.getAttribute('data-info'); lb.toca(inf.slice(inf.lastIndexOf('-' + traj + '-') + 3)); }
      if (foco) alvo.focus();
    }
    function trocaVersao(t) {
      traj = t;
      versoes.forEach(function (b) { b.setAttribute('aria-pressed', b.getAttribute('data-versao') === t ? 'true' : 'false'); });
      // SVG não tem a propriedade .hidden: usa o atributo
      svgs.forEach(function (s) { if (s.getAttribute('data-traj') !== t) s.setAttribute('hidden', ''); else s.removeAttribute('hidden'); });
      var lista = alvos();
      lista.forEach(function (a, i) { a.classList.remove('sel'); a.setAttribute('aria-pressed', 'false'); a.setAttribute('tabindex', i === 0 ? '0' : '-1'); });
      mostra(null);
      atualizaPassos();
      if (lb) lb.versao(t);
    }
    if (passos) {
      passos.hidden = false;
      passos.addEventListener('click', function (ev) {
        var b = ev.target.closest('[data-passo]');
        if (!b || b.getAttribute('aria-disabled') === 'true') return;
        var l = alvos(), i = atual() + parseInt(b.getAttribute('data-passo'), 10);
        if (i < 0) i = 0;
        if (i > l.length - 1) i = l.length - 1;
        ativa(l[i], false); // o foco fica no botão; o painel (aria-live) anuncia a explicação
      });
    }
    versoes.forEach(function (b) { b.addEventListener('click', function () { trocaVersao(b.getAttribute('data-versao')); }); });
    svgs.forEach(function (s) {
      s.addEventListener('click', function (ev) {
        var a = ev.target.closest('.mi-alvo');
        if (a) { ativa(a, false); return; }
        // modo Libras: faixas, título e versão do desenho também levam ao trecho do vídeo
        var z = lb && ev.target.closest('[data-lb-parte]');
        if (z) {
          alvos().forEach(function (x) { x.classList.remove('sel'); x.setAttribute('aria-pressed', 'false'); });
          mostra(null); atualizaPassos();
          lb.toca(z.getAttribute('data-lb-parte'));
        }
      });
      s.addEventListener('keydown', function (ev) {
        var a = ev.target.closest('.mi-alvo');
        if (!a) return;
        var lista = alvos(), i = lista.indexOf(a), n = null;
        if (ev.key === 'Enter' || ev.key === ' ') { ev.preventDefault(); ativa(a, false); return; }
        if (ev.key === 'ArrowRight' || ev.key === 'ArrowDown') n = lista[(i + 1) % lista.length];
        else if (ev.key === 'ArrowLeft' || ev.key === 'ArrowUp') n = lista[(i - 1 + lista.length) % lista.length];
        else if (ev.key === 'Home') n = lista[0];
        else if (ev.key === 'End') n = lista[lista.length - 1];
        else if (ev.key === 'Escape') { mostra(null); lista.forEach(function (x) { x.classList.remove('sel'); x.setAttribute('aria-pressed', 'false'); }); atualizaPassos(); return; }
        if (n) {
          ev.preventDefault();
          lista.forEach(function (x) { x.setAttribute('tabindex', x === n ? '0' : '-1'); });
          n.focus();
        }
      });
    });
    trocaVersao('c');
    // usado pelos botões de idioma: lê e aplica o estado (versão + item escolhido)
    box._mi = {
      estado: function () { return { traj: traj, i: atual() }; },
      aplica: function (t, i) {
        if (t !== traj) trocaVersao(t);
        var l = alvos();
        if (i >= 0 && l[i]) ativa(l[i], false); else { l.forEach(function (a) { a.classList.remove('sel'); a.setAttribute('aria-pressed', 'false'); }); mostra(null); atualizaPassos(); }
      }
    };
  }

  function idiomas(multi) {
    var grupo = multi.querySelector('.mi-idiomas');
    var botoes = Array.prototype.slice.call(multi.querySelectorAll('.mi-idioma'));
    var paineis = Array.prototype.slice.call(multi.querySelectorAll('.mi-lingua'));
    var anuncio = multi.querySelector('[data-mi-anuncio]');
    if (!grupo) return;
    grupo.hidden = false;
    botoes.forEach(function (b) {
      b.addEventListener('click', function () {
        var alvo = b.getAttribute('data-idioma');
        var antes = paineis.filter(function (p) { return !p.hidden; })[0];
        var est = antes && antes.querySelector('[data-modelo]')._mi ? antes.querySelector('[data-modelo]')._mi.estado() : null;
        paineis.forEach(function (p) { p.hidden = p.getAttribute('data-lingua') !== alvo; });
        botoes.forEach(function (x) { x.setAttribute('aria-pressed', x === b ? 'true' : 'false'); });
        var novo = paineis.filter(function (p) { return !p.hidden; })[0];
        var box = novo && novo.querySelector('[data-modelo]');
        if (est && box && box._mi) {
          box._mi.aplica(est.traj, est.i);
          box.querySelectorAll('.mi-versao').forEach(function (v) { v.setAttribute('aria-pressed', v.getAttribute('data-versao') === est.traj ? 'true' : 'false'); });
        }
        // pausa áudios do idioma anterior
        if (antes && antes !== novo) antes.querySelectorAll('audio, video').forEach(function (a) { a.pause(); });
        if (anuncio) { anuncio.textContent = ''; setTimeout(function () { anuncio.textContent = b.textContent; }, 50); }
      });
    });
  }

  function todos() { document.querySelectorAll('[data-modelo]').forEach(iniciar); document.querySelectorAll('[data-mi-idiomas]').forEach(idiomas); }
  if (document.readyState !== 'loading') todos(); else document.addEventListener('DOMContentLoaded', todos);
})();
