/* Paradesporto Brasil + Acessível — dados do repositório vindos do backend
 * Busca GET /api/repositorio, preenche window.DB_* e só então carrega pd-repositorio.js, ou o script de PD_UI.alvo
 * (ex.: pd-painel.js), com a mesma versão ?v= deste arquivo.
 * Enquanto carrega, o conteúdo fica com aria-busy e um aviso discreto; se falhar, mostra um alerta (role="alert").
 */
(function () {
  'use strict';
  var U = window.PD_UI || {};
  var root = document.body.getAttribute('data-root') || '';
  var eu = document.currentScript;
  var main = document.getElementById('conteudo') || document.body;
  var aviso = document.createElement('p');
  aviso.className = 'aviso-dados';
  aviso.setAttribute('role', 'status');
  aviso.textContent = U.carregando || 'Carregando…';
  main.setAttribute('aria-busy', 'true');
  main.insertBefore(aviso, main.firstChild);

  function fim() { main.removeAttribute('aria-busy'); }
  function falha() {
    fim();
    aviso.setAttribute('role', 'alert');
    aviso.className = 'aviso-dados aviso-dados--erro';
    aviso.textContent = U.erro_dados || 'Não foi possível carregar os dados.';
  }

  fetch(root + 'api/repositorio', { headers: { Accept: 'application/json' }, credentials: 'same-origin' })
    .then(function (r) { if (!r.ok) throw new Error('HTTP ' + r.status); return r.json(); })
    .then(function (d) {
      window.DB_TRABALHOS = d.trabalhos || [];
      window.DB_TIPOS = d.tipos || {};
      window.DB_CHAVES = d.chaves || {};
      window.DB_ORIGEM = d.origem || '';
      window.DB_REDIR = d.redir || {};
      window.DB_AUTORES = d.autores || [];
      var s = document.createElement('script');
      s.src = (eu && eu.src ? eu.src : root + 'offline/pd-dados.js').replace('pd-dados.js', U.alvo || 'pd-repositorio.js');
      s.onload = function () { fim(); aviso.remove(); };
      s.onerror = falha;
      document.body.appendChild(s);
    })
    .catch(falha);
})();
