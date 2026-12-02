(function () {
  try {
    var root = document.documentElement;
    var theme = localStorage.getItem('mb-theme');
    if (theme === 'carbon') root.setAttribute('data-theme', 'carbon');

    var accent = localStorage.getItem('mb-accent');
    var accents = {
      racing: '#0B4228',
      vermilion: '#B23A1E',
      cobalt: '#1F3A6B',
      plum: '#5B2A4E'
    };
    var value = accent ? (accent[0] === '#' ? accent : accents[accent]) : accents.racing;
    if (value) root.style.setProperty('--accent-base', value);

    var type = localStorage.getItem('mb-type');
    if (type && type !== 'a') root.setAttribute('data-type', type);
  } catch (e) {}
})();
