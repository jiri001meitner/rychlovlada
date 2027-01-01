/// <reference lib="dom" />
// Líný obrázek z mezipaměti Firefox vykreslí až po prvním snímku a stránka po
// obnovení problikne. Obrázky v okně se proto před každým vykreslením během
// načítání přepnou na okamžité. Vkládá ho otisky_medii.py.
(() => {
  const krok = () => {
    for (const obrazek of document.images) {
      if (obrazek.loading !== 'lazy') continue;
      const { width, top, bottom } = obrazek.getBoundingClientRect();
      if (!width || top > innerHeight || bottom < 0) continue;
      obrazek.decoding = 'sync';
      obrazek.loading = 'eager';
    }
    if (document.readyState !== 'complete') requestAnimationFrame(krok);
  };
  requestAnimationFrame(krok);
})();
