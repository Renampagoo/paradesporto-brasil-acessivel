/* Paradesporto Brasil + Acessível — página MDP (Modelo de Desenvolvimento Paradesportivo)
 * - escolha do caminho (congênita, adquirida precoce, adquirida tardia)
 * - etapas em abas verticais (setas, Home/End), botões anterior/próxima e cliques no diagrama
 * - endereço compartilhável: mdp.html?caminho=at&etapa=3
 * Sem JavaScript, todas as etapas e notas aparecem em sequência.
 */
(function () {
  'use strict';

  function iniciar() {
    var app = document.querySelector('[data-mdp]');
    if (!app) return;
    app.classList.add('mdp--js');
    var radios = Array.prototype.slice.call(app.querySelectorAll('input[name="traj"]'));
    var notas = Array.prototype.slice.call(app.querySelectorAll('[data-nota]'));
    var conj = {};
    app.querySelectorAll('.mdp-conjunto').forEach(function (c) { conj[c.getAttribute('data-traj')] = c; });
    var st = { traj: 'c', i: 0 };
    try {
      var q = new URLSearchParams(location.search);
      if (['c', 'ap', 'at'].indexOf(q.get('caminho')) >= 0) st.traj = q.get('caminho');
      var e = parseInt(q.get('etapa'), 10);
      if (e > 0) st.i = e - 1;
    } catch (err) { /* navegador antigo */ }

    function chave() { return st.traj === 'c' ? 'c' : 'a'; }
    function partes(c) {
      return {
        abas: Array.prototype.slice.call(c.querySelectorAll('[role="tab"]')),
        paineis: Array.prototype.slice.call(c.querySelectorAll('[role="tabpanel"]')),
        nos: Array.prototype.slice.call(c.querySelectorAll('.mdp-no')),
        ant: c.querySelector('[data-passo="-1"]'), prox: c.querySelector('[data-passo="1"]'),
        anuncio: c.querySelector('[data-anuncio]')
      };
    }

    var libras = false, tocar = false;
    function render(foco, anunciar, toque) {
      tocar = !!toque;
      var k = chave();
      Object.keys(conj).forEach(function (x) { conj[x].hidden = x !== k; });
      notas.forEach(function (n) { n.hidden = n.getAttribute('data-nota') !== st.traj; });
      var p = partes(conj[k]);
      if (st.i >= p.abas.length) st.i = p.abas.length - 1;
      if (st.i < 0) st.i = 0;
      p.abas.forEach(function (a, i) {
        var sel = i === st.i;
        a.setAttribute('aria-selected', sel ? 'true' : 'false');
        a.tabIndex = sel ? 0 : -1;
        p.paineis[i].hidden = !sel;
      });
      p.nos.forEach(function (g) { g.classList.toggle('sel', parseInt(g.getAttribute('data-i'), 10) === st.i); });
      if (libras && tocar) { var lb = window.PDLibras && window.PDLibras(conj[k].querySelector('[data-libras]')); if (lb) { lb.versao(k); lb.toca('e' + (st.i + 1)); } }
      // os botões nunca somem nem mudam de lugar: no início/fim ficam indisponíveis (aria-disabled, continuam focáveis)
      p.ant.setAttribute('aria-disabled', st.i === 0 ? 'true' : 'false');
      p.prox.setAttribute('aria-disabled', st.i === p.abas.length - 1 ? 'true' : 'false');
      if (foco) p.abas[st.i].focus();
      if (anunciar && p.anuncio) {
        var painel = p.paineis[st.i];
        p.anuncio.textContent = painel.querySelector('.mdp-painel__n').textContent + ': ' + painel.querySelector('h3').textContent;
      }
      try {
        history.replaceState(null, '', location.pathname + '?caminho=' + st.traj + '&etapa=' + (st.i + 1) + location.hash);
        document.querySelectorAll('.idiomas a').forEach(function (a) {
          a.setAttribute('href', a.getAttribute('href').split(/[?#]/)[0] + '?caminho=' + st.traj + '&etapa=' + (st.i + 1));
        });
      } catch (err) { /* file:// em alguns navegadores */ }
    }

    Object.keys(conj).forEach(function (k) {
      var c = conj[k], p = partes(c);
      c.querySelector('[role="tablist"]').hidden = false;
      c.querySelector('.mdp-passos').hidden = false;
      p.abas.forEach(function (a, i) {
        a.addEventListener('click', function () { st.i = i; render(false, false, true); });
        a.addEventListener('keydown', function (ev) {
          var n = null, t = p.abas.length;
          if (ev.key === 'ArrowDown' || ev.key === 'ArrowRight') n = (i + 1) % t;
          else if (ev.key === 'ArrowUp' || ev.key === 'ArrowLeft') n = (i - 1 + t) % t;
          else if (ev.key === 'Home') n = 0;
          else if (ev.key === 'End') n = t - 1;
          if (n !== null) { ev.preventDefault(); st.i = n; render(true, false, true); }
        });
      });
      p.nos.forEach(function (g) {
        g.addEventListener('click', function () { st.i = parseInt(g.getAttribute('data-i'), 10); render(false, true, true); });
      });
      c.querySelector('.mdp-passos').addEventListener('click', function (ev) {
        var b = ev.target.closest('[data-passo]');
        if (!b || b.getAttribute('aria-disabled') === 'true') return;
        st.i += parseInt(b.getAttribute('data-passo'), 10);
        render(false, true, true);
      });
    });

    radios.forEach(function (r) {
      r.checked = r.value === st.traj;
      r.addEventListener('change', function () {
        if (!r.checked) return;
        var de = chave(), para = r.value === 'c' ? 'c' : 'a';
        // a congênita tem uma etapa a mais no início (estimulação inicial): mantém a mesma etapa ao trocar
        if (de !== para) st.i = para === 'a' ? Math.max(0, st.i - 1) : st.i + 1;
        st.traj = r.value;
        render(false, false);
      });
    });
    render(false, false);

    // modo Libras: clicar nas faixas, no título ou nos marcos do desenho toca o trecho correspondente
    app.querySelectorAll('.mdp-fig').forEach(function (fig) {
      fig.addEventListener('click', function (ev) {
        if (!libras || ev.target.closest('.mdp-no')) return;
        var z = ev.target.closest('[data-lb-parte]');
        var c = fig.closest('.mdp-conjunto');
        var lb = z && window.PDLibras && window.PDLibras(c.querySelector('[data-libras]'));
        if (lb) { lb.versao(c.getAttribute('data-traj')); lb.toca(z.getAttribute('data-lb-parte')); }
      });
    });

    // botões de idioma do desenho: valem para os dois desenhos (congênita e adquirida) ao mesmo tempo
    var grupos = Array.prototype.slice.call(app.querySelectorAll('[data-mdp-idiomas]'));
    grupos.forEach(function (g) {
      g.hidden = false;
      g.addEventListener('click', function (ev) {
        var b = ev.target.closest('.mi-idioma');
        if (!b) return;
        var alvo = b.getAttribute('data-idioma');
        app.querySelectorAll('.mdp-fig .mi-lingua').forEach(function (p) { p.hidden = p.getAttribute('data-lingua') !== alvo; });
        libras = alvo === 'lb';
        app.classList.toggle('mdp--libras', libras);
        app.querySelectorAll('.mdp-lb').forEach(function (x) { x.hidden = !libras; });
        if (!libras) app.querySelectorAll('.mdp-lb video').forEach(function (x) { x.pause(); });
        else app.querySelectorAll('.mdp-lb [data-libras]').forEach(function (x, j) { var lb = window.PDLibras(x); lb.versao(x.closest('.mdp-conjunto').getAttribute('data-traj')); });
        app.querySelectorAll('[data-mdp-idiomas] .mi-idioma').forEach(function (x) {
          x.setAttribute('aria-pressed', x.getAttribute('data-idioma') === alvo ? 'true' : 'false');
        });
      });
    });
  }

  if (document.readyState !== 'loading') iniciar(); else document.addEventListener('DOMContentLoaded', iniciar);
})();
