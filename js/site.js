/* Mark Balakrishnan — site interactions */
(function () {
  'use strict';

  /* ---- Theme + accent + typeface (shared with Tweaks panel) ---- */
  var ACCENTS = {
    racing:    '#0B4228',   /* British racing green */
    vermilion: '#B23A1E',
    cobalt:    '#1F3A6B',
    plum:      '#5B2A4E'
  };

  function applyTheme(theme) {
    if (theme === 'carbon') document.documentElement.setAttribute('data-theme', 'carbon');
    else document.documentElement.removeAttribute('data-theme');
  }
  function applyAccent(accent) {
    var hex = ACCENTS[accent] || accent || ACCENTS.racing;
    document.documentElement.style.setProperty('--accent-base', hex);
  }
  function applyType(t) {
    if (t && t !== 'a') document.documentElement.setAttribute('data-type', t);
    else document.documentElement.removeAttribute('data-type');
  }

  function readPrefs() {
    var theme = 'paper', accent = '#0B4228', type = 'a';
    try {
      theme  = localStorage.getItem('mb-theme')  || theme;
      accent = localStorage.getItem('mb-accent') || accent;
      type   = localStorage.getItem('mb-type')   || type;
    } catch (e) {}
    return { theme: theme, accent: accent, type: type };
  }

  // expose for the tweaks panel
  window.MB = {
    accents: ACCENTS,
    setTheme: function (t) { applyTheme(t); try { localStorage.setItem('mb-theme', t); } catch (e) {} },
    setAccent: function (a) { applyAccent(a); try { localStorage.setItem('mb-accent', a); } catch (e) {} },
    setType: function (t) { applyType(t); try { localStorage.setItem('mb-type', t); } catch (e) {} },
    get: readPrefs
  };

  var p = readPrefs();
  applyTheme(p.theme);
  applyAccent(p.accent);
  applyType(p.type);

})();
