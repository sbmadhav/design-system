/* The reference pages of data-only themes (Call Santa, Learn Vedic Math): the direction and motion switches.
   Not part of the published core. */
(function () {
  var root = document.documentElement;
  document.addEventListener('ds:change', function (e) {
    var control = e.target.closest('[data-set]');
    if (!control) return;
    if (control.dataset.set === 'dir') root.dir = e.detail.value;
    if (control.dataset.set === 'motion') root.classList.toggle('motion-paused', !e.detail.value);
  });
})();
