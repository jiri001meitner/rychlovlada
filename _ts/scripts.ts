// Inicializace tooltipů (Bootstrap 5 je nespouští automaticky)

/** Bootstrap z assets/vendor/bootstrap/js/ (_includes/scripts.html), jen to, co web používá. */
declare const bootstrap: { Tooltip: new (element: Element) => unknown };

document.addEventListener('DOMContentLoaded', () => {
  document.querySelectorAll('[data-bs-toggle="tooltip"]').forEach((el) => {
    new bootstrap.Tooltip(el);
  });
});
