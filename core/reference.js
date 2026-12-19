/* The core reference page only: the theme and direction switches. Not part of the published core. */
(function () {
  var root = document.documentElement;
  var scheme = document.querySelector('[data-ds-scheme]');

  document.addEventListener('ds:change', function (e) {
    var group = e.target.closest('[data-set]');
    if (!group) return;
    if (group.dataset.set === 'dir') { root.dir = e.detail.value; return; }
    // Keep the scheme while the theme changes: each theme has its own words for light and dark
    var dark = getComputedStyle(root).colorScheme === 'dark';
    var words = e.target.dataset.words;
    root.setAttribute('data-ds-theme', e.detail.value);
    root.setAttribute('data-theme', words.split(' ')[dark ? 1 : 0] || words);
    scheme.setAttribute('data-ds-scheme', words);
    scheme.hidden = words.indexOf(' ') < 0; // Call Santa is always night
  });
})();
