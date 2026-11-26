/* Paradesporto Brasil + Acessível — script comum a todas as páginas (versão redesenhada)
 * - troca de idioma mantém ?parâmetros e #âncora (ex.: trabalho.html?ct=123 -> trabalho.en.html?ct=123)
 * - números contam até o valor ao aparecer na tela (desligado com "reduzir movimento")
 */
(function () {
  'use strict';

  function pronto(fn) {
    if (document.readyState !== 'loading') fn(); else document.addEventListener('DOMContentLoaded', fn);
  }

  pronto(function () {
    // idioma
    var extra = location.search + location.hash;
    if (extra) {
      document.querySelectorAll('.idiomas a').forEach(function (a) {
        a.setAttribute('href', a.getAttribute('href').split(/[?#]/)[0] + extra);
      });
    }

    // menu recolhível em telas estreitas (sem JavaScript o menu fica sempre aberto)
    var menu = document.getElementById('menu');
    var btnMenu = menu && menu.querySelector('.menu__botao');
    if (btnMenu && window.matchMedia) {
      var estreita = window.matchMedia('(max-width: 759px)');
      var definir = function (aberto) {
        btnMenu.setAttribute('aria-expanded', aberto ? 'true' : 'false');
        menu.classList.toggle('fechado', !aberto);
      };
      btnMenu.hidden = false;
      definir(!estreita.matches);
      btnMenu.addEventListener('click', function () {
        definir(btnMenu.getAttribute('aria-expanded') !== 'true');
      });
      var aoMudar = function (e) { definir(!e.matches); };
      if (estreita.addEventListener) estreita.addEventListener('change', aoMudar);
      else if (estreita.addListener) estreita.addListener(aoMudar);
      document.addEventListener('keydown', function (e) {
        if (e.key === 'Escape' && estreita.matches && btnMenu.getAttribute('aria-expanded') === 'true') {
          definir(false); btnMenu.focus();
        }
      });
    }

    // abas (padrão WAI-ARIA: setas, Home/End; sem JavaScript todos os painéis aparecem)
    document.querySelectorAll('[data-abas]').forEach(function (box) {
      var lista = box.querySelector('[role="tablist"]');
      if (!lista) return;
      var abas = Array.prototype.slice.call(lista.querySelectorAll('[role="tab"]'));
      function ativar(aba, foco) {
        abas.forEach(function (a) {
          var sel = a === aba;
          a.setAttribute('aria-selected', sel ? 'true' : 'false');
          a.tabIndex = sel ? 0 : -1;
          var p = document.getElementById(a.getAttribute('aria-controls'));
          if (p) p.hidden = !sel;
        });
        if (foco) aba.focus();
      }
      lista.hidden = false;
      box.classList.add('abas--ativas');
      abas.forEach(function (a, i) {
        var p = document.getElementById(a.getAttribute('aria-controls'));
        if (p) p.tabIndex = 0;
        a.addEventListener('click', function () { ativar(a, false); });
        a.addEventListener('keydown', function (e) {
          var n = null;
          if (e.key === 'ArrowRight' || e.key === 'ArrowDown') n = abas[(i + 1) % abas.length];
          else if (e.key === 'ArrowLeft' || e.key === 'ArrowUp') n = abas[(i - 1 + abas.length) % abas.length];
          else if (e.key === 'Home') n = abas[0];
          else if (e.key === 'End') n = abas[abas.length - 1];
          if (n) { e.preventDefault(); ativar(n, true); }
        });
      });
      ativar(abas.filter(function (a) { return a.getAttribute('aria-selected') === 'true'; })[0] || abas[0], false);
    });

    // contadores (o valor final já está no HTML e numa cópia para leitores de tela)
    var reduz = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    var els = document.querySelectorAll('[data-contar]');
    if (reduz || !els.length || !('IntersectionObserver' in window)) return;
    var nf = new Intl.NumberFormat(document.documentElement.lang || 'pt-BR');
    function anima(el) {
      var alvo = parseInt(el.getAttribute('data-contar'), 10) || 0, t0 = null, dur = 900;
      function passo(t) {
        if (t0 === null) t0 = t;
        var p = Math.min(1, (t - t0) / dur), e = 1 - Math.pow(1 - p, 3);
        el.textContent = nf.format(Math.round(alvo * e));
        if (p < 1) requestAnimationFrame(passo);
      }
      requestAnimationFrame(passo);
    }
    var io = new IntersectionObserver(function (ents) {
      ents.forEach(function (en) {
        if (en.isIntersecting) { io.unobserve(en.target); anima(en.target); }
      });
    }, { threshold: 0.4 });
    els.forEach(function (el) { io.observe(el); });
  });
})();
