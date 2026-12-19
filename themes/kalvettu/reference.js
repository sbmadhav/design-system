/* Kalvettu reference page only: the theme and direction switches and the word-tile demo.
   Not part of the published system (it is not copied to v/<version>/). */
(function () {
  var root = document.documentElement;

  function press(group, value) {
    document.querySelectorAll('button[data-set="' + group + '"]').forEach(function (b) {
      b.setAttribute('aria-pressed', String(b.value === value));
    });
  }

  document.addEventListener('click', function (e) {
    var b = e.target.closest('button[data-set]');
    if (b) {
      if (b.dataset.set === 'theme') root.dataset.theme = b.value;
      if (b.dataset.set === 'dir') root.dir = b.value;
      press(b.dataset.set, b.value);
      return;
    }
    var w = e.target.closest('.kv-word');
    if (w && w.closest('[data-words]')) {
      w.closest('[data-words]').querySelectorAll('.kv-word').forEach(function (x) {
        x.setAttribute('aria-pressed', String(x === w));
      });
    }
  });
})();
