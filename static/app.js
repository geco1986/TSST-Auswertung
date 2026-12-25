// Gemeinsames Verhalten aller Seiten: Menü am Handy, Feldbeschriftungen, Warnung vor ungespeicherten Eingaben.
(function () {
  'use strict';

  // ---- Menü am Handy
  var knopf = document.querySelector('.menue-knopf'), menue = document.getElementById('menue');
  function menueStellen(auf) {
    if (auf) { window.scrollTo(0, 0); menue.style.top = document.querySelector('.topbar').offsetHeight + 'px'; }
    document.body.classList.toggle('menue-auf', auf);
    knopf.setAttribute('aria-expanded', auf);
  }
  if (knopf) {
    knopf.addEventListener('click', function () { menueStellen(!document.body.classList.contains('menue-auf')); });
    document.addEventListener('keydown', function (e) {
      if (e.key === 'Escape' && document.body.classList.contains('menue-auf')) { menueStellen(false); knopf.focus(); }
    });
  }

  // ---- Felder ohne eigene Beschriftung: Label davor verknüpfen, in Tabellen aus Spaltenkopf und Zeile bilden
  var nr = 0;
  function text(el) { return el ? el.textContent.replace(/\s+/g, ' ').trim() : ''; }
  document.querySelectorAll('input:not([type=hidden]), select, textarea').forEach(function (f) {
    if ((f.labels && f.labels.length) || f.getAttribute('aria-label') || f.getAttribute('aria-labelledby')) return;
    var vor = f.previousElementSibling;
    if (vor && vor.tagName === 'LABEL' && !vor.control && !vor.htmlFor) {
      if (!f.id) f.id = 'feld-' + (++nr);
      vor.htmlFor = f.id;
      return;
    }
    var zelle = f.closest('td, th'), zeile = zelle && zelle.parentNode, tab = zelle && zelle.closest('table');
    if (zeile && tab && tab.tHead && zeile.parentNode !== tab.tHead) {
      var kopfzeile = tab.tHead.rows[tab.tHead.rows.length - 1], spalte = 0, i;
      for (i = 0; i < zelle.cellIndex; i++) spalte += zeile.cells[i].colSpan;
      var kopf = kopfzeile.cells[spalte];
      var wer = Array.prototype.filter.call(zeile.cells, function (c) { return c !== zelle && !c.querySelector('input, select') && text(c); })
        .slice(0, 2).map(text).join(' ');
      var was = kopf && (kopf.title || text(kopf).replace(/[↕↑↓]/g, '').trim()) || (f.type === 'checkbox' ? 'Auswählen' : 'Wert');
      f.setAttribute('aria-label', was + (wer ? ', ' + wer : ''));
      return;
    }
    if (f.placeholder) f.setAttribute('aria-label', f.placeholder);
  });

  // ---- Ungespeicherte Eingaben: Felder markieren, Anzahl anzeigen, vor dem Verlassen nachfragen
  document.querySelectorAll('form[data-ungespeichert]').forEach(function (form) {
    var offen = 0, stand = form.querySelector('[data-stand]');
    function felder() {
      return Array.prototype.filter.call(form.elements, function (f) {
        return f.name && f.type !== 'hidden' && f.type !== 'submit' && !f.hasAttribute('data-ohne-stand');
      });
    }
    var start = new Map();
    felder().forEach(function (f) { start.set(f, f.type === 'checkbox' ? f.checked : f.value); });
    function pruefen() {
      offen = 0;
      start.forEach(function (alt, f) {
        var neu = (f.type === 'checkbox' ? f.checked : f.value) !== alt;
        f.classList.toggle('geaendert', neu);
        if (neu) offen++;
      });
      if (stand) stand.textContent = !offen ? 'Keine ungespeicherten Änderungen'
        : offen + (offen === 1 ? ' Änderung' : ' Änderungen') + ' noch nicht gespeichert';
    }
    form.addEventListener('input', pruefen);
    form.addEventListener('change', pruefen);
    form.addEventListener('submit', function (e) { if (!e.defaultPrevented) offen = 0; });
    window.addEventListener('beforeunload', function (e) { if (offen) { e.preventDefault(); e.returnValue = ''; } });
    window.addEventListener('pageshow', pruefen);
  });

  // ---- Startnummernfeld nur am Computer vorwählen (am Handy würde die Tastatur aufspringen)
  var fokus = document.querySelector('[data-fokus]');
  if (fokus && window.matchMedia('(pointer: fine)').matches) fokus.focus();

  // ---- Offene „Herunterladen“-Liste beim Klick daneben schliessen
  document.addEventListener('click', function (e) {
    document.querySelectorAll('details.mehr[open]').forEach(function (d) { if (!d.contains(e.target)) d.open = false; });
  });
})();
