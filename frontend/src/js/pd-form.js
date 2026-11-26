/* Paradesporto Brasil + Acessível — formulários (Contato e Envio de material), versão redesenhada
 * Mesmos campos do original, mas NÃO envia nada ao servidor: o envio é salvo no navegador
 * (localStorage "gemeo_envios") e oferecido para download em JSON numa caixa de diálogo acessível.
 */
(function () {
  'use strict';
  var root = (window.PD_UI && window.PD_UI.root) || document.body.getAttribute('data-root') || '';

  function iniciar() {
    // Telefone internacional + máscara (intl-tel-input + jQuery Mask), como no original
    var tel = document.getElementById('phone');
    if (tel && window.intlTelInput) {
      try {
        var iti = window.intlTelInput(tel, {
          formatOnDisplay: true, preferredCountries: ['br', 'us', 'es'], hiddenInput: 'full_number',
          utilsScript: root + 'vendor/intl-tel-input/js/utils.js'
        });
        var mascara = function () {
          try {
            var d = iti.getSelectedCountryData();
            var ex = window.intlTelInputUtils.getExampleNumber(d.iso2, true, window.intlTelInputUtils.numberFormat.INTERNATIONAL);
            if (window.jQuery && jQuery.fn.mask) { iti.setNumber(''); jQuery(tel).mask(ex.replace(/[1-9]/g, '0')); }
          } catch (e) { /* utils ainda carregando */ }
        };
        tel.addEventListener('countrychange', mascara);
        iti.promise.then(mascara);
      } catch (e) { /* segue sem o componente */ }
    }

    // Contato: pessoa com deficiência? (mostra/oculta perguntas extras)
    var sim = document.getElementById('pcdS'), nao = document.getElementById('pcdN');
    var extra = document.querySelector('.classePcd'), qual = document.getElementById('cmbPcd');
    function pcd() {
      if (!extra) return;
      var on = sim && sim.checked;
      extra.hidden = !on;
      if (qual) { qual.required = !!on; if (!on) qual.value = ''; }
      var apoio = document.getElementById('txtApoio');
      if (!on && apoio) apoio.value = '';
    }
    if (sim) sim.addEventListener('change', pcd);
    if (nao) nao.addEventListener('change', pcd);

    // Material: palavras-chave escolhidas viram caixas de seleção
    var sel = document.getElementById('cmbNaoSelec'), grupo = document.getElementById('divChkChave');
    if (sel && grupo) {
      sel.addEventListener('change', function () {
        var id = sel.value, nome = sel.options[sel.selectedIndex].text;
        if (id !== '0' && !document.getElementById('chkChave' + id)) {
          var d = document.createElement('div');
          d.className = 'opcao';
          d.innerHTML = '<input type="checkbox" name="chkChave[]" id="chkChave' + id + '" value="' + id + '" checked>' +
            '<label for="chkChave' + id + '"></label>';
          d.querySelector('label').textContent = nome;
          grupo.appendChild(d);
        }
        sel.value = '0';
      });
    }
    var arq = document.getElementById('trabalhoPDF'), box = document.getElementById('divNomeTrabalho');
    if (arq && box) {
      arq.addEventListener('change', function () {
        var f = arq.files && arq.files[0];
        if (f) {
          document.getElementById('txtUpado').textContent = f.name;
          document.getElementById('hdnNameTrabalho').value = f.name;
          box.hidden = false;
        }
      });
      document.getElementById('btnExclui').addEventListener('click', function () {
        arq.value = ''; box.hidden = true; arq.focus();
      });
    }

    // Envio offline
    var dlg = document.getElementById('dlgEnvio'), baixar = document.getElementById('dlgBaixar');
    document.querySelectorAll('form.form-offline').forEach(function (form) {
      form.addEventListener('submit', function (ev) {
        ev.preventDefault();
        if (!form.checkValidity()) { form.reportValidity(); return; }
        var dados = { pagina: location.pathname.split('/').pop(), data: new Date().toISOString(), campos: {} };
        new FormData(form).forEach(function (v, k) {
          if (v instanceof File) v = v.name;
          if (dados.campos[k] !== undefined) dados.campos[k] = [].concat(dados.campos[k], v);
          else dados.campos[k] = v;
        });
        var lista = [];
        try { lista = JSON.parse(localStorage.getItem('gemeo_envios') || '[]'); } catch (e) { /* */ }
        lista.push(dados);
        try { localStorage.setItem('gemeo_envios', JSON.stringify(lista)); } catch (e) { /* */ }
        var url = URL.createObjectURL(new Blob([JSON.stringify(dados, null, 1)], { type: 'application/json' }));
        if (dlg && dlg.showModal) {
          baixar.href = url;
          baixar.setAttribute('download', 'envio-' + Date.now() + '.json');
          dlg.showModal();
        } else {
          window.alert(document.getElementById('dlgTitulo') ? document.getElementById('dlgTitulo').textContent : 'OK');
        }
      });
    });
  }
  if (document.readyState !== 'loading') iniciar(); else document.addEventListener('DOMContentLoaded', iniciar);
})();
