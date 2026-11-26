/* Gêmeo offline - formulários (Contato e Envio de material)
 * Mantém o comportamento visual do original (telefone internacional, campos condicionais,
 * escolha de palavras-chave), mas NÃO envia nada ao servidor: o envio é salvo no navegador
 * (localStorage "gemeo_envios") e pode ser baixado como JSON.
 */
$(function () {
  var root = document.body.getAttribute('data-root') || '';

  // Telefone (intl-tel-input + máscara), como js-contato.js / js-material.js
  try {
    var input = document.querySelector('#phone');
    if (input && window.intlTelInput) {
      var iti = window.intlTelInput(input, {
        formatOnDisplay: true,
        preferredCountries: ['br', 'us', 'es'],
        hiddenInput: 'full_number',
        utilsScript: root + 'vendor/intl-tel-input/js/utils.js'
      });
      $('#phone').on('countrychange', function () {
        try {
          var d = iti.getSelectedCountryData();
          var ph = intlTelInputUtils.getExampleNumber(d.iso2, true, intlTelInputUtils.numberFormat.INTERNATIONAL);
          iti.setNumber('');
          $(this).mask(ph.replace(/[1-9]/g, '0'));
        } catch (e) { /* utils ainda não carregado */ }
      });
      iti.promise.then(function () { $('#phone').trigger('countrychange'); });
    }
  } catch (e) { console.log(e); }

  // Contato: pessoa com deficiência?
  $('#pcdS').click(function () { $('.classePcd').show(700); $('#cmbPcd').attr('required', true); });
  $('#pcdN').click(function () {
    $('.classePcd').hide(400); $('#cmbPcd').val(''); $('#txtApoio').val('');
    $('#cmbPcd').attr('required', false);
  });

  // Material: palavras-chave escolhidas viram checkboxes
  $('#cmbNaoSelec').change(function () {
    var id = this.value, nome = $(this).find('option:selected').text();
    if (id !== '0' && !$('#chkChave' + id).length) {
      $('#divChkChave').append("<div class='form-check'><input class='form-check-input' type='checkbox' value='" + id +
        "' name='chkChave[]' id='chkChave" + id + "' checked><label class='form-check-label' for='chkChave" + id + "'>" +
        $('<i>').text(nome).html() + '</label></div>');
    }
    $('#cmbNaoSelec').val('0');
  });
  $('#trabalhoPDF').change(function () {
    var f = this.files[0];
    if (f) { $('#txtUpado').text(f.name); $('#divNomeTrabalho').show(); $('#hdnNameTrabalho').val(f.name); }
  });
  $('#btnExclui').click(function () { $('#trabalhoPDF').val(''); $('#divNomeTrabalho').hide(); });

  // Envio offline
  $('form.form-offline').on('submit', function (ev) {
    ev.preventDefault();
    var dados = { pagina: location.pathname.split('/').pop(), data: new Date().toISOString(), campos: {} };
    $(this).serializeArray().forEach(function (p) {
      if (dados.campos[p.name] !== undefined) dados.campos[p.name] = [].concat(dados.campos[p.name], p.value);
      else dados.campos[p.name] = p.value;
    });
    var lista = [];
    try { lista = JSON.parse(localStorage.getItem('gemeo_envios') || '[]'); } catch (e) { /* */ }
    lista.push(dados);
    try { localStorage.setItem('gemeo_envios', JSON.stringify(lista)); } catch (e) { /* */ }
    var blob = new Blob([JSON.stringify(dados, null, 1)], { type: 'application/json' });
    var url = URL.createObjectURL(blob);
    var msg = 'Versão offline: nada foi enviado ao servidor. Os dados foram guardados neste navegador.';
    var link = '<a href="' + url + '" download="envio-' + Date.now() + '.json">Baixar JSON do envio</a>';
    if (window.Swal) Swal.fire({ icon: 'info', html: msg + '<br><br>' + link, confirmButtonText: 'Ok' });
    else alert(msg);
  });
});
