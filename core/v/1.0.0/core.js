/* Headless core behaviour: state, not looks. Load with defer. Everything is declared in markup:
     data-ds-toggle            a button that flips its own aria-checked (role="switch") or aria-pressed
     data-ds-choice            a group whose buttons are one choice: pressing one releases the others
     data-ds-open="<id>"       opens that <dialog>; data-ds-close inside a dialog closes it
     data-ds-scheme            a button that switches the page between light and dark. A theme with its own words
                               for them lists both, light first: data-ds-scheme="day night"
   Each change sends a bubbling event the page can listen to: ds:change (detail.value) or ds:scheme (detail.scheme,
   detail.value). Nothing is saved: remembering a choice is the page's job. */
(function () {
  var root = document.documentElement;

  function send(el, name, detail) {
    el.dispatchEvent(new CustomEvent(name, { bubbles: true, detail: detail }));
  }

  document.addEventListener('click', function (e) {
    var t = e.target instanceof Element ? e.target : null;
    if (!t) return;
    var el;

    if ((el = t.closest('[data-ds-toggle]'))) {
      var attr = el.getAttribute('role') === 'switch' ? 'aria-checked' : 'aria-pressed';
      var on = el.getAttribute(attr) !== 'true';
      el.setAttribute(attr, String(on));
      send(el, 'ds:change', { value: on });
    }

    if ((el = t.closest('[data-ds-choice] button'))) {
      el.closest('[data-ds-choice]').querySelectorAll('button').forEach(function (b) {
        b.setAttribute('aria-pressed', String(b === el));
      });
      send(el, 'ds:change', { value: el.value });
    }

    if ((el = t.closest('[data-ds-open]'))) {
      var dialog = document.getElementById(el.getAttribute('data-ds-open'));
      if (dialog && !dialog.open) dialog.showModal();
    }

    if ((el = t.closest('[data-ds-close]')) && el.closest('dialog')) el.closest('dialog').close();

    if ((el = t.closest('[data-ds-scheme]'))) {
      // Every theme sets color-scheme, so the page itself says which scheme it is in
      var words = (el.getAttribute('data-ds-scheme') || 'light dark').split(/\s+/);
      if (words.length < 2) return; // a theme with one scheme
      var dark = getComputedStyle(root).colorScheme !== 'dark';
      root.setAttribute('data-theme', words[dark ? 1 : 0]);
      send(el, 'ds:scheme', { scheme: dark ? 'dark' : 'light', value: words[dark ? 1 : 0] });
    }
  });
})();
