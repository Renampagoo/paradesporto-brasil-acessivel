/* Paradesporto Brasil + Acessível — vídeos do YouTube sob demanda
 * A capa vira o player (youtube-nocookie) só quando a pessoa clica; sem JavaScript, o link abre o vídeo no YouTube. */
(function () {
  'use strict';
  document.addEventListener('click', function (ev) {
    var a = ev.target.closest('[data-yt]');
    if (!a) return;
    ev.preventDefault();
    var f = document.createElement('iframe');
    f.src = 'https://www.youtube-nocookie.com/embed/' + a.getAttribute('data-yt') + '?autoplay=1&rel=0';
    f.title = a.getAttribute('data-titulo');
    f.setAttribute('allow', 'autoplay; encrypted-media; picture-in-picture; fullscreen');
    a.parentNode.replaceChild(f, a);
    f.focus();
  });
})();
